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
| 2026-12-28T02:39 | 1228-022400-tune-tune-mtp2-6 | 806.8 | 0.617 | ok |
| 2026-12-28T02:40 | 1228-022400-tune-tune-mtp3-prob-7 | 608.9 | 0.465 | ok |
| 2026-12-28T02:45 | 1228-022400-tune-tune-replayssm-8 | 644.1 | 0.492 | ok |
| 2026-12-28T02:53 | 1228-025321-tune-tune-w4-mtp2-prob-0 | 437.8 | 0.335 | ok |
| 2026-12-28T02:53 | 1228-025321-tune-tune-w4-mtp3-prob-1 | 431.9 | 0.330 | ok |
| 2026-12-28T02:53 | 1228-025321-tune-tune-w4-mtp3-prob-m64-2 | 336.9 | 0.258 | ok |
| 2026-12-28T02:53 | 1228-025321-tune-tune-w4-mtp2-prob-m64-ssm16-3 | 368.0 | 0.281 | ok |
| 2026-12-28T02:53 | 1228-025322-quality-tune-w4-mtp2-0 | 443.6 | 0.339 | ok |
| 2026-12-28T02:50 | 1228-022400-tune-tune-batch8k-9 | 626.7 | 0.479 | ok |
| 2026-12-28T02:53 | 1228-025322-quality-tune-w4-mtp3-prob-m64-ssm16-1 | 334.2 | 0.256 | ok |
| 2026-12-28T02:51 | 1228-022400-tune-tune-autotune-10 | 608.5 | 0.465 | ok |
| 2026-12-28T02:59 | 1228-025321-tune-tune-w4-mtp3-prob-m64-ssm16-4 | 283.8 | 0.217 | ok |
| 2026-12-28T03:00 | 1228-025321-tune-tune-w4-mtp4-prob-m64-ssm16-5 | 346.1 | 0.265 | ok |
| 2026-12-28T02:53 | 1228-022400-tune-tune-match64-junction-11 | 866.0 | 0.662 | ok |
| 2026-12-28T03:03 | 1228-030250-tune-tune-w4x-batch8k-0 | 334.8 | 0.256 | ok |
| 2026-12-28T03:03 | 1228-030250-tune-tune-w4x-autotune-1 | 354.2 | 0.271 | ok |
| 2026-12-28T02:56 | 1228-022400-tune-tune-stock-12 | 810.3 | 0.619 | ok |
| 2026-12-28T03:04 | 1228-030250-tune-tune-w4x-junction-2 | 353.5 | 0.270 | ok |
| 2026-12-28T03:06 | 1228-030250-tune-tune-w4x-replayssm-3 | 325.4 | 0.249 | ok |
| 2026-12-28T03:02 | 1228-030249-tune-tune-mtp3-prob-0 | 830.3 | 0.635 | ok |
| 2026-12-28T03:12 | 1228-031213-quality-tune-w4x-replayssm-batch8k-0 | 318.3 | 0.243 | ok |
| 2026-12-28T03:12 | 1228-031213-quality-tune-w4x-replayssm-batch8k-mtp4-1 | 323.3 | 0.247 | ok |
| 2026-12-28T03:02 | 1228-030249-tune-tune-batch8k-1 | 890.1 | 0.680 | ok |
| 2026-12-28T03:02 | 1228-030249-tune-tune-autotune-2 | 805.1 | 0.615 | ok |
| 2026-12-28T03:12 | 1228-031213-tune-tune-w4x-replayssm-batch8k-0 | 327.6 | 0.250 | ok |
| 2026-12-28T03:03 | 1228-030249-tune-tune-no-spec-3 | 740.3 | 0.566 | ok |
| 2026-12-28T03:12 | 1228-031213-tune-tune-w4x-replayssm-batch8k-mtp4-1 | 357.0 | 0.273 | ok |
| 2026-12-28T03:12 | 1228-031213-tune-tune-w4x-replayssm-batch8k-2 | 317.9 | 0.243 | ok |
| 2026-12-28T03:12 | 1228-031213-tune-tune-w4x-replayssm-batch8k-mtp4-3 | 328.1 | 0.251 | ok |
| 2026-12-28T03:19 | 1228-031938-record-heldout-stock-0 | 158.0 | 0.121 | ok |
| 2026-12-28T03:19 | 1228-031938-record-heldout-tuned-1 | 194.8 | 0.149 | ok |
| 2026-12-28T03:22 | live demo test: stock server | 360 | 0.275 | estimated from wall time, stopped |
| 2026-12-28T03:24 | live demo test: tuned server | 260 | 0.199 | estimated from wall time, stopped |
| 2026-12-28T03:19 | 1228-031918-quality-heldout-tuned-0 | 449.9 | 0.344 | ok |
| 2026-12-28T03:16 | 1228-030249-tune-tune-no-prefix-cache-4 | 1062.0 | 0.812 | ok |
| 2026-12-28T03:56 | 1228-035628-capacity-stock-heldout-stock-0 | 1438.7 | 1.100 | ok |
| 2026-12-28T03:56 | 1228-035626-capacity-heldout-tuned-0 | 1724.0 | 1.318 | ok |
| 2026-12-28T03:19 | 1228-031917-final-heldout-stock-0 | 4315.9 | 3.299 | ok |
| 2026-12-28T03:19 | 1228-031917-final-heldout-tuned-1 | 1487.1 | 1.137 | ok |
