"""Tests for JWT security, authentication, session ownership, and MongoDB persistence."""

from fastapi.testclient import TestClient

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.main import app


class _FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, field, direction):
        self._docs.sort(key=lambda d: d.get(field, ""), reverse=(direction == -1))
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length=None):
        return self._docs[:length] if length is not None else self._docs


class _FakeCollection:
    def __init__(self):
        self.docs = []

    async def find_one(self, query):
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                return dict(d)
        return None

    async def insert_one(self, doc):
        self.docs.append(dict(doc))

    async def insert_many(self, docs):
        for d in docs:
            self.docs.append(dict(d))

    async def update_one(self, query, update):
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                for k, v in update.get("$set", {}).items():
                    if "." in k:
                        parent, child = k.split(".", 1)
                        d.setdefault(parent, {})[child] = v
                    else:
                        d[k] = v

    def find(self, query):
        matched = [
            dict(d) for d in self.docs if all(d.get(k) == v for k, v in query.items())
        ]
        return _FakeCursor(matched)


class _FakeMongoDB:
    def __init__(self):
        self.connected = True
        self.users = _FakeCollection()
        self.sessions = _FakeCollection()
        self.events = _FakeCollection()

    async def close(self):
        self.connected = False


def test_password_hash_and_jwt_roundtrip():
    pw_hash = hash_password("SecretPass123!")
    assert pw_hash != "SecretPass123!"
    assert verify_password("SecretPass123!", pw_hash) is True
    assert verify_password("WrongPass", pw_hash) is False

    token = create_access_token("user-123", "alex@example.com")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "user-123"
    assert payload["email"] == "alex@example.com"


def test_auth_session_ownership_and_analytics_persistence():
    with TestClient(app) as client:
        fake_db = _FakeMongoDB()
        app.state.db = fake_db

        # Register user A
        reg = client.post(
            "/api/v1/auth/register",
            json={"name": "Alex", "email": "alex@example.com", "password": "Password123!"},
        )
        assert reg.status_code == 201
        token_a = reg.json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        # Register user B
        reg_b = client.post(
            "/api/v1/auth/register",
            json={"name": "Sam", "email": "sam@example.com", "password": "Password123!"},
        )
        assert reg_b.status_code == 201
        token_b = reg_b.json()["access_token"]
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # User A creates a session
        created = client.post("/api/v1/sessions", headers=headers_a)
        assert created.status_code == 201
        sid = created.json()["session_id"]

        # User B cannot access User A's session
        forbidden = client.get(f"/api/v1/sessions/{sid}/metrics", headers=headers_b)
        assert forbidden.status_code == 403

        # User A stops the session -> persisted to fake MongoDB
        stopped = client.delete(f"/api/v1/sessions/{sid}", headers=headers_a)
        assert stopped.status_code == 200

        # Analytics history returns User A's session, not User B's
        hist_a = client.get("/api/v1/analytics/sessions", headers=headers_a)
        hist_b = client.get("/api/v1/analytics/sessions", headers=headers_b)
        assert hist_a.status_code == 200 and len(hist_a.json()["sessions"]) == 1
        assert hist_b.status_code == 200 and len(hist_b.json()["sessions"]) == 0
