"""Inazuma gallery shot. Cycles. Frame numbers in the master 30 fps timeline."""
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
near=True
out=root/'05_render/preview/shot03_gallery'
(out/mode).mkdir(exist_ok=True,parents=True)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.name='03 | Gallery at sunset | v01'
s.frame_start=481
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
s.render.motion_blur_shutter=.35
s.render.film_transparent=True
s.render.use_persistent_data=True
s.render.resolution_x=width
s.render.resolution_y=round(width*9/16)
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.filepath=f'//../../05_render/preview/shot03_gallery/clip/f'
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
plates=col('01 | Island sunset and keep')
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
cam.data.clip_end=190
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=9
s.camera=cam

from math import atan,hypot,radians
import random
from bpy_extras.object_utils import world_to_camera_view
house=col('04 | Gallery • lattice and rafters')
rail=col('05 | Balustrade • lacquer and brass')
person=col('06 | Original photograph • relief and wind')
petals=col('07 | Sakura • tumbling petals')
forest=col('08 | Return to the stone lantern')
Cy=.34
def smooth(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)
def ease(f,begin,end):return smooth((f-begin)/(end-begin))
def vec(m,op,a,b,x,y):
    o=node(m,'VectorMath',x,y,a,b)
    o.operation=op
    return o.outputs[0]
def mathop(m,op,a,b,x,y):
    o=node(m,'Math',x,y,a,b)
    o.operation=op
    return o.outputs[0]
def mix(m,t,a,b,x,y):
    return node(m,'MixRGB',x,y,t,a,b).outputs[0]
def change(o,t=746,to=True):
    for f,v in [(t-1,not to),(t,to)]:
        key(o,'hide_render',f,v)
        key(o,'hide_viewport',f,v)
def plane(c,name,m,x,y,d,sw,sh):
    uv=[(0,0),(1,0),(1,1),(0,1)]
    o=mesh(c,name,[(x+(u-.5)*sw,y+(v-.5)*sh,-d) for u,v in uv],[(0,1,2,3)],m,uv)
    o.visible_shadow=o.visible_glossy=o.visible_diffuse=False
    return o
# The opening sun lies in an off-axis direction. Shift the gate as we track down the gallery.
for f in range(480,713,2):
    p=ease(f,505,649)
    q=ease(f,513,582)
    yaw=1.014*(1-p)
    x=-.65+.321*ease(f,507,646)+.042*ease(f,601,711)
    key(cam,'location',f,(x,.086*(1-ease(f,499,645)),0))
    key(cam,'rotation_euler',f,(0,yaw,0))
    key(cam.data,'lens',f,36/(.476+.649*q))
    key(cam.data,'shift_y',f,(-.058-.032*ease(f,514,596)))
for f,x in [(711,X0),(717,X0+.003),(723,-.257),(731,-.187),(738,-.108),(746,0),(754,.122),(763,.254),(772,.334),(780,X1)]:
    key(cam,'location',f,(x,0,0))
for f,z,stop in [(481,73,8.0),(530,50,6.7),(554,17,5.8),(580,12,5.8),(601,6.2,4.6),(623,1.73,5.2),(650,1.70,4.6),(711,1.70,4.6),(721,1.7,4.6),(731,.86,5.4),(737,.158,8.8),(743,.072,11.),(748,.072,11.),(754,.209,9.6),(759,1.75,5.6),(765,4.6,5.6),(780,4.6,5.6)]:
    key(cam.data.dof,'focus_distance',f,z)
    key(cam.data.dof,'aperture_fstop',f,stop)
