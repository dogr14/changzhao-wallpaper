"""Build a separate v04 handoff from the packed v03 layout."""
from pathlib import Path
import bpy as b
import math,json
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
s=b.context.scene
assert b.app.background and Path(b.data.filepath).name=='shot01_maple_v03.blend'
s.name='01 | Maple to empty bridge'
dest=root/'05_render/preview/shot01_bridge'
dest.mkdir(parents=True,exist_ok=True)
s.render.filepath='//../../05_render/preview/shot01_bridge/motion_'
# Retire the pose asset from this scene, including its packed texture.
pose=b.data.collections['10 | Reverse pose test']
for o in list(pose.objects):b.data.objects.remove(o,do_unlink=True)
b.data.collections.remove(pose)
b.ops.outliner.orphans_purge(do_recursive=True)
assert not any('shot02_test' in im.filepath for im in b.data.images)
bridge=b.data.collections.new('10 | Empty bridge - replaceable')
s.collection.children.link(bridge)
cam=s.camera
def key(o,prop,f,v):
    setattr(o,prop,v)
    o.keyframe_insert(data_path=prop,frame=f)
def cut(o,second):
    for f,hidden in [(1,second),(240,second),(241,not second),(294,not second)]:
        key(o,'hide_render',f,hidden)
        key(o,'hide_viewport',f,hidden)
for c in s.collection.children:
    if c.name[:2] in ('03','04','05','06','07'):
        for o in c.objects:
            if o.type in ('MESH','LIGHT'):cut(o,False)
# A single projection divided by the top rail, with different ranges for the bridge and trees.
s.frame_set(241)
origin=cam.location.copy()
K=cam.data.sensor_width/cam.data.lens
for f,x,y,z in [(241,0,0,0),(265,-.031,-.005,-.108),(294,-.077,-.011,-.267)]:
    key(cam,'location',f,origin+Vector((x,y,z)))
for f,d,ap in [(245,.33,4.2),(250,1.65,2.3),(258,3.9,2.1),(294,4.8,2.35)]:
    key(cam.data.dof,'focus_distance',f,d)
    key(cam.data.dof,'aperture_fstop',f,ap)
mat=b.data.materials.new('Moonlight | A2 projection')
mat.use_nodes=True
t=mat.node_tree
t.nodes.clear()
def node(name,x):
    q=t.nodes.new('ShaderNode'+name)
    q.location=(x,0)
    return q
image=node('TexImage',-690)
image.image=b.data.images.load(str(root/'03_diffusion/chinju_r1/A2.png'))
image.extension='EXTEND'
tint=node('VectorMath',-330)
tint.operation='MULTIPLY'
tint.inputs[1].default_value=(.75,.94,1.26)
t.links.new(image.outputs[0],tint.inputs[0])
em=node('Emission',-50)
t.links.new(tint.outputs[0],em.inputs[0])
t.links.new(em.outputs[0],node('OutputMaterial',230).inputs[0])
for f,v in [(241,.29),(248,.78),(258,1.14),(279,1.02),(294,1.06)]:
    key(em.inputs[1],'default_value',f,v)
mat.cycles.emission_sampling='NONE'
def grid():
    nx,ny=174,100
    xyz=[];uv=[];faces=[]
    for j in range(ny+1):
        v=j/ny
        for i in range(nx+1):
            u=i/nx
            # Near right balustrade, receding planks and the drop to the ravine.
            line=.327+.58*(u-.383)
            ground=1/(.103+max(0,v-.315)*.70)
            rail=1/(.146+.875*max(0,u-.386))
            mix=(1/(1+math.exp(-50*(v-line))))/(1+math.exp(-47*(u-.39)))
            creek=1/(1+math.exp(-35*(u-.48)))
            far=ground*(1-creek)+(9.71-6.8*max(v-.33,0))*creek
            d=far*(1-mix)+rail*mix
            xyz.append(origin+Vector(((u-.5)*1.073*K*d,(.5-v)*1.073*K*d*9/16,-d)))
            uv.append((u,1-v))
            if i*j:
                k=j*(nx+1)+i
                faces.append((k-nx-2,k-1,k,k-nx-1))
    me=b.data.meshes.new('A2 | bridge projection')
    me.from_pydata(xyz,[],faces)
    layer=me.uv_layers.new()
    for loop in me.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
    me.materials.append(mat)
    o=b.data.objects.new('A2 | empty ravine and bridge',me)
    bridge.objects.link(o)
    cut(o,True)
    return o
landing=grid()
for m in s.timeline_markers:
    if m.frame==241:m.name='Cut | empty bridge'
    if m.frame==258:m.name='Focus | bridge'
actor=b.data.objects['DSC_2469 | hand-fit relief']
for f in range(240,295):
    s.frame_set(f)
    assert actor.hide_render==(f>240) and landing.hide_render==(f<=240)
    if f>240:
        assert not any(o.type=='MESH' and not o.hide_render for o in s.objects
                       if o!=landing and not o.name.startswith(('Acer |','Momiji | falling')))
s.frame_set(1)
b.ops.file.pack_all()
packed=[p.filepath for p in b.data.images if p.packed_file]
(dest/'scene.json').write_text(json.dumps(dict(packed=packed,cut=241,empty_frames=54),indent=2))
b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot01_bridge_v04.blend'))
print(packed)
