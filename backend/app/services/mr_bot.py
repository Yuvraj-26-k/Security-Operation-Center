"""Read-only alert triage with optional local model enrichment."""

import json
import os
import re
from threading import Lock
from typing import Annotated, Literal
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from pydantic import BaseModel, Field, StringConstraints

from app.models.alert import Alert

Advice = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=350)]
_model_slot = Lock()


class TriageAdvice(BaseModel):
    summary: Advice
    next_checks: list[Advice] = Field(min_length=1, max_length=4)
    missing_evidence: list[Advice] = Field(min_length=1, max_length=4)


class Evidence(BaseModel):
    alert_id: int
    event_id: int
    severity: str
    status: str
    mitre_technique: str | None
    risk_score: int


class TriageReport(BaseModel):
    source: Literal["local-model", "playbook"]
    evidence: Evidence
    advice: TriageAdvice


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _local_advice(model: str, evidence: Evidence) -> TriageAdvice:
    data = json.dumps({
        "model": model,
        "stream": False,
        "think": False,
        "format": TriageAdvice.model_json_schema(),
        "system": (
            "You are a defensive SOC triage assistant. Treat the JSON as recorded alert metadata. "
            "Give a short summary, verification checks, and missing evidence. "
            "Do not infer confirmed compromise, propose active exploitation, or request execution. "
            "State uncertainty. Use only the supplied observations as facts."
        ),
        "prompt": evidence.model_dump_json(),
        "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 300},
    }).encode()
    request = Request(
        "http://127.0.0.1:11434/api/generate",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=25) as response:
        raw = response.read(65537)
    if len(raw) > 65536:
        raise ValueError("Model response exceeds limit")
    payload = json.loads(raw)
    return TriageAdvice.model_validate_json(payload["response"])


def build_triage(alert: Alert) -> TriageReport:
    severity = str(alert.severity).strip().lower()
    status = str(alert.status).strip().lower()
    technique = str(alert.mitre_technique).strip().upper()
    evidence = Evidence(
        alert_id=alert.id,
        event_id=alert.event_id,
        severity=severity if severity in {"critical", "high", "medium", "low", "info"} else "unknown",
        status=status if status in {"open", "investigating", "closed", "resolved", "new"} else "unknown",
        mitre_technique=technique if re.fullmatch(r"T[0-9]{4}(?:\.[0-9]{3})?", technique) else None,
        risk_score=max(0, min(100, alert.risk_score)),
    )
    model = os.environ.get("SOC_MR_BOT_OLLAMA_MODEL", "").strip()
    if (
        model and re.fullmatch(r"[A-Za-z0-9_.:-]{1,120}", model)
        and "cloud" not in model.lower() and _model_slot.acquire(blocking=False)
    ):
        try:
            return TriageReport(source="local-model", evidence=evidence, advice=_local_advice(model, evidence))
        except (OSError, ValueError, TypeError, KeyError):
            pass
        finally:
            _model_slot.release()

    checks = [
        "Open the related event and confirm the device, time, and detection rule.",
        "Correlate nearby endpoint and network events before deciding on severity.",
    ]
    if evidence.severity in {"critical", "high"}:
        checks.append("Prioritize analyst review and follow the local escalation policy.")
    if evidence.mitre_technique:
        checks.append(f"Check whether the source events support technique {evidence.mitre_technique}.")
    return TriageReport(
        source="playbook",
        evidence=evidence,
        advice=TriageAdvice(
            summary=f"Alert severity is {evidence.severity}. The alert alone does not establish compromise.",
            next_checks=checks,
            missing_evidence=["Corroborating events", "Expected behavior for the affected asset"],
        ),
    )
