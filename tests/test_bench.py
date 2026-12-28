"""Local checks without a GPU: scorer behaviour, and the client against a scripted fake server.  python3 tests/test_bench.py"""
import asyncio, json, pathlib, sys, types

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "bench"))
import client, score
from aiohttp import web


def gold(exp):
    return [{"name": exp["name"], "arguments": json.dumps(exp["arguments"])}] if exp else []


def test_scorer():
    n = 0
    for split in ("tune", "heldout"):
        for c in client.load(split):
            for _, _, exp in client.steps(c):
                row = {"error": None, "expect": exp, "tool_calls": gold(exp)}; assert score.score(row)["ok"], exp; n += 1
                if exp:
                    assert not score.score(row | {"tool_calls": []})["ok"]
                    assert not score.score(row | {"tool_calls": [{"name": exp["name"], "arguments": "{bad"}]})["json"]
                    a = dict(exp["arguments"]); k = next((k for k in a if k not in exp["free_text"]), None)
                    if k:
                        a[k] = a[k] + 1 if isinstance(a[k], int) else a[k] + "x"
                        assert not score.score(row | {"tool_calls": [{"name": exp["name"], "arguments": json.dumps(a)}]})["ok"]
                    a = exp["arguments"] | {"extra": 1}
                    assert not score.score(row | {"tool_calls": [{"name": exp["name"], "arguments": json.dumps(a)}]})["ok"]
                else:
                    assert not score.score(row | {"tool_calls": [{"name": "cancel_order", "arguments": "{}"}]})["ok"]
    print("scorer ok on", n, "steps")


async def fake(request):
    b = await request.json(); r = web.StreamResponse(headers={"Content-Type": "text/event-stream"}); await r.prepare(request)
    await asyncio.sleep(.02)
    for i in range(4):
        await asyncio.sleep(.01)
        d = {"tool_calls": [{"index": 0, "function": {"name": "cancel_order" if i == 0 else None, "arguments": ['{"order', '_id": "TP', '-1"', "}"][i]}}]}
        await r.write(b"data: " + json.dumps({"choices": [{"delta": d}]}).encode() + b"\n\n")
    await r.write(b"data: " + json.dumps({"choices": [], "usage": {"prompt_tokens": 100, "completion_tokens": b["max_tokens"] if b.get("ignore_eos") else 12}}).encode() + b"\n\ndata: [DONE]\n\n")
    return r


async def test_client():
    app = web.Application(); app.router.add_post("/v1/chat/completions", fake); run = web.AppRunner(app); await run.setup()
    site = web.TCPSite(run, "127.0.0.1", 0); await site.start(); port = site._server.sockets[0].getsockname()[1]
    a = types.SimpleNamespace(url=f"http://127.0.0.1:{port}", model="m", effort="low", greedy=False)
    rows, s = await client.level(a, client.load("tune", 8), 4, 0, None)
    assert s["errors"] == 0 and json.loads(rows[0]["tool_calls"][0]["arguments"]) == {"order_id": "TP-1"}
    assert 25 < s["ttft_p50_ms"] < 60 and s["window_requests"] <= s["requests"], s
    _, s = await client.level(a, client.load("tune", 2), 8, 0, None); assert s["window_s"] == s["wall_s"] and s["total_tok_s"] < 1e4, s
    a.mode = "record"; rows, _ = await client.level(a, client.load("tune", 1), 1, 0, None); e = rows[0]["events"]; a.mode = "speed"
    assert len(e) == 4 and e[0][1] == "call" and e == sorted(e, key=lambda x: x[0]) and rows[0]["total_ms"] >= e[-1][0], e
    L = {f"{c['id']}:{i}": 40 for c in client.load("tune", 2) for i, _, _ in client.steps(c)}
    rows, s = await client.level(a, client.load("tune", 2), 1, 0, L)
    assert all(r["output_tokens"] == 40 for r in rows) and abs(s["user_tok_s"] - 40 / .065) < 200, s
    print("client ok", round(s["user_tok_s"]), "tok/s from the fake server"); await run.cleanup()


if __name__ == "__main__":
    test_scorer(); asyncio.run(test_client())
