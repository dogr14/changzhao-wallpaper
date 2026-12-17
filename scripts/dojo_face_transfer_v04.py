"""SAM-constrained source face transfer. Only one uniform scale and translation."""
from pathlib import Path
import hashlib,json
import cv2 as cv,numpy as np
from PIL import Image,ImageCms
import io
root=Path(__file__).resolve().parents[1]
w=root/'02_processed/dojo_face_v04'
out=root/'05_render/preview/two_act_loop_v04'
src=root/'03_diffusion/dojo_return_v03'
photo=root/'sucai/校直去雾_去手环.jpg'
assert hashlib.sha256(photo.read_bytes()).hexdigest().upper()=='BA32A33AC0DE1C94EFF70E4F1971C86E1B0C40E1D0EA1DBC0A43F50D81A88899'
im=Image.open(photo)
crop=im.crop((3400,1860,5000,3720))
assert crop.tobytes()==Image.open(w/'original.png').tobytes()
if im.info.get('icc_profile'):
 crop=ImageCms.profileToProfile(crop,ImageCms.ImageCmsProfile(io.BytesIO(im.info['icc_profile'])),ImageCms.createProfile('sRGB'),outputMode='RGB')
source=np.array(crop)[:,:,::-1].copy()
target=cv.imread(str(src/'target.png'))
canvas=target.copy()
piece=canvas[346:666,720:1040]
def sam(n,wh):
 a=cv.imread(str(w/('sam_'+n)/'mask.png'),0)
 a=cv.resize(a,wh,interpolation=cv.INTER_CUBIC)
 a=cv.morphologyEx(a,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(11,11)))
 contours,_=cv.findContours(a,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
 return cv.drawContours(np.zeros_like(a),[max(contours,key=cv.contourArea)],0,255,-1)
def blur(a,k):return cv.GaussianBlur(a,(0,0),k)
def smooth(x):
 x=np.clip(x,0,1)
 return x*x*(3-2*x)
def dist(a):return cv.distanceTransform((a>127).astype(np.uint8),cv.DIST_L2,5)
def three(x):return x[:,:,None]
def png(p,v):cv.imwrite(str(p),np.clip(np.rint(v),0,255).astype('uint8'))
def smoothed(a,k):
 return cv.resize(blur(cv.resize(a,(160,160),interpolation=cv.INTER_AREA),k/2),(320,320),interpolation=cv.INTER_CUBIC)
# Use hair and chin as anchors, preserve the measured eye separation.
s=.164
mat=np.array([[s,0,9.5],[0,s,-2.4]],np.float32)
def warp(a):return cv.warpAffine(a,mat,(320,320),flags=cv.INTER_LANCZOS4)
mask0=sam('original',(1600,1860))
mask1=sam('target',(320,320))
mask1[244:]=0
png(w/'source_face.png',np.dstack([source,blur(mask0.astype('f'),4)]))
png(w/'source_mask.png',mask0)
# Keep foreground locks of hair and wooden sword outside the matte.
orig=warp(blur(source.astype('f'),2.02))
mo=warp(mask0)
d0=dist(mo);d1=dist(mask1)
Y,X=np.mgrid[:320,:320].astype('f')
eye=np.exp(-((Y-99)/16)**4)
fall=11-8*eye
alpha=smooth((d0-.75)/fall)*smooth((d1-.5)/fall)
alpha=blur(alpha,1.05)
support=three(np.minimum(smooth(d0/8),smooth(d1/8)))
def average(x):
 return smoothed(x*support,31)/np.maximum(.03,three(smoothed(support[:,:,0],31)))
a,b=average(orig),average(piece.astype('f'))
gain=np.clip((b+12)/(a+12),.58,1.27)
# A diffuse cool bounce fills the deepest shadows without moving any features.
restored=orig*gain
shadow=1-smooth((blur(restored.mean(2).astype('f'),4)-38)/112)
restored+=three(shadow)*[9.5,8.,7.]+[1.6,1.8,2.2]
png(w/'target_mask.png',255*alpha)
piece[:]=np.clip(np.rint(piece+(restored-piece)*three(alpha)),0,255).astype('uint8')
png(out/'dojo_original_face.png',canvas)
png(w/'face_crop.png',piece)
def zoom(a):return cv.resize(a[42:272,40:270],(460,460),interpolation=cv.INTER_CUBIC)
png(out/'face_compare.png',np.hstack([zoom(target[346:666,720:1040]),zoom(piece)]))
png(w/'source_aligned.png',zoom(orig))
png(out/'source_comparison.png',np.hstack([zoom(orig),zoom(target[346:666,720:1040]),zoom(piece)]))
cy,cx=np.where((canvas!=target).any(axis=2))
assert np.array_equal(cv.imread(str(out/'dojo_original_face.png')),canvas)
report={'size':[canvas.shape[1],canvas.shape[0]],'changed':int(len(cx)),'bounds':[int(cx.min()),int(cy.min()),int(cx.max()+1),int(cy.max()+1)],'alignment':mat.tolist(),'target_sha256':hashlib.sha256((src/'target.png').read_bytes()).hexdigest()}
(w/'transfer.json').write_text(json.dumps(report,indent=2))
print(report)

# Protected portrait UVs. Store broad illumination separately from the photo and its alpha.
yy,xx=np.mgrid[0:1835,0:2752].astype('f')
xx=(xx+.5)*3-3400-.5; yy=(yy+.5)*5504/1835-1860-.5
selection=cv.remap(smooth((dist(mask0)-2)/66),xx,yy,cv.INTER_LINEAR)
selection=blur(selection,2.7)
png(w/'uv_face.png',selection*255)
field=cv.remap(gain.astype('f'),xx*s+9.5,yy*s-2.4,cv.INTER_LINEAR)
baked=(field**2.1)*1.14+[.045,.035,.045]
cv.imwrite(str(w/'face_gain.png'),np.rint(np.clip(baked/2,0,1)*65535).astype(np.uint16))

