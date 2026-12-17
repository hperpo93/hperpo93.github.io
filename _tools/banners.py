#!/usr/bin/env python3
"""Make the 1200x630 sharing banners in assets/social/: one per post, plus default.png. Needs google-chrome.

Run it from anywhere after adding a post. It also adds the `image:` block to a post that has none.
Existing banners are kept; pass --all to make every one again."""
import html, re, struct, subprocess, sys, tempfile, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets/social"
ICON = (ROOT / "assets/icon.svg").read_text()
PAGE = """<!doctype html><meta charset="utf-8"><style>
*{{box-sizing:border-box}} body{{margin:0;width:1200px;height:630px;background:#fff;color:#18202c;overflow:hidden;
font-family:Inter,"DejaVu Sans",sans-serif;padding:72px 80px;display:flex;flex-direction:column;justify-content:space-between;
border-left:20px solid #1d5fd1}}
.top{{display:flex;align-items:center;gap:24px;font-weight:700;font-size:30px;letter-spacing:.04em}} .top svg{{width:68px;height:68px}}
h1{{margin:0;font-size:{size}px;line-height:1.15;letter-spacing:-.02em;text-wrap:balance}} .foot{{font-size:27px;color:#677080}}
</style><div class="top">{icon}<span>HIPOLITO PERPO</span></div><h1>{title}</h1><div class="foot">{foot}</div>"""


def trim(path, height):
    """Keep the top rows of a PNG. Chrome draws less than the window it is given, so the window is made taller."""
    data, pos, head, body = path.read_bytes(), 8, b"", b""
    while pos < len(data):
        size, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + size]
        head, body = (chunk if kind == b"IHDR" else head), (body + chunk if kind == b"IDAT" else body)
        pos += size + 12
    width, _, depth, colour = struct.unpack(">IIBB", head[:10])
    row = 1 + width * depth * {2: 3, 6: 4}[colour] // 8
    parts = ((b"IHDR", struct.pack(">II", width, height) + head[8:]),
             (b"IDAT", zlib.compress(zlib.decompress(body)[:row * height], 9)), (b"IEND", b""))
    path.write_bytes(data[:8] + b"".join(struct.pack(">I", len(c)) + k + c + struct.pack(">I", zlib.crc32(k + c)) for k, c in parts))


def banner(name, title, foot):
    out = OUT / f"{name}.png"
    if out.exists() and "--all" not in sys.argv:
        return
    size = 84 if len(title) < 28 else 72
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "b.html"
        page.write_text(PAGE.format(icon=ICON, title=html.escape(title), foot=html.escape(foot), size=size))
        subprocess.run(["google-chrome", "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--window-size=1200,830", f"--screenshot={out}", page.as_uri()], check=True, capture_output=True)
    trim(out, 630)
    print("made", out.relative_to(ROOT))


OUT.mkdir(parents=True, exist_ok=True)
banner("default", "Notes on running real servers with AI agents", "hperpo93.github.io")
for post in sorted((ROOT / "_posts").glob("*.md")):
    slug, text = post.stem[11:], post.read_text()
    title = re.search(r'^title:\s*"?(.*?)"?\s*$', text, re.M)[1]
    banner(slug, title, "hperpo93.github.io")
    front, body = text.split("\n---\n", 1)
    if not re.search(r"^image:", front, re.M):
        alt = title.replace('"', "'")
        front += f'\nimage:\n  path: /assets/social/{slug}.png\n  width: 1200\n  height: 630\n  alt: "{alt}"'
        post.write_text(front + "\n---\n" + body)
