"""Local SAM matte refinement and inverse camera reprojection to the existing UV space. No diffusion inference."""
from pathlib import Path
import json,hashlib
import numpy as np
import cv2 as cv
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/shot03_hand_v05'
diff=root/'03_diffusion/shot03_hand_v05'
src=root/'02_processed/shot03_gallery/portrait.png'
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def read(path):
    return cv.cvtColor(cv.imread(str(path)),cv.COLOR_BGR2RGB)
def mask(name):
    return cv.imread(str(work/name/'mask.png'),0)
def save(name,x):
    cv.imwrite(str(work/(name+'.png')),np.uint8(np.clip(x+.5,0,255)))
def blur(a,sigma):
    return cv.GaussianBlur(a,(0,0),sigma)
gen=read(diff/'repair.png')
h,w=gen.shape[:2]
assert (h,w)==(1122,1402)
sam=mask('sam_repair')
# The old fuzzy outline is not a constraint. Follow the new thumb, knuckles and relaxed little finger.
matte=cv.resize(sam,(w,h),interpolation=cv.INTER_CUBIC)
guide=np.array([[1098,200],[1072,224],[1044,242],[999,270],[950,302],[878,350],[825,388],
 [794,408],[767,424],[748,432],[734,435],[700,435],[663,431],[612,429],[570,434],[569,402],
 [558,409],[548,417],[542,426],[540,438],[513,446],[489,455],[475,463],[460,477],[454,486],
 [451,498],[452,510],[455,523],[459,532],[452,538],[446,547],[444,557],[445,568],[450,580],[458,589],
 [468,595],[461,602],[458,612],[459,621],[462,632],[471,642],[483,650],[480,657],[479,666],
 [482,677],[489,686],[499,692],[510,695],[526,696],[555,690],[600,686],[633,680],[657,674],
 [685,661],[715,644],[755,619],[787,599],[814,586],[850,571],[888,559],[936,546],[979,533],
 [1018,520],[1066,501],[1108,482],[1160,460],[1230,449],[1210,130]],np.int32)
fine=cv.fillPoly(np.zeros((h,w),np.uint8),[guide],255,lineType=cv.LINE_AA)
# Refine the subpixel edge of the low resolution SAM seed. Discard the uncertain far end at the elbow.
near=cv.dilate(matte,np.ones((35,35),np.uint8))
inside=cv.erode(matte,np.ones((35,35),np.uint8))
shape=np.maximum(inside,np.minimum(fine,near))
shape[:,1030:]=fine[:,1030:]
alpha=blur(shape.astype(np.float32)/255,2.05)
# Remove samples of the red balustrade by extending interior RGB underneath the antialiasing.
valid=cv.erode((alpha>.52).astype(np.uint8),cv.getStructuringElement(cv.MORPH_ELLIPSE,(11,11)))
distance,indices=cv.distanceTransformWithLabels(1-valid,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
lut=np.zeros((int(indices.max())+1,3),np.float32)
lut[indices[valid>0]]=gen[valid>0]
clean=lut[indices]
clean=blur(clean,2.45)
save('refined_selection',alpha*255)
cv.imwrite(str(work/'hand_cutout.png'),np.dstack((np.uint8(clean[...,::-1]+.5),np.uint8(255*alpha+.5))))
# Reproject the local 4K image into the 8256 x 5504 plate. Coordinates are texture pixel centers.
X0,Y0,X1,Y1=1800,2960,3100,4280
yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32)+.5
x,y=xx*(1800/8256),yy*(1200/5504)
grid=np.load(work/'camera.npy')
i=(x-389)*(160/963)
j=(1-y/1200)*198
ix=i.astype(np.int32);jy=j.astype(np.int32)
fx=(i-ix).astype(np.float32);fy=(j-jy).astype(np.float32)
grid[:,:,:2]*=grid[:,:,2:3]
q=(grid[jy,ix]*(1-fx[:,:,None])+grid[jy,ix+1]*fx[:,:,None])*(1-fy[:,:,None])+(grid[jy+1,ix]*(1-fx[:,:,None])+grid[jy+1,ix+1]*fx[:,:,None])*fy[:,:,None]
sx,sy=q[:,:,0]/q[:,:,2],q[:,:,1]/q[:,:,2]
# A small expansion across the knuckles, then a continuous wrist-to-elbow taper. Column data
# are the y centres and vertical spans of the new arm and of the target projected silhouette.
anchor=np.float32([[180,321,160,321,178],[320,321,160,321,178],[360,321,160,321,178],
 [403,309,124,308,138],[425,300,104,296,116],[450,286,103,278,100],
 [480,269,112,260,102],[508,254,121,242,108],[530,245,128,228,115],
 [550,236,133,217,121],[570,227,140,206,123],[590,218,145,195,123],
 [612,207,149,184,124],[640,185,172,174,155],[800,180,174,170,174]])
