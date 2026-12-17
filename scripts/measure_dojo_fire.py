"""Blender 5.3. Measure hot-region surface complexity, as a proxy for lamp modulation."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dojo_flame_lib import *
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.frame_start,s.frame_end=241,480
o=add_volume(s.collection,'Camp','sample',volume_material('sample','Camp',1,0),(0,0,0),(1,1,1),index=0,sequence=True)
d=o.data
d.frame_offset=-1
d.sequence_mode='REPEAT'
d.frame_start=241-19
for f in [241,421,422,423,480]:
    s.frame_set(f)
    e=o.evaluated_get(b.context.evaluated_depsgraph_get()).data
    e.grids.load()
    print(f,e.grids.frame_filepath,flush=True)
d.frame_start=241
p=b.data.objects.new('probe',b.data.meshes.new('volume outline'))
s.collection.objects.link(p)
m=p.modifiers.new('surface','VOLUME_TO_MESH')
m.object=o
m.grid_name='flames'
m.threshold=.29
import statistics
data=[]
for f in range(241,441):
    s.frame_set(f)
    dg=b.context.evaluated_depsgraph_get()
    e=p.evaluated_get(dg)
    data.append(len(e.data.vertices))
print(min(data),max(data),statistics.mean(data),data[:6],data[-6:])
(assets/'fire_surface.json').write_text(json.dumps(data))

