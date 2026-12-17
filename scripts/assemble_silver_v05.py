import cv2 as cv,numpy as np,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v05'
v3=out.parent/'two_act_loop_v03'
(out/'raw').mkdir(exist_ok=True)
cam=json.loads((out.parent/'two_act_loop_v02/camera.json').read_text())['after']
for f in range(241,475):
 name=f'f{f:04}.png'
 x,y,z=cam[str(f)]
 cx=round(640+(.011-x)*1050/(1.44+z))
 a=cv.imread(str(v3/'raw'/name),-1)
 b=cv.imread(str(out/'batch'/name),-1)
 assert b.shape==(720,528,4) and b[:,:,3].min()==255,f
 k=np.clip((260-abs(np.arange(528)-263.5))/44,0,1)[None,:,None]
 k=k*k*(3-2*k)
 dst=a[:,cx-264:cx+264]
 dst[:]=np.rint(dst*(1-k)+b*k).astype('uint8')
 cv.imwrite(str(out/'raw'/name),a,[cv.IMWRITE_PNG_COMPRESSION,1])

