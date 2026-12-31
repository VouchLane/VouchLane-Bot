import json
import unittest
from decimal import Decimal
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch

from aiogram import Bot, Dispatcher
from aiogram.methods import AnswerCallbackQuery, EditMessageCaption, SendMessage
from aiogram.types import Update

import demo
import main
import marketing as ml


def product(key, name, price="1.25", stock=3):
    return dict(key=key, name=name, stock=stock, price=Decimal(price), _unit_cost=Decimal("0.012345"),
                raw={"description": "DO NOT SHARE"})


class MarketingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bot = Bot("555:Offline")
        self.addAsyncCleanup(self.bot.session.close)
        self.db = AsyncMock()
        self.db.get_setting.return_value = None
        self.products = {"key"+str(i): product("key"+str(i), f"Plan {i}") for i in range(10)}
        self.products["hidden-key"] = product("hidden-key", "Sold", stock=0)
        self.get_products = AsyncMock(return_value=self.products)
        self.enterContext(patch.dict(main.MARKUPS, {"key0": Decimal(20)}, clear=True))
        self.enterContext(patch.dict(main.pricing.FIXED, {}, clear=True))
        self.enterContext(patch.dict(main.RATE, inr=Decimal(90)))
        self.enterContext(patch.object(Bot, "me", AsyncMock(return_value=NS(username="store_bot"))))
        self.request = self.enterContext(patch.object(Bot, "__call__", AsyncMock(return_value=True)))
        self.dp = Dispatcher()
        self.dp.include_router(ml.make_router(self.db, lambda uid: uid in (7,8),
                                              self.get_products, main.unit_price, main.show))
        self.seq = 0

    async def tap(self, data, uid=7, private=True):
        self.seq += 1
        self.request.reset_mock()
        msg = {"chat": {"id": uid if private else -123, "type": "private" if private else "group"},
               "message_id": 31, "date": 1700000000, "caption": "Admin",
               "photo": [{"file_id": "abc", "file_unique_id": "abc", "height": 90, "width": 320}]}
        cb = {"id": str(self.seq), "from": {"id":uid, "is_bot":False, "first_name":"User"},
              "chat_instance": "1", "data":data, "message":msg}
        update = Update.model_validate({"update_id":self.seq,"callback_query":cb}, context={"bot":self.bot})
        await self.dp.feed_update(self.bot, update)
        calls = [a.args[0] for a in self.request.await_args_list]
        self.assertIsInstance(calls[0], AnswerCallbackQuery)
        if isinstance(calls[-1], EditMessageCaption):
            self.panel = calls[-1]
            self.assertEqual(self.panel.message_id, 31)
            self.buttons = [b for r in self.panel.reply_markup.inline_keyboard for b in r]
            self.assertTrue(all(len(b.callback_data.encode()) <= 64 for b in self.buttons))
        return calls

    def command(self, suffix):
        return next(b.callback_data for b in self.buttons if b.callback_data.endswith(":"+suffix))

    async def test_open_select_across_pages_and_forward_fresh_prices(self):
        with patch.object(main.db, "stats", AsyncMock(return_value={})):
            _, keyboard = await main.admin_view()
        entry = next(b for row in keyboard.inline_keyboard for b in row if b.text.endswith("Marketing List"))
        await self.tap(entry.callback_data)
        await self.tap(self.command("pick:0"))
        self.assertIn("1.50 USDT · ₹135", self.panel.caption)
        await self.tap(self.command("page:1"))
        await self.tap(self.command("pick:9"))
        self.assertIn("2 selected", self.panel.caption)
        self.assertEqual(self.get_products.await_count, 1)
        self.products["key0"]["price"] = Decimal("2")
        self.products["key9"]["name"] = "Long & <great> plan"
        self.products["key9"]["stock"] = 0
        calls = await self.tap(self.command("create"))
        self.get_products.assert_awaited_with(force=True)
        self.assertEqual(len(calls), 3)
        post = calls[1]
        self.assertIsInstance(post, SendMessage)
        self.assertEqual(post.chat_id, 7)
        self.assertIsNone(post.reply_markup)
        self.assertIn("2.40 USDT · ₹216", post.text)
        self.assertIn("Long &amp; &lt;great&gt; plan", post.text)
        self.assertIn("Sold out", post.text)
        self.assertIn("https://t.me/store_bot?start=p_"+main.pkh("key0"), post.text)
        self.assertNotIn(main.pkh("key9"), post.text)
        for secret in ["DO NOT SHARE","0.012345","key0","Plan 1","Admin Panel"]:
            self.assertNotIn(secret, post.text)

    async def test_admin_only_session_isolation_and_stale_buttons(self):
        for uid, private in ((3,True),(7,False)):
            result = await self.tap("adm_marketing", uid, private)
            self.assertTrue(result[0].show_alert)
            self.assertEqual(len(result), 1)
        self.get_products.assert_not_awaited()
        await self.tap("adm_marketing")
        old = self.command("pick:1")
        self.assertTrue((await self.tap(old, 8))[0].show_alert)
        await self.tap(self.command("refresh"))
        self.assertTrue((await self.tap(old))[0].show_alert)

    async def test_all_currency_toggle_clear_and_deselect(self):
        await self.tap("adm_marketing")
        await self.tap(self.command("all"))
        self.assertIn("10 selected", self.panel.caption)
        await self.tap(self.command("pick:2"))
        self.assertIn("9 selected", self.panel.caption)
        await self.tap(self.command("currency"))
        self.assertNotIn("₹", self.panel.caption)
        await self.tap(self.command("currency"))
        self.assertNotIn("USDT", self.panel.caption)
        await self.tap(self.command("clear"))
        self.assertFalse(any("Create list" in b.text for b in self.buttons))

    async def test_unavailable_price_and_unpublished_products(self):
        await self.tap("adm_marketing")
        await self.tap(self.command("pick:0"))
        self.get_products.side_effect = RuntimeError("offline")
        with self.assertLogs("marketing", level="ERROR"):
            calls = await self.tap(self.command("create"))
        self.assertFalse(any(isinstance(c, SendMessage) for c in calls))
        self.get_products.side_effect = None
        del self.products["key0"]
        calls = await self.tap(self.command("create"))
        self.assertFalse(any(isinstance(c, SendMessage) for c in calls))
        self.assertIn("removed", self.panel.caption)

    async def test_price_sources_and_message_size(self):
        self.db.get_setting.return_value = json.dumps({"title":"Source ZIP","price":"9","published":True})
        self.products["own_123456789abcdef0"] = product("own_123456789abcdef0", "Private plan", "4.25")
        main.pricing.FIXED["key0"] = Decimal("6.50")
        items = await ml.catalog(self.db, self.get_products, main.unit_price)
        prices = {x.name: x.price for x in items}
        self.assertEqual(prices["Plan 0"], Decimal("6.50"))
        self.assertEqual(prices["Private plan"], Decimal("4.25"))
        self.assertEqual(prices["Source ZIP"], Decimal(9))
        items = [ml.Item(str(i), "✨ & < > "*30, Decimal(1), True, "product", f"p_{i}") for i in range(80)]
        result = list(ml.posts(ml.Draft(items, [i.key for i in items]), "store_bot"))
        self.assertGreater(len(result), 1)
        self.assertEqual(sum(m.count("<a href=") for m in result), 80)
        self.assertTrue(all(len(m.encode("utf-16-le")) <= 8192 for m in result))
