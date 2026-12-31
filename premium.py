"""Provision the store's static button and animated message sets using the Bot API."""
import asyncio
import base64
import hashlib
import json
import logging
import time
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import BufferedInputFile, InputSticker
from PIL import Image

import theme

log = logging.getLogger("vouchlane.icons")
DIR = Path(__file__).parent / "banners"
# Later sheets override individual brands without republishing the entire Telegram set.
BRAND_SHEETS = ("brands", "eleven")
NAMES = {kind: json.loads((DIR / f"{kind}.json").read_text()) for kind in (*BRAND_SHEETS, "navigation")}
BRAND_SHEET = {slug: kind for kind in BRAND_SHEETS for slug in NAMES[kind]}
MOTION_FILES = json.loads((DIR / "motion.json").read_text())
PACKS = {**NAMES, "motion": list(MOTION_FILES)}
# Each sticker position is bound to its key by the versioned atlas, never by
# the order returned for an unrelated third-party pack.
GLYPHS = {"back": "⬅️", "prev": "◀️", "next": "▶️", "grid": "🔲", "list": "📋",
          "category": "📚", "website": "🌐", "api": "💻", "language": "🌍",
          "product": "🎟️", "stop": "🔕", "cancel": "❌", "check": "✅"}


@lru_cache(maxsize=len(NAMES))
def sheet(kind):
    return Image.open(DIR / f"{kind}.png").convert("RGBA")


