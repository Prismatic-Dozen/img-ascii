import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SRC_DIR = str(Path(__file__).resolve().parent.parent / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from PIL import Image

from img_ascii.cli import main
from img_ascii.core import (
    DEFAULT_WEB_BG,
    DEFAULT_WEB_FG,
    DEFAULT_WISH,
    create_demo_christmas_image,
    format_christmas_wish,
    image_to_ascii,
    pixel_to_ascii_char,
    render_christmas_card,
    render_christmas_html,
    resize_for_ascii,
)


class TestImgAsciiCore(unittest.TestCase):
    def test_pixel_to_ascii_char_and_invert(self):
        ramp = "@#"
        self.assertEqual(pixel_to_ascii_char(0, ramp, invert=False), "@")
        self.assertEqual(pixel_to_ascii_char(255, ramp, invert=False), "#")
        self.assertEqual(pixel_to_ascii_char(0, ramp, invert=True), "#")
        self.assertEqual(pixel_to_ascii_char(255, ramp, invert=True), "@")

    def test_resize_for_ascii_dimensions(self):
        img = Image.new("RGB", (200, 100), (255, 255, 255))
        resized = resize_for_ascii(img, width=80, aspect_ratio=0.5)
        self.assertEqual(resized.size, (80, 20))

    def test_resize_invalid_args(self):
        img = Image.new("RGB", (10, 10))
        with self.assertRaises(ValueError):
            resize_for_ascii(img, width=0)
        with self.assertRaises(ValueError):
            resize_for_ascii(img, width=10, aspect_ratio=0)

    def test_image_to_ascii_monochrome_and_color(self):
        img = Image.new("RGB", (40, 20), (255, 0, 0))
        mono = image_to_ascii(img, width=20, aspect_ratio=0.5)
        lines = mono.splitlines()
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(len(line) == 20 for line in lines))

        colored = image_to_ascii(img, width=20, aspect_ratio=0.5, color=True)
        self.assertIn("\033[38;2;255;0;0m", colored)
        self.assertIn("\033[0m", colored)

    def test_format_christmas_wish_variants(self):
        default_banner = format_christmas_wish()
        self.assertIn("MERRY CHRISTMAS", default_banner)
        self.assertIn(DEFAULT_WISH[:20], default_banner)

        custom = format_christmas_wish(
            wish="Joy to the world!",
            recipient="Alice",
            sender="Bob",
            border=False,
        )
        self.assertIn("Dear Alice,", custom)
        self.assertIn("Joy to the world!", custom)
        self.assertIn("With warm wishes, Bob", custom)
        self.assertNotIn("MERRY CHRISTMAS", custom)

    def test_render_christmas_card_and_cli_with_file(self):
        demo = create_demo_christmas_image((120, 90))
        card = render_christmas_card(demo, width=40)
        self.assertIn("MERRY CHRISTMAS", card)

        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = Path(tmpdir) / "sample.png"
            out_path = Path(tmpdir) / "out.txt"
            demo.save(img_path)

            exit_code = main([
                str(img_path),
                "--width",
                "40",
                "--to",
                "Friends",
                "--from",
                "Santa",
                "-o",
                str(out_path),
            ])
            self.assertEqual(exit_code, 0)
            content = out_path.read_text(encoding="utf-8")
            self.assertIn("Dear Friends,", content)
            self.assertIn("With warm wishes, Santa", content)

    def test_cli_missing_file_returns_error(self):
        exit_code = main(["nonexistent_image_12345.png"])
        self.assertEqual(exit_code, 1)

    def test_render_christmas_html_defaults_and_color(self):
        img = Image.new("RGB", (20, 10), (100, 150, 200))
        html_doc = render_christmas_html(img, width=10, recipient="Alice", sender="Bob")
        self.assertIn(DEFAULT_WEB_BG, html_doc)
        self.assertIn(DEFAULT_WEB_FG, html_doc)
        self.assertIn("Dear Alice,", html_doc)
        self.assertIn("With warm wishes, Bob", html_doc)
        self.assertIn('<canvas id="ascii-canvas"', html_doc)
        self.assertIn("const animate = true;", html_doc)

        colored_html = render_christmas_html(img, width=10, color=True, animate=False)
        self.assertIn("rgb(100,150,200)", colored_html)
        self.assertIn("const animate = false;", colored_html)

    def test_cli_web_flag_writes_html_and_opens_browser(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_html = Path(tmpdir) / "card.html"
            with patch("img_ascii.cli.webbrowser.open") as mock_open:
                exit_code = main(["--demo", "--web", "--width", "40", "-o", str(out_html)])
            self.assertEqual(exit_code, 0)
            self.assertTrue(out_html.is_file())
            content = out_html.read_text(encoding="utf-8")
            self.assertIn(DEFAULT_WEB_BG, content)
            self.assertIn(DEFAULT_WEB_FG, content)
            mock_open.assert_called_once()
            opened_uri = mock_open.call_args[0][0]
            self.assertTrue(opened_uri.startswith("file://"))


if __name__ == "__main__":
    unittest.main()
