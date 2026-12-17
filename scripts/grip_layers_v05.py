"""Extract the cleaned skin island, preserving its own opacity. No scene pixels enter the display layer."""
from pathlib import Path
import cv2 as cv, numpy as np
from PIL import Image
import json
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/shot03_hand_v05'
preview=root/'05_render/preview/shot03_gallery_v05'
meta=json.loads((work/'registration.json').read_text())
def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)
def isolate(layer,fade_left,fade_right,below,name,offset):
    h,w=layer.shape[:2]
    a=layer[:,:,3].astype(np.float32)
    fade=1-smooth((np.arange(w)-fade_left)/(fade_right-fade_left))
    a*=fade
    a[below:]=0
    num,keys,stats,_=cv.connectedComponentsWithStats((a>0).astype(np.uint8))
    key=1+np.argmax(stats[1:,cv.CC_STAT_AREA])
    a[keys!=key]=0
    layer[:,:,3]=np.rint(a).astype(np.uint8)
    layer[layer[:,:,3]==0,:3]=0
    x,y,w,h=cv.boundingRect(layer[:,:,3])
    x-=12;y-=12;w+=24;h+=24
    part=layer[y:y+h,x:x+w].copy()
    assert part.shape==(h,w,4)
    cv.imwrite(str(work/(name+'.png')),part)
    cv.imwrite(str(work/(name+'_alpha.png')),part[:,:,3])
    return {'xy':[x+offset[0],y+offset[1]],'size':[w,h],'file':name+'.png'}
# Feather out the forearm at the same part of the wrist as the blend. The palm and fingers retain their natural edges.
layers={}
layers['before_lighting']=isolate(cv.imread(str(work/'hand_cutout.png'),-1),925,1065,785,'isolated_skin',(0,0))
layers['portrait_space']=isolate(cv.imread(str(work/'uv_repair.png'),-1),897,1100,1148,'registered_skin',(1800,2960))
(work/'layers.json').write_text(json.dumps(layers,indent=2))
print(layers)
# Verify final PNG changes against the two native source regions; source was left in place.
with Image.open(work/'portrait_v05.png') as now,Image.open(root/'02_processed/shot03_gallery/portrait.png') as prev:
    assert now.size==prev.size==(8256,5504)
    assert now.info.get('icc_profile')==prev.info.get('icc_profile')
    r=meta['bounds'];count=0
    for y in range(0,5504,512):
        q=(0,y,8256,min(5504,y+512))
        diff=np.any(np.array(now.crop(q))!=np.array(prev.crop(q)),axis=2)
        yy,xx=np.nonzero(diff);count+=xx.size
        if xx.size:assert xx.min()>=r[0] and xx.max()<r[2] and y+yy.min()>=r[1] and y+yy.max()<r[3]
    assert count==meta['changed']
    print('Texture outside original hand bounds unchanged, total changed pixels',count)