m=mat('Kasumi | islands through amber haze')
sky=image(m,root/'03_diffusion/shot03_gallery_v01/panorama.png')
# Radiant handoff. Project the real paper from 480 at screen coordinates on the distant surface.
win=node(m,'TexCoord',-1770,245).outputs['Window']
paper=node(m,'TexImage',-1460,190,win)
paper.image=b.data.images.load(str(root/'05_render/preview/shot02_lantern/clip/f0480.png'))
paper.image.pack()
wp=vec(m,'SUBTRACT',win,(.582,.487,0),-1540,-120)
wp=vec(m,'MULTIPLY',wp,(1,.5625,0),-1320,-145)
radius=node(m,'VectorMath',-1160,-120,wp)
radius.operation='LENGTH'
wipe=node(m,'MapRange',-928,-99,radius.outputs['Value'])
wipe.clamp=True
for f in range(480,521,2):
    v=ease(f,481,518)*1.18
    key(wipe.inputs[1],'default_value',f,v-.41)
    key(wipe.inputs[2],'default_value',f,v)
boost=node(m,'Value',-900,646)
for f,n in [(480,1),(492,1.53),(499,1.35),(524,1.04),(554,.95),(580,.90),(609,.76),(641,.69),(688,.84),(722,.76),(742,.38)]:
    key(boost.outputs[0],'default_value',f,n)
tinted=vec(m,'MULTIPLY',sky,(.846,.84,.962),-380,430)
tinted=mix(m,wipe.outputs[0],tinted,paper.outputs[0],-104,317)
em=node(m,'Emission',226,245,tinted,boost.outputs[0])
output(m,em.outputs[0])
def grid(nx,ny):
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i
            yield (k,k+1,k+nx+2,k+nx+1)
# Project a continuous angular texture onto an open depth mesh. Near corners, the upper tower and sky have different radii.
ps=[];uv=[]
nx=246;ny=117
sky.node.extension='MIRROR'
for j in range(ny+1):
    y=866-930*j/ny
    for i in range(nx+1):
        x=1961*i/nx
        th=(x-1565)/1245
        skyD=74.
        # Turn the corners of the two close wings into depth, retreat to upper tower.
        lo=12.7+abs(x-1160)*.008+max(0,x-1350)*.017
        top=28.+abs(x-1450)*.016
        edge=145+abs(x-1053)*.53
        edge=min(edge,126+abs(x-808)*.78,446-abs(x-480)*.028)
        edge=max(edge,424-max(0,x-449)*2.0)
        face=smooth((y-edge+28)/60)*smooth((x-401)/72)
        tower=smooth((y-32-abs(x-1350)*.43+51)/69)*smooth((x-1070)/100)
        r=1/((1-face)*((1-tower)/skyD+tower/top)+face/lo)
        if y>620:r=1/((1-smooth((y-620)/182))/r+smooth((y-620)/182)/(10+abs(x-1230)*.01))
        ps.append((X0+r*sin(th),r*(270-y)/1245,-r*cos(th)))
        uv.append((x/1961,1-y/802))
keep=mesh(plates,'Three-quarter castle | angular relief',ps,list(grid(nx,ny)),m,uv)
keep.visible_shadow=False
keep.visible_diffuse=False
# Beyond the principal scene the original forest frame is only revealed while the post covers the lens.
m=mat('Return | first frame')
ref=image(m,root/'05_render/preview/shot01_detail/clip/f0001.png')
output(m,node(m,'Emission',130,323,ref,1).outputs[0])
far=4.6
o=plane(forest,'Forest | exact opening gate',m,X1,(Cy-.5)*H*far,far,K*far,H*far)
for n in o.data.materials[0].node_tree.nodes:
    if n.type=='TEX_IMAGE':
        # Mesh overscan with exact field at frame 780.
        n.extension='EXTEND'
for v in o.data.vertices:
    v.co.x=X1+1.18*(v.co.x-X1)
    y0=(Cy-.5)*H*far
    v.co.y=y0+1.22*(v.co.y-y0)
for d in o.data.uv_layers[0].data:
    d.uv.x=.5+1.18*(d.uv.x-.5)
    d.uv.y=.5+1.22*(d.uv.y-.5)
change(o,to=False)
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


