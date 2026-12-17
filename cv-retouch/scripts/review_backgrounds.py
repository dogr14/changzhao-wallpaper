"""Build background candidate contact sheets and brightness metrics."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

IMAGES = ["DSC_2692", "DSC_2709", "DSC_2710", "DSC_2713",
          "DSC_2718", "DSC_2721", "DSC_2729"]


def metrics(path):
    with Image.open(path) as im:
        rgb = np.asarray(im.convert("RGB"), np.float32)
    h, w = rgb.shape[:2]
    luma = rgb[:, :, 0] * .2126 + rgb[:, :, 1] * .7152 + rgb[:, :, 2] * .0722
    center = luma[h // 4:3 * h // 4, w // 4:3 * w // 4].mean()
    corners = np.concatenate([
        luma[:h // 8, :w // 8].ravel(), luma[:h // 8, -w // 8:].ravel(),
        luma[-h // 8:, :w // 8].ravel(), luma[-h // 8:, -w // 8:].ravel(),
    ]).mean()
    mean = rgb.reshape(-1, 3).mean(0)
    tint = float(np.abs(mean - mean.mean()).max())
    # High-frequency residual: mottled candidates have a much larger value.
    try:
        import cv2
        gray = luma.astype(np.float32)
        residual = gray - cv2.GaussianBlur(gray, (0, 0), 4.0)
        texture = float(residual.std())
    except Exception:
        texture = None
    return dict(center_luma=round(float(center), 1), corner_luma=round(float(corners), 1),
                gradient=round(float(center - corners), 1),
                mean_rgb=[round(float(v), 1) for v in mean], tint=round(tint, 1),
                texture=None if texture is None else round(texture, 2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    opt = parser.parse_args()
    opt.out.mkdir(parents=True, exist_ok=True)
    report = {}
    for name in IMAGES:
        folder = opt.candidates / name
        files = sorted(folder.glob("cand_*.png"))
        report[name] = {f.name: metrics(f) for f in files}
    (opt.out / "candidate_metrics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Two contact sheets keep tiles readable after image preview scaling.
    groups = [IMAGES[:4], IMAGES[4:]]
    for index, group in enumerate(groups, 1):
        tw, th = 250, 375
        cols = 6
        sheet = Image.new("RGB", (tw * cols, (th + 26) * len(group)), (28, 28, 28))
        draw = ImageDraw.Draw(sheet)
        for row, name in enumerate(group):
            files = sorted((opt.candidates / name).glob("cand_*.png"))
            for col, file in enumerate(files[:cols]):
                with Image.open(file) as im:
                    tile = im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
                top = row * (th + 26)
                sheet.paste(tile, (col * tw, top + 26))
                draw.text((col * tw + 8, top + 7), f"{name}  {file.stem.replace('cand_', 'c')}",
                          fill=(238, 238, 238))
        sheet.save(opt.out / f"backgrounds_sheet_{index}.jpg", quality=90)
        print("saved", opt.out / f"backgrounds_sheet_{index}.jpg", sheet.size)


if __name__ == "__main__":
    main()
