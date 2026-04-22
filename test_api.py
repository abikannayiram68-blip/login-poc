import unittest
from unittest.mock import patch

from app4 import app, create_token


class FakeCursor:
    def __init__(self, row=None):
        self._row = row
        self.rowcount = 1 if row else 0

    def execute(self, _query, _params=None):
        return None

    def fetchone(self):
        return self._row

    def close(self):
        return None


class FakeDB:
    def __init__(self, row=None):
        self._row = row

    def cursor(self):
        return FakeCursor(self._row)

    def commit(self):
        return None

    def close(self):
        return None


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health_endpoint(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "ok")

    def test_jwt_roundtrip_and_protected_route(self):
        token = create_token(1)
        headers = {"Authorization": f"Bearer {token}"}
        with patch("app4.get_db", return_value=FakeDB((1, "User One", "u1@mail.com", None))):
            res = self.client.get("/api/user/1", headers=headers)
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertTrue(body["success"])
        self.assertEqual(body["user"]["id"], 1)

    def test_get_user_works_without_token(self):
        with patch("app4.get_db", return_value=FakeDB((1, "User One", "u1@mail.com", None))):
            res = self.client.get("/api/user/1")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertTrue(body["success"])

    def test_get_user_uses_url_user_id_without_token(self):
        with patch("app4.get_db", return_value=FakeDB((2, "User Two", "u2@mail.com", None))):
            res = self.client.get("/api/user/2")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["user"]["id"], 2)


if __name__ == "__main__":
    unittest.main()
