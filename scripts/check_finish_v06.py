"""Read evaluated portrait meshes and the camera for the 1080p focus pass."""
import bpy as b, numpy as np, json, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v06'
s=b.context.scene
c=s.camera
forest=s.frame_start==1
assert s.render.resolution_x==1920 and s.render.resolution_y==1080 and not s.render.use_border
img=b.data.images['portrait.png' if forest else 'cast_uv.png']
if not forest:
 for media,path in [(img,root/'02_processed/dojo_cast_v05/cast_uv.png'), (b.data.images['Lantern | opening exposure'],out/'raw/f0001.png')]:
    assert hashlib.sha256(media.packed_file.data).digest()==hashlib.sha256(path.read_bytes()).digest()
mat=b.data.materials['Portrait | RGB + relight lobe' if forest else 'Silver | source cast']
actors=[o for o in s.objects if o.type=='MESH' and mat in list(o.data.materials)]
assert actors
reference=json.loads((out.parent/('two_act_loop_v03/stone_check.json' if forest else 'two_act_loop_v05/dusk_check.json')).read_text())
# Export UVs once. Sample the alpha channel outside Blender to keep memory use low.
uvs=[]
for o in actors:
 me=o.data
 uv=me.uv_layers.active if forest else me.uv_layers['Silver | frame 310']
 idx=np.empty(len(me.loops),np.int32)
 me.loops.foreach_get('vertex_index',idx)
 samples=np.empty((len(idx),2),np.float32)
 uv.data.foreach_get('uv',samples.ravel())
 coords=np.zeros((len(me.vertices),2),np.float32)
 coords[idx]=samples
 coords[:,1]=1-coords[:,1]
 uvs.append(coords)
 print(o.name, len(me.vertices),coords.min(0),coords.max(0))
uv=np.concatenate(uvs)
frames=[]
report={}
for f in range(s.frame_start,s.frame_end+1):
 s.frame_set(f)
 dg=b.context.evaluated_depsgraph_get()
 cam=c.evaluated_get(dg)
 proj=cam.calc_matrix_camera(dg,x=1920,y=1080)@cam.matrix_world.inverted()
 pos=[]
 for o,t in zip(actors,uvs):
    obj=o.evaluated_get(dg)
    m=np.array(proj@obj.matrix_world,np.float32)
    assert len(obj.data.vertices)==len(t)
    v=np.empty((len(t),3),np.float32)
    obj.data.vertices.foreach_get('co',v.ravel())
    q=v@m[:,:3].T+m[:,3]
    p=np.rint((q[:,:2]/q[:,3:]*[1,-1]+1)*[240,135])
    pos.append(p.astype(np.int16))
 frames.append(np.concatenate(pos))
 old=reference[str(f)]
 d=c.data.dof
 report[f]={'camera':list(c.location),'focus_m':d.focus_distance,'aperture':d.aperture_fstop}
 assert max(abs(a-b) for a,b in zip(c.location,old['camera']))<1.e-5 and abs(d.focus_distance-old['focus_m'])<1.e-5
stem=out/('forest' if forest else 'hall')
np.savez(stem.with_suffix('.npz'),uv=uv,frames=np.array(frames))
stem.with_suffix('.json').write_text(json.dumps(report,indent=1))
print(s.name, len(frames),'frames OK')

