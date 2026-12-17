import bpy as b,sys,math,json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v03'
work=root/'02_processed/dojo_return_v03'
s=b.context.scene;cam=s.camera
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0];width,samples=map(int,args[1:3]);frames=list(map(int,args[3:]))
def smooth(x):
 x=min(1,max(0,x));return x*x*(3-2*x)
def ramps(f,pairs):
 for (a,u),(c,v) in zip(pairs,pairs[1:]):
    if f<=c:return u+(v-u)*smooth((f-a)/(c-a))
 return pairs[-1][1]
def key(o,name,f,v):
 setattr(o,name,v);o.keyframe_insert(data_path=name,frame=f)
def render(title,anchor):
 s.frame_set(anchor)
 s.render.resolution_x=width;s.render.resolution_y=round(width*9/16);s.render.resolution_percentage=100
 s.render.use_persistent_data=True;s.render.filepath='//../../05_render/preview/two_act_loop_v03/raw/f'
 pref=b.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.refresh_devices()
 for d in pref.devices:d.use=d.type=='OPTIX'
 s.cycles.samples=samples;s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True
 s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
 if mode=='raw':
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes'/(title+'.blend')),compress=True)
    seq=range(frames[0],frames[1]+1)
 else:seq=frames
 for f in seq:
    s.frame_set(f);s.render.filepath=str(out/mode/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
# Fixed physical lens. Translate from within the two front posts toward the original route.
s.name='01 | Stone lantern pullback'
s.frame_end=240
# Side reveal in the new off-axis closeup sees behind the red post. Extend
# the existing far canopy at its own world depth with a reflected UV border.
woods=b.data.objects['Far woods and shrine']
g=woods.data
assert len(g.vertices)==169*61
uv={l.vertex_index:tuple(g.uv_layers.active.data[l.index].uv) for l in g.loops}
verts=[];coords=[];faces=[]
for j in range(94):
 ix=169*min(j,60)
 edge=g.vertices[ix].co
 for k in range(2):
    p=edge.copy()
    if k==0:p.x+=p.z*.115
    if j>60:
        p.y+=p.z*(j-60)*.005
        if k:p.x-=p.z*.004
    verts.append(tuple(p));coords.append((uv[ix][0]+.083*(1-k),uv[ix][1]+max(j-60,0)*.004))
 if j:
    ix=2*j
    faces.append((ix-2,ix,ix+1,ix-1))
ext=b.data.meshes.new('Canopy beyond near post')
ext.from_pydata(verts,[],faces);ext.update()
ext.materials.append(g.materials[0])
layer=ext.uv_layers.new(name=g.uv_layers.active.name)
for l in ext.loops:layer.data[l.index].uv=coords[l.vertex_index]
obj=b.data.objects.new('Forest | left return behind post',ext)
woods.users_collection[0].objects.link(obj)
obj.matrix_world=woods.matrix_world.copy()

cam.data.clip_start=.002
d=cam.data.dof
rest={}
for f in range(1,90):
 s.frame_set(f);rest[f]=(cam.location.copy(),d.focus_distance,d.aperture_fstop)
mat=b.data.materials['Washi | linked to amber key']
nt=mat.node_tree
em=next(n for n in nt.nodes if n.type=='EMISSION')
mul=nt.nodes.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.label='Amber adaptation';mul.location=(15,430)
nt.links.new(em.inputs[0].links[0].from_socket,mul.inputs[0]);nt.links.new(mul.outputs[0],em.inputs[0])
# A pre-existing maple crosses the new macro lens at f4. Keep it behind the diffuser until it clears.
leaf=b.data.objects['Acer | 091']
s.frame_set(8)
state=leaf.hide_render
key(leaf,'hide_render',1,True)
key(leaf,'hide_render',7,True)
key(leaf,'hide_render',8,state)
track={}
for f in range(1,86):
 pos,focus,ap=rest[f]
 t=min(1,(f-1)/57)
 travel=(t*t*(3-2*t))**1.28
 z=-.653*(1-travel)+pos.z*travel
 # Ease a little to camera left. Lateral velocity builds after leaving the lamp.
 frac=travel**1.18
 x=.341*(1-frac)+pos.x*frac
 y=-.014*(1-travel)+pos.y*travel+.009*math.sin(travel*math.pi)
 loc=Vector((x,y,z))
 depth=.6718+z
 inv=(1-smooth((f-22)/26))/max(.045,depth+.008)+smooth((f-22)/26)/focus
 aperture=ramps(f,[(1,2.95),(9,6),(18,9),(25,6),(36,2.45),(48,ap)])
 key(cam,'location',f,loc)
 key(d,'focus_distance',f,1/inv)
 key(d,'aperture_fstop',f,aperture)
 u=smooth((f-2)/19)
 key(mul.inputs[1],'default_value',f,(.72+.28*u,.475+.525*u,.305+.695*u))
 track[f]=[x,y,z,1/inv,aperture]
(out/'pullback.json').write_text(json.dumps(track))
render('shot01_stone_v06',19)
