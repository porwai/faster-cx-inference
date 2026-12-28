# Progress

| Stage | State | Notes |
|---|---|---|
| 1. Workload | done | 100 synthetic conversations (30 tuning, 70 held out), 1,571 requests, 655 expected tool calls. `data/generate.py` is deterministic. |
| 2. Baseline | in progress | vLLM 0.36.0 with the published recipe, on one Modal L40S |
| 3. Tune | not started | |
| 4. Quality | not started | |
| 5. Final run | not started | |
| 6. Demo | not started | |
| 7. Write-up | not started | |

## Decisions

- **GPU: L40S (48 GB), $1.99/h.** It is the cheapest Modal GPU that holds the FP8 weights, and it is the same chip generation as the card in the prior work we compare with.
- **"Stock" is the published vLLM recipe, not a weakened one.** It already has FP8 weights, MTP with 3 drafts and prefix caching. Any gain has to come on top of those.
- **Same vLLM version for stock and tuned** (0.36.0, pinned by digest), so no gain comes from a version change.
- **The benchmark client runs inside the GPU container**, so network delay is not measured.
- **Scripted history.** Both servers see byte-identical prompts at every step, whatever they answered before.
