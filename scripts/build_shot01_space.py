"""Headless Blender 5.3: build Shot 01 as a new scene, preserving layout v01."""
from pathlib import Path
import sys, json, math
from math import sin,cos,exp,pi
import bpy as b
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'05_render/preview/shot01_space'
OUT.mkdir(parents=True,exist_ok=True)
SCENES=ROOT/'04_blender/scenes'
ASSETS=ROOT/'04_blender/assets/shot01'
TARGET=SCENES/'shot01_space_v02.blend'
assert b.app.background
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.name='01 | Under the maple'
s.render.engine='CYCLES'
s.cycles.samples=48
s.cycles.max_bounces=2
s.cycles.transparent_max_bounces=10
s.cycles.use_denoising=True
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.03
s.render.resolution_x,s.render.resolution_y=1920,1080
s.render.resolution_percentage=100
s.render.fps=30
s.frame_end=240
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.film_transparent=True
s.render.filepath='//../../05_render/preview/shot01_space/film_'
s.view_settings.view_transform='Standard'
s.world=b.data.worlds.new('Indigo / weak ambient')
key_world=[(1,(.006,.009,.018)),(234,(.006,.009,.018)),(240,(0,0,0))]
for frame,color in key_world:
    s.world.color=color
    s.world.keyframe_insert(data_path='color',frame=frame)
s.unit_settings.system='METRIC'
s.render.use_file_extension=True
s['source_canvas']='9792x5508, DSC_2469 at (768,2)'
s['layout_note']='35 mm, horizontal overscan, approximate depths in metres; render camera moves, UV stays fixed.'
def group(name):
    col=b.data.collections.new(name)
    s.collection.children.link(col)
    return col
C,P,F,L,E,G,A=[group(x) for x in ('01 | Projection + Dolly','02 | Portrait MASTER','03 | Foreground foliage','04 | Stone lantern','05 | Path and creek','06 | Forest and torii','07 | Practical lighting')]
def obj(c,name,data=None):
    o=b.data.objects.new(name,data)
    c.objects.link(o)
    return o
def mesh(c,name,v,f,m,uv=None,smooth=False):
    d=b.data.meshes.new(name)
    d.from_pydata(v,[],f)
    d.update()
    if uv:
        u=d.uv_layers.new(name='Projection UV')
        for loop in d.loops:u.data[loop.index].uv=uv[loop.vertex_index]
    if smooth:
        for p in d.polygons:p.use_smooth=True
    d.materials.append(m)
    return obj(c,name,d)
def key(o,attr,values):
    for f,val in values:
        setattr(o,attr,val)
        o.keyframe_insert(data_path=attr,frame=f)
def mat(name):
    m=b.data.materials.new(name)
    m.use_nodes=True
    nt=m.node_tree
    nt.nodes.clear()
    def n(t,x,y=0):
        a=nt.nodes.new('ShaderNode'+t)
        a.location=x,y
        return a
    return m,n,nt.links.new,n('OutputMaterial',880)
def drive(socket,light,factor):
    fc=socket.driver_add('default_value')
    var=fc.driver.variables.new()
    var.name='power'
    var.targets[0].id_type='LIGHT'
    var.targets[0].id=light.data
    var.targets[0].data_path='energy'
    fc.driver.expression=f'power*{factor}'
def light(name,kind,p,color,radius,values,target=None):
    o=obj(A,name,b.data.lights.new(name,kind))
    o.location=p
    o.data.color=color
    if kind=='AREA':
        o.data.shape='DISK'
        o.data.size=radius
        o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    else:o.data.shadow_soft_size=radius
    key(o.data,'energy',values)
    return o
# Upper-left photo coordinates, projection camera looking down -Z, +Y up.
SENSOR=36*9792/8256
K=SENSOR/35
def ray(u,v,d):return ((u-.5)*d*K,(.5-v)*d*K*9/16,-d)
def cam(name):
    o=obj(C,name,b.data.cameras.new(name))
    o.data.sensor_fit='HORIZONTAL'
    o.data.sensor_width=SENSOR
    o.data.lens=35
    o.data.clip_start=.008
    o.data.clip_end=70
    o.data.display_size=.16
    return o
