"""Original geometry, lighting and material nodes for the candle, bronze, lacquer, and paper screen."""
import bpy as b
from mathutils import Vector
from math import pi,exp,sqrt,sin,cos,hypot
from dojo_flame_lib import n,calc,curve
def mix(m,op,a,b,x,y):
    return n(m,'VectorMath',x,y,a,b,op=op).outputs[0]
def noise(m,x,y,v,scale,detail=3):
    a=n(m,'TexNoise',x,y,v)
    a.inputs['Scale'].default_value=scale
    a.inputs['Detail'].default_value=detail
    a.inputs['Roughness'].default_value=.62
    return a.outputs[0]
def glaze(name,col,met,rough,glow,bump=.000032,fibre=False):
    m=mat(name)
    p=n(m,'BsdfPrincipled',142,210)
    tex=n(m,'TexCoord',-1370,200).outputs['Object']
    co=mix(m,'MULTIPLY',tex,(.24,3.5,1.4) if fibre else (1,1,1),-1140,200)
    tex=noise(m,-910,230,co,334)
    v=n(m,'MapRange',-652,251,tex,.24,.75,.52,1.32).outputs[0]
    c=mix(m,'MULTIPLY',v,(*col,),-402,250)
    m.node_tree.links.new(c,p.inputs['Base Color'])
    m.node_tree.links.new(c,p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value=glow
    p.inputs['Metallic'].default_value=met
    p.inputs['Roughness'].default_value=rough
    if fibre:
        p.inputs['Coat Weight'].default_value=.39
        p.inputs['Coat Roughness'].default_value=.21
    w=n(m,'Bump',-284,-136)
    w.inputs['Strength'].default_value=.33
    w.inputs['Distance'].default_value=bump
    m.node_tree.links.new(tex,w.inputs['Height'])
    m.node_tree.links.new(w.outputs[0],p.inputs['Normal'])
    return surf(m,p.outputs[0])
def flutter(f):
    return 1+.035*sin(.39*f)+.027*cos(.55*f+.4)+.022*sin(.134*f+3.7)-.18*exp(-((f-440)/4)**2)+.09*exp(-((f-447)/3.7)**2)
def screen_mat():
    m=mat('Washi | illuminated silver camellia')
    image=b.data.images.load(str(assets/'paper.png'))
    image.pack()
    uv=n(m,'TexCoord',-1710,324).outputs['UV']
    tex=n(m,'TexImage',-1440,520,uv)
    tex.image=image
    tex.extension='EXTEND'
    spot=n(m,'VectorMath',-1450,-17,uv,(.3,.49,0),op='SUBTRACT',label='Light behind the paper')
    for f in range(359,484,3):
        key(spot.inputs[1],'default_value',f,(.465+.011*sin(.37*f)+.088/(1+exp(-.47*(f-471))),.551+.009*sin(.42*f),0))
    st=mix(m,'MULTIPLY',spot.outputs[0],(1.54,1.08,1),-1207,-17)
    r=n(m,'VectorMath',-970,-17,st,op='LENGTH').outputs['Value']
    light=curve(m,r,[(0,(1.65,1.21,.753)),(.164,(1.32,.946,.532)),(.368,(.727,.415,.165)),(.56,(.295,.131,.059)),(.87,(.09,.032,.013))],-701,78)
    ink=calc(m,'MULTIPLY',noise(m,-1229,-328,uv,688),.118,-979,-313)
    grain=calc(m,'ADD',ink,.941,-732,-316)
    ink_col=mix(m,'MULTIPLY',tex.outputs[0],light,-381,420)
    c=mix(m,'MULTIPLY',ink_col,grain,-144,420)
    a=n(m,'Emission',180,240,c,1.)
    # Keep the flame the brightest object until its front post passes in front of the wick.
    for f in range(358,483,2):
        val=.675+.203/(1+exp(-(f-463)*.4))
        key(a.inputs[1],'default_value',f,val*(.53+.47*flutter(f)))
    return surf(m,a.outputs[0])
def wax_mat():
    m=mat('Ivory | wax subsurface glow')
    uv=n(m,'TexCoord',-1340,310).outputs['Object']
    h=n(m,'SeparateXYZ',-1078,324,uv).outputs['Y']
    t=n(m,'MapRange',-864,300,h,.014,.054,0,1).outputs[0]
    dye=curve(m,t,[(0,(.054,.031,.016)),(.54,(.112,.069,.041)),(.81,(.245,.132,.057)),(1,(.82,.35,.087))],-530,220)
    p=n(m,'BsdfPrincipled',100,400)
    p.inputs['Base Color'].default_value=(.776,.54,.296,1)
    p.inputs['Roughness'].default_value=.354
    p.inputs['Coat Weight'].default_value=.15
    m.node_tree.links.new(dye,p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value=.69
    grain=noise(m,-813,-100,uv,1538)
    a=n(m,'Bump',-245,-62)
    a.inputs['Distance'].default_value=.00003
    a.inputs['Strength'].default_value=.16
    m.node_tree.links.new(grain,a.inputs['Height'])
    m.node_tree.links.new(a.outputs[0],p.inputs['Normal'])
    return surf(m,p.outputs[0])
def flame_mat():
    m=mat('Single wick | fading gold')
    uv=n(m,'TexCoord',-1436,256).outputs['UV']
    v=n(m,'SeparateXYZ',-1220,318,uv).outputs[1]
    c=curve(m,v,[(0,(.012,.009,.049)),(.10,(.044,.063,.166)),(.18,(.38,.127,.035)),(.253,(1,.426,.044)),(.395,(1,.794,.298)),(.65,(1,.532,.092)),(.869,(.996,.297,.022)),(1,(.84,.091,.009))],-969,514)
    strength=n(m,'LayerWeight',-1164,-158,.59).outputs['Facing']
    a=calc(m,'SUBTRACT',1.,strength,-889,-132)
    edge=calc(m,'POWER',a,.73,-678,-132)
    gx=n(m,'MapRange',-697,138,v,.079,.48,.12,1).outputs[0]
    fade=n(m,'MapRange',-691,-403,v,.73,1,1,.17).outputs[0]
    k=calc(m,'MULTIPLY',gx,edge,-441,-13)
    q=calc(m,'MULTIPLY',k,fade,-239,-89)
    hot=n(m,'Emission',-164,419,c,5)
    for f in range(358,483,2):key(hot.inputs[1],'default_value',f,3.48*flutter(f))
    tr=n(m,'BsdfTransparent',-136,107)
    a=n(m,'MixShader',198,187,q,tr.outputs[0],hot.outputs[0])
    return surf(m,a.outputs[0])
def tube(name,points,m,r=.0003,weights=None):
    d=b.data.curves.new(name,'CURVE')
    d.dimensions='3D'
    d.bevel_depth=r
    d.bevel_resolution=3
    d.use_fill_caps=True
    sp=d.splines.new('BEZIER')
    sp.bezier_points.add(len(points)-1)
    for k,(p,v) in enumerate(zip(sp.bezier_points,points)):
        p.co=v
        p.handle_left_type=p.handle_right_type='AUTO'
        if weights:p.radius=weights[k]
    d.materials.append(m)
    return obj(name,d)
def flame():
    # Closed, tapered flame with secondary bending above a wick fixed to the candle.
    N,M=32,28
    pts=[];faces=[];uv=[]
    for i in range(M+1):
        v=i/M
        R=.00274*sin(pi*(.001+.998*v))**.63*(1.52-1.58*v+.19*v*v)*(.86+.14*cos(v*6))
        for j in range(N):
            a=2*pi*j/N
            pts.append((R*cos(a)+.00039*sin(4.9*v)*v,.0566+.0206*v,R*sin(a)*.91))
            uv.append((j/N,v))
            if i:
                p=i*N+j;q=i*N+(j+1)%N
                faces.append((p-N,p,q,q-N))
    o=mesh('Fire | one candle',pts,faces,flame_mat(),True,uv)
    o.location=X,Y,Z
    o.visible_shadow=False
    o.shape_key_add(name='One wick')
    for k in range(3):
        sk=o.shape_key_add(name=['Tip | through draught','Edge | roll','Height | draw'][k])
        sk.slider_min=-1;sk.slider_max=1.2
        for i,p in enumerate(sk.data):
            v=uv[i][1]
            if k==0:p.co+=Vector((-.0082*v**1.91, -.003*v**2, .0015*v**1.8))
            if k==1:p.co+=Vector((.0025*v*sin(7.4*v+.87),0,.002*sin(v*4.1)*v))
            if k==2:p.co+=Vector((-.095*p.co.x*v,.004*v**1.33,-.12*p.co.z*v))
        for f in range(358,483,2):
            wind=exp(-((f-440)/4.4)**2)
            t=[.108*sin(.302*f)+.085*sin(.563*f)+.825*wind-.19*exp(-((f-448)/4.6)**2),
               .35*sin(.537*f)+.23*cos(.237*f)+.37*wind,
               .246*cos(.459*f)+.18*sin(.629*f)+.156*sin(.174*f)-.482*wind][k]
            key(sk,'value',f,t)
def footed_cup(brass,bronze):
    def lathe(name,profile,m):return turn(name,(X,Y,Z),profile,m,96)
    lathe('Cup | flared foot',[(0,.0003),(.013,.0003),(.014,.001),(.0135,.0018),(.011,.0023),(.007,.003),(.006,.005),(.008,.0055),(.014,.007),(.019,.0095),(.021,.0126),(.021,.0142),(.020,.0145),(.019,.0127),(.017,.0111),(.013,.0104),(0,.0101)],bronze)
    for h,r in [(.0017,.01345),(.0043,.0065),(.0141,.02075),(.00985,.01909)]:
        lathe('Filigree | rolled lip',[(r+.00044*cos(j*pi/6),h+.00044*sin(j*pi/6)) for j in range(13)],brass)
    for j in range(40):
        a=j*2*pi/40
        coords=[]
        for k in range(9):
            t=k*pi/8
            u=a+(t/pi-.5)*.142
            h=.01122+.00145*sin(t)
            r=.0202+.00087*sin(t)
            coords.append((X+r*cos(u),Y+h,Z+r*sin(u)))
        tube('Cup | chased scales',coords,brass,.000126)
    lathe('Cup | raised collar',[(0,.0101),(.0083,.0101),(.0079,.01465),(.007,.015),(0,.0142)],brass)

def candle(brass,bronze):
    footed_cup(brass,bronze)
    wax=wax_mat()
    def ragged(a,x,h,z,k):
        lip=max(0,(h-.045)/.009)
        factor=1+.011*sin(a*5+.5)+.005*sin(a*13)+.004*sin(a*18+110*h)
        return x*factor,h+(.00067*cos(a*3.1)+.00043*sin(7*a))*lip,z*factor
    turn('Ivory | guttered top',(X,Y,Z),[(0,.014),(.00696,.014),(.00697,.023),(.00682,.031),(.00684,.042),(.00712,.049),(.00739,.0524),(.0071,.0538),(.0063,.05435),(.00563,.054),(.005,.0532),(.0048,.0522),(.004,.052),(0,.05215)],wax,128,ragged)
    pool=glaze('Ivory | liquid centre',(.423,.237,.075),.1,.141,.73)
    turn('Wax | melted pool',(X,Y,Z),[(0,.052),(.00478,.052),(.0048,.05236),(.004,.05228),(0,.05228)],pool)
    for i,(a,d,w) in enumerate([(1.892,.0193,.001025),(1.65,.0094,.00059),(.897,.0118,.000962),(2.774,.022,.00115),(2.608,.0044,.00068),(.264,.0166,.00061),(3.731,.008,.00066)]):
        def drip(a0,x,h,z,k):
            v=max(0,(h-.053+d)/d)
            u=a+.027*sin(v*5+i)+.022*sin(v*2-i)
            rr=.00689+.00031*v**3
            return x+rr*cos(u),h,z+rr*sin(u)
        turn('Ivory | cooled drop',(X,Y,Z),[(w*r,.053-d*t) for r,t in [(0,1.03),(.65,1.019),(1.,.978),(1.,.921),(.67,.83),(.54,.629),(.77,.31),(1.05,.17),(1.3,.074),(.75,.03),(0,.012)]],wax,24,drip)
    char=em('Wick | carbon',(.017,.004,.002))
    ember=em('Wick | ember',(1.35,.093,.006))
    tube('Wick | charred linen',[(X,Y+.05213,Z),(X+.00018,Y+.054,Z),(X+.00054,Y+.0565,Z),(X+.0013,Y+.0587,Z+.0001)],char,.00051,[1,1.1,1.,.77])
    tube('Wick | pinpoint',[(X+.00102,Y+.0584,Z+.0001),(X+.00139,Y+.05886,Z+.00057)],ember,.00039)
    flame()
def housing(wood,brass,bronze):
    # Raised lid and plinth with deliberately asymmetric open front. Front jamb is also the screen stile.
    slab('Urushi | shelf',rim,Y-.012,Y,wood,.00087)
    slab('Urushi | eaves',rim,TOP,TOP+.008,wood,.00067)
    for j,q in enumerate(rim):
        end=rim[(j+1)%len(rim)]
        for h,w in [(Y-.0012,.00083),(Y-.0103,.00042),(TOP+.002,.00067)]:
            beam('Urushi | gold inlay',q,end,h,w,w,brass,.00012)
        beam('Rim | brass edge',q,end,Y+.00015,.00043,.00122,bronze,.0001)
    for j,(x,z) in enumerate([C,D,E,(.263,-.044)]):
        rot=-.266 if j<2 else 0
        box('Urushi | upright',(x,(Y+TOP)*.5,z),(.008,TOP-Y,.008),wood,.00057,rot)
        for u in (-.0026,.0026):
            box('Upright | narrow lacquer gilt',(x+u*cos(rot)+.004*sin(rot),(Y+TOP)*.5,z+.004*cos(rot)-u*sin(rot)),(.00019,TOP-Y,.00015),brass,.000055,rot)
        for h in (Y+.008,TOP-.008):
            box('Upright | old brass shoe',(x,h,z),(.00864,.016,.00864),bronze,.00047,rot)
            for t in (-.0066,.0066):box('Shoe | chased band',(x,h+t,z),(.0088,.00062,.0088),brass,.00016,rot)
            for t in (-.004,.0035):box('Shoe | stud',(x+.0043*sin(rot),h+t,z+.0043*cos(rot)),(.00169,.00169,.0009),brass,.000433,rot)
    for x,z in [A,B]:
        box('Rim | corner clasp',(x,Y-.0059,z),(.0054,.0125,.0053),bronze,.00068)
    for h in (Y+.002,TOP-.002):beam('Paper | dark binding',C,D,h,.0045,.006,wood,.00048)
    turn('Urushi | standing pedestal',(.224,Y,.042),[(0,-.6205),(.073,-.6205),(.076,-.61),(.064,-.607),(.029,-.595),(.020,-.57),(.018,-.10),(.021,-.05),(.018,-.039),(.028,-.035),(.029,-.03),(.024,-.019),(.039,-.015),(.049,-.012),(0,-.012)],wood,64)
    for y,r in [(-.019,.025),(-.029,.029),(-.035,.027),(-.05,.021)]:
        turn('Urushi | foot band',(.224,Y,.042),[(r+.00051*cos(i*pi/6),y+.00051*sin(i*pi/6)) for i in range(13)],brass)
    # Six-sided brass medallion and five camellia petals on the face of the tray.
    u=Vector((A[0]-C[0],0,A[1]-C[1])).normalized()
    front=Vector((u.z,0,-u.x))
    center=Vector(((A[0]+C[0])*.5,Y-.00585,(A[1]+C[1])*.5))+front*.00031
    def pt(a,r):return center+u*r*cos(a)+Vector((0,r*sin(a),0))
    for i in range(6):
        a=pi/2+pi*i/3
        tube('Insignia | hexagon',[pt(a,.00383),pt(a+pi/3,.00383)],brass,.000193)
    for i in range(5):
        a=pi/2+i*2*pi/5
        ring=[pt(a+.46*sin(k*pi/8),.00163+.00114*cos(k*pi/8)) for k in range(16)]
        mesh('Insignia | camellia',ring,[tuple(range(16))],brass)
def lighting():
    bounce=b.data.objects['Threshold | face bounce']
    # Re-use the existing soft light for a subtle response on the portrait.
    for f,w in [(386,2.49),(402,3.),(410,4.3),(418,6.2),(424,7.2),(432,9.7),(439,10.1),(445,11.),(451,12.6),(456,12.4),(460,10.1),(465,7.),(475,2.),(480,1.)]:
        key(bounce.data,'energy',f,w*(.64+.36*flutter(f)))
    def point(name,loc,col,power,r):
        d=b.data.lights.new(name,'POINT')
        o=obj(name,d)
        o.location=loc
        d.color=col
        d.shadow_soft_size=r
        for f in range(358,483,2):key(d,'energy',f,power*flutter(f)*min(1,max(0,(f-358)/18)))
        return o
    candlelight=point('Light | one wick',(X,Y+.064,Z),(1,.398,.105),.017,.0052)
    for f in range(358,483,2):
        g=exp(-((f-440)/4.4)**2)
        key(candlelight,'location',f,(X-.0042*g+.00077*sin(f*.26),Y+.064+.0013*sin(f*.41),Z))
    point('Light | screen bounce',(.217,.079,.051),(1.,.56,.291),.087,.028)
    point('Light | moon on bronze',(.09,.141,-.053),(.234,.331,.863),.104,.036)
    def ribbon(name,where,color,w,sz):
        d=b.data.lights.new(name,'AREA')
        a=obj(name,d)
        a.location=where
        a.rotation_euler=(Vector((X,Y+.03,Z))-a.location).to_track_quat('-Z','Y').to_euler()
        d.shape='RECTANGLE'
        d.size=sz
        d.size_y=.081
        d.color=color
        for f,p in [(358,0),(385,w),(436,w),(442,.89*w),(450,w),(480,.95*w)]:key(d,'energy',f,p)
    ribbon('Reflection | silver window',(.115,.072,.016),(.59,.692,1),.023,.009)
    ribbon('Reflection | candle edge',(.233,.052,.003),(1,.641,.373),.019,.011)
def petal():
    # A nearby petal follows a cross-draught, passing the wick before floating down.
    o=obj('Petal | at the opening',b.data.objects['Petal | 00'].data,air)
    for f,h in [(399,True),(400,False),(458,False),(459,True)]:
        key(o,'hide_render',f,h)
        key(o,'hide_viewport',f,h)
    o.scale=(.0113,)*3
    for f,x,y,z in [(400,.26,.209,-.056),(413,.227,.151,-.056),(424,.203,.126,-.042),(433,.169,.108,-.015),(439,.154,.084,.001),(446,.147,.043,.025),(452,.131,.005,.052),(458,.104,-.031,.059)]:
        key(o,'location',f,(x,y,z))
    for f in range(397,463,3):
        key(o,'rotation_euler',f,(.4+.71*sin(.29*f),1.75*cos(.112*f),f*.19))
def detail(env):
    globals().update({k:env[k] for k in ('mat','surf','em','box','mesh','slab','obj','beam','turn','key','cam','lamp','air','X','Y','Z','A','B','C','D','E','TOP','rim','assets')})
    wood=glaze('Lacquer | blue-black urushi',(.035,.014,.011),.39,.271,.122,.000036,True)
    brass=glaze('Metal | gold inlay',(.746,.387,.096),.84,.233,.096)
    bronze=glaze('Metal | patinated bronze',(.315,.146,.051),.795,.236,.069,.000066)
    housing(wood,brass,bronze)
    candle(brass,bronze)
    lighting()
    petal()
    return screen_mat()
