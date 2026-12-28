"""Run one server config plus its benchmark inside one L40S container, then exit. Nothing is exposed to the internet.

  modal run serve/bench_app.py --config stock --plan smoke
"""
import datetime, json, pathlib, sys

import modal

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).parent))

VLLM = "vllm/vllm-openai@sha256:c2e25b009b8319d13555ef770547208444d6d5d8ab6eed6ef407871863a32ec1"  # tag v0.36.0-x86_64
GPU, CPU, MEM_GIB = "L40S", 8, 48
CARD_MIB = "46068"  # Modal has L40S cards with ECC on (46068 MiB) and off (49140 MiB, about 13% faster here). Only ECC-on cards are measured.
USD_S = 0.000553 + CPU * 0.0000131 + MEM_GIB * 0.00000222  # modal.com/pricing, read 2026-12-28

base = modal.Image.from_registry(VLLM).entrypoint([]).run_commands("ln -sf $(command -v python3) /usr/local/bin/python").env({"VLLM_USE_RUST_FRONTEND": "1", "VLLM_SERVER_DEV_MODE": "1", "VLLM_ENGINE_READY_TIMEOUT_S": "1800", "HF_HUB_OFFLINE": "1"})
patched = base.add_local_dir(ROOT / "serve/patches", "/opt/patches", copy=True).run_commands(
    "command -v patch || (apt-get update -qq && apt-get install -y -qq patch)",
    'site=$(python3 -c "import importlib.util as u,os;print(os.path.dirname(os.path.dirname(u.find_spec(\'vllm\').origin)))") && '
    'for p in /opt/patches/*.patch; do patch -p1 --fuzz 0 --no-backup-if-mismatch -d "$site" < "$p" || exit 1; done')
mount = lambda im: im.add_local_dir(ROOT / "bench", "/work/bench").add_local_dir(ROOT / "data", "/work/data").add_local_dir(ROOT / "serve", "/work/serve")
app = modal.App("fas-bench")
models = modal.Volume.from_name("fas-models")
cache = modal.Volume.from_name("fas-cache", create_if_missing=True)

# (users, conversations, copies, repeats, mode, greedy)
PLANS = {
    "smoke": [(1, 2, 1, 1, "natural", False), (8, 8, 1, 1, "natural", False)],
    "lengths": [(32, None, 1, 1, "natural", False)],
    "tune": [(1, 6, 1, 1, "speed", False), (8, 24, 1, 1, "speed", False), (32, 30, 2, 1, "speed", False)],
    "quality": [(32, None, 1, 1, "natural", True), (32, None, 1, 3, "natural", False)],
    "record": [(1, 4, 1, 1, "record", False)],
    # how many busy users stay above 15 tokens/s each; measured after the setup was fixed, not used to tune it
    "capacity": [(64, None, 2, 1, "speed", False), (96, None, 3, 1, "speed", False), (128, None, 4, 1, "speed", False), (192, None, 6, 1, "speed", False)],
    "capacity-stock": [(12, None, 1, 1, "speed", False), (16, None, 1, 1, "speed", False), (24, None, 1, 1, "speed", False)],
    "final": [(1, None, 1, 3, "speed", False), (8, None, 1, 3, "speed", False), (32, None, 1, 3, "speed", False)],
}


def _run(name, plan, split, tag):
    import os, re, subprocess, time, urllib.request

    sys.path.insert(0, "/work/serve")
    import kernel_cache
    from configs import command

    t_start = time.time(); _, cmd = command(name); out = pathlib.Path("/tmp/out"); out.mkdir(exist_ok=True)
    sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
    card = sh("nvidia-smi --query-gpu=memory.total,ecc.mode.current --format=csv,noheader")
    if not card.startswith(CARD_MIB): return {"REJECTED": f"{card} after {time.time() - t_start:.0f}s"}
    env = os.environ | kernel_cache.ENV; cache_from = kernel_cache.load(name)
    meta = {"config": name, "plan": plan, "split": split, "tag": tag, "started_utc": datetime.datetime.utcnow().isoformat() + "Z", "command": cmd, "image": VLLM,
            "gpu": sh("nvidia-smi --query-gpu=name,driver_version,memory.total,power.limit --format=csv,noheader"), "versions": sh("python3 -c \"import vllm,torch,transformers;print('vllm',vllm.__version__,'torch',torch.__version__,'transformers',transformers.__version__)\" 2>/dev/null | tail -1"),
            "card": card, "cpu": sh("lscpu | grep 'Model name'"), "model_revision": pathlib.Path("/models/Qwen4-35B-A3B-FP8/PINNED_REVISION.json").read_text(), "vllm_env": {k: v for k, v in env.items() if k.startswith("VLLM_")}, "usd_per_s": USD_S, "kernel_cache_from": cache_from, "cache_load_s": round(time.time() - t_start, 1)}
    log = open(out / "server.log", "w"); srv = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
    get = lambda p, m="GET": urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000" + p, method=m), timeout=30).read().decode()
    summaries, status = [], "ok"
    try:
        while True:
            if srv.poll() is not None: raise RuntimeError(f"server exited with {srv.returncode}")
            if time.time() - t_start > 1500: raise RuntimeError("server not ready after 1500 s")
            try: get("/health"); break
            except OSError: time.sleep(2)
        meta["ready_s"] = round(time.time() - t_start, 1); kernel_cache.save(name, cache)

        def client(users, convs, copies, rep, mode, greedy, sp, path):
            c = ["python3", "/work/bench/client.py", "--split", sp, "--users", str(users), "--copies", str(copies), "--rep", str(rep), "--mode", mode, "--out", str(path)]
            if convs: c += ["--convs", str(convs)]
            if greedy: c += ["--greedy"]
            p = subprocess.run(c, capture_output=True, text=True)
            if p.returncode: raise RuntimeError(p.stderr[-2000:])
            return json.loads(p.stdout.split("SUMMARY ")[1])

        counters = lambda: {k: float(v) for k, v in re.findall(r"^(vllm:(?:spec_decode\w*|prefix_cache\w*|num_preemptions\w*)_total)\{[^}]*\} (\S+)", get("/metrics"), re.M)}
        for users, convs, copies, reps, mode, greedy in PLANS[plan]:
            other = "tune" if split == "heldout" else "heldout"  # warm up on conversations that are not measured
            client(users, max(2, min(users, 30)), 1, 99, "natural", False, other, out / "warmup.jsonl")
            for rep in range(reps):
                get("/reset_prefix_cache", "POST"); client(1, 1, 1, 98, "natural", False, other, out / "warmup.jsonl")  # shared prompt back in cache
                b = counters(); s = client(users, convs, copies, rep, mode, greedy, split, out / f"requests-u{users}-r{rep}-{mode}{'-greedy' if greedy else ''}.jsonl"); d = counters()
                s["counters"] = {k: d[k] - b.get(k, 0) for k in d}; s["finished_utc"] = datetime.datetime.utcnow().isoformat() + "Z"
                summaries.append(s); print(name, json.dumps({k: round(v, 2) if isinstance(v, float) else v for k, v in s.items() if k != "counters"}), flush=True)
        (out / "warmup.jsonl").unlink(missing_ok=True)
    except Exception as e:
        status = f"FAILED: {e}"
    finally:
        srv.terminate()
        try: srv.wait(30)
        except Exception: srv.kill()
        log.close()
    meta |= {"status": status, "container_s": round(time.time() - t_start, 1), "est_usd": round((time.time() - t_start) * USD_S, 4), "gpu_after": sh("nvidia-smi --query-gpu=memory.used,temperature.gpu,clocks.sm --format=csv,noheader")}
    (out / "meta.json").write_text(json.dumps(meta, indent=1)); (out / "summary.json").write_text(json.dumps(summaries, indent=1))
    return {p.name: p.read_text() for p in out.iterdir()}


