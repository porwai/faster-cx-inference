# Faster CX Inference

A faster way to run Qwen4-35B-A3B for customer-support (CX, customer experience) agents, measured on whole support chats with tool calls. It is for teams that host their own model and want quicker replies, or more users on each GPU.

**One user gets [280.2](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "user_tok_s, 1 user") tokens per second, against [125.2](evidence/raw/1228-031917-final-heldout-stock-0/summary.json "user_tok_s, 1 user") from stock vLLM on the same GPU: [2.23](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "user_tok_s, 1 user, vs 1228-031917-final-heldout-stock-0")x faster, with no measurable loss in tool-call accuracy.**

![The same support chat on both servers, replayed at real speed. Stock takes 9.0 seconds and tuned 4.4.](evidence/demo.gif)

*A replay of two recorded runs, [stock](evidence/raw/1228-031938-record-heldout-stock-0) and [tuned](evidence/raw/1228-031938-record-heldout-tuned-1), at real speed. Each server writes its own answers. All four recorded chats finished in less than half the time.*

## Stock against tuned

| | Stock vLLM | Tuned | Change |
|---|---|---|---|
| 1 user, tokens/s each | [125.2](evidence/raw/1228-031917-final-heldout-stock-0/summary.json "user_tok_s, 1 user") | [280.2](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "user_tok_s, 1 user") | [2.23](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "user_tok_s, 1 user, vs 1228-031917-final-heldout-stock-0")x |
| 8 users, tokens/s each | [27.5](evidence/raw/1228-031917-final-heldout-stock-0/summary.json "user_tok_s, 8 users") | [112.4](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "user_tok_s, 8 users") | [4.08](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "user_tok_s, 8 users, vs 1228-031917-final-heldout-stock-0")x |
| 32 users, tokens/s each | [7.2](evidence/raw/1228-031917-final-heldout-stock-0/summary.json "user_tok_s, 32 users") | [53.0](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "user_tok_s, 32 users") | [7.35](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "user_tok_s, 32 users, vs 1228-031917-final-heldout-stock-0")x |
| Wait for the first token, 1 user | [127](evidence/raw/1228-031917-final-heldout-stock-0/summary.json "ttft_p50_ms, 1 user") ms | [47](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "ttft_p50_ms, 1 user") ms | |
| Wait for the first token, 32 users | [8,440](evidence/raw/1228-031917-final-heldout-stock-0/summary.json "ttft_p50_ms, 32 users") ms | [186](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "ttft_p50_ms, 32 users") ms | |
| Tool calls fully right | [99.55](evidence/raw/1228-015824-quality-heldout-stock-0 "tool_call_accuracy, mean of 3 passes")% | [99.70](evidence/raw/1228-031918-quality-heldout-tuned-0 "tool_call_accuracy, mean of 3 passes")% | no measurable loss |

