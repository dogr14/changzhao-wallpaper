"""Sculpted screen artwork for the gallery. The reference coordinates here are illustration pixels, not real dimensions."""
import bpy as b
from math import sin,cos,pi,sqrt,exp
from mathutils import Vector,Matrix
import sys,json
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0];width=int(args[1]);samples=int(args[2]);frames=list(map(int,args[3:]))
gallery=mode in ('clip','key','test','save')
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot03_gallery_v03'
assets=root/'03_diffusion/ayaka_katana_v03'
if not gallery:b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
if gallery:
    assert 'Moonlit sakura' in s.name
    for c in list(s.collection.children):
        if c.name.startswith(('11 |','12 |')):
            s.collection.children.unlink(c)
    for name,num in [('Return | first frame',1),('Kasumi | islands through amber haze',480)]:
        plate=out/'clip'/f'f{num:04}.png'
        if mode in ('clip','save'):assert plate.exists()
        if plate.exists():
            node=next(n for n in b.data.materials[name].node_tree.nodes if n.type=='TEX_IMAGE' and n.image.name.startswith('f0'))
            node.image=b.data.images.load(str(plate));node.image.pack()
s.name='03 | Original reference • dusk' if gallery else 'Study | Gilded iris'
s.render.engine='CYCLES';s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.cycles.samples=samples;s.cycles.use_adaptive_sampling=False
s.cycles.max_bounces=2 if not gallery else 1
s.cycles.use_denoising=True
pref=b.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
s.cycles.denoiser='OPTIX' if s.cycles.device=='GPU' else 'OPENIMAGEDENOISE'
s.render.resolution_percentage=100
def res(w):
    s.render.resolution_x=w;s.render.resolution_y=round(w*(9/16 if gallery else 1.5))
res(width)
b.context.preferences.filepaths.save_version=0
def coll(name):
    c=b.data.collections.new(name);s.collection.children.link(c);return c
prop=coll('15 | Iris • curved silhouette')
dec=coll('16 | Iris • crest and pendants')
def obj(c,name,data=None,parent=None):
    o=b.data.objects.new(name,data);c.objects.link(o)
    if parent:o.parent=parent
    return o
def key(o,k,f,v):
    setattr(o,k,v);o.keyframe_insert(data_path=k,frame=f)
origin=obj(prop,'Gallery | hand registration')
origin.empty_display_size=60
origin['reference']='03_diffusion/ayaka_katana_v03/reference.jpg'
origin['reference_art']='03_diffusion/ayaka_katana_v03/silk.png'
origin['purpose']='Movie prop artwork for camera and parallax'
art=b.data.images.load(str(assets/'silk.png'));art.pack()
def node(m,kind,x,y):
    t=m.node_tree.nodes.new('ShaderNode'+kind);t.location=(x,y);return t
def link(m,src,socket):
    m.node_tree.links.new(src,socket)
