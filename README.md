# Christmas Image to ASCII Art Generator

A Python CLI and dynamic web app that converts images into high-clarity ASCII art paired with a festive Christmas wish card.

## Project Structure

```text
img-ascii/
├── src/
│   └── img_ascii/
│       ├── __init__.py        # Public package exports
│       ├── core.py            # Image-to-ASCII conversion, wish formatting & HTML rendering
│       ├── cli.py             # CLI entry point
│       ├── server.py          # Dynamic HTTP server (/ and /api/render)
│       └── static/
│           └── index.html     # Web UI (upload, circular loader, animated canvas, settings modal)
├── tests/
│   ├── test_core.py
│   └── test_server.py
├── examples/                  # Sample input image and rendered HTML outputs
├── Dockerfile
├── fly.toml
├── Procfile
├── pyproject.toml
└── requirements.txt
```

## Setup

```bash
pip install -r requirements.txt
```

## Dynamic Web App (Upload & Render Live)

Start the local web server:

```powershell
$env:PYTHONPATH = "src"
python -m img_ascii.server --port 8000
```

Then open http://127.0.0.1:8000 in your browser to upload any photo, see the circular processing loader, and view the animated ASCII art with a gray-blue background (`#4a5b6c`) and off-blue characters (`#d4e4f7`).

## Usage (CLI)

Render the built-in Christmas tree demo:

```powershell
$env:PYTHONPATH = "src"
python -m img_ascii.cli --demo
```

Render an image in your browser:

```powershell
$env:PYTHONPATH = "src"
python -m img_ascii.cli examples/chiranjbi.jpg --web --to "Alice" --from "Bob"
```

### CLI Options

- `--demo`: Render a built-in Christmas tree image instead of an input file.
- `-w, --width`: Output width in characters (default: `80` for terminal, `220` for `--web`/`--html`).
- `--aspect-ratio`: Font aspect ratio correction (default: `0.55`).
- `--ramp`: Character palette (`detailed`, `standard`, `blocks`).
- `--contrast`: Contrast multiplier applied after autocontrast (default: `1.2`).
- `--invert`: Invert brightness mapping for light backgrounds.
- `--color`: Enable 24-bit ANSI true-color output (or inline RGB colors in HTML).
- `--wish`: Custom Christmas wish message.
- `--to`: Recipient name.
- `--from`: Sender name.
- `--no-border`: Omit the decorative ASCII border around the wish.
- `--web`: Render as an HTML page and open it in your default browser.
- `--html`: Render as an HTML page without opening the browser.
- `--no-animate`: Disable subtle random character movement in HTML output.
- `--bg-color`: HTML background color (default: `#4a5b6c`).
- `--fg-color`: HTML character color (default: `#d4e4f7`).
- `-o, --output`: Write output to a file (`.html` automatically generates HTML).

## Running Tests

```bash
python -m unittest discover -s tests -v
```
