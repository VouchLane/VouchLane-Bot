"""Provision the store's two Telegram custom emoji sets using the Bot API."""
import asyncio
import hashlib
import json
import logging
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import BufferedInputFile, InputSticker
from PIL import Image

import theme

log = logging.getLogger("vouchlane.icons")
DIR = Path(__file__).parent / "banners"
NAMES = {kind: json.loads((DIR / f"{kind}.json").read_text()) for kind in ("brands", "navigation")}
# Each sticker position is bound to its key by the versioned atlas, never by
# the order returned for an unrelated third-party pack.
GLYPHS = {"back": "⬅️", "prev": "◀️", "next": "▶️", "grid": "🔲", "list": "📋",
          "category": "📚", "website": "🌐", "api": "💻", "language": "🌍",
          "product": "🎟️", "stop": "🔕", "cancel": "❌", "check": "✅"}


@lru_cache(maxsize=2)
def sheet(kind):
    return Image.open(DIR / f"{kind}.png").convert("RGBA")


def tile(kind, key):
    i = NAMES[kind].index(key)
    x, y = (i % 8) * 100, (i // 8) * 100
    return sheet(kind).crop((x, y, x+100, y+100))


def inputs(kind):
    stickers = []
    for key in NAMES[kind]:
        data = BytesIO()
        tile(kind, key).save(data, "PNG")
        glyph = GLYPHS.get(key, theme.GLYPH.get(key, "🔹")) if kind == "navigation" else "🔹"
        stickers.append(InputSticker(
            sticker=BufferedInputFile(data.getvalue(), filename=f"{key}.png"),
            format="static", emoji_list=[glyph], keywords=[key]))
    return stickers


def version(kind):
    return hashlib.sha256((DIR / f"{kind}.png").read_bytes() + ",".join(NAMES[kind]).encode()).hexdigest()[:10]


async def provision(bot, owner, kind, username):
    name = f"vl_{kind}_{version(kind)}_by_{username}"
    try:
        pack = await bot.get_sticker_set(name)
    except TelegramBadRequest as exc:
        if not any(s in exc.message.lower() for s in ("stickerset_invalid", "sticker set not found", "sticker set name is invalid")):
            raise
        await bot.create_new_sticker_set(user_id=owner, name=name, title=f"VouchLane • {kind.title()}",
                                         stickers=await asyncio.to_thread(inputs, kind),
                                         sticker_type="custom_emoji", needs_repainting=False, request_timeout=80)
        pack = await bot.get_sticker_set(name)
    ids = [s.custom_emoji_id for s in pack.stickers]
    if (pack.sticker_type != "custom_emoji" or len(ids) != len(NAMES[kind]) or
            len(set(ids)) != len(ids) or not all(x and x.isdecimal() for x in ids)):
        raise ValueError("Telegram pack does not match the local manifest")
    return dict(zip(NAMES[kind], ids))


async def install(bot, db, owner, referral):
    """Only migrate a new pack once. Preserve later edits in the emoji picker."""
    me = await bot.me()
    for kind in NAMES:
        try:
            marker = f"vl_icons_{kind}_{me.id}"
            if await db.get_setting(marker) == version(kind):
                continue
            icons = await provision(bot, owner, kind, me.username)
            if kind == "brands":
                updates = {alias: icons[key] for alias, key in theme.BRAND_KEYS.items()}
                await db.set_setting("brand_map", json.dumps({**theme.BRANDS, **updates}))
                theme.BRANDS.update(updates)
                icons = {"binance": icons["binance"], "gemini": icons["gemini"]}
            else:
                page = {key: icons.get(key, value) for key, value in referral.items()}
                await db.set_setting("referral_emojis", json.dumps(page))
                referral.update(page)
            await db.set_setting("emoji_slots", json.dumps({**theme.EMO, **icons}))
            theme.EMO.update(icons)
            await db.set_setting(marker, version(kind))
            log.info("VouchLane %s ready: %d custom emoji IDs", kind, len(NAMES[kind]))
        except TelegramRetryAfter as exc:
            log.warning("VouchLane %s rate limited for %ds", kind, exc.retry_after)
        except TelegramBadRequest as exc:
            log.warning("VouchLane %s rejected: %s", kind, exc.message[:160])
        except Exception as exc:
            log.warning("VouchLane %s installation failed: %s", kind, type(exc).__name__)
