"""Blender/Cycles offline atlas pass, tile-stable in plate UV. No change to the original plates."""
import bpy as b
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
out=root/'04_blender/assets/shot01/atlas_v05'
out.mkdir(exist_ok=True,parents=True)
assert b.app.background
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.render.resolution_x,s.render.resolution_y=3344,1882
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='16'
s.render.dither_intensity=0
s.view_settings.view_transform='Standard'
s.cycles.use_auto_tile=True
s.cycles.tile_size=1024
s.cycles.use_denoising=False
s.cycles.samples=4
s.cycles.use_adaptive_sampling=False
s.cycles.pixel_filter_type='BOX'
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
b.ops.object.camera_add(location=(0,0,2))
s.camera=b.context.object
s.camera.data.type='ORTHO'
s.camera.data.ortho_scale=2
b.ops.mesh.primitive_plane_add(size=2)
o=b.context.object
o.scale.y=941/1672
m=b.data.materials.new('Forest | wet mineral detail')
m.use_nodes=True
o.data.materials.append(m)
nt=m.node_tree
nt.nodes.clear()
def N(name,*args,op=None):
    n=nt.nodes.new('ShaderNode'+name)
    if op:n.operation=op
    for idx,v in enumerate(args):
        if isinstance(v,b.types.NodeSocket):nt.links.new(v,n.inputs[idx])
        elif v is not None:n.inputs[idx].default_value=v
    return n
def V(op,a,c):return N('VectorMath',a,c,op=op).outputs[0]
def F(op,a,c):return N('Math',a,c,op=op).outputs[0]
uv=N('TexCoord').outputs['UV']
parts=N('SeparateXYZ',uv).outputs
sources=[]
def sample(st):
    tex=N('TexImage',st)
    tex.extension='EXTEND'
    tex.interpolation='Linear'
    sources.append(tex)
    return tex.outputs[0]
base=sample(uv)
# The derivative taps use continuous plate UV, including the 1.2 px border across tiles.
corners=[sample(V('ADD',uv,(x*1.2/1672,y*1.2/941,0))) for x,y in ((-1,0),(1,0),(0,-1),(0,1))]
avg=V('MULTIPLY',V('ADD',V('ADD',*corners[:2]),V('ADD',*corners[2:])),(.25,)*3)
# Bound the high pass in linear light so a wet highlight does not punch out dark tree edges.
delta=V('SUBTRACT',base,avg)
limit=V('MULTIPLY',base,(.52,)*3)
delta=V('MAXIMUM',delta,V('MULTIPLY',limit,(-1,)*3))
sharpened=V('ADD',base,V('MULTIPLY',delta,(.39,)*3))
def grain(scale,stretch):
    n=N('TexNoise',V('MULTIPLY',uv,stretch))
    n.inputs['Scale'].default_value=scale
    n.inputs['Detail'].default_value=2.5
    n.inputs['Roughness'].default_value=.58
    return F('SUBTRACT',n.outputs[0],.5)
stone=grain(1320,(1,.44,1))
bark=grain(1550,(1,.112,1))
# Texture is attenuated in the canopy, at its strongest on the lower mineral surfaces.
mix=N('MapRange',parts[1],.18,.72,0,1).outputs[0]
grain=F('ADD',F('MULTIPLY',stone,F('SUBTRACT',.40,F('MULTIPLY',mix,.31))),F('MULTIPLY',bark,F('MULTIPLY',mix,.17)))
scale=N('VectorMath',sharpened,None,None,F('ADD',grain,1),op='SCALE')
e=N('Emission',scale.outputs[0])
N('OutputMaterial',e.outputs[0])
report={}
for tag in ['A1','A2']:
    im=b.data.images.load(str(root/'03_diffusion/chinju_r1'/(tag+'.png')))
    assert tuple(im.size)==(1672,941)
    for node in sources:node.image=im
    s.render.filepath=str(out/(tag+'_wet.png'))
    b.ops.render.render(write_still=True)
    report[tag]=dict(input=list(im.size),texture=[3344,1882],channel_bits=16,tile_px=s.cycles.tile_size,tiles=[4,2],samples=s.cycles.samples)
(out/'atlas.json').write_text(json.dumps(report,indent=2))
print(report)
