import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch

import demo
import main
import brand_cards
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import EditMessageMedia
from aiogram.types import InputMediaPhoto


class Navigation(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.cb = Mock(spec=main.CallbackQuery)
        self.cb.bot = AsyncMock()
        self.cb.message = NS(chat=NS(id=12), message_id=57, photo=[NS(file_id="old")],
                             reply_markup=None, answer=AsyncMock(), delete=AsyncMock())
        self.cb.bot.edit_message_media.return_value = NS(photo=[NS(file_id="cached")])
        self.enterContext(patch.dict(main.T.banner_ids, {}, clear=True))
        self.enterContext(patch.dict(brand_cards._ids, {}, clear=True))

    async def test_photo_navigation_and_cache(self):
        await main.show(self.cb, "Wallet", photo=main.screen_banner("wallet"))
        kw = self.cb.bot.edit_message_media.await_args.kwargs
        self.assertEqual((kw["chat_id"], kw["message_id"], kw["media"].caption), (12, 57, "Wallet"))
        self.assertEqual(main.screen_banner("wallet"), "cached")
        self.cb.message.photo = [NS(file_id="cached")]
        await main.show(self.cb, "Next", photo=main.screen_banner("wallet"))
        await main.show(self.cb, "Choose")
        self.assertEqual(self.cb.bot.edit_message_caption.await_count, 2)
        self.cb.message.delete.assert_not_awaited()
        self.cb.message.answer.assert_not_awaited()

    async def test_text_to_photo_and_unavailable_image(self):
        self.cb.message.photo = []
        await main.show(self.cb, "Store", photo="first")
        self.cb.bot.edit_message_media.assert_awaited_once()
        self.cb.bot.edit_message_media.side_effect = TelegramBadRequest(method=Mock(), message="file unavailable")
        await main.show(self.cb, "Details", photo="missing")
        self.cb.bot.edit_message_text.assert_awaited_once()
        self.cb.message.delete.assert_not_awaited()

    async def test_qr_expiry_cannot_delete_new_home(self):
        main._active_qrs.add((12,57))
        self.cb.message.reply_markup = main.kb([main.btn("Verify", "rv:one")])
        await main.show(self.cb, "Home", photo="home")
        self.assertNotIn((12,57), main._active_qrs)
        self.cb.message.delete.assert_not_awaited()

    async def test_media_emoji_fallback(self):
        request = EditMessageMedia(media=InputMediaPhoto(media="id", caption='<tg-emoji emoji-id="123">X</tg-emoji>'),
                                   chat_id=1,message_id=2,reply_markup=main.kb([main.btn("Plan","p:1",icon="123456789")]))
        call = AsyncMock(side_effect=[TelegramBadRequest(method=request, message="Invalid custom emoji"), True])
        await main.T.PremiumEmojiMW()(call, self.cb.bot, request)
        retried = call.await_args.args[1]
        self.assertEqual(retried.media.caption,"X")
        self.assertIn("<tg-emoji",request.media.caption)
        self.assertIsNone(retried.reply_markup.inline_keyboard[0][0].icon_custom_emoji_id)

    async def test_product_badges_and_covers(self):
        for name, slug in [("𝖲URFSHARK 𝖵𝖯𝖭","surfshark"),("Chat GPT Plus","openai"),
                           ("NORD VPN","nordvpn"),("Sample","")]:
            item = {"name":name}
            self.assertEqual(brand_cards.identity(item)[0], slug)
            cover = brand_cards.photo(item)
            self.assertTrue(cover.data.startswith(b"\xff\xd8"))
            await main.show(self.cb, "Product", photo=cover)
            self.assertEqual(brand_cards.photo(item),"cached")
            brand_cards.forget("cached")
            self.assertTrue(brand_cards.badge(item))

    async def test_navigation_no_default_animated_buttons(self):
        with patch.dict(main.S.OVR, {}, clear=True), patch.dict(main.EMO, {"shop":"123", "stop":"456"}):
            for button in (main.sb("home","shop","shop"),main.stop_btn("alert_new")):
                self.assertFalse(button.icon_custom_emoji_id)
                self.assertTrue(button.text.isascii())

    async def test_binance_admin_diagnosis_and_complete_setup(self):
        self.cb.from_user = NS(id=77)
        self.cb.answer = AsyncMock()
        with patch.multiple(main.C, ADMIN_IDS={77}, BINANCE_API_KEY="key", BINANCE_API_SECRET="secret",
                            BINANCE_PAY_ID=""), patch.multiple(main, bpay=Mock(), show=AsyncMock(),
                            pending_info=AsyncMock(return_value=None), cryptopay=None, rzp=None, ccpay=None):
            await main.cb_dep(self.cb,AsyncMock(),{})
            self.assertIn("BINANCE_PAY_ID",main.show.await_args.args[1])
            self.cb.from_user = NS(id=78)
            await main.cb_dep(self.cb,AsyncMock(),{})
            self.assertNotIn("BINANCE_PAY_ID",main.show.await_args.args[1])
            main.C.BINANCE_PAY_ID="123456789"
            await main.cb_dep(self.cb,AsyncMock(),{})
            self.assertIn("bp",[b.callback_data for row in main.show.await_args.args[2].inline_keyboard for b in row])
