import gzip
import json
import unittest
from types import SimpleNamespace
from unittest.mock import ANY, AsyncMock, patch

import demo
import feed
import invites
import main
import premium
import theme
import webadmin


class MessageMotion(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.dict(theme.CE, on=True))
        self.enterContext(patch.dict(theme.EMO, {"shop": "1234", "pay": "1235"}, clear=True))
        self.enterContext(patch.dict(theme.BRANDS, {"chatgpt": "1236"}, clear=True))
        self.ids = {key: str(i + 2000) for i, key in enumerate(premium.MOTION_FILES)}
        self.enterContext(patch.dict(theme.MOTION, self.ids, clear=True))
        self.enterContext(patch.dict(invites.PAGE_EMOJIS, {}, clear=True))
        self.enterContext(patch.dict(feed.CFG, emoji={}, use_alert_theme=True))

    def test_motion_assets(self):
        stickers = premium.inputs("motion")
        self.assertLessEqual(len(stickers), 50)
        self.assertTrue(set(theme.SLOTS) <= self.ids.keys())
        for sticker in stickers:
            self.assertEqual(sticker.format, "animated")
            self.assertTrue(sticker.sticker.filename.endswith(".tgs"))
            self.assertLessEqual(len(sticker.sticker.data), 65536)
            animation = json.loads(gzip.decompress(sticker.sticker.data))
            self.assertEqual((animation["w"], animation["h"], animation["fr"]), (512, 512, 60))
            self.assertLessEqual(animation["op"], 180)
            self.assertEqual(animation["assets"], [])
            self.assertTrue(all(layer["ty"] == 4 for layer in animation["layers"]))
            # Some loops animate only rotation, opacity or position.
            transforms = [layer["ks"] for layer in animation["layers"]]
            transforms += [item for layer in animation["layers"] for group in layer["shapes"]
                           for item in group["it"] if item["ty"] == "tr"]
            self.assertTrue(any(prop.get("a") and len(prop["k"]) > 1
                                for transform in transforms for prop in transform.values()
                                if isinstance(prop, dict)))

    def test_buttons_and_text_are_separate(self):
        for style in ("success", "primary", "danger"):
            button = theme.btn("Shop", "shop", style, icon="shop")
            self.assertEqual(button.icon_custom_emoji_id, "1234")
            self.assertIsNone(button.style)
        product = {"name": "ChatGPT"}
        self.assertEqual(theme.brand_id(product), "1236")
        self.assertIn(self.ids["product"], theme.brand_tag(product))
        self.assertIn(self.ids["shop"], main.S.render("shop", title="Store", count=1, view="Grid"))
        self.assertNotIn('value="1236"', webadmin.compose_tools())
        self.assertIn(self.ids["shop"], webadmin.compose_tools())
        self.assertIn(self.ids["pay"], invites.page_emoji("pay"))
        for slot in feed.SLOTS:
            self.assertIn(self.ids[feed.MOTION_SLOTS[slot]], feed.e(slot))
        theme.MOTION.pop("shop")
        self.assertEqual(theme.E("shop"), theme.GLYPH["shop"])

    async def test_upload_waits_without_leaking_button_icons(self):
        theme.MOTION.clear()
        with (patch.object(theme, "SEPARATE_ICONS", True),
              patch.object(premium.asyncio, "sleep", AsyncMock()) as sleep,
              patch.object(premium, "provision", AsyncMock(side_effect=[
                  premium.TelegramRetryAfter(method=None, message="Wait", retry_after=301), self.ids]))):
            self.assertIsNone(theme.message_emoji_id("shop"))
            self.assertNotIn("tg-emoji", theme.brand_tag({"name": "ChatGPT"}))
            self.assertNotIn("tg-emoji", theme.E("pay", icons=theme.EMO))
            self.assertEqual(theme.btn("Shop", "shop", icon="shop").icon_custom_emoji_id, "1234")
            self.assertEqual(await premium.provision_with_retry(None, 1, "motion", "shopbot"), self.ids)
            sleep.assert_awaited_once_with(303)

    async def test_only_animated_pack_accepted(self):
        bot = AsyncMock()
        pack = SimpleNamespace(sticker_type="custom_emoji", stickers=[
            SimpleNamespace(custom_emoji_id=cid, is_animated=True) for cid in self.ids.values()])
        bot.get_sticker_set.return_value = pack
        self.assertEqual(await premium.provision(bot, 1, "motion", "shopbot"), self.ids)
        pack.stickers[-1].is_animated = False
        with self.assertRaises(ValueError):
            await premium.provision(bot, 1, "motion", "shopbot")

    async def test_save_and_skip_on_restart(self):
        db, bot = AsyncMock(), AsyncMock()
        bot.me.return_value = SimpleNamespace(id=7, username="shopbot")
        saved = {f"vl_icons_{kind}_7": premium.version(kind) for kind in premium.NAMES}
        db.get_setting.side_effect = saved.get
        db.set_setting.side_effect = saved.__setitem__
        referral = dict.fromkeys(invites.PAGE_LABELS, "1235")
        theme.MOTION.clear()
        with patch.object(premium, "provision", AsyncMock(return_value=self.ids)) as provision:
            await premium.install(bot, db, 1, referral)
            self.assertEqual(referral["pay"], self.ids["pay"])
            self.assertNotIn("emoji_slots", saved)
            theme.MOTION.clear()
            theme.MOTION.update(json.loads(saved["message_emoji_ids"]))
            await premium.install(bot, db, 1, referral)
            provision.assert_awaited_once_with(bot, 1, "motion", "shopbot", uploaded=[], checkpoint=ANY)
            self.assertEqual(theme.emoji_id("pay"), "1235")
            self.assertEqual(theme.message_emoji_id("pay"), self.ids["pay"])

    async def test_resume_tgs_without_duplicate_upload(self):
        bot = AsyncMock()
        item = SimpleNamespace
        missing = premium.TelegramBadRequest(method=None, message="STICKERSET_INVALID")
        ready = item(sticker_type="custom_emoji", stickers=[
            item(is_animated=True, custom_emoji_id=i) for i in self.ids.values()])
        bot.get_sticker_set.side_effect = [missing, missing, ready]
        files = [item(file_id=f"file_{k}") for k in self.ids]
        files.insert(2, premium.TelegramRetryAfter(method=None, message="Wait", retry_after=20))
        bot.upload_sticker_file.side_effect = files
        with patch.object(premium.asyncio, "sleep", AsyncMock()):
            result = await premium.provision_with_retry(bot, 1, "motion", "shopbot")
        self.assertEqual(result, self.ids)
        self.assertEqual(bot.upload_sticker_file.await_count, len(self.ids)+1)
        stickers = bot.create_new_sticker_set.await_args.kwargs["stickers"]
        self.assertEqual([s.sticker for s in stickers], [f"file_{k}" for k in self.ids])

    async def test_interim_animated_only(self):
        bot = AsyncMock()
        bot.get_sticker_set.return_value = SimpleNamespace(sticker_type="custom_emoji", stickers=[
            SimpleNamespace(emoji="💳", custom_emoji_id="1234", is_animated=True),
            SimpleNamespace(emoji="🎁", custom_emoji_id="111", is_animated=False),
            SimpleNamespace(emoji="🛍", custom_emoji_id="222", is_animated=True),
            SimpleNamespace(emoji="✨", custom_emoji_id="333", is_animated=True)])
        interim = await premium.interim_motion(bot)
        self.assertEqual(interim["shop"], "222")
        self.assertEqual(set(interim.values()), {"222","333"})

    async def test_resume_after_process_restart(self):
        bot, db = AsyncMock(), AsyncMock()
        saved = {}
        db.get_setting.side_effect = saved.get
        db.set_setting.side_effect = saved.__setitem__
        ready = SimpleNamespace(sticker_type="custom_emoji", stickers=[
            SimpleNamespace(is_animated=True, custom_emoji_id=i) for i in self.ids.values()])
        missing = premium.TelegramBadRequest(method=None, message="STICKERSET_INVALID")
        bot.get_sticker_set.side_effect = [missing, missing, ready]
        files = [SimpleNamespace(file_id=f"file_{k}") for k in self.ids]
        files.insert(3, InterruptedError())
        bot.upload_sticker_file.side_effect = files
        with patch.object(premium.asyncio, "sleep", AsyncMock()):
            with self.assertRaises(InterruptedError):
                await premium.provision_with_retry(bot, 1, "motion", "shopbot", db=db, marker="bot")
            result = await premium.provision_with_retry(bot, 1, "motion", "shopbot", db=db, marker="bot")
        self.assertEqual(result, self.ids)
        self.assertEqual(bot.upload_sticker_file.await_count, len(self.ids)+1)
        stickers = bot.create_new_sticker_set.await_args.kwargs["stickers"]
        self.assertEqual([s.sticker for s in stickers], [f"file_{k}" for k in self.ids])

    async def test_cooldowns_with_progress_resume(self):
        async def limited(*args, uploaded, checkpoint):
            if len(uploaded) >= 6:
                return self.ids
            uploaded.append(SimpleNamespace(sticker="staged"))
            raise premium.TelegramRetryAfter(method=None, message="Wait", retry_after=300)
        with (patch.object(premium, "provision", limited),
              patch.object(premium.asyncio, "sleep", AsyncMock()) as sleep):
            result = await premium.provision_with_retry(None, 1, "motion", "shopbot")
            self.assertEqual(result, self.ids)
            self.assertEqual(sleep.await_count, 6)
