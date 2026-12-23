"""Christmas image-to-ASCII art generator package."""

from .core import (
    ASCII_RAMPS,
    DEFAULT_WEB_BG,
    DEFAULT_WEB_FG,
    DEFAULT_WISH,
    create_demo_christmas_image,
    format_christmas_wish,
    image_to_ascii,
    image_to_html_pre,
    pixel_to_ascii_char,
    render_christmas_card,
    render_christmas_html,
    resize_for_ascii,
)

__all__ = [
    "ASCII_RAMPS",
    "DEFAULT_WEB_BG",
    "DEFAULT_WEB_FG",
    "DEFAULT_WISH",
    "create_demo_christmas_image",
    "format_christmas_wish",
    "image_to_ascii",
    "image_to_html_pre",
    "pixel_to_ascii_char",
    "render_christmas_card",
    "render_christmas_html",
    "resize_for_ascii",
]
