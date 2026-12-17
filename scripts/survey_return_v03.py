from pathlib import Path
import bpy as b,numpy as np
from bpy_extras.object_utils import world_to_camera_view
s=b.context.scene;cam=s.camera
print(s.name,s.frame_start,s.frame_end,s.cycles.samples,s.render.resolution_x,s.render.resolution_percentage,cam.data.lens,cam.data.sensor_width,s.render.use_motion_blur)
if s.frame_start<200:
 for f in [1,16,35,50,65,85]:
    s.frame_set(f)
    print(f,list(cam.location),list(cam.rotation_euler),cam.data.dof.focus_distance,cam.data.dof.aperture_fstop)
 for o in s.objects:
    if o.name.startswith('Toro |') or o.name.startswith('Lantern |'):print(o.name,tuple(round(x,4) for x in o.matrix_world.translation),list(o.dimensions))
 for c in s.collection.children:print(c.name,len(c.objects))
else:
 s.frame_set(310)
 a=b.data.objects['Raised portrait | full sensor']
 g=a.evaluated_get(b.context.evaluated_depsgraph_get()).data
 m=a.data.materials[0]
 for n in m.node_tree.nodes:print(n.name,n.label,n.type,n.image.name if n.type=='TEX_IMAGE' else '')
 vals=[]
 for v in g.vertices:
    p=world_to_camera_view(s,cam,a.matrix_world@v.co)
    vals.append([1280*p.x,720*(1-p.y),p.z])
 np.save(str(Path(__file__).resolve().parents[1]/'02_processed/dojo_return_v03/grid.npy'),np.array(vals).reshape(267,149,3))
 print([x.name for x in b.data.materials if 'paper' in x.name.lower() or 'camellia' in x.name.lower()])
 print(cam.data.dof.focus_distance,cam.data.dof.aperture_fstop)
