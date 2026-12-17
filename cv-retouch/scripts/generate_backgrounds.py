"""Generate empty studio gradient backgrounds with SD-Turbo on the local GPU.

Usage:
    .venv-diffusion/Scripts/python.exe scripts/generate_backgrounds.py \
        --out .checks/studio_gray/candidates --candidates 4
"""
import argparse
import json
import time
from pathlib import Path

import torch
from diffusers import AutoPipelineForText2Image

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = {
    "DSC_2692": (
        "empty seamless studio backdrop with a gentle floor curve, smooth light grey gradient, "
        "soft spotlight on the centre, darker corners, subtle vignette, professional photo studio, "
        "diffused light from upper left, minimal, no people, no objects, no text"
    ),
    "DSC_2709": (
        "empty seamless studio backdrop, smooth neutral grey gradient, soft centre glow, "
        "darker edges, gentle vignette, professional portrait studio, diffused light from upper left, "
        "clean matte surface, no people, no objects, no text"
    ),
    "DSC_2710": (
        "empty seamless studio backdrop, smooth light neutral grey gradient, soft centre glow, "
        "darker edges, gentle vignette, professional portrait studio, diffused light from upper left, "
        "clean matte surface, no people, no objects, no text"
    ),
    "DSC_2713": (
        "empty seamless studio backdrop, smooth cool neutral grey gradient, soft centre glow, "
        "darker edges, gentle vignette, professional portrait studio, diffused light from upper left, "
        "clean matte surface, no people, no objects, no text"
    ),
    "DSC_2718": (
        "empty seamless studio backdrop, smooth medium grey gradient, soft centre glow, "
        "darker edges, gentle vignette, professional portrait studio, diffused light from upper left, "
        "clean matte surface, no people, no objects, no text"
    ),
    "DSC_2721": (
        "empty seamless studio backdrop, smooth light grey gradient, soft centre glow, "
        "darker edges, gentle vignette, professional portrait studio, diffused light from upper left, "
        "clean matte surface, no people, no objects, no text"
    ),
    "DSC_2729": (
        "empty seamless studio backdrop, smooth light neutral grey gradient, soft centre glow, "
        "darker edges, gentle vignette, professional portrait studio, diffused light from upper left, "
        "clean matte surface, no people, no objects, no text"
    ),
}


def args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="stabilityai/sd-turbo")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", default="512x768", help="width x height")
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--candidates", type=int, default=4)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--only", nargs="*", help="restrict to these image stems")
    return parser.parse_args()


def main():
    opt = args()
    width, height = (int(v) for v in opt.size.lower().split("x"))
    opt.out.mkdir(parents=True, exist_ok=True)
    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU is required")
    pipe = AutoPipelineForText2Image.from_pretrained(
        opt.model, dtype=torch.float16, variant="fp16"
    )
    pipe = pipe.to("cuda")
    pipe.set_progress_bar_config(disable=True)
    if hasattr(pipe, "enable_attention_slicing"):
        pipe.enable_attention_slicing()
    pipe.vae.enable_slicing()
    meta = dict(model=opt.model, size=[width, height], steps=opt.steps,
                candidates=opt.candidates, seed=opt.seed, items=[])
    started = time.perf_counter()
    for name, prompt in PROMPTS.items():
        if opt.only and name not in opt.only:
            continue
        folder = opt.out / name
        folder.mkdir(parents=True, exist_ok=True)
        for index in range(opt.candidates):
            seed = opt.seed + index
            target = folder / f"cand_{index}_seed{seed}.png"
            if target.exists():
                print("skip", target, flush=True)
                continue
            t0 = time.perf_counter()
            image = pipe(
                prompt=prompt,
                num_inference_steps=opt.steps,
                guidance_scale=0.0,
                width=width,
                height=height,
                generator=torch.Generator("cpu").manual_seed(seed),
            ).images[0]
            image.save(target)
            print(f"{name} cand {index} seed {seed} {time.perf_counter() - t0:.1f}s -> {target.name}",
                  flush=True)
        meta["items"].append(dict(name=name, prompt=prompt,
                                  candidates=[f"cand_{i}_seed{opt.seed + i}.png"
                                              for i in range(opt.candidates)]))
    total = time.perf_counter() - started
    meta["seconds"] = round(total, 2)
    (opt.out / "backgrounds.meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"done in {total:.1f}s", flush=True)


if __name__ == "__main__":
    main()
