#!/usr/bin/env python3
"""
Universal Live2D WebGL Wallpaper Keyframe QA & 1080p60 Seamless MP4 Renderer.
Used by the `live2d-wallpaper-craft` skill.

Expects the target wallpaper's `index.html` to expose:
  - `window.__LIVE2D_READY__ === true`
  - `window.setLoopPhase(p)` (with `?export=1&w=1920&h=1080`)

Usage:
  # 1) Render QA keyframes + seamless loop diff check:
  uv run --python 3.12 --with playwright --with opencv-python-headless --with numpy \\
    python3 render_wallpaper.py --wallpaper-dir /path/to/wallpaper --mode keyframes --debug-dir /path/to/debug

  # 2) Render 1080p @ 60fps 12s seamless MP4 + ffprobe & standalone HTML verification:
  uv run --python 3.12 --with playwright --with opencv-python-headless --with numpy \\
    python3 render_wallpaper.py --wallpaper-dir /path/to/wallpaper --mode video --out-mp4 /path/to/out.mp4
"""

import argparse
import http.server
import socketserver
import subprocess
import threading
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DEFAULT_FFMPEG = "/opt/homebrew/bin/ffmpeg"
DEFAULT_FFPROBE = "/opt/homebrew/bin/ffprobe"


def serve_dir(directory: Path):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(directory), **kw)

        def log_message(self, fmt, *a):
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def verify_standalone_html(browser, standalone_path: Path):
    if not standalone_path.exists():
        print(f"[verify] Standalone HTML not found (skipped): {standalone_path}")
        return
    page = browser.new_page(viewport={"width": 1280, "height": 720})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.goto(f"file://{standalone_path.resolve()}", wait_until="load")
    page.wait_for_function("window.__LIVE2D_READY__ === true", timeout=20000)
    page.close()
    if errs:
        raise RuntimeError(f"Standalone HTML console/page errors: {errs}")
    print(f"[verify] Standalone HTML OK (0 errors): {standalone_path.name}")


def main():
    parser = argparse.ArgumentParser(description="Live2D WebGL Wallpaper QA & 1080p60 MP4 Renderer")
    parser.add_argument("--wallpaper-dir", type=Path, required=True, help="Directory containing index.html")
    parser.add_argument("--mode", choices=["keyframes", "video", "verify-standalone"], default="keyframes")
    parser.add_argument("--out-mp4", type=Path, default=None, help="Output MP4 path (required for --mode video)")
    parser.add_argument("--debug-dir", type=Path, default=None, help="Directory to save QA keyframes")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--duration", type=float, default=12.0)
    parser.add_argument("--crf", type=int, default=15)
    parser.add_argument("--chrome", type=str, default=DEFAULT_CHROME)
    parser.add_argument("--ffmpeg", type=str, default=DEFAULT_FFMPEG)
    parser.add_argument("--ffprobe", type=str, default=DEFAULT_FFPROBE)
    args = parser.parse_args()

    wp_dir = args.wallpaper_dir.resolve()
    if not (wp_dir / "index.html").exists():
        raise FileNotFoundError(f"index.html not found in {wp_dir}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=args.chrome,
            headless=True,
            args=[
                "--use-gl=angle",
                "--use-angle=metal",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
                "--disable-background-timer-throttling",
            ],
        )

        if args.mode == "verify-standalone":
            verify_standalone_html(browser, wp_dir / "live2d_wallpaper_standalone.html")
            browser.close()
            return

        httpd, port = serve_dir(wp_dir)
        try:
            page = browser.new_page(viewport={"width": args.width, "height": args.height}, device_scale_factor=1)
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

            url = f"http://127.0.0.1:{port}/index.html?export=1&w={args.width}&h={args.height}"
            page.goto(url, wait_until="networkidle")
            page.wait_for_function("window.__LIVE2D_READY__ === true", timeout=30000)
            if errs:
                raise RuntimeError(f"WebGL page errors: {errs}")

            total_frames = int(round(args.fps * args.duration))
            if args.mode == "keyframes":
                import cv2
                import numpy as np

                dbg_dir = (args.debug_dir or (wp_dir.parent / "debug_keyframes")).resolve()
                dbg_dir.mkdir(parents=True, exist_ok=True)
                phases = [
                    ("p000", 0.000),
                    ("p250_blink", 0.250),
                    ("p500_mid", 0.500),
                    ("p998_end", (total_frames - 1) / float(total_frames)),
                ]
                imgs = {}
                for tag, ph in phases:
                    page.evaluate(f"window.setLoopPhase({ph:.10f})")
                    out_p = dbg_dir / f"{wp_dir.parent.name}_{tag}.png"
                    out_p.write_bytes(page.screenshot(type="png"))
                    imgs[tag] = cv2.imread(str(out_p)).astype(np.float32)

                diff_loop = float(np.mean(np.abs(imgs["p000"] - imgs["p998_end"])))
                diff_motion = float(np.mean(np.abs(imgs["p000"] - imgs["p500_mid"])))
                print(f"[keyframes] OK -> {dbg_dir}")
                print(f"  loop_diff(0 vs {total_frames - 1}) = {diff_loop:.3f} (target < 1.0)")
                print(f"  motion_diff(0 vs mid) = {diff_motion:.2f}")
            else:
                if args.out_mp4 is None:
                    raise ValueError("--out-mp4 is required for --mode video")
                out_mp4 = args.out_mp4.resolve()
                out_mp4.parent.mkdir(parents=True, exist_ok=True)

                cmd = [
                    args.ffmpeg, "-y",
                    "-f", "image2pipe", "-vcodec", "png", "-framerate", str(args.fps), "-i", "-",
                    "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf),
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    str(out_mp4),
                ]
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
                t0 = time.time()
                for i in range(total_frames):
                    ph = i / float(total_frames)
                    page.evaluate(f"window.setLoopPhase({ph:.10f})")
                    proc.stdin.write(page.screenshot(type="png"))
                    if (i + 1) % 120 == 0 or i == total_frames - 1:
                        el = time.time() - t0
                        print(f"[video] {i + 1}/{total_frames} ({100 * (i + 1) / total_frames:.0f}%) — {(i + 1) / max(el, 1e-3):.1f} fps, {el:.1f}s", flush=True)
                proc.stdin.close()
                err_txt = proc.stderr.read().decode("utf-8", errors="ignore")
                ret = proc.wait()
                if ret != 0:
                    raise RuntimeError(f"FFmpeg failed:\n{err_txt[-800:]}")
                mb = out_mp4.stat().st_size / (1024 * 1024)
                print(f"[video] Encoded {out_mp4} ({mb:.2f} MB)")

                # Run ffprobe verification
                probe = subprocess.check_output([
                    args.ffprobe, "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_frames,duration",
                    "-of", "default=noprint_wrappers=1", str(out_mp4),
                ], text=True)
                print("[ffprobe]\n" + probe.strip())
                verify_standalone_html(browser, wp_dir / "live2d_wallpaper_standalone.html")

            page.close()
        finally:
            httpd.shutdown()
            browser.close()


if __name__ == "__main__":
    main()