def tile(kind, key):
    i = NAMES[kind].index(key)
    x, y = (i % 8) * 100, (i // 8) * 100
    return sheet(kind).crop((x, y, x+100, y+100))


def brand_tile(slug):
    return tile(BRAND_SHEET[slug], slug)


def inputs(kind):
    if kind == "motion":
        return [InputSticker(
            sticker=BufferedInputFile(base64.b64decode(data, validate=True), filename=f"{key}.tgs"),
            format="animated", emoji_list=[GLYPHS.get(key, theme.GLYPH.get(key, "✨"))],
            keywords=[key]) for key, data in MOTION_FILES.items()]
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
    if kind == "motion":
        return hashlib.sha256((DIR / "motion.json").read_bytes()).hexdigest()[:10]
    return hashlib.sha256((DIR / f"{kind}.png").read_bytes() + ",".join(NAMES[kind]).encode()).hexdigest()[:10]


async def animated_inputs(bot, owner, uploaded, checkpoint):
    """Stage TGS files individually. Keep accepted file IDs across rate-limit waits."""
    stickers = inputs("motion")
    for index in range(len(uploaded), len(stickers)):
        sticker = stickers[index]
        result = await bot.upload_sticker_file(user_id=owner, sticker=sticker.sticker,
                                               sticker_format="animated", request_timeout=40)
        uploaded.append(sticker.model_copy(update={"sticker": result.file_id}))
        if checkpoint:
            await checkpoint(uploaded, 0)
        if len(uploaded) % 10 == 0 or len(uploaded) == len(stickers):
            log.info("VouchLane motion staged %d/%d", len(uploaded), len(stickers))
        await asyncio.sleep(1)
    return uploaded


async def provision(bot, owner, kind, username, *, uploaded=None, checkpoint=None):
    name = f"vl_{kind}_{version(kind)}_by_{username}"
    try:
        pack = await bot.get_sticker_set(name)
    except TelegramBadRequest as exc:
        if not any(s in exc.message.lower() for s in ("stickerset_invalid", "sticker set not found", "sticker set name is invalid")):
            raise
        if kind == "motion":
            stickers = await animated_inputs(bot, owner, uploaded if uploaded is not None else [], checkpoint)
        else:
            stickers = await asyncio.to_thread(inputs, kind)
        await bot.create_new_sticker_set(user_id=owner, name=name, title=f"VouchLane • {kind.title()}",
                                         stickers=stickers,
                                         sticker_type="custom_emoji", needs_repainting=False, request_timeout=80)
        pack = await bot.get_sticker_set(name)
    ids = [s.custom_emoji_id for s in pack.stickers]
    if (pack.sticker_type != "custom_emoji" or len(ids) != len(PACKS[kind]) or
            len(set(ids)) != len(ids) or not all(x and x.isdecimal() for x in ids)):
        raise ValueError("Telegram pack does not match the local manifest")
    if kind == "motion" and not all(s.is_animated for s in pack.stickers):
        raise ValueError("Message pack contains a non-animated sticker")
    return dict(zip(PACKS[kind], ids))


async def provision_with_retry(bot, owner, kind, username, *, db=None, marker=None):
    """Resume the accepted prefix of this manifest. A cooldown with progress is not a failure."""
    uploaded = []
    checkpoint = None
    if kind == "motion" and db is not None:
        key = f"upload_{marker}_{version(kind)}"

        async def checkpoint(files, until):
            await db.set_setting(key, json.dumps({"ids": [s.sticker for s in files], "until": until}))

        state = json.loads(await db.get_setting(key) or "{}")
        ids = state.get("ids", [])
        if len(ids) <= len(MOTION_FILES) and all(isinstance(i, str) and i for i in ids):
            uploaded = [st.model_copy(update={"sticker": cid}) for st, cid in zip(inputs(kind), ids)]
        if state.get("until", 0) > time.time():
            await asyncio.sleep(max(0, state["until"] - time.time()))

    stalled = 0
    while True:
        before = len(uploaded)
        try:
            return await provision(bot, owner, kind, username, uploaded=uploaded, checkpoint=checkpoint)
        except TelegramRetryAfter as exc:
            delay = exc.retry_after + 2
            if checkpoint:
                await checkpoint(uploaded, time.time() + delay)
            stalled = 0 if len(uploaded) > before else stalled + 1
            if stalled >= 4:
                raise
            log.info("VouchLane %s retrying %s in %ds (%d staged)", kind, type(exc.method).__name__,
                     delay, len(uploaded))
            await asyncio.sleep(delay)


async def interim_motion(bot):
    """Use animated matches from the configured Telegram sets until our own pack is ready."""
    choices = {}
    excluded = set(theme.EMO.values()) | set(theme.BRANDS.values()) | set(theme.DEFAULT_ICONS.values())
    for pack_name in ("FinanceEmoji", "NewsEmoji", "EffectEmoji", "VariousAnimations9"):
        try:
            pack = await bot.get_sticker_set(pack_name)
        except TelegramBadRequest:
            continue
        if pack.sticker_type == "custom_emoji":
            for sticker in pack.stickers:
                cid = sticker.custom_emoji_id
                if cid and sticker.is_animated and sticker.emoji and cid not in excluded:
                    choices.setdefault(theme.base(sticker.emoji), cid)
    if not choices:
        return {}
    result = {}
    extra = {"product": ["🎟", "🎫", "📦"], "refresh": ["🔄"], "chart": ["📊", "📈"],
             "clock": ["⏰", "🕒"], "gemini": ["✨"], "cryptobot": ["🪙"]}
    for key in MOTION_FILES:
        candidates = [GLYPHS.get(key, theme.GLYPH.get(key, "")), *theme.SLOT_MATCH.get(key, []),
                      *extra.get(key, []), "✨", "⭐", "💎"]
        result[key] = next((choices[theme.base(g)] for g in candidates if theme.base(g) in choices), "")
    return {k: v for k, v in result.items() if v}


async def save_motion(db, icons, referral):
    await db.set_setting("message_emoji_ids", json.dumps(icons))
    theme.MOTION.clear()
    theme.MOTION.update(icons)
    page = {key: icons.get(key, "") for key in referral}
    await db.set_setting("referral_emojis", json.dumps(page))
    referral.update(page)


async def install(bot, db, owner, referral):
    """Only migrate a new pack once. Preserve later edits in the emoji picker."""
    me = await bot.me()
    for kind in PACKS:
        try:
            marker = f"vl_icons_{kind}_{me.id}"
            loaded = kind != "motion" or theme.MOTION.keys() == MOTION_FILES.keys()
            if loaded and await db.get_setting(marker) == version(kind):
                continue
            if kind == "motion" and theme.SEPARATE_ICONS and not theme.MOTION:
                try:
                    interim = await interim_motion(bot)
                    if interim:
                        await save_motion(db, interim, referral)
                        log.info("VouchLane motion interim: %d animated slots", len(interim))
                except Exception as exc:
                    log.warning("VouchLane motion interim unavailable: %s", type(exc).__name__)
            icons = await provision_with_retry(bot, owner, kind, me.username, db=db, marker=marker)
            if kind in BRAND_SHEETS:
                updates = {alias: icons[key] for alias, key in theme.BRAND_KEYS.items()
                           if BRAND_SHEET[key] == kind}
                await db.set_setting("brand_map", json.dumps({**theme.BRANDS, **updates}))
                theme.BRANDS.update(updates)
                icons = {key: icons[key] for key in ("binance", "gemini") if key in icons}
            if kind == "motion":
                await save_motion(db, icons, referral)
            elif icons:
                await db.set_setting("emoji_slots", json.dumps({**theme.EMO, **icons}))
                theme.EMO.update(icons)
            await db.set_setting(marker, version(kind))
            log.info("VouchLane %s ready: %d custom emoji IDs", kind, len(PACKS[kind]))
        except TelegramRetryAfter as exc:
            log.warning("VouchLane %s rate limited for %ds", kind, exc.retry_after)
        except TelegramBadRequest as exc:
            log.warning("VouchLane %s rejected: %s", kind, exc.message[:160])
        except Exception as exc:
            log.warning("VouchLane %s installation failed: %s", kind, type(exc).__name__)
