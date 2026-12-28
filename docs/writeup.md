# How this was built

The goal was to serve Qwen4-35B-A3B faster for customer-support agents, without breaking the way it uses tools. The [README](../README.md) has the results. This page is about the engineering: what I had to build, and what went wrong.

## The problem

A support agent sends the whole chat to the model again at every step: the rules, the tool list and everything said so far. That is about 5,000 tokens in, for about 70 tokens out. Three things decide how it feels:

1. how fast the server picks up a chat it has seen before
2. how fast it writes
3. how many chats fit in GPU memory before they start to wait in line

A test with single short prompts mostly shows the second. So I built one that shows all three.

## What I built

**A support-chat workload.** [data/generate.py](../data/generate.py) writes 100 synthetic conversations with 10 tools, tool results and one correct action at every step. The same seed gives the same bytes. 30 chats are for tuning, and 70 are kept for the final test.

**A load generator that compares like with like.** [bench/client.py](../bench/client.py) plays whole chats as 1 to 192 users at once. Both servers see exactly the same history at every step, whatever they answered before. Speed is counted only while every user is busy, so the quiet end of a run doesn't skew it.

**A strict tool-call scorer.** [bench/score.py](../bench/score.py) accepts a step only if the tool, every argument and the JSON are right, or if no tool was called when none was needed. Its test feeds it broken calls to check that it rejects them.

**A one-command GPU runner.** [serve/bench_app.py](../serve/bench_app.py) rents a GPU, starts a server, warms it up, measures it and saves the exact command, versions, server log and every request. It made 52 server runs across 30 setups, with 111,268 requests. No request failed. One server did not start, and [its log](../evidence/raw/1228-015839-smoke-tune-dflash2-0) is kept too.

**A side-by-side demo.** [demo](../demo) races both servers on the same chat. It can replay recorded runs with their original timing, or run live.

**A README that checks itself.** [tests/test_readme.py](../tests/test_readme.py) recomputes the linked results in the README from the raw logs, and fails if one is wrong.

## What went wrong, and what it taught me

**A "1.8x gain" that was really different hardware.** Automatic kernel tuning looked great: [49.5 tokens/s](../evidence/raw/1228-022400-tune-tune-autotune-10/summary.json) at 8 users, against 27.8 for stock. The log showed why. Modal rents two kinds of L40S under one name, and this run had landed on one with error-correcting memory switched off, which is faster and leaves more memory free. On the right card it gave [27.9](../evidence/raw/1228-030249-tune-tune-autotune-2/summary.json), which is no gain at all. The runner now checks the card and refuses the wrong kind.

**An API key that did not protect everything.** vLLM's own key covers its main routes but leaves others open, such as `/invocations`. I found this in the source code before putting anything online. [serve/gate.py](../serve/gate.py) now sits in front and passes on one route only, with the right key. I tried eight routes from outside, and all were refused without the key.

**An impossible speed.** Early runs with more users than chats reported millions of tokens per second. There was never a moment when every user was busy, so the measuring window was empty. That case is now handled and has a test.

**A nine-minute start.** One server took [566 seconds](../evidence/raw/1228-015752-quality-tune-stock-0/meta.json) to get ready, partly because thousands of small compiled files were read one by one over the network. Packed into one archive and unpacked on local disk, a later start of the same server took [95 seconds](../evidence/raw/1228-035628-capacity-stock-heldout-stock-0/meta.json).

**Good ideas that depend on order.** Matching cached chats every 64 tokens made stock slower with many users, because its memory was already full. After 4-bit weights had freed some, the same change became one of the biggest gains. Testing each change only on its own would have thrown it away.

## How the final setup was chosen

I tried each change alone on the 30 tuning chats, then stacked the ones that helped. I fixed the final setup, committed it, and only then ran the speed test on the 70 held-out chats. Nothing was tuned after that.

## What I would do next

- Test with real pauses between messages, to turn "busy users" into "open chats per GPU".
- Measure writing quality directly, because the tool-call test is close to its ceiling.
- Try a card with more memory, to see how much of the gain under load remains.
- Tune a separate setup for 64 or more users.
