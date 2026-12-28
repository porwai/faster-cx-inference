"""Local demo server.  python3 demo/server.py  ->  http://127.0.0.1:8765

Replay mode needs nothing else. Live mode needs STOCK_URL and TUNED_URL (printed by `modal deploy serve/live_app.py`) and the key,
read from VLLM_API_KEY in the environment or in .env. The key stays in this process; the browser never sees it.
"""
import json, os, pathlib, sys

import aiohttp
from aiohttp import web

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
import client

KEY = os.environ.get("VLLM_API_KEY", "")
if not KEY and (ROOT / ".env").exists():
    KEY = next((l.split("=", 1)[1].strip() for l in (ROOT / ".env").read_text().splitlines() if l.startswith("VLLM_API_KEY=")), "")

URLS = {"stock": os.environ.get("STOCK_URL", ""), "tuned": os.environ.get("TUNED_URL", "")}
CONVS = {c["id"]: c for c in client.load("heldout")}


async def info(_):
    return web.json_response({"live": bool(KEY) and all(URLS.values()), "conversations": [{"id": c["id"], "turns": c["user_turns"], "first": c["messages"][0]["content"]} for c in list(CONVS.values())[:12]]})


async def conv(req):
    c = CONVS.get(req.match_info["id"])
    return web.json_response(c) if c else web.Response(status=404)


async def chat(req):
    side, cid, idx = req.match_info["side"], req.match_info["id"], int(req.match_info["step"])
    if side not in URLS or not URLS[side] or cid not in CONVS: return web.Response(status=404, text="live endpoint not configured")
    msgs = next((m for i, m, _ in client.steps(CONVS[cid]) if i == idx), None)
    if msgs is None: return web.Response(status=404)
    body = {"model": "qwen4", "messages": msgs, "tools": client.TOOLS, "tool_choice": "auto", "stream": True, "stream_options": {"include_usage": True, "continuous_usage_stats": True},
            "max_tokens": 1024, "seed": client.seed_of(cid, idx), "chat_template_kwargs": {"reasoning_effort": "low"}, **client.SAMPLING}
    out = web.StreamResponse(headers={"Content-Type": "text/event-stream", "Cache-Control": "no-cache"})
    async with req.app["http"].post(URLS[side].rstrip("/") + "/v1/chat/completions", json=body, headers={"Authorization": f"Bearer {KEY}"}) as r:
        if r.status != 200: return web.Response(status=502, text=f"upstream HTTP {r.status}")
        await out.prepare(req)
        async for chunk in r.content.iter_any(): await out.write(chunk)
    return out


async def on_start(app): app["http"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=900))
async def on_stop(app): await app["http"].close()

app = web.Application(); app.on_startup.append(on_start); app.on_cleanup.append(on_stop)
app.router.add_get("/", lambda r: web.FileResponse(ROOT / "demo/index.html"))
app.router.add_get("/replay.json", lambda r: web.FileResponse(ROOT / "demo/replay.json"))
app.router.add_get("/api/info", info); app.router.add_get("/api/conv/{id}", conv); app.router.add_post("/api/chat/{side}/{id}/{step}", chat)

if __name__ == "__main__":
    web.run_app(app, host="127.0.0.1", port=int(os.environ.get("PORT", 8765)))
