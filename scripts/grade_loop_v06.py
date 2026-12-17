"""Postprocess 1920x1080 Cycles frames with a dynamically reprojected matte.
Run check_finish_v06.py first on the matching .blend. Works one shot at a time.
"""
from pathlib import Path
import sys,json
from concurrent.futures import ThreadPoolExecutor
import cv2 as cv
import numpy as np
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v06'
clip=out/'clip'
clip.mkdir(exist_ok=True,parents=True)
cv.setNumThreads(1)
qsize=(480,270)
size=(1920,1080)
y,x=np.mgrid[0:270,0:480].astype(np.float32)
x=(x+.5)/480;y=(y+.5)/270
def ease(t):
 t=np.clip(t,0.,1.)
 return t*t*(3.-2.*t)
def blend(a,b,m):
 w=cv.resize(m.astype(np.float32),size)
 return cv.blendLinear(a,b,1.-w,w)
def lut():
 # Smooth first derivatives at the shoulder so broad gradients stay continuous.
 xp=np.array([0,8,17,41,89,142,182,213,237,255])
 yp=np.array([3,12,24,51,99,148,186,216,238,252])
 d=np.diff(yp)/np.diff(xp)
 g=np.r_[d[0],2*d[:-1]*d[1:]/(d[:-1]+d[1:]),d[-1]]
 i=np.clip(np.searchsorted(xp,np.arange(256))-1,0,len(xp)-2)
 h=xp[i+1]-xp[i];t=(np.arange(256)-xp[i])/h
 k=yp[i]+(yp[i+1]-yp[i])*ease(t)+h*t*(1-t)*((1-t)*g[i]-t*g[i+1])
 return np.rint(k).astype(np.uint8)
curve=lut()
def init(forest,projection_dir=None):
 fp=(projection_dir or out)/('forest.npz' if forest else 'hall.npz')
 data=np.load(fp);uv=data['uv'];pts=data['frames']
 matte=root/'02_processed'/('shot01/portrait.png' if forest else 'dojo_cast_v05/cast_uv.png')
 a=cv.imread(str(matte),cv.IMREAD_UNCHANGED)[:,:,3].copy()
 uv=uv*np.float32([a.shape[1],a.shape[0]])-.5
 coverage=np.concatenate([cv.remap(a,z[:,None,0],z[:,None,1],cv.INTER_LINEAR)[:,0] for z in np.array_split(uv,3)])>24
 return pts[:,coverage]
def protect(f,pts,small):
 def ramp(a,b):return float(ease((f-a)/(b-a)))
 actor=ramp(34,47)*(1-ramp(200,216))+ramp(248,258)*(1-ramp(438,446))
 mask=np.zeros((270,480),np.uint8)
 if actor>0:
    X,Y=pts[(f-1)%240].T
    m=(X>=0)&(X<480)&(Y>=0)&(Y<270)
    mask[Y[m],X[m]]=255
    mask=cv.dilate(mask,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9) if f<=240 else (5,5)))
 m=cv.GaussianBlur(mask,(0,0),2.7 if f<=240 else 1.65).astype(np.float32)*(actor/255)
 if f<48:
    # At the start the illuminated paper fills the frame. Hold the lamp in focus.
    lamp=ease((x-.31-.37*ramp(17,39))/.12)
    m=np.maximum(m,lamp*.9*(1-ramp(32,44)))
 if 195<=f<=256:
    # Keep the leaf veins through the two different focal planes.
    b,g,r=cv.split(small.astype(np.float32))
    leaf=ease((r-g-16)/45)*ease((r-b-17)/39)
    leaf=cv.GaussianBlur(cv.dilate(leaf,np.ones((5,5),np.uint8)),(0,0),1.4)
    m=np.maximum(m,.86*leaf*ramp(195,210)*(1-ramp(249,256)))
 if 39<=f<=199:
    # A near maple can cross the dress. Its defocused edge stays soft on both sides.
    b,g,r=cv.split(small.astype(np.float32))
    foreground=ease((r-g-43)/42)*ease((r-b-51)/40)
    m=m*(1-.71*cv.GaussianBlur(cv.dilate(foreground,np.ones((3,3),np.uint8)),(0,0),1.7))
 if f>436:
    candle=ease((x-.49+.42*ramp(451,462))/.072)
    m=np.maximum(m,candle*.80*ramp(437,447)*(1-ramp(460,472)))
 return m,actor
