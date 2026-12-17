"""Convert soft reference lighting and directional occlusion to screen-independent Blender UV inputs.
Only field values are transferred. No synthesized surface detail enters the original photograph.
"""
from pathlib import Path
from PIL import Image
import numpy as np, cv2 as cv,json
root=Path(__file__).resolve().parents[1]
out=root/'02_processed/shot03_light_v06'
old=root/'05_render/preview/shot03_gallery_v05'
cache=root/'02_processed/shot03_hand_v05'
cv.setNumThreads(4)
def sample(a,x,y,cap=False):
    return cv.remap(a,x.astype('f'),y.astype('f'),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE if cap else cv.BORDER_CONSTANT)
def c(v):return np.clip(v,0,1)
def lin(v):return np.where(v>.04045,((v+.055)/1.055)**2.4,v/12.92)
def stack(a):return a[...,None]
def s(v):
    v=c(v);return v*v*(3-2*v)
def gauss(a,r):return cv.GaussianBlur(a,(0,0),r)
def save(k,a):
    if a.ndim==3:a=a[:,:,::-1]
    cv.imwrite(str(out/(k+'.png')),np.uint8(c(a)*255+.5))
grid=np.load(cache/'camera.npy')
grid[:,:,:2]=(grid[:,:,:2]+[1360,1180])/3
grid[:,:,:2]*=grid[:,:,2:]
def project(u,v):
    i=(u-389)*(160/963);j=(1-v/1200)*198
    a=np.clip(i.astype(int),0,159);b=np.clip(j.astype(int),0,197)
    f=stack((i-a).astype('f'));h=stack((j-b).astype('f'))
    z=(grid[b,a]*(1-f)+grid[b,a+1]*f)*(1-h)+(grid[b+1,a]*(1-f)+grid[b+1,a+1]*f)*h
    return z[:,:,0]/z[:,:,2],z[:,:,1]/z[:,:,2]
# Work at two field samples per display pixel, and retain the full resolution original in Blender.
Y,X=np.mgrid[:1440,0:1280].astype('f')
X=(X+.5)/2+480;Y=(Y+.5)/2
u=(X-570)/.6+482;v=(Y-499)/.6+831
for _ in range(4):
    px,py=project(u,v);u+=(X-px)/.6;v+=(Y-py)/.6
with Image.open(cache/'portrait_v05.png') as im:mask=np.asarray(im.getchannel('A'))
alpha=sample(mask,u*8256/1800-.5,v*5504/1200-.5).astype('f')/255
alpha*=1-s((1200-v-u*.33-148.4)/-6)*s((566-u)/29)
del mask
save('silhouette',alpha)


def rgb(path):
    return cv.imread(str(path))[:,:,::-1].astype('f')/255
def g(x,y,w,h):
    return np.exp(-((X-x)/w)**2-((Y-y)/h)**2)
src=lin(cv.resize(rgb(old/'key/f0674.png')[0:2160,1440:3360],(1280,1440),interpolation=cv.INTER_AREA))
d=rgb(root/'03_diffusion/shot03_light_v06/study.png')
# Compensate sub-frame composition drift in the reference with broad landmark offsets.
rx=X-4.8*g(854,184,125,158)-2.8*g(940,358,170,120)-5*g(997,100,49,150)-3.8*g(756,219,42,76)
ry=Y-3*g(863,227,84,110)-5*g(750,445,150,147)+2*g(940,51,108,62)
ref=lin(sample(d,rx*d.shape[1]/1280-.5,ry*d.shape[0]/720-.5))
# Protect the alpha transition, the pupils, and all original texture/noise.
core=cv.erode(alpha,np.ones((15,15),'uint8'))
weight=stack(c(core*2-.6))
def energy(radius):
    a=gauss((src+.008)*weight,radius)
    b=gauss((ref+.008)*weight,radius)
    return np.log2((b+.000001)/(a+.000001))
