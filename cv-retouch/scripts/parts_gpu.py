"""GPU landmark localization and prompted SAM masks for single-person portraits."""
import hashlib
import math
from pathlib import Path
from types import SimpleNamespace

from retouch_core import check, cv2, np, mask, point, polygons, number
from segment_gpu import run_gpu, predict
from sam_gpu import predict_mask
from inference_cache import cached, pixel_key

POSE = Path(__file__).resolve().parents[1]/"models"/"pose.onnx"
POSE_SHA = "0dd72a9932d5f6eb539d02b3f5825e2ac5c15aeada5c0ff2dd9d5b34ab4103e8"
FINGERS = ("thumb","index","middle","ring","little")
FINGER_START = {f"{side}_{finger}":base+4*i for side,base in (("left",92),("right",113))
                for i,finger in enumerate(FINGERS)}
PALETTE = [(50,218,158),(255,151,59),(118,139,255),(245,86,149),(239,211,58)]


def locate(rgb, alpha, gpu):
    """Invert the top-down letterbox transform at SimCC bin centres."""
    with POSE.open("rb") as stream:
        check(hashlib.file_digest(stream,"sha256").hexdigest()==POSE_SHA,"pose.onnx: checksum mismatch")
    h,w = rgb.shape[:2]
    x,y,bw,bh = (0,0,w,h) if alpha is None else cv2.boundingRect(alpha)
    check(bw*bh>0,"empty input")
    scale = min(192/bw,256/bh)/1.12
    offset = np.array([96,128])-scale*np.array([x+bw/2,y+bh/2])
    matrix = np.column_stack((np.eye(2)*scale,offset))
    image = cv2.warpAffine(rgb,matrix,(192,256),borderValue=(128,128,128)).astype(np.float32)
    image -= np.array([123.675,116.28,103.53],np.float32)
    image /= np.array([58.395,57.12,57.375],np.float32)
    (xs,ys),report = run_gpu(str(POSE),{"input":image.transpose(2,0,1)[None]},gpu,{})
    xy = np.column_stack((xs[0].argmax(1),ys[0].argmax(1)))
    scores = np.minimum(xs[0].max(1),ys[0].max(1))
    report["model"] = "RTMPose-s WholeBody 133"
    return (xy/2-offset)/scale, scores, report

def angle_of(axis):
    # Width runs across the long axis, measured clockwise in screen coordinates.
    return float((math.degrees(math.atan2(axis[1],axis[0])))%180-90)


def automatic(name, xy, scores):
    if name in ("left_hand","right_hand"):
        start = 91 if name=="left_hand" else 112
        joints = xy[start:start+21]
        wrist = joints[0]
        palm = joints[[5,9,13,17]].mean(0)
        margin = max(4,.22*np.linalg.norm(joints[-1]-wrist))
        box = [*(joints.min(0)-margin),*(joints.max(0)+margin)]
        return box,[(wrist+palm)/2,palm],angle_of(palm-wrist),scores[start:start+21].mean()
    if name=="face":
        jaw = xy[23:40]
        span = np.linalg.norm(jaw[0]-jaw[-1])
        lo,hi = jaw.min(0),jaw.max(0)
        box = [lo[0]-.05*span,lo[1]-.46*span,hi[0]+.05*span,hi[1]+.04*span]
        return box, [xy[0]], angle_of(jaw[8]-(jaw[0]+jaw[-1])/2), scores[0]
    if name=="waist":
        shoulders = xy[5:7].mean(0)
        hips = xy[11:13].mean(0)
        axis = hips-shoulders
        center = shoulders+.65*axis
        half = np.array([.58*np.linalg.norm(xy[11]-xy[12]),.135*np.linalg.norm(axis)])
        return [*(center-half),*(center+half)], [], angle_of(axis),scores[[5,6,11,12]].mean()
    check(name in FINGER_START, f"{name}: supply a normalized box for custom parts")
    start = FINGER_START[name]
    joints = xy[start:start+4]
    direction = joints[-1]-joints[0]
    margin = max(4,.20*np.linalg.norm(direction))
    extended = np.vstack([joints,joints[-1]+.32*direction])
    box = [*(extended.min(0)-margin),*(extended.max(0)+margin)]
    return box, list(joints[1:3]), angle_of(direction),scores[start:start+4].mean()


