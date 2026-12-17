"""Headless photo processing CLI. Success and failure both emit one JSON line."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import time

from retouch_core import check, cv2, np, process, validate
import PIL
from PIL import Image, ImageCms, ImageOps
import psutil

DEFAULT = Path(__file__).resolve().parents[1]/"config"/"retouch.default.json"
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
RESAMPLE = Image.Resampling.LANCZOS


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def args():
    cli = Parser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    for name in ("inspect","segment","sam","parts","preview","export"):
        sub = subs.add_parser(name)
        sub.add_argument("--input",required=True,type=Path)
        sub.add_argument("--out",required=True,type=Path)
        if name in ("segment","sam","parts"):
            sub.add_argument("--gpu",default="RTX 2060")
        if name == "parts":
            sub.add_argument("--select",nargs="+")
            sub.add_argument("--plan",type=Path)
        elif name == "sam":
            sub.add_argument("--point",type=float,nargs=2,action="append")
            sub.add_argument("--negative",type=float,nargs=2,action="append")
            sub.add_argument("--box",type=float,nargs=4)
            sub.add_argument("--candidate",type=int,choices=(0,1,2))
        elif name == "segment":
            sub.add_argument("--target",choices=("face","body","both"),default="face")
        elif name != "inspect":
            sub.add_argument("--recipe",required=True,type=Path)
            sub.add_argument("--edits",type=Path)
        if name == "preview":
            sub.add_argument("--debug",action="store_true")
            sub.add_argument("--crop",metavar="X,Y,W,H")
    return cli.parse_args()


def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def metadata(path):
    with path.open("rb") as file:
        header = file.read(26)
        file.seek(0)
        sha = hashlib.file_digest(file,"sha256").hexdigest()
    with Image.open(path) as im:
        check(im.format in ("JPEG","PNG"), "input: expected JPEG or PNG")
        check(not getattr(im,"is_animated",False), "input: animated images unsupported")
        if im.format=="PNG":
            check(header[24]==8 and header[25] in (2,6), "input: expected 8-bit RGB/RGBA PNG")
        check(im.mode in ("RGB","RGBA") and "transparency" not in im.info,
              "input: expected RGB or explicit RGBA")
        w,h = im.size
        orientation = im.getexif().get(274,1)
        if orientation in (5,6,7,8):
            w,h = h,w
        check(min(w,h)>=2,"input: minimum size 2x2")
        return dict(sha256=sha,width=w,height=h),dict(
            format=im.format,mode=im.mode,orientation=orientation,
            color="ICC to sRGB" if im.info.get("icc_profile") else "assumed sRGB")


def load(path,small):
    with Image.open(path) as im:
        if small and im.format=="JPEG":
            scale = min(1,1280/max(im.size))
            im.draft("RGB",tuple(max(1,round(n*scale)) for n in im.size))
        if small:
            im.thumbnail((1280,1280),RESAMPLE)
        ImageOps.exif_transpose(im,in_place=True)
        profile = im.info.get("icc_profile")
        if profile:
            src = ImageCms.ImageCmsProfile(io.BytesIO(profile))
            ImageCms.profileToProfile(im,src,SRGB,outputMode=im.mode,inPlace=True)
        return np.array(im)


def display(pixels):
    im = Image.fromarray(pixels)
    if im.mode=="RGBA":
        bg = Image.new("RGB",im.size,(128,128,128))
        bg.paste(im,mask=im.getchannel("A"))
        return bg
    return im


def compare(before,after,path):
    canvas = Image.new("RGB",(before.width*2,before.height))
    canvas.paste(before)
    canvas.paste(display(after),(before.width,0))
    canvas.save(path,quality=94,subsampling=0,icc_profile=SRGB.tobytes())


def stats(pixels):
    hist = np.zeros(256,np.int64)
    black = white = 0
    for start in range(0,len(pixels),512):
        part = pixels[start:start+512]
        rgb = part[:,:,:3]
        if part.shape[2]==4:
            rgb = rgb[part[:,:,3]!=0].reshape(-1,1,3)
        if not rgb.size:
            continue
        luma = cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        hist += np.bincount(luma.ravel(),minlength=256)
        black += int(np.any(rgb==0,axis=2).sum())
        white += int(np.any(rgb==255,axis=2).sum())
    count = int(hist.sum())
    if count==0:
        return {"pixels":0}
    return dict(pixels=count,luma_p01_p50_p99=np.searchsorted(hist.cumsum(),
                np.ceil(np.array([.01,.5,.99])*count)).tolist(),
                any_channel_black=black/count,any_channel_white=white/count)


def crop_box(spec,source):
    try:
        x,y,w,h = map(int,spec.split(","))
    except ValueError:
        raise ValueError("crop: expected x,y,w,h") from None
    check(min(x,y)>=0 and min(w,h)>0 and x+w<=source["width"] and y+h<=source["height"],
          "crop: outside image")
    return np.s_[y:y+h,x:x+w]


def main(opt):
    start = time.perf_counter()
    source,info = metadata(opt.input)
    mode,out = opt.command,opt.out
    inspect = mode in ("inspect","segment","sam","parts")
    recipe = json.loads((DEFAULT if inspect else opt.recipe).read_text(encoding="utf-8-sig"))
    if inspect:
        recipe["source"] = source
    if getattr(opt,"edits",None):
        edits = json.loads(opt.edits.read_text(encoding="utf-8-sig"))
        check("parts" in recipe and isinstance(edits,dict),"--edits requires a parts recipe and object")
        recipe["edits"] = edits
    validate(recipe,source)
    check(not out.exists(),"out: directory already exists")
    crop = crop_box(opt.crop,source) if getattr(opt,"crop",None) else None
    notes = []
    if info["color"]=="assumed sRGB":
        notes.append("no ICC profile, assumed sRGB")
    if recipe["skin"]["strength"] and not recipe["skin"]["include"] and "semantic_mask" not in recipe["skin"]:
        notes.append("empty skin.include, skipped smoothing")
    report = dict(command=mode,source=source,input_info=info,warnings=notes,
                  python=sys.version.split()[0],numpy=np.__version__,opencv=cv2.__version__,
                  pillow=PIL.__version__,threads=cv2.getNumThreads(),opencl=cv2.ocl.useOpenCL())
    pixels = load(opt.input,mode!="export")
    report["processed_wh"] = list(pixels.shape[1::-1])
    report["before"] = stats(pixels)
    if mode=="preview":
        before = display(pixels).copy()
    if not inspect:
        pixels,grid = process(pixels,recipe,getattr(opt,"debug",False))
        report["after"] = stats(pixels)
    if mode=="parts":
        from parts_gpu import generate
        plan = {name:{} for name in opt.select or []}
        if opt.plan:
            overrides = json.loads(opt.plan.read_text(encoding="utf-8-sig"))
            check(isinstance(overrides,dict),"--plan expects an object")
            plan.update(overrides)
        check(plan and all(isinstance(item,dict) for item in plan.values()),
              "parts: provide --select names or --plan with part objects")
        report["segmentation"],images = generate(
            opt,pixels,np.asarray(display(pixels)),recipe,plan,lambda:load(opt.input,False),display)
        notes.extend(report["segmentation"]["warnings"])
        validate(recipe,source)
    elif mode=="sam":
        from sam_gpu import sam
        report["segmentation"] = sam(opt,pixels,np.asarray(display(pixels)),recipe)
        if not report["segmentation"]["selected_pixels"]:
            notes.append("empty SAM mask")
    elif mode=="segment":
        from segment_gpu import segment
        report["segmentation"] = segment(pixels,np.asarray(display(pixels)),opt.gpu,
                                          opt.target,recipe,out)
        if not report["segmentation"]["selected_pixels"]:
            notes.append("no selected skin detected")
    else:
        out.mkdir(parents=True,exist_ok=False)
    if mode=="parts":
        # Publish masks and their recipe as a single directory, even on retries.
        out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            bundle = Path(tmp)/"parts"
            bundle.mkdir()
            for name,image in images.items():
                image.save(bundle/name,quality=95)
            write_json(bundle/"edits.json",recipe["edits"])
            write_json(bundle/"plan.json",plan)
            display(pixels).save(bundle/"source.jpg",quality=94,icc_profile=SRGB.tobytes())
            write_json(bundle/"v00.json",recipe)
            finish_report(bundle,report,start)
            bundle.rename(out)
        return summary(out,report)
    if inspect:
        display(pixels).save(out/"source.jpg",quality=94,icc_profile=SRGB.tobytes())
    elif mode=="preview":
        compare(before,pixels,out/"before_after.jpg")
        if grid is not None:
            display(grid).save(out/"debug.png")
        if crop is not None:
            original = load(opt.input,False)
            detail = display(original[crop]).copy()
            full,_ = process(original,recipe,region=crop)
            compare(detail,full[crop],out/"crop.jpg")
            report["crop"] = opt.crop
    else:
        Image.fromarray(pixels).save(out/"retouched.png",icc_profile=SRGB.tobytes(),compress_level=3)
    write_json(out/("v00.json" if inspect else "recipe.json"),recipe)
    finish_report(out,report,start)
    return summary(out,report)


def finish_report(out,report,start):
    mem = psutil.Process().memory_info()
    peak = getattr(mem,"peak_wset",None)
    report.update(seconds=round(time.perf_counter()-start,3),
                  peak_mib=round(peak/1048576,1) if peak else None,
                  peak_method="psutil peak_wset" if peak else None)
    write_json(out/"report.json",report)


def summary(out,report):
    return dict(ok=True,out=str(out.resolve()),seconds=report["seconds"],
                peak_mib=report["peak_mib"],warnings=report["warnings"])


if __name__=="__main__":
    try:
        print(json.dumps(main(args()),ensure_ascii=True))
    except Exception as error:
        print(json.dumps(dict(ok=False,error=str(error),type=type(error).__name__)))
        sys.exit(1)
