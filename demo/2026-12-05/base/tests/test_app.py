import unittest

from tests.helpers import call


class AppTests(unittest.TestCase):
    def test_health(self):
        status, _headers, body = call("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_login_success(self):
        status, _headers, body = call("POST", "/login", {"username": "alice", "password": "wonderland"})
        self.assertEqual(status, 200)
        self.assertEqual(len(body["token"]), 32)

    def test_login_wrong_password(self):
        status, _headers, _body = call("POST", "/login", {"username": "alice", "password": "nope"})
        self.assertEqual(status, 401)

    def test_unknown_path(self):
        status, _headers, _body = call("GET", "/nope")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
