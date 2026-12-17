"""Reopen the packed scene. Only the running background process is changed."""
import bpy as b, sys, json
from pathlib import Path
assert b.app.background
s=b.context.scene
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'05_render/preview/shot01_space'
arg=sys.argv[sys.argv.index('--')+1:]
mode,dev,width,spp=arg[:4]
frames=[int(x) for x in arg[4:]]
assert s.name=='01 | Under the maple'
assert all(i.packed_file for i in b.data.images if i.source=='FILE')
if dev!='CPU':
    prefs=b.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type=dev
    prefs.refresh_devices()
    for d in prefs.devices:d.use=(d.type==dev)
    print('RENDER',[(d.name,d.type) for d in prefs.devices if d.use])
    assert any(d.use for d in prefs.devices)
    s.cycles.device='GPU'
s.cycles.samples=int(spp)
s.cycles.use_denoising=int(spp)>=4
if dev=='OPTIX':s.cycles.denoiser='OPTIX'
s.cycles.use_adaptive_sampling=False
s.render.use_persistent_data=True
s.render.resolution_x=int(width)
s.render.resolution_y=round(int(width)*9/16)
if mode=='depth':
    # The Z pass contains the geometric depths of the reconstructed projection surfaces.
    for c in s.collection.children:
        if c.name.startswith('08'):c.hide_render=True
    s.camera=s.objects['Projection_35mm | locked']
    s.view_layers[0].use_pass_z=True
    s.view_layers[0].pass_alpha_threshold=.5
    s.view_settings.view_transform='Raw'
    s.render.dither_intensity=0
    s.render.image_settings.color_mode='BW'
    s.render.image_settings.color_depth='16'
    nt=s.compositing_node_group
    nt.nodes.clear()
    rl=nt.nodes.new('CompositorNodeRLayers')
    ma=nt.nodes.new('ShaderNodeMapRange')
    for i,val in enumerate((.45,10,1,0),1):ma.inputs[i].default_value=val
    nt.links.new(rl.outputs['Depth'],ma.inputs[0])
    nt.links.new(ma.outputs[0],nt.nodes.new('NodeGroupOutput').inputs[0])
if mode=='layers':
    # Independent, sharp camera-space passes for inspection. The blend holds the editable UVs.
    OUT=OUT/'layers'
    OUT.mkdir(exist_ok=True)
    s.frame_set(1)
    s.camera=s.objects['Projection_35mm | locked']
    s.render.use_compositing=False
    s.cycles.use_denoising=False
    sets={'01_forest':['Far woods and shrine'],'02_bank':['Stone retaining bank'],
        '03_path':['Path | receding stones'],'04_creek':['Creek | behind curb'],
        '05_post':['Vermilion | near post'],'06_lamp':[o.name for o in s.objects if o.name.startswith('Toro |')],
        '07_flowers':['Ajisai | near left'],'08_maple':['Momiji | near upper right'],
        '09_person':['DSC_2469 | hand-fit relief']}
    for tag,names in sets.items():
        for o in s.objects:
            if o.type=='MESH':o.hide_render=o.name not in names
        s.render.filepath=str(OUT/(tag+'.png'))
        b.ops.render.render(write_still=True)
    frames=[]
if mode=='clip':
    OUT=OUT/'clip'
    OUT.mkdir(exist_ok=True)
    frames=range(frames[0],frames[1]+1,frames[2])
if mode in ['plate','clean','portrait']:
    for c in s.collection.children:
        if c.name.startswith('08'):c.hide_render=True
        if mode in ('plate','clean') and c.name.startswith('02'):c.hide_render=True
        if mode=='clean' and c.name.startswith(('03','04')):c.hide_render=True
        if mode=='portrait' and c.name.startswith(('03','04','05','06')):c.hide_render=True
for f in frames:
    s.frame_set(f)
    name=f'{mode}_{f:04}.png'
    s.render.filepath=str(OUT/name)
    b.ops.render.render(write_still=True)
    if mode=='key' and f==168:
        lamp=b.data.objects['Lantern | amber key'].data
        ac=lamp.animation_data.action
        slot=lamp.animation_data.action_slot
        lamp.animation_data.action=None
        lamp.energy=0
        s.frame_set(f)
        b.context.view_layer.update()
        s.render.filepath=str(OUT/'off_0168.png')
        b.ops.render.render(write_still=True)
        lamp.animation_data.action=ac
        lamp.animation_data.action_slot=slot
        s.frame_set(f)

