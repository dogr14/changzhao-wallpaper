from pathlib import Path
import cv2 as cv,numpy as np,json,shutil
root=Path(__file__).resolve().parents[1]
v=root/'05_render/preview/shot03_gallery_v08'
old=v.parent/'shot03_gallery_v07'
tr=json.loads((root/'02_processed/shot03_hand_v05/motion.json').read_text())
sheets=[];diffs=[]
for f in range(565,746):
    name=f'f{f:04}.png'
    x,y,_=tr[str(f)]['back']
    l=max(int(x)-74,0);r=min(int(x)+72,1280);t=int(y)-65;b=int(y)+76
    if l>=r or f>=738:
        shutil.copyfile(old/'clip'/name,v/'clip'/name);continue
    buf=cv.imread(str(old/'clip'/name),-1)
    src=cv.imread(str(v/'window'/name),-1)[t:b,l:r]
    assert src.shape==buf[t:b,l:r].shape
    yy,xx=np.mgrid[t:b,l:r]
    alpha=np.clip(np.minimum(73-np.abs(xx-x),68-np.abs(yy-y-5))/20,0,1)
    if np.any((src[:,:,3]<255)&(alpha>0)):raise RuntimeError(f)
    region=buf[t:b,l:r]
    delta=(src.astype('f')-region)*(alpha*alpha*(3-2*alpha))[:,:,None]
    diffs.append([f,int(np.max(np.abs(delta)))])
    region[:]=np.rint(region+delta).astype('uint8')
    if np.abs(delta).max()<=2:shutil.copyfile(old/'clip'/name,v/'clip'/name)
    else:cv.imwrite(str(v/'clip'/name),buf,[cv.IMWRITE_PNG_COMPRESSION,2])
    if f in [585,600,615,635,655,674,690,706,719,726,732,735]:
        piece=cv.getRectSubPix(buf[:,:,:3],(144,114),(x+6,y+5))
        sheets.append(cv.resize(piece,(288,228),interpolation=cv.INTER_CUBIC))
cv.imwrite(str(v/'contact_sheet.png'),np.vstack([np.hstack(sheets[n:n+4]) for n in [0,4,8]]))
print(diffs[:10],diffs[-6:])
