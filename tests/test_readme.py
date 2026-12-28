"""Recompute every linked number in README.md from the raw log it links to.  python3 tests/test_readme.py

A checked number looks like [280.2](evidence/raw/RUN/summary.json "user_tok_s, 1 user"). The title says which value it is:
  METRIC, N users             median over the repeats in that run
  METRIC, N users, vs RUNS    that median divided by the median of other runs (joined by +), rounded down
  METRIC, mean of 3 passes    tool calls scored again from the saved answers (the three passes at temperature 1.0)
"""
import json, math, pathlib, re, statistics as st, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent; RAW = ROOT / "evidence/raw"
sys.path.insert(0, str(ROOT / "bench"))
import score


def values(run, metric, users):
    m = json.loads((RAW / run / "meta.json").read_text()) if (RAW / run / "meta.json").exists() else {}
    for s in json.loads((RAW / run / "summary.json").read_text()):
        if s["users"] != users: continue
        assert s["errors"] == 0, run
        yield 1000 * m["usd_per_s"] / s["conv_per_s"] if metric == "usd_per_1000_chats" else s[metric]


def expected(run, title):
    metric, *rest = title.split(", ")
    if rest == ["mean of 3 passes"]: return st.mean(score.report(p)[0][metric] for p in sorted((RAW / run).glob("requests-*-natural.jsonl"))), False
    users = int(rest[0].split()[0]); v = st.median(values(run, metric, users))
    if len(rest) == 1: return v, False
    return v / st.median(x for r in rest[1].removeprefix("vs ").split("+") for x in values(r, metric, users)), True


def main():
    text = (ROOT / "README.md").read_text(); n = bad = 0
    for shown, run, title in re.findall(r'\[\*{0,2}\$?([\d.,]+)[^\]]*\]\(evidence/raw/([^/)]+)/?[^ )]*? "([^"]+)"\)', text):
        want, ratio = expected(run, title); d = len(shown.split(".")[1]) if "." in shown else 0; got = float(shown.replace(",", ""))
        ok = abs(got - (math.floor(want * 10**d) / 10**d if ratio else want)) <= (1e-9 if ratio else .5000001 / 10**d); n += 1
        if not ok: bad += 1; print("WRONG", shown, "log says", want, run, title)
    for link in re.findall(r'\]\((?!http|#)([^ )]+)', text):
        if not (ROOT / link).exists(): bad += 1; print("BROKEN LINK", link)
    print(f"{n} numbers checked against raw logs, {bad} problems"); sys.exit(bool(bad) or not n)


if __name__ == "__main__":
    main()