def selection_spec(name, plan, pose, scale):
    import re
    check(re.fullmatch(r"[\w-]{1,60}",name), "invalid part name")
    allowed = {"box","points","negative","angle","candidate","include","exclude","method"}
    check(isinstance(plan,dict) and plan.keys()<=allowed, f"{name}: invalid plan fields")
    spec = dict(plan)
    if "box" not in spec:
        box,points,angle,score = automatic(name,*pose)
        check(score>=.20, f"{name}: unreliable landmarks, supply box and points")
        spec["confidence"] = round(float(score),3)
        spec["box"] = np.clip(np.array(box)/np.tile(scale,2),0,1).tolist()
        spec.setdefault("points",[np.clip(p/scale,0,1).tolist() for p in points])
        spec.setdefault("angle",round(angle,2))
        if name=="waist":
            joints,confidence = pose
            span = np.linalg.norm(joints[5]-joints[6])
            for elbow,wrist in ((7,9),(8,10)):
                if min(confidence[elbow],confidence[wrist])<.24:
                    continue
                arm = joints[wrist]-joints[elbow]
                unit = arm/max(1,np.linalg.norm(arm))
                normal = np.array([-unit[1],unit[0]])
                near,far = joints[elbow],joints[wrist]+.30*arm
                strip = [near-.25*span*normal,near+.25*span*normal,
                         far+.18*span*normal,far-.18*span*normal]
                spec.setdefault("arm_exclusions",[]).append((np.array(strip)/scale).tolist())
    box = spec["box"]
    check(isinstance(box,list) and len(box)==4, f"{name}.box: expected four coordinates")
    point(box[:2],name+".box")
    point(box[2:],name+".box")
    check(box[0]<box[2] and box[1]<box[3],f"{name}: empty box")
    for key in ("points","negative"):
        for p in spec.get(key,[]):
            point(p,name+"."+key)
    for key in ("include","exclude"):
        polygons(spec.get(key,[]),name+"."+key)
    number(spec.get("angle",0),-180,180,name+".angle")
    spec.setdefault("method","torso" if name=="waist" else "sam")
    check(spec["method"] in ("sam","torso"), f"{name}: invalid method")
    if "candidate" in spec:
        check(type(spec["candidate"]) is int and 0<=spec["candidate"]<=2,name+".candidate")
    if spec["method"]=="torso":
        check(not (spec.get("points") or spec.get("negative") or "candidate" in spec),
              "torso accepts box and polygons only, use method sam for points")
    return spec


def crop_bounds(box, scale):
    lo,hi = np.asarray(box).reshape(2,2)*scale
    margin = .45*max(hi-lo)
    start = np.maximum(np.floor(lo-margin),0).astype(int)
    end = np.minimum(np.ceil(hi+margin),scale).astype(int)
    check(min(end-start)>=4, "part crop too small")
    return start,end


def local_selection(spec, patch, bounds, torso, gpu, cache=None):
    start,end = bounds
    size = end-start
    def relative(points):
        return (np.asarray(points)-start)/size

    corner = relative(np.reshape(spec["box"],(2,2))).flatten()
    if spec["method"]=="sam":
        def prompts(key):
            pts = spec.get(key,[])
            return relative(pts).tolist() if pts else []
        opt = SimpleNamespace(point=prompts("points"),negative=prompts("negative"),
                              box=corner.tolist(),gpu=gpu,candidate=spec.get("candidate"))
        logits,report = predict_mask(opt,patch,cache)
        selected = (logits>0).astype(np.uint8)*255
    else:
        # Waist is an anatomical band, often crossing several garments.
        rows,cols = np.mgrid[:256,:256].astype(np.float32)
        labels = cv2.remap(torso,(start[0]+cols*float(size[0])/255).astype(np.float32)*255,
                           (start[1]+rows*float(size[1])/255).astype(np.float32)*255,
                           cv2.INTER_NEAREST)
        selected = np.isin(labels,[4,5]).astype(np.uint8)*255
        # Keep exposed midriffs, but exclude arms when they cross clothing.
        if np.mean(selected[80:175,80:175])<20:
            selected[labels==2] = 255
        report = {"model":"MediaPipe torso band"}
    x0,y0,x1,y1 = np.rint(corner*255).astype(int)
    limit = np.zeros_like(selected)
    limit[y0:y1+1,x0:x1+1] = 255
    selected &= limit
    for key in ("include","exclude","arm_exclusions"):
        if spec.get(key):
            regions = [relative(poly).tolist() for poly in spec[key]]
            stencil = mask(selected.shape,regions)
            selected &= stencil if key=="include" else 255-stencil
    if spec.get("arm_exclusions") and selected.any():
        # A crossing forearm can leave a disconnected sleeve outside the torso.
        _,components,stats,_ = cv2.connectedComponentsWithStats(selected)
        primary = 1+int(stats[1:,cv2.CC_STAT_AREA].argmax())
        selected[components!=primary] = 0
    return selected,report


