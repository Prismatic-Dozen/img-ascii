"""Core image-to-ASCII conversion and Christmas card rendering."""

from __future__ import annotations

import html
import json
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ASCII_RAMPS = {
    "standard": " .:-=+*#%@",
    "detailed": " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
    "blocks": " ░▒▓█",
}

DEFAULT_WISH = (
    "Merry Christmas & Happy New Year! "
    "Wishing you warmth, joy, and bright moments!"
)

ANSI_RESET = "\033[0m"
ANSI_RED = "\033[38;2;220;50;47m"
ANSI_GREEN = "\033[38;2;46;160;67m"
ANSI_GOLD = "\033[38;2;255;215;0m"
ANSI_WHITE = "\033[38;2;245;245;245m"

DEFAULT_WEB_BG = "#4a5b6c"  # Gray-blue background
DEFAULT_WEB_FG = "#d4e4f7"  # Off-blue character color


def resize_for_ascii(
    image: Image.Image,
    width: int = 80,
    aspect_ratio: float = 0.55,
) -> Image.Image:
    """Resize an image to target character width while correcting for font aspect ratio."""
    if width <= 0:
        raise ValueError("width must be a positive integer")
    if aspect_ratio <= 0:
        raise ValueError("aspect_ratio must be positive")

    orig_width, orig_height = image.size
    if orig_width == 0 or orig_height == 0:
        raise ValueError("image must have non-zero dimensions")

    target_height = max(1, int((orig_height / orig_width) * width * aspect_ratio))
    return image.resize((width, target_height), Image.Resampling.LANCZOS)


def pixel_to_ascii_char(luminance: int, ramp: str, invert: bool = False) -> str:
    """Map a 0..255 luminance value to a character in the given ASCII ramp."""
    if not ramp:
        raise ValueError("ASCII ramp must not be empty")
    value = 255 - luminance if invert else luminance
    index = int((value / 255) * (len(ramp) - 1))
    return ramp[index]


def _get_pixels(image: Image.Image) -> list:
    """Return flattened pixel data, compatible with Pillow <14 and >=14."""
    if hasattr(image, "get_flattened_data"):
        return list(image.get_flattened_data())
    return list(image.getdata())


def prepare_pixel_data(
    image: Image.Image,
    width: int,
    aspect_ratio: float,
    ramp_name: str,
    contrast: float = 1.2,
) -> tuple[str, int, int, list[tuple[int, int, int]], list[int]]:
    """Resize image and return ramp, dimensions, RGB pixels, and contrast-enhanced luminance."""
    if ramp_name not in ASCII_RAMPS:
        raise ValueError(f"Unknown ramp '{ramp_name}'. Choose from: {', '.join(ASCII_RAMPS)}")
    if contrast <= 0:
        raise ValueError("contrast must be positive")

    ramp = ASCII_RAMPS[ramp_name]
    oriented = ImageOps.exif_transpose(image)
    resized = resize_for_ascii(oriented, width=width, aspect_ratio=aspect_ratio)
    rgb_image = resized.convert("RGB")
    gray_image = resized.convert("L").filter(
        ImageFilter.UnsharpMask(radius=1.2, percent=140, threshold=2)
    )
    gray_image = ImageOps.autocontrast(gray_image, cutoff=1)
    if contrast != 1.0:
        gray_image = ImageEnhance.Contrast(gray_image).enhance(contrast)

    w, h = resized.size
    return ramp, w, h, _get_pixels(rgb_image), _get_pixels(gray_image)


def image_to_ascii(
    image: Image.Image,
    width: int = 80,
    aspect_ratio: float = 0.55,
    ramp_name: str = "detailed",
    invert: bool = False,
    color: bool = False,
    contrast: float = 1.2,
) -> str:
    """Convert a PIL Image into a multi-line ASCII art string."""
    ramp, w, h, rgb_pixels, gray_pixels = prepare_pixel_data(
        image=image,
        width=width,
        aspect_ratio=aspect_ratio,
        ramp_name=ramp_name,
        contrast=contrast,
    )

    lines: list[str] = []
    for y in range(h):
        row_chars: list[str] = []
        row_offset = y * w
        for x in range(w):
            lum = gray_pixels[row_offset + x]
            ch = pixel_to_ascii_char(lum, ramp, invert=invert)
            if color:
                r, g, b = rgb_pixels[row_offset + x]
                row_chars.append(f"\033[38;2;{r};{g};{b}m{ch}")
            else:
                row_chars.append(ch)
        line = "".join(row_chars)
        if color:
            line += ANSI_RESET
        lines.append(line)

    return "\n".join(lines)