# Physically separate rail, post line, and deck. Local axes match the two-point study.
a=atan(384/(1672*32/36))
def xyz(u,v,z):return (X0+cos(a)*u+sin(a)*v,z-1.68,sin(a)*u-cos(a)*v)
def glaze(name,color,metal,rough,ambient):
    m=mat(name)
    p=node(m,'BsdfPrincipled',201,147)
    co=node(m,'TexCoord',-1485,0).outputs['Object']
    sc=vec(m,'MULTIPLY',co,(1.42,5.2,1.18),-1230,162)
    n=node(m,'TexNoise',-1005,216,sc)
    n.inputs['Scale'].default_value=28
    n.inputs['Detail'].default_value=2.8
    factor=node(m,'MapRange',-710,195,n.outputs[0],.2,.79,.52,1.36).outputs[0]
    v=vec(m,'MULTIPLY',factor,color,-473,201)
    for k in ['Base Color','Emission Color']:m.node_tree.links.new(v,p.inputs[k])
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=.34
    p.inputs['Coat Roughness'].default_value=.179
    p.inputs['Emission Strength'].default_value=ambient
    bump=node(m,'Bump',-135,-140)
    bump.inputs['Strength'].default_value=.28
    bump.inputs['Distance'].default_value=.00092
    m.node_tree.links.new(n.outputs[0],bump.inputs['Height'])
    m.node_tree.links.new(bump.outputs[0],p.inputs['Normal'])
    return output(m,p.outputs[0])
red=glaze('Bengara | red lacquer',(.219,.026,.021),.17,.242,.086)
black=glaze('Smoked cedar',(.062,.027,.032),.05,.45,.148)
boards=glaze('Oiled cypress',(.166,.064,.047),.06,.335,.105)
metal=glaze('Worn gold leaf',(.76,.306,.061),.77,.181,.087)
buf={}
def add(c,m,pts,fs):
    pos,indices=buf.setdefault((c,m),([],[]))
    q=len(pos)
    pos.extend(xyz(*p) for p in pts)
    indices.extend(tuple(k+q for k in face) for face in fs)
def box(c,m,u,v,z,w,d,h):
    add(c,m,[(u+x*w/2,v+y*d/2,z+j*h/2) for j in (-1,1) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]],
        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def lathe(c,m,u,v,z,profile,n=36):
    pos=[(u+rad*cos(i*2*pi/n),v+rad*sin(i*2*pi/n),z+h) for rad,h in profile for i in range(n+1)]
    add(c,m,pos, list(grid(n,len(profile)-1)))
U=-1.78
for z,h,w in [(.92,.12,.158),(.51,.084,.098),(.115,.10,.165)]:
    box(rail,red,U,12.5,z,w,29,h)
for i in range(37):
    v=.72+i*.735
    box(rail,red,U,v,.452,.115,.128,.904)
    for z in (.21,.829):
        box(rail,metal,U,v,z,.126,.139,.022)
    if i%4==2:
        box(rail,metal,U,v,.922,.163,.194,.129)
        for j in (-1,1):
            box(rail,metal,U,v+j*.09,.922,.167,.009,.135)
        for j in range(24):
            t=pi*j/12
            rd=.031+.008*cos(6*t)
            box(rail,gold,U+.083,v+rd*cos(t),.922+rd*sin(t),.004,.011,.011)
        box(rail,gold,U+.084,v,.922,.004,.021,.021)
    if i%4==0:
        box(rail,red,U,v,.522,.177,.186,1.044)
        box(rail,metal,U,v,1.037,.196,.206,.051)
        lathe(rail,metal,U,v,1.06,[(.058,0),(.073,.019),(.049,.027),(.047,.052),(.062,.069),(.077,.09),(.079,.127),(.068,.147),(.053,.158),(.02,.17),(.0,.188)])
box(house,black,0,12,-.145,3.95,30,.24)
for i in range(-5,92):
    box(house,boards,0,i*.30,-.023,3.95,.297,.046)
box(house,black,1.81,12,1.55,.19,30,3.1)
box(house,black,.49,12,3.32,2.9,30,.18)
box(house,red,-.78,12,3.18,.115,30,.21)
for i in range(-2,55):
    box(house,black,.445,i*.52,3.18,2.78,.104,.135)
