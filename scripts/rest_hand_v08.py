"""Local SAM matte refinement and inverse camera reprojection to the existing UV space. No diffusion inference."""
from pathlib import Path
import json,hashlib
import numpy as np
import cv2 as cv
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/shot03_hand_v08'
diff=root/'03_diffusion/shot03_hand_v08'
src=root/'02_processed/shot03_hand_v07/portrait_v07.png'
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
# Keep the near knuckle, with the tip turning away behind the handle.
guide=np.int32([[438,549],[441,539],[447,529],[465,507],[481,486],[497,463],[510,448],[525,439],[543,435],[600,428],[650,425],[702,419],[740,412],[770,401],[818,376],[907,321],[967,299],[1000,447],[906,482],[834,522],[780,559],[728,590],[707,599],[681,604],[661,603],[593,592],[543,587],[542,619],[532,646],[527,656],[519,662],[506,663],[493,660],[483,655],[467,645],[460,638],[457,630],[458,615],[446,605],[441,594]])
fine=cv.fillPoly(np.zeros((h,w),'uint8'),[guide],255,lineType=cv.LINE_AA)
# Keep the semantic arm, guide the occluded edges near the fingertips.
matte=cv.resize(sam,(w,h),interpolation=cv.INTER_CUBIC)
arm=smooth((np.arange(w,dtype='f')-740)/110)
alpha=blur((fine*(1-arm)+matte*arm)/255,1.95)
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
# Match the projected handle centre, preserve full-width wrist of V05.
# Preserve support height. The visible section rolls inward around the far edge.
q=smooth((sy-319)/53)*smooth((345-sx)/22)
mx=(sx-2-12*q)*(w/800)-.5
my=(sy-2+14*q)*(h/640)-.5
def warp(a):return cv.remap(a,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT)
skin=warp(clean)
a=warp(alpha)
gain=np.array([.827,.90,.963],np.float32)
handgain=np.array([.785,.901,1.025],np.float32)
ratio=handgain+(gain-handgain)*smooth((sx-324)/94)[:,:,None]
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
edge_mix=(1-smooth((sx-405)/26))*smooth((sy-83)/32)*(1-smooth((sy-433)/24))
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
mix=(1-smooth((sx-348)/76))*smooth((sy-83)/32)*(1-smooth((sy-430)/24))
mix=np.maximum(mix,edge_mix*(1-old_alpha))
mix*=np.clip(a*6,0,1)
mix*=1-smooth((sy-430)/24)
roi[:,:,:3]=np.uint8(.5+colour*vec(mix)+before[:,:,:3]*(1-vec(mix)))
roi[:,:,3]=np.uint8(.5+outalpha*255)
change=(before!=roi).any(axis=2)
cy,cx=np.where(change)
bb=[int(cx.min()+X0),int(cy.min()+Y0),int(cx.max()+X0+1),int(cy.max()+Y0+1)]
print('Local changes',int(change.sum()),bb)
outpath=work/'portrait_v08.png'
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
# Replace only the V06 hand lighting. Orient the grazing light across the new upper knuckles.
for name in ('shade','sun'):
    im=cv.imread(str(root/'02_processed/shot03_light_v06'/(name+'.png')))
    gy,gx=np.mgrid[1450:2100,900:1470].astype('f')
    xx2=(gx+.5)*8256/4050-X0-.5; yy2=(gy+.5)*5504/2700-Y0-.5
    rem=lambda p:cv.remap(p,xx2,yy2,cv.INTER_LINEAR)
    px,py=rem(sx),rem(sy)
    k=(smooth((px-188)/22)*(1-smooth((px-391)/65))*smooth((py-170)/40)*(1-smooth((py-443)/12)))[:,:,None]
    region=im[1450:2100,900:1470]
    if name=='shade':
        target=np.sqrt(np.array([.76,.83,.96])/4)*255
    else:
        edge=1-cv.remap(outalpha,xx2-23,yy2-14,cv.INTER_LINEAR)
        base=.134*blur(edge,5)+.075*np.exp(-((px-273)/49)**2-((py-271)/34)**2)
        target=np.sqrt(base[:,:,None]*[.052,.30,1.])*255
    region[:]=np.uint8(region*(1-k)+target*k+.5)
    cv.imwrite(str(work/(name+'08.png')),im)

