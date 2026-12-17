import bpy as b,sys,json,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=root/'02_processed/dojo_cast_v05'
out=root/'05_render/preview/two_act_loop_v05'
s=b.context.scene;s.frame_set(310)
actor=b.data.objects['Raised portrait | full sensor']
grid=np.load(root/'02_processed/dojo_return_v03/grid.npy').reshape(-1,3)
mesh=actor.data
uv=mesh.uv_layers.new(name='Silver | frame 310')
coords=np.array([((x*1672/1280-600)/520,1-(y*941/720+210)/1151) for x,y,z in grid],dtype='f')
ids=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',ids)
uv.data.foreach_set('uv',coords[ids].ravel())
# Flatten only the excess depth of the bangs at the registration view, preserving projection.
from mathutils import Vector
origin=actor.matrix_world.inverted()@s.camera.matrix_world.translation
for i,(x,y,z) in enumerate(grid):
 weight=np.exp(-((x-661)/112)**4-((y-270)/118)**4)*.71
 if weight<.001:continue
 for k in mesh.shape_keys.key_blocks:
    v=k.data[i];v.co=origin+(v.co-origin)*(1+weight*(1.427-z)/z)
m=b.data.materials.new('Silver | source cast')
m.use_nodes=True;m.cycles.emission_sampling='NONE'
nt=m.node_tree;nt.nodes.clear()
def add(kind,x,y):
 n=nt.nodes.new('ShaderNode'+kind);n.location=(x,y);return n
link=nt.links.new
u=add('UVMap',-910,240);u.uv_map=uv.name
tex=add('TexImage',-680,240);tex.image=b.data.images.load(str(p/'cast_uv.png'));tex.image.pack()
tex.extension='CLIP';tex.interpolation='Linear';link(u.outputs[0],tex.inputs[0])
em=add('Emission',-220,220);link(tex.outputs[0],em.inputs[0])
for f,v in [(241,.35),(250,.91),(264,1.08),(310,1.03),(339,.81),(356,.66),(388,1.04),(407,1.11),(431,.93),(448,.82),(466,.62)]:
 em.inputs[1].default_value=v;em.inputs[1].keyframe_insert(data_path='default_value',frame=f)
bs=add('BsdfDiffuse',-220,0)
mul=add('VectorMath',-375,-145);mul.operation='MULTIPLY';mul.inputs[1].default_value=(.165,.125,.105)
link(tex.outputs[0],mul.inputs[0]);link(mul.outputs[0],bs.inputs[0])
a=add('AddShader',15,140);link(em.outputs[0],a.inputs[0]);link(bs.outputs[0],a.inputs[1])
mix=add('MixShader',250,270);link(tex.outputs[1],mix.inputs[0]);link(add('BsdfTransparent',0,380).outputs[0],mix.inputs[1]);link(a.outputs[0],mix.inputs[2])
link(mix.outputs[0],add('OutputMaterial',480,270).inputs[0])
mesh.materials[0]=m
s.name='02 | Silver strands'
s.render.filepath='//../../05_render/preview/two_act_loop_v05/raw/f'
b.ops.outliner.orphans_purge(do_recursive=True)
pref=b.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.refresh_devices()
for dev in pref.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU';s.cycles.denoiser='OPTIX';s.render.use_persistent_data=True
s.cycles.filter_width=1.05
mode=sys.argv[-1]
if mode=='batch':
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot02_silver_v07.blend'),compress=True)
s.render.use_border=True;s.render.use_crop_to_border=True
s.cycles.samples=18 if mode=='batch' else 10
for f in (range(241,475) if mode=='batch' else [263,310,439,455]):
 s.frame_set(f)
 x,y,z=s.camera.location
 cx=round(640+(.011-x)*1050/(1.44+z))
 s.render.border_min_x=(cx-264+.05)/1280;s.render.border_max_x=(cx+264+.05)/1280
 s.render.border_min_y=0;s.render.border_max_y=1
 s.render.filepath=str(out/mode/f'f{f:04}.png')
 b.ops.render.render(write_still=True)