def _wrap_text(text: str, max_width: int) -> list[str]:
    """Word-wrap text to fit within max_width characters."""
    words = text.split()
    if not words:
        return [""]

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        if len(current) + 1 + len(word) <= max_width:
            current += f" {word}"
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def format_christmas_wish(
    wish: str = DEFAULT_WISH,
    recipient: str | None = None,
    sender: str | None = None,
    width: int = 80,
    color: bool = False,
    border: bool = True,
) -> str:
    """Format a festive Christmas wish banner."""
    inner_width = max(36, min(width, 100) - 4)
    body_lines: list[str] = []

    if recipient:
        body_lines.append(f"Dear {recipient},")
        body_lines.append("")

    body_lines.extend(_wrap_text(wish, inner_width - 2))

    if sender:
        body_lines.append("")
        body_lines.append(f"With warm wishes, {sender}")

    if not border:
        text = "\n".join(body_lines)
        return f"{ANSI_GOLD}{text}{ANSI_RESET}" if color else text

    top_ornaments = "* ~ * ~ * MERRY CHRISTMAS * ~ * ~ *"
    bottom_ornaments = "* ~ * ~ * ~ * ~ * ~ * ~ * ~ * ~ * ~ *"
    box_width = max(inner_width, len(top_ornaments) + 2, max(len(l) for l in body_lines) + 2)

    horiz = "=" * box_width
    header = top_ornaments.center(box_width)
    footer = bottom_ornaments[:box_width].center(box_width)

    out: list[str] = []
    if color:
        out.append(f"{ANSI_RED}+{horiz}+{ANSI_RESET}")
        out.append(f"{ANSI_RED}|{ANSI_GOLD}{header}{ANSI_RED}|{ANSI_RESET}")
        out.append(f"{ANSI_RED}|{ANSI_GREEN}{'-' * box_width}{ANSI_RED}|{ANSI_RESET}")
        for line in body_lines:
            padded = line.center(box_width)
            out.append(f"{ANSI_RED}|{ANSI_WHITE}{padded}{ANSI_RED}|{ANSI_RESET}")
        out.append(f"{ANSI_RED}|{ANSI_GREEN}{footer}{ANSI_RED}|{ANSI_RESET}")
        out.append(f"{ANSI_RED}+{horiz}+{ANSI_RESET}")
    else:
        out.append(f"+{horiz}+")
        out.append(f"|{header}|")
        out.append(f"|{'-' * box_width}|")
        for line in body_lines:
            padded = line.center(box_width)
            out.append(f"|{padded}|")
        out.append(f"|{footer}|")
        out.append(f"+{horiz}+")

    return "\n".join(out)


