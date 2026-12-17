"""Shot 01 v03. Run in a fresh background process with shot01_space_v02.blend open."""
import bpy as b
from pathlib import Path
from math import sin,cos,pi,exp
from mathutils import Vector
import json,random
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot01_leaves'
out.mkdir(exist_ok=True,parents=True)
s=b.context.scene
assert b.app.background and Path(b.data.filepath).name=='shot01_space_v02.blend'
s.name='01 | Maple descent'
s.frame_end=294
s.render.filepath='//../../05_render/preview/shot01_leaves/motion_'
s.render.fps=30
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.35
cam=s.camera
K=cam.data.sensor_width/35
for col in list(s.collection.children):
    if col.name.startswith('08 |'):
        for o in list(col.objects):b.data.objects.remove(o,do_unlink=True)
        b.data.collections.remove(col)
b.ops.outliner.orphans_purge(do_recursive=True)
def group(name):
    c=b.data.collections.new(name)
    s.collection.children.link(c)
    return c
def spawn(c,name,data):
    o=b.data.objects.new(name,data)
    c.objects.link(o)
    return o
def key(o,prop,f,val):
    setattr(o,prop,val)
    o.keyframe_insert(data_path=prop,frame=f)
far=group('08a | Grove drift')
front=group('08b | Shoulder passes')
near=group('08c | Lens fringe')
wipe=group('09 | ONE falling maple')
intro=group('10 | Reverse pose test')
rng=random.Random(1216)
# Extend the camera and practical lighting into the reveal. Do not crossfade portraits.
for f,p in [(241,(-.03,-.006,-.07)),(265,(-.017,-.003,-.051)),(294,(-.003,0,-.034))]:
    key(cam,'location',f,p)
for f,v in [(241,.003),(254,.006),(294,.006)]:
    key(s.world,'color',f,(v,v*1.5,v*3))
for name,values in [('Lantern | amber key',[5,20,16,21]),('Canopy | silver',[7,19,37,31])]:
    d=b.data.objects[name].data
    for f,v in zip([241,250,270,294],values):key(d,'energy',f,v)
for m in b.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.label=='Baked ambient / canopy':
                strength=n.inputs[1]
                s.frame_set(1)
                base=strength.default_value
                for f,k in [(241,.22),(248,.77),(263,1.01),(294,.95)]:
                    key(strength,'default_value',f,k*base)
s.frame_set(1)
old=b.data.objects['DSC_2469 | hand-fit relief']
new=spawn(intro,'Pose 02 | temporary landing',old.data.copy())
mat=old.data.materials[0].copy()
mat.name='Raised pose | photographic response'
new.data.materials[0]=mat
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE':
        n.image=b.data.images.load(str(root/'02_processed/shot02_test/portrait.png'))
        n.image.alpha_mode='STRAIGHT'
