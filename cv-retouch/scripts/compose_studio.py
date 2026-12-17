"""Composite a retouched RGBA cutout onto a full-size studio backdrop.

The subject is composited at native resolution (no resampling). Shadows are
derived from the alpha channel: soft cast shadows on the backdrop plus, when
the figure ends above the frame bottom, a ground contact shadow. Optional
light wrap blends the blurred backdrop light into the subject's inner edge so
the cutout reads as photographed in the same studio.
"""
import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageCms

ICCP = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
TILE = 256


def args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", type=Path, required=True, help="retouched RGBA PNG")
    parser.add_argument("--background", type=Path, required=True, help="full-size RGB background")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--preview", type=Path, help="optional small JPEG preview")
    parser.add_argument("--wall-dx", type=float, default=0.012, help="cast shadow x offset / width")
    parser.add_argument("--wall-dy", type=float, default=0.006, help="cast shadow y offset / height")
    parser.add_argument("--wall-sigma", type=float, default=0.014, help="cast shadow blur / min side")
    parser.add_argument("--wall-strength", type=float, default=0.30)
    parser.add_argument("--far-dx", type=float, default=0.0, help="wide ambient shadow x offset / width")
    parser.add_argument("--far-dy", type=float, default=0.0, help="wide ambient shadow y offset / height")
    parser.add_argument("--far-sigma", type=float, default=0.035, help="wide ambient shadow blur / min side")
    parser.add_argument("--far-strength", type=float, default=0.0)
    parser.add_argument("--tight-dx", type=float, default=0.004)
    parser.add_argument("--tight-dy", type=float, default=0.002)
    parser.add_argument("--tight-sigma", type=float, default=0.004)
    parser.add_argument("--tight-strength", type=float, default=0.16)
    parser.add_argument("--ground", choices=("auto", "on", "off"), default="auto")
    parser.add_argument("--ground-dy", type=float, default=0.010, help="contact shadow y offset / height")
    parser.add_argument("--ground-sigma", type=float, default=0.008, help="contact shadow blur / min side")
    parser.add_argument("--ground-strength", type=float, default=0.38)
    parser.add_argument("--ground-height", type=float, default=0.18, help="lower silhoutte band / figure height")
    parser.add_argument("--contact-strength", type=float, default=0.42)
    parser.add_argument("--contact-sigma", type=float, default=0.002)
    parser.add_argument("--contact-height", type=float, default=0.035, help="lowest band / figure height")
    parser.add_argument("--wrap-strength", type=float, default=0.0,
                        help="light wrap blend strength (0 = off)")
    parser.add_argument("--wrap-radius", type=float, default=0.003,
                        help="light wrap edge width / min side")
    parser.add_argument("--wrap-scale", type=float, default=2.5,
                        help="gain applied to the inner edge band")
    parser.add_argument("--bounce-strength", type=float, default=0.0,
                        help="subtle colour light bounce from the subject onto the backdrop")
    parser.add_argument("--bounce-sigma", type=float, default=0.025,
                        help="bounce light blur / min side")
    parser.add_argument("--tile", type=int, default=TILE)
    return parser.parse_args()


