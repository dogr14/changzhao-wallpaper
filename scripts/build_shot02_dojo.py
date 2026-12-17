"""Shot 02. Blender 5.3 from factory settings. No first-shot object other than the handoff leaf is linked."""
import bpy as b
from math import sin,cos,pi,exp,sqrt,radians
from mathutils import Vector
from pathlib import Path
import json,random
root=Path(__file__).resolve().parents[1]
dest=root/'05_render/preview/shot02_dojo'
dest.mkdir(exist_ok=True,parents=True)
assets=root/'03_diffusion/shot02_dojo_assets'
scenes=root/'04_blender/scenes'
assert b.app.background
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.name='02 | Camellia hall'
s.frame_start=241
s.frame_end=480
s.frame_set(241)
s.render.engine='CYCLES'
s.render.resolution_x,s.render.resolution_y=1920,1080
s.render.resolution_percentage=100
s.render.fps=30
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.film_transparent=True
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.35
s.render.filepath='//../../05_render/preview/shot02_dojo/film_'
s.view_settings.view_transform='Standard'
s.cycles.samples=56
s.cycles.max_bounces=1
s.cycles.diffuse_bounces=0
s.cycles.glossy_bounces=1
s.cycles.transparent_max_bounces=24
s.cycles.use_denoising=True
s.cycles.use_light_tree=True
s.world=b.data.worlds.new('Silver air')
s.world.color=(.004,.006,.017)
s.unit_settings.system='METRIC'
rng=random.Random(20261216)
K=(36*9792/8256)/35
H=K*9/16
X=2.48
Y=.69
D=21
roof=2.38
TR=.255
O=Vector((0,H*TR/2,TR))
def collection(name):
    c=b.data.collections.new(name)
    s.collection.children.link(c)
    return c
camera,portrait,room,trim,cups,plumes,lights,petals,leaf,veil=[collection(q) for q in (
    '01 | Dolly and plate lens','02 | Raised portrait','03 | Walls floor and rafters','04 | Crest relief',
    '05 | Twin rows of kagari','06 | Flame crowns','07 | Silver and amber','08 | Camellia and embers',
    '09 | Single leaf handoff','10 | Torch at threshold')]
def obj(c,name,data):
    o=b.data.objects.new(name,data)
    c.objects.link(o)
    return o
def key(p,path,f,val):
    setattr(p,path,val)
    p.keyframe_insert(data_path=path,frame=f)
def track(p,path,vals):
    for f,v in vals:key(p,path,f,v)
def live(o,start,end):
    for f,v in [(start-1,True),(start,False),(end,False),(end+1,True)]:
        key(o,'hide_render',f,v)
        key(o,'hide_viewport',f,v)
def camera_obj(name):
    c=obj(camera,name,b.data.cameras.new(name))
    c.data.lens=35
    c.data.sensor_fit='HORIZONTAL'
    c.data.sensor_width=K*35
    c.data.clip_start=.008
    c.data.clip_end=100
    c.data.display_size=.12
    return c
cam=camera_obj('Lens | retreat')
s.camera=cam
plate=camera_obj('Projection | hall')
plate.location=O
plate.hide_set(True)
plate.lock_location=plate.lock_rotation=(True,)*3
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=9
for f,z,x in [(241,0,0),(256,.004,0),(302,.043,-.014),(358,.100,-.021),(408,.161,.012),(445,.215,.028),(480,TR,.034)]:
    key(cam,'location',f,(x,z*H*.5,z))
for f,d,stop in [(241,.19,5.8),(245,.33,4.2),(250,1.12,2.5),(258,1.422,2.35),(301,1.46,2.4),
       (358,1.52,2.65),(410,1.585,2.65),(425,1.61,3.25),(441,1.632,4.20),(450,1.28,4.8),(459,.48,5.4),(468,.20,5.2),(480,.135,4.2)]:
    key(cam.data.dof,'focus_distance',f,d)
    key(cam.data.dof,'aperture_fstop',f,stop)
# Load the actual packed handoff leaf and its keyed material. The other scene is never written.
with b.data.libraries.load(str(scenes/'shot01_detail_v05.blend'),link=False) as (lib,req):
    req.objects=['Momiji | falling through the cut']
