"""The gate refuses everything except the chat route with the right key.  uv run --with aiohttp python3 tests/test_gate.py"""
import asyncio, pathlib, secrets, sys

import aiohttp
from aiohttp import web

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "serve"))
import gate


async def serve(app):
    run = web.AppRunner(app); await run.setup(); site = web.TCPSite(run, "127.0.0.1", 0); await site.start(); return run, f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}"


async def main():
    seen = []
    async def up(req):
        if req.path != "/health": seen.append((req.path, await req.text()))
        return web.Response(text="data: hi\n\n", content_type="text/event-stream")
    a = web.Application(); a.router.add_route("*", "/{p:.*}", up); r1, gate.UPSTREAM = await serve(a)
    key = secrets.token_hex(24); r2, url = await serve(gate.make_app(key)); good = {"Authorization": f"Bearer {key}"}
    async with aiohttp.ClientSession() as s:
        async def st(m, p, h=None): 
            async with s.request(m, url + p, headers=h, data="{}") as r: return r.status, await r.text()
        for p in ("/v1/chat/completions", "/invocations", "/metrics", "/health", "/reset_prefix_cache", "/tokenize", "/v1/../invocations"):
            assert (await st("POST", p))[0] == 401, p
            assert (await st("POST", p, {"Authorization": "Bearer wrong"}))[0] == 401, p
        for m, p in (("POST", "/invocations"), ("GET", "/metrics"), ("GET", "/v1/chat/completions"), ("POST", "/v1/completions"), ("POST", "/v1/chat/completions/")):
            assert (await st(m, p, good))[0] == 404, p
        assert not seen, seen
        assert await st("POST", "/v1/chat/completions", good) == (200, "data: hi\n\n") and seen == [("/v1/chat/completions", "{}")], seen
    for k in ("", "short"):
        try: gate.make_app(k); raise AssertionError("accepted a weak key")
        except SystemExit: pass
    await r2.cleanup(); await r1.cleanup(); print("gate ok")


asyncio.run(main())
