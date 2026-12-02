import io
import json
import os
import unittest
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

# Test imports must never open a real SOC database.
fixture = TemporaryDirectory()
with patch.dict(os.environ, {"SOC_DATABASE_PATH": str(Path(fixture.name) / "test.db")}):
    from app.main import app
    from app.database.db import SessionLocal, engine

from app.models.alert import Alert
from app.models.user import User
from app.security.security import create_access_token, hash_password
from app.services.mr_bot import Evidence, TriageAdvice, _local_advice

PASSWORD = "local test password longer than fifteen"


def tearDownModule():
    engine.dispose()
    fixture.cleanup()


class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        with SessionLocal() as db:
            for username, role, active in [
                ("admin", "Administrator", True),
                ("analyst", "SOC Analyst", True),
                ("disabled", "SOC Analyst", False),
            ]:
                db.add(User(
                    username=username, email=f"{username}@example.com", full_name=username,
                    password_hash=hash_password(PASSWORD), role=role, is_active=active,
                ))
            db.add(Alert(
                id=1, title="Sample alert", severity="High", event_type="Process",
                mitre_tactic="Execution", mitre_technique="T1059", source_ip="192.0.2.1",
                destination_ip="192.0.2.2", hostname="private-host", username="private-user",
                risk_score=80, event_id=42, notes="private notes",
            ))
            db.commit()

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def auth(self, username):
        response = self.client.post("/auth/login", data={"username": username, "password": PASSWORD})
        self.assertEqual(response.status_code, 200, response.text)
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    def test_telemetry_requires_sign_in(self):
        for url in ("/dashboard", "/events", "/alerts/", "/alerts/1/triage", "/attackmap/live"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 401)
        headers = self.auth("analyst")
        for url in ("/dashboard", "/events", "/alerts/", "/attackmap/live"):
            response = self.client.get(url, headers=headers)
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.headers["Cache-Control"], "no-store")
        expired = create_access_token({"sub": "analyst"}, timedelta(seconds=-60))
        self.assertEqual(self.client.get("/events", headers={"Authorization": f"Bearer {expired}"}).status_code, 401)

    def test_disabled_operator_cannot_login_or_use_token(self):
        response = self.client.post("/auth/login", data={"username": "disabled", "password": PASSWORD})
        self.assertEqual(response.status_code, 401)
        token = create_access_token({"sub": "disabled"})
        self.assertEqual(self.client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code, 401)

    def test_provisioning_and_alert_deletion_require_admin(self):
        body = {"username": "new-operator", "email": "new@example.com", "full_name": "New Operator", "password": PASSWORD}
        self.assertEqual(self.client.post("/auth/register", json=body).status_code, 401)
        analyst = self.auth("analyst")
        self.assertEqual(self.client.post("/auth/register", json=body, headers=analyst).status_code, 403)
        self.assertEqual(self.client.delete("/alerts/1", headers=analyst).status_code, 403)
        admin = self.auth("admin")
        response = self.client.post("/auth/register", json=body, headers=admin)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["role"], "SOC Analyst")
        with SessionLocal() as db:
            self.assertFalse(db.query(User).filter_by(username="new-operator").one().is_superuser)

    def test_alert_update_validates_input(self):
        analyst = self.auth("analyst")
        for body in ({"status": None}, {"false_positive": None}, {"risk_score": 0}, {"notes": "x" * 1001}):
            response = self.client.put("/alerts/1", headers=analyst, json=body)
            self.assertEqual(response.status_code, 422)
        response = self.client.put("/alerts/1", headers=analyst, json={"status": "Investigating"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "Investigating")
        response = self.client.put("/alerts/1", headers=analyst, json={"status": "Open"})
        self.assertEqual(response.status_code, 200)

    def test_sign_in_is_throttled(self):
        from app.api import auth
        with patch.object(auth, "_login_attempts", auth.OrderedDict()):
            with patch.object(auth, "LOGIN_LIMIT", 1):
                body = {"username": "not-an-operator", "password": PASSWORD}
                self.assertEqual(self.client.post("/auth/login", data=body).status_code, 401)
                response = self.client.post("/auth/login", data=body)
                self.assertEqual(response.status_code, 429)
                self.assertEqual(response.headers["Retry-After"], "60")

    def test_origin_allowlist(self):
        for origin, allowed in (
            ("http://localhost:5173", True),
            ("https://untrusted.example", False),
        ):
            response = self.client.options("/dashboard", headers={
                "Origin": origin, "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Authorization",
            })
            self.assertEqual(response.headers.get("Access-Control-Allow-Origin"), origin if allowed else None)

    def test_socket_requires_authentication(self):
        for route in ("/ws/events", "/attackmap/ws"):
            with self.subTest(route=route):
                with self.assertRaises(WebSocketDisconnect):
                    with self.client.websocket_connect(route, headers={"Origin": "https://untrusted.example"}):
                        self.fail("WebSocket accepted an untrusted browser origin")
                with self.assertRaises(WebSocketDisconnect):
                    with self.client.websocket_connect(route) as socket:
                        socket.send_text("")
                        socket.receive_json()
                token = self.auth("analyst")["Authorization"].removeprefix("Bearer ")
                with self.client.websocket_connect(route, headers={"Origin": "http://localhost:5173"}) as socket:
                    socket.send_text(token)
                    self.assertEqual(socket.receive_json(), {"type": "authenticated"})

    def test_missing_sysmon_channel_is_handled(self):
        import pywintypes
        from app.sysmon.reader import CHANNEL_NOT_FOUND, SysmonReader
        source = SysmonReader()
        missing = pywintypes.error(CHANNEL_NOT_FOUND, "EvtQuery", "Channel missing")
        with patch("app.sysmon.reader.win32evtlog.EvtQuery", side_effect=missing):
            with self.assertLogs("app.sysmon.reader", "WARNING") as events:
                self.assertEqual(source.read(), [])
                self.assertEqual(source.read(), [])
            self.assertEqual(len(events.records), 1)

    def test_local_model_transport_validates_structure(self):
        evidence = Evidence(alert_id=1, event_id=42, severity="high", status="open", mitre_technique=None, risk_score=80)
        body = {"summary": "Review the event.", "next_checks": ["Check the timestamp."], "missing_evidence": ["Related telemetry"]}
        wire = io.BytesIO(json.dumps({"response": json.dumps(body)}).encode())
        with patch("app.services.mr_bot.build_opener") as make_opener:
            send = make_opener.return_value.open
            send.return_value = wire
            self.assertEqual(_local_advice("fixture", evidence).model_dump(), body)
            request = send.call_args.args[0]
            self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/generate")
            payload = json.loads(request.data)
            self.assertFalse(payload["stream"])
            self.assertIn("next_checks", payload["format"]["properties"])
            self.assertEqual(json.loads(payload["prompt"]), evidence.model_dump())

    def test_mr_bot_playbook_and_model_payload(self):
        headers = self.auth("analyst")
        with patch.dict(os.environ, {"SOC_MR_BOT_OLLAMA_MODEL": ""}):
            response = self.client.get("/alerts/1/triage", headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["source"], "playbook")
        self.assertEqual(response.json()["evidence"]["event_id"], 42)
        advice = TriageAdvice(summary="Verify event context.", next_checks=["Review the event."], missing_evidence=["Endpoint timeline"])
        with patch.dict(os.environ, {"SOC_MR_BOT_OLLAMA_MODEL": "local-test"}):
            with patch("app.services.mr_bot._local_advice", return_value=advice) as delegate:
                response = self.client.get("/alerts/1/triage", headers=headers)
            self.assertEqual(response.json()["source"], "local-model")
            payload = delegate.call_args.args[1].model_dump_json()
            for private_value in ("192.0.2.", "private-host", "private-user", "private notes"):
                self.assertNotIn(private_value, payload)
            with patch("app.services.mr_bot._local_advice", side_effect=TimeoutError):
                response = self.client.get("/alerts/1/triage", headers=headers)
            self.assertEqual(response.json()["source"], "playbook")


if __name__ == "__main__":
    unittest.main()
