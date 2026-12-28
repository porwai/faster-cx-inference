# Modal spend

Limit: $60. Rates read from modal.com/pricing on 2026-12-28: L40S $0.000553/s, CPU $0.0000131/core/s, memory $0.00000222/GiB/s.
Each GPU run uses 8 cores and 48 GiB, so it costs $0.000764/s, or $2.75/h. The estimate covers the run itself, not container start.

| started (UTC) | run | seconds | est. USD | status |
|---|---|---|---|---|
| 2026-12-28T01:50 | 1228-015042-smoke-tune-stock-0 | 362.2 | 0.277 | ok |
| 2026-12-28T01:58 | 1228-015839-smoke-tune-dflash2-0 | 144.1 | 0.110 | FAILED: server exited with 1 |
| 2026-12-28T01:58 | 1228-015839-smoke-tune-w4-dflash2-1 | 221.3 | 0.169 | ok |
| 2026-12-28T01:57 | 1228-015752-quality-tune-stock-0 | 1473.7 | 1.126 | ok |
| 2026-12-28T01:58 | 1228-015824-quality-heldout-stock-0 | 1819.7 | 1.391 | ok |
| 2026-12-28T02:24 | 1228-022400-tune-tune-stock-0 | 937.5 | 0.717 | ok |
| 2026-12-28T02:24 | 1228-022400-tune-tune-match64-1 | 986.9 | 0.754 | ok |
| 2026-12-28T02:24 | 1228-022400-tune-tune-ssm16-2 | 777.4 | 0.594 | ok |
| 2026-12-28T02:24 | 1228-022400-tune-tune-prefill-graphs-3 | 931.2 | 0.712 | ok |
| 2026-12-28T02:37 | 1228-022400-tune-tune-experts4-4 | 466.4 | 0.356 | ok |
| 2026-12-28T02:39 | 1228-022400-tune-tune-trunk4-5 | 703.1 | 0.537 | ok |
| 2026-12-28T02:24 | 1228-022401-tune-tune-dflash2-0 | 1712.5 | 1.309 | ok |
| 2026-12-28T02:24 | 1228-022401-tune-tune-head4-1 | 849.9 | 0.650 | ok |
| 2026-12-28T02:24 | 1228-022401-tune-tune-w4-dflash2-2 | 672.0 | 0.514 | ok |
| 2026-12-28T02:24 | 1228-022401-tune-tune-w4-mtp2-3 | 523.1 | 0.400 | ok |
