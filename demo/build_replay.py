"""Turn two `record` runs into demo/replay.json.  python3 demo/build_replay.py evidence/raw/<stock run> evidence/raw/<tuned run>"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
import client

runs = {}
for side, d in zip(("stock", "tuned"), map(pathlib.Path, sys.argv[1:3])):
    meta = json.loads((d / "meta.json").read_text()); assert meta["status"] == "ok" and meta["split"] == "heldout", d
    rows = [json.loads(l) for l in next(d.glob("requests-*-record.jsonl")).read_text().splitlines()]; assert not any(r["error"] for r in rows), d
    runs[side] = (d.name, meta, {(r["conv"], r["step"]): r for r in rows})
assert runs["stock"][1]["config"] == "stock" and runs["stock"][1]["gpu"].split(",")[0] == runs["tuned"][1]["gpu"].split(",")[0]
convs = {c["id"]: c for c in client.load("heldout")}; races = []
for cid in dict.fromkeys(c for c, _ in runs["stock"][2]):
    idx = [i for i, _, _ in client.steps(convs[cid])]
    races.append({"conv": convs[cid]} | {s: [{"events": rows[cid, i]["events"], "total_ms": rows[cid, i]["total_ms"]} for i in idx] for s, (_, _, rows) in runs.items()})
out = {"recorded_utc": runs["stock"][1]["started_utc"], "source": " and ".join(f"evidence/raw/{n} ({m['config']})" for n, m, _ in runs.values()), "races": races}
(ROOT / "demo/replay.json").write_text(json.dumps(out, ensure_ascii=False)); print(len(races), "races")
for r in races: print(r["conv"]["id"], {s: round(sum(x["total_ms"] for x in r[s]) / 1e3, 1) for s in runs}, "s of model time")