def field_extend(f,mask):
    _,m=cv.distanceTransformWithLabels((mask<.5).astype('uint8'),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
    lut=np.zeros((1+m.max(),3),'f')
    lut[m[mask>=.5]]=f[mask>=.5]
    return lut[m]
def env(a,b,t):return a+(b-a)*stack(t)
broad=energy(29);narrow=energy(10)
face=g(864,220,78,85)
light=env(narrow,broad,.32+.58*face)
light=gauss(field_extend(light,core),3.0)
# Leave clean whites in the penumbra and keep the eyes open.
light=np.clip(light,-3.45,1.35)
dark=s((X-801)/167)
light=light*stack(.84+.065*dark-.09*face)+stack(.08+.11*face)
eyes=c(g(836,196,16,11)+g(897,210,16,12))
light+=stack(eyes)*[.02,.12,.20]
light-=stack(g(832,192,29,25)*.40+g(873,198,53,14)*.29+g(850,325,66,36)*.33)
light-=stack(g(826,138,68,91)*.38+g(728,342,40,86)*.24+g(697,469,82,19)*.14)
light+=stack(g(911,228,34,47))*[.08,.09,.15]
light-=stack(g(878,304,43,9)*.34+g(792,490,68,12)*.29+g(713,451,38,22)*.1)
# Warm reflected light on column side, with cool separation in the white silk.
gain=np.exp2(light.astype('f'))
def shift(a,dx,dy):
    return sample(a,(X-480-dx)*2-.5,(Y-dy)*2-.5,True)
def edge(dx,dy,sigma):
    return 1-shift(gauss(alpha,sigma),dx,dy)
# Lower sun spills over left-facing contours. Directional tests reject occluded edges.
frac=c(.98-.27*s((Y-456)/146))
direct=frac*(.56*edge(1.65,.54,1.25)+.20*edge(4.2,1.80,3.0)+.125*edge(7.8,3.2,6)+.052*edge(13,5,12))
direct*=.33+.67*edge(22,7,9)
direct*=c(1.05-.92*s((X-886)/139)-.22*g(718,611,102,110))
# Break up the warm lobe with the original luminance grain.
lum=src@np.float32([.24,.68,.08])
detail=np.clip((lum+.085)/(gauss(lum,6)+.085),.52,1.56)
hair=g(806,170,29,103)
direct+=hair*(.19+.105*g(810,211,16,57))+.12*g(813,290,7,52)
direct*=1-s((X-817)/15)*s((Y-167)/20)*s((256-Y)/18)*s((900-X)/28)
direct+=.060*g(851,232,2.4,10)+.045*g(847,241,4.5,2.4)
direct+=.085*g(742,216,10,13)+.06*g(553,490,10,23)
# Grazing highlights on existing cloth ridges, following the original folds.
cloth=g(821,392,86,53)+.24*g(861,336,77,28)
ridges=c((lum-gauss(lum,11))/.12)
direct+=cloth*(.021+.42*ridges)*s((X-755)/35)
direct*=detail**1.52
direct*=1-.24*g(747,346,53,137)-.23*g(646,642,56,126)
direct*=1-.76*s((1-alpha)*1.2)
add=stack(direct)*np.float32([1,.306,.055])
add+=stack(edge(-4,-.8,5)*s((X-900)/92)*s((620-Y)/160))*np.float32([.046,.011,.004])
add+=stack(g(995,345,26,214))*np.float32([.015,.003,.001])
# Limit very bright values, using a continuous shoulder near the highlight rolloff.
pred=src*gain+add
rolled=np.minimum(pred,.71)+.28*(1-np.exp(-np.maximum(pred-.71,0)/.28))
k=rolled/np.maximum(.00001,pred)
gain=np.clip(gain*k,.04,3.8)
add=c(add*k)
# Compensate alpha falloff with an extrapolated boundary; the existing shader provides opacity.
gain=field_extend(gain,alpha)
add=field_extend(add,alpha)
def pack(a,name,scale):
    # 2.25x the mesh design grid. Gamma encoding is only for precision in dark values.
    W,H=4050,2700
    dst=np.zeros((H,W,3),'uint8')
    for y0 in range(0,H,150):
        yy,xx=np.mgrid[y0:y0+150,855:3060].astype('f')
        px,py=project((xx+.5)/2.25,(yy+.5)/2.25)
        vals=sample(a,2*(px-480)-.5,2*py-.5,True)
        dst[y0:y0+150,855:3060]=np.uint8(255*np.sqrt(c(vals[:,:,::-1]/scale))+.5)
    cv.imwrite(str(out/(name+'.png')),dst)
pack(gain,'shade',4.)
pack(add,'sun',1.)
print('Light fields are ready')

