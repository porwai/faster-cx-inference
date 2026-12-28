"""Film the replay in headless Chrome at real speed -> evidence/demo.mp4 and evidence/demo.gif.  Needs demo/server.py running, Chrome and ffmpeg.

  uv run --with playwright python3 demo/record_video.py [CHAT_ID]
"""
import base64, pathlib, subprocess, sys, tempfile, time

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent.parent / "evidence/demo.mp4"; chat = sys.argv[1] if len(sys.argv) > 1 else "conv-001"
frames = []
with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    b = p.chromium.launch(channel="chrome"); page = b.new_page(viewport={"width": 1280, "height": 900}); page.goto("http://127.0.0.1:8765/")
    page.wait_for_function("!document.querySelector('#go').disabled"); assert page.inner_text("#badge") == "REPLAY"
    page.select_option("#conv", chat); cdp = page.context.new_cdp_session(page)

    def frame(e):
        f = pathlib.Path(tmp) / f"{len(frames):05d}.jpg"; f.write_bytes(base64.b64decode(e["data"])); frames.append((f, e["metadata"]["timestamp"])); cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
    cdp.on("Page.screencastFrame", frame); cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92}); page.wait_for_timeout(1200); page.click("#go")
    page.wait_for_function("[...document.querySelectorAll('.st')].every(e => e.textContent.startsWith('finished'))", timeout=120000); page.wait_for_timeout(300); end = time.time()
    print([e.inner_text() for e in page.query_selector_all(".st")]); cdp.send("Page.stopScreencast"); b.close()
    lines = []
    for (f, t), nxt in zip(frames, [t for _, t in frames[1:]] + [max(end, frames[-1][1]) + 2.5]): lines += [f"file '{f}'", f"duration {max(nxt - t, .001):.4f}"]
    lst = pathlib.Path(tmp) / "list.txt"; lst.write_text("\n".join(lines + [f"file '{frames[-1][0]}'"]))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", "fps=30,scale=1280:-2", "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], check=True)
GIF = OUT.with_suffix(".gif")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT), "-vf", "fps=12,scale=960:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", str(GIF)], check=True)
print(OUT, len(frames), "frames,", OUT.stat().st_size // 1024, "KiB")
