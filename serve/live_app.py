"""Key-protected live servers for the demo.  modal deploy serve/live_app.py   ...then   modal app stop fas-live

Every /v1 request needs the key in the Modal secret `fas-api-key` (VLLM_API_KEY); vLLM answers 401 without it.
Both servers scale to zero after 5 idle minutes.
"""
import pathlib, sys

import modal

HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), "/work/serve"]
from bench_app import CPU, GPU, MEM_GIB, base, cache, models, mount, patched

app = modal.App("fas-live")
kw = dict(gpu=GPU, cpu=CPU, memory=MEM_GIB * 1024, port=8000, scaledown_window=300, startup_timeout=1500, target_concurrency=32, max_containers=1, min_containers=0,
          volumes={"/models": models, "/cache": cache}, secrets=[modal.Secret.from_name("fas-api-key")], unauthenticated=True)


def launch(name):
    import os, subprocess
    from configs import command
    _, cmd = command(name); cmd[cmd.index("--host") + 1] = "0.0.0.0"
    env = {k: v for k, v in os.environ.items() if k != "VLLM_SERVER_DEV_MODE"}  # no cache-reset or debug routes on a public address
    return subprocess.Popen(cmd, env=env | {"VLLM_CACHE_ROOT": "/cache/vllm", "XDG_CACHE_HOME": "/cache/xdg", "TRITON_CACHE_DIR": "/cache/triton", "FLASHINFER_WORKSPACE_BASE": "/cache/fi"})


@app.server(image=mount(base), **kw)
class Stock:
    @modal.enter()
    def start(self): self.p = launch("stock")

    @modal.exit()
    def stop(self): self.p.terminate()


@app.server(image=mount(patched), **kw)
class Tuned:
    @modal.enter()
    def start(self): self.p = launch("one-user")

    @modal.exit()
    def stop(self): self.p.terminate()
