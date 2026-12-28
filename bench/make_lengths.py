"""Fix the output length of every request to what stock vLLM wrote when it stopped by itself.  python3 bench/make_lengths.py RUN_DIR..."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent; out = {}
for d in sys.argv[1:]:
    assert json.loads((pathlib.Path(d) / "meta.json").read_text())["config"] == "stock"
    for l in open(pathlib.Path(d) / "requests-u32-r0-natural.jsonl"):
        r = json.loads(l); assert not r["error"], r; out[f"{r['conv']}:{r['step']}"] = max(8, r["output_tokens"])
(ROOT / "data/lengths.json").write_text(json.dumps(dict(sorted(out.items())), indent=0) + "\n")
v = sorted(out.values()); print(len(v), "requests, mean", round(sum(v) / len(v), 1), "median", v[len(v) // 2], "p95", v[int(len(v) * .95)], "max", v[-1])
