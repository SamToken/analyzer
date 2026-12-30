import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from app.main import Chat, chat, report


@patch.dict(os.environ, DISCOVERY_LLM="openrama", OPENRAMA_URL="https://example.invalid",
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