def shifted_blur(alpha, dx, dy, sigma, w, h):
    matrix = np.float32([[1, 0, dx], [0, 1, dy]])
    moved = cv2.warpAffine(alpha, matrix, (w, h), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if sigma > 0:
        moved = cv2.GaussianBlur(moved, (0, 0), sigma, borderType=cv2.BORDER_CONSTANT)
    return moved


def taper(alpha, start, end, fade):
    """Copy alpha rows [start, end] with a smooth zero-to-one weight at the top."""
    layer = np.zeros_like(alpha)
    rows = np.arange(start, end + 1, dtype=np.float32)
    fade_end = max(start + 1.0, end - fade)
    t = np.clip((rows - start) / (fade_end - start), 0, 1)
    t = t * t * (3 - 2 * t)
    layer[start:end + 1] = (alpha[start:end + 1].astype(np.float32) * t[:, None]).astype(np.uint8)
    return layer


def ground_layers(alpha, opt, w, h):
    """Contact shadows for figures that end above the bottom edge."""
    ys, xs = np.where(alpha > 8)
    if ys.size == 0:
        return []
    top, bottom = int(ys.min()), int(ys.max())
    figure_h = bottom - top + 1
    if opt.ground == "off" or (opt.ground == "auto" and bottom >= h - 8):
        return []
    short = min(w, h)
    layers = []
    # Broad diffuse shadow cast by the lower body onto the floor, with a
    # tapered source so the blur never starts at a hard horizontal edge.
    band_h = max(8, int(opt.ground_height * figure_h))
    start = max(0, bottom - band_h + 1)
    source = taper(alpha, start, bottom, fade=0.45 * (bottom - start + 1))
    ground = shifted_blur(source, 0, opt.ground_dy * h, opt.ground_sigma * short, w, h)
    layers.append(("ground", ground, opt.ground_strength))
    # Narrow darker contact / ambient occlusion under the lowest contact points.
    block_h = max(6, int(opt.contact_height * figure_h))
    start2 = max(0, bottom - block_h + 1)
    contact_src = taper(alpha, start2, bottom, fade=0.55 * (bottom - start2 + 1))
    contact = shifted_blur(contact_src, 0, opt.ground_dy * h * 0.45,
                           max(1.0, opt.contact_sigma * short), w, h)
    layers.append(("contact", contact, opt.contact_strength))
    return layers


def main():
    opt = args()
    started = time.perf_counter()
    with Image.open(opt.subject) as im:
        subject = np.asarray(im.convert("RGBA"))
    with Image.open(opt.background) as im:
        background = np.asarray(im.convert("RGB"))
    h, w = subject.shape[:2]
    if background.shape[:2] != (h, w):
        raise SystemExit(f"background size {background.shape[1::-1]} != subject size {(w, h)}")
    alpha = subject[:, :, 3]
    short = min(w, h)
    layers = []
    if opt.wall_strength > 0:
        layers.append(("wall", shifted_blur(alpha, opt.wall_dx * w, opt.wall_dy * h,
                                            opt.wall_sigma * short, w, h), opt.wall_strength))
    if opt.far_strength > 0:
        layers.append(("far", shifted_blur(alpha, opt.far_dx * w, opt.far_dy * h,
                                          opt.far_sigma * short, w, h), opt.far_strength))
    if opt.tight_strength > 0:
        layers.append(("tight", shifted_blur(alpha, opt.tight_dx * w, opt.tight_dy * h,
                                            opt.tight_sigma * short, w, h), opt.tight_strength))
    layers.extend(ground_layers(alpha, opt, w, h))
    wrap_color = wrap_mask = None
    if opt.wrap_strength > 0:
        wrap_sigma = max(1.0, opt.wrap_radius * short)
        # Lit backdrop color (before its own shadow) supplies the light spill.
        wrap_color = cv2.GaussianBlur(background, (0, 0), wrap_sigma,
                                      borderType=cv2.BORDER_REPLICATE)
        alpha_f = alpha.astype(np.float32) / 255.0
        soft_alpha = cv2.GaussianBlur(alpha_f, (0, 0), wrap_sigma,
                                      borderType=cv2.BORDER_CONSTANT)
        wrap_mask = np.clip((alpha_f - soft_alpha) * opt.wrap_scale, 0, 1)
    if wrap_mask is not None:
        solid = alpha > 0
        inner = cv2.distanceTransform(solid.astype(np.uint8), cv2.DIST_L2, 5)
        core = inner > (2.5 * max(1.0, opt.wrap_radius * short) + 2)
    else:
        core = alpha > 0
    if opt.bounce_strength > 0:
        # Low-frequency colour spill: the subject's local colour tints the
        # backdrop very slightly, as if its light bounced onto the seamless.
        background = background.copy()
        small_w, small_h = max(16, w // 8), max(16, h // 8)
        small_rgb = cv2.resize(subject[:, :, :3], (small_w, small_h),
                               interpolation=cv2.INTER_AREA).astype(np.float32)
        small_a = cv2.resize(alpha, (small_w, small_h),
                             interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        sigma_small = max(1.0, opt.bounce_sigma * short / 8.0)
        premult = small_rgb * small_a[:, :, None]
        blur_pre = cv2.GaussianBlur(premult, (0, 0), sigma_small)
        blur_a = cv2.GaussianBlur(small_a, (0, 0), sigma_small)
        spill = blur_pre / np.maximum(blur_a[:, :, None], 1e-4)
        spill_u8 = np.clip(spill, 0, 255).astype(np.uint8)
        mask_u8 = np.clip(blur_a * 255.0, 0, 255).astype(np.uint8)
        spill_full = cv2.resize(spill_u8, (w, h), interpolation=cv2.INTER_LINEAR)
        mask_full = cv2.resize(mask_u8, (w, h), interpolation=cv2.INTER_LINEAR)
        for top in range(0, h, opt.tile):
            end = min(top + opt.tile, h)
            m = mask_full[top:end].astype(np.float32)[:, :, None] / 255.0 \
                * opt.bounce_strength
            background[top:end] = np.clip(np.rint(
                background[top:end].astype(np.float32) * (1.0 - m)
                + spill_full[top:end].astype(np.float32) * m), 0, 255).astype(np.uint8)
        del spill_full, mask_full, spill_u8, mask_u8, premult, blur_pre, blur_a, spill
    out = np.empty((h, w, 3), np.uint8)
    max_diff = core_diff = 0
    for top in range(0, h, opt.tile):
        end = min(top + opt.tile, h)
        a = alpha[top:end].astype(np.float32) / 255.0
        fg = subject[top:end, :, :3].astype(np.float32)
        source_fg = fg
        bg = background[top:end].astype(np.float32)
        factor = np.ones_like(bg)
        for _, mask, strength in layers:
            shade = 1.0 - strength * (mask[top:end].astype(np.float32) / 255.0)
            factor *= shade[:, :, None]
        shaded = bg * factor
        if wrap_mask is not None:
            weight = wrap_mask[top:end, :, None] * opt.wrap_strength
            spill = wrap_color[top:end].astype(np.float32)
            fg = fg * (1.0 - weight) + spill * weight
        mixed = fg * a[:, :, None] + shaded * (1.0 - a[:, :, None])
        rounded = np.clip(np.rint(mixed), 0, 255).astype(np.uint8)
        opaque = a >= 1.0
        if opaque.any():
            diff = int(np.abs(rounded[opaque].astype(np.int16)
                              - source_fg[opaque].astype(np.int16)).max())
            max_diff = max(max_diff, diff)
        deep = opaque & core[top:end]
        if deep.any():
            original = subject[top:end, :, :3][deep].astype(np.int16)
            diff = int(np.abs(rounded[deep].astype(np.int16) - original).max())
            core_diff = max(core_diff, diff)
        out[top:end] = rounded
    opt.out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(opt.out, compress_level=6, icc_profile=ICCP)
    if opt.preview:
        opt.preview.parent.mkdir(parents=True, exist_ok=True)
        preview = Image.fromarray(out)
        preview.thumbnail((1200, 1800), Image.Resampling.LANCZOS)
        preview.save(opt.preview, quality=90, icc_profile=ICCP)
    summary = dict(ok=True, out=str(opt.out), size=[w, h], shadow_layers=[
        dict(kind=kind, strength=round(strength, 3)) for kind, _, strength in layers
    ], light_wrap=dict(strength=opt.wrap_strength, radius=opt.wrap_radius),
        light_bounce=dict(strength=opt.bounce_strength, sigma=opt.bounce_sigma),
        opaque_max_diff=max_diff, core_max_diff=core_diff,
        seconds=round(time.perf_counter() - started, 2))
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