for i in range(12):
    v=1.85+i*2.1
    lathe(house,red,1.47,v,0,[(.19,0),(.17,.128),(.17,3.15)],40)
    for z in (.22,1.40,2.84):
        lathe(house,metal,1.47,v,z,[(.17,-.038),(.176,-.034),(.176,.034),(.17,.038)])
    box(house,red,1.44,v,3.012,.55,.42,.155)
    box(house,metal,1.44,v,2.942,.56,.43,.026)
    for j in range(12):
        box(house,boards,1.695,v+.175*j,1.53,.065,.035,2.47)
for z in (.36,1.34,1.41,2.73):
    box(house,red,1.665,12,z,.072,30,.055)
box(house,black,.05,26,1.55,3.65,.32,3.14)
for (collection,material),(points,faces) in buf.items():
    o=mesh(collection,material.name,points,faces,material)
    bev=o.modifiers.new('Edge catchlights','BEVEL')
    bev.width=.0032 if material!=metal else .0015
    bev.segments=2
    bev.limit_method='ANGLE'
    bev.angle_limit=.58
    bev.use_clamp_overlap=False
def sun(name,direction,color,energy):
    o=obj(rig,name,b.data.lights.new(name,'SUN'))
    o.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
    o.data.angle=.087
    o.data.color=color
    for f,intensity in [(481,.8),(530,1.01),(575,1.25),(619,.74),(654,1.0),(694,.87),(714,.82),(740,.04),(745,0)]:
        key(o.data,'energy',f,energy*intensity)
sun('Warm window',(.92,-.341,.38),(1,.451,.195),5.15)
sun('Light across the rail',(.81,-.182,-.63),(1,.46,.205),2.4)
sun('Violet skylight',(.14,-.921,-.871),(.48,.49,1),.95)
area('Rail | reflected sunset',(-4.2,1.0,-5.2),(-1.19,-.72,-3.2),2.04,1.5,(1,.40,.167),[(500,74),(581,120),(637,58),(690,90),(732,0)])
# A projected relief grid anchored to the photo. Face stays rigid. Deformation is local to cloth and loose strands.
m=mat('Silver in evening light | source RGBA')
tex=image(m,root/'02_processed/shot03_gallery/portrait.png')
source=tex.node
source.location=(-1305,380)
uvcoord=node(m,'TexCoord',-2040,231).outputs['UV']
sample=vec(m,'ADD',uvcoord,(-.0018,.0017,0),-1790,5)
adj=node(m,'TexImage',-1305,-58,sample)
adj.image=source.image
alpha=source.outputs['Alpha']
edge=mathop(m,'SUBTRACT',alpha,adj.outputs['Alpha'],-973,-119)
edge=mathop(m,'MAXIMUM',edge,0,-734,-92)
amber=vec(m,'MULTIPLY',edge,(.105,.036,.009),-477,-75)
tint=node(m,'RGB',-1015,735)
for f,cv in [(530,(.85,.689,.63,1)),(608,(1.00,.793,.694,1)),(637,(.748,.598,.628,1)),(669,(.869,.678,.642,1)),(701,(.77,.632,.722,1)),(723,(.624,.466,.56,1)),(740,(.38,.28,.37,1))]:
    key(tint.outputs[0],'default_value',f,cv)
