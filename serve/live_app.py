"""Key-protected live servers for the demo.  modal deploy serve/live_app.py   ...then   modal app stop fas-live

Only the chat route is reachable, and only with the key in the Modal secret `fas-api-key` (VLLM_API_KEY). serve/gate.py enforces
that; vLLM itself listens inside the container only, because its own key check does not cover every route.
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
    import kernel_cache
    from configs import command
    _, cmd = command(name); cmd[cmd.index("--port") + 1] = "8001"
    env = {k: v for k, v in os.environ.items() if k != "VLLM_SERVER_DEV_MODE"}
    kernel_cache.load(name)
    return [subprocess.Popen(cmd, env=env | kernel_cache.ENV), subprocess.Popen(["python3", "/work/serve/gate.py"], env=env)]


@app.server(image=mount(base), **kw)
class Stock:
    @modal.enter()
    def start(self): self.p = launch("stock")

    @modal.exit()
    def stop(self): [p.terminate() for p in self.p]


@app.server(image=mount(patched), **kw)
class Tuned:
    @modal.enter()
    def start(self): self.p = launch("one-user")

    @modal.exit()
    def stop(self): [p.terminate() for p in self.p]
