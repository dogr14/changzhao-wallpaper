"""Compare perpendicular silhouette widths in the final camera, independent of colour or display scale."""
from pathlib import Path
import numpy as np, cv2 as cv, json
from PIL import Image, ImageFont, ImageDraw
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/shot03_hand_v05'
prev=root/'05_render/preview'
out=prev/'shot03_gallery_v05'
grid=np.load(work/'camera.npy').astype(np.float64)
grid[:,:,:2]*=grid[:,:,2:]
def project(uv):
    ij=(uv-[389,1200])*[160/963,-198/1200]
    i,j=ij.astype(int).T
    u,v=(ij-ij.astype(int)).T[:,:,None]
    q=(grid[j,i]*(1-u)+grid[j,i+1]*u)*(1-v)+(grid[j+1,i]*(1-u)+grid[j+1,i+1]*u)*v
    return q[:,:2]/q[:,2:]
def width(profile,xy,d):
    distance=np.linspace(-123,123,2461)
    target=np.float64(xy)+distance[:,None]*np.array(d)/np.linalg.norm(d)
    uv=(target-[182,314])/1.8+[390,830]
    for _ in range(6):
        uv+=(target-project(uv))/1.8
    assert np.max(abs(project(uv)-target))<.005
    m=((uv*(8256/1800)-.5)-[1785,2900]).astype(np.float32)
    vals=cv.remap(profile,m[:,0].copy(),m[:,1].copy(),cv.INTER_LINEAR).ravel()
    mid=1230
    assert vals[mid]>127
    a=np.where(vals[:mid]<128)[0][-1];b=mid+np.where(vals[mid:]<128)[0][0]
    return round(distance[b]-distance[a]-.1,1)
cuts={'palm':[(344,320),(0,1)],'wrist':[(463,268),(.53,1)],'forearm':[(530,227),(.56,1)]}
data={'frame':674,'scale':'3840 x 2160 projected silhouette, alpha >= 128, pixels','origin':[1360,1180],'sections':{}}
for name,(xy,d) in cuts.items():
    data['sections'][name]={'sample':xy,'axis':d}
board=Image.new('RGB',(1600,806),'#16131b')
draw=ImageDraw.Draw(board)
font=lambda n,b=False:ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n)
for idx,(ver,title,color) in enumerate([('v04','V0.4    上一版','#d4cbd4'),('v05','V0.5    调整后','#ffd194')]):
    with Image.open(root/f'02_processed/shot03_hand_{ver}/portrait_{ver}.png') as im:
        alpha=np.asarray(im.crop((1785,2900,3300,4400)))[:,:,3]
    for key,(xy,d) in cuts.items():
        data['sections'][key][ver]=width(alpha,xy,d)
    left=18+idx*790
    draw.text((left+3,16),title,font=font(26,True),fill=color)
    draw.text((left+770,22),'第 674 帧    /    双手比例',font=font(18),anchor='ra',fill='#beafbc')
    with Image.open(prev/f'shot03_gallery_{ver}/key/f0674.png') as im:
        patch=im.crop((1464,312,3012,1752)).convert('RGB').resize((774,720),Image.Resampling.LANCZOS)
        board.paste(patch,(left,65))
for s in data['sections'].values():s['percent']=round((s['v05']/s['v04']-1)*100,1)
print(data)
board.save(out/'proportion_compare.png')
(work/'proportions.json').write_text(json.dumps(data,indent=2))


