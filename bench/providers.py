"""Compare our tuned server with hosted APIs: same client, same data centre, same chats, 1 user, over the internet.

  modal run bench/providers.py --our-url https://...      (deploy serve/live_app.py first; this address is its Tuned server)

Keys come from environment variables or .env and are passed to the client container for one run only. They are never printed or saved.
Every API gets the same request: same messages, tools, sampling and seed, reasoning effort low, and stock's reply length as the upper limit.
"""
import datetime, json, os, pathlib, sys

import modal

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODEL = "Qwen/Qwen4-35B-A3B"
# precision: as listed on modelgrep.com on the day of the run. usd_per_m: input, cached input, output; standard tier.
PROVIDERS = {
    "ours": {"key": ["VLLM_API_KEY"], "model": "qwen4", "precision": "4-bit", "tier": "own GPU, no other users"},
    "coreweave": {"url": "https://api.inference.wandb.ai", "key": ["WANDB_API_KEY"], "precision": "bf16", "tier": "standard", "usd_per_m": [.06, .003, .36]},
    "deepinfra": {"url": "https://api.deepinfra.com/v1/openai", "key": ["DEEPINFRA_API_KEY"], "precision": "fp4", "tier": "standard", "usd_per_m": [.06, .003, .36]},
    "modal": {"key": ["MODAL_PROXY_TOKEN_ID", "MODAL_PROXY_TOKEN_SECRET"], "precision": "fp8", "tier": "standard", "usd_per_m": [.06, .003, .36], "affinity": True},
}
REGION = "us-east"
image = modal.Image.debian_slim("3.12").pip_install("aiohttp==3.13.2")
if modal.is_local(): image = image.add_local_dir(ROOT / "bench", "/work/bench").add_local_dir(ROOT / "data", "/work/data")
app = modal.App("fas-providers")


@app.function(image=image, cpu=1, memory=1024, region=REGION, timeout=3600, retries=0, max_containers=4)
def measure(name, spec, convs):
    import argparse, asyncio, time
    sys.path.insert(0, "/work/bench"); import client
    url = spec["url"].removesuffix("/v1/openai")
    if spec["url"].endswith("/v1/openai"):  # DeepInfra puts the OpenAI routes under /v1/openai
        post = client.aiohttp.ClientSession.post
        client.aiohttp.ClientSession.post = lambda s, u, **k: post(s, u.replace("/v1/chat", "/v1/openai/chat"), **k)
    a = argparse.Namespace(url=url, model=spec["model"], effort="low", greedy=False, mode="hosted", affinity=spec.get("affinity", False), headers={"Authorization": "Bearer " + ".".join(os.environ[k] for k in spec["key"])})
    lengths = json.loads(pathlib.Path("/work/data/lengths.json").read_text()); utc = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    warm, _ = asyncio.run(client.level(a, client.load("tune", 2), 1, int(time.time()), None))  # wakes the server and loads the shared prompt; not measured
    if all(r["error"] for r in warm): return {"error": warm[0]["error"]}
    start = utc(); rows, s = asyncio.run(client.level(a, client.load("heldout", convs), 1, 0, lengths))
    s |= {"provider": name, "started_utc": start, "finished_utc": utc(), "client_cloud": os.environ.get("MODAL_CLOUD_PROVIDER"), "client_region": os.environ.get("MODAL_REGION")}
    return {"rows": rows, "summary": s}


@app.local_entrypoint()
def main(our_url: str = "", modal_url: str = "", modal_model: str = MODEL, only: str = "", convs: int = 0):
    env = dict(l.split("=", 1) for l in (ROOT / ".env").read_text().splitlines() if "=" in l) if (ROOT / ".env").exists() else {}
    env |= {k: v for k, v in os.environ.items() if v}; urls = {"ours": our_url, "modal": modal_url or env.get("MODAL_MODEL_API_URL", "")}; jobs = {}
    for n, p in PROVIDERS.items():
        spec = {"model": modal_model if n == "modal" else MODEL} | p | ({"url": urls[n].rstrip("/")} if n in urls else {})
        missing = [k for k in p["key"] if not env.get(k)] + ([] if spec["url"] else ["address"])
        if only and n not in only.split(","): continue
        if missing: print("SKIPPED", n, "missing", missing); continue
        jobs[n] = (spec, measure.with_options(secrets=[modal.Secret.from_dict({k: env[k] for k in p["key"]})]).spawn(n, spec, convs or None))
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%m%d-%H%M%S")
    for n, (spec, h) in jobs.items():
        try: got = h.get()
        except Exception as e: got = {"error": f"{type(e).__name__}: {e}"}
        if "error" in got: print("ERROR", n, got["error"][:400]); continue
        d = ROOT / "evidence/raw" / f"{stamp}-providers-heldout-{n}"; d.mkdir(parents=True); s = got["summary"]
        (d / "requests-u1-r0-hosted.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in got["rows"]))
        api = 0 if n == "ours" else ((s["prompt_tokens"] - s["cached_tokens"]) * spec["usd_per_m"][0] + s["cached_tokens"] * spec["usd_per_m"][1] + s["output_tokens"] * spec["usd_per_m"][2]) / 1e6
        s |= {"precision": spec["precision"], "tier": spec["tier"], "usd_per_m": spec.get("usd_per_m"), "api_usd": round(api, 4), "model": spec["model"]}
        (d / "summary.json").write_text(json.dumps(s, indent=1))
        print("SAVED", d.name, f"{s['user_tok_s']:.1f} tok/s, first token {s['ttft_p50_ms']:.0f} ms, {s['output_tokens'] / max(1, s['requests'] - s['errors']):.0f} tokens per reply, prompt {s['mean_prompt_tokens']:.0f}, errors {s['errors']}, ${api:.3f}, {s['client_region']}")
