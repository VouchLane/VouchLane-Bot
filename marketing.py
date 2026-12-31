"""Private, admin-only builder for customer-facing Telegram price lists."""
import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from html import escape
import logging
from secrets import token_hex

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

import config as C
from fmt import both, inr_only, usdt
import source_sale
from theme import E, brand_id, btn, kb, pkh

log = logging.getLogger("marketing")
PAGE = 8
FORMATS = {"USDT + ₹": both, "USDT": usdt, "₹": inr_only}


@dataclass(frozen=True)
class Item:
    key: str
    name: str
    price: Decimal
    available: bool
    icon: str
    start: str


@dataclass
class Draft:
    items: list[Item]
    selected: list[str] = field(default_factory=list)
    currency: str = "USDT + ₹"
    page: int = 0
    token: str = field(default_factory=lambda: token_hex(5))

    def chosen(self):
        lookup = {item.key: item for item in self.items}
        return [lookup[key] for key in self.selected if key in lookup]


async def catalog(db, get_products, unit_price):
    # Keep only public display fields in the draft. Never use an admin's personal prices.
    products = await get_products(force=True)
    items = [
        Item("product:" + key, " ".join(p["name"].split()), unit_price(p), p["stock"] > 0,
             brand_id(p) or "product", "p_" + pkh(key))
        for key, p in products.items()
    ]
    try:
        source = await source_sale.load(db)
    except Exception:
        log.warning("Optional source listing unavailable", exc_info=True)
    else:
        if source.get("published"):
            items.append(Item("source", " ".join(source["title"].split()), Decimal(source["price"]),
                              True, "diamond", "source"))
    return sorted(items, key=lambda item: (not item.available, item.name.casefold()))


def picker(draft, note=""):
    def action(label, command, icon):
        return btn(label, f"ml:{draft.token}:{command}", icon=icon)

    chosen = draft.chosen()
    price = FORMATS[draft.currency]
    pages = max(1, (len(draft.items) + PAGE - 1) // PAGE)
    page = draft.page = min(draft.page, pages - 1)
    text = [f"{E('tag')} <b>Marketing List</b>   ·   {len(chosen)} selected",
            "Tap products to select or remove them. Prices are per item."]
    if chosen:
        lines = [f"{escape(item.name[:60])}  ·  {price(item.price)}" for item in chosen[-3:]]
        if len(chosen) > 3:
            lines.insert(0, f"+ {len(chosen)-3} more")
        text.append("<blockquote>" + "\n".join(lines) + "</blockquote>")
    elif not draft.items:
        text.append("No published products available.")
    text.append("Create a list here, then copy or forward it to your group.")
    if note:
        text.append(f"<i>{escape(note)}</i>")

    rows = []
    start = page * PAGE
    for index, item in enumerate(draft.items[start:start + PAGE], start):
        mark = "✓ " if item.key in draft.selected else ""
        name = item.name if len(item.name) <= 30 else item.name[:29] + "…"
        suffix = price(item.price) if item.available else "Sold out"
        rows.append([action(f"{mark}{name} · {suffix}", f"pick:{index}", item.icon)])
    if pages > 1:
        rows.append([action("Previous", f"page:{page-1}", "prev") if page else None,
                     btn(f"{page+1}/{pages}", "noop", icon="none"),
                     action("Next", f"page:{page+1}", "next") if page+1 < pages else None])
    rows.append([action("All in stock", "all", "check"), action("Clear", "clear", "cancel")])
    rows.append([action("Price · " + draft.currency, "currency", "money"),
                 action("Refresh", "refresh", "check")])
    if chosen:
        rows.append([action(f"Create list ({len(chosen)})", "create", "share")])
    rows.append([btn("Admin Panel", "adm", icon="back")])
    return "\n\n".join(text), kb(*rows)


def posts(draft, username):
    """Keep each product on one line and split before Telegram's text/entity limits."""
    price = FORMATS[draft.currency]
    header = f"{E('shop')} <b>{escape(C.BOT_NAME)} · Price List</b>"
    footer = f"Order here  @{username}"
    lines = []
    for item in draft.chosen():
        name = escape(item.name[:240])
        if item.available:
            name = f'<a href="https://t.me/{username}?start={item.start}">{name}</a>'
        line = f"{name}  —  <b>{price(item.price)}</b>"
        if not item.available:
            line += "  ·  Sold out"
        # Count even markup and UTF-16 surrogate pairs, leaving room for the title and link.
        if lines and (len(lines) >= 38 or len("\n".join([*lines, line]).encode("utf-16-le")) > 7200):
            yield header + "\n\n" + "\n".join(lines) + "\n\n" + footer
            lines = []
        lines.append(line)
    if lines:
        yield header + "\n\n" + "\n".join(lines) + "\n\n" + footer


def make_router(db, is_admin, get_products, unit_price, show):
    router = Router()
    locks = defaultdict(asyncio.Lock)

    @router.callback_query((F.data == "adm_marketing") | F.data.startswith("ml:"))
    async def build(cb: CallbackQuery, state: FSMContext):
        if not is_admin(cb.from_user.id) or not cb.message or cb.message.chat.type != "private":
            return await cb.answer("Private admin access only.", show_alert=True)
        async with locks[cb.from_user.id]:
            opening = cb.data == "adm_marketing"
            if opening:
                await state.clear()
                draft = Draft([])
                action, arg = "refresh", ""
            else:
                draft = (await state.get_data()).get("marketing")
                token, _, command = cb.data[3:].partition(":")
                if not draft or token != draft.token:
                    return await cb.answer("Reopen Marketing List from Admin Panel.", show_alert=True)
                action, _, arg = command.partition(":")
            if action == "create" and not draft.selected:
                return await cb.answer("Select at least one product.", show_alert=True)
            await cb.answer()
            note = ""
            if action in ("refresh", "create"):
                try:
                    items = await catalog(db, get_products, unit_price)
                except Exception:
                    log.exception("Marketing catalog refresh failed")
                    note = "Could not refresh prices. Try Refresh again."
                else:
                    previous = draft.chosen()
                    draft.items = items
                    draft.token = token_hex(5)
                    current = draft.chosen()
                    draft.selected = [item.key for item in current]
                    if len(previous) != len(current):
                        note = "Unavailable listings removed. Review your selection before creating the list."
                    elif action == "create":
                        try:
                            username = (await cb.bot.me()).username
                            messages = list(posts(draft, username))
                            for post in messages:
                                await cb.message.answer(post, disable_web_page_preview=True)
                            note = ("List ready below. Forward or copy the new message." if len(messages) == 1
                                    else f"List split into {len(messages)} messages. Forward them together.")
                        except TelegramAPIError:
                            log.exception("Marketing list delivery failed")
                            note = "Could not send the full list. Check the messages below before retrying."
                    elif not opening:
                        note = "Catalog and prices refreshed."
            elif action == "pick" and arg.isdecimal() and int(arg) < len(draft.items):
                key = draft.items[int(arg)].key
                if key in draft.selected:
                    draft.selected.remove(key)
                else:
                    draft.selected.append(key)
            elif action == "page" and arg.isdecimal():
                draft.page = int(arg)
            elif action == "currency":
                choices = list(FORMATS)
                draft.currency = choices[(choices.index(draft.currency)+1) % len(choices)]
            elif action == "all":
                draft.selected = [item.key for item in draft.items if item.available]
            elif action == "clear":
                draft.selected.clear()
            else:
                return
            await state.update_data(marketing=draft)
            await show(cb, *picker(draft, note))

    return router
