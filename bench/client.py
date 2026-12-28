"""Closed-loop benchmark client. Each simulated user plays whole conversations, one request at a time.

speed:   every request is forced to its preset output length (lengths.json), so all configs write equal tokens.
natural: the model stops by itself; used for tool-call accuracy and to derive lengths.json.
record:  natural, and every streamed event is kept with its arrival time, for the demo replay.
hosted:  for public APIs (bench/providers.py): the preset length is an upper limit, because not every API can force a length.
"""
import argparse, asyncio, hashlib, json, pathlib, statistics as st, time

import aiohttp

ROOT = pathlib.Path(__file__).resolve().parent.parent
SYSTEM = (ROOT / "data/system_prompt.md").read_text()
TOOLS = json.loads((ROOT / "data/tools.json").read_text())
SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20}  # model card, thinking mode
GREEDY = {"temperature": 0.0}


def load(split, n=None, copies=1):
    convs = [json.loads(l) for l in (ROOT / f"data/{split}.jsonl").read_text().splitlines()][:n]
    out = []
    for c in range(copies):
        for x in convs:
            x = json.loads(json.dumps(x)); x["copy"] = c
            if c:  # a copy must not reuse the original's cached history: make it differ from its first user message on
                x["messages"][0]["content"] = f"[chat {c}] " + x["messages"][0]["content"]
            out.append(x)
    return out


def steps(conv):
    clean = [{k: v for k, v in m.items() if k != "expect"} for m in conv["messages"]]
    for i, m in enumerate(conv["messages"]):
        if m["role"] == "assistant":
            yield i, [{"role": "system", "content": SYSTEM}] + clean[:i], m["expect"]


def seed_of(*parts):
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16) & 0x7FFFFFFF


async def one(session, a, conv, idx, msgs, expect, rep, lengths):
    body = {"model": a.model, "messages": msgs, "tools": TOOLS, "tool_choice": "auto", "stream": True,
            "stream_options": {"include_usage": True}, "seed": seed_of(conv["id"], conv["copy"], idx, rep),
            "chat_template_kwargs": {"reasoning_effort": a.effort}, **(GREEDY if a.greedy else SAMPLING)}
    hosted = getattr(a, "mode", "") == "hosted"
    if hosted: body["reasoning_effort"] = body.pop("chat_template_kwargs")["reasoning_effort"]
    if lengths:
        n = lengths[f"{conv['id']}:{idx}"]; body |= {"max_tokens": n} if hosted else {"max_tokens": n, "ignore_eos": True}
    else:
        body["max_tokens"] = 2048
    r = {"conv": conv["id"], "copy": conv["copy"], "step": idx, "rep": rep, "expect": expect, "error": None}
    text, think, calls, first, usage, fin = "", "", {}, None, None, None
    events = [] if getattr(a, "mode", "") == "record" else None
    if events is not None: body["stream_options"] = {"include_usage": True, "continuous_usage_stats": True}
    r["t0"] = time.perf_counter()
    try:
        headers = {"Modal-Routing-Affinity-Key": f"{conv['id']}-{rep}"} if getattr(a, "affinity", False) else None
        async with session.post(a.url + "/v1/chat/completions", json=body, headers=headers) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status}: {(await resp.text())[:300]}")
            async for raw in resp.content:
                if not raw.startswith(b"data: ") or raw.startswith(b"data: [DONE]"):
                    continue
                ev = json.loads(raw[6:])
                if ev.get("error"): raise RuntimeError(str(ev["error"])[:300])
                usage = ev.get("usage") or usage
                for ch in ev.get("choices", []):
                    d = ch.get("delta") or {}; fin = ch.get("finish_reason") or fin
                    th = d.get("reasoning") or d.get("reasoning_content") or ""
                    if first is None and (d.get("content") or th or d.get("tool_calls")): first = time.perf_counter()
                    text += d.get("content") or ""; think += th
                    if events is not None:
                        ms, n = round((time.perf_counter() - r["t0"]) * 1e3, 1), (usage or {}).get("completion_tokens", 0)
                        for tc in d.get("tool_calls") or []:
                            f = tc.get("function") or {}; events.append([ms, "call", (f["name"] + " " if f.get("name") else "") + (f.get("arguments") or ""), n])
                        if th: events.append([ms, "think", "", n])
                        if d.get("content"): events.append([ms, "text", d["content"], n])
                    for tc in d.get("tool_calls") or []:
                        s = calls.setdefault(tc.get("index", 0), {"name": "", "arguments": ""}); f = tc.get("function") or {}
                        s["name"] += f.get("name") or ""; s["arguments"] += f.get("arguments") or ""
    except Exception as e:  # a failed request is recorded, never dropped
        r["error"] = f"{type(e).__name__}: {e}"
    r["t1"] = time.perf_counter(); r["t_first"] = first or r["t1"]
    u = usage or {}
    r |= {"prompt_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0),
          "cached_tokens": ((u.get("prompt_tokens_details") or {}).get("cached_tokens")), "finish": fin}
    if not lengths:
        r |= {"text": text, "reasoning": think, "tool_calls": [calls[k] for k in sorted(calls)]}
    if events is not None: r |= {"events": events, "total_ms": round((r["t1"] - r["t0"]) * 1e3, 1)}
    return r