def mat(name,tint,metal,rough,glow=.12,uv=False,bump=.18):
    m=b.data.materials.new(name);m.node_tree.nodes.clear()
    p=node(m,'BsdfPrincipled',0,270);end=node(m,'OutputMaterial',350,270)
    link(m,p.outputs[0],end.inputs[0])
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    p.inputs['Coat Weight'].default_value=.15 if metal>.2 else .02
    p.inputs['Coat Roughness'].default_value=.23
    p.inputs['Emission Strength'].default_value=glow if gallery else .034
    m.diffuse_color=(*[min(1.,a) for a in tint],1)
    if uv:
        im=node(m,'TexImage',-970,320);im.image=art;im.extension='EXTEND'
        mult=node(m,'VectorMath',-481,412);mult.operation='MULTIPLY'
        mult.inputs[1].default_value=tint;link(m,im.outputs[0],mult.inputs[0])
        base=mult.outputs[0]
        if gallery and 'lilac' in name:
            # Feathered contact shade where the photographed hand crosses the fabric.
            coords=node(m,'TexCoord',-1440,-32);v=node(m,'SeparateXYZ',-1260,-40)
            link(m,coords.outputs['UV'],v.inputs[0])
            offset=node(m,'Math',-1030,-25);offset.operation='SUBTRACT'
            link(m,v.outputs['Y'],offset.inputs[0]);offset.inputs[1].default_value=1-264/1774
            ab=node(m,'Math',-842,-25);ab.operation='ABSOLUTE';link(m,offset.outputs[0],ab.inputs[0])
            lum=node(m,'MapRange',-608,-25);link(m,ab.outputs[0],lum.inputs[0])
            for i,n in enumerate((.015,.076,.12,.96),1):lum.inputs[i].default_value=n
            outcol=node(m,'VectorMath',-237,470);outcol.operation='SCALE'
            link(m,base,outcol.inputs[0]);link(m,lum.outputs[0],outcol.inputs['Scale']);base=outcol.outputs[0]
        for slot in ('Base Color','Emission Color'):link(m,base,p.inputs[slot])
        bumpnode=node(m,'Bump',-389,-115)
        bumpnode.inputs['Distance'].default_value=.00021 if gallery else .0035
        bumpnode.inputs['Strength'].default_value=bump
        link(m,im.outputs[0],bumpnode.inputs['Height']);link(m,bumpnode.outputs[0],p.inputs['Normal'])
        if metal<.25:p.inputs['Sheen Weight'].default_value=.13
    else:
        for slot in ('Base Color','Emission Color'):p.inputs[slot].default_value=(*tint,1)
    return m
warm=mat('Iris | satin champagne',((.50,.51,.53) if gallery else (.90,.84,.76)),.65,.376,.18,True)
brocade=mat('Iris | muted lilac silk',((.53,.49,.91) if gallery else (.81,.68,1.18)),.04,.58,.21,True,.36)
silver=mat('Iris | evening reflection',(.85,.91,1.04),.72,.235,.27,True,.085)
pearl=mat('Iris | three curls on lavender',(.61,.52,1.02),.24,.291,.19,True)
dark=mat('Iris | black lacquer',(.02,.014,.041),.36,.3,.26)
gold=mat('Iris | brushed pale gold',(.66,.385,.112),.73,.31,.18)
edge=mat('Iris | champagne glint',(.91,.64,.28),.77,.24,.17)
thread=mat('Iris | indigo cord',(.034,.021,.057),.10,.48,.21)
silk=mat('Iris | mauve selvedge',(.194,.106,.259),.05,.49,.25)
def geo(c,name,verts,faces,m,uv=None,parent=None):
    g=b.data.meshes.new(name);g.from_pydata(verts,[],faces);g.materials.append(m)
    if uv:
        layer=g.uv_layers.new(name='Painted surface')
        for l in g.loops:layer.data[l.index].uv=uv[l.vertex_index]
    for poly in g.polygons:poly.use_smooth=True
    g.update()
    return obj(c,name,g,parent or origin)
def curve(c,name,points,rad,m,parent=None,cycle=False):
    d=b.data.curves.new(name,'CURVE');d.dimensions='3D';d.bevel_depth=rad;d.bevel_resolution=3
    sp=d.splines.new('POLY');sp.points.add(len(points)-1)
    for v,p in zip(sp.points,points):v.co=(*p,1)
    sp.use_cyclic_u=cycle;d.materials.append(m)
    return obj(c,name,d,parent or origin)
def arc(y):
    # Reduce the exaggerated bend of the generated painting to the supplied screen silhouette.
    t=max(0,y-547)
    return -.007*(y-300)-.000060*t*t-.009*t-3*max(0,(y-1665)/91)**2
def xy(x,y,z=0):return (arc(y)+x,300-y,z)
def interp(rows,y):
    for a,b1 in zip(rows,rows[1:]):
        if y<=b1[0]:
            v=max(0,(y-a[0])/(b1[0]-a[0]))
            return [i+(j-i)*v for i,j in zip(a[1:],b1[1:])]
    return list(rows[-1][1:])
