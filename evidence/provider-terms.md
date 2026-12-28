# Which hosted APIs may be benchmarked

I read each provider's terms on 2026-12-28, before sending any traffic. This is a plain reading, not legal advice. Candidates were taken in order of output speed on [modelgrep](https://modelgrep.com/models/qwen/qwen4-35b-a3b), which changes every 30 minutes, plus DeepInfra and Modal.

| Provider | What the terms say | Decision |
|---|---|---|
| Prime Intellect | The [platform terms](https://www.primeintellect.ai/terms-of-service) forbid benchmarking the services for publication without written consent. | Skipped |
| Inworld | The [service terms](https://inworld.ai/service-specific-terms) forbid publishing benchmarks of its managed GPU service. The [usage policy](https://inworld.ai/aup) also bars using any service for work that competes with it. Neither clearly allows this test. | Skipped |
| CoreWeave Serverless Inference | The [service agreement](https://wandb.ai/site/terms/) and [product terms](https://wandb.ai/site/product-terms/) do not mention benchmarking. Building a competing product is not allowed. | Tested |
| DeepInfra | The [terms](https://deepinfra.com/terms) (October 15, 2026) do not mention benchmarking. Overloading the service and competing with it are not allowed. | Tested |
| Modal | The [terms](https://modal.com/legal/terms) (May 2026) do not mention benchmarking. | Tested |

The test sends one request at a time, so it puts no unusual load on any provider.

Dated screenshots of both ranking pages are in [rankings/](rankings/).
