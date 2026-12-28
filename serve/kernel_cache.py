"""Compiled-kernel caches live on local disk; the volume only holds one archive per config.

Reading the caches straight from the network volume took minutes, because they are thousands of small files read one by one.
"""
import os, pathlib, subprocess

LOCAL, STORE = pathlib.Path("/tmp/kcache"), pathlib.Path("/cache/archives")
ENV = {"VLLM_CACHE_ROOT": f"{LOCAL}/vllm", "XDG_CACHE_HOME": f"{LOCAL}/xdg", "TRITON_CACHE_DIR": f"{LOCAL}/triton", "FLASHINFER_WORKSPACE_BASE": f"{LOCAL}/fi"}


def load(name):
    """Unpack this config's archive, or stock's if this config has none yet. Returns the archive used."""
    LOCAL.mkdir(parents=True, exist_ok=True)
    for n in (name, "stock"):
        if (STORE / f"{n}.tar").exists() and subprocess.run(["tar", "xf", STORE / f"{n}.tar", "-C", LOCAL]).returncode == 0: return n
    return None


def save(name, volume):
    """Store the caches once per config. A failure here must not fail the run."""
    try:
        if (STORE / f"{name}.tar").exists(): return
        STORE.mkdir(parents=True, exist_ok=True); tmp = STORE / f"{name}.{os.getpid()}.tmp"
        subprocess.run(["tar", "cf", tmp, "-C", LOCAL, "."], check=True); tmp.rename(STORE / f"{name}.tar"); volume.commit()
    except Exception as e: print("cache not saved:", e, flush=True)
