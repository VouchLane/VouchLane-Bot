"""Offline Docker smoke test. Run through tests/hosting.sh with no network access."""
import asyncio
import os
from pathlib import Path
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import TestClient, TestServer

import main

assert os.getuid() == 10001 and not Path(".env").exists()
assert Path("banners/home.jpg").read_bytes().startswith(b"\xff\xd8")


def close_task(coro):
    coro.close()


async def check(app, host, port):
    assert (host, port) == ("0.0.0.0", 8123)
    async with TestClient(TestServer(app)) as client:
        for path in ("/health", "/", "/api/docs", "/reseller/panel", "/reseller/assets/mark.svg", "/admin"):
            response = await client.get(path)
            assert response.status == 200, (path, response.status)
            await response.read()
        if main.WEB.enabled():
            assert b"VouchLane" in await (await client.get("/")).read()
            assert (await client.get("/w/assets/mark.svg")).status == 200
        url = main.Bot.set_webhook.await_args.args[0]
        base = main.C.telegram_base_url()
        assert url.startswith(base + "/webhook/")
        response = await client.post(url.removeprefix(base), json={})
        assert response.status == 401
        print("OK", base, "website", main.WEB.enabled())


def runner(*args, **kwargs):
    asyncio.run(check(*args, **kwargs))


with (
    patch.object(main.web, "run_app", runner),
    patch.object(main.Bot, "set_webhook", AsyncMock()),
    patch.multiple(main, check_store_schema=AsyncMock(), load_markups=AsyncMock(),
                   first_start_setup=AsyncMock(), spawn=close_task),
    patch.object(main.db, "_req", AsyncMock(return_value=[])),
    patch.object(main.feed, "start", AsyncMock()),
    patch.object(main.offer, "start", AsyncMock()),
    patch.object(main.RA, "start", AsyncMock()),
):
    main.main()
