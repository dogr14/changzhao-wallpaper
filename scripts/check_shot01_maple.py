"""Check real animated positions against the projected eyes before the solo."""
from pathlib import Path
import json
import bpy as b
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=b.context.scene
assert b.app.background and s.name=='01 | Maple descent'
out=Path(__file__).resolve().parents[1]/'05_render/preview/shot01_leaves'
actor=b.data.objects['DSC_2469 | hand-fit relief']
leaves=[o for o in s.objects if o.name.startswith('Acer | ')]
def xyz(x,y):
    return actor.data.vertices[round((y-48)/(5504/6-48)*220)*199+round((x-300)/794*198)].co
eyes=[xyz(748,324),xyz(833,305)]
def project(v):
    x,y,z=world_to_camera_view(s,s.camera,v)
    return x,1-y,z
possible=[]
solo=[]
for f in range(1,241):
    s.frame_set(f)
    e=[project(point) for point in eyes]
    for o in leaves:
        u,v,d=project(o.matrix_world.translation)
        if u<-.2 or u>1.2 or v<-.25 or v>1.25:continue
        if f>=208 and -.07<u<1.07 and -.1<v<1.1:solo.append((f,o.name))
        for x,y,z in e:
            if d>z+.08 or abs(u-x)>.11 or abs(v-y)>.18:continue
            verts=[project(o.matrix_world@p.co) for p in o.data.vertices]
            xs,ys,_=zip(*verts)
            if min(xs)<x+.014 and max(xs)>x-.014 and min(ys)<y+.015 and max(ys)>y-.015:
                possible.append((f,o.name))
report=dict(ambient=len(leaves),possible_eye_overlaps=possible,other_leaves_in_solo=solo)
(out/'paths.json').write_text(json.dumps(report,indent=2))
print(report)