relit=vec(m,'MULTIPLY',tex,tint.outputs[0],-720,412)
# Directional spill along the temple, sleeve and hand. Keep the shaded hem dark.
Y=node(m,'SeparateXYZ',-1210,-487,uvcoord).outputs['Y']
fade=node(m,'MapRange',-977,-407,Y,.21,.58,0.02,1.).outputs[0]
amber=vec(m,'MULTIPLY',amber,fade,-327,-98)
wash=vec(m,'ADD',uvcoord,(-.016,.005,0),-1740,-719)
behind=node(m,'TexImage',-1492,-693,wash)
behind.image=source.image
wash=mathop(m,'SUBTRACT',1,behind.outputs['Alpha'],-1183,-717)
wash=mathop(m,'MULTIPLY',wash,fade,-889,-646)
fill=mathop(m,'MULTIPLY',wash,alpha,-652,-628)
streak=vec(m,'MULTIPLY',fill,(.104,.034,.006),-443,-610)
buff=vec(m,'ADD',streak,amber,-244,-130)
relit=vec(m,'ADD',relit,buff,-168,292)
opaque=node(m,'Emission',20,301,relit,1.)
void=node(m,'BsdfTransparent',27,41)
shader=node(m,'MixShader',315,264,alpha,void.outputs[0],opaque.outputs[0])
output(m,shader.outputs[0])
vs=[];st=[];motion=[]
nx=160;ny=198
for j in range(ny+1):
    y=1200*(1-j/ny)
    for i in range(nx+1):
        x=389+963*i/nx
        u=.671+(x-976)/1200*9/16
        v=Cy-y/1200-.0025*smooth((y-1150)/50)
        def g(X,Y,w,h):return exp(-((x-X)/w)**2-((y-Y)/h)**2)
        depth=1.74-.115*g(985,325,182,248)-.161*g(786,465,99,222)-.118*g(866,714,198,136)-.215*g(471,851,132,185)+.106*g(1182,770,123,401)
        vs.append((X0+K*(u-.5)*depth,H*v*depth,-depth))
        st.append((x/1800,1-y/1200))
        motion.append((smooth((x-1034)/109)*smooth((y-501)/510),g(1169,492,72,46),g(940,714,172,160)))
actor=mesh(person,'03 | Silver ponytail and silk',vs,list(grid(nx,ny)),m,st,True)
actor.visible_shadow=actor.visible_glossy=actor.visible_diffuse=False
actor.shape_key_add(name='Photo')
for k,(label,delta) in enumerate([('Wind | loose hair',(.018,.003,-.004)),('Wind | bow ends',(.0048,.002,.0)),('Breathing | sleeve',(.001,.0047,.004))]):
    shape=actor.shape_key_add(name=label)
    shape.slider_min=-1
    for i,vert in enumerate(shape.data):
        vert.co+=Vector(delta)*motion[i][k]
    for f in range(480,750,4):
        rx=(f-616)
        amt=[.71*sin(rx*.058)+.21*sin(rx*.115),.51*sin(rx*.105+.9)+.31*sin(rx*.202),.84*sin(rx*.054)][k]
        key(shape,'value',f,amt)

# Folded petals in the gallery breeze. Translate through space under drag and flutter.
blossoms=[]
for i,tone in enumerate([(.876,.132,.184),(.86,.286,.38),(.94,.436,.445)]):
    m=mat('Somei | '+str(i))
    shade=node(m,'BsdfPrincipled',109,175)
    shade.inputs['Base Color'].default_value=(*tone,1)
    shade.inputs['Emission Color'].default_value=(*tone,1)
    shade.inputs['Emission Strength'].default_value=.49
    shade.inputs['Roughness'].default_value=.71
    output(m,shade.outputs[0])
    blossoms.append(m)
def petal(i,rad):
    verts=[]
    for j in range(11):
        t=j*.10
        w=.011+.375*sin(pi*t**1.42)**.44
        for k in range(7):
            d=(k-3)/3
            x=d*w+.043*sin(t*pi)
            y=t-.46-.097*(t**7)*exp(-14*d*d)
            z=.106*d*d*sin(pi*t)+.133*t*t+.08*d*t
            verts.append((x*rad,y*rad,z*rad))
    o=mesh(petals,'Sakura %02d'%i,verts,list(grid(6,10)),blossoms[i%3],smooth=True)
    o.visible_shadow=False
    return o
