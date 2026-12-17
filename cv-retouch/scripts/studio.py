"""Batch the common retouch, review and full-size export steps for an Agent."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

from retouch import (DEFAULT, Parser, SRGB, check, cv2, np, display, load, metadata,
                     process, stats, validate, finish_report, write_json)
from PIL import Image, ImageDraw, ImageOps
from portrait import CURVES, frequency, tone
from retouch_core import number, semantic_mask

ROOT = DEFAULT.parents[1]
ICC = SRGB.tobytes()
OPTIONS = {"preset","strength","frequency","edits","plan","color","warp"}


def args():
    parser = Parser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--stage",choices=("analyze","preview","full"),default="full")
    parser.add_argument("--settings",type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--recipe",type=Path)
    source.add_argument("--select",nargs="+")
    parser.add_argument("--preset",choices=tuple(CURVES))
    parser.add_argument("--cache",choices=("off","masks","features"),default="masks")
    parser.add_argument("--gpu",default="RTX 2060")
    return parser.parse_args()


def read(path):
    obj = json.loads(path.read_text(encoding="utf-8-sig"))
    check(isinstance(obj,dict),f"{path.name}: expected JSON object")
    return obj


def overview(pixels):
    image = Image.fromarray(pixels)
    if max(image.size)>1280:
        image.thumbnail((1280,1280),Image.Resampling.LANCZOS)
    return np.asarray(image)


def export_recipe(folder,recipe,settings,landmarks):
    """Use sidecars for compact, relocatable, lossless replay."""
    references = []
    if "semantic_mask" in recipe["skin"]:
        references.append(recipe["skin"])
    references.extend(recipe.get("parts",{}).values())
    for i,part in enumerate(references):
        file = folder/f"mask_{i:02d}.png"
        Image.fromarray(semantic_mask(part)).save(file)
        del part["semantic_mask"]
        part.update(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    landmark_file = None
    if landmarks:
        file = folder/"landmarks.json"
        write_json(file,landmarks)
        landmark_file = hashlib.sha256(file.read_bytes()).hexdigest()
    # Plan is only used to create masks. Replay consumes exact saved masks.
    saved = {k:settings[k] for k in ("preset","strength","frequency")}
    write_json(folder/"recipe.json",dict(studio=1,base=recipe,settings=saved,
               landmark_sha256=landmark_file))


def restore(path):
    import base64
    payload = read(path)
    if "studio" not in payload:
        return payload,{},[]
    check(payload["studio"]==1,"unsupported studio recipe")
    recipe = payload["base"]
    for part in [recipe["skin"],*recipe.get("parts",{}).values()]:
        if "file" not in part:
            continue
        name = part.pop("file")
        check(Path(name).name==name and name.endswith(".png"),"invalid mask filename")
        file = path.parent/name
        check(hashlib.sha256(file.read_bytes()).hexdigest()==part.pop("sha256"),
              "mask checksum mismatch: "+name)
        with Image.open(file) as image:
            check(image.mode=="L" and image.size==(256,256),"invalid mask dimensions")
            part["semantic_mask"] = base64.b64encode(np.packbits(np.asarray(image)>0)).decode("ascii")
    landmarks = []
    if payload.get("landmark_sha256"):
        data = (path.parent/"landmarks.json").read_bytes()
        check(hashlib.sha256(data).hexdigest()==payload["landmark_sha256"],"landmark checksum mismatch")
        landmarks = json.loads(data)
    return recipe,payload["settings"],landmarks


def analysis(opt,pixels,small,recipe,plan,report,folder):
    from inference_cache import InferenceCache
    from parts_gpu import generate
    cache = InferenceCache(ROOT/"cache",recipe["source"]["sha256"],opt.gpu,opt.cache)
    segmentation,images = generate(opt,small,np.asarray(display(small)),recipe,plan,
                                   lambda:pixels,display,cache)
    report["cache"] = cache.stats()
    report["segmentation"] = segmentation
    report["warnings"].extend(segmentation["warnings"])
    landmarks = segmentation.pop("face_landmarks",[])
    # A single compact sheet replaces full image and mask uploads per part.
    cards = [display(small),images["overlay.jpg"]]
    titles = ["source","selection"]
    for name in plan:
        cards.append(images[f"detail_{name}.jpg"])
        titles.append(name)
    layout = Image.new("RGB",(960,510+250*((len(plan)+2)//3)),(235,237,241))
    draw = ImageDraw.Draw(layout)
    for i,card in enumerate(cards):
        if i<2:
            x,y,w,h = 480*i,0,480,510
        else:
            x,y,w,h = 320*((i-2)%3),510+250*((i-2)//3),320,250
        draw.text((x+10,y+5),titles[i].encode("ascii","replace").decode(),fill="#283240")
        tile = ImageOps.contain(card,(w-4,h-25))
        layout.paste(tile,(x+(w-tile.width)//2,y+22))
    layout.save(folder/"analysis.jpg",quality=93,subsampling=0)
    return landmarks


def detail_boxes(pixels,recipe):
    h,w = pixels.shape[:2]
    boxes = []
    for name,part in recipe.get("parts",{}).items():
        a,b,c,d = part["rect"]
        x,y,bw,bh = cv2.boundingRect(semantic_mask(part))
        # Pair the entire selected area with one native pixel sample.
        cx = w*(a+(c-a)*(x+bw*.5)/256)
        cy = h*(b+(d-b)*(y+bh*.5)/256)
        rx = max(1,w*(c-a)*bw*.63/256)
        ry = max(1,h*(d-b)*bh*.63/256)
        context = (max(0,int(cx-rx)),max(0,int(cy-ry)),min(w,int(cx+rx)+1),min(h,int(cy+ry)+1))
        u = a+(c-a)*(x+bw*(.70 if name=="face" else .5))/256
        v = b+(d-b)*(y+bh*(.36 if name=="face" else .5))/256
        left = max(0,min(w-216,round(u*w)-108))
        top = max(0,min(h-252,round(v*h)-126))
        boxes.append((name,dict(context=context,native=(left,top,min(w,left+216),min(h,top+252)))))
    return boxes


def crop(pixels,boxes):
    card = Image.new("RGB",(440,252),(239,241,244))
    x,y,right,bottom = boxes["context"]
    context = Image.fromarray(pixels[y:bottom,x:right])
    context.thumbnail((220,252),Image.Resampling.LANCZOS)
    card.paste(display(np.asarray(context)),((220-context.width)//2,(252-context.height)//2))
    x,y,right,bottom = boxes["native"]
    card.paste(display(pixels[y:bottom,x:right]),(224,0))
    return card


def proof(folder,before,after,after_small,boxes,details):
    proof = Image.new("RGB",(900,636+260*len(boxes)),(239,241,244))
    draw = ImageDraw.Draw(proof)
    for col,im in enumerate((before,display(after_small))):
        left = 5+450*col
        draw.text((left+5,7),["BEFORE","AFTER"][col],fill="#293342")
        fitted = ImageOps.contain(im,(440,600))
        proof.paste(fitted,(left+(440-fitted.width)//2,25+(600-fitted.height)//2))
        for i,(_,rect) in enumerate(boxes):
            detail = details[i] if col==0 else crop(after,rect)
            proof.paste(detail,(left,635+i*260))
    proof.save(folder/"review.png",compress_level=3,icc_profile=ICC)


def full_export(folder,pixels):
    image = Image.fromarray(pixels)
    image.save(folder/"retouched.png",compress_level=3,icc_profile=ICC)
    w,h = image.size
    if image.mode=="RGBA":
        # Render the backdrop in strips, keeping both deliverables native size.
        base = Image.new("RGB",(w,h))
        x = np.linspace(-1,1,w,dtype=np.float32)[None,:]
        for top in range(0,h,256):
            end = min(top+256,h)
            y = (np.arange(top,end,dtype=np.float32)[:,None]*2/max(1,h-1))-1
            glow = np.exp(-1.25*(x-.22)**2-1.65*(y+.27)**2)
            bg = np.stack([201+45*glow-7*y,209+37*glow-6*y,222+25*glow-4*y],axis=-1)
            strip = Image.fromarray(bg.astype(np.uint8))
            part = image.crop((0,top,w,end))
            strip.paste(part,mask=part.getchannel("A"))
            base.paste(strip,(0,top))
    else:
        base = image
    base.save(folder/"portrait.jpg",quality=97,subsampling=0,icc_profile=ICC)
    for name in ("retouched.png","portrait.jpg"):
        with Image.open(folder/name) as saved:
            check(saved.size==(w,h),name+": wrong size")
            if name.endswith(".png"):
                check(saved.mode==image.mode,"PNG mode mismatch")
            saved.verify()


def run(opt,folder,start):
    source,info = metadata(opt.input)
    update = read(opt.settings) if opt.settings else {}
    check(update.keys()<=OPTIONS,"unknown settings: "+str(sorted(update.keys()-OPTIONS)))
    if opt.recipe:
        recipe,saved,landmarks = restore(opt.recipe)
        validate(recipe,source)
        check("plan" not in update,"new plan requires fresh selection, omit --recipe")
    else:
        recipe,saved,landmarks = read(DEFAULT),{},[]
        recipe["source"] = source
    settings = {"preset":"clear","strength":1,**saved,**update}
    if opt.preset:
        settings["preset"] = opt.preset
    check(settings["preset"] in CURVES,"unknown preset")
    number(settings["strength"],0,1,"strength")
    report = dict(source=source,input_info=info,stage=opt.stage,warnings=[],
                  cache={"mode":"replay" if opt.recipe else "unused","computed":[],"hits":[]})
    if info["color"]=="assumed sRGB":
        report["warnings"].append("assumed sRGB")
    pixels = load(opt.input,False)
    small = overview(pixels)
    if not opt.recipe:
        plan = {k:{} for k in opt.select or []}
        if "plan" in settings:
            check(isinstance(settings["plan"],dict),"plan: expected object")
            plan.update(settings["plan"])
        elif not plan:
            plan = {"face":{}}
        if plan:
            check(all(isinstance(v,dict) for v in plan.values()),"invalid plan")
            landmarks = analysis(opt,pixels,small,recipe,plan,report,folder)
            write_json(folder/"plan.json",plan)
    if "edits" in update:
        recipe["edits"] = update["edits"]
    for field in ("color","warp"):
        if field in update:
            check(isinstance(update[field],dict),field+": expected object")
            recipe[field].update(update[field])
    validate(recipe,source)
    if "frequency" not in settings:
        settings["frequency"] = {}
        if not opt.recipe and settings["preset"]!="neutral":
            for name in recipe.get("parts",{}):
                if name=="face":
                    settings["frequency"][name] = {"low":.4,"high":.12}
                elif name in ("left_hand","right_hand"):
                    settings["frequency"][name] = {"low":.25,"high":.06}
    check(isinstance(settings["frequency"],dict),"frequency: expected object")
    report["parts"] = list(recipe.get("parts",{}))
    report["preset"] = settings["preset"]
    report["before"] = stats(small)
    check(report["before"]["pixels"]>0,"image is fully transparent")
    if opt.stage!="analyze":
        boxes = detail_boxes(pixels,recipe)
        report["crops"] = dict(boxes)
        details = [crop(pixels,box) for _,box in boxes]
        before = display(small).copy()
        frequency(pixels,recipe,settings["frequency"],landmarks)
        pixels,_ = process(pixels,recipe,interpolation=cv2.INTER_CUBIC)
        tone(pixels,settings["preset"],settings["strength"])
        check(pixels.shape[:2]==(source["height"],source["width"]),"size changed")
        after_small = overview(pixels)
        report["after"] = stats(after_small)
        check(report["after"]["pixels"]>0,"empty result")
        for key in ("any_channel_black","any_channel_white"):
            if report["after"][key]-report["before"][key]>.01:
                report["warnings"].append(key+" increased >1pp")
        proof(folder,before,pixels,after_small,boxes,details)
        if opt.stage=="full":
            full_export(folder,pixels)
    else:
        check((folder/"analysis.jpg").exists(),"analyze requires new part selections")
    export_recipe(folder,recipe,settings,landmarks)
    finish_report(folder,report,start)
    return dict(ok=True,out=str(opt.out.resolve()),stage=opt.stage,parts=report["parts"],
                seconds=report["seconds"],peak_mib=report["peak_mib"],
                hits=len(report["cache"]["hits"]),runs=len(report["cache"]["computed"]),
                warnings=report["warnings"])


def main(opt):
    start = time.perf_counter()
    check(not opt.out.exists(),"output already exists")
    opt.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=opt.out.parent) as scratch:
        folder = Path(scratch)/"result"
        folder.mkdir()
        summary = run(opt,folder,start)
        folder.rename(opt.out)
    return summary


if __name__=="__main__":
    try:
        print(json.dumps(main(args())))
    except Exception as error:
        print(json.dumps(dict(ok=False,error=str(error),type=type(error).__name__)))
        sys.exit(1)