def curve(k):
    row=np.interp(np.arange(800),anchor[:,0],anchor[:,k]).astype(np.float32)
    return np.interp(sx,np.arange(800),blur(row[None,:],8)[0]).astype(np.float32)
source_y,source_h,final_y,final_h=map(curve,range(1,5))
gy=source_y+(sy-final_y)*(source_h/final_h)
mx=sx*(w/800)-.5;my=gy*(h/640)-.5
def warp(a):
    return cv.remap(a,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT)
skin=warp(clean)
a=warp(alpha)
# Preserve the perspective taper all the way to the foreground elbow.
arm=smooth((sx-410)/56)
ac=smooth((.5*final_h-abs(sy-final_y))/(6+6*smooth((sx-435)/130))+.5)
a=a*(1-arm)+ac*arm
# Broad light across the back of the hand, receding into the warmer shadow of the near arm.
gain=np.array([.77,.815,.855],np.float32)
handgain=np.array([.86,.914,.955],np.float32)
ratio=handgain+(gain-handgain)*smooth((sx-322)/165)[:,:,None]
display=np.clip(skin*ratio,0,255).astype(np.float32)
# Separate the photographed subject from the rendered scene. The area below the wrist belongs to a live 3D prop.
with Image.open(src) as raw:
    profile=raw.info.get('icc_profile')
    meta=raw.size
    pixels=np.array(raw)
assert pixels.shape==(5504,8256,4)
roi=pixels[Y0:Y1,X0:X1]
before=roi.copy()
old_alpha=roi[:,:,3].astype(np.float32)/255
edge_mix=(1-smooth((sx-556)/68))*smooth((sy-83)/32)*(1-smooth((sy-433)/24))
outalpha=a*edge_mix+old_alpha*(1-edge_mix)
# Compensate the existing Blender dusk grade at the registration frame, including its warm edge wash.
vec=lambda a:a[:,:,None]
to_lin=lambda s: np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
to_srgb=lambda s:np.where(s<=.0031308,12.92*s,1.055*np.maximum(s,0)**(1/2.4)-.055)
def shifted(dx,dy):
    return cv.remap(outalpha,xx-X0-.5+dx*8256,yy-Y0-.5+dy*5504,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
fade=.02+.98*np.clip((1-y/1200-.21)/.37,0,1)
rim=np.maximum(0,outalpha-shifted(-.0018,-.0017))*fade
wash=(1-shifted(-.016,-.005))*fade*outalpha
addition=vec(rim)*[.105,.036,.009]+vec(wash)*[.104,.034,.006]
bounce=vec(np.clip((662-x)/146,0,1))*[.055,.024,.014]
shadow=np.array([.842,.853,.94])
desired=to_lin(display/255)
linear=np.maximum(0,desired/(shadow*.968)-bounce)**(1/.918)
albedo=(linear-[.0026,.0023,.0051]-addition)/[.866,.673,.648]
albedo=np.maximum(albedo,desired*.28)
colour=np.clip(to_srgb(albedo)*255,0,255)
mix=(1-smooth((sx-495)/98))*smooth((sy-83)/32)*(1-smooth((sy-430)/24))
mix=np.maximum(mix,edge_mix*(1-old_alpha))
mix*=np.clip(a*6,0,1)
mix*=1-smooth((sy-425)/24)
roi[:,:,:3]=np.uint8(.5+colour*vec(mix)+before[:,:,:3]*(1-vec(mix)))
roi[:,:,3]=np.uint8(.5+outalpha*255)
change=(before!=roi).any(axis=2)
cy,cx=np.where(change)
bb=[int(cx.min()+X0),int(cy.min()+Y0),int(cx.max()+X0+1),int(cy.max()+Y0+1)]
print('Local changes',int(change.sum()),bb)
outpath=work/'portrait_v05.png'
Image.fromarray(pixels).save(outpath,icc_profile=profile,compress_level=3)
cv.imwrite(str(work/'uv_repair.png'),cv.cvtColor(roi,cv.COLOR_RGBA2BGRA))
before_a=np.uint8(255*old_alpha)
save('uv_mask',roi[:,:,3].astype(np.float32))
save('uv_changed',change.astype(np.float32)*255)
del pixels,roi
with Image.open(src) as org,Image.open(outpath) as result:
    assert org.size==result.size==meta
    assert org.info.get('icc_profile')==result.info.get('icc_profile')
    regions=[(0,0,8256,Y0),(0,Y1,8256,5504),(0,Y0,X0,Y1),(X1,Y0,8256,Y1)]
    for r in regions:assert org.crop(r).tobytes()==result.crop(r).tobytes()
(work/'registration.json').write_text(json.dumps(dict(frame=674,size=meta,rect4k=[1360,1180,800,640],changed=int(change.sum()),bounds=bb,
    outside_unchanged=True,profile_preserved=True,arm_gain=gain.tolist(),hand_gain=handgain.tolist(),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest()),indent=2))
