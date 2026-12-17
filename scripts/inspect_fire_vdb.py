"""Measure the actual active flame bounds. Ignore the smoke part of the volume."""
import bpy as b
from pathlib import Path
root=Path(__file__).resolve().parents[1]
base=root/'04_blender/assets/shot02_fire'
for kind in ['Simple','Camp']:
    for frame in (0,15,46,76,99):
        f=base/('Fire_01/embergen_fire_a_%d.vdb'%frame if kind=='Simple' else 'camp/smallCampfire_%04d.vdb'%frame)
        vol=b.data.volumes.new(kind)
        vol.filepath=str(f)
        vo=b.data.objects.new(kind,vol)
        b.context.scene.collection.objects.link(vo)
        vol.grids.load()
        proxy=b.data.objects.new('Test',b.data.meshes.new('Proxy'))
        b.context.scene.collection.objects.link(proxy)
        m=proxy.modifiers.new('Carrier','VOLUME_TO_MESH')
        m.object=vo
        m.grid_name='flames'
        shapes=[]
        for t in (.002,.10,.5,1.,3.,10.):
            m.threshold=t
            b.context.view_layer.update()
            e=proxy.evaluated_get(b.context.evaluated_depsgraph_get())
            if not len(e.data.vertices):break
            shapes.append((t,[round(x,1) for x in e.bound_box[0]],[round(x,1) for x in e.bound_box[6]]))
        print(kind,frame,shapes)
        b.data.objects.remove(proxy,do_unlink=True)
        b.data.objects.remove(vo,do_unlink=True)