def create_demo_christmas_image(size: tuple[int, int] = (240, 180)) -> Image.Image:
    """Generate a simple festive Christmas tree image for --demo mode."""
    w, h = size
    img = Image.new("RGB", (w, h), (10, 18, 40))
    draw = ImageDraw.Draw(img)

    draw.rectangle([(0, int(h * 0.82)), (w, h)], fill=(235, 242, 255))

    cx = w // 2
    tiers = [
        (int(h * 0.16), int(h * 0.40), int(w * 0.16)),
        (int(h * 0.30), int(h * 0.58), int(w * 0.25)),
        (int(h * 0.46), int(h * 0.78), int(w * 0.34)),
    ]
    for top_y, bot_y, half_w in tiers:
        draw.polygon([(cx, top_y), (cx - half_w, bot_y), (cx + half_w, bot_y)], fill=(24, 130, 58))

    trunk_w = max(8, w // 14)
    draw.rectangle(
        [(cx - trunk_w // 2, int(h * 0.78)), (cx + trunk_w // 2, int(h * 0.86))],
        fill=(110, 62, 30),
    )

    star_r = max(6, w // 24)
    star_cy = int(h * 0.12)
    draw.ellipse(
        [(cx - star_r, star_cy - star_r), (cx + star_r, star_cy + star_r)],
        fill=(255, 215, 0),
    )

    ornaments = [
        (cx - 14, int(h * 0.34), (225, 45, 55)),
        (cx + 12, int(h * 0.37), (255, 210, 40)),
        (cx - 24, int(h * 0.52), (65, 165, 245)),
        (cx + 22, int(h * 0.50), (225, 45, 55)),
        (cx - 32, int(h * 0.69), (255, 210, 40)),
        (cx + 6, int(h * 0.66), (225, 45, 55)),
        (cx + 34, int(h * 0.71), (65, 165, 245)),
    ]
    r = max(3, w // 48)
    for ox, oy, col in ornaments:
        draw.ellipse([(ox - r, oy - r), (ox + r, oy + r)], fill=col)

    snow_points = [
        (25, 25), (55, 45), (195, 30), (215, 65), (35, 95), (205, 110), (70, 20), (170, 50)
    ]
    for sx, sy in snow_points:
        px = int(sx * w / 240)
        py = int(sy * h / 180)
        draw.ellipse([(px - 2, py - 2), (px + 2, py + 2)], fill=(255, 255, 255))

    return img


def render_christmas_card(
    image: Image.Image,
    width: int = 80,
    aspect_ratio: float = 0.55,
    ramp_name: str = "detailed",
    invert: bool = False,
    color: bool = False,
    wish: str = DEFAULT_WISH,
    recipient: str | None = None,
    sender: str | None = None,
    border: bool = True,
    contrast: float = 1.2,
) -> str:
    """Render an image as ASCII art paired with a Christmas wish card."""
    art = image_to_ascii(
        image=image,
        width=width,
        aspect_ratio=aspect_ratio,
        ramp_name=ramp_name,
        invert=invert,
        color=color,
        contrast=contrast,
    )
    banner = format_christmas_wish(
        wish=wish,
        recipient=recipient,
        sender=sender,
        width=width,
        color=color,
        border=border,
    )
    return f"{art}\n\n{banner}"


def image_to_html_pre(
    image: Image.Image,
    width: int = 80,
    aspect_ratio: float = 0.55,
    ramp_name: str = "detailed",
    invert: bool = False,
    color: bool = False,
    contrast: float = 1.2,
) -> str:
    """Convert a PIL Image into HTML-safe ASCII art lines (optionally with inline RGB spans)."""
    ramp, w, h, rgb_pixels, gray_pixels = prepare_pixel_data(
        image=image,
        width=width,
        aspect_ratio=aspect_ratio,
        ramp_name=ramp_name,
        contrast=contrast,
    )

    lines: list[str] = []
    for y in range(h):
        row_parts: list[str] = []
        row_offset = y * w
        for x in range(w):
            lum = gray_pixels[row_offset + x]
            ch = html.escape(pixel_to_ascii_char(lum, ramp, invert=invert))
            if color:
                r, g, b = rgb_pixels[row_offset + x]
                row_parts.append(f'<span style="color:rgb({r},{g},{b})">{ch}</span>')
            else:
                row_parts.append(ch)
        lines.append("".join(row_parts))

    return "\n".join(lines)


def render_christmas_html(
    image: Image.Image,
    width: int = 220,
    aspect_ratio: float = 0.55,
    ramp_name: str = "detailed",
    invert: bool = False,
    color: bool = False,
    wish: str = DEFAULT_WISH,
    recipient: str | None = None,
    sender: str | None = None,
    border: bool = True,
    bg_color: str = DEFAULT_WEB_BG,
    fg_color: str = DEFAULT_WEB_FG,
    contrast: float = 1.25,
    animate: bool = True,
) -> str:
    """Render an image as high-clarity ASCII art with subtle random per-character movement."""
    ascii_text = image_to_ascii(
        image=image,
        width=width,
        aspect_ratio=aspect_ratio,
        ramp_name=ramp_name,
        invert=invert,
        color=False,
        contrast=contrast,
    )
    ascii_lines = ascii_text.splitlines()

    color_rows_json = "null"
    if color:
        _, w, h, rgb_pixels, _ = prepare_pixel_data(
            image=image,
            width=width,
            aspect_ratio=aspect_ratio,
            ramp_name=ramp_name,
            contrast=contrast,
        )
        color_rows = [
            [f"rgb({rgb_pixels[y * w + x][0]},{rgb_pixels[y * w + x][1]},{rgb_pixels[y * w + x][2]})" for x in range(w)]
            for y in range(h)
        ]
        color_rows_json = json.dumps(color_rows)

    wish_text = format_christmas_wish(
        wish=wish,
        recipient=recipient,
        sender=sender,
        width=min(width, 90),
        color=False,
        border=border,
    )
    wish_html = html.escape(wish_text)
    ascii_fallback_html = html.escape(ascii_text)
    lines_json = json.dumps(ascii_lines)
    safe_bg = html.escape(bg_color, quote=True)
    safe_fg = html.escape(fg_color, quote=True)
    animate_js = "true" if animate else "false"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Christmas ASCII Art</title>
  <style>
    :root {{
      --bg-color: {safe_bg};
      --fg-color: {safe_fg};
    }}
    * {{
      box-sizing: border-box;
    }}
    body {{
      margin: 0;
      height: 100vh;
      height: 100dvh;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 0.75rem;
      background-color: var(--bg-color);
      color: var(--fg-color);
      font-family: "Cascadia Mono", "Fira Code", Consolas, "Courier New", monospace;
    }}
    .card {{
      background-color: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(212, 228, 247, 0.25);
      border-radius: 12px;
      padding: 0.85rem 1rem;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.28);
      max-width: calc(100vw - 1rem);
      max-height: calc(100vh - 1rem);
      max-height: calc(100dvh - 1rem);
      overflow: hidden;
      display: flex;
      flex-direction: column;
      align-items: center;
    }}
    #ascii-canvas {{
      display: block;
      flex-shrink: 0;
    }}
    .wish {{
      margin: 0.65rem 0 0 0;
      color: var(--fg-color);
      font-family: inherit;
      font-size: clamp(7px, 1.8vw, 13px);
      line-height: 1.25;
      white-space: pre;
      max-width: 100%;
      overflow: hidden;
    }}
  </style>
</head>
<body>
  <main class="card">
    <canvas id="ascii-canvas" aria-label="Christmas ASCII Art"></canvas>
    <noscript><pre style="display:block">{ascii_fallback_html}</pre></noscript>
    <pre class="wish" id="wish-output">{wish_html}</pre>
  </main>
  <script>
    (function () {{
      const lines = {lines_json};
      const colorRows = {color_rows_json};
      const fgColor = {json.dumps(fg_color)};
      const animate = {animate_js};
      const canvas = document.getElementById("ascii-canvas");
      const wishEl = document.getElementById("wish-output");
      const ctx = canvas.getContext("2d");

      const rows = lines.length;
      const cols = rows > 0 ? lines[0].length : 0;
      const fontSize = 11;
      const fontSpec = fontSize + 'px "Cascadia Mono", "Fira Code", Consolas, "Courier New", monospace';
      ctx.font = fontSpec;

      const charW = Math.max(6, ctx.measureText("M").width);
      const lineH = charW / 0.55;
      const pad = 8;
      const logicalW = Math.ceil(cols * charW + pad * 2);
      const logicalH = Math.ceil(rows * lineH + pad * 2);
      const dpr = Math.min(window.devicePixelRatio || 1, 2);

      canvas.width = logicalW * dpr;
      canvas.height = logicalH * dpr;

      function fitCanvas() {{
        const vw = document.documentElement.clientWidth || window.innerWidth;
        const vh = document.documentElement.clientHeight || window.innerHeight;
        const isMobile = vw <= 640;
        const wishH = wishEl.offsetHeight || 70;
        const availW = Math.max(120, vw - (isMobile ? 28 : 64));
        const availH = Math.max(120, vh - wishH - (isMobile ? 42 : 72));
        const scale = Math.min(availW / logicalW, availH / logicalH);
        canvas.style.width = Math.max(1, Math.floor(logicalW * scale)) + "px";
        canvas.style.height = Math.max(1, Math.floor(logicalH * scale)) + "px";
        canvas.style.aspectRatio = logicalW + " / " + logicalH;
      }}
      window.addEventListener("resize", fitCanvas);
      window.addEventListener("orientationchange", fitCanvas);
      fitCanvas();

      const cells = [];
      for (let y = 0; y < rows; y++) {{
        const line = lines[y];
        for (let x = 0; x < line.length; x++) {{
          const ch = line[x];
          if (ch === " ") continue;
          cells.push({{
            ch,
            bx: pad + x * charW,
            by: pad + y * lineH,
            px: Math.random() * Math.PI * 2,
            py: Math.random() * Math.PI * 2,
            sx: 1.5 + Math.random() * 2.5,
            sy: 1.5 + Math.random() * 2.5,
            amp: 0.45 + Math.random() * 0.55,
            col: colorRows ? colorRows[y][x] : fgColor
          }});
        }}
      }}

      function drawFrame(now) {{
        const t = now * 0.001;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, logicalW, logicalH);
        ctx.font = fontSpec;
        ctx.textBaseline = "top";
        if (!colorRows) ctx.fillStyle = fgColor;

        for (let i = 0; i < cells.length; i++) {{
          const c = cells[i];
          if (colorRows) ctx.fillStyle = c.col;
          let dx = 0;
          let dy = 0;
          if (animate) {{
            dx = Math.sin(t * c.sx + c.px) * c.amp + (Math.random() - 0.5) * 0.35;
            dy = Math.cos(t * c.sy + c.py) * c.amp + (Math.random() - 0.5) * 0.35;
          }}
          ctx.fillText(c.ch, c.bx + dx, c.by + dy);
        }}

        if (animate) {{
          requestAnimationFrame(drawFrame);
        }}
      }}

      requestAnimationFrame(drawFrame);
    }})();
  </script>
</body>
</html>
"""
