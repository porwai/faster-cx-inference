"""Draw evidence/speed.png from evidence/results.csv (held-out final runs only).  uv run --with matplotlib python3 bench/chart.py"""
import csv, pathlib, statistics as st, sys

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "serve"))
from configs import TUNED_FOR
R = [r for r in csv.DictReader(open(ROOT / "evidence/results.csv")) if r["plan"].startswith("final") and r["split"] == "heldout" and r["gpu_mib"] == "46068"]
INK, MUTE, GRID, STOCK, TUNED = "#191919", "#666666", "#e4e4e4", "#9a9a9a", "#257de0"
users = [1, 8, 32]; med = {}
for u in users:
    for side in ("stock", "tuned"):
        v = [float(r["user_tok_s"]) for r in R if int(r["users"]) == u and r["config"] == ("stock" if side == "stock" else TUNED_FOR[u])]
        if not v: sys.exit(f"no final {side} runs at {u} users")
        med[u, side] = (st.median(v), min(v), max(v), len(v))
fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200); plt.rcParams["font.family"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
top = max(m[2] for m in med.values()) * 1.18; ax.set_ylim(0, top); ax.set_xlim(-.6, 2.6)
for i, u in enumerate(users):
    for side, x, c in (("stock", i - .15, STOCK), ("tuned", i + .15, TUNED)):
        m, lo, hi, _ = med[u, side]; w = .24
        ax.add_patch(FancyBboxPatch((x - w / 2, 0), w, m, boxstyle="round,pad=0,rounding_size=0.025", mutation_aspect=top / 3.2, fc=c, ec="none", zorder=2))
        ax.add_patch(Rectangle((x - w / 2, 0), w, m * .5, fc=c, ec="none", zorder=2))
        ax.plot([x, x], [lo, hi], color=INK, lw=1.2, zorder=3); ax.text(x, hi + top * .015, f"{m:.0f}", ha="center", va="bottom", color=INK, fontsize=12, fontweight="bold")
ax.set_xticks(range(3), [f"{u} user{'s' if u > 1 else ''}\n{med[u, 'tuned'][0] / med[u, 'stock'][0]:.2f}x" for u in users], fontsize=12, color=INK)
ax.yaxis.grid(True, color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0); ax.tick_params(axis="y", labelcolor=MUTE, labelsize=10)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#bdbdbd")
fig.suptitle("Output tokens per second for each user", x=.07, ha="left", fontsize=15, fontweight="bold", color=INK, y=.985)
n = min(m[3] for m in med.values())
fig.text(.07, .885, f"Qwen4-35B-A3B on one L40S, 70 held-out support chats. Median of {n} runs, line shows lowest to highest.\nWaiting time for the first token is included.", fontsize=9.5, color=MUTE, va="center")
h = [Rectangle((0, 0), 1, 1, fc=STOCK), Rectangle((0, 0), 1, 1, fc=TUNED)]
ax.legend(h, ["Stock vLLM 0.36.0", "Tuned"], loc="upper right", frameon=False, fontsize=11, labelcolor=INK)
fig.subplots_adjust(left=.07, right=.98, top=.84, bottom=.12); fig.savefig(ROOT / "evidence/speed.png"); print("evidence/speed.png", {f"{k[1]}@{k[0]}": round(v[0], 1) for k, v in med.items()})
