"""Bake diffuse gain, amber bounce and sky radiance from the chosen plate to portrait UVs."""
from pathlib import Path
import numpy as np,cv2 as cv
from PIL import Image
root=Path(__file__).resolve().parents[1]
src=root/'03_diffusion/dojo_return_v03'
work=root/'02_processed/dojo_return_v03'
grid=np.load(work/'grid.npy').astype('f')
cv.setNumThreads(4)
# Work only in the occupied part of the portrait UV. Lighting changes much more slowly than the photo.
x0,x1=750,2050
y,x=np.mgrid[0:1835,x0:x1].astype('f')+.5
i=(x/2-398)*148/612
j=(y/2+200)*266/(200+5504/6)
X,Y,Z=cv.split(cv.remap(grid,i,j,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE))
def sample(name):
 a=cv.imread(str(src/name))[:,:,::-1].astype('f')
 a=cv.resize(a,(1280,720),interpolation=cv.INTER_AREA)
 a=cv.GaussianBlur(a,(0,0),15)
 return cv.remap(a,X-.5,Y-.5,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
a=sample('base.png');b=sample('target.png')
def gauss(cx,cy,sx,sy):return np.exp(-((X-cx)/sx)**2-((Y-cy)/sy)**2)
def vec(t):return t[:,:,None]
ratio=np.clip((b+18)/(a+18),.39,1.3)
face=gauss(664,370,71,82)
gain=ratio**1.77*np.array([.97,.975,1.06],'f')
gain+=vec(face)*[.083,.071,.073]
gain=np.clip(gain,.245,1.20)
# Crescent-shaped grazing light uses edge distances in undistorted portrait coordinates.
with Image.open(root/'02_processed/shot02_test/portrait.png') as photo:
 alpha=np.asarray(photo.getchannel('A').resize((2752,1835),Image.Resampling.LANCZOS))[:,x0:x1].astype('f')/255
def shade(dx,dy,s):
 shifted=cv.warpAffine(alpha,np.array([[1,0,-dx],[0,1,-dy]],'f'),(alpha.shape[1],alpha.shape[0]),borderMode=cv.BORDER_REPLICATE)
 return 1-cv.GaussianBlur(shifted,(0,0),s)
fire=(.081*shade(-6,2,2)+.064*shade(-39,5,15))*(.32+.95*gauss(513,420,93,285)+.32*gauss(698,550,227,260))
fire*=.70+.45*gauss(535,375,79,210)+.15*np.sin(.132*X+.019*Y)
fire+=.010*gauss(730,537,155,151)
sky=(.143*shade(10,-7,3)+.07*shade(34,-16,11))*(.38+.61*gauss(788,234,140,182)+.56*gauss(675,281,103,85))
sky+=.014*gauss(754,224,163,151)+.008*gauss(738,397,125,206)
def write(name,a):
 out=np.zeros((1835,2752,3),np.uint16)
 out[:,x0:x1]=np.rint(np.clip(a[:,:,::-1],0,1)*65535).astype('uint16')
 cv.imwrite(str(work/(name+'.png')),out)
write('dusk',gain/2)
write('spill',np.stack((fire,sky,np.zeros_like(fire)),axis=2))