def check_finger(selected, bounds, scale, spec):
    """Flag broad masks and missed prompt points for a closer visual review."""
    start,end = bounds
    coords = np.argwhere(selected)[:,::-1]*(end-start)*scale/255
    minor,major = np.linalg.eigvalsh(np.cov(coords.T))
    if minor > .4**2*major:
        return "broad finger mask, check adjacent fingers and refine with include"
    for key,expected in (("points",True),("negative",False)):
        for p in spec.get(key,[]):
            x,y = np.rint((p-start)/(end-start)*255).astype(int)
            if bool(selected[y,x])!=expected:
                return f"finger mask disagrees with {key}, check detail and refine"
    return None


def generate(opt,pixels,rgb,recipe,plan,full_loader,render_rgb,cache=None):
    import base64
    from PIL import Image

    h,w = rgb.shape[:2]
    scale = np.array([w-1,h-1])
    alpha = pixels[:,:,3] if pixels.shape[2]==4 else None
    report = {"regions":{},"warnings":[]}
    pose = None
    frame = [pixels.shape,pixel_key(pixels)] if cache is not None else None
    if any("box" not in item for item in plan.values()):
        xy,scores,report["pose"] = cached(cache,"pose",frame,lambda:locate(rgb,alpha,opt.gpu))
        pose = xy,scores
        if "face" in plan and "box" not in plan["face"]:
            report["face_landmarks"] = np.clip(xy[23:91]/scale,0,1).round(6).tolist()
    specs = {name:selection_spec(name,item,pose,scale) for name,item in plan.items()}
    torso = None
    if any(spec["method"]=="torso" for spec in specs.values()):
        torso,report["human_parsing"] = cached(cache,"human",frame,lambda:predict(rgb,opt.gpu))
    full = None
    overlay = rgb.copy()
    recipe["parts"] = {}
    recipe["edits"] = {}
    images = {}
    for i,(name,spec) in enumerate(specs.items()):
        box = spec["box"]
        high = spec["method"]=="sam" and max(box[2]-box[0],box[3]-box[1])<.25
        if high and full is None:
            full = full_loader()
        source = full if high else pixels
        extent = np.array([source.shape[1]-1,source.shape[0]-1])
        a,b = crop_bounds(box,extent)
        bounds = a/extent,b/extent
        patch = source[a[1]:b[1]+1,a[0]:b[0]+1]
        photo = np.asarray(render_rgb(patch))
        selected,run = local_selection(spec,photo,bounds,torso,opt.gpu,cache)
        if patch.shape[2]==4:
            selected[cv2.resize(patch[:,:,3],(256,256),interpolation=cv2.INTER_AREA)==0] = 0
        count = int(np.count_nonzero(selected))
        check(count>=8,f"{name}: empty selection, refine box or candidate")
        if name in FINGER_START:
            issue = check_finger(selected,bounds,scale,spec)
            if issue:
                report["warnings"].append(f"{name}: {issue}")
        rect = np.concatenate(bounds).tolist()
        packed = base64.b64encode(np.packbits(selected>0)).decode("ascii")
        recipe["parts"][name] = dict(rect=rect,semantic_mask=packed,angle=spec.get("angle",0))
        recipe["edits"][name] = {}
        report["regions"][name] = dict(prompt=spec,selected_pixels=count,
                                       crop=rect,high_resolution=high,inference=run)
        color = np.array(PALETTE[i%len(PALETTE)])
        review = Image.fromarray(photo)
        review.thumbnail((650,650))
        detail = np.array(review)
        hit = cv2.resize(selected,review.size)>127
        detail[hit] = detail[hit]*.55+color*.45
        images[f"detail_{name}.jpg"] = Image.fromarray(detail)
        lo,hi = np.rint(np.array(bounds)*scale).astype(int)
        canvas = np.zeros((h,w),np.uint8)
        canvas[lo[1]:hi[1]+1,lo[0]:hi[0]+1] = cv2.resize(selected,tuple(hi-lo+1))
        hit = canvas>127
        overlay[hit] = overlay[hit]*.5+color*.5
        images[f"mask_{name}.png"] = Image.fromarray(canvas)
    images["overlay.jpg"] = Image.fromarray(overlay)
    return report,images
