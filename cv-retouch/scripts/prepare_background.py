"""Turn a small diffusion background into a smooth full-resolution studio backdrop.

Upscales with Lanczos, optionally smooths it, and writes a lossless sRGB PNG.
The brightness work is done in strips so memory stays bounded on 8 GB machines.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms, ImageFilter

ICCP = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", nargs=2, type=int, required=True, metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--presmooth", type=float, default=0.0,
                        help="Gaussian sigma in source pixels before upscaling")
    parser.add_argument("--blur", type=float, default=5.0, help="Gaussian sigma in output pixels")
    parser.add_argument("--dither", type=float, default=0.55, help="Gaussian dither amplitude in 8-bit levels")
    parser.add_argument("--grain", type=float, default=0.0,
                        help="luminance-correlated film grain amplitude in 8-bit levels")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--tint", nargs=3, type=float, default=[1.0, 1.0, 1.0],
                        metavar=("R", "G", "B"), help="channel multipliers for light colour")
    parser.add_argument("--gain", type=float, default=1.0, help="linear brightness multiplier")
    parser.add_argument("--offset", type=float, default=0.0, help="brightness offset in 8-bit levels")
    parser.add_argument("--floor-start", type=float, default=1.0,
                        help="fraction of height where a soft studio floor darkening starts (1 = off)")
    parser.add_argument("--floor-darken", type=float, default=0.0,
                        help="fractional darkening of the floor relative to the wall")
    parser.add_argument("--floor-feather", type=float, default=0.02,
                        help="floor transition height as a fraction of image height")
    return parser.parse_args()


def main():
    opt = args()
    started = time.perf_counter()
    with Image.open(opt.input) as im:
        src = im.convert("RGB")
        orig = src.size
        if opt.presmooth > 0:
            src = src.filter(ImageFilter.GaussianBlur(radius=opt.presmooth))
        big = src.resize(tuple(opt.size), Image.Resampling.LANCZOS)
        if opt.blur > 0:
            big = big.filter(ImageFilter.GaussianBlur(radius=opt.blur))
    w, h = big.size
    out = np.empty((h, w, 3), np.uint8)
    rows = np.arange(h, dtype=np.float32) / h
    if opt.floor_start < 1.0 and opt.floor_darken != 0.0:
        t = np.clip((rows - opt.floor_start) / max(1e-6, opt.floor_feather), 0, 1)
        t = t * t * (3 - 2 * t)
        floor_factor = (1.0 - opt.floor_darken * t)[:, None, None]
    else:
        floor_factor = None
    rng = np.random.default_rng(opt.seed)
    for top in range(0, h, 512):
        end = min(top + 512, h)
        band = np.asarray(big.crop((0, top, w, end)), dtype=np.float32)
        if any(v != 1.0 for v in opt.tint):
            band *= np.asarray(opt.tint, np.float32)
        if opt.gain != 1.0 or opt.offset != 0.0:
            band = band * opt.gain + opt.offset
        if floor_factor is not None:
            band = band * floor_factor[top:end]
        if opt.dither > 0:
            band += rng.normal(0.0, opt.dither, band.shape).astype(np.float32)
        if opt.grain > 0:
            luma_noise = rng.normal(0.0, opt.grain, (band.shape[0], band.shape[1], 1))
            chroma_noise = rng.normal(0.0, opt.grain * 0.35, band.shape)
            band += luma_noise.astype(np.float32) + chroma_noise.astype(np.float32)
        out[top:end] = np.clip(np.rint(band), 0, 255).astype(np.uint8)
    del big
    opt.out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(opt.out, compress_level=6, icc_profile=ICCP)
    pixels = out.reshape(-1, 3)
    mean = pixels.mean(0)
    center = out[h // 2 - h // 10:h // 2 + h // 10, w // 2 - w // 10:w // 2 + w // 10].reshape(-1, 3).mean(0)
    corners = np.concatenate([
        out[:h // 10, :w // 10].reshape(-1, 3),
        out[:h // 10, -w // 10:].reshape(-1, 3),
        out[-h // 10:, :w // 10].reshape(-1, 3),
        out[-h // 10:, -w // 10:].reshape(-1, 3),
    ]).mean(0)
    summary = dict(ok=True, out=str(opt.out), source=str(opt.input), source_size=orig,
                   size=list(opt.size), presmooth=opt.presmooth, blur=opt.blur,
                   dither=opt.dither, grain=opt.grain, tint=opt.tint,
                   gain=opt.gain, offset=opt.offset,
                   floor_start=opt.floor_start, floor_darken=opt.floor_darken,
                   floor_feather=opt.floor_feather,
                   mean_rgb=[round(float(v), 1) for v in mean],
                   center_rgb=[round(float(v), 1) for v in center],
                   corner_rgb=[round(float(v), 1) for v in corners],
                   seconds=round(time.perf_counter() - started, 2))
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
