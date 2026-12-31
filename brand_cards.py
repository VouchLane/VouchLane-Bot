"""Locally rendered Telegram covers, shared by items from the same brand."""
from collections import OrderedDict
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import re
import unicodedata

from aiogram.types import BufferedInputFile
from PIL import Image, ImageDraw, ImageFont

import theme

_DIR = Path(__file__).parent / "banners"
_MARKS = json.loads((_DIR / "marks.json").read_text())
_ALIASES = {
    "apple music": "applemusic", "microsoft office": "microsoft", "office": "microsoft",
    "amazon prime": "primevideo", "prime video": "primevideo", "hot mail": "microsoftoutlook",
    "hotmail": "microsoftoutlook", "outlook": "microsoftoutlook", "edx": "edx",
    "eleven reader": "elevenlabs", "elevenlabs": "elevenlabs", "jetbrains": "jetbrains",
    "unity": "unity", "scribd": "scribd", "nord vpn": "nordvpn", "express vpn": "expressvpn",
    "proton vpn": "protonvpn", "codex": "openai", "veo 3": "google",
}
_WORDMARKS = {"capcut": "CapCut", "grok": "Grok", "gana": "Gaana", "gaana": "Gaana",
              "ilovepdf": "iLovePDF", "pdf go": "PDF Go", "pocket fm": "Pocket FM",
              "muse ai": "Muse AI", "pop vpn": "Pop VPN", "hma": "HMA"}
_ids = OrderedDict()


def identity(p):
    name = unicodedata.normalize("NFKC", str(p.get("name") or "")).strip()
    lower = name.lower()
    slug = next((v for k, v in _ALIASES.items() if re.search(r"(?<!\w)" + re.escape(k) + r"(?![a-z])", lower)), None)
    slug = slug or theme.simpleicons_slug({"name": name})
    if slug in _MARKS:
        title = {"openai": "ChatGPT" if theme.chatgpt_brand(p) else "OpenAI",
                 "googlegemini": "Gemini", "microsoftoutlook": "Outlook"}.get(slug, _MARKS[slug][2])
        return slug, title
    for key, title in _WORDMARKS.items():
        if key in lower:
            return "", title
    words = re.findall(r"[a-zA-Z0-9]+", name)
    return "", (words[0][:16] if words else "VouchLane")


def badge(p):
    title = identity(p)[1]
    char = title[0].upper()
    return chr(0x24B6 + ord(char) - 65) if "A" <= char <= "Z" else "◇"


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
    if slug:
        i, color, _ = _MARKS[slug]
        x, y = i % 8 * 144, i // 8 * 144
        mask = _sheet().crop((x, y, x+144, y+144)).getchannel("A").resize((114,114), Image.Resampling.LANCZOS)
        if sum(bytes.fromhex(color)) > 605:
            color = "0B392D"
        image.paste("#" + color, (97, 85, 211, 199), mask)
    else:
        initials = "".join(re.findall(r"[A-Z]", title))[:2] or title[:1].upper()
        draw.text((153, 135), initials, font=_font(80), fill="#105448", anchor="mm", stroke_width=2)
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
