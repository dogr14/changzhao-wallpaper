"""Re-open V05; verify UV partitions, facial pins, shared seams, flights and visibility."""
import bpy as b
import json,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=b.context.scene
assert b.app.background and s.name=='01 | After rain'
out=Path(__file__).resolve().parents[1]/'05_render/preview/shot01_detail'
actor=b.data.objects['DSC_2469 | hand-fit relief']
panels=[actor]+list(b.data.collections['02b | Tress and cords'].objects)
assert len(panels)==4
assert all(i.packed_file for i in b.data.images if i.source=='FILE')
assert len([i for i in b.data.images if i.source=='FILE'])==6
assert not any('shot02' in i.filepath for i in b.data.images)
leaves=sorted([o for o in s.objects if o.name.startswith('Acer | ')],key=lambda x:x.name)
def index(x,y):return round((y-48)/(5504/6-48)*220)*199+round((x-300)/794*198)
def project(v):
    x,y,z=world_to_camera_view(s,s.camera,v)
    return x,1-y,z
points={}
faces=set()
for o in panels:
    me=o.data
    src=[x.value for x in me.attributes['Source index'].data]
    for j,i in enumerate(src):points.setdefault(i,[]).append((o,j))
    for p in me.polygons:
        f=tuple(sorted(src[j] for j in p.vertices))
        assert f not in faces
        faces.add(f)
assert len(faces)==198*220 and len(points)==199*221
edges=[v for v in points.values() if len(v)>1]
eyes=[points[index(x,y)][0] for x,y in [(748,324),(833,305)]]
pins=eyes+[points[index(x,y)][0] for x,y in [(801,403),(885,419),(942,517),(704,890)]]
probes={'silver_tip':(666,504),'left_cord':(689,433),'right_cord':(937,382),'ribcage':(671,603),'sleeve':(507,566)}
tracks={name:[] for name in probes}
gaps=pin=0
overlaps=[]
in_solo=[]
passes=set()
bridge=b.data.objects['A2 | empty ravine and bridge']
solo=b.data.objects['Momiji | falling through the cut']
slow=[];up=0
last={}
for f in range(1,295):
    s.frame_set(f)
    assert all(o.hide_render==(f>240) for o in panels)
    assert bridge.hide_render==(f<=240)
    if f>240:
        assert not [o.name for o in s.objects if o.type=='MESH' and not o.hide_render and o not in leaves+[bridge,solo]]
    if f<=240 and (f%3==1 or f in [127,168,219,240]):
        dg=b.context.evaluated_depsgraph_get()
        meshes={o:o.evaluated_get(dg).data for o in panels}
        def pos(o,j):return meshes[o].vertices[j].co
        for group in edges:
            for b1 in group[1:]:gaps=max(gaps,(pos(*group[0])-pos(*b1)).length)
        for o,j in pins:pin=max(pin,(pos(o,j)-o.data.vertices[j].co).length)
        for name,xy in probes.items():
            o,j=points[index(*xy)][0]
            p=pos(o,j)
            a=project(p)
            c=project(o.data.vertices[j].co)
            tracks[name].append([(a[0]-c[0])*1920,(a[1]-c[1])*1080,(p.z-o.data.vertices[j].co.z)*1000])
    e=[project(o.data.vertices[j].co) for o,j in eyes]
    for i,o in enumerate(leaves):
        u,v,d=project(o.matrix_world.translation)
        if -.03<u<1.03 and 0<v<1:
            if o in last and last[o][0]==f-1:
                dv=v-last[o][1]
                slow.append(dv*1080)
                if dv<0:up+=1
            last[o]=(f,v)
        if u<-.2 or u>1.2 or v<-.25 or v>1.25:continue
        if 208<=f<=240 and -.07<u<1.07 and -.1<v<1.1:in_solo.append((f,o.name))
        if 99<=i<=107 and .394<u<.65 and .57<v<.81 and d<1.32:passes.add(i)
        if f>240:continue
        for x,y,z in e:
            if d>z+.08 or abs(u-x)>.116 or abs(v-y)>.18:continue
            pts=[project(o.matrix_world@p.co) for p in o.data.vertices]
            xs,ys,_=zip(*pts)
            if min(xs)<x+.014 and max(xs)>x-.014 and min(ys)<y+.015 and max(ys)>y-.015:overlaps.append((f,o.name))
def amp(seq):return [round(max(c)-min(c),4) for c in zip(*seq)]
report=dict(panels=len(panels),unique_faces=len(faces),seam_vertices=len(edges),max_gap_m=gaps,max_pin_error_m=pin,
            ranges_xy_px_depth_mm={k:amp(v) for k,v in tracks.items()},ambient=len(leaves),torso_passes=sorted(passes),
            brief_lift_samples=up,projection_samples=len(slow),possible_eye_overlaps=overlaps,other_leaves_in_solo=in_solo,
            bridge_only_frames=54,packed=True)
(out/'paths.json').write_text(json.dumps(report,indent=2))
print(report)
assert not overlaps and not in_solo and gaps<1e-6 and pin<1e-6
