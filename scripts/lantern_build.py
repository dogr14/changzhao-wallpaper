"""Shot 02 V03. Fixed open lantern. Run inside Blender 5.3 with -- block, shadow or final."""
import bpy as b
from math import pi,sin,cos,exp,sqrt,atan2,hypot,radians
from mathutils import Vector
from pathlib import Path
import sys,random,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dojo_flame_lib import n,curve,calc
root=Path(__file__).resolve().parents[1]
assets=root/'03_diffusion/shot02_lantern'
scenes=root/'04_blender/scenes'
out=root/'05_render/preview/shot02_lantern'
out.mkdir(exist_ok=True,parents=True)
arg=sys.argv[sys.argv.index('--')+1:]
stage=arg[0]
draft=stage in ('block','shadow')
assert stage in ('block','shadow','test','final') and b.app.background
b.ops.wm.open_mainfile(filepath=str(scenes/'shot02_fire_v02.blend'))
s=b.context.scene
assert s.name=='02 | Living fire'
s.name='02 | Camellia light'
s.render.filepath='//../../05_render/preview/shot02_lantern/film_'
s.frame_set(241)
b.context.preferences.filepaths.save_version=0
cam=s.camera
lamp=b.data.collections['10 | Torch at threshold']
air=b.data.collections['08 | Camellia and embers']
for o in list(lamp.objects)+[o for o in air.objects if o.name.startswith('Cinder |')]:
    b.data.objects.remove(o,do_unlink=True)
lamp.name='10 | Open camellia lantern'
air.name='08 | Camellia petals'
b.data.orphans_purge(do_recursive=True)
K=cam.data.sensor_width/cam.data.lens
H=K*9/16
def key(o,p,f,v):
    setattr(o,p,v)
    o.keyframe_insert(data_path=p,frame=f)
def obj(name,d,c=lamp):
    a=b.data.objects.new(name,d)
    c.objects.link(a)
    return a
def mat(name):
    m=b.data.materials.new(name)
    m.node_tree.nodes.clear()
    m.cycles.emission_sampling='NONE'
    return m
def surf(m,sock):
    n(m,'OutputMaterial',520,200,sock)
    return m
def em(name,c,p=1):
    m=mat(name)
    return surf(m,n(m,'Emission',160,200,(*c,1),p).outputs[0])
def mesh(name,pts,faces,m,smooth=False,uv=None):
    d=b.data.meshes.new(name)
    d.from_pydata(pts,[],faces)
    d.materials.append(m)
    if smooth:
        for t in d.polygons:t.use_smooth=True
    if uv:
        layer=d.uv_layers.new(name='Washi')
        for l in d.loops:layer.data[l.index].uv=uv[l.vertex_index]
    d.update()
    return obj(name,d)
def bevel(o,r):
    if r:
        mod=o.modifiers.new('Rounded corners','BEVEL')
        mod.width=r
        mod.segments=3
        mod.harden_normals=True
        mod=o.modifiers.new('Planar faces','WEIGHTED_NORMAL')
        mod.keep_sharp=True
    return o
def box(name,p,sz,m,r=0,angle=0):
    x,y,z=[v*.5 for v in sz]
    pts=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    o=mesh(name,pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(0,4,7,3)],m)
    o.location=p
    o.rotation_euler.y=angle
    return bevel(o,r)
def beam(name,a,b0,y,h,w,m,r=0):
    dx,dz=b0[0]-a[0],b0[1]-a[1]
    return box(name,((a[0]+b0[0])/2,y,(a[1]+b0[1])/2),(hypot(dx,dz),h,w),m,r,-atan2(dz,dx))
def turn(name,base,profile,m,steps=64,fn=None):
    pts=[];quads=[]
    for k,(r,h) in enumerate(profile):
        for j in range(steps):
            a=2*pi*j/steps
            x,z=r*cos(a),r*sin(a)
            pts.append(fn(a,x,h,z,k) if fn else (x,h,z))
            if k:
                q=k*steps+j;t=k*steps+(j+1)%steps
                quads.append((q-steps,q,t,t-steps))
    o=mesh(name,pts,quads,m,True)
    o.location=base
    return o
def slab(name,points,lo,hi,m,r=0):
    ps=[(x,h,z) for h in (lo,hi) for x,z in points]
    N=len(points)
    quads=[tuple(range(N)),tuple(range(N,2*N))[::-1]]+[(i,i+N,N+(i+1)%N,(i+1)%N) for i in range(N)]
    return bevel(mesh(name,ps,quads,m),r)
