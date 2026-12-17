"""Package the V0.6 4K loop as the SnowCamellia Wallpaper Engine web project.

The WebM is encoded from the 4K H.264 master with libvpx-vp9.  The browser
project sources (index.html, project.json, preview.jpg) are kept in the
package directory and are treated as inputs; this script only regenerates the
video and the distributable ZIP.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import imageio_ffmpeg as ff


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "05_render/preview/two_act_loop_v06"
DEFAULT_SOURCE = OUT / "two_act_loop_v06_4k.mp4"
DEFAULT_PACKAGE = ROOT / "06_wallpaper/SnowCamellia"
DEFAULT_ZIP = ROOT / "06_wallpaper/SnowCamellia_4K.zip"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def encode_webm(source: Path, target: Path, *, crf: int, cpu_used: int, threads: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(target.name + ".tmp")
    cmd = [
        ff.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source),
        "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", str(crf),
        "-deadline", "good", "-cpu-used", str(cpu_used), "-row-mt", "1",
        "-tile-columns", "2", "-threads", str(threads),
        "-g", "60", "-an", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-f", "webm",
        str(temp),
    ]
    try:
        subprocess.run(cmd, check=True)
        if not temp.is_file() or temp.stat().st_size < 1_000_000:
            raise RuntimeError(f"VP9 output looks empty: {temp}")
        frames, seconds = ff.count_frames_and_secs(str(temp))
        if frames != 480 or abs(seconds - 16.0) > 0.05:
            raise RuntimeError(f"VP9 frame check failed: {frames} frames, {seconds}s")
        os.replace(temp, target)
    finally:
        if temp.exists():
            temp.unlink()


def package_zip(package_dir: Path, zip_path: Path, video: Path) -> None:
    required = ["index.html", "project.json", "preview.jpg"]
    for name in required:
        if not (package_dir / name).is_file():
            raise FileNotFoundError(package_dir / name)
    if not video.is_file():
        raise FileNotFoundError(video)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    temp = zip_path.with_name(zip_path.name + ".tmp")
    files = [*(package_dir / name for name in required), video]
    try:
        with ZipFile(temp, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
            for path in files:
                archive.write(path, arcname=f"{package_dir.name}/{path.name}")
        os.replace(temp, zip_path)
    finally:
        if temp.exists():
            temp.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--package-dir", type=Path, default=DEFAULT_PACKAGE)
    parser.add_argument("--zip-out", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--skip-encode", action="store_true", help="Reuse an existing snow.webm")
    parser.add_argument("--crf", type=int, default=20)
    parser.add_argument("--cpu-used", type=int, default=2)
    parser.add_argument("--threads", type=int, default=8)
    args = parser.parse_args()
    source = args.source.resolve()
    package_dir = args.package_dir.resolve()
    zip_path = args.zip_out.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    video = package_dir / "snow.webm"
    if not args.skip_encode:
        print(f"Encoding VP9 from {source} to {video} ...", flush=True)
        encode_webm(source, video, crf=args.crf, cpu_used=args.cpu_used, threads=args.threads)
    package_zip(package_dir, zip_path, video)
    print(json.dumps({
        "source": str(source),
        "source_bytes": source.stat().st_size,
        "video": str(video),
        "video_bytes": video.stat().st_size,
        "video_sha256": sha256(video),
        "zip": str(zip_path),
        "zip_bytes": zip_path.stat().st_size,
        "zip_sha256": sha256(zip_path),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
