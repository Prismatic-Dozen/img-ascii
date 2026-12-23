"""Dynamic web server for uploading images and rendering animated Christmas ASCII art."""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

from .core import (
    DEFAULT_WEB_BG,
    DEFAULT_WEB_FG,
    DEFAULT_WISH,
    format_christmas_wish,
    pixel_to_ascii_char,
    prepare_pixel_data,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEFAULT_ASCII_PATH = STATIC_DIR / "default_ascii.json"


def load_index_html() -> str:
    """Load the web UI template and inject default theme colors and wish."""
    template = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    return (
        template.replace("{{DEFAULT_WEB_BG}}", DEFAULT_WEB_BG)
        .replace("{{DEFAULT_WEB_FG}}", DEFAULT_WEB_FG)
        .replace("{{DEFAULT_WEB_FG_JSON}}", json.dumps(DEFAULT_WEB_FG))
        .replace("{{DEFAULT_WISH_ATTR}}", html.escape(DEFAULT_WISH, quote=True))
        .replace("{{DEFAULT_WISH_JSON}}", json.dumps(DEFAULT_WISH))
    )


def decode_base64_image(data_url: str) -> Image.Image:
    """Decode a base64 string or data URL into an EXIF-oriented PIL Image."""
    raw = data_url.split(",", 1)[1] if "," in data_url else data_url
    raw = "".join(raw.split())
    padding = (-len(raw)) % 4
    if padding:
        raw += "=" * padding
    image_bytes = base64.b64decode(raw)
    buf = io.BytesIO(image_bytes)
    buf.seek(0)
    try:
        with Image.open(buf) as opened:
            opened.load()
            return ImageOps.exif_transpose(opened).copy()
    except UnidentifiedImageError as exc:
        raise ValueError(
            "Unsupported or corrupted image file. Please upload a valid JPG, PNG, WEBP, GIF, or BMP image."
        ) from exc


def _brighten_rgb(r: int, g: int, b: int) -> str:
    """Lift gamma and brightness so thin ASCII glyphs stay vivid on dark slate."""
    br = min(255, int((r / 255.0) ** 0.78 * 255.0 * 1.15))
    bg = min(255, int((g / 255.0) ** 0.78 * 255.0 * 1.15))
    bb = min(255, int((b / 255.0) ** 0.78 * 255.0 * 1.15))
    return f"rgb({br},{bg},{bb})"


def render_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Process a JSON render request and return ASCII lines, optional color rows, and wish."""
    image_b64 = payload.get("image_base64")
    use_default = bool(payload.get("use_default", False))
    width = max(20, min(int(payload.get("width", 220)), 320))
    ramp_name = str(payload.get("ramp", "detailed"))
    invert = bool(payload.get("invert", False))
    color = bool(payload.get("color", True))
    wish = str(payload.get("wish") or DEFAULT_WISH)
    recipient = payload.get("recipient") or None
    sender = payload.get("sender") or None

    if image_b64 and isinstance(image_b64, str):
        image = decode_base64_image(image_b64)
        ramp, w, h, rgb_pixels, gray_pixels = prepare_pixel_data(
            image=image,
            width=width,
            aspect_ratio=0.55,
            ramp_name=ramp_name,
            contrast=1.25,
        )
        lines = [
            "".join(
                pixel_to_ascii_char(gray_pixels[y * w + x], ramp, invert=invert)
                for x in range(w)
            )
            for y in range(h)
        ]
        color_rows = None
        if color:
            color_rows = [
                [
                    _brighten_rgb(*rgb_pixels[y * w + x])
                    for x in range(w)
                ]
                for y in range(h)
            ]
    elif use_default and DEFAULT_ASCII_PATH.is_file():
        default_data = json.loads(DEFAULT_ASCII_PATH.read_text(encoding="utf-8"))
        lines = default_data["lines"]
        color_rows = default_data.get("colorRows") if color else None
    else:
        raise ValueError("Missing 'image_base64' image data.")

    wish_text = format_christmas_wish(
        wish=wish,
        recipient=recipient,
        sender=sender,
        width=min(width, 46),
        color=False,
        border=True,
    )

    return {
        "lines": lines,
        "colorRows": color_rows,
        "wish": wish_text,
    }


def build_gif_bytes(frames_b64: list[str], duration_ms: int = 85) -> bytes:
    """Encode a list of base64 image frames into an optimized animated GIF."""
    if not frames_b64:
        raise ValueError("No frames provided for GIF export.")

    pil_frames: list[Image.Image] = []
    for frame_data in frames_b64[:24]:
        img = decode_base64_image(frame_data).convert("RGB")
        pil_frames.append(img.quantize(colors=256, method=Image.Quantize.MEDIANCUT))
        img.close()

    out = io.BytesIO()
    pil_frames[0].save(
        out,
        format="GIF",
        save_all=True,
        append_images=pil_frames[1:],
        duration=max(40, min(int(duration_ms), 500)),
        loop=0,
        optimize=True,
    )
    return out.getvalue()


class AsciiWebHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the Christmas ASCII web app."""

    def _send_json(self, status: int, data: dict[str, Any]) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in {"/", "/index.html"}:
            body = load_index_html().encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path == "/api/render":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(length)
                payload = json.loads(raw_body.decode("utf-8"))
                result = render_payload(payload)
                self._send_json(HTTPStatus.OK, result)
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        if self.path == "/api/export-gif":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(length)
                payload = json.loads(raw_body.decode("utf-8"))
                gif_bytes = build_gif_bytes(
                    frames_b64=payload.get("frames", []),
                    duration_ms=payload.get("duration_ms", 85),
                )
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "image/gif")
                self.send_header("Content-Length", str(len(gif_bytes)))
                self.end_headers()
                self.wfile.write(gif_bytes)
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def log_message(self, format: str, *args: Any) -> None:
        """Keep server logs concise."""
        print(f"[server] {self.address_string()} - {format % args}")


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Create and return the ThreadingHTTPServer instance."""
    return ThreadingHTTPServer((host, port), AsciiWebHandler)


def main() -> int:
    default_port = int(os.environ.get("PORT", "8000"))
    default_host = os.environ.get("HOST", "0.0.0.0" if "PORT" in os.environ else "127.0.0.1")

    parser = argparse.ArgumentParser(description="Start the dynamic Christmas ASCII web server.")
    parser.add_argument("--host", default=default_host, help=f"Host to bind (default: {default_host}).")
    parser.add_argument("--port", type=int, default=default_port, help=f"Port to listen on (default: {default_port}).")
    args = parser.parse_args()

    server = create_server(args.host, args.port)
    print(f"Christmas ASCII server running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
