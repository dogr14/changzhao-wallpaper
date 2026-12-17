"""Camera blocking study only. Two locked reference plates, one stationary modeled column.
Blender 5.3 background mode. No production scenes or input pixels are modified."""
import bpy as b
from pathlib import Path
from math import sin,cos,pi,exp,sqrt
from mathutils import Vector
import sys,json
arg=sys.argv[sys.argv.index('--')+1:]
mode,width,spp=arg[0],int(arg[1]),int(arg[2])
frames=[int(n) for n in arg[3:] if n!='--near']
root=Path(__file__).resolve().parents[1]
study=root/'03_diffusion/shot03_tenshukaku_r1'
near='--near' in arg
suffix='_r2' if near else ''
out=root/'05_render/preview'/('shot03_study'+suffix)
(out/mode).mkdir(exist_ok=True,parents=True)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.name='03 | Red lacquer | return study'
s.frame_start=712
s.frame_end=780
s.render.fps=30
s.render.engine='CYCLES'
s.view_settings.view_transform='Standard'
s.cycles.samples=spp
s.cycles.max_bounces=1
s.cycles.diffuse_bounces=0
s.cycles.glossy_bounces=1
s.cycles.use_denoising=True
s.cycles.use_adaptive_sampling=False
s.cycles.denoiser='OPTIX'
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.39
s.render.film_transparent=True
s.render.use_persistent_data=True
s.render.resolution_x=width
s.render.resolution_y=round(width*9/16)
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.filepath=f'//../../05_render/preview/shot03_study{suffix}/film_'
s.world=b.data.worlds.new('Porch | dusk')
s.world.color=(.018,.015,.034)
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.refresh_devices()
for d in p.devices:d.use=d.type=='OPTIX'
if any(d.use for d in p.devices):s.cycles.device='GPU'
else:s.cycles.denoiser='OPENIMAGEDENOISE'
def col(name):
    c=b.data.collections.new(name)
    s.collection.children.link(c)
    return c
plates=col('01 | Fixed framing references')
pillar=col('02 | Near lacquer and aged brass')
rig=col('03 | Camera and grazing lights')
def obj(c,name,d):
    o=b.data.objects.new(name,d)
    c.objects.link(o)
    return o
def key(o,path,frame,val):
    setattr(o,path,val)
    o.keyframe_insert(data_path=path,frame=frame)
def mesh(c,name,points,faces,mat,uv=None,smooth=False):
    d=b.data.meshes.new(name)
    d.from_pydata(points,[],faces)
    d.materials.append(mat)
    if uv:
        field=d.uv_layers.new(name='Surface')
        for l in d.loops:field.data[l.index].uv=uv[l.vertex_index]
    if smooth:
        for f in d.polygons:f.use_smooth=True
    d.update()
    return obj(c,name,d)
def mat(name):
    m=b.data.materials.new(name)
    m.node_tree.nodes.clear()
    m.cycles.emission_sampling='NONE'
    return m
def node(m,name,x,y,*args):
    o=m.node_tree.nodes.new('ShaderNode'+name)
    o.location=(x,y)
    for k,v in enumerate(args):
        if isinstance(v,b.types.NodeSocket):m.node_tree.links.new(v,o.inputs[k])
        else:o.inputs[k].default_value=v
    return o
def output(m,sock):
    node(m,'OutputMaterial',545,220,sock)
    return m
def image(m,path):
    tex=node(m,'TexImage',-666,390)
    tex.image=b.data.images.load(str(path))
    tex.image.pack()
    tex.extension='EXTEND'
    return tex.outputs['Color']
K=36/32
H=K*9/16
D=.228
R=.165
X0=-.287 if near else -.277
X1=.349
cam=obj(rig,'32 mm | track right',b.data.cameras.new('Preview lens'))
cam.data.sensor_width=36
cam.data.lens=32
cam.data.sensor_fit='HORIZONTAL'
cam.data.clip_start=.005
cam.data.clip_end=100
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=9
s.camera=cam
for f,x in [(711,X0),(717,X0+.003),(723,-.257 if near else -.25),(731,-.187 if near else -.184),(738,-.108),(746,0),(754,.122),(763,.254),(772,.334),(780,X1)]:
    key(cam,'location',f,(x,0,0))
for f,z,stop in [(711,4.6,5.6),(721,4.6,5.6),(730,1.88,6.3),(737,.156,9.8),(743,.072,12.),(748,.072,12.),(754,.209,9.6),(759,1.75,5.6),(765,4.6,5.6),(780,4.6,5.6)]:
    key(cam.data.dof,'focus_distance',f,z)
    key(cam.data.dof,'aperture_fstop',f,stop)
def ref(name,path,center,hide):
    m=mat(name)
    tex=image(m,path)
    em=node(m,'Emission',159,343,tex,1)
    output(m,em.outputs[0])
    z=4.6
    st=[(-.20,-.2),(1.2,-.2),(1.2,1.2),(-.2,1.2)]
    o=mesh(plates,name,[(center+(u-.5)*K*z,(v-.5)*H*z,-z) for u,v in st],[(0,1,2,3)],m,st)
    o.visible_shadow=o.visible_glossy=o.visible_diffuse=False
    for f,flag in [(745,hide),(746,not hide)]:
        key(o,'hide_render',f,flag)
        key(o,'hide_viewport',f,flag)
