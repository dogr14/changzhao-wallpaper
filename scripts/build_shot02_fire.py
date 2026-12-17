"""Build a separate shot02 VDB lighting variant from the packed V01 scene."""
from pathlib import Path
import json,sys,math,statistics
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dojo_flame_lib import *
scenes=root/'04_blender/scenes'
b.ops.wm.open_mainfile(filepath=str(scenes/'shot02_dojo_v01.blend'))
s=b.context.scene
assert s.name=='02 | Camellia hall' and b.app.background
s.name='02 | Living fire'
cam=s.camera
s.frame_set(241)
b.context.preferences.filepaths.save_version=0
wall=b.data.collections['06 | Flame crowns']
veil=b.data.collections['10 | Torch at threshold']
for c in (wall,veil):
    for o in list(c.objects):b.data.objects.remove(o,do_unlink=True)
b.data.orphans_purge(do_recursive=True)
configure(s,1920,1080,56)
s.cycles.use_denoising=True
s.cycles.denoiser='OPTIX'
s.render.filepath='//../../05_render/preview/shot02_fire/film_'
raw=json.loads((assets/'fire_surface.json').read_text())
mean=statistics.mean(raw)
def pulse(i):
    z=sum(raw[(i+k)%200]*w for k,w in zip(range(-2,3),[1,2,4,2,1]))/(10*mean)
    return max(.80,min(1.2,1+1.43*(z-1)))
def key(p,path,f,val):
    setattr(p,path,val)
    p.keyframe_insert(data_path=path,frame=f)
def program(o,phase):
    d=o.data
    d.filepath=b.path.relpath(str(file('Camp',0)),start=str(scenes))
    d.frame_offset=-1
    d.frame_start=241-phase
    d.sequence_mode='REPEAT'
    d.display.density=.02
    o.display_type='WIRE'
    o['phase']=phase
def follow(m,vals):
    a=next(a for a in m.node_tree.nodes if a.label=='Radiance')
    for f,val in vals:key(a.inputs[1],'default_value',f,val)
def curve_at(f):
    return .955-.37*math.exp(-((f-354)/18)**2)
for side,name0 in enumerate(('West','East')):
    for i in range(7):
        j=side*7+i
        name=name0+' %02d'%(i+1)
        l=b.data.objects[name+' | flame']
        phase=[6,97,36,151,53,169,125,18,66,142,110,184,88,47][j]
        center=l.location-Vector((0,.113,.012))
        l.data.animation_data_clear()
        for f in range(240,483,2):
            z=curve_at(f)+.075*math.sin(.072*f-.75*i)
            key(l.data,'energy',f,6.7*z*pulse(f-241+phase)*(.73**i))
        m=volume_material(name+' | living embers','Camp',.333,.015)
        follow(m,[(f,.437*(.917**i)*curve_at(f)**.57) for f in [241,307,332,342,354,370,394,480]])
        width=.00224+.00011*math.sin(j*2.45)
        height=.0045+.00035*math.cos(j*1.88)
        o=add_volume(wall,'Camp',name+' | fire',m,center+Vector((0,-.033,0)),(width,width,height),angle=j*2.398,index=0,sequence=True)
        program(o,phase)
# One plume passes between the lens and the portrait. Lens-local coordinates keep the base out of shot.
K=cam.data.sensor_width/cam.data.lens
H=K*9/16
def ray(u,v,d):return Vector(((u-.5)*K*d,(.5-v)*H*d,-d))
def parent(name,data):
    o=b.data.objects.new(name,data)
    veil.objects.link(o)
    o.parent=cam
    o.visible_shadow=o.visible_glossy=o.visible_diffuse=False
    return o
anchor=parent('Hearth | optical path',None)
anchor.empty_display_size=.04
hero=volume_material('Threshold | honey and copper','Camp',.215,.027,near=True)
hero.cycles.volume_interpolation='CUBIC'
hero.cycles.volume_step_rate=1.93
follow(hero,[(406,.318),(434,.365),(450,.384),(460,.316),(470,.318),(480,.336)])
o=add_volume(veil,'Camp','Threshold | rising tongue',hero,(0,0,0),(.0058,.00425,.00653),angle=.47,index=0,sequence=True)
o.parent=anchor
program(o,27)
# Existing light illuminates the portrait. Tie only the reveal to the same phase as the near gas.
bounce=b.data.objects['Threshold | face bounce'].data
for f,w in [(418,4.8),(424,7.1),(432,12.),(439,17.5),(445,21.),(451,26.),(456,32.),(460,37.),(465,28.),(475,36.),(480,27.)]:
    key(bounce,'energy',f,w*(pulse(f-241+27) if f>424 else 1.))
for f,v in [(407,True),(408,False)]:
    key(o,'hide_render',f,v)
    key(o,'hide_viewport',f,v)
for f,x,y,z in [(407,.98,3.08,.71),(420,.91,2.26,.61),(432,.842,1.93,.524),(445,.777,1.755,.435),(455,.635,1.57,.352),(465,.566,1.43,.27),(475,.578,1.46,.205),(480,.581,1.51,.187)]:
    key(anchor,'location',f,ray(x,y,z))
# Background behind the hot gas. Extinguish the view into the hall only at the cut.
m=b.data.materials.new('Threshold | dying view')
m.node_tree.nodes.clear()
tr=n(m,'BsdfTransparent',-300,185)
em=n(m,'Emission',-300,-36,(.263,.013,.002,1),.158)
mix=n(m,'MixShader',0,80,0,tr.outputs[0],em.outputs[0])
for f,t in [(241,0),(455,0),(462,.36),(469,.87),(475,1),(480,1)]:
    key(mix.inputs[0],'default_value',f,t)
n(m,'OutputMaterial',280,80,mix.outputs[0])
back=b.data.meshes.new('Torch | background cutoff')
back.from_pydata([ray(u,v,.87) for u,v in [(-.1,1.1),(1.1,1.1),(1.1,-.1),(-.1,-.1)]],[],[(0,1,2,3)])
back.materials.append(m)
gate=parent('Threshold | copper behind the plume',back)
gate.display_type='WIRE'
for f,val in [(454,True),(455,False)]:
    key(gate,'hide_render',f,val)
    key(gate,'hide_viewport',f,val)
for f,d,a in [(441,1.632,4.2),(450,1.28,5.6),(459,.364,9.8),(468,.234,11.6),(480,.213,10.4)]:
    key(cam.data.dof,'focus_distance',f,d)
    key(cam.data.dof,'aperture_fstop',f,a)
s.frame_set(306)
b.data.orphans_purge(do_recursive=True)
print('Shot 02',len(wall.objects),len(veil.objects),len(b.data.volumes),flush=True)
b.ops.wm.save_as_mainfile(filepath=str(scenes/'shot02_fire_v02.blend'),compress=True,relative_remap=True)