def path(f,x,z):
    key(cam,'location',f,(x,H*z*.5,z))
# Upright lens and small lateral slide. No change of plate camera, framing or sensor fit.
from retreat_curve import remove_old_retreat_key
remove_old_retreat_key(cam)
for f,x,z in [(358,-.021,.10),(379,-.008,.122),(393,.012,.14),(407,.046,.16),(420,.078,.178),(432,.107,.196),(445,.134,.215),(453,.158,.225),(461,.211,.236),(469,.288,.244),(475,.34,.250),(480,.363,.255)]:
    if stage=='shadow' and f>461:x={469:.241,475:.257,480:.263}[f]
    if stage=='block' and f>461:x={469:.282,475:.325,480:.343}[f]
    path(f,x,z)
for f,d,stop in [(385,1.554,2.8),(410,1.585,4.4),(425,1.61,6.6),(441,1.632,8.1),(445,1.32,8.7),(450,.315,9.7),(453,.237,8.8),(455,.239,9.2),(459,.246,9.8),(465,.174,11.2),(468,.15,13.3),(475,.129,15.7),(480,.131,16.5)]:
    if draft:
        d,stop={441:(1.632,7.4),445:(1.32,7.4),450:(.339,8.1),468:(.152,12.5),475:(.144,13.5),480:(.144,12.5)}.get(f,(d,stop))
    key(cam.data.dof,'focus_distance',f,d)
    key(cam.data.dof,'aperture_fstop',f,stop)
for p in list(s.timeline_markers):
    if p.frame>=422:s.timeline_markers.remove(p)
for f,name in [(385,'First rim'),(421,'Ivory candle'),(441,'Draft'),(455,'Focus on the wick'),(466,'Silk and ink'),(475,'Washi covers frame')]:
    s.timeline_markers.new(name,frame=f)
# The screen is a real wing. All its vertices and the wick stay fixed in world coordinates.
X,Y,Z=.178,.018,-.012
A=(.127,.028);B=(.109,-.034);C=(.201,.080);D=(.449,.148);E=(.32,-.05)
TOP=.164 if draft else .18
rim=[A,B,E,D,C]
if draft:
    wood=em('Black',(.025,.016,.019));bronze=em('metal',(.35,.165,.049))
    wax=em('Wax',(.93,.68,.41));paper=em('Paper',(.79,.45,.17))
    flame=em('Fire',(2.,1.3,.417))
    if stage=='shadow':
        box('Dark upright',(.272,.084,.153),(.19,.18,.011),wood)
    slab('Base',rim,Y-.013,Y,wood)
    slab('Roof',rim,TOP,TOP+.011,wood)
    for q in [C,D,E]:
        box('Posts',(q[0],(TOP+Y)/2,q[1]),(.008,TOP-Y,.008),wood)
    for i,q in enumerate(rim):beam('Fine brass',q,rim[(i+1)%len(rim)],Y-.003,.0025,.001,bronze)
    turn('Cup',(X,Y,Z),[(0,0),(.018,.005),(.023,.013),(.018,.014),(0,.014)],bronze)
    turn('Candle',(X,Y,Z),[(.007,.009),(.007,.054),(0,.054)],wax)
    turn('Tiny flame',(X,Y,Z),[(0,.055),(.0028,.060),(.00001,.078)],flame)
else:
    from lantern_materials import detail
    paper=detail(globals())
screen=mesh('Washi | camellia paper',[(x,y,z) for y in (Y,TOP) for x,z in (C,D)],[(0,1,3,2)],paper,uv=[(0,.322),(1,.322),(0,.952),(1,.952)])
screen.visible_shadow=False
if stage=='final':
    s.frame_set(438)
    s.cycles.samples=64
    s.render.resolution_x=1920
    s.render.resolution_y=1080
    b.data.orphans_purge(do_recursive=True)
    print('Lantern objects',len(lamp.objects),'images',[i.name for i in b.data.images if i.packed_file],flush=True)
    b.ops.wm.save_as_mainfile(filepath=str(scenes/'shot02_lantern_v03.blend'),compress=True,relative_remap=True)
else:
    import lantern_render
    lantern_render.render(stage,int(arg[1]),int(arg[2]),list(map(int,arg[3:])))
