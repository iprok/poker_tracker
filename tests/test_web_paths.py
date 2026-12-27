"""The SPA must never replace API responses when both share one URL prefix."""

import tempfile
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.spa import SpaMount
from api.web_paths import WebPaths


class WebPathTests(unittest.TestCase):
    def test_prefix_validation(self):
        for invalid in ("poker", "//example.org", "/poker/..", "/poker?x=1", "/poker#x", False):
            with self.subTest(prefix=invalid), self.assertRaises(RuntimeError):
                WebPaths.from_config(invalid)

    def test_spa_and_api_routing(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "index.html").write_text("SPA")
            (directory / "sw.js").write_text("worker")
            for prefix, base, api in (("", "/app/", "/api"), ("/poker/", "/poker/", "/poker/api")):
                with self.subTest(prefix=prefix):
                    app = FastAPI()
                    paths = WebPaths.from_config(prefix)
                    app.get(paths.api + "/game")(lambda: {"game": None})
                    app.router.routes.append(SpaMount(paths, directory))
                    client = TestClient(app, follow_redirects=False)
                    self.assertEqual(client.get(base).text, "SPA")
                    self.assertEqual(client.get(base + "tournaments/7").text, "SPA")
                    self.assertEqual(client.get(base + "sw.js").text, "worker")
                    self.assertEqual(client.get(api + "/game").json(), {"game": None})
                    self.assertEqual(client.get(api + "/unknown").status_code, 404)
                    self.assertEqual(client.post(api + "/game").status_code, 405)
                    self.assertEqual(client.get(api + "/game/").status_code, 307)
