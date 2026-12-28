"""Local demo server.  python3 demo/server.py  ->  http://127.0.0.1:8765

Replay mode needs nothing else. Live mode needs STOCK_URL, TUNED_URL, and FAS_API_KEY (the vLLM key) in the environment,
plus MODAL_KEY and MODAL_SECRET (a Modal proxy token). Keys stay in this process; the browser never sees them.
"""
import json, os, pathlib, sys

import aiohttp
from aiohttp import web

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
import client

URLS = {"stock": os.environ.get("STOCK_URL", ""), "tuned": os.environ.get("TUNED_URL", "")}
CONVS = {c["id"]: c for c in client.load("heldout")}


def headers():
    h = {"Authorization": f"Bearer {os.environ.get('FAS_API_KEY', '')}"}
    if os.environ.get("MODAL_KEY"): h |= {"Modal-Key": os.environ["MODAL_KEY"], "Modal-Secret": os.environ.get("MODAL_SECRET", "")}
    return h


async def info(_):
    return web.json_response({"live": all(URLS.values()), "conversations": [{"id": c["id"], "turns": c["user_turns"], "first": c["messages"][0]["content"]} for c in list(CONVS.values())[:12]]})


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
    async with req.app["http"].post(URLS[side].rstrip("/") + "/v1/chat/completions", json=body, headers=headers()) as r:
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
