"""Batch: full-size backgrounds -> studio composites -> previews/report.

The selection JSON maps an image stem to its chosen diffusion candidate and
the background/compose options. Everything is written under --out; the
originals in 导出_PNG and the retouched RGBA files are only read.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent


def flags(options):
    result = []
    for key, value in options.items():
        result.append("--" + key.replace("_", "-"))
        if isinstance(value, (list, tuple)):
            result.extend(str(v) for v in value)
        else:
            result.append(str(value))
    return result


def run(script, *args):
    env = dict(os.environ, PYTHONUTF8="1")
    result = subprocess.run([sys.executable, str(HERE / script), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8",
                            env=env, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(f"{script} failed: {result.stdout}\n{result.stderr}")
    line = [ln for ln in result.stdout.strip().splitlines() if ln.startswith("{")]
    if not line:
        raise SystemExit(f"{script}: no JSON output: {result.stdout}\n{result.stderr}")
    return json.loads(line[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--retouched", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    opt = parser.parse_args()
    selection = json.loads(opt.selection.read_text(encoding="utf-8-sig"))
    for folder in ("backgrounds", "final", "retouched", "previews", "candidates"):
        (opt.out / folder).mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    report = {"selection": str(opt.selection), "items": {}}
    for name, item in selection.items():
        candidate = opt.candidates / item["candidate"]
        subject = opt.retouched / name / "retouched.png"
        background = opt.out / "backgrounds" / f"{name}_bg.png"
        final = opt.out / "final" / f"{name}_studio_gray.png"
        preview = opt.out / "previews" / f"{name}_preview.jpg"
        if not candidate.exists():
            raise SystemExit(f"missing candidate {candidate}")
        if not subject.exists():
            raise SystemExit(f"missing retouched image {subject}")
        bg_args = dict(item.get("background", {}))
        bg_args["input"] = str(candidate)
        bg_args["out"] = str(background)
        bg_args["size"] = item.get("size", [5504, 8256])
        bg = run("prepare_background.py", *flags(bg_args))
        comp_args = dict(item.get("compose", {}))
        comp = run("compose_studio.py", "--subject", subject, "--background", background,
                   "--out", final, "--preview", preview, *flags(comp_args))
        shutil.copy2(subject, opt.out / "retouched" / f"{name}.png")
        shutil.copy2(candidate, opt.out / "candidates" / f"{name}_candidate.png")
        report["items"][name] = dict(candidate=str(item["candidate"]),
                                     background=bg, compose=comp,
                                     final=str(final), preview=str(preview))
        print(f"{name} ok", flush=True)
    report["seconds"] = round(time.perf_counter() - started, 1)
    (opt.out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "out": str(opt.out), "items": list(selection),
                      "seconds": report["seconds"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
