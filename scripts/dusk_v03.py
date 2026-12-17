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
s.name='02 | Moonlit camellia'
d=cam.data.dof
actor=b.data.objects['Raised portrait | full sensor']
m=actor.data.materials[0]
nt=m.node_tree
def node(kind,name,x,y):
 n=nt.nodes.new('ShaderNode'+kind);n.name=n.label=name;n.location=(x,y);return n
def connect(a,to):
 if hasattr(a,'node'):nt.links.new(a,to)
 else:to.default_value=a
def vec(op,a,c,x,y):
 n=node('VectorMath','Light | '+op,x,y);n.operation=op
 connect(a,n.inputs[0]);connect(c,n.inputs[1]);return n.outputs[0]
def tex(name,x,y):
 n=node('TexImage','V03 | '+name,x,y)
 i=b.data.images.load(str(work/(name+'.png')));i.colorspace_settings.name='Non-Color';i.pack()
 n.image=i;n.extension='EXTEND';return n.outputs[0]
s.frame_set(310)
em=next(n for n in nt.nodes if n.type=='EMISSION')
original=em.inputs[0].links[0].from_socket
gain=vec('MULTIPLY',tex('dusk',-1790,1900),(2.,2.,2.),-1430,1900)
base=vec('MULTIPLY',original,gain,-1150,1900)
sep=node('SeparateXYZ','Fire and window',-1430,1430)
connect(tex('spill',-1790,1430),sep.inputs[0])
fire=vec('MULTIPLY',sep.outputs[0],(1.,.364,.098),-1150,1470)
sky=vec('MULTIPLY',sep.outputs[1],(.45,.37,1.),-1150,1210)
power=node('Value','Flickering spill',-1130,1030).outputs[0]
for f in range(241,482,2):
 key(power,'default_value',f,1+.096*math.sin(.33*f)+.065*math.sin(.82*f)+.55*math.exp(-((f-443)/16)**2))
fire=vec('MULTIPLY',fire,power,-894,1410)
light=vec('ADD',vec('ADD',fire,sky,-645,1490),base,-410,1580)
connect(light,em.inputs[0])
# Reduce frontal white response, keep real flame contribution.
bs=next(n for n in nt.nodes if n.type=='BSDF_DIFFUSE')
connect(vec('MULTIPLY',bs.inputs[0].links[0].from_socket,(.73,.67,.79),-80,-630),bs.inputs[0])
for mat,tint in [('Camellia | panel lacquer',(.87,.86,1.12)),('Kumiki | shadow',(.78,.75,.97)),('Keyaki | sealed floor',(.90,.86,1.06))]:
 nt=b.data.materials[mat].node_tree
 e=next(n for n in nt.nodes if n.type=='EMISSION')
 connect(vec('MULTIPLY',e.inputs[0].links[0].from_socket,tint,-606,708),e.inputs[0])
# Refit focal plane to the original photo relief. During the pass, preserve the wick.
original={}
for f in range(241,481):
 s.frame_set(f);original[f]=(d.focus_distance,d.aperture_fstop,cam.location.z)
for f,(dist,ap,z) in original.items():
 u=smooth((f-248)/10)*(1-smooth((f-439)/6))
 focus=dist*(1-u)+(1.375+z)*u+.24*smooth((f-469)/11)
 fs=ramps(f,[(241,ap),(251,2.12),(267,1.43),(318,1.44),(358,1.34),(386,1.48),(408,1.69),(434,2.12),(442,2.62),(448,5.4),(453,7.35),(461,9.2),(468,10.2),(473,6.1),(480,1.58)])
 key(d,'focus_distance',f,focus)
 key(d,'aperture_fstop',f,fs)
d.aperture_blades=9
d.aperture_ratio=1.07
# Behind the illuminated paper, ramp into the view through the stone lamp's diffuser.
nt=b.data.materials['Washi | illuminated silver camellia'].node_tree
e=next(n for n in nt.nodes if n.type=='EMISSION')
coords=node('TexCoord','Match the lamp aperture',-1210,-750)
img=node('TexImage','Stone lantern source',-973,-750)
img.image=b.data.images.load(str(out/'raw/f0001.png'));img.image.pack();img.extension='EXTEND'
connect(coords.outputs['Window'],img.inputs[0])
mix=node('MixRGB','Glow through camellia',-100,-260)
connect(e.inputs[0].links[0].from_socket,mix.inputs[1])
connect(img.outputs[0],mix.inputs[2]);connect(mix.outputs[0],e.inputs[0])
prev={}
for f in range(465,482):
 s.frame_set(f);prev[f]=e.inputs[1].default_value
for f in range(465,482):
 k=smooth((f-466)/15)
 key(mix.inputs[0],'default_value',f,k)
 key(e.inputs[1],'default_value',f,prev[f]*(1-k)+k*(.983+.017*smooth((f-477)/4)))
key(mix.inputs[0],'default_value',241,0.)
render('shot02_dusk_v05',310)
