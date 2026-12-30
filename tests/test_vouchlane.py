"""Offline deployment and Telegram identity tests."""
import os
import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import demo
import main

ROOT = Path(__file__).resolve().parents[1]


def config(**extra):
    env = dict(BOT_TOKEN="demo", SUPABASE_URL="https://db.invalid", SUPABASE_KEY="dummy",
               PYTHON_DOTENV_DISABLED="1", **extra)
    with patch.dict(os.environ, env, clear=True):
        return runpy.run_path(str(ROOT / "config.py"))


class HostingTests(unittest.TestCase):
    def test_railway(self):
        settings = config(RAILWAY_PROJECT_ID="demo", RAILWAY_PUBLIC_DOMAIN="bot.up.railway.app/", PORT="7777")
        self.assertEqual(settings['BASE_URL'], "https://bot.up.railway.app")
        self.assertEqual(settings['telegram_base_url'](), settings['BASE_URL'])
        self.assertEqual(settings['PORT'], 7777)

    def test_custom_origin_separate_from_telegram(self):
        for provider, url in [('RENDER_EXTERNAL_URL', 'https://bot.onrender.com'),
                              ('RAILWAY_PUBLIC_DOMAIN', 'https://bot.up.railway.app')]:
            settings = config(**{provider: url}, WEBHOOK_BASE_URL="https://payments.example/")
            self.assertEqual(settings["BASE_URL"], "https://payments.example")
            self.assertEqual(settings["telegram_base_url"](), url)

    def test_cloud_fails_closed_local_keeps_polling(self):
        for env in [dict(RAILWAY_PROJECT_ID="project"), dict(RENDER_SERVICE_ID="service"),
                    dict(WEBHOOK_BASE_URL="http://example.com"), dict(RAILWAY_PUBLIC_DOMAIN="host.io/x")]:
            with self.assertRaises(RuntimeError):
                config(**env)
        self.assertFalse(config()["BASE_URL"])

    def test_brand(self):
        self.assertEqual(config()["BOT_NAME"], "VouchLane")
        self.assertEqual(main.WEB.STORE_NAME, "VouchLane")
        self.assertIn('VouchLane', main.WEB.INDEX.read_text())


class ThemeTests(unittest.IsolatedAsyncioTestCase):
    async def test_banners_and_user_override(self):
        with patch.dict(main.T.banner_ids, {}, clear=True), patch.dict(main.S.OVR, {}, clear=True):
            for name in main.T.BANNERS:
                self.assertTrue(main.screen_banner(name).path.is_file())
            msg = AsyncMock()
            msg.answer_photo.return_value = SimpleNamespace(photo=[SimpleNamespace(file_id="cached")])
            await main._send_photo(msg, main.screen_banner("home"), "Hello", None)
            self.assertEqual(main.screen_banner("home"), "cached")
            main.S.set_photo("home", "custom")
            self.assertEqual(main.screen_banner("home"), "custom")
            self.assertIsNone(main.screen_banner("upi_qr"))

    async def test_invalid_photo_and_long_caption_fall_back_to_text(self):
        msg = AsyncMock()
        msg.answer_photo.side_effect = RuntimeError("unavailable image")
        for text in ["Welcome", "x"*1025]:
            await main.show(msg, text, None, "image")
            msg.answer.assert_awaited_with(text, reply_markup=None)
        self.assertEqual(msg.answer_photo.await_count, 1)

    def test_home_and_localization(self):
        with patch.dict(main.S.OVR, {}, clear=True), patch.object(main.C,'ADMIN_IDS',{9}):
            for lang in ["en", *main.S.TR]:
                token = main.S.LANG.set(lang)
                try:
                    for uid in [1,9]:
                        text, buttons = main.home_view(dict(balance=3,total_spent=4),
                                                       SimpleNamespace(id=uid,first_name="A & B"))
                        self.assertIn("VouchLane",text)
                        self.assertIn("A &amp; B",text)
                        self.assertNotIn("{",text)
                        callbacks = [b.callback_data for row in buttons.inline_keyboard for b in row]
                        self.assertEqual(callbacks[0],"shop")
                        self.assertEqual("adm" in callbacks,uid==9)
                finally:
                    main.S.LANG.reset(token)