plate=root/'03_diffusion/shot03_tenshukaku_r2/C_gallery.png' if near else study/'C_glance.png'
ref('Sunset | concept C'+suffix,plate,X0 if near else X0+.011,False)
ref('Forest | the exact first frame',root/'05_render/preview/shot01_detail/clip/f0001.png',X1,True)
def finish(name,base,metal,rough,depth):
    m=mat(name)
    bs=node(m,'BsdfPrincipled',132,374)
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Coat Weight'].default_value=.34 if not metal else .08
    bs.inputs['Coat Roughness'].default_value=.203
    if base is None:
        tex=image(m,study/'T_lacquer.png')
        tone=node(m,'VectorMath',-255,345,tex,(.61,.46,.52))
        tone.operation='MULTIPLY'
        m.node_tree.links.new(tone.outputs[0],bs.inputs['Base Color'])
        m.node_tree.links.new(tone.outputs[0],bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value=.041
        a=node(m,'Bump',-193,-137)
        a.inputs['Strength'].default_value=.68
        a.inputs['Distance'].default_value=depth
        m.node_tree.links.new(tex,a.inputs['Height'])
        m.node_tree.links.new(a.outputs[0],bs.inputs['Normal'])
    else:
        bs.inputs['Base Color'].default_value=(*base,1)
    return output(m,bs.outputs[0])
lacquer=finish('Aged vermilion',None,.0,.39,.00072)
bronze=finish('Bronze | dark patina',(.146,.066,.019),.81,.33,0)
gold=finish('Brass | fine incised rims',(.60,.299,.077),.80,.235,0)
def turn(name,profile,m):
    points=[];faces=[];uv=[]
    N=288
    for l,(r,y) in enumerate(profile):
        for j in range(N+1):
            a=(j/N-.5)*2*pi
            points.append((r*sin(a),y,-D+r*cos(a)))
            uv.append((j/N,.5+y/(2*pi*R)))
            if l*j:
                k=l*(N+1)+j
                faces.append((k-N-2,k-N-1,k,k-1))
    return mesh(pillar,name,points,faces,m,uv,True)
turn('Stationary gallery post',[(R,-.62),(R,.62)],lacquer)
def band(name,h,w,r,m):
    turn(name,[(R-.002,h-w),(r-.00045,h-w),(r,h-w+.00042),(r,h+w-.00042),(r-.00045,h+w),(R-.002,h+w)],m)
band('Foot | antique metal',-.039,.0072,.1667,bronze)
for y in (-.0451,-.0331):band('Foot | incised border',y,.00065,.1671,gold)
# Raised gilded arabesques spaced around the collar.
edge=b.data.curves.new('Floral filigree','CURVE')
edge.dimensions='3D'
edge.bevel_depth=.000205
edge.bevel_resolution=2
edge.materials.append(gold)
for j in range(30):
    for side in (-1,1):
        path=edge.splines.new('POLY')
        path.points.add(29)
        for i,point in enumerate(path.points):
            t=(i/29)*2*pi
            v=.0027+.00141*sin(5*t)
            a=(j+.10)*pi/15+side*(.042+v*cos(t)/.1667)
            point.co=(.16689*sin(a),-.039+v*sin(t),-D+.16689*cos(a),1.)
obj(pillar,'Gilt | camellia bosses',edge)
def area(name,pos,aim,r,h,c,keys):
    o=obj(rig,name,b.data.lights.new(name,'AREA'))
    o.location=pos
    o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
    d=o.data
    d.color=c
    d.shape='RECTANGLE'
    d.size=r;d.size_y=h
    for f,w in keys:key(d,'energy',f,w)
area('Sun | narrow glint',(-.68,.221,-.172),(0,0,-.127),.055,.93,(1,.48,.215),[(712,3.75),(730,3.3),(740,.84),(745,.065),(751,0)])
area('Sun | residual sky',(-.287,.24,.458),(0,0,-.17),.49,.81,(1,.64,.42),[(712,1.6),(732,1.33),(745,.095),(754,0)])
area('Forest | cool streak',(.61,.18,-.276),(0,0,-.154),.097,.87,(.39,.581,1),[(738,0),(745,.19),(756,1.15),(780,1.75)])
area('Forest | broad shade',(.16,.214,.61),(0,0,-.169),.55,.72,(.47,.644,1),[(738,0),(745,.21),(753,.97),(780,1.18)])
for f,name in [(712,'Exit from C'),(741,'Check occlusion'),(746,'Hidden cut to first frame'),(780,'Resume the opening')]:
    s.timeline_markers.new(name,frame=f)
s.frame_set(726)
if mode=='film':
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(root/f'04_blender/scenes/shot03_post_study{suffix}.blend'),compress=True)
if mode=='mask':
    plates.hide_render=True
    s.cycles.use_denoising=False
if len(frames)==2:frames=range(frames[0],frames[1]+1)
for f in frames:
    s.frame_set(f)
    s.render.filepath=str(out/mode/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
