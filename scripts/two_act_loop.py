"""Build the two-act loop and its transition comparison.

Act 1 (1-240) and Act 2 (241-480) keep their approved frames.  At the end of
Act 2 the washi paper covers the lens, so this loop continues the paper's
right-to-left movement over the opening of Act 1.  Rather than a hard cut, the
paper's edge, its motion softness and Act 1's focus are animated over 24 frames
(0.8 s).  The total length stays 480 frames at 30 fps.

Run with the wallpaper Python environment:

    .venv-wallpaper/Scripts/python.exe scripts/two_act_loop.py all
    .venv-wallpaper/Scripts/python.exe scripts/two_act_loop.py build
    .venv-wallpaper/Scripts/python.exe scripts/two_act_loop.py encode
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg as ff
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "05_render/preview/shot03_gallery_v06/clip"
OUT = ROOT / "05_render/preview/two_act_loop_v01"
CLIP = OUT / "clip"
W, H = 1280, 720
FPS = 30
ACT1_END = 240
ACT2_START = 241
TOTAL = 480
TRANSITION_FRAMES = 24
START_SHIFT = 8.0
EXTRA_SHIFT = 96.0
EASE = 0.12
INITIAL_VELOCITY = 8.0
BLUR_START = 10.0
FEATHER_BASE = 20.0
FEATHER_PER_PIXEL = 1.6

COLOUR = "scale=out_color_matrix=bt709:out_range=limited"
PACE = (
    "format=yuv444p,settb=expr=1/30000,setpts='PTS-8000*pow(sin(PI*clip((N-44)/140,0,1)),2)"
    "-10000*pow(sin(PI*clip((N-271)/138,0,1)),2)',framerate=fps=30:interp_start=0:interp_end=255:flags=0,"
    "tpad=stop_mode=clone:stop_duration=0.1"
)
FINAL = "format=yuv420p,hqdn3d=1.15:1:1.6:1.35"


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def transition_plan() -> list[dict]:
    """Return the per-frame paper shift, soft edge and focus radius."""
    plan: list[dict] = []
    previous_shift = None
    end_shift = W + EXTRA_SHIFT
    for k in range(TRANSITION_FRAMES):
        t = k / (TRANSITION_FRAMES - 1)
        eased = EASE * t + (1.0 - EASE) * smoothstep(t)
        shift = START_SHIFT + (end_shift - START_SHIFT) * eased
        shift = int(round(shift))
        velocity = INITIAL_VELOCITY if previous_shift is None else shift - previous_shift
        feather = round(FEATHER_BASE + FEATHER_PER_PIXEL * max(velocity, 0), 2)
        blur = round(BLUR_START * (1.0 - t) ** 1.4, 3)
        plan.append(
            {
                "frame": k + 1,
                "t": round(t, 6),
                "shift": shift,
                "edge": W - shift,
                "velocity": velocity,
                "feather": feather,
                "focus_blur": blur,
            }
        )
        previous_shift = shift
    assert plan[0]["shift"] == 8
    assert plan[-1]["edge"] < 0
    return plan


def mask_for(edge: int, feather: float) -> Image.Image:
    """Paper alpha: fully opaque left of edge-feather, zero at and beyond edge."""
    values = []
    for x in range(W):
        values.append(round(255 * smoothstep((edge - x) / feather)))
    row = bytes(values)
    return Image.frombytes("L", (W, H), row * H)


def composite_frame(frame: int, paper: Image.Image, step: dict) -> Image.Image:
    source = Image.open(SRC / f"f{frame:04}.png").convert("RGB")
    if step["focus_blur"] > 0.05:
        source = source.filter(ImageFilter.GaussianBlur(step["focus_blur"]))
    if step["edge"] <= 0:
        return source.convert("RGBA")

    shift = step["shift"]
    paper_canvas = Image.new("RGB", (W, H))
    paper_canvas.paste(paper.crop((shift, 0, W, H)), (0, 0))
    mask = mask_for(step["edge"], step["feather"])
    return Image.composite(paper_canvas, source, mask).convert("RGBA")


def build_contact_sheet() -> None:
    entries = [
        (480, "第二幕 480 · 和纸遮满"),
        (1, "过渡 01"),
        (2, "过渡 02"),
        (4, "过渡 04"),
        (6, "过渡 06"),
        (8, "过渡 08"),
        (10, "过渡 10"),
        (12, "过渡 12"),
        (14, "过渡 14"),
        (16, "过渡 16"),
        (18, "过渡 18"),
        (20, "过渡 20"),
        (22, "过渡 22"),
        (24, "过渡 24"),
        (25, "第一幕 25"),
        (49, "第一幕 49"),
    ]
    cell_w, cell_h = 480, 270
    sheet = Image.new("RGB", (4 * cell_w, 4 * cell_h), (18, 15, 20))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 21)
    for n, (frame, label) in enumerate(entries):
        image = Image.open(CLIP / f"f{frame:04}.png").convert("RGB")
        image = image.resize((cell_w, cell_h), Image.LANCZOS)
        x = (n % 4) * cell_w
        y = (n // 4) * cell_h
        sheet.paste(image, (x, y))
        draw.rectangle((x, y, x + cell_w, y + 38), fill=(7, 6, 10))
        draw.text((x + 12, y + 6), label, fill=(245, 231, 216), font=font)
    sheet.save(OUT / "transition_contact.png")


def build() -> None:
    if not (SRC / f"f{TOTAL:04}.png").exists():
        raise FileNotFoundError(SRC)
    OUT.mkdir(parents=True, exist_ok=True)
    CLIP.mkdir(parents=True, exist_ok=True)

    print("Building 480 frames. Transition frames: 1-24.", flush=True)
    plan = transition_plan()
    paper = Image.open(SRC / "f0480.png").convert("RGB")
    paper_hash = sha256(SRC / "f0480.png")
    paper_by_frame = {step["frame"]: step for step in plan}

    for frame in range(1, TOTAL + 1):
        dest = CLIP / f"f{frame:04}.png"
        if frame in paper_by_frame:
            composite_frame(frame, paper, paper_by_frame[frame]).save(dest, format="PNG")
        else:
            shutil.copy2(SRC / f"f{frame:04}.png", dest)

    build_contact_sheet()
    parameters = {
        "version": "two_act_loop_v01",
        "canvas": [W, H],
        "fps": FPS,
        "frames": TOTAL,
        "seconds": TOTAL / FPS,
        "source_clip": "05_render/preview/shot03_gallery_v06/clip",
        "source_ranges": {"act1": [1, ACT1_END], "act2": [ACT2_START, TOTAL], "act3": None},
        "paper_plate": {
            "file": "05_render/preview/shot03_gallery_v06/clip/f0480.png",
            "sha256": paper_hash,
        },
        "transition": {
            "frames": [1, TRANSITION_FRAMES],
            "seconds": TRANSITION_FRAMES / FPS,
            "direction": "paper continues right-to-left and exits frame left; act 1 emerges from the right",
            "start_shift_px": START_SHIFT,
            "extra_shift_px": EXTRA_SHIFT,
            "ease_linear_weight": EASE,
            "initial_velocity_px_per_frame": INITIAL_VELOCITY,
            "feather_px": f"{FEATHER_BASE} + {FEATHER_PER_PIXEL} * paper velocity in px/frame; one-sided soft edge",
            "focus_blur_px_at_start": BLUR_START,
            "paper_gone_frame": next(step["frame"] for step in plan if step["edge"] <= 0),
            "focus_settle_frame": next(step["frame"] for step in reversed(plan) if step["focus_blur"] > 0.05) + 1,
            "frame_plan": plan,
        },
    }
    (OUT / "transition.json").write_text(json.dumps(parameters, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {CLIP} and transition.json", flush=True)


def rgb_mae(a: Image.Image, b: Image.Image) -> float:
    return round(sum(ImageStat.Stat(ImageChops.difference(a.convert("RGB"), b.convert("RGB"))).mean) / 3, 4)


def validate_clip() -> dict:
    found = sorted(CLIP.glob("f*.png"))
    if len(found) != TOTAL:
        raise AssertionError((len(found), TOTAL))
    report = {"frames": TOTAL, "seconds": TOTAL / FPS, "size": [W, H], "opaque": 0, "changed": [], "unchanged_ranges": [[25, 480]]}
    for frame in range(1, TOTAL + 1):
        path = CLIP / f"f{frame:04}.png"
        with Image.open(path) as im:
            if im.mode != "RGBA" or im.size != (W, H):
                raise AssertionError((frame, im.mode, im.size))
            if im.getchannel("A").getextrema() == (255, 255):
                report["opaque"] += 1
            else:
                raise AssertionError((frame, im.getchannel("A").getextrema()))
        if path.read_bytes() == (SRC / path.name).read_bytes():
            if frame < 25:
                raise AssertionError(("transition frame unexpectedly unchanged", frame))
        elif frame >= 25:
            raise AssertionError(("unexpected change outside transition", frame))
        else:
            report["changed"].append(frame)
    if report["changed"] != list(range(1, 25)):
        raise AssertionError(report["changed"])
    if (CLIP / "f0480.png").read_bytes() == (CLIP / "f0001.png").read_bytes():
        raise AssertionError("seam frames are identical")
    report["source_frames_used"] = {"act1": [1, ACT1_END], "act2": [ACT2_START, TOTAL], "act3": None}
    report["third_act_used"] = False
    report["seam_frames_differ"] = True
    report["transition_parameters"] = json.loads((OUT / "transition.json").read_text(encoding="utf-8"))["transition"]
    return report


def decode_video(path: Path, width: int, height: int, expected: int, keep: set[int] | None = None) -> dict:
    reader = ff.read_frames(str(path))
    info = next(reader)
    frames = {}
    count = 0
    for raw in reader:
        count += 1
        if len(raw) != width * height * 3:
            raise AssertionError((path.name, count, len(raw)))
        if keep and count in keep:
            frames[count] = Image.frombytes("RGB", (width, height), raw)
    if info["size"] != (width, height) or info["fps"] != FPS or info["codec"] != "h264":
        raise AssertionError((path.name, info))
    if count != expected or abs(info["duration"] - expected / FPS) >= 0.01:
        raise AssertionError((path.name, count, info["duration"], expected))
    return {
        "file": path.name,
        "bytes": path.stat().st_size,
        "codec": info["codec"],
        "size": list(info["size"]),
        "frames": count,
        "seconds": round(info["duration"], 3),
        "fps": info["fps"],
        "average_mbps": round(path.stat().st_size * 8 / info["duration"] / 1e6, 3),
        "kept_frames": sorted(frames),
        "_frames": frames,
    }


def encode_loop() -> dict:
    target = OUT / "two_act_loop_v01.mp4"
    cmd = [
        ff.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
        "-filter_threads", "5", "-framerate", str(FPS), "-start_number", "1",
        "-i", str(CLIP / "f%04d.png"),
        "-vf", ",".join((COLOUR, PACE, FINAL)),
        "-frames:v", str(TOTAL), "-an",
        "-c:v", "libx264", "-preset", "medium", "-threads", "6", "-crf", "14",
        "-maxrate", "14M", "-bufsize", "28M",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-g", "60", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target),
    ]
    subprocess.run(cmd, check=True)
    keep = set(range(1, 26)) | {240, 241, 479, 480}
    report = decode_video(target, W, H, TOTAL, keep)
    frames = report.pop("_frames")
    pairs = [(240, 241), (479, 480), (480, 1), (1, 2), (2, 3)]
    report["decoded_rgb_mae"] = {f"{a}-{b}": rgb_mae(frames[a], frames[b]) for a, b in pairs}
    report["decoded_mae_1_25"] = {
        f"{frame}-{frame + 1}": rgb_mae(frames[frame], frames[frame + 1]) for frame in range(1, 25)
    }
    report["transition_step_mae"] = {
        "min": min(report["decoded_mae_1_25"].values()),
        "max": max(report["decoded_mae_1_25"].values()),
    }
    return report


def encode_compare() -> dict:
    """Old hard cut (left) vs new wipe (right), normal then half speed."""
    WINDOW = 60
    target = OUT / "transition_compare_v01.mp4"
    with tempfile.TemporaryDirectory(prefix="two_act_compare_", dir=str(ROOT / "tmp")) as tmp:
        tmpdir = Path(tmp)
        old = tmpdir / "old"
        new = tmpdir / "new"
        old.mkdir()
        new.mkdir()
        for i in range(1, 21):
            frame = 460 + i
            shutil.copy2(CLIP / f"f{frame:04}.png", old / f"f{i:04}.png")
            shutil.copy2(CLIP / f"f{frame:04}.png", new / f"f{i:04}.png")
        for i in range(21, WINDOW + 1):
            frame = i - 20
            shutil.copy2(SRC / f"f{frame:04}.png", old / f"f{i:04}.png")
            shutil.copy2(CLIP / f"f{frame:04}.png", new / f"f{i:04}.png")
        graph = (
            f"[0:v]{COLOUR},{FINAL}[a];[1:v]{COLOUR},{FINAL}[b];"
            "[a][b]hstack=inputs=2:shortest=1,split=2[n][s];"
            "[s]setpts=2*(PTS-STARTPTS),tpad=stop_mode=clone:stop_duration=0.1,fps=30,"
            "trim=end_frame=120[t];[n][t]concat=n=2:v=1:a=0[v]"
        )
        cmd = [
            ff.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
            "-framerate", str(FPS), "-start_number", "1",
            "-i", str(old / "f%04d.png"),
            "-framerate", str(FPS), "-start_number", "1",
            "-i", str(new / "f%04d.png"),
            "-filter_complex", graph, "-map", "[v]",
            "-frames:v", "180", "-an",
            "-c:v", "libx264", "-preset", "medium", "-threads", "6", "-crf", "14",
            "-maxrate", "26M", "-bufsize", "52M",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-g", "60", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target),
        ]
        subprocess.run(cmd, check=True)
    report = decode_video(target, 2560, 720, 180)
    report.pop("_frames")
    report["layout"] = "left: hard cut; right: new paper wipe"
    report["window"] = "source 461-480 then 1-40; normal speed followed by half speed"
    return report


def encode() -> None:
    report = validate_clip()
    print("Clip checks passed.", flush=True)
    print("Encoding main loop...", flush=True)
    report["loop"] = encode_loop()
    print(report["loop"]["file"], report["loop"]["frames"], report["loop"]["seconds"], report["loop"]["decoded_rgb_mae"], flush=True)
    print("Encoding transition comparison...", flush=True)
    report["compare"] = encode_compare()
    print(report["compare"]["file"], report["compare"]["frames"], report["compare"]["size"], flush=True)
    (OUT / "checks.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote checks.json", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("build", "encode", "all"), nargs="?", default="all")
    args = parser.parse_args()
    if args.stage in ("build", "all"):
        build()
    if args.stage in ("encode", "all"):
        encode()
