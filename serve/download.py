"""Download pinned model revisions into a Modal Volume (CPU only, no GPU spend)."""
import modal

MODELS = {
    "Qwen/Qwen4-35B-A3B-FP8": "96ea0a8503cae69ab63ba4710bce595e50d2998e",
    "RadixArk/Qwen4-35B-A3B-Dflash2": None,  # resolved at download time and written to revisions.json
}
vol = modal.Volume.from_name("fas-models", create_if_missing=True)
image = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub")
app = modal.App("fas-download", image=image)


@app.function(volumes={"/models": vol}, cpu=4, memory=8192, timeout=3600)
def fetch(repo: str, revision: str | None):
    import json, pathlib
    from huggingface_hub import HfApi, snapshot_download

    sha = HfApi().model_info(repo, revision=revision).sha
    dst = pathlib.Path("/models") / repo.split("/")[1]
    snapshot_download(repo, revision=sha, local_dir=dst, max_workers=16)
    (dst / "PINNED_REVISION.json").write_text(json.dumps({"repo": repo, "sha": sha}))
    vol.commit()
    size = sum(f.stat().st_size for f in dst.rglob("*") if f.is_file()) / 1e9
    return {"repo": repo, "sha": sha, "gb": round(size, 2)}


@app.local_entrypoint()
def main():
    for r in fetch.starmap(MODELS.items()):
        print(r)
