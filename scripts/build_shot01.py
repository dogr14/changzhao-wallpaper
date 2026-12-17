"""Blender background only. Shot 01 layout, frame 240 is the cut handle."""
import bpy as b, math, random
from pathlib import Path
from math import sin,cos,pi
assert b.app.background
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot01'
out.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=4
s.cycles.use_denoising=False
s.render.filter_size=.6
s.render.resolution_x,s.render.resolution_y=960,540
s.render.resolution_percentage=100
s.render.fps=30
s.frame_end=240
s.view_settings.view_transform='Standard'
s.render.image_settings.file_format='PNG'
def group(name):
    c=b.data.collections.new(name)
    s.collection.children.link(c)
    return c
cams,ref,fall,hero=map(group,['01 Cameras','02 F3 temporary reference','03 Maple shower','04 Transition'])
def obj(c,name,data):
    o=b.data.objects.new(name,data)
    c.objects.link(o)
    return o
def mesh(c,name,v,f):
    m=b.data.meshes.new(name)
    m.from_pydata(v,[],f)
    return obj(c,name,m)
def key(o,prop,val,f):
    setattr(o,prop,val)
    o.keyframe_insert(data_path=prop,frame=f)
def material(name):
    m=b.data.materials.new(name)
    m.use_nodes=True
    n=m.node_tree.nodes
    n.clear()
    link=m.node_tree.links.new
    def node(t,x,y=0):
        a=n.new('ShaderNode'+t)
        a.location=x,y
        return a
    e=node('Emission',400)
    link(e.outputs[0],node('OutputMaterial',640).inputs[0])
    return m,node,link,e
for name in ['Projection_35','Dolly_35']:
    cam=obj(cams,name,b.data.cameras.new(name))
    cam.data.lens=35
    cam.data.clip_start=.01
s.camera=cam
cam.data.dof.use_dof=True
cam.data.dof.focus_distance=2.91
cam.data.dof.aperture_fstop=3.2
for f,pos in [(1,(0,0,0)),(85,(.024,.008,-.072)),(157,(.009,.013,-.115)),(202,(-.028,.004,-.136)),(240,(-.073,-.014,-.186))]:
    key(cam,'location',pos,f)
a=3*18/35
h=a*941/1672
o=mesh(ref,'F3 layout only at 3m',[(-a,-h,-3),(a,-h,-3),(a,h,-3),(-a,h,-3)],[(0,1,2,3)])
for u,p in zip(o.data.uv_layers.new().data,[(0,0),(1,0),(1,1),(0,1)]):u.uv=p
m,node,link,e=material('Moon and lantern exposure study')
o.data.materials.append(m)
tex=node('TexImage',-720,350)
tex.image=b.data.images.load(str(root/'03_diffusion/chinju_r1/F3-lantern.png'))
tex.extension='EXTEND'
link(tex.outputs[0],e.inputs[0])
uv=node('TexCoord',-1100,-150)
def pool(name,x,y,r,values,height):
    dist=node('VectorMath',-880,height)
    dist.operation='DISTANCE'
    dist.inputs[1].default_value=(x,y,0)
    link(uv.outputs['UV'],dist.inputs[0])
    ramp=node('MapRange',-650,height)
    ramp.interpolation_type='SMOOTHSTEP'
    ramp.inputs[2].default_value=r
    ramp.inputs[4].default_value=0
    link(dist.outputs['Value'],ramp.inputs[0])
    mult=node('Math',-365,height)
    mult.operation='MULTIPLY'
    mult.label=name
    link(ramp.outputs[0],mult.inputs[0])
    for f,v in values:key(mult.inputs[1],'default_value',v,f)
    return mult.outputs[0]