- **What was run:** 70 chats that were not used for tuning, three times at each load. The table shows the median. Every result links to its raw log, and [results.csv](evidence/results.csv) has every run.
- **Token:** a piece of text, about three quarters of a word. **Tokens/s** here is reply tokens divided by the whole request time, including the wait for the first token.
- **Stock** is the [recipe vLLM publishes](https://recipes.vllm.ai/Qwen/Qwen4-35B-A3B) for this model. It already uses 8-bit weights, prefix caching and speculative decoding.
- **Users** are always waiting for a reply, with no pause to read or type.
- **Tool calls fully right** means the right tool, the right arguments and valid JSON. Out of 1,347 calls, stock got 6 wrong and tuned got 4. That gap is noise, not an improvement.
- **Read the 8 and 32-user gains with care.** Stock's default settings run out of memory on this 48 GB card. On the tuning chats, changing one setting without any patch already made stock [1.82](evidence/raw/1228-022400-tune-tune-ssm16-2/summary.json "user_tok_s, 8 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x faster at 8 users (16-bit state) and [2.84](evidence/raw/1228-022400-tune-tune-experts4-4/summary.json "user_tok_s, 32 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x at 32 users (4-bit experts, the largest group of weights).

## How this compares

### Hosted APIs

I did not test hosted APIs. They serve many customers at once and charge by use, while this server had no other users and a rented GPU costs the same when idle. For independent rankings of hosted APIs for this model, see [modelgrep](https://modelgrep.com/models/qwen/qwen4-35b-a3b) and [Artificial Analysis](https://artificialanalysis.ai/models/qwen4-35b-a3b/providers). This project is not listed on either.

### qwen4-fast

[qwen4-fast](https://github.com/extra2byte/qwen4-fast) is the closest earlier work I found, and this repo builds on it. The numbers below are its own, on different hardware (RTX 6000 Ada) and different prompts, so they are context and not a race.

| | qwen4-fast, as published | This repo |
|---|---|---|
| 1 user, writing speed after the first token | 312-314 tokens/s | [362](evidence/raw/1228-031917-final-heldout-tuned-1/summary.json "decode_tok_s, 1 user") tokens/s |
| The same for stock vLLM | 139-142 tokens/s | [172](evidence/raw/1228-031917-final-heldout-stock-0/summary.json "decode_tok_s, 1 user") tokens/s |
| 64 users, all users added together | 2,264 tokens/s | [1,794](evidence/raw/1228-035626-capacity-heldout-tuned-0/summary.json "total_tok_s, 64 users") tokens/s |

Its total at 64 users is higher than ours. Its speed tests use separate prompts, and it checks tool calls in a separate test. This repo measures speed on the support chats themselves, where every step resends about [4,991](evidence/raw/1228-031917-final-heldout-stock-0/summary.json "mean_prompt_tokens, 1 user") tokens.

## How it works

```mermaid
flowchart LR
    A["Support chat<br/>rules, tools and history<br/>resent at every step"] --> B["Reuse what was<br/>already read<br/><b>64-token matching</b>"]
    B --> C["Read only<br/>the new part"]
    C --> D["Write the reply<br/><b>4-bit weights<br/>3 guessed tokens per step</b>"]
    D --> E["Keep the chat in memory<br/><b>16-bit state<br/>ReplaySSM</b>"]
    E -- "next message" --> A
```

Each row adds one change to the rows above it. These are tuning runs on 30 other chats. Each row is one run, so a gain of a few percent may be noise. The gains also depend on the order: 64-token matching slows stock down under load, and helps only once 4-bit weights have freed some memory.

| Change | What it does | 1 user | 8 users | 32 users |
|---|---|---|---|---|
| 4-bit weights and sampled guesses | Stores the model in half the space, so each token needs less reading and more memory is free for chats. Also picks speculative guesses by probability instead of always taking the top one. | [1.72](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-1/summary.json "user_tok_s, 1 user, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [2.17](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-1/summary.json "user_tok_s, 8 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [2.93](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-1/summary.json "user_tok_s, 32 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x |
| Prefix matching every 64 tokens | Lets the server pick up a chat within 64 tokens of where it stopped. The default for this model is [2,176](evidence/raw/1228-031917-final-heldout-stock-0/server.log). | [1.20](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-m64-2/summary.json "user_tok_s, 1 user, vs 1228-025321-tune-tune-w4-mtp3-prob-1")x | [1.57](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-m64-2/summary.json "user_tok_s, 8 users, vs 1228-025321-tune-tune-w4-mtp3-prob-1")x | [1.40](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-m64-2/summary.json "user_tok_s, 32 users, vs 1228-025321-tune-tune-w4-mtp3-prob-1")x |
| 16-bit recurrent state | Halves the size of the running summary that 30 of the 40 layers keep for each chat, so more chats stay in memory. | [1.03](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-m64-ssm16-4/summary.json "user_tok_s, 1 user, vs 1228-025321-tune-tune-w4-mtp3-prob-m64-2")x | [1.03](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-m64-ssm16-4/summary.json "user_tok_s, 8 users, vs 1228-025321-tune-tune-w4-mtp3-prob-m64-2")x | [1.50](evidence/raw/1228-025321-tune-tune-w4-mtp3-prob-m64-ssm16-4/summary.json "user_tok_s, 32 users, vs 1228-025321-tune-tune-w4-mtp3-prob-m64-2")x |
| ReplaySSM | Keeps a short list of recent inputs instead of writing that whole summary back to memory at every step. | [1.03](evidence/raw/1228-030250-tune-tune-w4x-replayssm-3/summary.json "user_tok_s, 1 user, vs 1228-025321-tune-tune-w4-mtp3-prob-m64-ssm16-4")x | [1.10](evidence/raw/1228-030250-tune-tune-w4x-replayssm-3/summary.json "user_tok_s, 8 users, vs 1228-025321-tune-tune-w4-mtp3-prob-m64-ssm16-4")x | [1.17](evidence/raw/1228-030250-tune-tune-w4x-replayssm-3/summary.json "user_tok_s, 32 users, vs 1228-025321-tune-tune-w4-mtp3-prob-m64-ssm16-4")x |

**Speculative decoding** means a small helper guesses the next few tokens and the full model checks them all at once. Stock already does it. **Prefix caching** means not reading again what was already read. Stock does that too, in larger steps.

The exact settings are the `tuned` entry in [serve/configs.py](serve/configs.py).

## What I built

- **A support-chat workload:** 100 repeatable synthetic chats with 10 tools and one correct action at every step.
- **A load generator** that plays whole chats as 1 to 192 users and gives both servers exactly the same history.
- **A strict tool-call scorer,** and a one-command runner that saves the exact settings and every request of each run.
- **A key check in front of vLLM,** because vLLM's own API key leaves some routes open.
- **A guard against mismatched GPUs.** One "1.8x gain" turned out to be a different version of the same card.
- **A side-by-side demo,** and a test that recomputes the linked results on this page from the raw logs.

[The write-up](docs/writeup.md) explains how each was built and what went wrong.

## What didn't work

Each of these was tried alone against stock, on the tuning chats.

| Tried alone | 1 user | 8 users | 32 users | What happened |
|---|---|---|---|---|
| DFlash2, a separate guessing model | [0.92](evidence/raw/1228-022401-tune-tune-dflash2-0/summary.json "user_tok_s, 1 user, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [0.43](evidence/raw/1228-022401-tune-tune-dflash2-0/summary.json "user_tok_s, 8 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [0.44](evidence/raw/1228-022401-tune-tune-dflash2-0/summary.json "user_tok_s, 32 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | It takes memory that chats need. It also lost to the built-in helper with 4-bit weights. |
| 64-token matching on its own | [1.10](evidence/raw/1228-022400-tune-tune-match64-1/summary.json "user_tok_s, 1 user, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [0.89](evidence/raw/1228-022400-tune-tune-match64-1/summary.json "user_tok_s, 8 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [0.94](evidence/raw/1228-022400-tune-tune-match64-1/summary.json "user_tok_s, 32 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | Slower under load until 4-bit weights free some memory. |
| Reading prompts in batches of 8,192 tokens | [1.01](evidence/raw/1228-030249-tune-tune-batch8k-1/summary.json "user_tok_s, 1 user, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [0.88](evidence/raw/1228-030249-tune-tune-batch8k-1/summary.json "user_tok_s, 8 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [0.89](evidence/raw/1228-030249-tune-tune-batch8k-1/summary.json "user_tok_s, 32 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | Slower under load. |
| Larger compiled graphs for reading | [0.98](evidence/raw/1228-022400-tune-tune-prefill-graphs-3/summary.json "user_tok_s, 1 user, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [0.99](evidence/raw/1228-022400-tune-tune-prefill-graphs-3/summary.json "user_tok_s, 8 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [1.00](evidence/raw/1228-022400-tune-tune-prefill-graphs-3/summary.json "user_tok_s, 32 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | No effect. |
| Automatic kernel tuning | [0.98](evidence/raw/1228-030249-tune-tune-autotune-2/summary.json "user_tok_s, 1 user, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [1.00](evidence/raw/1228-030249-tune-tune-autotune-2/summary.json "user_tok_s, 8 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | [1.00](evidence/raw/1228-030249-tune-tune-autotune-2/summary.json "user_tok_s, 32 users, vs 1228-022400-tune-tune-stock-0+1228-022400-tune-tune-stock-12")x | No effect. |

The tuned server also slows down sharply when it is overloaded. Each user gets [28.8](evidence/raw/1228-035626-capacity-heldout-tuned-0/summary.json "user_tok_s, 64 users") tokens/s with 64 users, [14.8](evidence/raw/1228-035626-capacity-heldout-tuned-0/summary.json "user_tok_s, 96 users") with 96 and [6.9](evidence/raw/1228-035626-capacity-heldout-tuned-0/summary.json "user_tok_s, 128 users") with 128 (one run each). Stock gives [18.4](evidence/raw/1228-035628-capacity-stock-heldout-stock-0/summary.json "user_tok_s, 12 users") with 12 users and [13.9](evidence/raw/1228-035628-capacity-stock-heldout-stock-0/summary.json "user_tok_s, 16 users") with 16.

## Limits

- **One GPU type.** Everything ran on an Nvidia L40S (48 GB) rented from Modal. Stock has room for [76,822 tokens](evidence/raw/1228-031917-final-heldout-stock-0/server.log) of chat history there, so requests queue at 8 and 32 users. Tuned has room for [1,064,431](evidence/raw/1228-031917-final-heldout-tuned-1/server.log). A card with more memory should show a smaller gain under load. I did not test one.
- **One model and one engine version:** Qwen4-35B-A3B on vLLM 0.36.0.
- **Synthetic chats.** I generated all 100. They follow a script, so both servers see the same history whatever they answered before. Real traffic has pauses, and this has none.
- **Quality is only checked through tool calls,** and stock already gets nearly all of them right. A small loss in writing quality would not show. qwen4-fast measured about 3% worse perplexity, a general measure of text quality, with similar 4-bit weights. I did not measure it.
- **One rare mistake to watch.** In 1,347 held-out calls the tuned server once sent a customer to a human instead of issuing a refund. Stock never did.
- **Fixed reply length.** In speed runs both servers write exactly as many tokens as stock chose to write. When free to stop, the tuned server wrote about 7% more (74.4 tokens per reply against 69.6, from the [tuned](evidence/raw/1228-031918-quality-heldout-tuned-0/summary.json) and [stock](evidence/raw/1228-015824-quality-heldout-stock-0/summary.json) accuracy runs), so a whole chat gains slightly less than the table says.
- **No network delay.** The test client ran on the same machine as the server.
- **It needs a patched vLLM,** for the 4-bit output layer. Both patches are in [serve/patches](serve/patches).

## Reproduce it

You need a [Modal](https://modal.com) account, `python3` and [uv](https://docs.astral.sh/uv/). This rents GPUs and costs about $7, going by [our own runs](evidence/spend.md).

```bash
evidence/reproduce.sh
```

To watch the replay in your browser with no GPU, run `uv run --with aiohttp python3 demo/server.py` and open http://127.0.0.1:8765.

| Folder | What is in it |
|---|---|
| [bench](bench) | Load generator, tool-call scorer, result tables |
| [data](data) | The synthetic chats and the script that makes them |
| [demo](demo) | The side-by-side page |
| [docs](docs) | The engineering write-up |
| [evidence](evidence) | Raw logs, result tables, chart, spend |
| [serve](serve) | Server settings, patches, key-protected live servers |
| [tests](tests) | Checks, including one that recomputes the linked numbers on this page |

## Credits

- [qwen4-fast](https://github.com/extra2byte/qwen4-fast) by extra2byte found the 4-bit weight mix used here and wrote both vLLM patches. Its approach comes from [HyperQwen](https://github.com/syv-ai/HyperQwen) by syv-ai.
- [tonyd2wild](https://github.com/tonyd2wild/Qwen4-35B-A3B-RTX3090) worked out how to connect the DFlash2 drafter to this model.
- [vLLM](https://github.com/vllm-project/vllm) is the serving engine, and ReplaySSM is one of its features. The model is by the Qwen team at Alibaba, and the DFlash2 drafter by RadixArk.
- New here: 64-token matching, 16-bit state and ReplaySSM on top of that 4-bit mix, and the support-chat test with its scorer.

Licensed under [Apache-2.0](LICENSE).
