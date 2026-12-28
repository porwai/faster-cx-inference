"""Build evidence/results.csv and evidence/quality.csv from evidence/raw/. Nothing is typed in by hand.

  python3 bench/collect.py            rebuild both files and print the medians
"""
import csv, json, pathlib, statistics as st, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent; RAW = ROOT / "evidence/raw"
sys.path.insert(0, str(ROOT / "bench"))
import score

F = ["run", "config", "split", "plan", "mode", "greedy", "users", "rep", "user_tok_s", "decode_tok_s", "total_tok_s", "ttft_p50_ms", "ttft_p95_ms", "usd_per_1000_conversations", "output_tokens", "requests", "errors",
     "tokens_per_step", "prefix_hit_rate", "window_requests", "window_s", "wall_s", "gpu", "gpu_mib", "started_utc"]


def runs():
    for d in sorted(RAW.iterdir()):
        if (d / "meta.json").exists(): yield d, json.loads((d / "meta.json").read_text()), json.loads((d / "summary.json").read_text())


def rows():
    for d, m, s in runs():
        for x in s:
            c = x.get("counters", {}); g = lambda k: c.get(f"vllm:{k}_total", 0)
            dr = g("spec_decode_num_drafts")
            if x["users"] > x["conversations"]:  # summaries written before the client handled this case used an empty window
                x = x | {"window_s": x["wall_s"], "total_tok_s": x["output_tokens"] / x["wall_s"], "conv_per_s": x["conversations"] / x["wall_s"]}
            yield {**{k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items() if k in F}, "run": d.name, "config": m["config"], "plan": m["plan"], "gpu": m["gpu"].split(",")[0], "gpu_mib": int(m["gpu"].split(",")[2].split()[0]), "started_utc": m["started_utc"][:19],
                   "usd_per_1000_conversations": round(1000 * m["usd_per_s"] / x["conv_per_s"], 3) if x["conv_per_s"] else None,
                   "tokens_per_step": round(1 + g("spec_decode_num_accepted_tokens") / dr, 3) if dr else None,
                   "prefix_hit_rate": round(g("prefix_cache_hits") / g("prefix_cache_queries"), 4) if g("prefix_cache_queries") else None}


def main():
    R = list(rows())
    with open(ROOT / "evidence/results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, F); w.writeheader(); w.writerows(R)
    Q = []
    for d, m, s in runs():
        for p in sorted(d.glob("requests-*-natural*.jsonl")):
            if m["plan"] not in ("quality",): continue
            rep, _ = score.report(p); Q.append({"run": d.name, "config": m["config"], "split": m["split"], "sampling": "greedy" if "greedy" in p.name else "temperature 1.0", "rep": p.name.split("-")[2][1:], **rep})
    if Q:
        with open(ROOT / "evidence/quality.csv", "w", newline="") as f:
            w = csv.DictWriter(f, list(Q[0])); w.writeheader(); w.writerows(Q)
    groups = {}
    for r in R:
        if r["mode"] == "speed" and r["gpu_mib"] == 46068: groups.setdefault((r["split"], r["users"], r["config"]), []).append(r)
    print("runs on ECC-off cards, listed in results.csv but not compared:", sorted({r["config"] for r in R if r["gpu_mib"] != 46068}))
    print(f"{'split':8}{'users':>6} {'config':22}{'n':>3}{'user tok/s':>11}{'min':>8}{'max':>8}{'decode':>8}{'total':>8}{'ttft50':>8}{'ttft95':>8}{'$/1k':>8}{'tok/step':>9}{'hit':>7}{'vs stock':>9}")
    for (sp, u, c), v in sorted(groups.items(), key=lambda k: (k[0][0], k[0][1], -st.median(x["user_tok_s"] for x in k[1]))):
        md = lambda k: st.median(x[k] or 0 for x in v); base = groups.get((sp, u, "stock")); t = [x["user_tok_s"] for x in v]
        print(f"{sp:8}{u:>6} {c:22}{len(v):>3}{md('user_tok_s'):>11.1f}{min(t):>8.1f}{max(t):>8.1f}{md('decode_tok_s'):>8.1f}{md('total_tok_s'):>8.0f}{md('ttft_p50_ms'):>8.0f}{md('ttft_p95_ms'):>8.0f}{md('usd_per_1000_conversations'):>8.2f}{md('tokens_per_step'):>9.2f}{md('prefix_hit_rate'):>7.2f}"
              + (f"{md('user_tok_s') / st.median(x['user_tok_s'] for x in base):>8.2f}x" if base else ""))
    for q in Q: print("quality", q["config"], q["split"], q["sampling"], q["rep"], q["tool_call_accuracy"], q["no_call_accuracy"], q["all_steps_accuracy"], q["valid_json"])


if __name__ == "__main__":
    main()
