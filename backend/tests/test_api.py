"""Integration tests for FastAPI REST endpoints and WebSocket inference."""

import base64
import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.main import app


def _make_jpeg_bytes(width: int = 320, height: int = 240) -> bytes:
    img = np.zeros((height, width, 3), dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def test_health_endpoint():
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert "model_loaded" in data
        assert data["active_sessions"] == 0


def test_session_lifecycle_and_isolation():
    with TestClient(app) as client:
        s1 = client.post("/api/v1/sessions")
        s2 = client.post("/api/v1/sessions")
        assert s1.status_code == 201
        assert s2.status_code == 201

        id1 = s1.json()["session_id"]
        id2 = s2.json()["session_id"]
        assert id1 != id2

        # Mutate session 1 via WebSocket, verify session 2 remains untouched
        jpeg_bytes = _make_jpeg_bytes()
        with client.websocket_connect(f"/api/v1/ws/monitor/{id1}") as ws:
            ws.send_bytes(jpeg_bytes)
            msg = ws.receive_json()
            assert msg["type"] == "metrics"
            assert msg["data"]["session_id"] == id1
            assert msg["data"]["face_detected"] is False

            # Also test JSON base64 frame + ping
            ws.send_json({"type": "ping"})
            assert ws.receive_json() == {"type": "pong"}

            b64 = base64.b64encode(jpeg_bytes).decode("utf-8")
            ws.send_json({"frame": f"data:image/jpeg;base64,{b64}"})
            msg2 = ws.receive_json()
            assert msg2["type"] == "metrics"

        m1 = client.get(f"/api/v1/sessions/{id1}/metrics")
        m2 = client.get(f"/api/v1/sessions/{id2}/metrics")
        assert m1.status_code == 200
        assert m2.status_code == 200

        sum1 = client.get(f"/api/v1/sessions/{id1}/summary")
        assert sum1.status_code == 200

        logs1 = client.get(f"/api/v1/sessions/{id1}/logs")
        assert logs1.status_code == 200
        assert logs1.json()["total"] == 0

        stop1 = client.delete(f"/api/v1/sessions/{id1}")
        stop2 = client.delete(f"/api/v1/sessions/{id2}")
        assert stop1.status_code == 200 and stop1.json()["stopped"] is True
        assert stop2.status_code == 200 and stop2.json()["stopped"] is True

        # Accessing stopped session returns 404
        assert client.get(f"/api/v1/sessions/{id1}/metrics").status_code == 404