warm=pool('Lantern bounce',.91,.49,.46,[(1,.46),(43,.62),(90,.22),(122,.03),(147,.34),(168,1.32),(176,.96),(186,1.18),(211,.55),(240,.08)],-50)
cold=pool('Canopy opening',.39,.78,.62,[(1,.18),(60,.4),(98,.91),(127,.05),(157,.11),(199,.5),(231,.08)],-510)
add=node('Math',-95,-150)
link(warm,add.inputs[0]);link(cold,add.inputs[1])
base=node('Math',145,-90)
link(add.outputs[0],base.inputs[0])
for f,v in [(1,.68),(80,.72),(103,.65),(127,.19),(145,.24),(171,.57),(203,.7),(238,.15)]:key(base.inputs[1],'default_value',v,f)
fade=node('Math',300,-320)
fade.operation='MULTIPLY'
link(base.outputs[0],fade.inputs[0])
for f,v in [(1,1),(234,1),(240,0)]:key(fade.inputs[1],'default_value',v,f)
link(fade.outputs[0],e.inputs[1])
# Lobed leaf with folded veins, tapered stem, cupped tips.
rng=random.Random(2469)
mats=[]
for i,col in enumerate([(.23,.014,.006,1),(.46,.055,.009,1),(.12,.005,.003,1),(.63,.112,.012,1)]):
    mat,n,l,em=material('Maple '+str(i))
    em.inputs[0].default_value=col
    for f,v in [(1,.58),(97,.85),(127,.23),(172,1.18),(206,.78),(238,.12)]:key(em.inputs[1],'default_value',v,f)
    mats.append(mat)
def maple(c,name):
    pts=[(0,0,0)]
    for j in range(-3,4):
        length=[1,.92,.77,.5][abs(j)]
        for k,r in enumerate([.29,.52,.48,.74,.69,1,.69,.74,.48,.52]):
            t=(j+(k-5)/10)*.73
            pts.append((sin(t)*length*r,cos(t)*length*r,.12*r*r+.04*cos(t*6)*r))
    faces=[(0,i,i+1) for i in range(1,len(pts)-1)]
    p=len(pts)
    pts.extend([(-.013,.02,0),(.013,.02,0),(.045,-.36,-.025),(.028,-.36,-.025)])
    faces.append((p,p+1,p+2,p+3))
    leaf=mesh(c,name,pts,faces)
    for mat in mats:leaf.data.materials.append(mat)
    tone=rng.choice([0,0,1,2])
    for i,poly in enumerate(leaf.data.polygons):poly.material_index= min(3,tone+1) if i%10 in (4,5) else tone
    return leaf
for i in range(46):
    leaf=maple(fall,'Acer_%02d'%i)
    d=rng.uniform(1.0,2.94)
    size=rng.uniform(.019,.046)
    leaf.scale=(size,)*3
    start=rng.uniform(-82,218) if i<33 else rng.uniform(160,218)
    span=rng.uniform(62,121)
    u=rng.uniform(.06,.39) if i%2 else rng.uniform(.81,1.08)
    phase=rng.random()*6.28
    for f in range(-2,248,3):
        t=(f-start)/span
        x=u-.18*t+.052*sin(9*t+phase)
        if i%2==0:x=max(.718,x)
        y=1.17-1.43*t+.038*sin(13*t+phase)
        z=d*(1+.052*sin(6*t+phase))
        key(leaf,'location',((x-.5)*z*36/35,(y-.5)*z*20.25/35,-z),f)
        key(leaf,'rotation_euler',(.65*sin(12*t+phase),phase+5*t,phase+3*t+sin(8*t)),f)
wipe=maple(hero,'Lens pass | cut on 240')
wipe.scale=(.09,)*3
for f,xyz,rot in [(1,(1,1,-1),0),(194,(.74,.58,-1.1),0),(214,(.29,.19,-.77),1.6),(225,(.16,.12,-.53),3.6),(234,(.012,.009,-.32),5.5),(240,(-.073,-.041,-.211),6.28)]:
    key(wipe,'location',xyz,f)
    key(wipe,'rotation_euler',(.15*sin(rot),.35*sin(rot),rot),f)
for f,label in [(1,'Moonlit path'),(88,'Wind builds'),(127,'Cloud shadow'),(171,'Lantern crest'),(205,'Gust'),(240,'Cut to 02')]:s.timeline_markers.new(label,frame=f)
s.render.filepath='//../../05_render/preview/shot01/f'
s.frame_set(1)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot01_layout_v01.blend'))
s.render.resolution_percentage=80
for f in [1,127,171,240]+list(range(2,240,2)):
    if '--tail' in __import__('sys').argv and f<224:continue
    s.frame_set(f)
    s.render.filepath=str(out/f'f{f:04}.png')
    b.ops.render.render(write_still=True)



