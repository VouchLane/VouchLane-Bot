import json
import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

import demo
import feed
import main


class GroupFeedPanel(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.cb = Mock(spec=CallbackQuery)
        self.cb.from_user = NS(id=7)
        self.cb.answer = AsyncMock()
        self.cb.bot = AsyncMock()
        self.cb.message = NS(chat=NS(id=7), message_id=51, photo=[NS(file_id="admin")],
                             edit_text=AsyncMock(side_effect=TelegramBadRequest(
                                 method=Mock(), message="there is no text in the message to edit")))
        self.db = AsyncMock()
        self.enterContext(patch.object(feed.ctx, "is_admin", lambda uid: uid == 7))
        self.enterContext(patch.object(feed.ctx, "db", self.db))
        self.enterContext(patch.dict(feed.CFG, chat=None, purchase=True, every_min=60))

    async def test_open_from_admin_banner_and_change_settings(self):
        with patch.object(main.db, "stats", AsyncMock(return_value={})):
            _, keyboard = await main.admin_view()
        self.cb.data = next(b.callback_data for row in keyboard.inline_keyboard
                            for b in row if b.text == "Group feed")
        self.assertEqual(self.cb.data, "adm_feed")
        await feed.cb_adm_feed(self.cb)
        self.cb.answer.assert_awaited_once()
        edit = self.cb.bot.edit_message_caption
        edit.assert_awaited_once()
        kw = edit.await_args.kwargs
        self.assertEqual((kw["chat_id"], kw["message_id"]), (7, 51))
        self.assertIn("Group feed", kw["caption"])
        buttons = {b.callback_data for row in kw["reply_markup"].inline_keyboard for b in row}
        self.assertTrue({"adm", "fd:t:purchase", "fd:e:30", "fd:test"} <= buttons)
        for action in ["fd:t:purchase", "fd:e:30"]:
            self.cb.data = action
            await feed.cb_feed(self.cb)
        self.assertEqual(edit.await_count, 3)
        saved = json.loads(self.db.set_setting.await_args.args[1])
        self.assertFalse(saved["purchase"])
        self.assertEqual(saved["every_min"], 30)
        self.assertIn("Purchases  <b>Off</b>", edit.await_args.kwargs["caption"])
        self.assertIn("30m", edit.await_args.kwargs["caption"])
        self.cb.bot.edit_message_text.assert_not_awaited()
        self.cb.bot.send_message.assert_not_awaited()

    async def test_text_panel_and_repeated_selection(self):
        self.cb.message.photo = []
        self.cb.data = "fd:e:60"
        self.cb.bot.edit_message_text.side_effect = TelegramBadRequest(
            method=Mock(), message="message is not modified")
        await feed.cb_feed(self.cb)
        self.cb.bot.edit_message_text.assert_awaited_once()
        self.cb.bot.edit_message_caption.assert_not_awaited()
        self.cb.bot.send_message.assert_not_awaited()

    async def test_failed_edit_falls_back_to_usable_panel(self):
        self.cb.bot.edit_message_caption.side_effect = TelegramBadRequest(
            method=Mock(), message="message can't be edited")
        await feed.cb_adm_feed(self.cb)
        sent = self.cb.bot.send_message.await_args
        self.assertIn("Group feed", sent.args[1])
        self.assertTrue(sent.kwargs["reply_markup"].inline_keyboard)

    async def test_non_admin_denied(self):
        self.cb.from_user = NS(id=8)
        await feed.cb_adm_feed(self.cb)
        self.cb.answer.assert_awaited_once_with("Not allowed", show_alert=True)
        self.cb.bot.edit_message_caption.assert_not_awaited()
        self.cb.bot.send_message.assert_not_awaited()