hero=req.objects[0]
leaf.objects.link(hero)
hero.parent=cam
hero.matrix_parent_inverse.identity()
live(hero,233,267)
b.ops.outliner.orphans_purge(do_recursive=True)
def mat(name):
    m=b.data.materials.new(name)
    m.use_nodes=True
    m.node_tree.nodes.clear()
    m.cycles.emission_sampling='NONE'
    return m
def node(m,t,x,y,*args,op=None,label=''):
    n=m.node_tree.nodes.new('ShaderNode'+t)
    n.location=(x,y)
    if label:n.label=label
    if op:n.operation=op
    for i,v in enumerate(args):
        if v is None:continue
        if isinstance(v,b.types.NodeSocket):m.node_tree.links.new(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    return n
def wire(m,v,z):m.node_tree.links.new(v,z)
def out(m,surf,x=1080,y=0):node(m,'OutputMaterial',x,y,surf)
def vop(m,op,a,b,x,y):return node(m,'VectorMath',x,y,a,b,op=op).outputs[0]
def op(m,fn,a,b,x,y):return node(m,'Math',x,y,a,b,op=fn).outputs[0]
def scale(m,col,val,x,y):return node(m,'VectorMath',x,y,col,None,None,val,op='SCALE').outputs[0]
def ramp(m,inp,a,b,lo,hi,x,y):return node(m,'MapRange',x,y,inp,a,b,lo,hi).outputs[0]
def tex(m,img,x=-1020,y=300,uv=None):
    n=node(m,'TexImage',x,y,uv)
    n.image=img;n.extension='EXTEND'
    return n
def img(path):
    i=b.data.images.load(str(path),check_existing=True)
    i.alpha_mode='STRAIGHT'
    return i
hall=img(assets/'hall.png')
person=img(root/'02_processed/shot02_test/portrait.png')
flame=img(assets/'fire.png')
assert tuple(person.size)==(8256,5504)
def mesh(c,name,verts,faces,m,uv=None,smooth=False):
    me=b.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.materials.append(m)
    if uv:
        layer=me.uv_layers.new(name='Plate coordinates')
        for l in me.loops:layer.data[l.index].uv=uv[l.vertex_index]
    if smooth:
        for p in me.polygons:p.use_smooth=True
    me.update()
    return obj(c,name,me)
def grid(c,name,nx,ny,fn,m,reverse=False):
    pts=[];uv=[];quads=[]
    for j in range(ny+1):
        for i in range(nx+1):
            p,st=fn(i/nx,j/ny)
            pts.append(p);uv.append(st)
            if i*j:
                k=j*(nx+1)+i
                q=(k-nx-2,k-1,k,k-nx-1)
                quads.append(q[::-1] if reverse else q)
    return mesh(c,name,pts,quads,m,uv,True)
def ray(u,v,d):return Vector(((u-.5)*K*d,(.5-v)*H*d,-d))
def plate_uv(p):
    x,y,z=Vector(p)-O
    return .5-x/(z*K),.5-y/(z*H)
def gauss(x,a,r):return exp(-((x-a)/r)**2)
def ellipse(x,y,a,b,w,h):return gauss(x,a,w)*gauss(y,b,h)
def smooth(x):
    t=max(0,min(1,x))
    return t*t*(3-2*t)
def box(c,name,p,d,m,bevel=0):
    x,y,z=[a/2 for a in d]
    o=mesh(c,name,[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],
        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(0,4,7,3)],m)
    o.location=p
    if bevel:
        a=o.modifiers.new('Lapped corners','BEVEL');a.width=bevel;a.segments=2
    return o
def lamp(name,pos,col,r,values,kind='POINT'):
    d=b.data.lights.new(name,kind)
    o=obj(lights,name,d)
    o.location=pos
    d.color=col
    if kind=='POINT':d.shadow_soft_size=r
    else:d.size=r
    track(d,'energy',values)
    return o
def follow(socket,o,factor):
    f=socket.driver_add('default_value')
    v=f.driver.variables.new()
    v.name='watts'
    v.targets[0].id_type='LIGHT'
    v.targets[0].id=o.data
    v.targets[0].data_path='energy'
    f.driver.expression='watts*'+str(factor)
