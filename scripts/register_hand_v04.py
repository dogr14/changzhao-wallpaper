"""Local SAM matte refinement and inverse camera reprojection to the existing UV space. No diffusion inference."""
from pathlib import Path
import json,hashlib
import numpy as np
import cv2 as cv
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/shot03_hand_v04'
diff=root/'03_diffusion/shot03_hand_v04'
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
def bounds(mask):
    arr=cv.resize(mask,(800,640),interpolation=cv.INTER_CUBIC)>126
    lo=arr.argmax(axis=0).astype(np.float32)
    hi=639-arr[::-1].argmax(axis=0).astype(np.float32)
    return [blur(x[None,:],5)[0] for x in (lo,hi)]
old=read(work/'grip_before.png')
gen=read(diff/'repair.png')
h,w=gen.shape[:2]
assert (h,w)==(1122,1402)
sam0,sam=mask('sam_before'),mask('sam_repair')
orig_top,orig_bottom=bounds(sam0)
new_top,new_bottom=bounds(sam)
# Constrain the coarse 256px SAM matte around the four curled fingertips. Points measured in the generated still.
matte=cv.resize(sam,(w,h),interpolation=cv.INTER_CUBIC)
guide=np.array([[616,452],[592,458],[562,464],[544,467],[529,471],[519,476],[510,483],[501,492],[486,502],
 [476,510],[467,518],[463,526],[462,533],[462,541],[466,554],[470,562],[462,570],[457,578],[455,586],[456,595],
 [459,602],[465,608],[471,611],[465,618],[462,626],[463,636],[468,646],[476,651],[487,656],[482,662],
 [480,670],[483,679],[489,685],[498,689],[509,689],[522,687],[532,684],[547,680],[561,675],[576,670],[596,665],
 [620,659],[640,654],[663,644],[681,635],[703,624],[724,606],[772,559],[803,540],[804,410],[772,426],[731,439],[698,442],[650,446]],np.int32)
fine=cv.fillPoly(np.zeros((h,w),np.uint8),[guide],255,lineType=cv.LINE_AA)
# Only override uncertain outer edges, leave the SAM interior and arm intact.
mix=1-smooth((np.arange(w,dtype=np.float32)-627)/132)
near=cv.dilate(matte,np.ones((23,23),np.uint8))
inside=cv.erode(matte,np.ones((25,25),np.uint8))
shape=np.maximum(inside,np.minimum(fine,near))
alpha=blur((mix*shape+(1-mix)*matte).astype(np.float32)/255,1.62)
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
X0,Y0,X1,Y1=1860,3350,2740,4260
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
# Fit the wrist edges of the generated skin to the actual foreground matte, preserving the original elbow.
sample_col=lambda row:np.interp(sx-.5,np.arange(800),row).astype(np.float32)
t0,b0,t1,b1=map(sample_col,(orig_top,orig_bottom,new_top,new_bottom))
offset=(t1-t0)+(b1-b0-t1+t0)*np.clip((sy-t0)/np.maximum(b0-t0,18),0,1)
gy=sy+offset*smooth((sx-373)/70)
mx=sx*(w/800)-.5;my=gy*(h/640)-.5
def warp(a):
    return cv.remap(a,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT)
skin=warp(clean)
a=warp(alpha)
# The SAM wrist falls along the original wrist. Fit a smooth edge there instead of upsampling the 256px steps.
sleeve=smooth((sx-348)/60)
blendwidth=4.2+9*smooth((sx-375)/78)
ac=smooth((gy-t1)/blendwidth+.50)*smooth((b1-gy)/blendwidth+.50)
a=a*(1-sleeve)+ac*sleeve
# Fit low-frequency colour on corresponding wrist pixels, then retain local detail on the knuckles.
ys,xs=np.mgrid[:640,:800].astype(np.float32)
m=(xs>440)&(xs<515)&(ys>orig_top+14)&(ys<orig_bottom-12)
loc=(ys-orig_top)/np.maximum(1,orig_bottom-orig_top)
sy2=new_top+loc*(new_bottom-new_top)
n=cv.remap(clean,(xs+.5)*(w/800)-.5,(sy2+.5)*(h/640)-.5,cv.INTER_LINEAR)
gain=np.median(old[m]/np.maximum(n[m],10),axis=0)
print('Wrist RGB ratio',gain)
gain=np.clip(gain,[.68,.74,.8],[.91,1,1.08])
handgain=np.array([.843,.926,1.004],np.float32)
ratio=handgain+(gain-handgain)*smooth((sx-317)/141)[:,:,None]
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
edge_mix=(1-smooth((sx-412)/74))*smooth((y-746)/20)*(1-smooth((y-910)/12))
# The old straight-line shader cut had hidden part of the photographic prop. Clear it beneath the new fingers.
edge_mix=np.maximum(edge_mix,(1-smooth((x-524)/20))*smooth((y-848)/36)*(1-smooth((y-910)/12)))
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
mix=(1-smooth((sx-383)/132))*smooth((y-746)/20)*(1-smooth((y-901)/14))
mix=np.maximum(mix,edge_mix*(1-old_alpha))
mix*=np.clip(a*6,0,1)
mix*=1-smooth((sy-416)/24)
roi[:,:,:3]=np.uint8(.5+colour*vec(mix)+before[:,:,:3]*(1-vec(mix)))
roi[:,:,3]=np.uint8(.5+outalpha*255)
change=(before!=roi).any(axis=2)
cy,cx=np.where(change)
bb=[int(cx.min()+X0),int(cy.min()+Y0),int(cx.max()+X0+1),int(cy.max()+Y0+1)]
print('Local changes',int(change.sum()),bb)
outpath=work/'portrait_v04.png'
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
    outside_unchanged=True,profile_preserved=True,wrist_gain=gain.tolist(),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest()),indent=2))
