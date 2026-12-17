from PIL import Image
import numpy as np, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot03_gallery_v09'
work=root/'02_processed/shot03_hand_v09'
a=np.array(list(json.loads((work/'contact.json').read_text()).values()))
im=Image.open(work/'portrait_v09.png').getchannel('A')
alpha=np.asarray(im)[(a[:,:,3]*5504/1200).astype(int),(a[:,:,2]*8256/1800).astype(int)]
print(alpha.min(),a[:,:,4].min())
report=dict(frames=len(a),projected_points=int(alpha.size),minimum_alpha=int(alpha.min()),depth_min=float(a[:,:,4].min()))
(work/'audit.json').write_text(json.dumps(report,indent=2))
assert alpha.min()==255 and report['depth_min']>0
board=Image.new('RGB',(1600,640))
for j,d in enumerate([out.parent/'shot03_gallery_v06',out]):
    with Image.open(d/'key/f0674.png') as f:
        assert f.size==(3840,2160)
        crop=f.crop((1360,1180,2160,1820)).convert('RGB')
        crop.save(work/('before.png' if j==0 else 'after.png'))
        board.paste(crop,(j*800,0))
board.save(out/'compare.png')

