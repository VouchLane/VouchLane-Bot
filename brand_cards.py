"""Locally rendered Telegram covers, shared by items from the same brand."""
from collections import OrderedDict
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import unicodedata

from aiogram.types import BufferedInputFile
from PIL import Image, ImageDraw, ImageFont

import theme
import premium

_DIR = Path(__file__).parent / "banners"
_MARKS = json.loads((_DIR / "marks.json").read_text())
_LABELS = {
    "elevenreader": "ElevenReader", "elevenlabs": "ElevenLabs",
    "capcut": "CapCut", "grok": "Grok", "gaana": "Gaana", "ilovepdf": "iLovePDF",
    "pdf2go": "PDF2Go", "pocketfm": "Pocket FM", "muse": "Muse AI", "popvpn": "PopVPN",
    "hma": "HMA", "gemini": "Gemini", "microsoftoutlook": "Outlook", "codex": "Codex",
}
_ids = OrderedDict()


def identity(p):
    name = unicodedata.normalize("NFKC", str(p.get("name") or "")).strip()
    keyword = theme.brand_keyword(p)
    slug = theme.BRAND_KEYS.get(keyword) or theme.simpleicons_slug({"name": name})
    if slug in premium.BRAND_SHEET or slug in _MARKS:
        title = _LABELS.get(slug) or (_MARKS[slug][2] if slug in _MARKS else slug.title())
        return slug, "ChatGPT" if keyword == "chatgpt" else title
    return "", name[:16] or "VouchLane"


@lru_cache(maxsize=1)
def _sheet():
    return Image.open(_DIR / "marks.png").convert("RGBA")


def _font(size):
    return ImageFont.load_default(size=size)


@lru_cache(maxsize=120)
def _cover(slug, title):
    image = Image.new("RGB", (900, 284), "#062d27")
    draw = ImageDraw.Draw(image)
    for x in range(470, 1150, 17):
        draw.ellipse((x, -195, x+540, 415), outline="#165447", width=1)
    draw.rounded_rectangle((63, 51, 245, 233), radius=49, fill="#fffdf5")
    if slug in premium.BRAND_SHEET:
        logo = premium.brand_tile(slug).resize((144,144), Image.Resampling.LANCZOS)
        image.paste(logo, (82, 70), logo)
    elif slug:
        i, color, _ = _MARKS[slug]
        x, y = i % 8 * 144, i // 8 * 144
        mask = _sheet().crop((x, y, x+144, y+144)).getchannel("A").resize((114,114), Image.Resampling.LANCZOS)
        if sum(bytes.fromhex(color)) > 605:
            color = "0B392D"
        image.paste("#" + color, (97, 85, 211, 199), mask)
    else:
        generic = premium.tile("navigation", "product").resize((124,124), Image.Resampling.LANCZOS)
        image.paste(generic, (92, 80), generic)
    draw.text((291, 71), "V O U C H L A N E", font=_font(24), fill="#F2D289")
    size = 65
    while size > 26 and draw.textlength(title, font=_font(size)) > 538:
        size -= 3
    draw.text((290, 138), title, font=_font(size), fill="#FFFDF3", anchor="lm", stroke_width=1)
    draw.rounded_rectangle((293, 207, 384, 211), radius=2, fill="#EEC272")
    out = BytesIO()
    image.save(out, "JPEG", quality=90)
    return out.getvalue()


class Cover(BufferedInputFile):
    def __init__(self, identity):
        self.identity = identity
        super().__init__(_cover(*identity), filename="product.jpg")


def photo(p):
    key = identity(p)
    return _ids.get(key) or Cover(key)


def remember(src, file_id):
    if isinstance(src, Cover):
        _ids[src.identity] = file_id
        if len(_ids) > 256:
            _ids.popitem(last=False)


def forget(file_id):
    for key, saved in list(_ids.items()):
        if saved == file_id:
            del _ids[key]
