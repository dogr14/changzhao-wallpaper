"""Scene finishing, 35 mm split-scene, 30 fps. Run on V05 source scenes."""
from pathlib import Path
import bpy as b, sys,math,random
from math import sin,cos,pi
import numpy as np
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v06'
s=b.context.scene
cam=s.camera
forest=s.frame_start==1
mode,width,samples,*seq=sys.argv[sys.argv.index('--')+1:]
width=int(width);samples=int(samples);seq=list(map(int,seq))
(out/mode).mkdir(parents=True,exist_ok=True)
s.frame_set(89 if forest else 310)
s.name='01 | Lantern in the maples' if forest else '02 | Moon over the dojo'
s.render.filepath='//../../05_render/preview/two_act_loop_v06/raw/f'
def node(nt,kind,label,x,y):
 n=nt.nodes.new('ShaderNode'+kind);n.label=n.name=label;n.location=(x,y);return n
def wire(nt,src,dst):
 if hasattr(src,'node'):nt.links.new(src,dst)
 else:dst.default_value=src
def vec(nt,op,a,c,x,y,name):
 n=node(nt,'VectorMath',name,x,y);n.operation=op
 wire(nt,a,n.inputs[0]);wire(nt,c,n.inputs[1]);return n.outputs[0]
def drive(obj,name,keys):
 for f,v in keys:
    setattr(obj,name,v);obj.keyframe_insert(data_path=name,frame=f)
def g(x,y,u,v,a,c):
 return np.exp(-((x-u)/a)**2-((y-v)/c)**2)
def uvattr(o,mat,fn):
 me=o.data
 coords=np.zeros((len(me.vertices),2),np.float32)
 uv=me.uv_layers.get('Silver | frame 310') or me.uv_layers.active
 for l in me.loops:coords[l.vertex_index]=uv.data[l.index].uv
 x,y=coords[:,0],1-coords[:,1]
 r,v,blue=fn(x,y)
 col=me.color_attributes.new(name='Toned ambient',type='FLOAT_COLOR',domain='POINT')
 col.data.foreach_set('color',np.stack((r,v,blue,np.ones_like(x)),axis=-1).astype('f').ravel())
def apply_material(m):
 nt=m.node_tree
 em=next(n for n in nt.nodes if n.type=='EMISSION')
 tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
 attr=node(nt,'Attribute','Ambient by depth',-990,931)
 attr.attribute_name='Toned ambient'
 val=vec(nt,'MULTIPLY',tex.outputs[0],attr.outputs[0],-700,835,'Ambient falloff')
 if forest:
    # Roll the silver highlights before the warm source contributes to the lobe.
    k=vec(nt,'MULTIPLY',tex.outputs[0],(.28,.26,.24),-760,610,'Shoulder')
    k=vec(nt,'ADD',k,(.99,.99,.99),-520,615,'Knee')
    val=vec(nt,'DIVIDE',val,k,-267,840,'Silver detail')
    # Sample the photographed silhouette from the canopy side for a small hair light.
    uv=node(nt,'TexCoord','Hair UV',-1890,1650)
    ramp=None
    for dx,dy,weight,y in [(-.00185,.0017,.067,1550),(-.006,.002,.026,1280)]:
        shifted=vec(nt,'ADD',uv.outputs['UV'],(dx,dy,0),-1610,y,'Canopy angle')
        dup=node(nt,'TexImage','Edge coverage',-1330,y)
        dup.image=tex.image;dup.extension='CLIP'
        wire(nt,shifted,dup.inputs[0])
        dif=node(nt,'Math','Exposed silhouette',-1030,y);dif.operation='SUBTRACT';dif.use_clamp=True
        wire(nt,tex.outputs['Alpha'],dif.inputs[0]);wire(nt,dup.outputs['Alpha'],dif.inputs[1])
        edge=vec(nt,'MULTIPLY',dif.outputs[0],(.41*weight,.66*weight,weight),-795,y,'Cool scattering')
        ramp=edge if ramp is None else vec(nt,'ADD',edge,ramp,-555,y,'Canopy tint')
    split=node(nt,'SeparateXYZ','Rim elevation',-1080,1820)
    wire(nt,uv.outputs['UV'],split.inputs[0])
    elev=node(nt,'MapRange','Concentrate on hair',-821,1840)
    wire(nt,split.outputs['Y'],elev.inputs[0])
    for i,k in enumerate([.38,.72,0.,.83],1):elev.inputs[i].default_value=k
    ramp=vec(nt,'MULTIPLY',ramp,elev.outputs[0],-290,1320,'Hair only')
    val=vec(nt,'ADD',val,ramp,-74,1180,'Skylight')
    bs=next(n for n in nt.nodes if n.type=='BSDF_DIFFUSE')
    response=vec(nt,'MULTIPLY',bs.inputs[0].links[0].from_socket,(.83,.78,.72),-219,-440,'Reflected fire')
    wire(nt,response,bs.inputs[0])
 wire(nt,val,em.inputs[0])
