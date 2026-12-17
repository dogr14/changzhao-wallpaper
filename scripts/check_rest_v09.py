from pathlib import Path
import bpy as b, numpy as np, hashlib,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
s=b.context.scene;data=root/'02_processed/shot03_hand_v09'
assert Path(b.data.filepath).name=='shot03_rest_v09.blend'
for name in ['portrait_v09.png','shade09.png','sun09.png']:
    img=b.data.images[name]
    assert hashlib.sha256(img.packed_file.data).digest()==hashlib.sha256((data/name).read_bytes()).digest()
assert all(i.packed_file for i in b.data.images if i.source=='FILE' and i.users)
obj=b.data.objects['Gallery | hand registration']
actor=b.data.objects['03 | Silver ponytail and silk']
def proj(q):
    p=world_to_camera_view(s,s.camera,q)
    return np.array([p.x*1280,(1-p.y)*720,p.z])
def point(x,y):
    i=(x-389)*160/963;j=(1-y/1200)*198
    k=int(j)*161+int(i)
    a=g.vertices[k].co
    return proj(actor.matrix_world@(a+(g.vertices[k+1].co-a)*(i%1)+(g.vertices[k+161].co-a)*(j%1)))
checks={}
for f in range(565,746):
    s.frame_set(f)
    g=actor.evaluated_get(b.context.evaluated_depsgraph_get()).data
    c=point(480,830)
    e1=point(490,830)-c;e2=point(480,840)-c
    pts=[]
    for x in [-23,0,23]:
        p=proj(obj.matrix_world@Vector((x,16+0.35*x,24)))
        u,v=np.linalg.solve(np.array([e1[:2],e2[:2]]).T,(p-c)[:2])
        pts.append([*p[:2],480+10*u,830+10*v,p[2]-c[2]-e1[2]*u-e2[2]*v])
    checks[f]=pts
a=np.array(list(checks.values()))
print('Anchor',checks[674], 'ranges',a.min((0,1)),a.max((0,1)))
(data/'contact.json').write_text(json.dumps(checks))