def shell(name,rows,m,step,kind,segments=52):
    # Closed front and rear mesh. Artist-authored arc and relief, UVs sampled along the generated painting.
    pts=[];uv=[];faces=[]
    levels=sorted(set([p[0] for p in rows]+list(range(rows[0][0],rows[-1][0],step))))
    for y in levels:
        ul,ur,offset,w,dep=interp(rows,y)
        for j in range(segments):
            a=j*2*pi/segments;t=sin(a);z=cos(a)
            u=(ul+ur)*.5+t*(ur-ul)*.485
            x=offset+t*w
            if kind=='silk':
                # Recess the diamonds beneath the crossing textile ridges.
                wave=(y-174.5-19*abs(t))*(2*pi/31.6)
                relief=1-.103*max(0,cos((y-174.5)*2*pi/31.6))**2*exp(-6*t*t)
                relief+=.041*cos(wave)+.025*sin(4*a+y*.1)
                x*=relief;z*=relief
            if kind=='silver':
                flank=.935-.54*abs(t+.22)
                z=(1 if z>=0 else -1)*flank*abs(z)**.45
            if kind=='gold':
                z*=1+.08*cos(a*5+y*.047)
            pts.append(xy(x,y,z*dep));uv.append((u/887,1-y/1774))
    n=segments
    for j in range(len(levels)-1):
        for i in range(n):
            a=j*n+i;z=j*n+(i+1)%n
            faces.append((a,a+n,z+n,z))
    faces.extend([tuple(range(n)),tuple(reversed(range(len(pts)-n,len(pts))))])
    return geo(prop,name,pts,faces,m,uv)
shell('01 | Gilt silhouette',[(9,539,542,-10,1,1),(18,531,543,-14,6,7),(40,523,550,-13,14,15),(54,522,563,-8,21,22),(73,523,571,-3,26,25),(96,525,577,0,30,28),(124,524,577,0,32,30),(140,523,578,0,33,31),(146,525,576,0,31,29)],warm,3,'gold')
shell('02 | Lilac woven relief',[(140,526,575,0,30,27),(167,525,575,0,31,27),(344,520,569,0,31,27),(460,514,566,0,32,28),(516,510,565,0,33,29)],brocade,2,'silk',64)
shell('03 | Upper gold trim',[(508,511,565,0,33,29),(513,506,566,0,35,30),(535,504,569,0,36,31),(544,504,569,0,38,32)],warm,3,'gold')
shell('04 | Gilt leaf • swept ink and silver',[(548,504,565,0,37,31),(559,502,567,0,38,32),(576,502,562,0,35,26),(599,502,558,0,32,19),(620,503,555,0,30,14),(631,503,550,0,28,12),(648,501,546,0,28,11),(688,496,540,0,27.4,10),(712,492,536,0,27.2,9),(730,490,532,0,27,8),(800,478,519,0,26.7,8),(900,459,499,0,26.4,8),(1000,435,476,0,26.1,8),(1100,409,448,0,25.7,8),(1200,380,419,0,25.4,8),(1300,349,387,0,25.1,8),(1400,317,352,0,24.8,8),(1500,281,314,0,24.3,8),(1600,239,270,0,23.3,7.6),(1650,216,247,0,22.3,7.2),(1700,192,217,0,20,6.5),(1720,181,202,-4,16.8,5),(1740,171,180,-12,10,3),(1750,164,168,-18,4,1.5),(1754,162,163,-20,1,.65)],silver,4,'silver')
# Thin curved oval with a raised profile on one side. Keep the shallow, asymmetrical silhouette of the screenshot.
def oval(name,y,rx,rz,rise,m):
    levels=[(.001,-9),(.53,-8),(.89,-5),(.994,-2.8),(1,0),(.986,2.5),(.89,4),(.50,8),(.001,10)]
    pts=[];faces=[];N=112
    for k,(r,h) in enumerate(levels):
        for j in range(N):
            a=j*2*pi/N
            pts.append(xy(rx*r*sin(a)-8,y+h-rise*max(0,-r*sin(a))**4,rz*r*cos(a)))
            if k:
                u=N*(k-1)+j;v=N*(k-1)+(j+1)%N;faces.append((u,u+N,v+N,v))
    return geo(prop,name,pts,faces,m)
