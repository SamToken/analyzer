import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from app.main import Chat, chat, report


@patch.dict(os.environ, DISCOVERY_LLM="openrama", DISCOVERY_EXPLAIN="0", OPENRAMA_URL="https://example.invalid",
            OPENRAMA_MODEL="test", OPENRAMA_TOKEN="fake")
class Routing(unittest.TestCase):
    def setUp(self):
        self.batch = Chat(**json.loads(Path(__file__).with_name("example.json").read_text()))
        self.batch.question = "Que se passe-t-il ?"

    @patch("app.openrama.httpx.post")
    def test_isolation(self, post):
        report(self.batch)
        with patch.dict(os.environ, DISCOVERY_LLM="local"):
            self.assertEqual(chat(self.batch)["mode"], "local")
        post.assert_not_called()
        post.return_value.json.return_value = {"choices": [
            {"message": {"content": "bilan"}, "finish_reason": "stop"}]}
        result = chat(self.batch)
        self.assertEqual(result["mode"], "openrama")
        self.assertIn("ORDER_PLACED", result["answer"])
        self.assertNotIn("ORDER_PLACED", str(post.call_args))

    @patch("app.openrama.httpx.post")
    def test_fallback(self, post):
        post.return_value.json.return_value = {"choices": [
            {"message": {"content": "999 tickets"}, "finish_reason": "stop"}]}
        self.assertEqual(chat(self.batch)["mode"], "local")
        post.side_effect = httpx.ReadTimeout("timeout")
        self.assertEqual(chat(self.batch)["mode"], "local")

    @patch.dict(os.environ, DISCOVERY_EXPLAIN="1")
    @patch("app.explain.complete")
    def test_summary(self, complete):
        complete.return_value = json.dumps({"facts":["F0", "F1"], "labels":{
            "ORDER_PLACED":"commande enregistrée", "ORDER_PACKED":"999 tickets"}})
        result = chat(self.batch)
        self.assertTrue(result["explanation"])
        self.assertIn("commande enregistrée", result["answer"])
        self.assertNotIn("999", result["answer"])
        self.assertEqual(sum(r["count"] for r in result["evidence"]), 2)
        payload = complete.call_args.args[1]
        for marker in ('"T0"', '"T8"', '2025-01', 'parameter_set', 'channel'):
            self.assertNotIn(marker, payload)

    @patch.dict(os.environ, DISCOVERY_EXPLAIN="1")
    @patch("app.explain.complete")
    def test_invalid_plan(self, complete):
        for value in (None, 'invalid', '{"facts":["F999"],"labels":{}}',
                      '{"facts":[{}],"labels":{}}'):
            complete.return_value = value
            self.assertEqual(chat(self.batch)["mode"], "local")

    @patch.dict(os.environ, OPENRAMA_READ_TIMEOUT="30")
    @patch("app.openrama.httpx.post", side_effect=httpx.ReadTimeout("sensitive"))
    def test_timeout(self, post):
        with self.assertLogs("app.openrama", level="WARNING") as logs:
            self.assertEqual(chat(self.batch)["mode"], "local")
        self.assertEqual(post.call_args.kwargs["timeout"].read, 30)
        self.assertIn("ReadTimeout", str(logs.output))
        self.assertNotIn("sensitive", str(logs.output))

    @patch.dict(os.environ, DISCOVERY_EXPLAIN="1", OPENRAMA_DISABLE_THINKING="1")
    @patch("app.openrama.httpx.post")
    def test_variant_glosses(self, post):
        self.batch.question = "Quelles variantes observe-t-on ?"
        post.return_value.json.return_value = {"choices": [{"finish_reason":"stop",
            "message":{"content":'{"ORDER_PACKED":"commande préparée"}'}}]}
        result = chat(self.batch)
        self.assertIn("commande préparée", result["answer"])
        self.assertTrue(result["explanation"])
        request = post.call_args.kwargs["json"]
        self.assertFalse(request["chat_template_kwargs"]["enable_thinking"])
        self.assertNotIn("PHYSICAL", str(request))
        self.assertNotIn(self.batch.question, str(request))
        post.side_effect = httpx.ReadTimeout("timeout")
        result = chat(self.batch)
        self.assertEqual(result["mode"], "local")
        self.assertIn("PHYSICAL (1 sur 2)", result["answer"])
        self.assertEqual(len(result["evidence"]), 2)

    @patch.dict(os.environ, DISCOVERY_EXPLAIN="1", OPENRAMA_LABEL_MAX_TOKENS="1024")
    @patch("app.openrama.httpx.post")
    def test_complete_json_at_limit(self, post):
        self.batch.question = "Quelles variantes ?"
        for raw in ('{"ORDER_PACKED":"commande préparée"}',
                    '```json\n{"ORDER_PACKED":"commande préparée"}\n```'):
            post.return_value.json.return_value = {"choices": [{"finish_reason":"length",
                "message":{"content":raw}}]}
            self.assertEqual(chat(self.batch)["mode"], "openrama")
        self.assertEqual(post.call_args.kwargs["json"]["max_tokens"], 1024)

    @patch.dict(os.environ, DISCOVERY_EXPLAIN="1", OPENRAMA_LABEL_MAX_TOKENS="1024")
    @patch("app.openrama.httpx.post")
    def test_incomplete_json_diagnostics(self, post):
        self.batch.question = "Quelles variantes ?"
        for reason, raw in (("length", '{"un contenu privé":'), ("content_filter", "{}"),
                            ("length", None), ("stop", "")):
            post.return_value.json.return_value = {"choices": [{"finish_reason":reason,
                "message":{"content":raw}}], "usage":{"completion_tokens":1024,
                    "completion_tokens_details":{"reasoning_tokens":900}}}
            with self.assertLogs("app.openrama", level="WARNING") as logs:
                result = chat(self.batch)
            self.assertEqual(result["mode"], "local")
            self.assertIn("PHYSICAL (1 sur 2)", result["answer"])
            self.assertIn("finish_reason="+reason, str(logs.output))
            self.assertIn("reasoning_tokens=900", str(logs.output))
            self.assertNotIn("contenu privé", str(logs.output))

    @patch.dict(os.environ, DISCOVERY_LLM="local", DISCOVERY_EXPLAIN="1")
    def test_strictly_after_reference(self):
        import datetime
        anchor = self.batch.events[0]
        self.batch.events.extend([
            anchor.model_copy(update={"activity":"PRIOR", "at":anchor.at-datetime.timedelta(seconds=1)}),
            anchor.model_copy(update={"activity":"TIE"}),
            anchor.model_copy(update={"activity":"FAILED", "success":False,
                                      "at":anchor.at+datetime.timedelta(seconds=1)}),
            anchor.model_copy(update={"activity":"ORDER_PACKED",
                                      "at":anchor.at+datetime.timedelta(seconds=2)}),
        ])
        self.batch.question = "Explique-moi les principales activités observées après la référence"
        result = chat(self.batch)
        self.assertEqual(result["mode"], "local")
        self.assertEqual({e["activity"]: e["tickets"] for e in result["evidence"]},
                         {"ORDER_PACKED":1, "ORDER_SHIPPED":1, "PAYMENT_RECEIVED":1})
        self.assertTrue(all(e["population"] == 2 for e in result["evidence"]))
        self.assertIn("même seconde", result["answer"])

    @patch.dict(os.environ, DISCOVERY_EXPLAIN="1")
    @patch("app.openrama.httpx.post", side_effect=httpx.ReadTimeout("timeout"))
    def test_overview_fallback(self, post):
        self.batch.question = "Explique-moi les activités"
        result = chat(self.batch)
        self.assertEqual(result["mode"], "local")
        self.assertTrue(result["evidence"])
        self.assertIn("ORDER_PLACED : 2 sur 2", result["answer"])

    @patch.dict(os.environ, DISCOVERY_LLM="openrama", DISCOVERY_EXPLAIN="1")
    @patch("app.openrama.httpx.post", side_effect=httpx.ReadTimeout("timeout"))
    def test_after_reference_model_timeout(self, post):
        self.batch.question = "Explique-moi les principales activités observées après la référence"
        result = chat(self.batch)
        self.assertEqual(result["mode"], "local")
        self.assertIn("Après le premier succès de ORDER_PLACED", result["answer"])
        self.assertEqual(len(result["evidence"]), 3)
        sent = str(post.call_args.kwargs["json"])
        self.assertNotIn(self.batch.question, sent)
        self.assertNotIn("PHYSICAL", sent)
