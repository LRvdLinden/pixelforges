"""Maakt de PixelForges YouTube-set (kanaalbanner, profielfoto, watermerk, thumbnails).

Raakt brand/export niet aan; schrijft naar social/pixelforges-youtube-<datum>/nl/.

Gebruik (vanuit de repo-root):
    python brand/render_youtube.py                       # hele set
    python brand/render_youtube.py --thumb "Nieuwe" "website live." [bestandsnaam]
        maakt één extra thumbnail met je eigen kop (regel 1 wit, regel 2 lime)
"""
import asyncio
import io
import json
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = (ROOT / "brand" / "templates" / "banner.html").as_uri()
DATE = "2026-12-08"
OUT = ROOT / "social" / f"pixelforges-youtube-{DATE}" / "nl"

# (bestandsnaam, type, breedte, hoogte, transparant, extra query)
SET = [
    ("youtube-kanaalbanner-2560x1440", "youtube-banner", 2560, 1440, False, ""),
    ("youtube-profielfoto-800x800", "profile-lime", 800, 800, False, ""),
    ("youtube-watermerk-150x150", "youtube-watermark", 150, 150, True, ""),
    ("youtube-thumbnail-voorbeeld-1280x720", "youtube-thumb", 1280, 720, False, ""),
    ("youtube-thumbnail-leeg-1280x720", "youtube-thumb", 1280, 720, False, "&t1=&t2="),
]


async def shoot(browser, data, kind, w, h, transparent=False, extra=""):
    ctx = await browser.new_context(device_scale_factor=1, viewport={"width": w, "height": h})
    page = await ctx.new_page()
    await page.add_init_script(f"window.DATA = {json.dumps(data, ensure_ascii=False)};")
    await page.goto(f"{TEMPLATE}?type={kind}&w={w}&h={h}{'&transparent=1' if transparent else ''}{extra}")
    await page.evaluate("window.__ready")
    await page.wait_for_timeout(150)
    png = await page.screenshot(omit_background=transparent, type="png")
    await ctx.close()
    return png


def save(png, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.open(io.BytesIO(png)).save(path, "PNG", optimize=True)
    print("✓", path.relative_to(ROOT), f"{path.stat().st_size // 1024} KB")


async def main():
    data = json.loads((ROOT / "site" / "content.json").read_text(encoding="utf-8"))
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--allow-file-access-from-files", "--no-sandbox"])
        if "--thumb" in sys.argv:
            i = sys.argv.index("--thumb")
            t1, t2 = sys.argv[i + 1], sys.argv[i + 2]
            name = sys.argv[i + 3] if len(sys.argv) > i + 3 else "youtube-thumbnail-1280x720"
            png = await shoot(browser, data, "youtube-thumb", 1280, 720, extra=f"&t1={quote(t1)}&t2={quote(t2)}")
            save(png, OUT / f"{name}.png")
        else:
            for name, kind, w, h, tr, extra in SET:
                save(await shoot(browser, data, kind, w, h, tr, extra), OUT / f"{name}.png")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
