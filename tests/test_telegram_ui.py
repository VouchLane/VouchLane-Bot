import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch

import demo
import main
import brand_cards
import premium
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

    async def test_product_covers(self):
        for name, slug in [("𝖲URFSHARK 𝖵𝖯𝖭","surfshark"),("Chat GPT Plus","openai"),
                           ("NORD VPN","nordvpn"),("Sample","")]:
            item = {"name":name}
            self.assertEqual(brand_cards.identity(item)[0], slug)
            cover = brand_cards.photo(item)
            self.assertTrue(cover.data.startswith(b"\xff\xd8"))
            await main.show(self.cb, "Product", photo=cover)
            self.assertEqual(brand_cards.photo(item),"cached")
            brand_cards.forget("cached")


    async def test_navigation_and_brand_icons(self):
        slots = {key:str(i+100) for i,key in enumerate(premium.NAMES["navigation"])}
        logos = {key:str(500+list(premium.BRAND_SHEET).index(slug)) for key,slug in main.T.BRAND_KEYS.items()}
        with (patch.dict(main.S.OVR, {}, clear=True), patch.dict(main.EMO, slots, clear=True),
              patch.dict(main.BRANDS, logos, clear=True), patch.dict(main.CE, on=True)):
            for screen,key in (("shop","grid"), ("shop","linear"), ("shop","search"), ("shop","menu"),
                               ("home","shop"), ("alert_new","stop"), ("alert_price","shop")):
                self.assertTrue(main.sb(screen,key,"shop").icon_custom_emoji_id)
            for label,brand in [("GEMINI","gemini"), ("GROK","grok"), ("ILOVE PDF","ilovepdf"),
                                ("JetBrains","jetbrains"), ("HotMail/Outlookmail","hotmail"),
                                ("LINKDIN","linkedin"), ("PDF GO","pdf go"), ("Muse Ai","muse ai"),
                                ("PRIME VEDIO","prime video"), ("𝖲URFSHARK 𝖵𝖯𝖭","surfshark")]:
                button = main.brand_btn(label, [])
                self.assertEqual(button.text, label)
                self.assertEqual(button.icon_custom_emoji_id,logos[brand])
            self.assertIsNone(main.brand_id({"name":"Digital Mystery"}))
            self.assertEqual(main.brand_id({"name":"1 Link","raw":{"description":"Fresh Crunchy roll Account"}}),
                             logos["crunchyroll"])

    async def test_pack_creation_and_reuse(self):
        bot = AsyncMock()
        kind = "navigation"
        entries = [NS(custom_emoji_id=str(1234+i)) for i in range(len(premium.NAMES[kind]))]
        pack = NS(stickers=entries,sticker_type="custom_emoji")
        bot.get_sticker_set.side_effect = [TelegramBadRequest(method=Mock(),message="STICKERSET_INVALID"),pack,pack]
        for _ in range(2):
            ids = await premium.provision(bot,123,kind,"store_bot")
            self.assertEqual(ids["shop"],"1234")
        bot.create_new_sticker_set.assert_awaited_once()
        for sheet, slots in premium.NAMES.items():
            self.assertLessEqual(len(slots),50)
            for key in slots:
                icon = premium.tile(sheet,key)
                self.assertEqual(icon.size,(100,100))
                self.assertGreater(len(icon.getcolors(10001)), 3)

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

class ElevenAndHome(unittest.IsolatedAsyncioTestCase):
    async def test_eleven_pack_only_updates_two_brands(self):
        bot, db = AsyncMock(), AsyncMock()
        bot.me.return_value = NS(id=7, username="shopbot")
        saved = {f"vl_icons_{kind}_7": premium.version(kind) for kind in premium.PACKS if kind != "eleven"}
        db.get_setting.side_effect = saved.get
        db.set_setting.side_effect = saved.__setitem__
        logos = {"elevenreader": "1111", "elevenlabs": "2222"}
        with (patch.dict(main.BRANDS, {"eleven reader":"old", "elevenlabs":"old", "figma":"3333"}, clear=True),
              patch.dict(main.T.MOTION, dict.fromkeys(premium.MOTION_FILES, "4444"), clear=True),
              patch.dict(main.CE, on=True),
              patch.object(premium, "provision_with_retry", AsyncMock(return_value=logos)) as create):
            for _ in range(2):
                await premium.install(bot, db, 1, {})
            self.assertEqual(create.await_count, 1)
            self.assertEqual(create.await_args.args[2], "eleven")
            self.assertNotIn("emoji_slots", saved)
            self.assertEqual(main.BRANDS["figma"], "3333")
            for name, slug, label in (("ELEVEN READER ULTRA","elevenreader","ElevenReader"),
                                      ("ElevenReader Ultra","elevenreader","ElevenReader"),
                                      ("ELEVENLABS","elevenlabs","ElevenLabs"),
                                      ("Eleven Labs","elevenlabs","ElevenLabs")):
                self.assertEqual(main.brand_btn(name, []).icon_custom_emoji_id, logos[slug])
                self.assertEqual(brand_cards.identity({"name": name}), (slug, label))
            self.assertEqual(premium.brand_tile("elevenreader").getpixel((10,50))[:3], (0,0,0))
            self.assertEqual(premium.brand_tile("elevenlabs").getpixel((10,50))[:3], (255,255,255))

    def test_home_uses_free_space_when_website_hidden(self):
        def rows():
            _, keyboard = main.home_view(dict(balance=0, total_spent=0), NS(id=9, first_name="User"))
            return [[b.callback_data or b.url for b in row] for row in keyboard.inline_keyboard]

        with (patch.dict(main.S.OVR, {"home":{"hidden":["website"]}}, clear=True),
              patch.object(main.WEB, "enabled", return_value=True),
              patch.object(main.WEB, "site_url", return_value="https://example.org"),
              patch.object(main.RA, "enabled", return_value=True) as api,
              patch.object(main.C, "ADMIN_IDS", {9})):
            self.assertEqual(rows()[-2:], [["lang", "apiu"], ["adm"]])
            self.assertNotIn("https://example.org/", sum(rows(), []))
            api.return_value = False
            self.assertEqual(rows()[-2:], [["lang"], ["adm"]])
            api.return_value = True
            main.S.OVR.clear()
            self.assertEqual(rows()[-3:], [["https://example.org/", "apiu"], ["lang"], ["adm"]])