def wood(x,y):
 x=x*1376;y=y*5504/6
 skin=g(x,y,795,323,109,96)
 lit=g(x,y,910,270,89,197)
 cloth=g(x,y,757,582,235,216)
 low=g(x,y,600,824,450,240)
 cool=g(x,y,620,310,180,380)
 v=.90+.185*skin-.113*cloth-.061*low-.152*lit
 return v-.145*cool+.093*lit,v+.004*lit+.013*cool,v+.165*cool+.126*cloth+.035-.028*skin
def hall(x,y):
 x=x*520;y=y*1151-210
 face=g(x,y,259,484,91,115)
 window=g(x,y,380,291,142,175)
 candle=g(x,y,101,539,95,312)
 cloth=g(x,y,384,761,159,143)
 v=.982+.104*face+.055*window-.075*cloth
 return v+.14*candle-.04*window,v+.01*candle,v+.092*window+.034*cloth-.089*candle-.045*face
m=b.data.materials['Portrait | RGB + relight lobe' if forest else 'Silver | source cast']
for o in s.objects:
 if o.type=='MESH' and any(t==m for t in o.data.materials):uvattr(o,m,wood if forest else hall)
apply_material(m)
if forest:
 # A little more amber reaches the sill and the nearest stone supports.
 b.data.objects['Canopy | silver'].data.color=(.365,.557,1)
 b.data.objects['Lantern | amber key'].data.color=(1,.431,.124)
 for mat in ['Wet granite','Moss over granite']:
    nt=b.data.materials[mat].node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Emission Strength'].default_value=.116 if mat=='Wet granite' else .250
    if not bs.inputs['Roughness'].is_linked:bs.inputs['Roughness'].default_value=.46
 nt=b.data.materials['Washi | linked to amber key'].node_tree
 ramp=next(n for n in nt.nodes if n.type=='VALTORGB').color_ramp
 for a,color in zip(ramp.elements,[(1,.58,.21,1),(.34,.095,.019,1),(.069,.018,.006,1)]):a.color=color
 # Reduce secondary flicker from exposure noise by filtering the source intensity itself.
 lamp=b.data.objects['Lantern | amber key'].data
 powers={}
 for f in range(1,241):
    s.frame_set(f);powers[f]=lamp.energy
 drive(lamp,'energy',[(f, .18*powers[f-1]+.64*powers[f]+.18*powers[f+1]) for f in range(11,236)])
else:
 # Tone down the floor mirror near the centre, keep the bands of torchlight.
 nt=b.data.materials['Keyaki | sealed floor'].node_tree
 bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs['Specular IOR Level'].default_value=.190
 for obj in s.objects:
    if obj.type=='LIGHT' and obj.name.endswith('| flame'):
        obj.data.color=(1.,.327,.074)
 # Do not let the whole hall snap sharp between the eyes and the macro candle.
 d=cam.data.dof
 fs=[]
 for f in range(241,481):
    s.frame_set(f);ap=d.aperture_fstop
    if 252<=f<=445:fs.append((f,ap+.145*math.sin(pi*(f-252)/193)**2))
 drive(d,'aperture_fstop',fs)
# Distant light: geometrically behind the portrait, held in world space.
collection=b.data.collections.new('11 | Shafts and suspended dust')
s.collection.children.link(collection)
def mesh_obj(name,verts,quads):
 me=b.data.meshes.new(name);me.from_pydata(verts,[],quads);me.update()
 o=b.data.objects.new(name,me);collection.objects.link(o)
 o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
 return o
def additive(o,name,ids,colours,keys):
 attr=o.data.color_attributes.new(name='Scatter',type='FLOAT_COLOR',domain='POINT')
 attr.data.foreach_set('color',np.ascontiguousarray(colours,dtype='f').ravel())
 mat=b.data.materials.new(name);mat.use_nodes=True;mat.cycles.emission_sampling='NONE'
 o.data.materials.append(mat)
 nt=mat.node_tree;nt.nodes.clear()
 e=node(nt,'Emission','Radiance',-100,190)
 a=node(nt,'Attribute','Scatter',-406,354);a.attribute_name='Scatter'
 wire(nt,a.outputs[0],e.inputs[0]);drive(e.inputs[1],'default_value',keys)
 tr=node(nt,'BsdfTransparent','Air',-100,-40)
 plus=node(nt,'AddShader','Glow',130,120)
 wire(nt,e.outputs[0],plus.inputs[0]);wire(nt,tr.outputs[0],plus.inputs[1])
 wire(nt,plus.outputs[0],node(nt,'OutputMaterial','Out',360,120).inputs[0])
