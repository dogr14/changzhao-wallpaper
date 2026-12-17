"""Read-only texture measurements. Use the project's cv-retouch environment with OpenCV and NumPy."""
import cv2 as cv
import numpy as np
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot01_detail'
report={}
for tag in ['A1','A2']:
    a=cv.imread(str(root/'03_diffusion/chinju_r1'/(tag+'.png')))
    img=cv.imread(str(root/'04_blender/assets/shot01/atlas_v05'/(tag+'_wet.png')),-1)
    assert img.dtype==np.uint16 and img.shape==(1882,3344,3)
    # Numeric comparison to 2x2 block means, without writing new images.
    q=img.astype(np.float32)/257
    diff=q.reshape(941,2,1672,2,3).mean(axis=(1,3))-a
    seams=[]
    for data in (q,q.transpose((1,0,2))):
        for u in range(1024,data.shape[1],1024):
            column=np.abs(np.diff(data[:,u-12:u+12],axis=1)).mean(axis=(0,2))
            seams.append(round(float(column[11]/np.median(column)),3))
    assert np.abs(diff).mean()<2 and max(seams)<1.75
    stats={'mean_absolute_error':round(float(np.abs(diff).mean()),3),'boundary_contrast_ratios':seams}
    orig,adv=[cv.imread(str(out/'water'/f'{tag}_{i}.png')).astype(np.int16) for i in [0,1]]
    dif=np.abs(adv-orig)
    def delta(x,y,w,h):
        region=dif[y:y+h,x:x+w]
        return {'mean':round(float(region.mean()),3),'percent_over_3':round(100*float(np.mean(region.max(axis=2)>3)),2)}
    stats['forest']=delta(490,52,365,164)
    stats['stream']=delta(1180,533,100,108) if tag=='A1' else delta(1170,273,110,96)
    if tag=='A1':
        stats['wet_path']=delta(274,432,155,215)
        assert stats['wet_path']['mean']>.1
    assert stats['stream']['mean']>1 and stats['forest']['mean']<.01
    report[tag]=stats
    print(tag,stats)
(out/'surfaces.json').write_text(json.dumps(report,indent=2))
