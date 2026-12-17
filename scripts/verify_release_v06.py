"""Final verification for the V0.6 two-act wallpaper release and manifest."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import imageio_ffmpeg as ff
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "05_render/preview/two_act_loop_v06"
WEB_ROOT = ROOT / "06_wallpaper"
PACKAGE = WEB_ROOT / "SnowCamellia"
ZIP = WEB_ROOT / "SnowCamellia_4K.zip"
RELEASE = "v06"


problems: list[str] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        problems.append(message)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"Cannot read {path}: {exc}")
        return {}
    if not isinstance(data, dict):
        problems.append(f"JSON is not an object: {path}")
        return {}
    return data


def artifact(label: str, path: Path) -> dict[str, Any]:
    return {
        "label": label,
        "path": path.relative_to(ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
    }


def require_file(label: str, path: Path) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        problems.append(f"{label} missing or empty: {path}")
        return False
    return True


def frame_count(directory: Path) -> int:
    return len(list(directory.glob("f*.png")))


def validate_checks() -> tuple[dict[str, Any], dict[str, Any]]:
    loop = read_json(OUT / "checks.json")
    uhd = read_json(OUT / "uhd" / "checks.json")
    check(loop.get("third_act") is False, "1080p checks: third_act must be false")
    for key, width, height in (("loop", 1920, 1080), ("lite", 1280, 720)):
        item = loop.get(key)
        check(isinstance(item, dict), f"1080p checks: missing {key}")
        if not isinstance(item, dict):
            continue
        check(item.get("size") == [width, height], f"{key}: expected {width}x{height}")
        check(item.get("fps") == 30, f"{key}: expected 30 fps")
        check(item.get("frames") == 480, f"{key}: expected 480 frames")
        check(abs(float(item.get("seconds", 0)) - 16.0) < 0.01, f"{key}: expected 16 seconds")
        check(item.get("duplicate_pairs") == [], f"{key}: continuous duplicate frames found")
        check(item.get("file") in {"two_act_loop_v06.mp4", "two_act_loop_v06_720p.mp4"},
              f"{key}: unexpected file name")
        check(isinstance(item.get("rgb_mae"), dict), f"{key}: missing RGB MAE samples")
        if isinstance(item.get("rgb_mae"), dict):
            seam = item["rgb_mae"].get("1")
            check(seam is not None and float(seam) < 3.0, f"{key}: loop seam RGB MAE too high ({seam})")
    check(uhd.get("size") == [3840, 2160], "4K checks: expected 3840x2160")
    check(uhd.get("fps") == 30, "4K checks: expected 30 fps")
    check(uhd.get("frames") == 480, "4K checks: expected 480 frames")
    check(abs(float(uhd.get("seconds", 0)) - 16.0) < 0.01, "4K checks: expected 16 seconds")
    check(uhd.get("duplicate_frames") == 0, "4K checks: duplicate frames found")
    quarter = uhd.get("quarter_size_rgb_mae")
    check(isinstance(quarter, dict), "4K checks: missing quarter-size frame differences")
    if isinstance(quarter, dict):
        seam = quarter.get("1")
        check(seam is not None and float(seam) < 3.0, f"4K: loop seam RGB MAE too high ({seam})")
    return loop, uhd


def validate_structure(loop: dict[str, Any], uhd: dict[str, Any]) -> None:
    for name in ("two_act_loop_v06.mp4", "two_act_loop_v06_720p.mp4", "two_act_loop_v06_4k.mp4"):
        require_file(name, OUT / name)
    for key, name in (("loop", "two_act_loop_v06.mp4"), ("lite", "two_act_loop_v06_720p.mp4")):
        actual = (OUT / name).stat().st_size if (OUT / name).is_file() else -1
        item = loop.get(key)
        check(isinstance(item, dict) and item.get("bytes") == actual,
              f"{name}: checks.json byte count mismatch")
    actual_4k = (OUT / "two_act_loop_v06_4k.mp4").stat().st_size if (OUT / "two_act_loop_v06_4k.mp4").is_file() else -1
    check(uhd.get("bytes") == actual_4k, "4K checks: byte count mismatch")
    for label, directory in (
        ("1080p raw", OUT / "raw"),
        ("1080p clip", OUT / "clip"),
        ("4K raw", OUT / "uhd" / "raw"),
        ("4K clip", OUT / "uhd" / "clip"),
    ):
        count = frame_count(directory)
        check(count == 480, f"{label}: expected 480 frames, found {count}")
    for name in ("forest.npz", "forest.json", "hall.npz", "hall.json"):
        require_file(name, OUT / name)


def validate_web() -> dict[str, Any]:
    for name in ("index.html", "project.json", "preview.jpg", "snow.webm"):
        require_file(f"web package {name}", PACKAGE / name)
    project = read_json(PACKAGE / "project.json")
    check(project.get("type") == "web", "project.json: type must be web")
    check(project.get("file") == "index.html", "project.json: file must be index.html")
    check(project.get("preview") == "preview.jpg", "project.json: preview must be preview.jpg")
    if (PACKAGE / "index.html").is_file():
        html = (PACKAGE / "index.html").read_text(encoding="utf-8")
        for token in ("snow.webm", "wallpaperPropertyListener", "preview.jpg"):
            check(token in html, f"index.html: missing token {token}")
    for label, image_path in (("package preview", PACKAGE / "preview.jpg"),
                              ("workshop preview", WEB_ROOT / "preview.jpg")):
        try:
            with Image.open(image_path) as image:
                width, height = image.size
                check(width >= 640 and abs(width / height - 16 / 9) < 0.01,
                      f"{label}: expected a >=640 px 16:9 image, got {width}x{height}")
        except OSError as exc:
            problems.append(f"{label}: cannot open: {exc}")

    info: dict[str, Any] = {}
    try:
        reader = ff.read_frames(str(PACKAGE / "snow.webm"))
        info = next(reader)
        count = sum(1 for _ in reader)
    except Exception as exc:  # noqa: BLE001 - report the verifier's exact failure
        problems.append(f"snow.webm: decode failed: {exc}")
        count = 0
    size = info.get("size")
    check(size == (3840, 2160), f"snow.webm: expected 3840x2160, got {size}")
    check(info.get("fps") == 30, f"snow.webm: expected 30 fps, got {info.get('fps')}")
    check(info.get("codec") == "vp9", f"snow.webm: expected VP9, got {info.get('codec')}")
    check(count == 480, f"snow.webm: expected 480 frames, got {count}")
    check(abs(float(info.get("duration", 0)) - 16.0) < 0.02,
          f"snow.webm: expected 16 seconds, got {info.get('duration')}")

    if not require_file("web zip", ZIP):
        return info
    expected = {
        f"{PACKAGE.name}/index.html": PACKAGE / "index.html",
        f"{PACKAGE.name}/project.json": PACKAGE / "project.json",
        f"{PACKAGE.name}/preview.jpg": PACKAGE / "preview.jpg",
        f"{PACKAGE.name}/snow.webm": PACKAGE / "snow.webm",
    }
    try:
        with ZipFile(ZIP) as archive:
            names = archive.namelist()
            check(set(names) == set(expected), f"zip entries do not match: {names}")
            for name, disk in expected.items():
                if name not in names:
                    continue
                check(archive.read(name) == disk.read_bytes(), f"zip entry differs from disk: {name}")
    except Exception as exc:  # noqa: BLE001
        problems.append(f"zip cannot be read: {exc}")
    return info


def main() -> int:
    loop, uhd = validate_checks()
    validate_structure(loop, uhd)
    web_info = validate_web()

    manifest_path = OUT / "release.json"
    if problems:
        print("Release verification FAILED:")
        for problem in problems:
            print(f"  - {problem}")
        return 1

    artifacts = [
        artifact("两幕循环 1080p", OUT / "two_act_loop_v06.mp4"),
        artifact("两幕循环 720p", OUT / "two_act_loop_v06_720p.mp4"),
        artifact("两幕循环 4K", OUT / "two_act_loop_v06_4k.mp4"),
        artifact("Web 壁纸视频", PACKAGE / "snow.webm"),
        artifact("Web 壁纸包", ZIP),
        artifact("Web 项目入口", PACKAGE / "index.html"),
        artifact("Web 项目配置", PACKAGE / "project.json"),
        artifact("Web 预览图", PACKAGE / "preview.jpg"),
        artifact("发布用预览图", WEB_ROOT / "preview.jpg"),
    ]
    manifest = {
        "schema": 1,
        "release": RELEASE,
        "title": "雪椿 · 枫林与月下道场",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "source_checks": {
            "checks_json": (OUT / "checks.json").relative_to(ROOT).as_posix(),
            "uhd_checks_json": (OUT / "uhd" / "checks.json").relative_to(ROOT).as_posix(),
        },
        "video": {
            "frames": 480,
            "fps": 30,
            "seconds": 16.0,
            "1080p": loop["loop"],
            "720p": loop["lite"],
            "4K": uhd,
            "webm": {
                "size": list(web_info.get("size", ())),
                "fps": web_info.get("fps"),
                "codec": web_info.get("codec"),
                "frames": 480,
                "seconds": web_info.get("duration"),
            },
        },
        "artifacts": artifacts,
        "notes": [
            "第三幕未参与本发布。",
            "Wallpaper Engine 的实机导入、循环与资源占用需要在具备该软件的环境补测并单独记录。",
        ],
    }
    temp = manifest_path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, manifest_path)
    print(f"Release verification PASSED: {manifest_path}")
    for entry in artifacts:
        print(f"  {entry['label']}: {entry['bytes']} bytes  {entry['sha256'][:16]}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