base=cam('Projection_35mm | locked')
base.hide_set(True)
base.lock_location=base.lock_rotation=(True,)*3
dolly=cam('Camera | wind push')
s.camera=dolly
# A small pull back before the wipe avoids losing the stone lantern.
key(dolly,'location',[(1,(0,0,0)),(85,(.014,.003,-.028)),(157,(.005,.005,-.046)),(202,(-.010,0,-.059)),(240,(-.030,-.006,-.070))])
focus=obj(C,'Focus | iris')
focus.empty_display_size=.018
dolly.data.dof.use_dof=True
dolly.data.dof.focus_object=focus
dolly.data.dof.aperture_fstop=1.65
dolly.data.dof.aperture_blades=9
lamp=light('Lantern | amber key','SPOT',(.38,.09,-.927),(1,.488,.168),.085,
   [(1,16),(43,22),(89,11),(127,3.5),(145,11),(168,32),(176,26),(186,30),(211,19),(235,5),(240,0)])
lamp.rotation_euler=(Vector((.256,.176,-1.41))-lamp.location).to_track_quat('-Z','Y').to_euler()
lamp.data.spot_size=1.62
lamp.data.spot_blend=.92
ember=light('Lantern | spill under stone','POINT',(.295,-.008,-.715),(1,.345,.083),.036,[])
fc=ember.data.driver_add('energy')
power=fc.driver.variables.new()
power.name='power'
power.targets[0].id_type='LIGHT'
power.targets[0].id=lamp.data
power.targets[0].data_path='energy'
fc.driver.expression='power*.0048'
moon=light('Canopy | silver','AREA',(.92,1.65,-1.07),(.42,.64,1),1.12,
   [(1,28),(90,53),(127,6),(171,18),(205,34),(235,10),(240,0)],(0,0,-1.4))
cold=[(1,.81),(62,.9),(95,1.06),(127,.29),(146,.37),(171,.73),(205,.84),(234,.39),(240,0)]
# Keep photographic radiance as the base; a second diffuse lobe responds to actual light direction.
def projection(name,path,alpha=False,radiance=1,receive=0,character=False):
    m,n,link,out=mat(name)
    tex=n('TexImage',-1050,200)
    tex.image=b.data.images.load(str(path),check_existing=True)
    tex.image.alpha_mode='STRAIGHT'
    tex.extension='CLIP' if alpha else 'EXTEND'
    tex.interpolation='Linear'
    em=n('Emission',-325,295)
    em.label='Baked ambient / canopy'
    if not character:
        tint=n('VectorMath',-588,300)
        tint.operation='MULTIPLY'
        tint.inputs[1].default_value=(.8,.96,1.22)
        link(tex.outputs[0],tint.inputs[0])
        link(tint.outputs[0],em.inputs[0])
    else:link(tex.outputs[0],em.inputs[0])
    key(em.inputs[1],'default_value',[(f,x*radiance) for f,x in cold])
    surface=em.outputs[0]
    if receive:
        mul=n('VectorMath',-578,-34)
        mul.operation='SCALE'
        link(tex.outputs[0],mul.inputs[0])
        mul.inputs['Scale'].default_value=receive
        if character:
            attr=n('Attribute',-1090,-180)
            attr.attribute_name='Practical response'
            # Smooth highlight rolloff in linear light.
            grey=n('RGBToBW',-1070,-385)
            link(tex.outputs[0],grey.inputs[0])
            fall=n('MapRange',-840,-385)
            link(grey.outputs[0],fall.inputs[0])
            for j,x in enumerate([.35,.98,1,.21],1):fall.inputs[j].default_value=x
            factor=n('Math',-580,-345)
            factor.operation='MULTIPLY'
            link(attr.outputs['Fac'],factor.inputs[0]);link(fall.outputs[0],factor.inputs[1])
            link(factor.outputs[0],mul.inputs['Scale'])
        diffuse=n('BsdfDiffuse',-258,-16)
        link(mul.outputs[0],diffuse.inputs['Color'])
        mix=n('AddShader',38,170)
        link(surface,mix.inputs[0]);link(diffuse.outputs[0],mix.inputs[1])
        surface=mix.outputs[0]
    if alpha:
        mix=n('MixShader',604,8)
        link(tex.outputs['Alpha'],mix.inputs[0])
        link(n('BsdfTransparent',306,-110).outputs[0],mix.inputs[1])
        link(surface,mix.inputs[2])
        surface=mix.outputs[0]
    link(surface,out.inputs['Surface'])
    m.cycles.emission_sampling='NONE'
    return m
