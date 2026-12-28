"""Score tool calls: right tool, right arguments, valid JSON. The same scorer is used for every config."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA = {t["function"]["name"]: t["function"]["parameters"] for t in json.loads((ROOT / "data/tools.json").read_text())}
norm = lambda v: " ".join(v.split()) if isinstance(v, str) else v


def schema_ok(name, args):
    s = SCHEMA.get(name)
    if s is None or not isinstance(args, dict) or set(args) - set(s["properties"]) or set(s["required"]) - set(args): return False
    for k, v in args.items():
        p = s["properties"][k]
        if p["type"] == "string" and not isinstance(v, str): return False
        if p["type"] == "integer" and (not isinstance(v, int) or isinstance(v, bool)): return False
        if "enum" in p and v not in p["enum"]: return False
    return True


def score(r):
    exp, got = r["expect"], r.get("tool_calls") or []
    o = {"expected_tool": bool(exp), "json": True, "tool": False, "args": False, "ok": False, "why": ""}
    if r["error"]: return o | {"json": False, "why": "request error"}
    if exp is None:
        return o | {"ok": not got, "why": "" if not got else "called " + got[0]["name"] + " when a reply was right"}
    if len(got) != 1: return o | {"why": f"{len(got)} calls"}
    try: args = json.loads(got[0]["arguments"])
    except ValueError: return o | {"json": False, "why": "invalid JSON"}
    o["json"] = schema_ok(got[0]["name"], args); o["tool"] = got[0]["name"] == exp["name"]
    if not o["tool"]: return o | {"why": f"{got[0]['name']} instead of {exp['name']}"}
    free = set(exp["free_text"]); want = exp["arguments"]
    bad = [k for k in set(want) | set(args or {}) if (k in free and not str(args.get(k, "")).strip()) or (k not in free and norm(args.get(k)) != norm(want.get(k)))]
    o["args"] = not bad; o["ok"] = o["json"] and not bad
    return o | {"why": "" if o["ok"] else "arguments: " + ",".join(sorted(bad)) if bad else "schema"}


def report(path):
    rows = [json.loads(l) for l in open(path)]; s = [(r, score(r)) for r in rows]
    tool = [x for _, x in s if x["expected_tool"]]; none = [x for _, x in s if not x["expected_tool"]]
    pc = lambda v: round(100 * sum(v) / len(v), 2) if v else None
    return {"tool_steps": len(tool), "tool_call_accuracy": pc([x["ok"] for x in tool]), "right_tool": pc([x["tool"] for x in tool]), "right_args": pc([x["args"] for x in tool]),
            "valid_json": pc([x["json"] for x in tool]), "reply_steps": len(none), "no_call_accuracy": pc([x["ok"] for x in none]), "all_steps_accuracy": pc([x["ok"] for _, x in s])}, [(r, x) for r, x in s if not x["ok"]]


if __name__ == "__main__":
    for p in sys.argv[1:]:
        rep, bad = report(p); print(p, json.dumps(rep))
        for r, x in bad[:12]: print("   ", r["conv"], r["step"], x["why"], "| want", json.dumps((r["expect"] or {}).get("arguments"), ensure_ascii=False), "| got", json.dumps(r.get("tool_calls"), ensure_ascii=False)[:240])
