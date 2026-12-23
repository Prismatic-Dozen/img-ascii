import base64
import io
import json
import sys
import threading
import unittest
import urllib.request
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parent.parent / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from PIL import Image

from img_ascii.server import create_server


class TestAsciiWebServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_get_index_returns_html_with_loader_and_colors(self):
        with self.opener.open(f"http://127.0.0.1:{self.port}/") as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
        self.assertIn("#4a5b6c", html)
        self.assertIn("#d4e4f7", html)
        self.assertIn("spinner", html)
        self.assertIn("gear-btn", html)
        self.assertIn("modal-backdrop", html)
        self.assertIn("camera-btn", html)
        self.assertIn("getUserMedia", html)
        self.assertIn("capture-png-btn", html)
        self.assertIn("capture-gif-btn", html)
        self.assertIn("/api/render", html)

    def test_post_render_returns_ascii_lines_and_wish(self):
        img = Image.new("RGB", (40, 20), (80, 140, 210))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/render",
            data=json.dumps({
                "image_base64": b64,
                "width": 30,
                "color": True,
                "recipient": "Alice",
                "sender": "Bob",
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.opener.open(req) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))

        self.assertIn("lines", data)
        self.assertGreater(len(data["lines"]), 0)
        self.assertEqual(len(data["lines"][0]), 30)
        self.assertIsNotNone(data["colorRows"])
        self.assertIn("Dear Alice,", data["wish"])
        self.assertIn("With warm wishes, Bob", data["wish"])

    def test_post_render_with_use_default_renders_default_image(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/render",
            data=json.dumps({
                "use_default": True,
                "width": 60,
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.opener.open(req) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))

        self.assertIn("lines", data)
        self.assertGreater(len(data["lines"]), 0)
        self.assertEqual(len(data["lines"][0]), 220)
        self.assertIsNotNone(data["colorRows"])
        self.assertEqual(len(data["colorRows"]), len(data["lines"]))

    def test_post_render_invalid_image_returns_friendly_400(self):
        bad_b64 = "data:image/png;base64," + base64.b64encode(b"not-an-image").decode("ascii")
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/render",
            data=json.dumps({"image_base64": bad_b64}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.opener.open(req)
        self.assertEqual(ctx.exception.code, 400)
        err_body = json.loads(ctx.exception.read().decode("utf-8"))
        self.assertIn("Unsupported or corrupted image file", err_body["error"])

    def test_post_export_gif_returns_valid_gif(self):
        frames = []
        for color in ((200, 40, 40), (40, 180, 80)):
            img = Image.new("RGB", (32, 24), color)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            frames.append("data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii"))

        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/export-gif",
            data=json.dumps({"frames": frames, "duration_ms": 90}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.opener.open(req) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers.get("Content-Type"), "image/gif")
            gif_data = resp.read()
        self.assertTrue(gif_data.startswith(b"GIF89a") or gif_data.startswith(b"GIF87a"))


if __name__ == "__main__":
    unittest.main()
