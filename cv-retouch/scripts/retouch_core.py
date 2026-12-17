"""CPU-only RGB processing. All rectangles use exclusive right/bottom bounds."""
import base64
import math
import os

for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[name] = "1"

import cv2
import numpy as np

cv2.setNumThreads(2)
cv2.ocl.setUseOpenCL(False)
TILE = 512


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, keys, path):
    check(isinstance(obj, dict), f"{path}: expected object")
    diff = set(keys) ^ obj.keys()
    check(not diff, f"{path}: missing or unknown fields {sorted(diff)}")


def number(value, low, high, path):
    check(type(value) in (int, float) and low <= value <= high,
          f"{path}: expected {low}..{high}")


def point(p, path):
    check(isinstance(p, list) and len(p) == 2, f"{path}: expected [x,y]")
    for n in p:
        number(n, 0, 1, path)


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])


def intersect(a, b, c, d):
    for k in (0, 1):
        if max(a[k], b[k]) < min(c[k], d[k]) or max(c[k], d[k]) < min(a[k], b[k]):
            return False
    return cross(a,b,c)*cross(a,b,d) <= 0 and cross(c,d,a)*cross(c,d,b) <= 0


def polygons(items, path):
    check(isinstance(items, list), f"{path}: expected array")
    for i, polygon in enumerate(items):
        label = f"{path}[{i}]"
        check(isinstance(polygon, list) and len(polygon) >= 3, label + ": need 3 points")
        for p in polygon:
            point(p, label)
        check(len(set(map(tuple, polygon))) == len(polygon), label + ": repeated vertex")
        edges = list(zip(polygon, polygon[1:] + polygon[:1]))
        check(abs(sum(cross((0,0), a,b) for a,b in edges)) > 1e-12, label + ": zero area")
        for j, (a,b) in enumerate(edges):
            for k in range(j+2, len(edges)):
                if j or k != len(edges)-1:
                    check(not intersect(a,b,*edges[k]), label + ": self-intersection")


def validate(r, source):
    keys = ["version","source","color","warp","skin"]
    if "parts" in r:
        keys.extend(("parts","edits"))
    fields(r, keys, "recipe")
    number(r["version"], 1, 1, "version")
    fields(r["source"], source, "source")
    for key, expected in source.items():
        check(r["source"][key] == expected, f"source.{key}: input mismatch")
    fields(r["color"], "ev warmth tint contrast highlights shadows saturation".split(), "color")
    for k,v in r["color"].items():
        limit = 3 if k == "ev" else 100
        number(v, -limit, limit, "color."+k)
    skin, warp = r["skin"], r["warp"]
    fields(warp, ("moves","protect"), "warp")
    keys = "include exclude strength texture radius feather".split()
    if isinstance(skin,dict) and "semantic_mask" in skin:
        keys.append("semantic_mask")
        semantic_mask(skin)
    fields(skin, keys, "skin")
    for k in ("include","exclude"):
        polygons(skin[k], "skin."+k)
    polygons(warp["protect"], "warp.protect")
    if "parts" in r:
        from part_edits import validate_parts
        validate_parts(r,source)
    for k in ("strength","texture","radius","feather"):
        number(skin[k], 0, 1, "skin."+k)
    check(skin["radius"] > 0, "skin.radius must be positive")
    validate_moves(warp["moves"],source,"warp.moves")


def validate_moves(moves, source, label):
    check(isinstance(moves, list), label+": expected array")
    w,h = source["width"],source["height"]
    for i,m in enumerate(moves):
        path = f"{label}[{i}]"
        fields(m, ("start","end","radius"), path)
        for k in ("start","end"):
            point(m[k], path+"."+k)
        number(m["radius"], 1/min(w,h), 1, path+".radius")
        distance = math.hypot(*((a-b)*size for a,b,size in zip(m["start"],m["end"],(w-1,h-1))))
        limit = .15*m["radius"]*min(w,h)
        check(distance <= limit + 1e-7, f"{path}: displacement {distance:.2f}px > {limit:.2f}px")