def simple(name,col,rough,metal):
    m=mat(name)
    a=node(m,'BsdfPrincipled',-100,0)
    a.inputs['Base Color'].default_value=(*col,1)
    a.inputs['Roughness'].default_value=rough
    a.inputs['Metallic'].default_value=metal
    a.inputs['Emission Color'].default_value=(*col,1)
    a.inputs['Emission Strength'].default_value=.145
    out(m,a.outputs[0],264)
    return m
iron=simple('Burnished iron',(.044,.022,.016),.36,.65)
gold=simple('Aged brass',(.435,.213,.06),.29,.78)
cold=[(241,.29),(248,.65),(259,.97),(302,.88),(330,.61),(358,.42),(385,.86),(405,1.04),(430,.70),(448,.52),(464,.36),(480,.15)]
# Reconstruct the projection on four long perpendicular surfaces plus the dark end of the hall.
def plate_mat(name,ambient,tone,response=0,spec=0):
    m=mat(name)
    t=tex(m,hall)
    color=vop(m,'MULTIPLY',t.outputs[0],tone,-625,360)
    em=node(m,'Emission',-234,361,color,label='Window light')
    track(em.inputs[1],'default_value',[(f,v*ambient) for f,v in cold])
    shader=em.outputs[0]
    if response:
        tint=vop(m,'ADD',t.outputs[0],(.025,.02,.018),-636,-33)
        albedo=scale(m,tint,response,-411,-47)
        if spec:
            bs=node(m,'BsdfPrincipled',-98,-67)
            wire(m,albedo,bs.inputs['Base Color'])
            bs.inputs['Roughness'].default_value=.236
            bs.inputs['Specular IOR Level'].default_value=spec
            st=node(m,'TexCoord',-1190,-430).outputs['UV']
            st=vop(m,'MULTIPLY',st,(91,508,1),-950,-446)
            n=node(m,'TexNoise',-719,-440,st)
            n.inputs['Scale'].default_value=1.18
            n.inputs['Detail'].default_value=2.35
            bump=node(m,'Bump',-424,-384)
            bump.inputs['Strength'].default_value=.37
            bump.inputs['Distance'].default_value=.0019
            wire(m,n.outputs[0],bump.inputs['Height']);wire(m,bump.outputs[0],bs.inputs['Normal'])
        else:bs=node(m,'BsdfDiffuse',-98,-65,albedo)
        shader=node(m,'AddShader',382,242,shader,bs.outputs[0]).outputs[0]
    out(m,shader,730,244)
    return m
wallmat=plate_mat('Camellia | panel lacquer',.79,(.83,.83,1.07),.32)
ceiling=plate_mat('Kumiki | shadow',.76,(.89,.82,1.12))
boards=plate_mat('Keyaki | sealed floor',.94,(.98,.84,1.17),.115,.235)
night=plate_mat('Distant hall | falloff',.67,(.80,.78,1.21))
def proj(q):
    p=Vector(q)+O
    return p,plate_uv(p)