def grid(c,name,nx,ny,fn,m):
    verts,uv,faces=[],[],[]
    for j in range(ny+1):
        for i in range(nx+1):
            xyz,st=fn(i/nx,j/ny)
            verts.append(xyz);uv.append(st)
            if i and j:
                k=j*(nx+1)+i
                faces.append((k-nx-2,k-1,k,k-nx-1))
    return mesh(c,name,verts,faces,m,uv,True)
def gauss(x,y,cx,cy,sx,sy):return exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
def seg(x,y,x1,y1,x2,y2,r):
    dx,dy=x2-x1,y2-y1
    k=max(0,min(1,((x-x1)*dx+(y-y1)*dy)/(dx*dx+dy*dy)))
    return gauss(x,y,x1+dx*k,y1+dy*k,r,r)
def portrait_pos(x,y):
    # Continuous relief keeps finger/cheek contacts welded for small camera shifts.
    face=gauss(x,y,791,288,152,188)
    nose=gauss(x,y,802,356,37,50)
    torso=gauss(x,y,725,619,218,257)
    raised=seg(x,y,906,757,944,502,67)
    hand=seg(x,y,938,490,871,415,64)
    fore=seg(x,y,390,734,700,888,70)
    elbow=seg(x,y,480,583,394,730,77)
    d=1.589-.184*face-.028*nose-.135*torso-.167*raised-.115*hand-.178*fore-.076*elbow
    return ray((768+6*x)/9792,(2+6*y)/5508,d)
def human(u,v):
    x=300+794*u
    y=48+(5504/6-48)*v + 5*max(0,220*v-219)
    return portrait_pos(x,y),(x/1376,max(.00015,1-6*y/5504))
pm=projection('Portrait | RGB + relight lobe',ROOT/'02_processed/shot01/portrait.png',True,.94,1,True)
person=grid(P,'DSC_2469 | hand-fit relief',198,220,human,pm)
a=person.data.attributes.new('Practical response','FLOAT','POINT')
for i,v in enumerate(person.data.vertices):
    x,y,z=v.co
    a.data[i].value=.022+.74*gauss(x,y,.389,.07,.15,.43)+.49*gauss(x,y,.243,.26,.091,.148)
focus.location=portrait_pos(832,306)
# Angled, interlocking depth bands share their exact boundary vertices.
plate=ROOT/'03_diffusion/chinju_r1/A1.png'
bg=projection('Rain forest | deep and mid',plate,False,.93)
stone=projection('Path | return light',plate,False,1.05,.46)
stream=projection('Creek | return light',plate,False,1.12,.13)
def bank(u):return .420+.61*max(u-.34,0)**1.37
def ridge(u):return .378+.084*sin(8*u+.84)+.075*u
def surf(X,Y):
    # source fraction, horizontal overscan under left post
    u=.061+1.003*X
    v=-.034+1.075*Y
    start=bank(X)
    ground=1/(1/6.7+max(0,Y-start)*.556)
    canopy=9.0-2.3*min(1,max(0,(Y-ridge(X)+.24)/.24))
    if Y>ridge(X):canopy=6.7
    d=min(ground,canopy)-1.36*gauss(X,Y,.54,.325,.096,.25)-.74*gauss(X,Y,.285,.245,.104,.184)
    return ray(u,v,d),(.112+.888*X,1-Y)
def patch(lo,hi):
    return lambda u,v:surf(u,lo(u)*(1-v)+hi(u)*v)
# Separate submeshes sharing UVs. Folds on the right represent the drop to the stream bed.
def split(x):return min(ridge(x),bank(x)-.045)
def low(x):return 0
def high(x):return 1
grid(G,'Far woods and shrine',168,60,patch(low,split),bg)
grid(E,'Stone retaining bank',168,28,patch(split,bank),stone)
grid(E,'Path | receding stones',168,52,patch(bank,high),stone)
# Separate water surface matching the outline on the right. No painted-in actor.
def water(u,v):
    a=.488+.40*v
    x=.918-.084*v+.023*sin(v*10)
    x=x+u*(1-x)
    (X,Y,Z),st=surf(x,a)
    return (X*.95,Y*.95,Z*.95),st
grid(E,'Creek | behind curb',45,65,water,stream)
# Cylindrical relief of a gate post; the original plate continues underneath the post.
def pillar(u,v):
    screen_y=-.05+1.13*v
    width=.132+.028/(1+exp(-120*(v-.763)))
    edge=.107-.007*v+.034/(1+exp(-140*(v-.76)))
    return ray(-.045+u*(width+.045),screen_y,1.94+.09*(u-.44)**2),(u*edge,1-v)
