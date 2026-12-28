"""Key check in front of vLLM. vLLM's own --api-key leaves routes such as /invocations open, so it must not face the internet.

Only POST /v1/chat/completions with the right key is forwarded. Everything else is refused here. The port opens once vLLM is ready.
"""
import asyncio, hmac, os

import aiohttp
from aiohttp import web

UPSTREAM = os.environ.get("GATE_UPSTREAM", "http://127.0.0.1:8001")


def make_app(key):
    if len(key) < 32: raise SystemExit("VLLM_API_KEY is missing or shorter than 32 characters")
    want = f"Bearer {key}".encode()

    async def handle(req):
        if not hmac.compare_digest(req.headers.get("Authorization", "").encode(), want): return web.Response(status=401, text="missing or wrong key")
        if (req.method, req.path) != ("POST", "/v1/chat/completions"): return web.Response(status=404)
        async with req.app["http"].post(UPSTREAM + req.path, data=await req.read(), headers={"Content-Type": "application/json", "Authorization": want.decode()}) as r:
            out = web.StreamResponse(status=r.status, headers={"Content-Type": r.headers.get("Content-Type", "application/json"), "Cache-Control": "no-cache"}); await out.prepare(req)
            async for chunk in r.content.iter_any(): await out.write(chunk)
        return out

    async def up(app):
        app["http"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=900), connector=aiohttp.TCPConnector(limit=0))
        while True:
            try:
                async with app["http"].get(UPSTREAM + "/health") as r:
                    if r.status == 200: return
            except aiohttp.ClientError: pass
            await asyncio.sleep(1)

    async def down(app): await app["http"].close()
    app = web.Application(client_max_size=4 * 2**20); app.on_startup.append(up); app.on_cleanup.append(down); app.router.add_route("*", "/{path:.*}", handle)
    return app


if __name__ == "__main__":
    web.run_app(make_app(os.environ.get("VLLM_API_KEY", "")), host="0.0.0.0", port=8000, access_log=None)
