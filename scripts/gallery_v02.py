"""Ornamental costume study and evening grade. Run in a copy of the original scene.
All layout coordinates below are in the unscaled full-frame reference space.
No models or textures from a game are imported.
"""
import bpy as b,sys,json,math
from math import sin,cos,pi,hypot,atan,exp,sqrt
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index('--')+1:]
act,style,mode,width,spp=int(args[0]),args[1],args[2],int(args[3]),int(args[4])
frames=list(map(int,args[5:]))
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot03_gallery_v02'
assets=root/'03_diffusion/shot03_gallery_v02'
s=b.context.scene
cam=s.camera
s.render.use_persistent_data=True
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='Standard'
s.cycles.samples=spp
s.cycles.max_bounces=1
s.cycles.transparent_max_bounces=12
s.cycles.use_denoising=True
s.cycles.use_adaptive_sampling=False
s.render.motion_blur_shutter=.31
pref=b.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX'
pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
if any(d.use for d in pref.devices):s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
else:s.cycles.device='CPU';s.cycles.denoiser='OPENIMAGEDENOISE'
def resolution(w):
    s.render.resolution_x=w;s.render.resolution_y=round(w*9/16);s.render.resolution_percentage=100
resolution(width)
def coll(label):
    c=b.data.collections.new(label);s.collection.children.link(c);return c
def obj(c,name,data):
    o=b.data.objects.new(name,data);c.objects.link(o);return o
def key(o,name,f,val):
    setattr(o,name,val);o.keyframe_insert(data_path=name,frame=f)
def mesh(c,label,verts,faces,m,uv=None,soft=True):
    g=b.data.meshes.new(label);g.from_pydata(verts,[],faces)
    g.materials.append(m)
    if uv:
        layer=g.uv_layers.new(name='Weave')
        for loop in g.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
    for p in g.polygons:p.use_smooth=soft
    g.update()
    return obj(c,label,g)
def node(m,kind,x,y,*params):
    n=m.node_tree.nodes.new('ShaderNode'+kind);n.location=(x,y)
    for i,a in enumerate(params):
        if isinstance(a,b.types.NodeSocket):m.node_tree.links.new(a,n.inputs[i])
        else:n.inputs[i].default_value=a
    return n
def link(m,v,sock):m.node_tree.links.new(v,sock)
def mathn(m,op,a,b,x,y):
    t=node(m,'Math',x,y,a,b);t.operation=op;return t.outputs[0]
def vec(m,op,a,b,x,y):
    t=node(m,'VectorMath',x,y,a,b);t.operation=op;return t.outputs[0]
def mat(name):
    m=b.data.materials.new(name);m.node_tree.nodes.clear();m.cycles.emission_sampling='NONE';return m
def surface(name,rgb,metal=.08,rough=.36,glow=.17,noise=0,paint=False):
    m=mat(name)
    p=node(m,'BsdfPrincipled',80,280)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    p.inputs['Coat Weight'].default_value=.25 if metal>.2 else .06
    if paint:
        tex=node(m,'TexImage',-780,470)
        tex.image=b.data.images.load(str(assets/'indigo_sakura.png'),check_existing=True)
        tex.image.pack()
        tex.extension='REPEAT'
        co=vec(m,'MULTIPLY',tex.outputs[0],rgb,-345,474)
        link(m,co,p.inputs['Base Color']);link(m,co,p.inputs['Emission Color'])
        bump=node(m,'Bump',-222,-212)
        link(m,tex.outputs[0],bump.inputs['Height'])
        bump.inputs['Distance'].default_value=.0006;bump.inputs['Strength'].default_value=.58
        link(m,bump.outputs[0],p.inputs['Normal'])
    else:
        p.inputs['Base Color'].default_value=(*rgb,1)
        p.inputs['Emission Color'].default_value=(*rgb,1)
        if noise:
            co=node(m,'TexCoord',-961,170).outputs['Generated']
            sc=vec(m,'MULTIPLY',co,(1.,5.,1.),-739,138)
            n=node(m,'TexNoise',-513,154,sc)
            n.inputs['Scale'].default_value=noise
            bump=node(m,'Bump',-190,-5)
            link(m,n.outputs[0],bump.inputs['Height'])
            bump.inputs['Distance'].default_value=.00028;bump.inputs['Strength'].default_value=.6
            link(m,bump.outputs[0],p.inputs['Normal'])
    p.inputs['Emission Strength'].default_value=glow
    node(m,'OutputMaterial',481,260,p.outputs[0])
    return m
