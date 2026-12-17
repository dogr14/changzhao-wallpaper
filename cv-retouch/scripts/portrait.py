"""Native-scale frequency separation and reusable photographic tone curves."""
from retouch_core import cv2, np, check, number, tiles
from part_edits import Part, crop_stencil

KNOTS = [0,8,20,38,64,92,128,160,188,212,230,245,255]
CURVES = {
    "clear": [
        [3,8,18,36,65,97,136,169,197,218,234,246,254],
        [5,10,21,40,70,102,141,174,201,223,237,248,255],
        [10,15,27,47,77,109,148,180,206,226,240,250,255]],
    "warm": [
        [4,10,23,42,71,102,140,172,199,221,237,248,255],
        [3,8,20,39,66,98,135,168,196,218,235,247,254],
        [5,10,21,38,63,93,128,161,188,212,231,244,252]],
    "neutral": [KNOTS]*3,
}


def face_exclusions(landmarks, shape, offset, extent):
    """Exclude brows, eyes, lips and nostrils from the frequency pass."""
    points = np.rint(np.asarray(landmarks)*extent-offset).astype(np.int32)
    exclusion = np.zeros(shape,np.uint8)
    for start,end in [(17,22),(22,27),(31,36),(36,42),(42,48),(48,60)]:
        hull = cv2.convexHull(points[start:end])
        cv2.fillConvexPoly(exclusion,hull,255)
    radius = max(2,round(np.linalg.norm(points[0]-points[16])*.026))
    distance = cv2.distanceTransform(255-exclusion,cv2.DIST_L2,5)
    return np.clip((distance-radius*.5)/radius,0,1)


def frequency(image, recipe, settings, landmarks):
    """Adjust low-frequency unevenness and high-frequency amplitude independently."""
    shape = image.shape[:2]
    extent = np.array(shape[::-1])-1
    for name,values in settings.items():
        check(name in recipe.get("parts",{}),f"frequency: missing part {name}")
        check(isinstance(values,dict) and values.keys()<={"low","high"},f"{name}: expected low/high")
        low,high = values.get("low",0),values.get("high",0)
        number(low,0,1,name+".low")
        number(high,0,1,name+".high")
        edit = recipe["edits"].get(name,{})
        if not edit.get("enabled",True) or not (low or high):
            continue
        part = Part(shape,recipe["parts"][name],edit)
        left,top = part.lo
        right,bottom = part.hi
        patch = image[top:bottom,left:right]
        amount = part.mask.astype(np.float32)/255
        if name=="face" and landmarks:
            amount *= face_exclusions(landmarks,amount.shape,part.lo,extent)
        if recipe["warp"]["protect"]:
            fixed = crop_stencil(amount.shape,recipe["warp"]["protect"],part.lo,extent)
            amount[fixed!=0] = 0
        scale = float(np.clip(min(shape)/5504,.3,1.5))
        sigma = 2.1*scale
        # Read all tiles from a stable source and include Gaussian support.
        original = patch[:,:,:3].copy()
        h,w = patch.shape[:2]
        halo = int(np.ceil(4*(sigma+23*scale)))+2
        if patch.shape[2]==4:
            coverage = cv2.distanceTransform((patch[:,:,3]==255).astype(np.uint8),cv2.DIST_L2,5)
            amount *= np.minimum(1,coverage/(scale*28))
        for outer,inner,target,_,_ in tiles((0,0,w,h),w,h,halo):
            if not amount[target].any():
                continue
            rgb = original[outer].astype(np.float32)
            base = cv2.GaussianBlur(rgb,(0,0),sigma)
            mid = cv2.GaussianBlur(base,(0,0),9.5*scale)
            wide = cv2.GaussianBlur(base,(0,0),23*scale)
            delta = (mid-base)+.35*(wide-mid)
            change = low*delta-high*(rgb-base)
            edges = np.max(np.abs(mid-base),axis=2)
            blend = amount[target]/(1+(edges[inner]/10)**2)
            result = rgb[inner]+blend[:,:,None]*change[inner]
            patch[target][:,:,:3] = np.clip(np.rint(result),0,255).astype(np.uint8)


def tone(image, preset, strength):
    if preset=="neutral" or strength==0:
        return
    curves = [np.interp(np.arange(256),KNOTS,c).astype(np.float32) for c in CURVES[preset]]
    for row in range(0,len(image),256):
        block = image[row:row+256]
        rgb = block[:,:,:3]
        toned = np.stack([curves[i][rgb[:,:,i]] for i in range(3)],axis=-1)
        if preset=="clear":
            red,green,blue = np.moveaxis(rgb.astype(np.float32),2,0)
            warm = np.clip((red-green-3)/25,0,1)*np.clip((green-55)/70,0,1)
            fabric = np.clip((red-green-55)/65,0,1)
            toned[:,:,0] += warm*3.1+fabric*4
            toned[:,:,1] -= fabric*3
            toned[:,:,2] -= warm*2.4+fabric*6
            chroma = np.maximum(np.maximum(red,green),blue)-np.minimum(np.minimum(red,green),blue)
            silver = np.clip((green-130)/70,0,1)*np.clip((34-chroma)/27,0,1)
            toned[:,:,0] -= silver*3
            toned[:,:,2] += silver*2
        if strength!=1:
            toned = rgb + strength*(toned-rgb)
        result = np.clip(np.rint(toned),0,255).astype(np.uint8)
        if block.shape[2]==4:
            np.copyto(rgb,result,where=block[:,:,3:]!=0)
        else:
            rgb[:] = result

