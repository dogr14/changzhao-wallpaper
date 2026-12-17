"""Hold camera and light fixed; change ONLY the advection shader inputs to test the two water passes."""
import bpy as b
from pathlib import Path
from mathutils import Vector
s=b.context.scene
assert b.app.background and s.name=='01 | After rain'
out=Path(__file__).resolve().parents[1]/'05_render/preview/shot01_detail/water'
out.mkdir(parents=True,exist_ok=True)
for c in s.collection.children:
    if c.name[:2] in {'02','03','04','08','09'}:c.hide_render=True
s.camera.data.dof.use_dof=False
s.render.use_motion_blur=False
s.render.use_compositing=False
s.render.dither_intensity=0
s.render.resolution_x,s.render.resolution_y=1280,720
s.render.resolution_percentage=100
s.render.use_persistent_data=True
s.cycles.use_animated_seed=False
s.cycles.use_denoising=False
s.cycles.use_adaptive_sampling=False
s.cycles.samples=12
s.cycles.seed=423
preferences=b.context.preferences.addons['cycles'].preferences
preferences.compute_device_type='OPTIX'
preferences.refresh_devices()
for d in preferences.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU' if any(d.use for d in preferences.devices) else 'CPU'
for f,tag,names in [(168,'A1',['Path | return light','Creek | return light']),(280,'A2',['Moonlight | A2 projection'])]:
    s.frame_set(f)
    drifts=[]
    for name in names:
        nt=b.data.materials[name].node_tree
        for n in nt.nodes:
            if n.label.startswith('Downstream'):
                socket=n.inputs[1]
                start=Vector(socket.default_value)
                anim=nt.animation_data
                curves=anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
                paths=sorted([c for c in curves if c.data_path==socket.path_from_id('default_value')],key=lambda c:c.array_index)
                assert len(paths)==3
                end=Vector(c.evaluate(f+10) for c in paths)
                assert (end-start).length>.001
                for c in paths:c.mute=True
                drifts.append((socket,start,end))
    assert len(drifts)==len(names)*2
    for step in [0,1]:
        for sock,x0,x1 in drifts:sock.default_value=(x0,x1)[step]
        s.render.filepath=str(out/f'{tag}_{step}.png')
        b.ops.render.render(write_still=True)
        print(tag,step,[tuple(round(a,3) for a in di[0].default_value) for di in drifts])