K=cam.data.sensor_width/cam.data.lens
def world(u,v,d):return ((u-.5)*K*d,(.5-v)*K*9/16*d,-d)
nx,ny=134,76
v,u=np.mgrid[-.15:1.15:complex(0,ny),-.22:1.22:complex(0,nx)]
u=u.ravel();v=v.ravel()
t=u+.58*v
if forest:
 fog=g(u,v,.395,.27,.26,.42)
 rays=(.56*g(t,v,.52,.20,.024,.40)+.85*g(t,v,.59,.18,.055,.45)+.56*g(t,v,.668,.18,.014,.36))
 a=(.0031*fog+.006*rays)*g(u,v,.36,.21,.34,.56)
 keys=[(1,.6),(84,1.1),(128,.31),(172,.65),(200,.85),(237,0)]
 rgb=(a*.41,a*.84,a*1.43)
else:
 fog=g(u,v,.815,.24,.249,.329)
 rays=.63*g(t,v,.97,.197,.025,.405)+.82*g(t,v,1.04,.17,.062,.433)+.6*g(t,v,1.133,.17,.018,.359)
 a=(.0135*fog+.013*rays)*g(u,v,.814,.19,.41,.445)
 warm=.0034*(g(u,v,.102,.403,.154,.203)+g(u,v,.855,.424,.185,.165))
 keys=[(241,.15),(263,.94),(311,.86),(355,.43),(404,1.09),(439,.91),(474,.19)]
 rgb=(a*.65+warm,a*.59+warm*.34,a*1.56+warm*.072)
verts=[world(x,y,2.24 if forest else 2.55) for x,y in zip(u,v)]
faces=[(i,i+1,i+nx+1,i+nx) for i in range(nx*(ny-1)) if i%nx<nx-1]
obj=mesh_obj('Grove light' if forest else 'Lattice light',verts,faces)
additive(obj,'Lit air',None,np.stack((*rgb,np.ones_like(u)),axis=1),keys)
# Small motes move on slightly different orbits. Keep all of them behind the actor.
rng=random.Random(763 if forest else 974)
vs=[];fs=[];cs=[]
for j in range(62 if forest else 85):
 u0=rng.uniform(.06,.97);v0=rng.uniform(.015,.87)
 depth=rng.uniform(1.86,3.09)
 r=rng.uniform(.29,1.27)/1280*K*depth
 c=Vector(world(u0,v0,depth))
 amp=rng.uniform(.18,.92)*(1 if not forest else .52)
 tint=(.63,.76,1.) if (forest and u0<.59) or (not forest and v0<.33) else (1.,.50,.126)
 i=len(vs);vs.append(tuple(c));cs.append([*(amp*z for z in tint),1])
 for j1 in range(8):
    ang=j1*pi/4
    vs.append(tuple(c+Vector((r*cos(ang),r*sin(ang),0))))
    cs.append([0,0,0,1]);fs.append((i,i+1+j1,i+1+(j1+1)%8))
o=mesh_obj('Air | pinpoints',vs,fs);additive(o,'Reflected specks',None,cs,keys)
o.shape_key_add(name='Base')
for axis in range(3):
 k=o.shape_key_add(name=['Slow drift','Cross breeze','Settling'][axis])
 k.slider_min=-1
 for j in range(0,len(vs),9):
    delta=Vector((rng.uniform(-.037,.037),rng.uniform(.035,.13),rng.uniform(-.07,.07))) if axis==0 else Vector((rng.uniform(-.025,.025),rng.uniform(-.019,.019),rng.uniform(-.026,.026)))
    for i in range(j,j+9):k.data[i].co+=delta
 drive(k,'value',[(s.frame_start+f, (f/120-1 if not axis else sin(f*(.024 if axis==1 else .045)+axis))) for f in range(0,241,8)])
s.frame_set(89 if forest else 310)
nt=s.compositing_node_group
gl=next(n for n in nt.nodes if n.type=='GLARE')
gl.inputs['Threshold'].default_value=.89 if forest else .815
gl.inputs['Strength'].default_value=.36 if forest else .42
gl.inputs['Size'].default_value=.52 if forest else .59
s.render.resolution_x=width;s.render.resolution_y=round(width*9/16);s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.image_settings.color_depth='8'
s.render.image_settings.compression=15
s.render.use_persistent_data=True
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.refresh_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
s.cycles.use_denoising=True
s.cycles.filter_width=1.24
s.cycles.samples=samples;s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.054;s.cycles.adaptive_min_samples=min(7,samples)
s.cycles.use_animated_seed=False
s.render.motion_blur_shutter=.45
if mode=='raw' and not forest:
 # Carry the actual opening exposure into the lantern at full resolution.
 plate=b.data.images.get('f0001.png')
 if plate and (out/'raw/f0001.png').is_file():
    src=b.data.images.load(str(out/'raw/f0001.png'),check_existing=False)
    src.pack()
    plate.user_remap(src)
    b.data.images.remove(plate)
    src.name='Lantern | opening exposure'
if mode=='raw':
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes'/('shot01_maples_v08.blend' if forest else 'shot02_moon_v08.blend')),compress=True)
 if len(seq)==2:seq=range(seq[0],seq[1]+1)
for f in seq:
 s.frame_set(f)
 p=out/mode/f'f{f:04}.png'
 s.render.filepath=str(p)
 b.ops.render.render(write_still=True)

