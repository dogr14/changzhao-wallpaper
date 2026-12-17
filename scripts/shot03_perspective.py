"""Static perspective study, independent of the production and transition scenes.
Run Blender -b --factory-startup -P scripts/shot03_perspective.py.
All dimensions are hypotheses in metres, not a survey of the reference."""
import bpy as b
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from math import sin,cos,atan,pi,atan2,hypot
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot03_study_r2'
out.mkdir(exist_ok=True,parents=True)
b.ops.wm.read_factory_settings(use_empty=True)
scene=b.context.scene
scene.name='C | Gallery and keep | perspective study'
W,H=1672,941
F=W*32/36
vp=1220,320
a=atan((vp[0]-W/2)/F)
c,s=cos(a),sin(a)
def xyz(u,v,z):
    return c*u+s*v,c*v-s*u,z
def attach(name,data,collection=None):
    o=b.data.objects.new(name,data)
    (collection or scene.collection).objects.link(o)
    return o
cam=attach('C | level camera, shifted gate',b.data.cameras.new('32 mm'))
cam.location=(0,0,1.68)
cam.rotation_euler=(pi/2,0,0)
cam.data.lens=32
cam.data.sensor_width=36
cam.data.sensor_fit='HORIZONTAL'
cam.data.shift_y=(vp[1]-H/2)/W
cam.data.clip_end=240
scene.camera=cam
r=scene.render
r.resolution_x=W
r.resolution_y=H
r.resolution_percentage=100
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.filepath='//../../05_render/preview/shot03_study_r2/structure.png'
scene.world=b.data.worlds.new('Evening skylight')

bg=scene.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.49,.42,.68,1)
bg.inputs[1].default_value=.66
# One sky for the camera, a cooler ambient colour for illumination.
nt=scene.world.node_tree
def node(kind):
    return nt.nodes.new('ShaderNode'+kind)
