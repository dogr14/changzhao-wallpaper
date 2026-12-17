"""Track the protected region on the raised portrait. Preserve the existing full-frame noise and transitions."""
from pathlib import Path
import sys,cv2 as cv,numpy as np,json,shutil
cv.setNumThreads(4)
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/dojo_face_v04'
out=root/'05_render/preview/two_act_loop_v04'
prev=out.parent/'two_act_loop_v03'
track=json.loads((work/'track.json').read_text())
mask=cv.imread(str(work/'source_mask.png'),0)
def to_source(i,j):
    x=(398+612*i/148)*6-3400
    y=(-200+(5504/6+200)*j/266)*6-1860
    return x,y
src=np.float32([to_source(*ij) for ij in [(65,146),(85,146),(74,170)]])
stats={}
for f in range(1,481):
    name=f'f{f:04}.png'
    if f<242 or f>=454:
        shutil.copy2(prev/'clip'/name,out/'clip'/name)
        continue
    xy=np.array(track[str(f)],np.float32)[:,:2]
    l,t=np.rint(xy[0]).astype(int)-[119,126]
    mat=cv.getAffineTransform(src,xy[1:]-np.float32([l,t]))
    box=cv.warpAffine(mask,mat,(238,252),flags=cv.INTER_AREA)
    alpha=cv.GaussianBlur(cv.dilate(box,cv.getStructuringElement(cv.MORPH_ELLIPSE,(11,11))).astype('f')/255,(0,0),2)
    crop=cv.imread(str(out/'batch'/name),-1)
    assert crop.shape==(252,238,4) and crop[:,:,3].min()==255,f
    raw=cv.imread(str(prev/'raw'/name))
    original=raw[t:t+252,l:l+238]
    # Transfer the low-frequency difference of the two Cycles passes, suppress new sample noise.
    delta=cv.GaussianBlur(crop[:,:,:3].astype('f')-original,(0,0),1.1)
    final=cv.imread(str(prev/'clip'/name),-1)
    window=final[t:t+252,l:l+238,:3]
    effect=delta*alpha[:,:,None]*.965
    window[:]=np.uint8(np.clip(window+effect+.5,0,255))
    stats[f]=[int(np.count_nonzero(np.abs(effect).max(axis=2)>=.5)),round(float(np.abs(effect).max()),3)]
    if stats[f][0]==0:shutil.copy2(prev/'clip'/name,out/'clip'/name)
    else:cv.imwrite(str(out/'clip'/name),final,[cv.IMWRITE_PNG_COMPRESSION,2])
    if f in (310,356,408,444):
        cv.imwrite(str(work/f'preview_{f}.png'),window)
(work/'changes.json').write_text(json.dumps(stats,indent=1))
print(len(stats),stats[310],stats[408],max(v[1] for v in stats.values()))

