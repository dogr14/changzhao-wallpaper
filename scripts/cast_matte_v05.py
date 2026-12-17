from pathlib import Path
import cv2 as cv,numpy as np
p=Path(__file__).resolve().parents[1]/'02_processed/dojo_cast_v05'
rgb=cv.imread(str(p/'source.png'))[:,600:1120].copy()
pts=[[20,0],[46,110],[39,114],[41,124],[56,137],[62,160],[54,164],[56,177],[66,188],[91,298],[82,320],[69,353],[67,380],[64,401],[70,424],[68,458],[64,468],[68,475],[76,505],[73,534],[65,574],[78,620],[77,664],[78,687],[71,716],[63,768],[60,805],[73,826],[56,851],[70,878],[50,898],[55,925],[53,940],[444,940],[463,887],[468,858],[468,832],[463,804],[451,776],[433,750],[424,720],[399,686],[372,654],[404,622],[437,583],[462,547],[494,490],[498,476],[495,463],[473,421],[441,372],[419,340],[382,293],[338,241],[307,207],[276,183],[254,158],[225,134],[201,121],[175,109],[147,98],[115,83],[109,84],[86,0]]
base=cv.fillPoly(np.zeros(rgb.shape[:2],np.uint8),[np.int32(pts)],255)
sam=cv.resize(cv.imread(str(p/'sam/mask.png'),0),(1672,941))[:,600:1120]
# Respect the outer contours above the wrist. Use the strand colours where the segmentation misses fine hair.
y,x=np.mgrid[:941,:520]
border=cv.morphologyEx(base,cv.MORPH_GRADIENT,np.ones((5,5),np.uint8))
a=base.astype('f')/255
k=(border>0)&(x>200)&(sam>75)
a[k]=.82*a[k]+.18*sam[k]/255
a=cv.GaussianBlur(a,(0,0),.82)
b,g,r=cv.split(rgb.astype('f'))
zone=(y>290)&(y<840)&(x<105)&(x>np.interp(y,[290,355,431,471,520,605,720,840],[74,48,54,54,44,34,42,36]))
grad=np.clip((r-b+1)/37,0,1)*np.clip((r-49)/38,0,1)
alpha=np.clip((r-44)/93,0,1)*.9
a[zone]=np.maximum(a[zone],np.maximum(alpha,grad)[zone])
# Decontaminate near-transparent edges against the dark wall.
edge=(a>.01)&(a<.95)&zone
rgb[edge]=np.clip((rgb[edge].astype('f')-np.array([46,34,37]))/np.maximum(a[edge,None],.46)+np.array([46,34,37]),0,255)
im=np.dstack((rgb,np.uint8(a*255+.5)))
cv.imwrite(str(p/'cast.png'),im)
# Extend just the top of the wooden handle for the camera's overscan.
yy,xx=np.mgrid[-210:941,:520].astype('f')
xx-=np.minimum(yy,0)*.252
dst=cv.remap(im,xx,np.maximum(yy,0),cv.INTER_LINEAR)
cv.imwrite(str(p/'cast_uv.png'),dst)