oval('06 | Thin oval • brushed rim',547,124,58,15,gold)
oval('07 | Dark lacquer beneath gilt',545,110,54,15,dark)
for r,y in [(1,545),(.965,550)]:
    curve(dec,'Fine leaf border',[xy(124*r*sin(i*pi/60)-8,y-15*max(0,-r*sin(i*pi/60))**4,58*r*cos(i*pi/60)) for i in range(120)],1.45,edge,cycle=True)
for y,r,rz in [(144,31,29),(511,34,30),(536,38,31),(559,37,30)]:
    curve(dec,'Old gold bead',[xy(r*sin(i*pi/30),y,rz*cos(i*pi/30)) for i in range(60)],1.6,edge,cycle=True)
# The small crest is in relief, with its own glazed, painted surface.
def portrait_disc(name,x,y,z,rad,sx,sy,sr):
    pts=[];uv=[];faces=[];N=54
    for j in range(28):
        beta=.002+(pi-.004)*j/27
        for i in range(N):
            a=i*2*pi/N
            u=sin(beta)*sin(a);v=sin(beta)*cos(a)
            pts.append(xy(x+rad*u,y+rad*v,z+.51*rad*cos(beta)))
            uv.append(((sx+sr*u)/887,1-(sy+sr*v)/1774))
            if j:
                p=(j-1)*N+i;q=(j-1)*N+(i+1)%N
                faces.append((p,p+N,q+N,q))
    return geo(dec,name,pts,faces,pearl,uv)
portrait_disc('Lavender enamel | tiny crest',58,135,8,23,607,138,22)
for cx,cy,cz,r,t in [(58,135,9,23,3.6),(36,112,1,15,3.0),(58,167,5,6,2.2)]:
    curve(dec,'Gilt loop',[xy(cx+r*sin(i*pi/28),cy+r*cos(i*pi/28),cz) for i in range(56)],t,gold,cycle=True)
for idx in range(2):
    pivot=obj(dec,'Wind | pendant '+str(idx+1),None,origin);pivot.location=xy(58+3*idx,170,5-idx*7);pivot.empty_display_size=9
    length=132+8*idx
    curve(dec,'Twin silk thread',[(0,-j*length/12,1.5*sin(j*pi/12)) for j in range(13)],2.55,thread,pivot)
    pts=[];uv=[];faces=[];N=28
    for j,(t,r) in enumerate([(0,4),(3,7),(12,7),(49,9),(65,9),(69,7),(71,1)]):
        for i in range(N):
            a=i*2*pi/N
            pts.append((r*sin(a),-length-t,r*cos(a)))
            uv.append(((615+sin(a)*5)/887,1-(289+t*.82)/1774))
            if j:
                p=(j-1)*N+i;q=(j-1)*N+(i+1)%N;faces.append((p,p+N,q+N,q))
    geo(dec,'Tassel | suspended gilt',pts,faces,warm,uv,pivot)
    if gallery:
        for f in range(481,779,6):
            sw=.045*sin(f*.091+.4*idx)+.013*cos(.183*f+idx)
            key(pivot,'rotation_euler',f,(.09*cos(.071*f+idx),0,sw+.17*idx-.043))
    else:pivot.rotation_euler.z=.337+.164*idx

if gallery:
    d=1.594
    # Use the camera-projected position of the original far hand.
    center=(483,868)
    origin.location=(-.287+(1.125*.171+(center[0]-976)*.6328125/1200)*d,(.34-center[1]/1200)*.6328125*d,-d)
    origin.scale=(d*.6328125/1200*.657,)*3
    origin.rotation_euler=(.017,-.098,-.070)
    for c in [prop,dec]:
        for o in c.objects:
            for k in ['hide_render','hide_viewport']:
                key(o,k,745,False);key(o,k,746,True)
    # The V02 stage lights remain with the rest of the gallery.
    s.frame_set(674)