# Remap the second relief to its own head, forearm and shoulders.
def gauss(x,y,a,b,w,h):return exp(-((x-a)/w)**2-((y-b)/h)**2)
def ray(u,v,d):return Vector(((u-.5)*K*d,(.5-v)*K*d*9/16,-d))
for i,v in enumerate(new.data.vertices):
    u=(i%199)/198
    t=(i//199)/220
    x=300+794*u
    y=-4+(5504/6+9)*t
    d=1.566-.17*gauss(x,y,681,393,168,190)-.125*gauss(x,y,755,786,179,258)
    d-=.245*gauss(x,y,562+.85*(y-22),y,119,1)*gauss(0,y,0,219,1,321)
    d-=.172*gauss(x,y,865-.64*(y-435),y,121,1)*gauss(0,y,0,486,1,207)
    d-=.117*gauss(x,y,519+y*.201,y,59,1)
    v.co=ray((768+x*6)/9792,(2+y*6)/5508,d)
    new.data.attributes['Practical response'].data[i].value=.04+.69*gauss(x,y,908,430,155,436)
for loop in new.data.loops:
    i=loop.vertex_index
    y=-4+(5504/6+9)*(i//199)/220
    new.data.uv_layers.active.data[loop.index].uv=( (300+794*(i%199)/198)/1376,max(.0001,min(.9999,1-6*y/5504)))
new.data.update()
for o,starting in [(old,False),(new,True)]:
    for f,v in [(1,starting),(240,starting),(241,not starting),(294,not starting)]:
        key(o,'hide_render',f,v)
        key(o,'hide_viewport',f,v)
# A single straight-alpha, backlit maple photograph is wrapped over several cupped surfaces.
image=b.data.images.load(str(root/'04_blender/assets/shot01/acer_v03.png'))
image.alpha_mode='STRAIGHT'
def leaf_mat(name,tone,hero=False):
    m=b.data.materials.new(name)
    m.use_nodes=True
    nt=m.node_tree
    nt.nodes.clear()
    def node(t,x,y):
        a=nt.nodes.new('ShaderNode'+t)
        a.location=(x,y)
        return a
    link=nt.links.new
    tex=node('TexImage',-920,155)
    tex.image=image
    tex.extension='CLIP'
    tint=node('VectorMath',-595,195)
    tint.operation='MULTIPLY'
    tint.inputs[1].default_value=tone
    link(tex.outputs[0],tint.inputs[0])
    val=node('MapRange',-610,-112)
    link(tex.outputs[1],val.inputs[0])
    val.inputs[1].default_value=.08
    val.inputs[2].default_value=.90
    e=node('Emission',-279,180)
    link(tint.outputs[0],e.inputs[0])
    if hero:
        animator=[(1,.78),(195,.76),(222,1.02),(231,.67),(238,.24),(241,.22),(252,.68),(266,.8)]
    else:
        animator=[(1,.54),(75,.79),(125,.38),(167,.9),(211,.54),(245,.46),(272,.68)]
    for f,v in animator:key(e.inputs[1],'default_value',f,v)
    diff=node('BsdfDiffuse',-280,0)
    link(tint.outputs[0],diff.inputs[0])
    mix=node('MixShader',-30,205)
    mix.inputs[0].default_value=.025 if hero else .09
    link(e.outputs[0],mix.inputs[1]);link(diff.outputs[0],mix.inputs[2])
    trans=node('MixShader',211,125)
    link(val.outputs[0],trans.inputs[0])
    link(node('BsdfTransparent',-50,-100).outputs[0],trans.inputs[1])
    link(mix.outputs[0],trans.inputs[2])
    link(trans.outputs[0],node('OutputMaterial',455,126).inputs[0])
    m.cycles.emission_sampling='NONE'
    return m
def surface(name,tone,bend,hero=False):
    n=42 if hero else 10
    pts=[];uv=[];faces=[]
    for j in range(n+1):
        for i in range(n+1):
            u,v=i/n,j/n
            a,h=u-.5,v-.47
            height=bend*(.22*abs(a)+.14*h*h+.24*a*h+.016*sin(10*h)*sin(7*a))
            pts.append((a,h,height))
            uv.append((u,v))
            k=j*(n+1)+i
            if i*j:faces.append((k-n-2,k-n-1,k,k-1))
    me=b.data.meshes.new(name)
    me.from_pydata(pts,[],faces)
    lyr=me.uv_layers.new(name='Veins')
    for l in me.loops:lyr.data[l.index].uv=uv[l.vertex_index]
    for p in me.polygons:p.use_smooth=True
    me.materials.append(leaf_mat(name,tone,hero))
    return me
meshes=[surface('Acer | '+str(i),t,bend) for i,(t,bend) in enumerate([
    ((.68,1.15,.75),.91),((.96,1.9,1.12),-.75),((.77,3.95,1.7),1.23),((.57,.84,.95),-1.12)])]
def invisible_shadows(o):
    o.visible_shadow=False
    o.visible_diffuse=False
    o.visible_glossy=False
def position(o,f,p,r):
    key(o,'location',f,p)
    key(o,'rotation_euler',f,r)
# Coordinates are lens-normalized at the projection position. Motion is in world space.
lanes=[]
def fall(c,number,start,duration,x0,drift,d,size,swirl,phase,bank,style):
    o=spawn(c,'Acer | %03d'%number,meshes[style])
    invisible_shadows(o)
    o.scale=(size,size*rng.uniform(.88,1.06),size)
    cycles=rng.uniform(1.05,1.72)
    spin=rng.uniform(.57,1.23)*rng.choice([-1,1])
    for f in range(start-3,start+duration+5,3):
        t=(f-start)/duration
        theta=2*pi*cycles*t+phase
        # Terminal descent, autorotation and lift as the leaf turns broadside.
        u=x0+drift*t+swirl*(sin(theta)+.22*sin(theta*2.1+.2))
        v=-.152+1.35*t+.036*sin(2*theta+.6)
        z=d*(1+.042*sin(theta+1.2))
        p=ray(u,v,z)
        r=(.24+.59*sin(theta+.6),bank+.87*cos(theta*1.32),phase+spin*2*pi*t+.4*sin(theta))
        position(o,f,p,r)
    lanes.append((o,c.name,start,duration))
# Finish the last ambient fall before the solo. Background leaves can go behind the portrait.
for i in range(99):
    layer=far if i<55 else front if i<88 else near
    d=rng.uniform(1.85,3.22) if layer==far else rng.uniform(.86,1.24) if layer==front else rng.uniform(.45,.70)
    span=rng.randint(66,103) if layer==far else rng.randint(49,74) if layer==front else rng.randint(33,55)
    start=rng.randint(-int(.8*span),207-span)
    if layer==far:
        u=rng.uniform(.03,1.12);dx=rng.uniform(-.25,-.035);sw=rng.uniform(.026,.088)
        size=rng.uniform(.049,.10)
    else:
        side=rng.random()<.48
        u=rng.uniform(.09,.375) if side else rng.uniform(.809,1.08)
        dx=rng.uniform(-.12,.012) if side else rng.uniform(-.135,-.05)
        sw=rng.uniform(.024,.054)
        size=rng.uniform(.032,.064) if layer==front else rng.uniform(.039,.061)
    fall(layer,i,start,span,u,dx,d,size,sw,rng.uniform(-pi,pi),rng.uniform(-.53,.53),rng.randrange(4))
# Close passes across the sleeves, chest and forearm. Paths flow around eye line.
for j,(start,span,x,dx,d,size,sw,phase) in enumerate([
    (-20,79,.422,.08,1.06,.056,.041,1.52),(3,78,.735,-.177,.95,.063,.028,-.6),
    (25,69,.358,.141,.84,.064,.036,2.1),(49,74,.769,-.205,1.16,.057,.033,1.4),
    (72,79,.331,.162,1.02,.072,.038,.6),(94,73,.755,-.172,.91,.053,.028,2.75),
    (108,71,.395,.091,1.18,.068,.036,-.2),(125,73,.802,-.25,1.03,.078,.033,1.1),
    (143,63,.324,.169,.80,.058,.031,2.6)]):
    fall(front,99+j,start,span,x,dx,d,size,sw,phase,.13,j%4)
# Fresh air after the cut. Keep these out of the solo interval.
for i in range(10):
    fall(far if i%2==0 else front,108+i,rng.randint(253,286),rng.randint(52,83),
         rng.choice([.24,.78])+rng.uniform(-.1,.1),-.135,2.13 if i%2==0 else 1.01,
         .056,.038,i*.89,.17,i%4)
# Lens-relative motion, constant 16 cm leaf. The projection grows solely by distance.
solo=spawn(wipe,'Momiji | falling through the cut',surface('Scarlet | macro',(.89,1.54,.72),-.49,True))
solo.scale=(.16,)*3
invisible_shadows(solo)
solo.parent=cam
# The camera has identity local orientation, so local -Z is depth.
keys=[
 (1,.69,-.34,1.15,.38,-.36,-.62),(189,.69,-.23,1.12,.38,-.36,-.62),
 (198,.697,-.024,1.00,.28,.45,-.17),(205,.661,.104,.87,-.33,.85,.41),
 (212,.549,.137,.74,-.44,.47,.89),(219,.407,.23,.588,.21,-.68,1.45),
 (224,.362,.352,.449,.52,-.79,1.9),(229,.388,.452,.306,.23,-.38,2.37),
 (233,.445,.479,.179,-.16,.29,2.73),(236,.483,.496,.082,-.12,.18,2.98),
 (238,.493,.499,.038,.02,.05,3.07),(240,.5,.5,.024,.04,0,3.14),
 (241,.5,.505,.024,.05,-.01,3.18),(243,.508,.59,.036,.05,-.055,3.23),
 (246,.544,.82,.085,.105,-.15,3.37),(250,.623,1.05,.159,.315,-.37,3.59),
 (256,.687,1.40,.212,.48,-.72,3.92),(264,.69,2.05,.26,.28,-1.15,4.2),
 (294,.71,3.01,.32,.14,-1.17,4.37)]
for f,u,v,z,rx,ry,rz in keys:position(solo,f,ray(u,v,z),(rx,ry,rz))
cam.data.dof.focus_object=None
for f,d,ap in [(1,1.3857,1.65),(88,1.356,1.65),(193,1.329,1.65),(205,1.316,1.65),
    (214,.895,1.87),(221,.523,2.22),(228,.338,2.6),(233,.225,3.1),(237,.185,4.8),
    (241,.19,5.8),(245,.33,4.2),(250,1.05,2.3),(258,1.337,1.65),(294,1.363,1.65)]:
    key(cam.data.dof,'focus_distance',f,d)
    key(cam.data.dof,'aperture_fstop',f,ap)
s.timeline_markers.clear()
for f,n in [(1,'Through the forest'),(86,'Dolly'),(127,'Cloud cover'),(168,'Lantern'),
    (193,'Solo enters'),(211,'Rack to leaf'),(240,'Fully masked'),(241,'Cut | second pose'),(258,'Refocus')]:
    s.timeline_markers.new(n,frame=f)
s.frame_set(1)
b.context.view_layer.update()
b.ops.file.pack_all()
target=root/'04_blender/scenes/shot01_maple_v03.blend'
b.ops.wm.save_as_mainfile(filepath=str(target))
print('SAVED',target,len(lanes))