grid(E,'Vermilion | near post',28,145,pillar,stone)
for name,fn,left,top,width,z,power in [
    ('Ajisai | near left','hydra',-.068,.66,.41,.65,.5),
    ('Momiji | near upper right','maple',.705,-.133,.372,.59,.74)]:
    m=projection(name,ASSETS/(fn+'.png'),True,power)
    def canopy(u,v):
        return ray(left+width*u,top+width*v*16/9/1.5,z+.027*sin(4*u)*sin(v*3)),(u,1-v)
    grid(F,name,30,22,canopy,m)
# Stone toro: editable lathed profile, separate posts, diffuser and crown.
def rock(name,moss):
    m,n,link,out=mat(name)
    bs=n('BsdfPrincipled',426,160)
    tex=n('TexCoord',-985,10)
    noise=n('TexNoise',-727,201)
    noise.inputs['Scale'].default_value=37
    noise.inputs['Detail'].default_value=5
    link(tex.outputs['Object'],noise.inputs['Vector'])
    ramp=n('ValToRGB',-424,206)
    ramp.color_ramp.elements[0].position=.24
    ramp.color_ramp.elements[0].color=(.008,.009,.012,1)
    ramp.color_ramp.elements[1].position=.76
    ramp.color_ramp.elements[1].color=(.047,.076,.015,1) if moss else (.073,.078,.084,1)
    link(noise.outputs['Fac'],ramp.inputs[0])
    link(ramp.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.69 if moss else .54
    bump=n('Bump',31,-203)
    bump.inputs['Strength'].default_value=.42
    bump.inputs['Distance'].default_value=.009
    link(noise.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    link(bs.outputs[0],out.inputs[0])
    return m
granite=rock('Wet granite',False)
moss=rock('Moss over granite',True)
glass,n,link,out=mat('Washi | linked to amber key')
em=n('Emission',183,53)
coords=n('TexCoord',-930)
stretch=n('VectorMath',-704)
stretch.operation='MULTIPLY'
stretch.inputs[1].default_value=(.77,1,.77)
link(coords.outputs['Generated'],stretch.inputs[0])
dist=n('VectorMath',-490)
dist.operation='DISTANCE'
dist.inputs[1].default_value=(.144,.44,.66)
link(stretch.outputs[0],dist.inputs[0])
paper=n('ValToRGB',-248)
paper.color_ramp.interpolation='EASE'
paper.color_ramp.elements[0].position=.05
paper.color_ramp.elements[0].color=(1,.58,.21,1)
paper.color_ramp.elements[1].position=.55
paper.color_ramp.elements[1].color=(.053,.013,.004,1)
paper.color_ramp.elements.new(.35).color=(.34,.104,.018,1)
link(dist.outputs['Value'],paper.inputs[0])
link(paper.outputs[0],em.inputs[0])
drive(em.inputs[1],lamp,.153)
link(em.outputs[0],out.inputs[0])
glass.cycles.emission_sampling='NONE'
anchor=obj(L,'Toro | origin')
anchor.location=(.354,-.0108,-.725)
anchor.scale=(.72,)*3
anchor.empty_display_size=.02
def lathe(name,profile,N,mat,rot=0,x=0,z=0,w=.004):
    pts=[];faces=[]
    for y,r in profile:
        for i in range(N):
            az=rot+i*2*pi/N
            pts.append((x+r*cos(az),y,z+r*sin(az)))
    for j in range(len(profile)-1):
        for i in range(N):
            a=j*N+i;d=j*N+(i+1)%N
            faces.append((a,a+N,d+N,d))
    faces.append(tuple(range(N)))
    faces.append(tuple(range(len(pts)-1,len(pts)-N-1,-1)))
    o=mesh(L,name,pts,faces,mat)
    o.parent=anchor
    if w:
        be=o.modifiers.new('Worn stone corners','BEVEL')
        be.width=w
        be.segments=3
    return o
lathe('Toro | pedestal',[(-.59,.112),(-.24,.088),(-.193,.125),(-.173,.12),(-.152,.176),(-.128,.179),(-.127,.155),(-.108,.156)],8,granite,pi/8)
lathe('Toro | sill',[(-.11,.145),(-.086,.148),(-.077,.115)],8,moss,pi/8)
lathe('Toro | light chamber',[(-.078,.080),(.082,.080)],8,glass,pi/8,w=.002)
for j in range(4):
    ang=pi/4+j*pi/2
    lathe('Toro | stone upright '+str(j+1),[(-.081,.024),(.093,.024)],4,granite,pi/4,.122*cos(ang),.122*sin(ang))
lathe('Toro | eave underside',[(.077,.125),(.105,.137),(.113,.20),(.126,.237),(.142,.237)],8,granite,pi/8)
lathe('Toro | moss cap',[(.14,.242),(.159,.233),(.19,.164),(.24,.092),(.273,.058)],8,moss,pi/8)
lathe('Toro | finial',[(.26,.071),(.28,.073),(.29,.04),(.32,.055),(.37,.021),(.385,.003)],16,granite)
# Reuse approved leaf animation as editable objects. Parent scale converts the old
# 3-m layout and 36 mm sensor into this closer, overscanned projection.
with b.data.libraries.load(str(SCENES/'shot01_layout_v01.blend'),link=False) as (lib,data):
    data.collections=[k for k in lib.collections if 'Maple shower' in k or 'Transition' in k]
for col in data.collections:
    s.collection.children.link(col)
    rig=obj(col,'Motion space | '+col.name)
    rig.scale=(.47*K/(36/35),.47*K/(36/35),.47)
    for i,o in enumerate(list(col.objects)):
        if o==rig:continue
        o.parent=rig
        if 'Transition' in col.name:
            rig.location=(.011,.003,0)
        elif i%3==0:
            child=b.data.objects.get('Far leaves | rig') or obj(col,'Far leaves | rig')
            child.scale=(1.45*K/(36/35),1.45*K/(36/35),1.45)
            o.parent=child
    col.name='08 | '+col.name
# Only the hot areas of the lamp should perfume the surrounding lens blur.
nt=b.data.node_groups.new('Warm practical bloom','CompositorNodeTree')
s.compositing_node_group=nt
nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
rl=nt.nodes.new('CompositorNodeRLayers')
rl.location=(-455,0)
glare=nt.nodes.new('CompositorNodeGlare')
glare.location=(-80,0)
glare.inputs['Type'].default_value='Fog Glow'
glare.inputs['Threshold'].default_value=1.08
glare.inputs['Size'].default_value=.53
glare.inputs['Strength'].default_value=.33
result=nt.nodes.new('NodeGroupOutput')
result.location=(310,0)
nt.links.new(rl.outputs['Image'],glare.inputs['Image'])
nt.links.new(glare.outputs['Image'],result.inputs[0])
for f,txt in [(1,'Opening'),(85,'Dolly right'),(127,'Shadow'),(168,'Light crest'),(205,'Gust'),(240,'Wipe')]:
    s.timeline_markers.new(txt,frame=f)
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.shading.color_type='TEXTURE'
        space.overlay.show_overlays=False
s.frame_set(1)
b.context.view_layer.update()
def project(o,i):
    p=world_to_camera_view(s,dolly,o.matrix_world@o.data.vertices[i].co)
    return [round(1920*p.x,4),round(1080*(1-p.y),4)]
stats={'projection_sensor_mm':SENSOR,'focus_m':-focus.location.z,'objects':len(s.objects),
       'materials':len(b.data.materials),'render_samples':s.cycles.samples,'positions':{}}
for f in (1,85,127,157,168,205,235,240):
    s.frame_set(f)
    b.context.view_layer.update()
    positions={}
    for o in [person,b.data.objects['Far woods and shrine'],b.data.objects['Ajisai | near left'],b.data.objects['Toro | light chamber'],b.data.objects['Vermilion | near post']]:
        positions[o.name]=project(o,len(o.data.vertices)//2)
    stats['positions'][f]=positions
s.frame_set(1)
b.context.view_layer.update()
errors=[]
for i in range(0,len(person.data.vertices),97):
    x,y=project(person,i)
    u=(i%199)/198
    v=(i//199)/220
    errors.append(math.dist((x,y),((768+(300+u*794)*6)*1920/9792,(2+288+v*(5504-288)+30*max(0,220*v-219))*1080/5508)))
stats['max_reprojection_error_px_1080p']=max(errors)
stats['leaf_objects']=sum(o.name.startswith('Acer_') for o in s.objects)
b.ops.file.pack_all()
stats['packed']=[i.name for i in b.data.images if i.packed_file]
(OUT/'projection.json').write_text(json.dumps(stats,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(TARGET))
print('PACKED',stats['packed'],'alignment',max(errors))
