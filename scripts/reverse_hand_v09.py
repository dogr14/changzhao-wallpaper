"""Local SAM matte refinement and inverse camera reprojection to the existing UV space. No diffusion inference."""
from pathlib import Path
import json,hashlib
import numpy as np
import cv2 as cv
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/shot03_hand_v09'
diff=root/'03_diffusion/shot03_hand_v09'
src=root/'02_processed/shot03_hand_v05/portrait_v05.png'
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
# SAM locates the hand, then the native outline restores small nails and the grip opening.
guide=np.int32([[518,329],[493,329],[473,331],[458,339],[446,354],[440,371],[440,386],[448,401],[460,412],[438,416],[423,426],[414,443],[409,460],[412,478],[420,498],[409,506],[401,519],[395,542],[396,557],[409,589],[418,601],[409,612],[403,631],[403,651],[408,666],[422,697],[429,705],[424,722],[426,738],[433,752],[445,762],[467,768],[493,768],[539,764],[592,754],[656,729],[701,719],[744,709],[779,692],[804,676],[840,642],[867,606],[935,563],[1050,494],[1050,207],[933,286],[859,335],[813,361],[764,382],[721,374],[674,365],[655,614],[596,639],[590,621],[569,601],[575,597],[592,588],[603,574],[603,558],[594,537],[573,517],[565,514],[580,504],[590,485],[588,469],[578,452],[551,436],[526,425],[540,418],[549,404],[549,387],[541,372],[516,349]])
fine=cv.fillPoly(np.zeros((h,w),'uint8'),[guide],255,lineType=cv.LINE_AA)
matte=cv.resize(sam,(w,h),interpolation=cv.INTER_CUBIC)
assert np.mean((fine[:,:900]>127)!=(matte[:,:900]>127))<.02
arm=smooth((np.arange(w,dtype='f')-847)/108)
alpha=blur((fine*(1-arm)+matte*arm)/255,1.85)
# Remove samples of the red balustrade by extending interior RGB underneath the antialiasing.
valid=cv.erode((alpha>.52).astype(np.uint8),cv.getStructuringElement(cv.MORPH_ELLIPSE,(11,11)))
distance,indices=cv.distanceTransformWithLabels(1-valid,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
lut=np.zeros((int(indices.max())+1,3),np.float32)
lut[indices[valid>0]]=gen[valid>0]
clean=lut[indices]
clean=blur(clean,2.45)
save('refined_selection',alpha*255)
cv.imwrite(str(work/'hand_cutout.png'),np.dstack((np.uint8(clean[...,::-1]+.5),np.uint8(255*alpha+.5))))
# Refill the narrow gap between fingers using only the generated wrap hidden in the old grip.
out=root/'05_render/preview/shot03_gallery_v09'
photo=read(diff/'source.png')
shot=photo.copy()
patch=shot[534:774,620:920]
yy,xx=np.mgrid[:240,:300].astype('f')+.5
def register(x,y):
    u=(x-126)*4.63+594
    v=(y-74)*5.08+329
    t=smooth((x-144)/45)
    top=np.interp(x,[144,153,161,171,180,190,200,215],[81,82,80,73,68,62,56,47])
    bot=np.interp(x,[144,153,161,171,180,190,200,215],[145,134,124,117,111,106,101,95])
    hi=np.interp(u,[677,720,764,813,859,933,1000],[366,374,382,361,335,286,241])
    lo=np.interp(u,[677,720,764,813,840,867,935,1000],[726,715,700,668,642,606,563,523])
    v=v*(1-t)+(hi+(y-top)/(bot-top)*(lo-hi))*t
    return u.astype('f'),v.astype('f')
mx,my=register(xx,yy)
def sample(x):return cv.remap(x,mx,my,cv.INTER_LINEAR)
old=np.array([[106,74],[134,75],[142,80],[156,80],[171,73],[183,69],[185,111],[156,132],[142,147],[137,159],[99,161],[86,157],[78,146],[77,100],[83,90]],'int32')
cover=blur(cv.fillPoly(np.zeros((240,300),'f'),[old],1.),1.5)
opac=np.maximum(cover,sample(blur(alpha,3.1)))*(1-smooth((xx-165)/25))
gain=np.array([.955,.956,1.025],'f')-smooth((xx-146)/35)[:,:,None]*[.119,.113,.109]
donor=sample(blur(gen.astype('f'),2.18))*gain
patch[:]=np.uint8(np.clip(patch+(donor-patch)*opac[:,:,None]+.5,0,255))
assert np.array_equal(shot[:590],photo[:590])
cv.imwrite(str(out/'original_edit.png'),shot[:,:,::-1])
pair=np.hstack([photo[534:774,620:920],patch])
cv.imwrite(str(out/'original_compare.png'),cv.resize(pair[:,:,::-1],None,fx=2,fy=2,interpolation=cv.INTER_CUBIC))
sy0,sx0=np.where((shot!=photo).any(axis=2))
stats=dict(width=shot.shape[1],height=shot.shape[0],changed=len(sx0),bounds=[int(sx0.min()),int(sy0.min()),int(sx0.max()+1),int(sy0.max()+1)])
print(stats,flush=True)
(work/'photo.json').write_text(json.dumps(stats,indent=2))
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
# Reproject the camera-facing thumb and let the original prop show through the opening.
xclip=(sx-355)/2.29+126
yclip=(sy-221)/2.15+74
mx,my=register(xclip,yclip)
mx-=24*smooth((sx-268)/50)*(1-smooth((sx-350)/31))*(1-smooth((sy-248)/104))
t=smooth((sx-402)/44)
top=np.interp(sx,[390,410,435,450,480,510],[244,241,236,228,209,188]).astype('f')
bot=np.interp(sx,[390,410,435,450,480,510],[354,346,336,328,311,296]).astype('f')
loc=(sy-top)/(bot-top)
hi=np.interp(mx,[677,720,764,813,859,933,1000],[366,374,382,361,335,286,241])
lo=np.interp(mx,[677,720,764,813,840,867,935,1000],[726,715,700,668,642,606,563,523])
my=(my*(1-t)+(hi+loc*(lo-hi))*t).astype('f')
def warp(a):
    return cv.remap(a,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT)
skin=warp(clean)
a=warp(alpha)
a=a*(1-t)+smooth(loc*16+.5)*smooth((1-loc)*16+.5)*t
gain=np.array([.783,.846,.937],np.float32)
handgain=np.array([.855,.93,1.025],np.float32)
ratio=handgain+(gain-handgain)*smooth((sx-322)/145)[:,:,None]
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
edge_mix=(1-smooth((sx-417)/65))*smooth((sy-83)/32)*(1-smooth((sy-433)/24))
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
mix=(1-smooth((sx-386)/88))*smooth((sy-83)/32)*(1-smooth((sy-430)/24))
mix=np.maximum(mix,edge_mix*(1-old_alpha))
mix*=np.clip(a*6,0,1)
mix*=1-smooth((sy-430)/24)
roi[:,:,:3]=np.uint8(.5+colour*vec(mix)+before[:,:,:3]*(1-vec(mix)))
roi[:,:,3]=np.uint8(.5+outalpha*255)
change=(before!=roi).any(axis=2)
cy,cx=np.where(change)
bb=[int(cx.min()+X0),int(cy.min()+Y0),int(cx.max()+X0+1),int(cy.max()+Y0+1)]
print('Local changes',int(change.sum()),bb)
outpath=work/'portrait_v09.png'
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
        contact=smooth((px-363)/22)*(1-smooth((px-393)/26))*smooth((py-208)/25)*(1-smooth((py-330)/32))
        target=np.sqrt((1-.64*contact[:,:,None])*np.array([.76,.83,.96])/4)*255
    else:
        edge=1-cv.remap(outalpha,xx2-23,yy2-14,cv.INTER_LINEAR)
        base=.24*blur(edge,5)*(1-smooth((px-312)/46))+.12*np.exp(-((px-273)/49)**2-((py-271)/34)**2)
        target=np.sqrt(base[:,:,None]*[.052,.30,1.])*255
    region[:]=np.uint8(region*(1-k)+target*k+.5)
    cv.imwrite(str(work/(name+'09.png')),im)