else:
    s.world=b.data.worlds.new('Blue silk');s.world.color=(.105,.114,.155)
    s.render.film_transparent=False
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    looks=coll('01 | Lacquer studio')
    origin.rotation_euler=(.014,-.108,-.418)
    origin.scale=(.0023,)*3
    cam=obj(looks,'Portrait | art study',b.data.cameras.new('Portrait | art study'))
    cam.data.type='ORTHO';cam.data.ortho_scale=4.15
    s.camera=cam;cam.location=(-.656,-1.17,6.1)
    if mode=='oblique':
        cam.data.ortho_scale=4.21
        aim=Vector((-.656,-1.17,0))
        cam.location=aim+Vector((4.25,-2.57,7))
        back=(cam.location-aim).normalized();right=Vector((0,1,0)).cross(back).normalized()
        cam.rotation_euler=Matrix([right,back.cross(right),back]).transposed().to_euler()
    bg=mat('Velvet | plum-blue',(.008,.0045,.024),.02,.88)
    p=next(k for k in bg.node_tree.nodes if k.type=='BSDF_PRINCIPLED')
    p.inputs['Sheen Weight'].default_value=.015
    co=node(bg,'TexCoord',-1050,193);n=node(bg,'TexNoise',-790,220)
    link(bg,co.outputs['Object'],n.inputs[0]);n.inputs['Scale'].default_value=215
    bu=node(bg,'Bump',-430,-53);bu.inputs['Strength'].default_value=.26;bu.inputs['Distance'].default_value=.0008
    link(bg,n.outputs[0],bu.inputs['Height']);link(bg,bu.outputs[0],p.inputs['Normal'])
    geo(looks,'Velvet ground',[(-9,-9,-.146),(9,-9,-.146),(9,9,-.146),(-9,9,-.146)],[(0,1,2,3)],bg,parent=origin).parent=None
    def light(label,xyz,at,w,h,rgb,pow):
        m=b.data.lights.new(label,'AREA');m.shape='RECTANGLE';m.size=w;m.size_y=h;m.energy=pow;m.color=rgb
        o=obj(looks,label,m);o.location=xyz;o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
    light('Warm shoji',(-2.53,1.1,2.45),(-.1,-.52,0),1.9,4.3,(1.,.808,.63),224)
    light('Cool softbox',(1.44,-1.8,2.74),(-.2,-.76,0),1.51,3.15,(.65,.706,1.),145)
    light('Copper sky',(.82,1.52,.7),(-.1,-.12,0),.15,1.64,(1.,.46,.264),22)
    light('Silver bounce',(-2.95,-2.4,1.7),(-1.22,-2.42,0),.36,2.02,(.68,.81,1.),42)
    light('Silk strip',(-.46,-1.86,4.72),(-.2,-.22,0),.94,3.8,(.91,.91,1.),86)
    s.frame_start=1;s.frame_end=1;s.frame_set(1)
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=9
        space.shading.type='SOLID'
        space.shading.color_type='TEXTURE'
        space.clip_end=600
for ma in (warm,brocade,silver,pearl):
    ma.node_tree.nodes.active=next(i for i in ma.node_tree.nodes if i.type=='TEX_IMAGE')
b.ops.outliner.orphans_purge(do_recursive=True)
count=sum(len(o.data.polygons) for c in (dec,prop) for o in c.objects if o.type=='MESH')
print('Mesh faces',count)
if mode in ('studio','clip','save'):
    fn='shot03_katana_v03' if gallery else 'katana_study_v03'
    s.render.filepath='//../../05_render/preview/shot03_gallery_v03/'+('clip/f' if gallery else 'studio/portrait')
    res(3840 if gallery else 1600)
    b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes'/(fn+'.blend')),compress=True)
    res(width)
if mode=='clip' and len(frames)==2:frames=range(frames[0],frames[1]+1)
folder=out/mode;folder.mkdir(exist_ok=True,parents=True)
for f in frames:
    s.frame_set(f);s.render.filepath=str(folder/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
