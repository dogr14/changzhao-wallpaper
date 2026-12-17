from pathlib import Path
import bpy as b,json
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v04'
s=b.context.scene
c=s.camera
stone=s.frame_start==1
report={}
if stone:
 target=b.data.objects['Toro | light chamber']
 assert b.data.objects.get('Forest | left return behind post')
else:
 old=json.loads((out.parent/'two_act_loop_v02/camera.json').read_text())['after']
 assert all(b.data.images[name].packed_file for name in ['dusk.png','spill.png','f0001.png','uv_face.png','face_gain.png','portrait.png'])
import hashlib
for n in ('uv_face.png','face_gain.png'):
 assert hashlib.sha256(b.data.images[n].packed_file.data).digest()==hashlib.sha256((root/'02_processed/dojo_face_v04'/n).read_bytes()).digest()
assert hashlib.sha256(b.data.images['portrait.png'].packed_file.data).digest()==hashlib.sha256((root/'02_processed/shot02_test/portrait.png').read_bytes()).digest()
ref=json.loads((out.parent/'two_act_loop_v03/dusk_check.json').read_text())
for f in range(s.frame_start,s.frame_end+1):
 s.frame_set(f)
 p=list(c.location)
 item={'camera':p,'focus_m':c.data.dof.focus_distance,'aperture':c.data.dof.aperture_fstop}
 if stone:
    assert c.data.lens==35 and c.location.z>-.672
    bb=[world_to_camera_view(s,c,target.matrix_world@v.co) for v in target.data.vertices]
    item['chamber_width_px']=(max(v.x for v in bb)-min(v.x for v in bb))*1280
 else:
    assert max(abs(q-r) for q,r in zip(p,old[str(f)]))<1e-6
 assert ref[str(f)]==item
 report[f]=item
if stone:
 print([round(report[f]['chamber_width_px']) for f in [1,15,30,45,58]])
else:
 print([report[f]['camera'][0] for f in [407,408,409]])
print(s.name,len(report))
(out/('stone_check.json' if stone else 'dusk_check.json')).write_text(json.dumps(report,indent=1))
