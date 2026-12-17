"""Validate the packed second scene and measure projection without touching the shot."""
from pathlib import Path
import bpy as b
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import json
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot02_fire'
s=b.context.scene
assert b.app.background and s.name=='02 | Living fire'
files=[im for im in b.data.images if im.source=='FILE']
assert all(im.packed_file for im in files) and len(files)==3
assert {im.name for im in files}=={'hall.png','portrait.png','acer_v03.png'}
assert tuple(b.data.images['portrait.png'].size)==(8256,5504)
assert s.frame_start==241 and s.frame_end==480 and s.render.fps==30
cam=s.camera
actor=s.objects['Raised portrait | full sensor']
def idx(x,y):return round((y+200)*266/(200+5504/6))*149+round((x-398)*148/612)
def project(p):
    a=world_to_camera_view(s,cam,p)
    return Vector((a.x,1-a.y,a.z))
sample=[idx(x,y) for x,y in [(657,413),(745,412),(667,110),(499,83),(687,506)]]
rows=[side+f' {i:02} | flame' for side in ('West','East') for i in range(1,8)]
assert len(rows)==14
petals=[o for o in s.objects if o.name.startswith('Petal |')]
clouds=[o for o in s.objects if o.type=='VOLUME']
assert len(clouds)==15 and len({o['phase'] for o in clouds})==15
assert all(o.data.is_sequence and o.data.filepath.startswith('//') for o in clouds)
folder=root/'04_blender/assets/shot02_fire/camp'
sequence=[(folder/f'smallCampfire_{k:04}.vdb').resolve() for k in range(200)]
assert all(p.is_file() for p in sequence)
verified=set()
frames=0
points={}
z0=-1
min_bottom=100
max_top=-100
detected=[]
max_err=0
for f in range(241,481):
    s.frame_set(f)
    dg=b.context.evaluated_depsgraph_get()
    for o in clouds:
        k=(f-241+o['phase'])%200
        v=o.evaluated_get(dg).data
        if k not in verified:
            v.grids.load()
            assert v.grids.is_loaded and 'flames' in [g.name for g in v.grids]
            verified.add(k)
        path=Path(b.path.abspath(v.grids.frame_filepath)).resolve()
        assert path==sequence[k],(f,k,path,sequence[k])
        frames+=1
    me=actor.evaluated_get(dg).data
    assert cam.location.z>=z0-1.e-6
    z0=cam.location.z
    for i in sample:max_err=max(max_err,(actor.data.vertices[i].co-me.vertices[i].co).length)
    eyes=[project(me.vertices[k].co) for k in sample[:2]]
    for o in petals:
        if o.hide_render:continue
        p=project(o.matrix_world.translation)
        for q in eyes:
            if 0<p.z<q.z and abs(p.x-q.x)<.03 and abs(p.y-q.y)<.043:detected.append([f,o.name])
    top=project(me.vertices[idx(499,-200)].co)
    bottom=project(me.vertices[266*149+78].co)
    min_bottom=min(min_bottom,bottom.y)
    max_top=max(max_top,top.y)
    if f in (241,258,300,354,403,445,459,475,480):
        def pt(p):return [round(1920*p.x,2),round(1080*p.y,2)]
        points[f]={'z':round(cam.location.z,4),'eye_left_px':pt(eyes[0]),'eye_right_px':pt(eyes[1]),
             'focus_m':round(cam.data.dof.focus_distance,4),
             'near_torch':pt(project(s.objects[rows[0]].location)),'far_torch':pt(project(s.objects[rows[6]].location))}
assert not detected and max_err<.00001 and min_bottom>1 and max_top<0
def delta(key):return [round(x-y,2) for x,y in zip(points[445][key],points[258][key])]
assert len(verified)==200 and frames==3600
report=dict(verified_frames=240,images_packed=[im.name for im in files],vdb_frame_links=frames,vdb_files_loaded=len(verified),fire_offsets={o.name:o['phase'] for o in clouds},anchor_error_m=max_err,upper_edge_max=max_top,lower_edge_min=min_bottom,
    eye_proximity=detected,petal_count=len(petals),wall_torches=len(rows),near_delta_px=delta('near_torch'),
    far_delta_px=delta('far_torch'),points=points)
(out/'projection.json').write_text(json.dumps(report,indent=2))
print(str(report)[:465])


