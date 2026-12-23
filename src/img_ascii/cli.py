"""CLI entry point for the Christmas image-to-ASCII generator."""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path
from typing import Sequence

from PIL import Image

from .core import (
    ASCII_RAMPS,
    DEFAULT_WEB_BG,
    DEFAULT_WEB_FG,
    DEFAULT_WISH,
    create_demo_christmas_image,
    render_christmas_card,
    render_christmas_html,
)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Convert an image into ASCII art with a festive Christmas wish."
    )
    parser.add_argument(
        "image_path",
        nargs="?",
        help="Path to the input image (e.g. photo.jpg, tree.png). Optional if --demo is used.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Render a built-in festive Christmas tree image instead of a file.",
    )
    parser.add_argument(
        "-w",
        "--width",
        type=int,
        default=None,
        help="Target width in characters (default: 80 for terminal, 220 for --web/--html).",
    )
    parser.add_argument(
        "--aspect-ratio",
        type=float,
        default=0.55,
        help="Vertical aspect ratio correction for terminal fonts (default: 0.55).",
    )
    parser.add_argument(
        "--ramp",
        choices=sorted(ASCII_RAMPS.keys()),
        default="detailed",
        help="ASCII character ramp preset (default: detailed).",
    )
    parser.add_argument(
        "--contrast",
        type=float,
        default=1.2,
        help="Contrast multiplier applied after autocontrast (default: 1.2).",
    )
    parser.add_argument(
        "--invert",
        action="store_true",
        help="Invert brightness mapping (useful for light terminal backgrounds).",
    )
    parser.add_argument(
        "--color",
        action="store_true",
        help="Render with 24-bit ANSI true-color escape codes.",
    )
    parser.add_argument(
        "--wish",
        default=DEFAULT_WISH,
        help="Custom Christmas wish message.",
    )
    parser.add_argument(
        "--to",
        dest="recipient",
        default=None,
        help="Recipient name for the Christmas wish.",
    )
    parser.add_argument(
        "--from",
        dest="sender",
        default=None,
        help="Sender name for the Christmas wish.",
    )
    parser.add_argument(
        "--no-border",
        action="store_true",
        help="Print the wish without a decorative ASCII border.",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Render as an HTML page (gray-blue background, off-blue text) and open in the browser.",
    )
    parser.add_argument(
        "--html",
        action="store_true",
        help="Render as an HTML page without automatically opening the browser.",
    )
    parser.add_argument(
        "--bg-color",
        default=DEFAULT_WEB_BG,
        help=f"HTML background color (default: {DEFAULT_WEB_BG}).",
    )
    parser.add_argument(
        "--fg-color",
        default=DEFAULT_WEB_FG,
        help=f"HTML character color (default: {DEFAULT_WEB_FG}).",
    )
    parser.add_argument(
        "--no-animate",
        action="store_true",
        help="Disable subtle random character movement in HTML output.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Optional output file path to save the rendered ASCII art or HTML.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.demo and not args.image_path:
        parser.error("Provide an image_path or pass --demo to render a sample Christmas tree.")

    if args.demo:
        image = create_demo_christmas_image()
    else:
        path = Path(args.image_path)
        if not path.is_file():
            print(f"Error: Image file not found: {path}", file=sys.stderr)
            return 1
        with Image.open(path) as opened:
            image = opened.copy()

    is_html_output = args.web or args.html or (args.output is not None and args.output.suffix.lower() in {".html", ".htm"})
    width = args.width if args.width is not None else (220 if is_html_output else 80)

    if is_html_output:
        rendered_html = render_christmas_html(
            image=image,
            width=width,
            aspect_ratio=args.aspect_ratio,
            ramp_name=args.ramp,
            invert=args.invert,
            color=args.color,
            wish=args.wish,
            recipient=args.recipient,
            sender=args.sender,
            border=not args.no_border,
            bg_color=args.bg_color,
            fg_color=args.fg_color,
            contrast=args.contrast,
            animate=not args.no_animate,
        )
        out_path = args.output or Path("christmas_ascii.html")
        out_path.write_text(rendered_html, encoding="utf-8")
        print(f"Saved Christmas ASCII HTML to {out_path}")
        if args.web:
            webbrowser.open(out_path.resolve().as_uri())
        return 0

    rendered = render_christmas_card(
        image=image,
        width=width,
        aspect_ratio=args.aspect_ratio,
        ramp_name=args.ramp,
        invert=args.invert,
        color=args.color,
        wish=args.wish,
        recipient=args.recipient,
        sender=args.sender,
        border=not args.no_border,
        contrast=args.contrast,
    )

    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
        print(f"Saved Christmas ASCII art to {args.output}")
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(rendered)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