kw = dict(gpu=GPU, cpu=CPU, memory=MEM_GIB * 1024, timeout=2 * 3600, volumes={"/models": models, "/cache": cache}, max_containers=4, retries=0, single_use_containers=True)
@app.function(image=mount(base), **kw)
def stock(name, plan, split, tag):
    return _run(name, plan, split, tag)


@app.function(image=mount(patched), **kw)
def patched_vllm(name, plan, split, tag):
    return _run(name, plan, split, tag)


@app.local_entrypoint()
def main(config: str, plan: str = "tune", split: str = "tune", tag: str = ""):
    """--config takes a comma-separated list; the configs run in parallel, one container each."""
    from configs import command
    stamp = datetime.datetime.utcnow().strftime("%m%d-%H%M%S"); calls = []
    for i, c in enumerate(config.split(",")):
        f = stock if command(c)[0] == "stock" else patched_vllm
        calls.append((c, i, f.spawn(c, plan, split, tag)))
    for c, i, h in calls:
        d = ROOT / "evidence/raw" / f"{stamp}-{plan}-{split}-{c}{'-' + tag if tag else ''}-{i}"; d.mkdir(parents=True)
        try:
            files = h.get(); f = stock if command(c)[0] == "stock" else patched_vllm; tries = 0
            while "REJECTED" in files:  # a different kind of L40S: ask for another container
                print("REJECTED", c, files["REJECTED"], flush=True); tries += 1
                with open(ROOT / "evidence/spend.md", "a") as s: s.write(f"| {datetime.datetime.utcnow().isoformat()[:16]} | {d.name} | 15 | {15 * USD_S:.3f} | card refused: {files['REJECTED']} |\n")
                if tries > 8: raise RuntimeError("no ECC-on L40S after 9 tries")
                files = f.remote(c, plan, split, tag)
        except Exception as e: (d / "ERROR.txt").write_text(f"{type(e).__name__}: {e}"); print("ERROR", c, str(e)[:400]); continue
        for n, t in files.items(): (d / n).write_text(t)
        m = json.loads(files["meta.json"]); print("SAVED", d.name, m["status"], f"ready {m.get('ready_s')}s", f"${m['est_usd']}")
        with open(ROOT / "evidence/spend.md", "a") as s: s.write(f"| {m['started_utc'][:16]} | {d.name} | {m['container_s']} | {m['est_usd']:.3f} | {m['status'][:40]} |\n")


@app.function(image=mount(patched), cpu=2, memory=8192, timeout=600)
def check_patched():
    """CPU-only check that the patched image imports and that both patches are in place."""
    import subprocess
    r = subprocess.run(["bash", "-c", "python3 --version; python3 -c \"import vllm; print(vllm.__version__)\" 2>/dev/null | tail -1; "
        "d=$(python3 -c \"import importlib.util as u,os;print(os.path.dirname(u.find_spec('vllm').origin))\"); grep -c aux_hidden_states $d/models/qwen4_exp/nvidia/model.py; "
        "grep -c 'isinstance(x, torch.nn.Parameter)' $d/model_executor/kernels/linear/mixed_precision/marlin.py; python3 -c 'import aiohttp; print(\"aiohttp\", aiohttp.__version__)'"], capture_output=True, text=True)
    print("CHECK", r.stdout, r.stderr[-800:], flush=True)
