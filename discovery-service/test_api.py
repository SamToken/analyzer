import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app

TOKEN = "x" * 32
client = TestClient(app)
auth = {"Authorization": "Bearer " + TOKEN}


def golden():
    rows = []
    for i in range(9):
        codes = ["ORDER_PLACED"]
        if i < 8:
            codes += ["PAYMENT_RECEIVED", "ORDER_PACKED",
                      "ORDER_SHIPPED"]
        for n,code in enumerate(codes):
            rows.append(dict(ticket=f"T{i}", activity=code, channel="assistant",
                             resource="PHYSICAL" if i < 8 else "DIGITAL",
                             success=True, at=f"2025-01-15T10:00:0{n}"))
    return {"events":rows, "anchor":"ORDER_PLACED"}


@patch.dict(os.environ, DISCOVERY_TOKEN=TOKEN)
class TestAPI(unittest.TestCase):
    def test_auth(self):
        self.assertEqual(client.get("/health").status_code,200)
        self.assertEqual(client.post("/analyze",json=golden()).status_code,401)
        with patch.dict(os.environ, DISCOVERY_TOKEN=""):
            self.assertEqual(client.post("/chat",json=dict(golden(),question="test")).status_code,503)

    def test_order_variants(self):
        data=client.post("/analyze",headers=auth,json=golden()).json()
        self.assertEqual(data["tickets"],9)
        self.assertEqual(len(data["associations"]),6)
        self.assertEqual([x["tickets"] for x in data["variants"]],[8,1])
        self.assertEqual(data["variants"][1]["resource"],"DIGITAL")
        pair=next(p for p in data["associations"] if p["a"]=="ORDER_PLACED")
        self.assertEqual(pair["confidence_ab"],.8889)

    def test_ties_and_errors(self):
        x=golden()["events"][0]
        events=[x,x,dict(x,activity="Y"),dict(x,success=False),dict(x,success=None)]
        data=client.post("/analyze",headers=auth,json=dict(events=events,support=1)).json()
        self.assertEqual(data["associations"][0]["tickets"],1)
        self.assertEqual(data["possible_repeats"],1)
        self.assertEqual(len(data["sequences"][0]["steps"]),1)
        self.assertEqual(data["unknown_results"],1)
        self.assertEqual(sum(data["failures"].values()),1)

    def test_chat(self):
        for question in ["Quelles associations ?", "Quelles variantes ?", "Quel parcours ?","Quels échecs ?", "Pourquoi ?"]:
            data=client.post("/chat",headers=auth,json=dict(golden(),question=question)).json()
            self.assertEqual(data["mode"],"local")
            self.assertNotIn("T0",str(data))

    def test_invalid(self):
        bad=golden()
        bad["events"][0]["commentaire"]="private"
        response=client.post("/analyze",headers=auth,json=bad)
        self.assertEqual(response.status_code,422)
        self.assertNotIn("private",response.text)