random.seed(143)
def drift(i,f0,depth,u,angle,sz=.035):
    phase=random.uniform(-pi,pi)
    vel=random.uniform(.252,.411)
    roll=random.uniform(2.6,5.8)
    o=petal(i,sz)
    for f in range(480,751,5):
        t=(f-f0)/30
        # Tangential wind, drag-limited descent, and periodic gliding.
        lateral=(u-.5)*K*depth+.149*t+.049*(sin(4*t+phase)-sin(phase))
        d=depth-.042*t+.062*sin(3.17*t+phase)
        h=-.047-depth*.026-vel*t+.021*sin(roll*t+phase)
        xx=X0-d*sin(angle)+lateral*cos(angle)
        zz=-d*cos(angle)-lateral*sin(angle)
        key(o,'location',f,(xx,h,zz))
        key(o,'rotation_euler',f,(phase+.67*sin(roll*t+phase),t*roll*.64+.41*cos(2*t),phase+t*1.44+.57*sin(roll*t)))
    for f,z in [(505,.001),(515+i%12,.25),(532+i%11,1.)]:key(o,'scale',f,(z,z,z))
    change(o,502,False)
for i in range(24):
    d=random.uniform(2.44,6.75)
    drift(i,random.randint(522,778),d,random.uniform(.03,.88),random.uniform(0,.87),random.uniform(.023,.048))
for i,(f,d,u,a,size) in enumerate([(559,1.81,.41,.86,.028),(579,2.21,.62,.58,.038),(616,.93,.19,.27,.029),(638,1.12,.35,.0,.024),(661,.65,.092,0,.022),(671,.54,.147,0,.025),(690,1.23,.41,0,.025),(712,.92,.101,0,.026),(723,1.62,.884,0,.029)],24):drift(i,f,d,u,a,size)

for c in [plates,person,rail,house,petals]:
    for o in c.objects:change(o)
for f,title in [(481,'Paper | gold centre'),(516,'Islands | sunset'),(567,'Keep | close roof'),(633,'Focus | eyes'),(712,'Track past post'),(746,'Covered | first frame'),(780,'Return')]:
    s.timeline_markers.new(title,frame=f)
if mode in ('clip','mask','save','audit'):
    def project(position):return world_to_camera_view(s,cam,Vector(position))
    # Keep foreground petals clear of the actual eye line and project the camera path for review.
    eye=Vector((X0+K*.171*1.622,H*(Cy-340/1200)*1.622,-1.622))
    trace=[];over=[]
    for f in range(481,781):
        s.frame_set(f)
        centre=project(eye)
        if f>=599 and f<736:
            for o in petals.objects:
                xy=project(o.location)
                if .04<xy.z<centre.z and abs(xy.x-centre.x)<.079 and abs(xy.y-centre.y)<.073:
                    over.append([f,o.name])
        if f in (481,490,514,542,568,585,610,633,674,711,742,745,746,749,752,780):
            trace.append(dict(frame=f,position=list(cam.location),lens=cam.data.lens,yaw_radians=cam.rotation_euler.y,focus_m=cam.data.dof.focus_distance,eye=[centre.x,1-centre.y]))
    data=dict(frames=300,petals=len(petals.objects),eye_risk=over,tracking=trace,packed={img.name:list(img.size) for img in b.data.images if img.packed_file})
    (out/'projection.json').write_text(json.dumps(data,indent=2))
    print('Eyes:',over,'Packed:',data['packed'])
    assert len(data['packed'])>=5
s.frame_set(674)
if mode=='clip' or mode=='save':
    s.render.resolution_x=3840
    s.render.resolution_y=2160
    s.cycles.samples=64
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot03_gallery_v01.blend'),compress=True)
    s.render.resolution_x=width
    s.render.resolution_y=round(width*9/16)
    s.cycles.samples=spp
if mode=='mask':
    for c in [plates,person,rail,house,petals,forest]:c.hide_render=True
    s.cycles.use_denoising=False
if len(frames)==2:frames=range(frames[0],frames[1]+1)
for f in frames:
    s.frame_set(f)
    s.render.filepath=str(out/mode/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
