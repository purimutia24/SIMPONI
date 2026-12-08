import unittest

from fastapi.testclient import TestClient

from app.main import app


class CorsOriginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def preflight_origin(self, origin):
        response = self.client.options(
            "/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        return response.headers.get("access-control-allow-origin")

    def test_allows_current_production_and_local_frontends(self):
        for origin in (
            "https://simponifrontend.vercel.app",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ):
            with self.subTest(origin=origin):
                self.assertEqual(self.preflight_origin(origin), origin)

    def test_rejects_other_origins(self):
        for origin in (
            "https://evil.example",
            "https://preview-simponi.vercel.app",
            "https://simponi-frontend.vercel.app",
        ):
            with self.subTest(origin=origin):
                self.assertIsNone(self.preflight_origin(origin))


if __name__ == "__main__":
    unittest.main()
