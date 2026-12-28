"""Every server configuration that is measured. A run's meta.json stores the exact command built from here."""
import json

FP8 = "/models/Qwen4-35B-A3B-FP8"
# The vLLM recipe for this model (recipes.vllm.ai/Qwen/Qwen4-35B-A3B, text-only variant), as published.
RECIPE = ["--trust-remote-code", "--enable-prefix-caching", "--tensor-parallel-size", "1", "--disable-flashinfer-autotune",
          "--kv-cache-dtype", "nvfp4", "--attention-config.indexer_kv_dtype", "fp8", "--enable-auto-tool-choice",
          "--tool-call-parser", "qwen4", "--reasoning-parser", "qwen4", "--language-model-only"]
# The recipe's `--max-model-len auto` is replaced by a limit that fits the workload. Same for stock and tuned.
FIT = ["--max-model-len", "16384"]


def mtp(k, **kw):
    return {"method": "mtp", "num_speculative_tokens": k, "index_share_for_mtp_iteration": True, **kw}


TRUNK4 = {r"re:.*\.linear_attn\.(in_proj_qkvz|in_proj_qkv|in_proj_z|out_proj)$": "nvfp4_weight_only",
          r"re:.*\.self_attn\.(qkv_proj|q_proj|k_proj|v_proj|o_proj)$": "nvfp4_weight_only",
          r"re:.*\.self_attn\.indexer\.index_qk_proj$": "nvfp4_weight_only"}
EXPERTS4 = {r"re:.*\.mlp\.experts.*": {"weight": "mxfp4", "activation": None}}
HEAD4 = {r"re:.*lm_head$": {"weight": "int4_per_group_32_asym"}}
W4 = TRUNK4 | EXPERTS4 | HEAD4
PROB = {"draft_sample_method": "probabilistic"}  # sample the drafts too, which suits temperature 1.0
M64, SSM16 = ["--prefix-match-unit", "64"], ["--mamba-ssm-cache-dtype", "float16"]
DFLASH = {"method": "dflash", "model": "/models/Qwen4-35B-A3B-Dflash2", "num_speculative_tokens": 7, "kv_cache_dtype": "bfloat16",
          "rejection_sample_method": "block", "draft_sample_method": "probabilistic"}

# name: (image, speculative config, quantization targets, extra flags)
CONFIGS = {
    "stock": ("stock", mtp(3), None, []),
    # one change at a time, all against stock
    "no-prefix-cache": ("stock", mtp(3), None, ["--no-enable-prefix-caching"]),
    "no-spec": ("stock", None, None, []),
    "mtp1": ("stock", mtp(1), None, []),
    "mtp2": ("stock", mtp(2), None, []),
    "mtp3-draft4": ("stock", mtp(3, draft_lm_head_quantization="nvfp4"), None, []),
    # FP8 weights plus the drafter leave 1.06 GiB of cache, 0.02 GiB short of one 16k request, hence the shorter limit here only
    "dflash2": ("patched", DFLASH, None, ["--block-size", "2304", "--max-model-len", "12288"]),
    "trunk4": ("stock", mtp(3), TRUNK4, []),
    "experts4": ("stock", mtp(3), EXPERTS4, []),
    "head4": ("patched", mtp(3), HEAD4, []),
    "slots64": ("stock", mtp(3), None, ["--max-num-seqs", "64"]),
    "replayssm": ("stock", mtp(3), None, ["--use-replayssm"]),
    "batch8k": ("stock", mtp(3), None, ["--max-num-batched-tokens", "8192"]),
    "ssm16": ("stock", mtp(3), None, ["--mamba-ssm-cache-dtype", "float16"]),
    # vLLM matches cached prefixes in whole blocks (2,176 tokens for this model) unless told to match in smaller units
    "match64": ("stock", mtp(3), None, ["--prefix-match-unit", "64"]),
    "match64-junction": ("stock", mtp(3), None, ["--prefix-match-unit", "64", "--enable-mamba-shared-prefix-checkpoint"]),
    "mtp3-prob": ("stock", mtp(3) | {"draft_sample_method": "probabilistic"}, None, []),
    "autotune": ("stock", mtp(3), None, ["--enable-flashinfer-autotune"]),
    "prefill-graphs": ("stock", mtp(3), None, ["--compilation-config", '{"max_prefill_cudagraph_capture_tokens": 2048}']),
    # the final setup, chosen on the tuning conversations only and fixed before the held-out runs. One setup won at 1, 8 and 32 users.
    "tuned": ("patched", mtp(3, **PROB), W4, M64 + SSM16 + ["--use-replayssm"]),
    # combinations tried on the way there
    "w4-mtp2": ("patched", mtp(2), TRUNK4 | EXPERTS4 | HEAD4, []),
    "w4-dflash2": ("patched", DFLASH, TRUNK4 | EXPERTS4 | HEAD4, ["--block-size", "2304"]),
    "w4-mtp2-prob": ("patched", mtp(2, **PROB), W4, []),
    "w4-mtp3-prob": ("patched", mtp(3, **PROB), W4, []),
    "w4-mtp3-prob-m64": ("patched", mtp(3, **PROB), W4, M64),
    "w4-mtp2-prob-m64-ssm16": ("patched", mtp(2, **PROB), W4, M64 + SSM16),
    "w4-mtp3-prob-m64-ssm16": ("patched", mtp(3, **PROB), W4, M64 + SSM16),
    "w4x-batch8k": ("patched", mtp(3, **PROB), W4, M64 + SSM16 + ["--max-num-batched-tokens", "8192"]),
    "w4x-autotune": ("patched", mtp(3, **PROB), W4, M64 + SSM16 + ["--enable-flashinfer-autotune"]),
    "w4x-junction": ("patched", mtp(3, **PROB), W4, M64 + SSM16 + ["--enable-mamba-shared-prefix-checkpoint"]),
    "w4x-replayssm": ("patched", mtp(3, **PROB), W4, M64 + SSM16 + ["--use-replayssm"]),
    "w4x-replayssm-batch8k": ("patched", mtp(3, **PROB), W4, M64 + SSM16 + ["--use-replayssm", "--max-num-batched-tokens", "8192"]),
    "w4x-replayssm-batch8k-mtp4": ("patched", mtp(4, **PROB), W4, M64 + SSM16 + ["--use-replayssm", "--max-num-batched-tokens", "8192"]),
    "w4-mtp4-prob-m64-ssm16": ("patched", mtp(4, **PROB), W4, M64 + SSM16),
}


def command(name):
    image, spec, quant, extra = CONFIGS[name]
    cmd = ["vllm", "serve", FP8, "--served-model-name", "qwen4", "--host", "127.0.0.1", "--port", "8000", *RECIPE, *FIT]
    if "--no-enable-prefix-caching" in extra: cmd.remove("--enable-prefix-caching")
    if "--enable-flashinfer-autotune" in extra: cmd.remove("--disable-flashinfer-autotune"); extra = [x for x in extra if x != "--enable-flashinfer-autotune"]
    if "--max-model-len" in extra: i = cmd.index("--max-model-len"); del cmd[i:i + 2]
    if spec: cmd += ["--speculative-config", json.dumps(spec)]
    if quant: cmd += ["--quantization-config", json.dumps({"targets": quant})]
    return image, cmd + extra