def grade(rgb, cfg):
    if not any(cfg.values()):
        return
    t, g = cfg["warmth"]*.002, cfg["tint"]*.002
    gains = np.array([1+t+g/2, 1-g, 1-t+g/2], np.float32) * (2.0**float(cfg["ev"]))
    for row in range(0, len(rgb), TILE):
        block = rgb[row:row+TILE,:,:3]
        c = block.astype(np.float32) / 255
        c = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
        c *= gains
        y = (c[:,:,0]*.2126 + c[:,:,1]*.7152 + c[:,:,2]*.0722)[:,:,None]
        v = np.clip(y, 0, 1)
        # Tonal adjustments taper towards black and white.
        scale = 1 + .008*(cfg["shadows"]*(1-v)**4 + cfg["highlights"]*4*v*(1-v))
        c = (y + (c-y)*(1+cfg["saturation"]*.01))*scale
        c = (c-.18)*(1+cfg["contrast"]*.008)+.18
        np.clip(c, 0, 1, out=c)
        c = np.where(c <= .0031308, 12.92*c, 1.055*c**(1/2.4)-.055)
        block[:] = np.rint(c*255).astype(np.uint8)


def mask(shape, polygons, value=255, out=None):
    h,w = shape
    out = np.zeros(shape, np.uint8) if out is None else out
    for poly in polygons:
        vertices = np.rint(np.array(poly)*[w-1,h-1]).astype(np.int32)
        cv2.fillPoly(out, [vertices], value)
    return out


def tiles(box, w, h, pad):
    left,top,right,bottom = box
    for y in range(top,bottom,TILE):
        for x in range(left,right,TILE):
            a,b = max(0,x-pad), max(0,y-pad)
            c,d = min(right,x+TILE), min(bottom,y+TILE)
            outer = np.s_[b:min(h,d+pad), a:min(w,c+pad)]
            yield outer, np.s_[y-b:d-b,x-a:c-a], np.s_[y:d,x:c], a,b


def sample(src, x, y, interpolation=cv2.INTER_LINEAR):
    if src.ndim != 3 or src.shape[2] != 4:
        return cv2.remap(src,x,y,interpolation,borderMode=cv2.BORDER_REPLICATE)
    # Interpolate premultiplied RGBA with the entire kernel footprint.
    pad = int(interpolation==cv2.INTER_CUBIC)
    left,top = max(0,int(x.min())-pad),max(0,int(y.min())-pad)
    patch = src[top:int(y.max())+2+pad,left:int(x.max())+2+pad].astype(np.float32)
    patch[:,:,:3] *= patch[:,:,3:]
    out = cv2.remap(patch,x-left,y-top,interpolation,borderMode=cv2.BORDER_REPLICATE)
    np.divide(out[:,:,:3],out[:,:,3:],where=out[:,:,3:]>0,out=out[:,:,:3])
    result = np.clip(np.rint(out),0,255).astype(np.uint8)
    blank = result[:,:,3]==0
    if blank.any():
        result[blank,:3] = src[np.rint(y[blank]).astype(int),np.rint(x[blank]).astype(int),:3]
    return result


def warp_image(rgb, skinmask, locked, moves, debug, parts=(), interpolation=cv2.INTER_LINEAR):
    h,w = rgb.shape[:2]
    if not moves and not parts:
        return rgb,skinmask,debug
    check(max(h,w)<32767, "warp: OpenCV remap requires dimensions <32767")
    operations = []
    for m in moves:
        end = np.array(m["end"])*[w-1,h-1]
        delta = end-np.array(m["start"])*[w-1,h-1]
        operations.append((*end,*delta,m["radius"]*min(w,h)))
    # Every output tile samples the same immutable source, including at seams.
    deform = bool(moves) or any(part.warp for part in parts)
    dst = rgb.copy() if deform else rgb
    sm = skinmask.copy() if deform and skinmask is not None else skinmask
    grid = debug.copy() if deform and debug is not None else debug
    feather = max(2,round(min(w,h)*.005))
    for outer,inner,target,a,b in tiles((0,0,w,h),w,h,feather+2):
        height,width = rgb[outer].shape[:2]
        nearby = any(part.overlaps(a,b,width,height) for part in parts)
        if not nearby and not any(a-r <= x < a+width+r and b-r <= y < b+height+r
                   for x,y,_,_,r in operations):
            continue
        yy,xx = np.indices((height,width),dtype=np.float32)
        xx += a
        yy += b
        weight = 1
        if locked is not None and locked[outer].any():
            weight = np.minimum(cv2.distanceTransform(255-locked[outer],cv2.DIST_L2,5)/feather,1)
        for x,y,dx,dy,r in reversed(operations):
            q = np.maximum(0,1-((xx-float(x))**2+(yy-float(y))**2)/float(r*r))**2
            xx -= q*float(dx)*weight
            yy -= q*float(dy)*weight
        for part in reversed(parts):
            if part.warp:
                part.displace(xx,yy,weight)
        check(xx[inner].min()>=0 and yy[inner].min()>=0 and
              xx[inner].max()<=w-1 and yy[inner].max()<=h-1, "warp.moves: out of bounds")
        xy,xx1 = np.gradient(xx)
        yy1,yx = np.gradient(yy)
        check(((xx1*yy1-xy*yx)[inner] > 0).all(), "warp.moves: mapping folds near protected edge")
        if deform:
            for src,result in ((rgb,dst),(skinmask,sm),(debug,grid)):
                if src is not None:
                    method = interpolation if src is rgb else cv2.INTER_LINEAR
                    result[target] = sample(src,xx[inner],yy[inner],method)
        for part in parts:
            part.apply_color(dst[target],xx[inner],yy[inner],
                             None if locked is None else locked[target],
                             None if grid is None else grid[target])
    return dst,sm,grid


