"""Blender 5.3. Pure emission/absorption in two actual JangaFX EmberGen grids (CC0)."""
import bpy as b
from math import pi
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assets=root/'04_blender/assets/shot02_fire'
dest=root/'05_render/preview/shot02_fire'
dest.mkdir(exist_ok=True,parents=True)
def file(kind,index):
    return assets/('Fire_01/embergen_fire_a_%d.vdb'%index if kind=='Simple' else 'camp/smallCampfire_%04d.vdb'%index)
def n(m,t,x,y,*args,op=None,label=''):
    a=m.node_tree.nodes.new('ShaderNode'+t)
    a.location=x,y
    if op:a.operation=op
    if label:a.label=label
    for i,v in enumerate(args):
        if v is None:continue
        if isinstance(v,b.types.NodeSocket):m.node_tree.links.new(v,a.inputs[i])
        else:a.inputs[i].default_value=v
    return a
def calc(m,fn,a,c,x,y,label=''):
    return n(m,'Math',x,y,a,c,op=fn,label=label).outputs[0]
def attr(m,field,x,y):
    a=n(m,'Attribute',x,y)
    a.attribute_name=field
    return a.outputs['Fac']
def curve(m,t,points,x,y):
    r=n(m,'ValToRGB',x,y,t)
    ramp=r.color_ramp
    ramp.elements[0].position=points[0][0]
    ramp.elements[0].color=(*points[0][1],1)
    ramp.elements[1].position=points[-1][0]
    ramp.elements[1].color=(*points[-1][1],1)
    for p,c in points[1:-1]:ramp.elements.new(p).color=(*c,1)
    return r.outputs[0]
def near_turbulence(m,t):
    # In object space the unrotated VDB rises along +Z. Fine variation only inside the flame field.
    co=n(m,'TexCoord',-2310,-405).outputs['Object']
    wind=n(m,'VectorMath',-2080,-400,co,(0,0,0),op='ADD',label='Updraft in grid space')
    for f,v in [(418,0),(445,-25.5),(463,-46.5),(480,-64.)]:
        wind.inputs[1].default_value=(.105*v,0,v)
        wind.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    shape=n(m,'VectorMath',-1860,-400,wind.outputs[0],(.136,.092,.073),op='MULTIPLY')
    wisps=n(m,'TexNoise',-1640,-400,shape.outputs[0],label='Small wrinkles')
    wisps.inputs['Scale'].default_value=1.
    wisps.inputs['Roughness'].default_value=.56
    wisps.inputs['Detail'].default_value=2.7
    wisps.inputs['Distortion'].default_value=.32
    g=n(m,'MapRange',-1385,-400,wisps.outputs[0],.29,.73,.47,1.49)
    z=calc(m,'MULTIPLY',t,g.outputs[0],-1010,275)
    return n(m,'MapRange',-768,275,z,.078,1.06,0.,1.,label='Keep clear gaps').outputs[0]
def volume_material(name,kind,power,opacity,near=False):
    m=b.data.materials.new(name)
    m.node_tree.nodes.clear()
    m.cycles.emission_sampling='NONE'
    raw=attr(m,'flames',-1030,320)
    t=n(m,'MapRange',-792,300,raw,.006,.47 if kind=='Camp' else .403,0,1,label='Fuel burn | normalise').outputs[0]
    if near:
        for a in m.node_tree.nodes:a.location.x-=725
        t=near_turbulence(m,t)
    shade=curve(m,t,[(0,(.39,.024,.002)),(.17,(.88,.048,.002)),(.38,(1,.137,.009)),(.61,(1,.324,.036)),(.86,(1,.673,.171)),(1,(1,.856,.525))],-478,445)
    bright=calc(m,'POWER',t,2.26 if near else 1.54,-491,98)
    intensity=calc(m,'MULTIPLY',bright,power,-226,134,'Radiance')
    em=n(m,'Emission',47,271,shade,intensity)
    absorb=calc(m,'MULTIPLY',t,opacity,-192,-133,'Optical thickness')
    extinction=n(m,'VolumeAbsorption',40,-39,(.008,.008,.008,1),absorb)
    a=n(m,'AddShader',331,150,em.outputs[0],extinction.outputs[0])
    n(m,'OutputMaterial',583,167,None,a.outputs[0])
    return m
def add_volume(collection,kind,name,mat,base_location,scales,angle=0,index=35,sequence=False):
    d=b.data.volumes.new(name)
    d.filepath=str(file(kind,index))
    if sequence:
        d.is_sequence=True
        d.frame_duration=200 if kind=='Camp' else 101
        d.frame_start=241
        d.sequence_mode='CLIP'
    d.materials.append(mat)
    o=b.data.objects.new(name,d)
    collection.objects.link(o)
    o.scale=scales
    o.rotation_euler=( -pi/2,angle,0 )
    pivot=Vector((-3,155,-150) if kind=='Camp' else (0,-2,-126))
    o.location=Vector(base_location)-o.rotation_euler.to_matrix()@(pivot*o.scale)
    o.visible_shadow=False
    o.visible_glossy=False
    o.visible_diffuse=False
    return o
def configure(s,width,height,samples):
    p=b.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX'
    p.refresh_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    assert any(d.use for d in p.devices)
    s.render.engine='CYCLES'
    s.cycles.device='GPU'
    s.cycles.samples=samples
    s.cycles.use_adaptive_sampling=False
    s.cycles.volume_biased=True
    s.cycles.volume_step_rate=.82
    s.cycles.volume_max_steps=512
    s.cycles.use_denoising=False
    s.render.resolution_x=width
    s.render.resolution_y=height
    s.render.resolution_percentage=100
    s.render.use_persistent_data=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
def render(s,folder,f):
    s.frame_set(f)
    s.render.filepath=str(dest/folder/f'f{f:04d}.png')
    b.ops.render.render(write_still=True)