def light(c,name,p,target,r,h,tone,w):
    o=obj(c,name,b.data.lights.new(name,'AREA'));o.location=p
    o.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    o.data.shape='RECTANGLE';o.data.size=r;o.data.size_y=h;o.data.color=tone
    if isinstance(w,list):
        for f,e in w:key(o.data,'energy',f,e)
    else:o.data.energy=w
    return o
def smooth(v):v=max(0,min(1,v));return v*v*(3-2*v)
def grid(n,k):
    return [(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(k) for i in range(n)]
def hide_after(o,f):
    for k in ['hide_render','hide_viewport']:
        key(o,k,f-1,False);key(o,k,f,True)
def prepare_pass():
    # Reuse original camera, silhouettes and animated occluders with a transparent render layer.
    s.render.use_compositing=False
    s.render.film_transparent=True
    for c in list(s.collection.children):
        use=c.name.startswith(('01','08','09')) or (act==2 and c.name.startswith('10'))
        if not use:s.collection.children.unlink(c);continue
        if c.name.startswith('01'):continue
        for o in c.objects:
            if o.type=='LIGHT':o.hide_render=True;continue
            if o.type not in ('MESH','CURVE'):continue
            for m in o.data.materials:
                if not m or m.get('passmask'):continue
                m['passmask']=True
                end=next((v for v in m.node_tree.nodes if v.type=='OUTPUT_MATERIAL' and v.is_active_output),None)
                if not end:continue
                keep=[t for t in m.node_tree.nodes if t.type=='MIX_SHADER' and any(inp.is_linked and inp.links[0].from_node.type=='BSDF_TRANSPARENT' for inp in t.inputs[1:])]
                hold=node(m,'Holdout',0,-555).outputs[0]
                if keep:
                    q=keep[-1]
                    pos=2 if q.inputs[1].links and q.inputs[1].links[0].from_node.type=='BSDF_TRANSPARENT' else 1
                    link(m,hold,q.inputs[pos]);link(m,q.outputs[0],end.inputs[0])
                else:link(m,hold,end.inputs[0])
    s.world=b.data.worlds.new('Indigo bounce')
    s.world.color=(.025,.031,.065)
    s.frame_start,s.frame_end=((1,240) if act==1 else (241,480))
if act<3:prepare_pass()
prop=coll('11 | Moonlit sakura • '+style)
details=coll('12 | Decorative accents')
shine=coll('13 | Stage light')
if act==1:
    depth=1.46;ox,oy=1028,456;tilt=-.762;span=348;rad=27.8
elif act==2:
    depth=1.42;ox,oy=500,0;tilt=.218;span=372;rad=37.45
else:
    depth=1.591;ox,oy=485,836;tilt=.009;span=295;rad=26.5
def photo(x,y,d):
    if act<3:
        scale=42.6976738/35*d*6/9792
        return Vector(((x-688)*scale,(5504/12-y)*scale,-d))
    return Vector((-.287+(1.125*.171+(x-976)*.6328125/1200)*d,(.34-y/1200)*.6328125*d,-d))
unit=(photo(ox+1,oy,depth)-photo(ox,oy,depth)).length
origin=photo(ox,oy,depth)
base=obj(prop,'Painted axis | photo registration',None)
base.location=origin
base.rotation_euler.z=atan(tilt)
base.scale=(unit,unit,unit)
def parent(o):
    o.parent=base
    return o
def revolve(label,profile,m,steps=64,paint=False):
    # Decorative screen surface only, in local artboard units. Back seam faces away.
    ps=[];uv=[]
    for y,r in profile:
        for j in range(steps+1):
            t=2*pi*(j/steps-.5)
            ps.append((r*sin(t),-y,r*.865*cos(t)))
            uv.append((.25+t/pi,1-.156-(y-36)/172))
    return parent(mesh(prop,label,ps,[tuple(reversed(f)) for f in grid(steps,len(profile)-1)],m,uv))
def stroke(label,points,m,size,closed=False,c=details):
    curve=b.data.curves.new(label,'CURVE')
    curve.dimensions='3D';curve.bevel_depth=size;curve.bevel_resolution=2
    spline=curve.splines.new('POLY');spline.points.add(len(points)-1)
    for p,v in zip(spline.points,points):p.co=(*v,1.)
    spline.use_cyclic_u=closed;curve.materials.append(m)
    return parent(obj(c,label,curve))
gold=surface('Kintsugi • champagne',(.71,.34,.082),.73,.258,.17)
amber=surface('Gilt • sunlit bevel',(.91,.56,.207),.61,.22,.23)
dusk=surface('Aubergine • lacquer',(.037,.021,.084),.38,.264,.18,18)
blue=surface('Indigo • inlay',(.035,.063,.171),.37,.228,.28)
lav=surface('Iris • thread',(.245,.164,.395),.1,.46,.24)
rose=surface('Sakura • silk knot',(.559,.067,.178),.14,.36,.28)
jewel=surface('Moonstone',(.208,.552,.754),.19,.21,.70)
def ring(y,r,h,m,label='Gilded hem'):
    revolve(label,[(y-h*.5,r*.95),(y-h*.42,r),(y+h*.41,r),(y+h*.5,.95*r)],m)
def petal_stamp(y,r,sz,m):
    for j in range(5):
        t=j*pi*.4+.15
        pp=[]
        for i in range(26):
            a=i*2*pi/26
            x=sz*.23*sin(a);v=sz*(.48+.33*cos(a)-.08*cos(2*a))
            xx=x*cos(t)-v*sin(t);yy=y+x*sin(t)+v*cos(t)
            pp.append((xx,-yy,.865*r*sqrt(max(0,1-(xx/r)**2))+.86))
        stroke('Five petal tracery',pp,m,sz*.109,True)
    stroke('Dew',[(0,-y,r*.865+.45),(0,-y,r*.865+1.55)],jewel,sz*.163)
start=-201 if act==2 else 0
if style=='A':
    printed=surface('A • woven silk scan',(.68,.70,.93),.12,.42,.199,paint=True)
    revolve('A | silk brocade',[(start,rad),(span,rad)],printed,96,True)
else:
    silk=surface('B • shadowed violet braid',(.042,.024,.115),.026,.46,.198,85)
    bright=surface('B • violet satin',(.102,.046,.199),.045,.421,.18,78)
    brocade=surface('B • warm silk',(.71,.418,.173),.21,.44,.20,64)
    revolve('B | gold beneath indigo',[(start,rad*.91),(span,rad*.91)],brocade)
    pitch=rad*1.56
    for sign in (-1,1):
        # Two directions of sculpted silk with rounded edges and alternating overlap.
        loops=round((span-start)/pitch)+3
        for row in range(loops):
            center=span-(row+.01)*pitch
            path=[];st=[];seams=[[],[]]
            for j in range(87):
                a=-pi/2-.25+(pi+.50)*j/86
                za=center+sign*pitch*.64*a
                for i in range(9):
                    fac=i/4-1
                    y=min(span,max(start,za+fac*pitch*.296))
                    r=rad*(.998+.048*sign*cos(4*a)-.032*fac**6)
                    path.append((r*sin(a),-y,.865*r*cos(a)))
                    st.append((j/86,i/8))
                    if i in (1,7):seams[i//7].append(((r+.28)*sin(a),-y,.865*(r+.28)*cos(a)))
            parent(mesh(prop,'B | crossing ribbon',path,grid(8,86),silk if sign==1 else bright,st))
            for path in seams:stroke('B | silvery selvedge',path,lav,.36)
            if sign==1 and start+18<center-.5*pitch<span-10:
                petal_stamp(center-.5*pitch,.916*rad,rad*.29,gold)
    revolve('B | silk return',[(start,rad*.90),(span,rad*.90)],dusk)
if act!=2:
    revolve('Crown',[(start-4,.02),(start-3,rad*.86),(start,rad*1.03),(start+20,rad*1.03)],gold)
    ring(start+10,rad*1.052,12,blue)
    ring(start+18,rad*1.06,2.9,amber)
ring(span-12,rad*1.08,17,gold)
ring(span-24,rad*1.045,3,amber)
ring(span-12,rad*1.092,8,blue)
revolve('Twilight • lacquer',[(span-4,.927*rad),(span+775,.918*rad)],dusk)
for y,h,r,m in [(span+1,4,1.055,amber),(span+6,6,1.24,gold),(span+12,5,1.28,amber),(span+18,5,1.18,gold),(span+33,21,1.015,blue),(span+24,4,1.047,amber),(span+46,4,1.05,gold),(span+52,2,1.,amber)]:
    ring(y,rad*r,h,m)
petal_stamp(span+35,rad*1.026,11.2,amber)
for side in (-1,1):
    stroke('Twin lacquer lines',[(rad*side*.634,-span-y,rad*.585) for y in (55,766)],gold,.97)
if act!=1:
    for y in range(span+115,span+556,138):
        petal_stamp(y,rad*.926,rad*.55,gold)
        stroke('Inlaid lozenge',[(rad*.505*sin(t)**3,-y-41*cos(t),.865*rad*sqrt(.926**2-(.505*sin(t)**3)**2)+.32) for t in [pi*i/32 for i in range(64)]],lav,.75,True)
if act==3:
    for side in (-1,1):
        t=pi/2
        # A silk tie suspended beside the lacquer.
        loop=[(-26-(25+side*8)*sin(t)**2,-span-33-side*15*sin(2*t),19+4*cos(t)) for t in [pi*i/32 for i in range(65)]]
        stroke('Coral loop',loop,rose,2.55)
        ribbon=stroke('Windblown cord',[(-33-side*3-u*.33,-span-35-u,20+2*sin(u*.13)) for u in range(85)],rose,2.27)
    for o in list(prop.objects)+list(details.objects):hide_after(o,746)


# Foreground fingers follow camera parallax. These outlines are 2D occlusion stencils.
if act<3:
    mask=mat('Occlusion | fingers')
    node(mask,'OutputMaterial',40,150,node(mask,'Holdout',-160,150).outputs[0])
    def protect(label,points):
        pts=[photo(x,y,depth-.041) for x,y in points]
        return mesh(details,label,pts,[tuple(range(len(pts)))],mask,soft=False)
    if act==1:
        protect('Preserve raised wrist',[(932,432),(952,458),(964,478),(972,507),(974,533),(969,571),(960,683),(949,752),(927,788),(880,805),(850,777),(849,749),(856,709),(873,666),(894,599),(918,540),(913,499),(886,459)])
        protect('Preserve lower hand',[(472,793),(637,836),(692,858),(714,868),(736,886),(748,904),(744,960),(550,965)])
    else:
        protect('Preserve index',[(486,44),(501,43),(529,49),(570,62),(615,81),(620,121),(587,112),(551,90),(520,73),(492,58)])
        protect('Preserve middle',[(467,75),(483,80),(516,95),(557,105),(588,118),(619,130),(627,155),(566,143),(536,136),(500,124),(472,104)])
        protect('Preserve ring finger',[(482,122),(509,135),(553,147),(581,150),(615,144),(624,191),(567,181),(530,172),(494,158)])
        protect('Preserve palm',[(552,55),(653,81),(677,154),(655,199),(603,188),(578,109)])
    # Mirror the dominant colours in the source plates.
    t=origin+Vector((.06,-.19,0))
    light(shine,'Lantern reflection',t+Vector((.54,.21,.23)),t,.135,.73,(1,.56,.31),[(1,2.55),(93,2),(127,1.14),(168,3.05),(239,2)] if act==1 else [(241,1.96),(350,1.32),(406,2.91),(454,3.86)])
    light(shine,'Rim | blue',t+Vector((-.36,.35,.05)),t,.13,.85,(.49,.57,1),1.85)
    light(shine,'Silk fill',t+Vector((.03,-.062,.5)),t,.62,1.32,(.69,.58,.92),.78)
    # The plate contains the full original rendered foreground. Working passes store only the new geometry.
    s.cycles.use_denoising=False
    s.cycles.sample_clamp_direct=1.55
    s.cycles.sample_clamp_indirect=.78
else:
    # Feather away only the former dark costume silhouette below the hand. No changes to the master PNG.
    m=b.data.materials['Silver in evening light | source RGBA']
    ns=m.node_tree.nodes
    sh=next(n for n in ns if n.type=='MIX_SHADER')
    rgba=sh.inputs[0].links[0].from_socket
    uv=next(n for n in ns if n.type=='TEX_COORD').outputs['UV']
    xy=node(m,'SeparateXYZ',-2250,-1255,uv)
    x=mathn(m,'MULTIPLY',xy.outputs['X'],1800,-2020,-1100)
    y=mathn(m,'MULTIPLY',xy.outputs['Y'],1200,-2020,-1370)
    xgate=node(m,'MapRange',-1730,-940,x,537,566,1,0).outputs[0]
    xshift=mathn(m,'MULTIPLY_ADD',x,.33,-1750,-1405)
    xshift.node.inputs[2].default_value=1200-1026.6
    # bottom of the hand runs from (448,878) to (518,854)
    hy=mathn(m,'SUBTRACT',y,xshift,-1480,-1280)
    bottom=node(m,'MapRange',-1230,-1190,hy,-3,3,1,0).outputs[0]
    inside=mathn(m,'MULTIPLY',bottom,xgate,-903,-1204)
    handmask=mathn(m,'SUBTRACT',1,inside,-676,-1176)
    link(m,mathn(m,'MULTIPLY',handmask,rgba,370,-14),sh.inputs[0])
    # Smooth toe response in linear space, with a separate warm reflection on the far arm.
    emission=next(n for n in ns if n.type=='EMISSION')
    old=emission.inputs[0].links[0].from_socket
    arm=node(m,'MapRange',-1171,-1537,x,516,662,1,0).outputs[0]
    arm=mathn(m,'MULTIPLY',arm,node(m,'MapRange',-905,-1550,y,576,460,0,1).outputs[0],-691,-1528)
    duskTone=vec(m,'ADD',old,(.0026,.0023,.0051),-696,961)
    curve=node(m,'Gamma',-457,896,duskTone,.918).outputs[0]
    arm=mathn(m,'MULTIPLY',arm,node(m,'MapRange',-906,-1750,y,241,358,0,1).outputs[0],-654,-1752)
    bounce=vec(m,'MULTIPLY',arm,(.055,.024,.014),-345,-1321)
    lightspill=vec(m,'ADD',curve,bounce,-211,979)
    # Animated broad warm/cool bands from the gallery fall across the photographed relief.
    pos=mathn(m,'MULTIPLY_ADD',y,.40,-1010,1565)
    pos.node.inputs[2].default_value=-1234.
    pos=mathn(m,'ADD',pos,x,-798,1487)
    for f,value in [(588,-1160),(620,-1325),(658,-1434),(705,-1297),(735,-1195)]:
        key(pos.node.inputs[0].links[0].from_node.inputs[2],'default_value',f,value)
    gain=mathn(m,'ABSOLUTE',pos,0,-594,1489)
    stripe=node(m,'MapRange',-363,1513,gain,40,228,1,0).outputs[0]
    goldtone=vec(m,'MULTIPLY',stripe,(.21,.098,.037),-147,1409)
    tone=vec(m,'ADD',goldtone,(.842,.853,.94),48,1415)
    shaded=vec(m,'MULTIPLY',tone,lightspill,237,962)
    # A low-strength diffuse contribution allows the actual sun and side lights to respond to surface normals.
    link(m,shaded,emission.inputs[0])
    diff=node(m,'BsdfDiffuse',361,788,shaded,.43)
    body=node(m,'MixShader',630,463,.095,emission.outputs[0],diff.outputs[0])
    link(m,body.outputs[0],sh.inputs[2])
    t=origin+Vector((0,-.151,0))
    light(shine,'Sunset | thin side strip',t+Vector((-.40,.22,.05)),t,.126,.66,(1,.44,.21),[(561,1),(606,2.32),(639,1.86),(692,2.59),(735,0)])
    light(shine,'Evening | silver return',t+Vector((.42,-.115,.18)),t,.113,.65,(.44,.51,1),[(583,.32),(664,1.15),(737,0)])


if act==3:
    for name,frame in [('Return | first frame',1),('Kasumi | islands through amber haze',480)]:
        if mode=='mask':continue
        group=b.data.materials[name]
        target=next(t for t in group.node_tree.nodes if t.type=='TEX_IMAGE' and t.image.name.startswith('f0'))
        plate=out/style/'clip'/f'f{frame:04}.png'
        # Both looks are hidden entirely by the paper at 480. Allow early still renders.
        if mode=='key' and frame==480 and not plate.exists():plate=out/'B/clip/f0480.png'
        target.image=b.data.images.load(str(plate))
        target.image.pack()
    # Rosewood follows local axes. Pillars, horizontal beams and copper don't share a flat projection.
    wood=b.data.images.load(str(assets/'cedar.png'));wood.pack()
    def grain(m,orient,mul,ambient,rough):
        p=next(k for k in m.node_tree.nodes if k.type=='BSDF_PRINCIPLED')
        co=node(m,'TexCoord',-1780,753).outputs['Object']
        mapped=node(m,'Mapping',-1500,822,co)
        mapped.inputs['Rotation'].default_value=(0,-.253,0)
        mapped.inputs['Scale'].default_value=orient
        tex=node(m,'TexImage',-1181,735,mapped.outputs[0])
        tex.image=wood;tex.projection='BOX';tex.projection_blend=.16
        tex.extension='MIRROR'
        base=vec(m,'MULTIPLY',tex.outputs[0],mul,-779,824)
        old=p.inputs['Base Color'].links[0].from_socket
        combo=node(m,'MixRGB',-311,734,.68,old,base).outputs[0]
        for socket in ('Base Color','Emission Color'):link(m,combo,p.inputs[socket])
        p.inputs['Emission Strength'].default_value=ambient
        p.inputs['Coat Weight'].default_value=.39
        p.inputs['Coat Roughness'].default_value=.21
        lightness=node(m,'RGBToBW',-823,1260,tex.outputs[0]).outputs[0]
        roughmap=node(m,'MapRange',-541,1360,lightness,.015,.15,rough+.078,rough-.056)
        link(m,roughmap.outputs[0],p.inputs['Roughness'])
        bumps=node(m,'Bump',-379,1081)
        bumps.inputs['Distance'].default_value=.00165;bumps.inputs['Strength'].default_value=.41
        link(m,lightness,bumps.inputs['Height'])
        if p.inputs['Normal'].links:link(m,p.inputs['Normal'].links[0].from_socket,bumps.inputs['Normal'])
        link(m,bumps.outputs[0],p.inputs['Normal'])
    lacquer=b.data.materials['Bengara | red lacquer']
    beams=lacquer.copy();beams.name='Rubbed vermilion | rail'
    for o in b.data.collections['05 | Balustrade • lacquer and brass'].objects:
        if o.data.materials[0]==lacquer:o.data.materials[0]=beams
    grain(lacquer,(.74,.65,.74),(1.04,1.09,1.68),.119,.31)
    grain(beams,(1.26,1.25,.38),(1.09,1.09,1.77),.13,.285)
    grain(b.data.materials['Oiled cypress'],(.46,1.1,1.48),(.67,2.72,3.55),.136,.31)
    grain(b.data.materials['Smoked cedar'],(.47,.82,1.45),(.26,1.52,2.66),.23,.46)
    q=b.data.materials['Worn gold leaf']
    p=next(k for k in q.node_tree.nodes if k.type=='BSDF_PRINCIPLED')
    noise=next(n for n in q.node_tree.nodes if n.type=='TEX_NOISE')
    link(q,node(q,'MapRange',-429,664,noise.outputs[0],.24,.75,.189,.475).outputs[0],p.inputs['Roughness'])
    p.inputs['Emission Strength'].default_value=.077
    # Rolled edge, small studs, and relief on the near brass fittings.
    band=coll('14 | Rail • gilt and indigo inlay')
    def xyz(u,v,z):
        a=.252843
        return (-.287+cos(a)*u+sin(a)*v,z-1.68,sin(a)*u-cos(a)*v)
    def trim(name,pts,size,material,close=False):
        data=b.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=size;data.bevel_resolution=2
        spline=data.splines.new('POLY');spline.points.add(len(pts)-1)
        for pp,v in zip(spline.points,pts):pp.co=(*v,1)
        spline.use_cyclic_u=close;data.materials.append(material)
        return obj(band,name,data)
    U=-1.78
    for z in (.874,.966):
        trim('Lacquer | line of gold',[xyz(U+.079,v,z) for v in (-1.4,25)],.00176,gold)
    for i in range(0,27):
        v=.72+i*.735
        if i%4==2:
            for k in (-1,1):
                trim('Raised edge',[xyz(U+.083,v+d*.083,.922+k*.051) for d in [-1,1]],.00345,amber)
            trim('Indigo fillet',[xyz(U+.0843,v+.047*cos(t*pi/28),.922+.047*sin(t*pi/28)) for t in range(56)],.00286,dusk,True)
            for k in range(5):
                pts=[]
                for l in range(32):
                    a=l*pi/16;theta=k*2*pi/5
                    x=.012*cos(a);y=.02+.017*sin(a)
                    pts.append(xyz(U+.088,v+x*cos(theta)+y*sin(theta),.922+y*cos(theta)-x*sin(theta)))
                trim('Plum blossom',pts,.00279,amber,True)
            for k in (-1,1):
                for j in (-1,1):
                    trim('Stud',[xyz(U+r,v+k*.066,.922+.032*j) for r in (.082,.088)],.0051,dusk)
        if i%4==0:
            for h in (.984,1.013):
                trim('Gold leaf | cap edge',[xyz(U+.095,v+d*.095,h) for d in [-1,1]],.003,amber)
    for j in range(10):
        v=1.85+j*2.1
        for z in (.178,.261,1.356,1.444):
            trim('Collar | thin gilding',[xyz(1.47+.175*cos(i*pi/42),v+.175*sin(i*pi/42),z) for i in range(84)],.004,amber,True)
    for o in band.objects:hide_after(o,746)
    # A cooler, softer bounce for the back wall. Black level changes locally.
    light(shine,'Late light | floor bounce',(1.29,-.86,-5.4),(1.63,-.4,-5.9),1.7,4.3,(.46,.39,.84),[(481,3),(644,8),(719,4),(744,0)])
    # Keep the paper and forest junctions on their original frames. Arrive at the face earlier.
    def ease(f,x,y):return smooth((f-x)/(y-x))
    for f in range(480,711,2):
        p=ease(f,501,636)
        q=ease(f,508,578)
        key(cam,'location',f,(-.65+.321*ease(f,503,633)+.042*ease(f,591,711),.086*(1-ease(f,495,635)),0))
        key(cam,'rotation_euler',f,(0,1.014*(1-p),0))
        key(cam.data,'lens',f,36/(.476+.649*q))
        key(cam.data,'shift_y',f,-.058-.032*ease(f,507,588))
    for f,z in [(580,10.),(597,4.8),(601,3.1),(614,1.695),(623,1.67),(650,1.66),(711,1.68)]:
        key(cam.data.dof,'focus_distance',f,z)
    # Gently grade the transition rather than losing the lacquer texture to black.
    m=b.data.materials['Aged vermilion']
    post=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for f,power in [(481,.041),(711,.045),(730,.057),(742,.086),(746,.092),(751,.083),(766,.044),(780,.041)]:
        key(post.inputs['Emission Strength'],'default_value',f,power)
    # Distant under-eaves receive blue ambient fill.
    m=b.data.materials['Kasumi | islands through amber haze']
    tex=next(n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and 'panorama' in n.image.name)
    con=list(tex.outputs[0].links)
    lift=node(m,'Gamma',-561,786,tex.outputs[0],.949)
    for ln in con:link(m,lift.outputs[0],ln.to_socket)
    for o in details.objects:
        if o.name.startswith('Windblown cord'):
            for point in o.data.splines[0].points:
                initial=tuple(point.co)
                travel=smooth((-initial[1]-span-35)/85)
                for ff in range(578,745,7):
                    key(point,'co',ff,(initial[0]+travel*(4*sin(ff*.11)+2*cos(ff*.184)),initial[1],initial[2],1))
    if mode in ('clip','save','audit'):
        safety=[]
        for f in range(580,737):
            s.frame_set(f)
            eye=world_to_camera_view(s,cam,photo(976,340,1.622))
            for o in b.data.collections['07 | Sakura • tumbling petals'].objects:
                p=world_to_camera_view(s,cam,o.location)
                if .04<p.z<eye.z and abs(p.x-eye.x)<.079 and abs(p.y-eye.y)<.073:safety.append([f,o.name])
        (out/f'eyes_{style}.json').write_text(json.dumps(safety))
        print('Eye proximity:',safety[:6])

def export():
    s.name=f'{act:02} | Moonlit sakura | '+style
    s.render.filepath=f'//../../05_render/preview/shot03_gallery_v02/{style}/act{act}_'
    s.frame_set({1:116,2:310,3:674}[act])
    b.context.preferences.filepaths.save_version=0
    b.ops.outliner.orphans_purge(do_recursive=True)
    resolution(3840 if act==3 else 1280)
    b.ops.wm.save_as_mainfile(filepath=str(root/f'04_blender/scenes/shot0{act}_sakura_{style}_v02.blend'),compress=True)
    resolution(width)
if mode in ('clip','save','alpha'):export()
if mode=='mask':
    for c in list(s.collection.children):
        if not c.name.startswith(('02 | Near','03 | Camera','13 | Stage')):c.hide_render=True
    s.cycles.use_denoising=False
if len(frames)==2 and mode in ('clip','mask','alpha','compare'):frames=range(frames[0],frames[1]+1)
folder=out/style/mode
folder.mkdir(parents=True,exist_ok=True)
for f in frames:
    s.frame_set(f)
    s.render.filepath=str(folder/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
