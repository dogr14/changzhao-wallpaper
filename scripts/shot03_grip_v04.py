"""Project the photographed relief to the repair canvas. V03 is always opened read-only."""
import bpy as b,sys,json,math
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/shot03_hand_v04'
out=root/'05_render/preview/shot03_gallery_v04'
s=b.context.scene;cam=s.camera
assert s.name=='03 | Original reference • dusk'
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0]
actor=b.data.objects['03 | Silver ponytail and silk']
s.frame_set(674)
if mode=='project':
    g=actor.evaluated_get(b.context.evaluated_depsgraph_get()).data
    p=[]
    for vert in g.vertices:
        q=world_to_camera_view(s,cam,actor.matrix_world@vert.co)
        p.append([q.x*3840-1360,(1-q.y)*2160-1180,q.z])
    grid=np.array(p,dtype=np.float32).reshape(199,161,3)
    np.save(str(work/'camera.npy'),grid)
    print('Camera map',grid.shape)
    m=actor.data.materials[0]
    for n in m.node_tree.nodes:
        if n.type in ('MIX_SHADER','TEX_IMAGE','RGB') or (n.type=='MATH' and n.operation=='MULTIPLY_ADD'):
            print(n.name,[k.links[0].from_node.name if k.is_linked else str(k.default_value) if hasattr(k,'default_value') else '-' for k in n.inputs[:3]],n.location[:])
    sys.exit(0)
# Only the source texture in the existing relief changes. The projected coordinates and the three keyed expressions stay fixed.
m=actor.data.materials[0]
img=b.data.images.load(str(work/'portrait_v04.png'));img.pack()
surface=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith('portrait')]
assert len(surface)==3
for n in surface:n.image=img
# Retire the diagonal V02 cut across the fingertips. Leave it active below the new hand.
gate=next(n for n in m.node_tree.nodes if n.type=='MATH' and n.operation=='MULTIPLY_ADD' and abs(n.inputs[1].default_value-.33)<.0001)
gate.inputs[2].default_value=145.4
s.name='03 | Restored portrait and dusk'
s.render.filepath='//../../05_render/preview/shot03_gallery_v04/clip/f'
s.render.use_persistent_data=True
s.render.resolution_percentage=100
s.cycles.use_adaptive_sampling=False
pref=b.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
s.cycles.samples=int(args[2])
s.render.resolution_x=3840;s.render.resolution_y=2160
b.context.preferences.filepaths.save_version=0
b.ops.outliner.orphans_purge(do_recursive=True)
if mode in ('clip','save','key'):
    b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot03_grip_v04.blend'),compress=True)
s.render.resolution_x=int(args[1]);s.render.resolution_y=round(s.render.resolution_x*9/16)
folder=out/mode;folder.mkdir(exist_ok=True,parents=True)
frames=list(map(int,args[3:]))
if mode in ('clip','local','matte') and len(frames)==2:frames=range(frames[0],frames[1]+1)
if mode=='trace':
    # Sample both ends of the gesture and two skin landmarks in the original UV grid.
    base=b.data.objects['Gallery | hand registration']
    report={}
    pts={'index':(447,822),'back':(482,831),'pinky':(456,865),'wrist':(529,805),'grip_top':(481,795),'grip_bottom':(479,864)}
    def surf(g,x,y):
        i=(x-389)*160/963;j=(1-y/1200)*198
        ix,iy=int(i),int(j)
        a=iy*161+ix
        return actor.matrix_world@g.vertices[a].co.lerp(g.vertices[a+1].co,i-ix).lerp(g.vertices[a+161].co.lerp(g.vertices[a+162].co,i-ix),j-iy)
    def proj(pt):
        v=world_to_camera_view(s,cam,pt)
        return (round(v.x*1280,4),round((1-v.y)*720,4),round(v.z,6))
    for f in range(481,746):
        s.frame_set(f)
        g=actor.evaluated_get(b.context.evaluated_depsgraph_get()).data
        rec={tag:proj(surf(g,x,y)) for tag,(x,y) in pts.items()}
        rec['prop']=proj(base.matrix_world@Vector((0,37,29)))
        rec['box']=[proj(surf(g,x,y))[:2] for x in (418,475,532,587) for y in (751,818,880,932)]
        report[f]=rec
    (work/'motion.json').write_text(json.dumps(report))
    print('Grip enters',min(i for i,d in report.items() if d['index'][0]<1280))
    print('Range',report[674])
if mode=='local':
    s.render.use_border=True;s.render.use_crop_to_border=True
    s.render.border_min_x=1360/3840;s.render.border_max_x=2160/3840
    s.render.border_min_y=340/2160;s.render.border_max_y=980/2160
for f in frames:
    s.frame_set(f);s.render.filepath=str(folder/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