def finish(f,pts):
 path=out/'raw'/f'f{f:04}.png'
 raw=cv.imread(str(path),cv.IMREAD_UNCHANGED)
 assert raw is not None and raw.shape==(size[1],size[0],4),f
 alpha=raw[:,:,3]
 gaps=int(np.count_nonzero(alpha<255))
 if gaps>0:
    assert gaps < 5000,(f,gaps)
    # Match a black film backing for isolated subpixel transparency.
    raw[:,:,:3]=cv.multiply(raw[:,:,:3],cv.merge([alpha]*3),scale=1./255)
 orig=cv.cvtColor(raw,cv.COLOR_BGRA2BGR)
 small=cv.resize(orig,qsize,interpolation=cv.INTER_AREA)
 m,actor=protect(f,pts,small)
 # Only use samples from the current shutter. No temporal ghosting on leaves.
 half=cv.resize(orig,(960,540),interpolation=cv.INTER_AREA)
 smooth=cv.GaussianBlur(half,(7,7),.89 if f<=240 else 1.07)
 soft=cv.resize(smooth,size,interpolation=cv.INTER_LINEAR)
 soft=cv.addWeighted(soft,.95,orig,.05,0)
 fine=cv.GaussianBlur(orig,(9,9),1.43) if size[0]==1920 else cv.GaussianBlur(orig,(13,13),2.06)
 k=.24*actor
 base=cv.addWeighted(orig,.68,cv.medianBlur(orig,3),.32,0)
 sharp=cv.addWeighted(base,1+k,fine,-k,0)
 im=blend(soft,sharp,m)
 # Very low intensity halo. Keep skin and the diffuse whites neutral.
 b,g,r=cv.split(small.astype(np.float32))
 gold=ease((r-b-23)/66)*ease((r-96)/119)
 cool=ease((b-r-14)/67)*ease((b-92)/126)
 a=1.-.83*m
 halo=cv.merge([(gold*1.8+cool*8)*a,(gold*7.4+cool*5.6)*a,(gold*13.2+cool*4.2)*a])
 halo=cv.resize(halo,(160,90),interpolation=cv.INTER_AREA)
 halo=.58*cv.GaussianBlur(halo,(0,0),2.7)+.42*cv.GaussianBlur(halo,(0,0),6.3)
 halo=cv.resize(halo,size,interpolation=cv.INTER_LINEAR)
 im=cv.add(im,halo,dtype=cv.CV_8U)
 im=cv.LUT(im,curve)
 if f>470:
    # Match the measured RGB cast of the backlit paper to the first lamp.
    # The paper fills the frame here. Use only a spatial gain correction.
    strength=float(ease((f-470)/10))
    delta=np.zeros((1,9,3),np.float32)
    delta[0,:,0]=[2.5,3.4,4.2,5.7,6.,6.2,6.,6.,5.]
    delta[0,:,1]=[5.5,6.,6.,10.8,11.5,12.2,11.5,10.,10.4]
    ramp=cv.resize(delta*strength,(size[0],1),interpolation=cv.INTER_CUBIC)
    im=cv.subtract(im,np.repeat(ramp,size[1],axis=0),dtype=cv.CV_8U)
 assert cv.imwrite(str(clip/path.name),im,[cv.IMWRITE_PNG_COMPRESSION,2])
 return {'frame':f,'alpha_under_255':gaps,'mean_y':round(cv.mean(cv.cvtColor(im,cv.COLOR_BGR2GRAY))[0],3)}
if __name__=='__main__':
 seq=list(map(int,sys.argv[1:]))
 if len(seq)==2:seq=list(range(seq[0],seq[1]+1))
 for first in (1,241):
    ids=[i for i in seq if first<=i<first+240]
    if not ids:continue
    data=init(first==1)
    stats=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r in pool.map(lambda n:finish(n,data),ids):
            stats.append(r)
            if r['frame']%20==0 or len(ids)<20: print(r,flush=True)
    if len(stats)==240:
        (out/f'pass_{first}.json').write_text(json.dumps(stats,indent=1))