async def level(a, convs, users, rep, lengths):
    q = asyncio.Queue(); [q.put_nowait(c) for c in convs]; rows = []; drained = [None]
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=0), timeout=aiohttp.ClientTimeout(total=900), read_bufsize=2**20, headers=getattr(a, "headers", None)) as s:
        async def user():
            while True:
                try: c = q.get_nowait()
                except asyncio.QueueEmpty:
                    drained[0] = drained[0] or time.perf_counter(); return
                for idx, msgs, exp in steps(c): rows.append(await one(s, a, c, idx, msgs, exp, rep, lengths))
        t0 = time.perf_counter(); await asyncio.gather(*[user() for _ in range(users)]); t1 = time.perf_counter()
    return rows, summarize(rows, users, t0, t1, drained[0], len(convs))


def pct(v, p):
    v = sorted(v); k = (len(v) - 1) * p; f = int(k); return v[f] + (v[min(f + 1, len(v) - 1)] - v[f]) * (k - f)


def summarize(rows, users, t0, t1, drained, nconv):
    """Rates use the steady window: requests finished while every user was still busy (all requests at 1 user, or when there are fewer chats than users)."""
    ok = [r for r in rows if not r["error"]]
    end = t1 if users == 1 or users > nconv else drained  # with fewer chats than users there is no moment when everyone is busy
    w = [r for r in ok if r["t1"] <= end] or ok
    ttft = [(r["t_first"] - r["t0"]) * 1e3 for r in w]
    tok, busy = sum(r["output_tokens"] for r in w), sum(r["t1"] - r["t0"] for r in w)
    dec = sum(r["t1"] - r["t_first"] for r in w)
    per_req = [r["output_tokens"] / (r["t1"] - r["t0"]) for r in w]
    win = end - t0
    return {"users": users, "requests": len(rows), "errors": len(rows) - len(ok), "window_requests": len(w), "output_tokens": sum(r["output_tokens"] for r in ok),
            "user_tok_s": tok / busy, "user_tok_s_p50": st.median(per_req), "decode_tok_s": (tok - len(w)) / dec if dec else 0,
            "total_tok_s": sum(r["output_tokens"] for r in w) / win, "ttft_p50_ms": pct(ttft, .5), "ttft_p95_ms": pct(ttft, .95),
            "wall_s": t1 - t0, "window_s": win, "conversations": nconv, "conv_per_s": (len(w) / len(rows)) * nconv / win if rows else 0,
            "mean_prompt_tokens": st.mean(r["prompt_tokens"] for r in ok) if ok else 0, "cached_tokens": sum(r["cached_tokens"] or 0 for r in ok), "prompt_tokens": sum(r["prompt_tokens"] for r in ok)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8000"); p.add_argument("--model", default="qwen4"); p.add_argument("--split", default="tune")
    p.add_argument("--users", type=int, default=1); p.add_argument("--convs", type=int); p.add_argument("--copies", type=int, default=1)
    p.add_argument("--rep", type=int, default=0); p.add_argument("--mode", choices=["speed", "natural", "record"], default="speed")
    p.add_argument("--greedy", action="store_true"); p.add_argument("--effort", default="low"); p.add_argument("--out", required=True)
    a = p.parse_args()
    lengths = json.loads((ROOT / "data/lengths.json").read_text()) if a.mode == "speed" else None
    rows, s = asyncio.run(level(a, load(a.split, a.convs, a.copies), a.users, a.rep, lengths))
    s |= {"split": a.split, "mode": a.mode, "rep": a.rep, "greedy": a.greedy, "effort": a.effort}
    with open(a.out, "w") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print("SUMMARY " + json.dumps(s))


if __name__ == "__main__":
    main()