def depth(t):return 1/(1/1.55*(1-t)+t/D)
for sign in (-1,1):
    side='Left' if sign<0 else 'Right'
    def wall(u,v):
        return proj((sign*X,roof-(roof+Y)*v,-depth(u)))
    grid(room,side+' | cedar and painted panels',230,20,wall,wallmat,sign>0)
    # Each hem rolls forward a few centimetres, cut from the same projection as the walls.
    def curtain(u,v):
        x=.108+.123*u
        U=x if sign<0 else 1-x
        V=(-.026+.176*u)*(1-v)+(.265+.088*u)*v
        dist=X/abs((U-.5)*K)
        dist-=(.009+.021*sin(19*u)**2+.027*v)
        return O+ray(U,V,dist),(U,1-V)
    flag=grid(trim,side+' | embroidered crest',48,28,curtain,wallmat)
    flag.shape_key_add(name='Rest')
    sk=flag.shape_key_add(name='Silk | pinned seam')
    sk.slider_min=-1
    for p in flag.data.vertices:
        u=(p.index%49)/48;v=(p.index//49)/28
        w=v*v*sin(pi*u)
        sk.data[p.index].co+=Vector((-.011*sign*w,.006*w*sin(9*u),.018*w))
    for f in range(241,483,4):key(sk,'value',f,.64*sin(.075*f+sign)+.28*sin(.117*f+.7))
grid(room,'Floor | reflective planks',38,282,lambda u,v:proj((X*(2*u-1),-Y,-depth(1-v))),boards)
grid(room,'Ceiling | gilt beams',32,224,lambda u,v:proj((X*(2*u-1),roof,-depth(1-v))),ceiling,True)
grid(room,'Black distance',32,16,lambda u,v:proj((X*(2*u-1),roof-(roof+Y)*v,-D+.002)),night)
print('ROOM AND LENS',flush=True)
# Portrait relief. Project the full 8256x5504 source. Pin the lower sightline through the entire camera retreat.
m=mat('Portrait | silver rim and protected bounce')
t=tex(m,person)
em=node(m,'Emission',-255,350,t.outputs[0])
track(em.inputs[1],'default_value',[(241,.26),(248,.7),(258,.91),(297,.86),(336,.66),(356,.49),(389,.89),
                                     (407,.94),(426,.79),(445,.68),(465,.45),(479,.21)])
lum=node(m,'RGBToBW',-698,-363,t.outputs[0]).outputs[0]
roll=ramp(m,lum,.24,.89,1,.105,-488,-320)
weight=node(m,'Attribute',-712,-75)
weight.attribute_name='Candle bounce'
gain=op(m,'MULTIPLY',roll,weight.outputs['Fac'],-257,-200)
albedo=scale(m,t.outputs[0],gain,-39,-18)
bs=node(m,'BsdfDiffuse',178,-16,albedo)
srf=node(m,'AddShader',399,163,em.outputs[0],bs.outputs[0])
mask=node(m,'MixShader',704,200,t.outputs[1],node(m,'BsdfTransparent',389,-194).outputs[0],srf.outputs[0])
out(m,mask.outputs[0])
nx,ny=148,266
def coords(i,j):
    return 398+612*i/nx,-200+(5504/6+200)*j/ny
def human(u,v):
    x,y=coords(u*nx,v*ny)
    # Only continue the topmost few rows into the headroom, never repeat a finger.
    q=min(5504/6,max(0,y))
    if y<0:
        q=min(16,-y*.165)
        x=x-.156*(y-q)
    d=1.613-.188*ellipse(x,q,700,386,151,191)-.112*ellipse(x,q,680,735,160,264)
    d-=.249*gauss(x,535+.842*q,126)*gauss(q,153,337)
    d-=.177*gauss(x,885-.64*(q-473),124)*gauss(q,513,184)
    d-=.159*gauss(x,499+.205*q,55)
    d-=.022*ellipse(x,q,696,470,32,52)
    y2=y+8*max(0,v*ny-ny+1)
    p=ray((768+6*(398+612*u))/9792,(2+6*y2)/5508,d)
    return p,(x/1376,min(.99968,max(.0003,1-6*q/5504)))
actor=grid(portrait,'Raised portrait | full sensor',nx,ny,human,m)
me=actor.data
attr=me.attributes.new('Candle bounce','FLOAT','POINT')
actor.shape_key_add(name='Rest')
for tag in ['Chest | inhale','Silk | afterwind','Cord | silver tips']:
    a=actor.shape_key_add(name=tag)
    a.slider_min=-1
ribs,cloth,cord=list(me.shape_keys.key_blocks)[1:]
for i,v in enumerate(me.vertices):
    x,y=coords(i%(nx+1),i//(nx+1))
    attr.data[i].value=.082+.265*ellipse(x,y,852,548,104,356)+.145*ellipse(x,y,583,525,95,277)
    w=ellipse(x,y,785,718,108,135)*smooth((y-565)/119)*smooth((y-490)/120)*smooth((y-603)/55)*smooth((916-y)/65)*smooth((x-675)/76)
    ribs.data[i].co+=Vector((.0025*w,.0024*w,.005*w))
    w=ellipse(x,y,535,759,49,151)*smooth((y-565)/50)*smooth((915-y)/80)
    cloth.data[i].co+=Vector((.0037*w,.0016*w,.004*w))
    w=(ellipse(x,y,580,515,17,37)+.85*ellipse(x,y,534,470,18,34)+.48*ellipse(x,y,521,568,30,69))*smooth((604-x)/13)*smooth((y-428)/29)
    cord.data[i].co+=Vector((-.0054*w,.0016*w,.002*w))
for f in range(240,484,3):
    key(ribs,'value',f,.76*sin(.052*f-.4)+.155*cos(.102*f))
    key(cloth,'value',f,.46*sin(.052*f-.85)+.28*sin(.164*f)+.19*sin(.26*f))
    key(cord,'value',f,.48*sin(.095*f)+.34*sin(.18*f+1)+.125*cos(.29*f))
actor.visible_shadow=False
moon=lamp('Window | violet edge',(.94,1.15,-.57),(.51,.56,1),1.12,[(f,9.4*v) for f,v in cold],'AREA')
moon.rotation_euler=(Vector((0,0,-1.42))-moon.location).to_track_quat('-Z','Y').to_euler()
hot=lamp('Threshold | face bounce',(.47,-.49,-.22),(1,.292,.055),.33,
         [(241,0),(264,1.6),(318,2.1),(356,.65),(386,2.5),(410,3.1),(432,10),(451,19),(460,29),(465,23),(475,32),(480,24)])
# Carved torch cups, tapered square sections and a brass rim around a luminous well.
def ironwork():
    pts=[];fs=[]
    levels=[(-.162,.046),(-.127,.076),(-.025,.108),(0,.138),(.011,.137),(.009,.116),(-.07,.071)]
    for y,r in levels:
        for x,z in ((1,1),(-1,1),(-1,-1),(1,-1)):pts.append((x*r,y,z*r))
    for j in range(1,len(levels)):
        for k in range(4):
            a=(j-1)*4+k
            d=(j-1)*4+(k+1)%4
            fs.append((a,d,d+4,a+4))
    fs.append((0,1,2,3))
    fs.append((24,27,26,25))
    o=mesh(cups,'Kagari | flared cup',pts,fs,iron)
    o.data.materials.append(gold)
    for p in o.data.polygons:
        if p.index//4 in (0,3,4):p.material_index=1
    mod=o.modifiers.new('Worn lip','BEVEL');mod.width=.0022;mod.segments=2
    return o
cup=ironwork()
# The brass camellia perforations sit flush with each flared face.
def florets():
    pts=[];fs=[]
    for side in range(4):
        az=side*pi/2
        for j in range(5):
            a=2*pi*j/5
            face=[]
            for k in range(10):
                t=2*pi*k/10
                u=.023+.014*cos(t);v=.0085*sin(t)
                x=u*sin(a)+v*cos(a)
                y=-.077+u*cos(a)-v*sin(a)
                z=.077+.314*(y+.127)
                face.append(len(pts))
                pts.append((x*cos(az)+z*sin(az),y,-x*sin(az)+z*cos(az)))
            fs.append(face)
    return pts,fs
lightmat=mat('Pierced gold | ember')
out(lightmat,node(lightmat,'Emission',300,0,(1,.395,.061,1),2.4).outputs[0])
flower=mesh(cups,'Gilt petals | pierced face',*florets(),lightmat)
def instance(o,name,p,scale=1):
    q=o.copy()
    q.name=name
    cups.objects.link(q)
    q.location=p
    q.scale=(scale,)*3
    return q
# Shader time flows in local 3D, so each flame has independent convection and edge turbulence.
def billow(m,coord,seed,speed,x,y,stretch=(3.4,2.4,3.0)):
    q=vop(m,'MULTIPLY',coord,stretch,x,y)
    add=node(m,'VectorMath',x+178,y,q,(0,0,0),op='ADD',label='Advect')
    for f in (240,480):key(add.inputs[1],'default_value',f,(seed,-speed*(f-240)/30,seed*.58))
    n=node(m,'TexNoise',x+402,y,add.outputs[0])
    n.inputs['Scale'].default_value=1
    n.inputs['Detail'].default_value=3.4
    n.inputs['Roughness'].default_value=.58
    return n
def flow_material(j,o):
    m=mat('Fire | rising thread %02d'%j)
    uv=node(m,'TexCoord',-1940,123).outputs['UV']
    n=billow(m,uv,j*5.123,2.95+.32*sin(j),-1725,-146)
    h=node(m,'SeparateXYZ',-1481,491,uv).outputs[1]
    amp=ramp(m,h,0,.83,.048,.25,-1222,518)
    q=vop(m,'SUBTRACT',n.outputs[1],(.5,.5,.5),-1100,-112)
    shift=scale(m,q,amp,-868,73)
    st=vop(m,'ADD',uv,shift,-638,133)
    t=tex(m,flame,-425,117,st)
    t.extension='CLIP'
    radiance=node(m,'Emission',89,109,t.outputs[0])
    follow(radiance.inputs[1],o,.69)
    empty=node(m,'BsdfTransparent',95,-150)
    out(m,node(m,'AddShader',345,53,empty.outputs[0],radiance.outputs[0]).outputs[0],599)
    return m
def crown(u,v):
    a=u-.5
    return (a*.354,.318*v-.015,.095*cos(4*a)*sin(2.7*v)-.023),(u,v)
paths=[]
for side in (-1,1):
    for i,d in enumerate([4.21,5.94,8.11,10.58,13.34,16.46,19.78]):
        j=i+(7 if side>0 else 0)
        name=('West' if side<0 else 'East')+' %02d'%(i+1)
        p=O+Vector((side*(X-.295),.311,-d))
        if j==0:
            cup.location=p
            flower.location=p
        else:
            instance(cup,name+' | bowl',p)
            instance(flower,name+' | blossom',p)
        box(cups,name+' | post',p+Vector((side*.259,-.147,0)),(.058,.346,.114),iron,.006)
        box(cups,name+' | arm',p+Vector((side*.121,-.18,0)),(.322,.048,.069),iron,.004)
        box(cups,name+' | piping',p+Vector((side*.121,-.179,0)),(.329,.012,.073),gold,.002)
        box(cups,name+' | coals',p,(.235,.018,.231),lightmat,.005)
        phase=rng.uniform(0,9)
        def flick(f):
            return (.98+.125*sin(.347*f+phase)+.096*sin(.67*f+j*3.2)+.079*sin(.171*f+2*j))
        def swell(f):
            return .955-.37*gauss(f,354,18)+.107*sin(.072*f-.75*i)
        values=[(f,6.1*flick(f)*swell(f)*(.73**i)) for f in range(240,483,2)]
        o=lamp(name+' | flame',p+Vector((0,.113,.012)),(1,.321,.058),.083,values)
        o.data.use_shadow=i<3
        paths.append(o.name)
        m=flow_material(j,o)
        for k in range(2 if i<3 else 1):
            q=grid(plumes,name+' | plume '+str(k),9,14,crown,m)
            q.visible_shadow=False
            q.visible_glossy=False
            q.visible_diffuse=False
            q.location=p
            for f in range(240,484,3):
                r=flick(f-3*k)
                key(q,'rotation_euler',f,(.089*cos(f*.32+j),side*(-.55+k*1.32)+.14*sin(.154*f+j),.16*sin(.33*f+phase+k)+.128*sin(.23*f+j)))
                key(q,'scale',f,((1-.24*k)*(.94+.077*sin(f*.32+j)),(.98-.31*k)*r*(1+.09*cos(j*5)),.85))
print('KAGARI',len(paths),flush=True)
# A draft through the door moves a few real curved petals. Keep both eyes clear.
pink=simple('Camellia | pearl shell',(.81,.245,.31),.41,0)
bs=next(n for n in pink.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs['Emission Strength'].default_value=.46
def shell(u,v):
    x=(u-.5)*sin(pi*(.002+.994*v))**.62
    return (.68*x,v-.48,.22*abs(x)+.18*(v-.4)**2+.12*x*v),(u,v)
prototype=grid(petals,'Petal | 00',6,9,shell,pink)
for j in range(22):
    o=prototype if j==0 else obj(petals,'Petal | %02d'%j,prototype.data)
    side=(-1,1)[j%2]
    phase=rng.random()*6.28
    a=rng.randint(213,382)
    span=rng.randint(60,103)
    z=rng.uniform(1.7,3.52) if j%4 else rng.uniform(.61,1.15)
    size=rng.uniform(.017,.030)
    o.scale=(size,)*3
    u0=.5+side*rng.uniform(.22,.49)
    live(o,a-2,min(460,a+span+3))
    for f in range(a-3,a+span+6,3):
        t=(f-a)/span
        r=phase+9.2*t+.38*sin(f*.184)
        u=u0+.049*sin(r)-.071*t+.022*cos(1.47*r)
        v=-.24+1.70*t+.036*sin(r*1.7)
        key(o,'location',f,ray(u,v,z*(1+.062*cos(r))))
        key(o,'rotation_euler',f,(.2+.81*sin(r*1.4),1.14*cos(r+.36),phase+3.6*t+.65*sin(r)))
# Small embers from a single threshold fire. Glowing points move on distinct air currents.
ember=mat('Cinders | orange')
out(ember,node(ember,'Emission',0,0,(1,.262,.035,1),3.56).outputs[0])
spark=mesh(petals,'Cinder | 00',[(1,0,0),(-1,0,0),(0,2,0),(0,-2,0),(0,0,1),(0,0,-1)],
         [(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)],ember)
for j in range(49):
    o=spark if j==0 else obj(petals,'Cinder | %02d'%j,spark.data)
    o.parent=cam
    o.visible_shadow=False
    start=rng.randint(395,456)
    span=rng.randint(23,56)
    live(o,start-1,min(475,start+span+1))
    u=rng.uniform(.13,1.03)
    if .39<u<.62:u+=.26
    z=rng.uniform(.71,1.45)
    size=rng.uniform(.00036,.00098)
    for f in range(start,start+span+4,3):
        t=(f-start)/span
        q=smooth(t*7)*smooth((1-t)*3)
        key(o,'location',f,ray(u-.115*t+.028*sin(7*t+j),1.09-1.23*t+.028*sin(j+6*t),z*(1-.29*t)))
        key(o,'scale',f,(size*q,)*3)
        key(o,'rotation_euler',f,(0,0,.35*cos(f*.29+j)))
# Lens fire: independently moving hot sheets with convecting 3D texture coordinates.
def lip(u,v):
    a=u-.5
    return (K*a,H*v,.092*sin(a*6.2)*sin(v*4)+.086*a*a),(u,v)
def rim_material(label,j):
    m=mat(label)
    uv=node(m,'TexCoord',-1910,410).outputs['UV']
    n=billow(m,uv,j*4.16+1.3,2.5,-1660,-150,(3.65,2.7,1))
    swirl=vop(m,'SUBTRACT',n.outputs[1],(.5,)*3,-1021,-26)
    st=vop(m,'ADD',uv,scale(m,swirl,.247,-805,-28),-595,135)
    t=tex(m,flame,-374,188,st)
    t.extension='CLIP'
    color=vop(m,'MULTIPLY',t.outputs[0],(1.58,1.41,1.25),-48,396)
    fire=node(m,'Emission',202,347,color)
    r=node(m,'SeparateXYZ',-86,-52,t.outputs[0]).outputs[0]
    alpha=ramp(m,r,.004,.39,0,.992,130,-92)
    empty=node(m,'BsdfTransparent',387,-242)
    mix=node(m,'MixShader',628,180,alpha,empty.outputs[0],fire.outputs[0])
    out(m,mix.outputs[0],870)
    return m
# Each tuple gives frame, horizontal centre, base, width, height, optical depth.
sheets=[
 [(405,.94,1.49,.55,.40,.328),(417,.945,1.38,.57,.48,.301),(426,.931,1.27,.73,.67,.279),
  (436,.967,1.28,.92,.98,.234),(445,.921,1.25,1.05,1.31,.196),(455,.889,1.24,1.33,1.66,.159),
  (465,.777,1.31,1.94,2.17,.131),(480,.67,1.51,2.9,3.17,.084)],
 [(412,.098,1.55,.57,.43,.310),(427,.19,1.442,.78,.50,.27),(438,.112,1.375,.85,.69,.209),
  (449,.135,1.265,1.17,.93,.191),(455,.178,1.355,1.47,1.44,.157),(464,.245,1.393,1.74,1.95,.124),
  (480,.32,1.67,3.1,2.82,.081)],
 [(426,.535,1.484,.83,.393,.253),(437,.587,1.37,1.14,.52,.220),(445,.54,1.389,1.45,.68,.189),
  (451,.58,1.288,1.7,.778,.165),(458,.554,1.332,1.93,1.087,.143),(467,.51,1.382,2.26,1.685,.116),
  (480,.444,1.58,3.84,2.85,.076)]]
for j,seq in enumerate(sheets):
    m=rim_material('Fire | lens edge %d'%j,j)
    def fn(u,v):
        p,st=lip(u,v)
        return p,(1-u if j==1 else u,v)
    o=grid(veil,'Jet | %d'%j,26,22,fn,m)
    o.parent=cam
    live(o,seq[0][0],480)
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
    for f,x,y,w,h,d in seq:
        key(o,'location',f,ray(x,y,d))
        key(o,'scale',f,(w*d,h*d,d*.69))
# Dense moving inner glow. An advected contour rises through the different flame layers,
# reaching full coverage on frame 475. The colour stays amber so the transition never flashes white.
core=mat('Fire | molten centre')
uv=node(core,'TexCoord',-2160,410).outputs['UV']
n=billow(core,uv,.861,2.72,-1950,-94,(4.3,2.78,1))
fine=billow(core,uv,2.719,4.16,-1950,-632,(9.71,4.83,1))
fac=op(core,'ADD',n.outputs[0],op(core,'MULTIPLY',fine.outputs[0],.266,-1224,-502),-1001,-160)
tint=node(core,'ValToRGB',-717,-338,fac)
r=tint.color_ramp
r.elements[0].position=.29;r.elements[0].color=(.59,.035,.002,1)
r.elements[1].position=.977;r.elements[1].color=(1.18,.783,.232,1)
r.elements.new(.535).color=(1.06,.172,.007,1)
r.elements.new(.797).color=(1.19,.544,.057,1)
glow=node(core,'Emission',203,-236,tint.outputs[0])
height=node(core,'SeparateXYZ',-1231,680,uv).outputs[1]
a=op(core,'SUBTRACT',fac,height,-690,620)
rise=node(core,'Math',-391,569,a,0,op='ADD',label='Cross the fire')
track(rise.inputs[1],'default_value',[(431,-1.36),(445,-.779),(453,-.518),(461,-.251),(468,.224),(473,.747),(475,1.33),(480,1.65)])
opacity=ramp(core,rise.outputs[0],-.111,.252,0,1,-112,516)
mix=node(core,'MixShader',530,178,opacity,node(core,'BsdfTransparent',188,158).outputs[0],glow.outputs[0])
out(core,mix.outputs[0],802)
def curtain_fire(u,v):
    return ray(2*u-.5,1.5-2*v,.056),((u-.5)*1.65+.5,(v-.5)*1.65+.5)
o=grid(veil,'Heart | cover 475 to 480',2,2,curtain_fire,core)
o.parent=cam
o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
live(o,431,480)
# Restrained halation concentrated on the flame highlights.
nt=b.data.node_groups.new('Kagari | lens glow','CompositorNodeTree')
s.compositing_node_group=nt
nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
rl=nt.nodes.new('CompositorNodeRLayers')
gl=nt.nodes.new('CompositorNodeGlare')
gl.inputs['Type'].default_value='Fog Glow'
gl.inputs['Threshold'].default_value=1.02
gl.inputs['Size'].default_value=.56
gl.inputs['Strength'].default_value=.34
a=nt.nodes.new('NodeGroupOutput')
rl.location=(-436,0);gl.location=(-39,0);a.location=(360,0)
nt.links.new(rl.outputs['Image'],gl.inputs[0]);nt.links.new(gl.outputs[0],a.inputs[0])
for f,title in [(241,'Leaf | in'),(258,'Eyes'),(354,'Overcast'),(405,'Moon returns'),(422,'Entrance warmth'),(448,'Fire at lens'),(475,'Through the flame')]:
    s.timeline_markers.new(title,frame=f)
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.region_3d.view_perspective='CAMERA'
        sp.shading.color_type='TEXTURE'
        sp.overlay.show_overlays=False
s.frame_set(300)
b.context.view_layer.update()
b.ops.file.pack_all()
report={'images':{i.name:list(i.size) for i in b.data.images if i.packed_file},'num_objects':len(s.objects),'rows':paths,'frames':[241,480]}
print(report)
assert len(report['images'])==4
(dest/'scene.json').write_text(json.dumps(report,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(scenes/'shot02_dojo_v01.blend'),compress=True)
