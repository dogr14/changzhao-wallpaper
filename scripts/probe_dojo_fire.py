import bpy as b
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dojo_flame_lib import *
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.frame_start=241
s.frame_end=480
s.world=b.data.worlds.new('Night')
s.world.color=(.002,.003,.007)
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.002,.003,.007,1)
s.view_settings.view_transform='Standard'
configure(s,1000,480,9)
c=b.data.objects.new('Orthographic',b.data.cameras.new('Lens'))
s.collection.objects.link(c)
s.camera=c
c.data.type='ORTHO'
c.data.ortho_scale=1.05
c.location=(0,.212,2)
for kind,x,power in [('Camp',-.26,0.176),('Simple',.26,0.238)]:
    m=volume_material(kind,kind,power,0.018)
    o=add_volume(s.collection,kind,kind,m,(x,0,0),(.003,.003,.004) if kind=='Camp' else (.0029,.0029,.0033),index=0,sequence=True)
for f in [288,307]:
    s.frame_set(f)
    dg=b.context.evaluated_depsgraph_get()
    for o in s.objects:
        if o.type=='VOLUME':
            e=o.evaluated_get(dg)
            e.data.grids.load()
            print(f,o.name,e.data.grids.frame_filepath,e.dimensions[:],flush=True)
    render(s,'grid',f)



