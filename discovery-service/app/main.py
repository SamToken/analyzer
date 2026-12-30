"""Stateless API. Only the PHP backend is allowed to supply authorized events."""
import os
import secrets
import unicodedata
from datetime import datetime
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

from .explain import activity_summary, explain, variant_summary
from .openrama import classify
from .engine import analyze

app = FastAPI(title="Discovery", docs_url=None, redoc_url=None, openapi_url=None)
Code = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_.:-]{1,100}$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Event(StrictModel):
    ticket: Code
    activity: Code
    at: datetime
    success: StrictBool | None
    channel: Literal["assistant", "api", "unknown"]
    resource: Code | None = None
    parameter_set: Code | None = None


class Batch(StrictModel):
    events: list[Event] = Field(min_length=1, max_length=10000)
    support: int = Field(default=3, ge=1)
    anchor: Code | None = None

    @model_validator(mode="after")
    def check_context(self):
        contexts = {}
        if len({e.activity for e in self.events}) > 150:
            raise ValueError("Trop de codes")
        for e in self.events:
            if e.at.tzinfo is not None or e.at.microsecond:
                raise ValueError("Horodatage local à la seconde attendu")
            context = (e.resource, e.parameter_set)
            if contexts.setdefault(e.ticket, context) != context:
                raise ValueError("Contextes divergents")
        return self


class Chat(Batch):
    question: str = Field(min_length=1, max_length=500)


def authorize(authorization: str = Header(default="")):
    token = os.environ.get("DISCOVERY_TOKEN", "")
    if len(token) < 32:
        raise HTTPException(503, "Configurer DISCOVERY_TOKEN")
    if not secrets.compare_digest(authorization.encode(), ("Bearer " + token).encode()):
        raise HTTPException(401, "Accès refusé")


@app.exception_handler(RequestValidationError)
async def invalid(_, exc):
    return JSONResponse(status_code=422, content={"champs_invalides": [
        list(e["loc"][:2]) for e in exc.errors()[:5]
    ]})


@app.get("/health")
def health():
    return {"service": "discovery", "status": "ok"}


@app.post("/analyze", dependencies=[Depends(authorize)])
def report(batch: Batch):
    return analyze(batch.events, batch.support, batch.anchor)


@app.post("/chat", dependencies=[Depends(authorize)])
def chat(batch: Chat):
    q = unicodedata.normalize("NFKD", batch.question.lower()).encode("ascii","ignore").decode()
    data = report(batch)
    if ("variante" in q and data["variants"] and
            not any(w in q for w in ("echec", "erreur", "echoue")) and
            os.getenv("DISCOVERY_EXPLAIN") == "1"):
        return variant_summary(batch, data, os.getenv("DISCOVERY_LLM") == "openrama")
    overview = any(w in q for w in ("explique", "resume", "bilan", "se passe", "activit", "principales"))
    specific = any(w in q for w in ("echec", "erreur", "echoue", "variante", "exception",
                                    "different", "association", "ensemble", "associe",
                                    "parcours", "sequence", "ordre", "chronolog",
                                    "pourquoi", "automati", "configur"))
    if overview and not specific and "apres" in q:
        return activity_summary(
            batch, data, after_anchor=True,
            use_model=(os.getenv("DISCOVERY_LLM") == "openrama" and
                       os.getenv("DISCOVERY_EXPLAIN") == "1"))
    mode = "local"
    if os.getenv("DISCOVERY_LLM") == "openrama":
        if os.getenv("DISCOVERY_EXPLAIN") == "1":
            explanation = explain(batch, data)
            if explanation:
                return explanation
            intent = None
        else:
            intent = classify(batch.question)
        if intent:
            mode, q = "openrama", intent
    if mode == "openrama" and q == "bilan":
        evidence = list(data["activities"].items())[:8]
        answer = (f"Sur {data['tickets']} tickets, voici combien présentent chaque "
                  "activité réussie, indépendamment de l'ordre : " +
                  (", ".join(f"{code} ({n})" for code, n in evidence) or "aucune"))
    elif mode == "openrama" and q == "limites":
        evidence = []
        answer = ("Le journal seul ne permet pas de déterminer la cause, "
                  "le paramétrage historique ou qui a déclenché une action.")
    elif any(w in q for w in ("echec", "erreur", "echoue")):
        evidence = data["failures"]
        answer = "Lignes en échec : " + (", ".join(f"{k} ({v})" for k,v in evidence.items()) or "aucune")
    elif any(w in q for w in ("variante", "exception", "different")):
        evidence = data["variants"]
        answer = ("Précise le code de référence dans anchor." if not batch.anchor else
                  f"{len(evidence)} variante(s) affichée(s) pour {batch.anchor}.")
        if mode == "openrama" and evidence:
            answer += " " + " | ".join(
                f"{v['resource'] or 'Ressource inconnue'} ({v['tickets']} ticket(s)) : "
                + (", ".join(v["other_successes"]) or "aucun autre succès")
                for v in evidence[:5])
    elif any(w in q for w in ("parcours", "sequence", "ordre", "chronolog")):
        evidence = data["sequences"]
        first = evidence[0]
        answer = f"Parcours le plus fréquent ({first['tickets']} ticket(s)) : " + " → ".join(
            " + ".join(e["activity"] + {True:"", False:" (échec)",None:" (?)"}[e["success"]]
                       for e in group) for group in first["steps"])
    elif any(w in q for w in ("association", "ensemble", "associe")):
        evidence = [p for p in data["associations"]
                    if not batch.anchor or batch.anchor in (p["a"],p["b"])][:30]
        answer = ("Aucune paire au seuil choisi." if not evidence else
                  "Activités associées : " + ", ".join(
                      f"{p['a']} et {p['b']} ({p['tickets']} tickets)" for p in evidence[:3]))
    elif any(w in q for w in ("pourquoi", "automati", "configur")):
        evidence = []
        answer = ("Le journal permet d'observer les activités et leurs résultats. "
                  "Leurs conditions de déclenchement nécessitent le paramétrage métier ou le code.")
    elif overview:
        return activity_summary(batch, data)
    else:
        evidence = []
        answer = "Je peux décrire les associations, les variantes, les parcours ou les échecs."
    return dict(answer=answer, evidence=evidence, tickets=data["tickets"],
                source="Lot fourni par le client", mode=mode,
                limits="Cooccurrence sans causalité. Canal assistant ≠ clic. Configuration historique inconnue.")