mix=node('MixShader')
nt.links.new(node('LightPath').outputs[0],mix.inputs[0])
nt.links.new(bg.outputs[0],mix.inputs[1])
sky=node('Background')
split=node('SeparateXYZ')
nt.links.new(node('TexCoord').outputs['Generated'],split.inputs[0])
grad=node('MapRange')
grad.inputs[1].default_value=-.19
grad.inputs[2].default_value=.01
nt.links.new(split.outputs[2],grad.inputs[0])
ramp=node('ValToRGB')
ramp.color_ramp.elements[0].color=(.40,.25,.53,1)
ramp.color_ramp.elements[1].color=(3.3,1.19,.38,1)
nt.links.new(grad.outputs[0],ramp.inputs[0])
nt.links.new(ramp.outputs[0],sky.inputs[0])
nt.links.new(sky.outputs[0],mix.inputs[2])
nt.links.new(mix.outputs[0],nt.nodes.get('World Output').inputs['Surface'])
sun=attach('Raking light',b.data.lights.new('Amber','SUN'))
sun.rotation_euler=Vector((1,-.47,-.30)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=6
sun.data.angle=.075
sun.data.color=(1.,.58,.30)
def mat(name,rgb,metal=.0,glow=.0):
    m=b.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=.38
    p.inputs['Metallic'].default_value=metal
    if glow:
        p.inputs['Emission Color'].default_value=(*rgb,1.)
        p.inputs['Emission Strength'].default_value=glow
    return m
tile=mat('Aizome | tile',(.068,.078,.167))
wood=mat('Charred beam',(.069,.034,.036))
snow=mat('Lime plaster',(.73,.61,.53))
gold=mat('Old brass',(.69,.30,.055),.49)
red=mat('Lacquer',(.223,.029,.018))
floor=mat('Deck',(.133,.069,.054))
violet=mat('Standards',(.104,.038,.24))
paper=mat('Paper',(.94,.368,.061),0,1.8)
buf={}
def part(name):
    global section
    section=name
def add(m,verts,faces):
    p,f=buf.setdefault((section,m),([],[]))
    i=len(p)
    p.extend([xyz(*v) for v in verts])
    f.extend([tuple(i+k for k in face) for face in faces])
def box(m,u,v,z,w,d,h,rot=0):
    co,si=cos(rot),sin(rot)
    add(m,[(u+x*w*co/2-y*d*si/2,v+y*d*co/2+x*w*si/2,z+j*h/2)
          for j in (-1,1) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def rod(m,x,y,z,r,h,N=20):
    add(m,[(x+r*cos(i*2*pi/N),y+r*sin(i*2*pi/N),z+t*h/2) for t in (-1,1) for i in range(N)],
        [tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)])
part('01 | Upper gallery')
box(wood,0,24,-.145,3.95,51,.24)
for i in range(-4,164):
    box(floor,0,i*.30,-.023,3.95,.296,.046)
box(wood,1.81,24,1.55,.19,51,3.1)
box(wood,.49,24,3.32,2.9,51,.18)
box(red,-.78,24,3.18,.115,51,.21)
for i in range(-2,100):
    box(wood,.445,i*.52,3.18,2.78,.115,.135)
for i in range(23):
    v=1.85+i*2.1
    rod(red,1.47,v,1.575,.17,3.15,36)
    for z in (.22,1.40,2.84):
        rod(gold,1.47,v,z,.175,.067,36)
    box(red,1.44,v,3.012,.55,.42,.155)
    box(gold,1.44,v,2.942,.56,.43,.026)
    for j in range(12):
        box(floor,1.695,v+.175*j,1.53,.065,.035,2.47)
for z in (.36,1.34,1.41,2.73):
    box(red,1.665,24,z,.072,51,.055)
part('02 | Balustrade')
U=-1.78
for z,h,w in [(.92,.12,.158),(.51,.084,.098),(.115,.10,.165)]:
    box(red,U,25,z,w,51,h)
for i in range(65):
    v=1.47+i*.735
    box(red,U,v,.452,.115,.128,.904)
    box(gold,U,v,.931,.168,.178,.114)
    if i%4==2:
        box(red,U,v,.52,.182,.185,1.04)
        box(gold,U,v,1.037,.203,.206,.051)
        rod(gold,U,v,1.123,.067,.13)
part('03 | Outer hall')
def roof(u,v,z,w,d,h,flare):
    # Hipped roof sections with rising corners. Vertical timber beneath is kept rectilinear.
    for q in range(4):
        def surface(t,k,drop=0):
            x=w*.5*(1-.86*k)
            y=d*.5*(1-.70*k)
            X,Y=[(t*x,-y),(x,t*y),(-t*x,y),(-x,-t*y)][q]
            Z=z+h*(.52*k+.48*k*k)+flare*(t**6)*((1-k)**2)
            return (u+X,v+Y,Z-drop)
        for k in range(7):
            for j in range(24):
                m,n=j/12-1,(j+1)/12-1
                a,b=k/7,(k+1)/7
                add(tile,[surface(m,a),surface(n,a),surface(n,b),surface(m,b)],[(0,1,2,3)])
                if k==0:
                    for low,high,ma in [(0,.09,gold),(.09,.29,wood)]:
                        add(ma,[surface(m,0,high),surface(n,0,high),surface(n,0,low),surface(m,0,low)],[(0,1,2,3)])
                if j==0:
                    add(gold,[surface(m,a,-.043),surface(m+.022,a,-.043),surface(m+.022,b,-.043),surface(m,b,-.043)],[(0,1,2,3)])
    box(gold,u,v,z+h,.145*w,.301*d,.19)
def wall(u,v,z,w,d,h):
    box(snow,u,v,z-h/2,w,d,h)
    right=u+w/2
    front=v-d/2
    for i in range(int(w/1.55)+1):
        x=right-i*w/int(w/1.55)
        box(wood,x,front,z-h/2,.21,.24,h)
    for i in range(int(d/1.48)+1):
        y=front+i*d/int(d/1.48)
        box(wood,right,y,z-h/2,.24,.21,h)
        if i%3==1:
            box(paper,right+.03,y-.55,z-1.26,.026,.69,.88)
            for j in range(3):
                box(wood,right+.051,y-.77+.22*j,z-1.26,.045,.036,.88)
    for dz in (0,-.41,-h+.16):
        box(wood,u,v,z+dz,w+.42,d+.42,.24)
    for i in range(0,int(d),2):
        box(wood,right+.29,front+i,z-.158,.74,.38,.52)
        box(wood,right+.51,front+i,z+.09,1.24,.46,.19)
        box(gold,right+1.15,front+i,z+.07,.077,.40,.17)
def gable(u,v,z,w,h):
    for i in range(2):
        sign=2*i-1
        for j in range(12):
            def line(j,k=0):
                t=j/12
                return u+sign*t*w/2,v,z+h*((1-t)**1.45)+k
            x,y,Z=line(j)
            X,Y,L=line(j+1)
            add(wood,[(x,y,z-.06),(X,Y,z-.06),line(j+1),line(j)],[(0,1,2,3)])
            add(gold,[line(j),line(j+1),line(j+1,.103),line(j,.103)],[(0,1,2,3)])
            add(tile,[line(j),line(j+1),(X,Y+2.65,L+.29),(x,y+2.65,Z+.29)],[(0,1,2,3)])
    rod(gold,u,v,z+h+.12,.107,.31)
for i in range(3):
    wall(-17.86,28.37,-.23-3.36*i,10,20,3.36)
roof(-17.86,28.37,.072,13.2,23.2,3.57,1.075)
gable(-13.08,16.72,1.13,6.38,2.97)
box(violet,-12.58,25.55,-2.34,.065,1.44,4.38)
box(violet,-15.66,18.09,-2.34,1.52,.065,4.36)
part('04 | Keep')
for i,(w,z) in enumerate([(22,-2.1),(20,1.1),(18,4.1),(12.5,6.64),(7.2,8.97)]):
    u,v=-26.25-i*.441,51.65
    wall(u,v,z,w,w*.95,3.26 if i<3 else 2.58)
    roof(u,v,z+.28,w+3.35,w*.95+3.35,2.09 if i<4 else 2.26,.96 if i<4 else .65)
    if i in (2,3,4):
        gable(u,v-w*.475-1.79,z+.38,w*.52,1.67 if i!=4 else 1.13)
    if i==4:
        for n in (-1,1):
            rod(gold,u+n*1.04,v,12.02,.129,.92)
box(violet,-16.9,43.84,2.0,.074,2.13,5.39)
part('05 | Distant spur')
wall(-9.9,55.1,.64,19,7,5.2)
roof(-9.9,55.1,.86,22,10,1.73,.72)
wall(0,52,3.15,6,6,3.21)
roof(0,52,3.36,8.55,8.55,1.93,.54)
box(wood,0,48.75,1.32,2.04,.27,2.66)
for j in range(11):
    box(red,j*.167-.835,48.58,1.32,.047,.067,2.63)
for j in (-1,1):
    box(paper,j*1.23,48.80,1.39,.26,.30,.48)
for (group,m),(ps,fs) in buf.items():
    col=b.data.collections.get(group)
    if col is None:
        col=b.data.collections.new(group)
        scene.collection.children.link(col)
    mesh=b.data.meshes.new(m.name)
    mesh.from_pydata(ps,[],fs)
    mesh.materials.append(m)
    mesh.update()
    attach(m.name,mesh,col)
b.context.view_layer.update()
def project(pt):
    xy=world_to_camera_view(scene,cam,Vector(xyz(*pt)))
    return [round(xy.x*W,3),round((1-xy.y)*H,3)]
def seg(A,B):
    return [project(A),project(B)]
def intersect(A,B):
    (x,y),(u,v)=A
    (p,q),(j,k)=B
    D=(u-x)*(k-q)-(v-y)*(j-p)
    t=((p-x)*(k-q)-(q-y)*(j-p))/D
    return [round(x+t*(u-x),2),round(y+t*(v-y),2)]
along=[seg((u,near,z),(u,end,z)) for u,z,near,end in [
    (U,.98,1.86,48),(U,.552,1.86,48),(U,.065,1.86,48),
    (-.78,3.08,3.91,48),(1.48,0,3.95,48),(1.48,1.40,3.95,48),
    (-12.86,-.64,18.37,38.37),(-12.86,-3.43,18.37,38.37),
    (-18.132,3.69,43.10,60.20)]]
across=[seg((-22.86,18.37,z),(-12.86,18.37,z)) for z in (-.64,-3.43)]
across+= [seg((-36.132,43.10,3.69),(-18.132,43.10,3.69))]
hit1=intersect(along[0],along[3])
hit2=intersect(across[0],across[1])
assert hypot(hit1[0]-vp[0],hit1[1]-vp[1])<.1
assert abs(hit2[1]-vp[1])<.15
assert abs((hit2[0]-W/2)*(vp[0]-W/2)/F**2+1)<.001
data=dict(canvas=[W,H],vp=hit1,cross_vp=hit2,lens=32,sensor=36,shift_y=cam.data.shift_y,
    along=along,across=across,assumed_camera_height_m=1.68,axis_degrees=a*180/pi)
(out/'perspective.json').write_text(json.dumps(data,indent=2))
(out/'guides.js').write_text('window.GUIDES = '+json.dumps(data)+';\n')
print('Checked geometry',hit1,hit2)
r.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.max_bounces=2
scene.cycles.use_denoising=True
pref=b.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX'
pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
if any(d.use for d in pref.devices):scene.cycles.device='GPU'
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot03_perspective_r2.blend'),compress=True)
b.ops.render.render(write_still=True)
