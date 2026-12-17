"""Shot01 V05. Run on the packed bridge v04 in Blender 5.3, see docs/shot01-detail.md."""
from pathlib import Path
import bpy as b
from math import sin,cos,exp,pi,sqrt,atan2
from mathutils import Vector
import random,json
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot01_detail'
out.mkdir(exist_ok=True,parents=True)
s=b.context.scene
assert b.app.background and Path(b.data.filepath).name=='shot01_bridge_v04.blend'
s.name='01 | After rain'
s.render.filepath='//../../05_render/preview/shot01_detail/motion_'
s.frame_set(1)
objs=b.data.objects
mats=b.data.materials
cam=s.camera
K=cam.data.sensor_width/35
rng=random.Random(246905)
actor=objs['DSC_2469 | hand-fit relief']
lamp=objs['Lantern | amber key']
cap=objs['Toro | origin']
stats={}
def group(name):
    c=b.data.collections.new(name)
    s.collection.children.link(c)
    return c
def spawn(c,name,mesh):
    o=objs.new(name,mesh)
    c.objects.link(o)
    return o
def key(o,p,f,x):
    setattr(o,p,x)
    o.keyframe_insert(data_path=p,frame=f)
def first(o):
    for f,v in [(1,False),(240,False),(241,True),(294,True)]:
        key(o,'hide_render',f,v)
        key(o,'hide_viewport',f,v)
    return o
def curves(o):
    a=o.animation_data
    return a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
def smooth(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)
def fade(x,a,b):return smooth((x-a)/(b-a))
def G(x,c,r):return exp(-((x-c)/r)**2)
def breeze(f):
    return (.22+.44*sin(.075*f-.5)+.19*sin(.142*f+.83)+.71*G(f,74,13)+.72*G(f,158,15)+.89*G(f,202,10))
def flutter(f):return (.49*sin(f*.251)+.32*sin(.39*f-1.3)+.16*sin(.61*f+1))*(.62+.42*breeze(f))
def breathe(f):
    t=f*2*pi/123+.18*sin(.036*f)-.75
    return .78*sin(t)-.18*cos(2*t)+.057*sin(.13*f)
def shape(o,label,deltas,fn):
    if not o.data.shape_keys:o.shape_key_add(name='Rest',from_mix=False)
    sh=o.shape_key_add(name=label,from_mix=False)
    sh.slider_min=-2
    sh.slider_max=2
    for j,d in deltas:sh.data[j].co+=Vector(d)
    for f in range(1,245,3):key(sh,'value',f,fn(f))
    return sh
def node(m,name,x,y,*inputs,op=None,label=''):
    n=m.node_tree.nodes.new('ShaderNode'+name)
    n.location=(x,y)
    if label:n.label=label
    if op:n.operation=op
    for i,v in enumerate(inputs):
        if isinstance(v,b.types.NodeSocket):m.node_tree.links.new(v,n.inputs[i])
        elif v is not None:n.inputs[i].default_value=v
    return n
def get(m,kind):return next(n for n in m.node_tree.nodes if n.type==kind)
def wire(m,a,z):m.node_tree.links.new(a,z)
def material(name):
    m=mats.new(name)
    m.use_nodes=True
    m.node_tree.nodes.clear()
    return m
def noise(m,p,x,y,scale,detail=3):
    n=node(m,'TexNoise',x,y,p)
    n.inputs['Scale'].default_value=scale
    n.inputs['Detail'].default_value=detail
    return n.outputs['Fac']
def mapr(m,p,x,y,start,end,a,b):
    return node(m,'MapRange',x,y,p,start,end,a,b).outputs[0]
def vec(m,op,p,q,x,y):return node(m,'VectorMath',x,y,p,q,op=op).outputs[0]
def math(m,op,p,q,x,y):return node(m,'Math',x,y,p,q,op=op).outputs[0]
def mult(m,p,v,x,y):return node(m,'VectorMath',x,y,p,None,None,v,op='SCALE').outputs[0]
def follow(val,ratio):
    fc=val.driver_add('default_value')
    var=fc.driver.variables.new()
    var.name='power'
    var.targets[0].id_type='LIGHT'
    var.targets[0].id=lamp.data
    var.targets[0].data_path='energy'
    fc.driver.expression='power*'+str(ratio)