def smooth(rgb, selection, cfg):
    h,w = selection.shape
    x,y,bw,bh = cv2.boundingRect(selection)
    if not bw:
        return
    radius = min(15,max(1,round(min(w,h)*cfg["radius"])))
    feather = min(128,round(min(w,h)*cfg["feather"]))
    # Read a stable luminance plane even when tiles are written in place.
    luma = cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    for outer,inner,target,_,_ in tiles((x,y,x+bw,y+bh),w,h,max(feather,radius,3)+2):
        if not selection[target].any():
            continue
        L = luma[outer].astype(np.float32)
        alpha = selection[outer].astype(np.float32)/255
        if feather:
            distance = cv2.distanceTransform(selection[outer],cv2.DIST_L2,5)
            alpha *= np.minimum(distance/feather,1)
        base = cv2.bilateralFilter(L,2*radius+1,16,max(1,radius*.65))
        high = L-cv2.GaussianBlur(L,(5,5),.85)
        diff = base-L + cfg["texture"]*high
        edges = cv2.magnitude(cv2.Sobel(L,-1,1,0),cv2.Sobel(L,-1,0,1))
        change = diff*alpha*cfg["strength"]/(1+(edges/65)**2)
        block = rgb[target][:,:,:3]
        if rgb.shape[2] == 4:
            # Avoid drawing luminance from invisible neighbouring pixels.
            opaque = cv2.erode(rgb[outer][:,:,3],np.ones((2*radius+5,)*2,np.uint8))
            change[opaque<255] = 0
        result = block.astype(np.float32)+change[inner][:,:,None]
        block[:] = np.clip(np.rint(result),0,255).astype(np.uint8)


def semantic_mask(skin):
    raw = base64.b64decode(skin["semantic_mask"],validate=True)
    check(len(raw)==8192,"skin.semantic_mask: expected 256x256 packed bits")
    return np.unpackbits(np.frombuffer(raw,dtype=np.uint8)).reshape(256,256)*255


def process(rgb, recipe, debug=False, region=None, interpolation=cv2.INTER_LINEAR):
    shape = rgb.shape[:2]
    skin,warp = recipe["skin"],recipe["warp"]
    locked = mask(shape,warp["protect"]) if warp["protect"] else None
    selection = None
    if (skin["strength"] or debug) and (skin["include"] or "semantic_mask" in skin):
        if "semantic_mask" in skin:
            selection = cv2.resize(semantic_mask(skin),shape[::-1],interpolation=cv2.INTER_NEAREST)
            if skin["include"]:
                selection &= mask(shape,skin["include"])
        else:
            selection = mask(shape,skin["include"])
        mask(shape,skin["exclude"],0,selection)
    grid = None
    if debug:
        grid = rgb[:,:,:3].copy()
        step = max(8,min(shape)//30)
        grid[::step,:] = (30,210,240)
        grid[:,::step] = (30,210,240)
    parts = []
    if "parts" in recipe:
        from part_edits import active_parts
        parts = active_parts(recipe,shape,debug)
    rgb,selection,grid = warp_image(rgb,selection,locked,warp["moves"],grid,parts,interpolation)
    if selection is not None:
        if locked is not None:
            selection[locked!=0] = 0
        if region is not None:
            # Include a halo larger than the maximum feather and filter support.
            y,x = region
            selection[:max(0,y.start-160)] = 0
            selection[y.stop+160:] = 0
            selection[:,:max(0,x.start-160)] = 0
            selection[:,x.stop+160:] = 0
        if skin["strength"]:
            smooth(rgb,selection,skin)
    grade(rgb if region is None else rgb[region],recipe["color"])
    if debug:
        if selection is not None:
            grid[:,:,1] = np.maximum(grid[:,:,1],selection)
        if locked is not None:
            grid[:,:,0] = np.maximum(grid[:,:,0],locked)
    return rgb,grid
