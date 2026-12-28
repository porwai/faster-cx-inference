# Progress

| Stage | State | Notes |
|---|---|---|
| 1. Workload | done | 100 synthetic conversations (30 tuning, 70 held out), 1,571 requests, 655 expected tool calls. `data/generate.py` is deterministic. |
| 2. Baseline | done | vLLM 0.36.0 with the published recipe, on one Modal L40S. Two tuning-split runs on different machines agree within 1%. Held-out accuracy 99.55% (three passes). |
| 3. Tune | done | 15 single changes and 13 combinations on the tuning split. All numbers are in `evidence/results.csv`. |
| 4. Quality | tuning split done, held-out running | |
| 5. Final run | running | |
| 6. Demo | done | Replay built from real held-out recordings; `evidence/demo.mp4` filmed from it. Live mode tested in a browser against two real servers. From outside, every route returned 401 without the key. |
| 7. Write-up | not started | |

## Decisions

- **GPU: L40S (48 GB), $1.99/h.** It is the cheapest Modal GPU that holds the FP8 weights, and it is the same chip generation as the card in the prior work we compare with.
- **"Stock" is the published vLLM recipe, not a weakened one.** It already has FP8 weights, MTP with 3 drafts and prefix caching. Any gain has to come on top of those.
- **Same vLLM version for stock and tuned** (0.36.0, pinned by digest), so no gain comes from a version change.
- **The benchmark client runs inside the GPU container**, so network delay is not measured.
- **Scripted history.** Both servers see byte-identical prompts at every step, whatever they answered before.
- **The live demo endpoint sits behind our own key check** (`serve/gate.py`). vLLM's `--api-key` leaves routes such as `/invocations` open.
- **Compiled-kernel caches are kept on local disk.** Read from the Modal volume they made one start take about 9 minutes instead of 4. This affects start-up cost only, not measured speed.
- **Only ECC-on L40S cards count.** Modal hands out two kinds of L40S: 46,068 MiB (ECC on) and 49,140 MiB (ECC off, about 13% faster at decoding, with more room for cache). The runner refuses the second kind. Three early tuning runs (`mtp3-prob`, `batch8k`, `autotune`) landed on ECC-off cards; they stay in `results.csv`, marked by `gpu_mib`, and are not used in any comparison.
- **Final setup, fixed on 2026-12-28 before any held-out speed run:** config `tuned` in `serve/configs.py`. It is 4-bit experts, trunk and output head, MTP with 3 sampled drafts, prefix matching every 64 tokens, float16 recurrent state, and ReplaySSM. An 8,192-token batch and a fourth draft were left out because they gained 2% or less.