# Divide the real relief into non-overlapping subsets. Boundary copies get identical weights.
def xy(i):
    return 300+794*(i%199)/198,48+(5504/6-48)*(i//199)/220+5*max(0,(i//199)-219)
def portion(x,y):
    if 277<y<399 and x>887 and x<957:return 3
    if (602<x<672 and 315<y<383) or (365<y<446 and abs(x-657-.47*(y-365))<14) or (358<y<416 and abs(x-656+.40*(y-358))<14):return 2
    if 362<y<533 and 605<x<740:return 1
    return 0
def offsets(i):
    x,y=xy(i)
    # Distances are screen-space photo units, Z is independently displaced towards the viewer.
    w=fade(y,397,501)*fade(y,564,512)*fade(x,593,633)*fade(x,755,714)
    side=fade(x,675,628)*fade(x,590,613)*fade(y,307,342)*fade(y,420,396)
    tail=G(x,657+.48*(y-365),17)*fade(y,365,431)*fade(y,464,434)
    left=G(x,656-.42*(y-358),16)*fade(y,365,401)*fade(y,427,404)
    rt=fade(x,903,935)*fade(x,969,946)*fade(y,282,297)*fade(y,405,383)
    tip=side*.4+tail+left*.77+rt
    chest=G(x,689,182)*G(y,605,140)*fade(y,460,549)*fade(y,859,743)*fade(x,911,807)*fade(x,471,535)
    sleeve=G(x,511,74)*G(y,557,79)*fade(y,658,611)*fade(x,410,461)
    tunic=G(x,660,147)*G(y,670,126)*fade(y,488,559)*fade(x,847,762)*fade(y,810,741)
    return [
        (-9.2*w,1.23*w,.0065*w),
        (3.25*w*sin(.043*(x-651)+.024*(y-405)),1.9*w,.003*w*cos(.063*x)),
        (-5.8*tip,(1.9*side+2.6*tail-1.9*left+rt*1.7),.0041*tip),
        (3.9*(rt+left-tail),2.3*(side-rt+tail),.003*(side+tail-rt)),
        ((x-681)*.012*chest-.84*sleeve,3.55*chest+1.54*sleeve,.0073*chest+.002*sleeve),
        (-1.74*sleeve+1.55*tunic*sin(x*.057+y*.038),1.32*sleeve-.75*tunic,.0031*(tunic*cos(.088*x+.04*y)+sleeve))]
hair=group('02b | Tress and cords')
labels=['DSC_2469 | hand-fit relief','Hair | left silver tips','Cord | left bow and tails','Cord | right pink loop']
fields=[('Wind | pendulum',lambda f:breeze(f-5)),('Wind | tress ends',lambda f:flutter(f-7)),
        ('Pink | wind',lambda f:breeze(f-2)),('Pink | follow through',flutter),
        ('Breath | ribs and shoulder',breathe),('Cloth | delayed folds',lambda f:.67*breathe(f-6)+.59*flutter(f-4))]
orig=actor.data
assert len(orig.vertices)==199*221
P=[v.co.copy() for v in orig.vertices]
uv=[None]*len(P)
for l in orig.loops:uv[l.vertex_index]=orig.uv_layers.active.data[l.index].uv.copy()
W=[v.value for v in orig.attributes['Practical response'].data]
faces=[[] for _ in labels]
for poly in orig.polygons:
    ids=list(poly.vertices)
    x,y=xy(ids[0])
    faces[portion(x+2,y+2)].append(ids)
stats['panels']={}
for k,subset in enumerate(faces):
    ids=sorted(set(j for face in subset for j in face))
    table={i:j for j,i in enumerate(ids)}
    me=b.data.meshes.new(labels[k]+' | stitched')
    me.from_pydata([P[i] for i in ids],[],[[table[i] for i in face] for face in subset])
    me.materials.append(orig.materials[0])
    me.uv_layers.new(name='Projection UV')
    me.attributes.new('Practical response','FLOAT','POINT')
    me.attributes.new('Source index','INT','POINT')
    for j,i in enumerate(ids):
        me.attributes['Practical response'].data[j].value=W[i]
        me.attributes['Source index'].data[j].value=i
    layer=me.uv_layers.active.data
    for l in me.loops:layer[l.index].uv=uv[ids[l.vertex_index]]
    for poly in me.polygons:poly.use_smooth=True
    me.update()
    if k==0:
        actor.data=me
        o=actor
    else:o=first(spawn(hair,labels[k],me))
    shifts=[[] for _ in fields]
    for j,i in enumerate(ids):
        unit=-P[i].z*K/1632
        for q,(dx,dy,dz) in enumerate(offsets(i)):
            if abs(dx)+abs(dy)+abs(dz)<.000001:continue
            # Compensate relief motion along the projection ray so the face cannot slide.
            delta=Vector((dx*unit,dy*unit,0))+P[i]*(dz/P[i].z)
            shifts[q].append((j,delta))
    for pairs,(label,fn) in zip(shifts,fields):
        if pairs:shape(o,label,pairs,fn)
    stats['panels'][o.name]=dict(faces=len(subset),vertices=len(ids),fields=[k.name for k in me.shape_keys.key_blocks])
assert sum(map(len,faces))==len(orig.polygons)
# Small coordinated sway in the near branches and flowers.
for name,sign in [('Momiji | near upper right',1),('Ajisai | near left',-1)]:
    o=objs[name]
    weights=[((1-i%31/30 if sign==1 else i%31/30)*(.58+.42*sin(2*(i//31)/22))) for i in range(len(o.data.vertices))]
    shape(o,'Gust | free ends',[(i,(-w*.009,sign*w*.004,w*.005)) for i,w in enumerate(weights)],lambda f:breeze(f-3*sign))
    shape(o,'Residual sway',[(i,(.001*w,w*.0032*sin(i%31*.26),0)) for i,w in enumerate(weights)],lambda f:flutter(f-6*sign))
# Reduce the warm contribution at already silver-white highlights only.
get(orig.materials[0],'MAP_RANGE').inputs[4].default_value=.105
print('PANELS',stats['panels'],flush=True)
# Stone and canopy share large dark patches, separate pore scale and thin-film sheen.
for name in ['Wet granite','Moss over granite']:
    m=mats[name]
    top=name.startswith('Moss')
    bs=get(m,'BSDF_PRINCIPLED')
    bump=get(m,'BUMP')
    coord=get(m,'TEX_COORD').outputs['Object']
    bulk=get(m,'TEX_NOISE').outputs[0]
    micro=noise(m,coord,-700,-420,436,3.5)
    height=math(m,'ADD',bulk,math(m,'MULTIPLY',micro,.52,-455,-398),-245,-260)
    wire(m,height,bump.inputs['Height'])
    bump.inputs['Strength'].default_value=.49
    bump.inputs['Distance'].default_value=.00225
    rough=mapr(m,bulk,-339,558,.32,.67,.21,.75 if top else .48)
    wire(m,rough,bs.inputs['Roughness'])
    bs.inputs['Coat Weight'].default_value=.24 if top else .43
    bs.inputs['Coat Roughness'].default_value=.18
    ramp=get(m,'VALTORGB').color_ramp
    if top:
        ramp.elements[1].color=(.083,.142,.019,1)
        ramp.elements.new(.44).color=(.024,.033,.026,1)
        ramp.elements.new(.57).color=(.034,.066,.012,1)
    else:ramp.elements.new(.53).color=(.029,.028,.027,1)
    # soft scattered sky fill under the leaf canopy
    wire(m,get(m,'VALTORGB').outputs[0],bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value=.21 if top else .078
practical=curves(lamp.data)[0]
frames=list(range(1,240,2))+[240]
power=[(f,practical.evaluate(f)*(1+.051*sin(.35*f)+.033*sin(.692*f+.9)+.029*sin(.155*f+1.33)-.06*G(f,144,3))) for f in frames]
for f,v in power:key(lamp.data,'energy',f,v)
glass=mats['Washi | linked to amber key']
hot=next(n for n in glass.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='DISTANCE')
for f in frames:
    key(hot.inputs[1],'default_value',f,(.144+.027*sin(.19*f),.445+.032*sin(.34*f+.4)+.018*sin(.62*f),.66+.026*sin(.13*f)))
fibres=noise(glass,get(glass,'TEX_COORD').outputs['Generated'],-606,-379,72,2)
paper=mult(glass,get(glass,'VALTORGB').outputs[0],mapr(glass,fibres,-354,-375,.25,.75,.84,1.16),-13,-219)
wire(glass,paper,get(glass,'EMISSION').inputs[0])
drips=group('04b | Moss and eave rain')
# Reusable flattened ellipsoids in the lantern local XZ plane. Irregular tufts on the slope.
def bead(vs,fs,p,r,n=8,steps=5,jitter=0):
    start=len(vs)
    for a in range(steps+1):
        t=pi*a/steps
        count=n if 0<a<steps else 1
        for i in range(count):
            h=2*pi*i/n
            d=1+jitter*rng.uniform(-1,1)
            vs.append((p[0]+r[0]*d*cos(h)*sin(t),p[1]+r[1]*d*cos(t),p[2]+r[2]*d*sin(h)*sin(t)))
    for i in range(n):
        j=(i+1)%n
        fs.append((start,start+1+j,start+1+i))
        for a in range(steps-2):
            u=start+1+a*n
            fs.append((u+i,u+j,u+j+n,u+i+n))
        u=start+1+(steps-2)*n
        fs.append((u+i,u+j,u+n))
def mesh(name,vs,fs,m):
    data=b.data.meshes.new(name)
    data.from_pydata(vs,[],fs)
    data.materials.append(m)
    for p in data.polygons:p.use_smooth=True
    data.update()
    return data
def detail(name,me):
    o=first(spawn(drips,name,me))
    o.parent=cap
    return o
def roof(r,phi):
    t=r*cos((phi+pi/8)%(pi/4)-pi/8)/cos(pi/8)
    profile=[(.058,.273),(.092,.24),(.164,.19),(.233,.159),(.242,.14)]
    for (a,y0),(b1,y1) in zip(profile,profile[1:]):
        if a<=t<=b1:return y0+(y1-y0)*(t-a)/(b1-a)
    return None
filaments=[];tips=[]
sprout=random.Random(1412)
vs=[];fs=[]
for a in range(55):
    phi=rng.uniform(.91,3.75)
    r=rng.uniform(.101,.22)
    for i in range(rng.randint(9,21)):
        t=phi+rng.gauss(0,.087)
        u=r+rng.gauss(0,.009)
        y=roof(u,t)
        if not y:continue
        size=rng.uniform(.0021,.008)
        height=size*rng.uniform(.30,.76)
        cx,cz=u*cos(t),u*sin(t)
        bead(vs,fs,(cx,y-.0006,cz),(size*1.44,height,size),7,4,.19)
        for j in range(int(660000*size*size)+5):
            a=sprout.uniform(0,2*pi)
            rr=sqrt(sprout.random())
            x=cx+size*1.45*rr*cos(a)
            z=cz+size*rr*sin(a)
            y0=y-.00067+height*sqrt(1-rr**2)
            length=sprout.uniform(.00044,.0026)
            w=sprout.uniform(.00014,.00046)
            center=len(filaments)
            filaments.extend([(x-w,y0-.0007,z),(x+w,y0-.0007,z),(x,y0-.0007,z+w),
                               (x+length*.34*cos(a),y0+length,z+length*.43*sin(a))])
            tips.extend([(center,center+1,center+3),(center+1,center+2,center+3),(center+2,center,center+3)])
moss=mats['Moss over granite'].copy()
moss.name='Moss | wet cushions'
ramp=get(moss,'VALTORGB').color_ramp
for e,col in zip(ramp.elements,[(.009,.018,.003,1),(.022,.049,.004,1),(.077,.135,.019,1),(.182,.233,.052,1)]):e.color=col
bs=get(moss,'BSDF_PRINCIPLED')
bs.inputs['Coat Weight'].default_value=.042
bs.inputs['Sheen Weight'].default_value=.41
get(moss,'BUMP').inputs['Distance'].default_value=.004
get(moss,'TEX_NOISE').inputs['Scale'].default_value=167
detail('Cushions | broken roof line',mesh('Moss | patches',vs,fs,moss))
sprigs=moss.copy()
sprigs.name='Moss | fine shoots'
get(sprigs,'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=.39
detail('Moss | fine shoots',mesh('Moss | filaments',filaments,tips,sprigs))
stats['moss_shoots']=len(filaments)//4
rain=material('Rain | sky and ember')
bs=node(rain,'BsdfPrincipled',210,0)
bs.inputs['Base Color'].default_value=(.055,.104,.131,1)
bs.inputs['IOR'].default_value=1.333
bs.inputs['Roughness'].default_value=.067
bs.inputs['Transmission Weight'].default_value=.32
bs.inputs['Coat Weight'].default_value=.55
bs.inputs['Coat Roughness'].default_value=.045
normal=node(rain,'NewGeometry',-780,-315).outputs['Normal']
glint=node(rain,'VectorMath',-586,-319,normal,(-.45,.69,.565),op='DOT_PRODUCT').outputs['Value']
wire(rain,mapr(rain,glint,-346,-329,.8,.978,.028,2.02),bs.inputs['Emission Strength'])
bs.inputs['Emission Color'].default_value=(.51,.76,1,1)
node(rain,'OutputMaterial',568,0,bs.outputs[0])
vs=[];fs=[]
for i in range(157):
    t=rng.uniform(.98,3.45)
    r=rng.uniform(.083,.221)
    y=roof(r,t)
    if not y:continue
    a=rng.uniform(.00078,.00255)
    bead(vs,fs,(r*cos(t),y+.00055,r*sin(t)),(a,.79*a,a))
detail('Water beads | upper cap',mesh('Water | meniscus',vs,fs,rain))
vs=[];fs=[]
bead(vs,fs,(0,0,0),(1,1,1),10,7)
drop=mesh('Rain | pendant',vs,fs,rain)
for j,t0 in enumerate((21,45,67,81,115,148,155,174,194,213)):
    phi=rng.uniform(1.67,3.14)
    r=.239*cos(pi/8)/cos((phi+pi/8)%(pi/4)-pi/8)
    x,z=r*cos(phi),r*sin(phi)
    o=detail('Eave | drip %02d'%j,drop)
    rad=rng.uniform(.0019,.00325)
    for dt in [-24,-12,-3,0,*range(1,12),13]:
        t=max(0,dt)/30
        a=fade(dt,-24,-2)*fade(dt,13,11)
        y=.128-rad*a*1.3-4.905*t*t/.72
        key(o,'location',t0+dt,(x-.039*t,y,z+.012*t))
        key(o,'scale',t0+dt,(rad*a,rad*a*(1+.83*G(dt,0,2)+.42*t),rad*a))
    for fc in curves(o):
        for pt in fc.keyframe_points:
            if pt.co[0]>=t0:pt.interpolation='LINEAR'
print('LANTERN',len(drips.objects),flush=True)
# Plate UV is never reprojected from the moving camera. A single flow field crosses grid boundaries.
for tag in ['A1','A2']:
    src=next(im for im in b.data.images if Path(im.filepath).name==tag+'.png')
    baked=b.data.images.load(str(root/'04_blender/assets/shot01/atlas_v05'/(tag+'_wet.png')))
    assert tuple(baked.size)==(3344,1882)
    src.user_remap(baked)
    b.data.images.remove(src)
# Separate near post so its vertical specular streaks stay fixed.
post=objs['Vermilion | near post']
post.data.materials[0]=post.data.materials[0].copy()
post.data.materials[0].name='Gate | lacquer'
for kind,name in enumerate(['Path | return light','Creek | return light','Moonlight | A2 projection']):
    m=mats[name]
    is_water=kind!=0
    tex=get(m,'TEX_IMAGE')
    st=node(m,'TexCoord',-3150,-200).outputs['UV']
    uv=node(m,'SeparateXYZ',-2880,330,st).outputs
    def mask(a,lo,hi,y):return mapr(m,a,-2640,y,lo,hi,0,1)
    def times(a,b,x,y):return math(m,'MULTIPLY',a,b,x,y)
    if kind==0:
        gate=times(mask(uv[1],.53,.29,620),mask(uv[0],.132,.19,335),-2410,588)
        gate=times(gate,mask(uv[0],.93,.73,30),-2190,504)
    elif kind==1:
        gate=times(mask(uv[1],.51,.42,620),mask(uv[1],.12,.175,336),-2410,585)
        gate=times(gate,mask(uv[0],.894,.935,25),-2190,504)
    else:
        rail=math(m,'ADD',uv[1],times(uv[0],.58,-2900,978),-2690,982)
        gate=times(mask(uv[0],.842,.912,570),mask(uv[1],.672,.587,270),-2420,520)
        gate=times(gate,mask(rail,.91,.974,810),-2190,504)
    def flow(y,stretch,rate):
        flat=vec(m,'MULTIPLY',st,stretch,-2830,y)
        adv=node(m,'VectorMath',-2590,y,flat,(0,0,0),op='ADD',label='Downstream | UV per second')
        for f in [1,294]:key(adv.inputs[1],'default_value',f,tuple(k*f/30 for k in rate))
        for fc in curves(m.node_tree):
            if adv.name in fc.data_path:
                for pt in fc.keyframe_points:pt.interpolation='LINEAR'
        return noise(m,adv.outputs[0],-2350,y,1,2)
    bands=flow(-310,(51,183,1),(-.9,5,.34) if is_water else (.43,.75,.29))
    ripple=flow(-820,(122,312,1),(2.8,9.7,.5) if is_water else (.73,-.99,.21))
    if is_water:
        ox=times(gate,mapr(m,bands,-2060,-300,.28,.72,-.00175,.00175),-1850,-331)
        oy=times(gate,mapr(m,ripple,-2060,-755,.28,.72,-.00295,.00295),-1850,-755)
        warp=node(m,'CombineXYZ',-1620,-380,ox,oy).outputs[0]
        wire(m,vec(m,'ADD',st,warp,-1350,-310),tex.inputs[0])
    # Only the cold wet returns shimmer. The joints, banks and moss remain anchored.
    lum=node(m,'RGBToBW',-776,-622,tex.outputs[0]).outputs[0]
    sheen=times(gate,mapr(m,lum,-545,-638,.009,.084,0,1),-314,-581)
    crest=math(m,'ADD',bands,times(ripple,.49,-1420,-815),-1155,-807)
    variation=mapr(m,crest,-779,-921,.55,.994,-.40 if is_water else -.19,1.72 if is_water else .67)
    power=math(m,'ADD',times(sheen,variation,-100,-696),1,110,-696)
    em=get(m,'EMISSION')
    base_color=em.inputs[0].links[0].from_socket
    wire(m,mult(m,base_color,power,355,-425),em.inputs[0])
    em.location=(624,342)
    get(m,'OUTPUT_MATERIAL').location=(1140,260)
    add=next((n for n in m.node_tree.nodes if n.type=='ADD_SHADER'),None)
    if add:add.location=(893,265)
# A second glancing reflection of the amber practical breaks up over the closest wet stones.
m=mats['Path | return light']
coords=node(m,'TexCoord',-1428,1360).outputs['UV']
src=vec(m,'SUBTRACT',coords,(.725,.016,0),-1170,1312)
src=vec(m,'MULTIPLY',src,(6,2.9,1),-893,1318)
dist=node(m,'VectorMath',-658,1314,src,op='LENGTH').outputs['Value']
glow=mapr(m,dist,-409,1253,.02,1,1,0)
grey=node(m,'RGBToBW',-695,812,get(m,'TEX_IMAGE').outputs[0]).outputs[0]
strength=times(glow,mapr(m,grey,-424,865,.012,.135,0,1),-183,1210)
tint=mult(m,(1,.381,.083),strength,78,1125)
light=node(m,'Emission',351,1138,tint)
follow(light.inputs[1],.0029)
add=get(m,'ADD_SHADER')
wire(m,node(m,'AddShader',902,848,light.outputs[0],add.outputs[0]).outputs[0],get(m,'OUTPUT_MATERIAL').inputs[0])
get(m,'OUTPUT_MATERIAL').location=(1240,694)
# Make the blade veins catch the sky, darken edge-on views and desaturate the reverse.
solo=objs['Momiji | falling through the cut']
leaves=sorted((o for o in s.objects if o.name.startswith('Acer | ')),key=lambda o:o.name)
assert len(leaves)==118
for me in sorted(set(o.data for o in leaves+[solo]),key=lambda me:me.name):
    hero=me==solo.data
    m=me.materials[0]
    tex=get(m,'TEX_IMAGE')
    em=get(m,'EMISSION')
    diff=get(m,'BSDF_DIFFUSE')
    tint=em.inputs[0].links[0].from_socket
    g=node(m,'NewGeometry',-974,1077)
    facing=node(m,'LayerWeight',-958,718)
    # Layer Weight Facing goes to 1 at grazing angles.
    oblique=mapr(m,facing.outputs['Facing'],-716,727,0,1,1,.76 if hero else .44)
    back=node(m,'MixRGB',-685,1115,g.outputs['Backfacing'],tint,(.58,1.22,.73,1))
    back.blend_type='MULTIPLY'
    inst=node(m,'ObjectInfo',-993,1520)
    var=mapr(m,inst.outputs['Random'],-707,1516,0,1,.74,1.06) if not hero else 1
    strength=math(m,'MULTIPLY',oblique,var,-435,873)
    final=mult(m,back.outputs[0],strength,-214,997)
    wire(m,final,em.inputs[0])
    wire(m,back.outputs[0],diff.inputs[0])
    vein=node(m,'RGBToBW',-660,-504,tex.outputs[0]).outputs[0]
    bump=node(m,'Bump',-409,-501)
    bump.inputs['Strength'].default_value=.24
    bump.inputs['Distance'].default_value=.00042
    wire(m,vein,bump.inputs['Height'])
    wire(m,bump.outputs[0],diff.inputs['Normal'])
    wire(m,bump.outputs[0],facing.inputs['Normal'])
    mix=next(n for n in m.node_tree.nodes if n.type=='MIX_SHADER' and not n.inputs[0].is_linked)
    mix.inputs[0].default_value=.05 if hero else .17
    # Flexible leaf margins, near-rigid central vein. All variants have different camber.
    ds=[]
    phase=rng.uniform(0,6.28)
    for v in me.vertices:
        x,y,z=v.co
        a=abs(x)**1.5
        v.co.z+=a*.046*sin(21*y+phase)+.042*x*y
        ds.append((v.index,(0,.024*a*sin(6*y),a*(.08+.06*sin(y*9+phase)))))
    sh=shape(solo if hero else next(o for o in leaves if o.data==me),'Wind | blade flex',ds,
        lambda f:(.56*sin(.30*f+phase)+.33*sin(.46*f+phase))*(1-fade(f,222,233) if hero else 1))
    for f in range(245,299,3):key(sh,'value',f,0 if hero else .51*sin(.30*f+phase))
    if hero:
        # Only the margins flex. Keep the exact macro contact zone of the approved mesh.
        for v in me.vertices:
            x,y,z=v.co
            if abs(x)<.245 and abs(y)<.245:
                v.co.z=-.49*(.22*abs(x)+.14*y*y+.24*x*y+.016*sin(10*y)*sin(7*x))
                me.shape_keys.key_blocks[0].data[v.index].co=v.co
def ray(u,v,d):return Vector(((u-.5)*d*K,(.5-v)*d*K*9/16,-d))
def uvdepth(p):return p.x/(-p.z*K)+.5,.5-p.y/(-p.z*K*9/16),-p.z
def read(o):
    fc=curves(o)
    return [[next(c for c in fc if c.data_path==path and c.array_index==j) for j in range(3)] for path in ['location','rotation_euler']]
def at(ch,f):return Vector(c.evaluate(f) for c in ch)
def write_path(o,values):
    o.animation_data_clear()
    for f,p,r in values:
        key(o,'location',f,p)
        key(o,'rotation_euler',f,r)
    for fc in curves(o):
        for pt in fc.keyframe_points:pt.interpolation='LINEAR'
# Measured entry and exit lanes remain fixed. Different modes model gliding, flutter and tumbling.
modes=[0,0,0]
for i,o in enumerate(leaves):
    loc,rot=read(o)
    lo,hi=map(int,loc[0].range())
    start=lo+3
    duration=hi-start-3
    stop=start+duration
    mode=rng.choices([0,1,2],[.40,.41,.19])[0]
    modes[mode]+=1
    phase=rng.uniform(0,2*pi)
    sign=rng.choice([-1,1])
    cycles=rng.uniform(.95,1.63) if mode==0 else rng.uniform(1.72,2.62)
    slip=rng.uniform(.019,.044) if mode==0 else rng.uniform(.009,.026)
    pitch=rng.uniform(-.42,.38)
    speed=rng.uniform(.84,1.4)
    scale=rng.uniform(.81,1.07)
    o.scale.x*=scale
    o.scale.y*=scale*rng.uniform(.90,1.08)
    o.scale.z*=scale
    o['flight']=['Glide','Flutter','Tumble'][mode]
    path=[]
    for f in range(lo,hi+1):
        t=(f-start)/duration
        env=sin(pi*max(0,min(1,t)))
        th=phase+2*pi*t*cycles+.28*sin(.116*f+phase)
        # Integrate changes of descent speed as a bounded lift offset with zero displacement at endpoints.
        lift=(.024+.009*mode)*sin(1.64*th+.6)+.043*sin(2*pi*t+phase)
        lift+=.028*breeze(f-4)-.018*cos(.117*f+phase)
        t1=t-env*lift
        u,v,d=uvdepth(at(loc,start+duration*t1))
        u+=env*(slip*cos(th)-.033*breeze(f-6)+.008*sin(2.1*th))
        v=.48*v+.52*(-.152+1.35*t1)+.008*env*sin(th+1.2)
        d*=1+env*(.043*cos(th+.8)-.016*breeze(f))
        # Keep a corridor around both projected eyes; this is smooth across adjacent frames.
        if 55<=i<108:
            left=uvdepth(at(loc,start+.33*duration))[0]<.546
            gate=fade(v,.10,.234)*fade(v,.576,.411)
            u+=gate*((min(u,.433) if left else max(u,.688))-u)
        # Tangent-aligned bank lags lateral velocity and the midrib turns more slowly than the tips.
        z0=at(rot,start).z
        rz=z0+sign*speed*(1.9+1.04*mode)*t+.57*cos(th-.4)+.21*flutter(f)
        rx=pitch+.59*sin(th-.53)+.14*sin(2.04*th)+.14*breeze(f-4)
        ry=.19+.93*cos(th+.12)+.25*sin(1.55*th)
        if mode==2:ry=phase+sign*(2*pi*speed*t+.85*sin(th))+.21*sin(.2*f)
        if mode==1:rx+=.4*sin(1.92*th+.4)
        path.append((f,ray(u,v,d),(rx,ry,rz)))
    write_path(o,path)
stats['flight_modes']=dict(zip(['glide','flutter','tumble'],modes))
loc,rot=read(solo)
path=[]
for f in range(1,295):
    p=at(loc,f)
    r=at(rot,f)
    w=fade(f,189,201)*fade(f,233,225)+.49*fade(f,247,254)*fade(f,269,260)
    r+=Vector((.18*sin(.53*f),.156*sin(.38*f-.6),.09*sin(.29*f)))*w
    p+=Vector((.005*sin(.38*f),.0065*sin(.43*f+.1),.006*cos(.36*f)))*w
    path.append((f,p,r))
write_path(solo,path)
s.frame_set(1)
b.context.view_layer.update()
b.ops.outliner.orphans_purge(do_recursive=True)
s['shot01_notes']='See docs/shot01-detail.md | 1-240 portrait | 241-294 bridge | no second portrait'
s.render.resolution_x,s.render.resolution_y=1920,1080
s.render.resolution_percentage=100
s.cycles.samples=64
s.cycles.transparent_max_bounces=16
b.ops.file.pack_all()
stats['textures']={i.name:list(i.size) for i in b.data.images if i.packed_file}
assert not any('shot02' in i.filepath for i in b.data.images)
assert len(stats['textures'])==6
stats['objects']=len(s.objects)
stats['lamp_W']={}
for f in [1,43,89,127,168,176,205,240]:
    s.frame_set(f)
    stats['lamp_W'][f]=round(lamp.data.energy,4)
s.frame_set(1)
(out/'scene.json').write_text(json.dumps(stats,indent=2))
target=root/'04_blender/scenes/shot01_detail_v05.blend'
b.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
print('SAVED',target,stats['textures'],stats['flight_modes'])
