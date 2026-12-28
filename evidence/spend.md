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
