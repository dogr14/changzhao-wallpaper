"""Validate the packed second scene and measure projection without touching the shot."""
from pathlib import Path
import bpy as b
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import json
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot02_lantern'
s=b.context.scene
assert b.app.background and s.name=='02 | Camellia light'
files=[im for im in b.data.images if im.source=='FILE']
assert all(im.packed_file for im in files) and len(files)==4
assert {im.name for im in files}=={'paper.png','hall.png','portrait.png','acer_v03.png'}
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
assert len(clouds)==14 and len({o['phase'] for o in clouds})==14
assert all(o.data.is_sequence and o.data.filepath.startswith('//') for o in clouds)
folder=root/'04_blender/assets/shot02_fire/camp'
sequence=[(folder/f'smallCampfire_{k:04}.vdb').resolve() for k in range(200)]
assert all(p.is_file() for p in sequence)
verified=set()
frames=0
flame=s.objects['Fire | one candle']
paper=s.objects['Washi | camellia paper']
assert flame.parent is None and paper.parent is None and not any(o.name.startswith('Cinder |') for o in s.objects)
assert all(o.name!='Threshold | rising tongue' for o in s.objects)
assert len(flame.data.shape_keys.key_blocks)==4
base=flame.location.copy()
lamp_center=base+Vector((0,.0565,0))
assert not flame.animation_data and not paper.animation_data
assert all(o.parent is None for o in b.data.collections['10 | Open camellia lantern'].objects)
assert tuple(b.data.images['paper.png'].size)==(1254,1254)
points={}
tip_min=2
flame_min=2
full_window=[]
eye_to_candle=[]
uncovered=[]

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
    q=project(lamp_center)
    assert (flame.location-base).length<1.e-6
    footprint=[project(paper.matrix_world@v.co) for v in paper.data.vertices]
    if f>=475:
        assert max(footprint[i].x for i in [0,2])<0 and min(footprint[i].x for i in [1,3])>1
        assert min(footprint[i].y for i in [0,1])>1 and max(footprint[i].y for i in [2,3])<0
        full_window.append(f)
    if 385<=f<=445 and 0<q.x<1:
        eye_to_candle.append(min(abs(q.x-e.x) for e in eyes))
        p=project(base+Vector((0,.077,0)))
        tip_min=min(tip_min,p.y)
        flame_min=min(flame_min,q.x)
    for o in petals:
        if o.hide_render:continue
        p=project(o.matrix_world.translation)
        for q in eyes:
            if 0<p.z<q.z and abs(p.x-q.x)<.03 and abs(p.y-q.y)<.043:detected.append([f,o.name])
    top=project(me.vertices[idx(499,-200)].co)
    bottom=project(me.vertices[266*149+78].co)
    min_bottom=min(min_bottom,bottom.y)
    max_top=max(max_top,top.y)
    if f in (241,258,300,354,358,385,403,420,430,440,445,453,460,465,469,475,480):
        def pt(p):return [round(1920*p.x,2),round(1080*p.y,2)]
        points[f]={'z':round(cam.location.z,4),'x':round(cam.location.x,4),'wick':pt(q),'paper_left_x':pt(footprint[0])[0],'eye_left_px':pt(eyes[0]),'eye_right_px':pt(eyes[1]),
             'focus_m':round(cam.data.dof.focus_distance,4),
             'near_torch':pt(project(s.objects[rows[0]].location)),'far_torch':pt(project(s.objects[rows[6]].location))}
print('petals:',detected,'anchors',max_err, min_bottom,max_top,flush=True)
assert min(eye_to_candle)>.12 and len(full_window)==6 and tip_min>0
assert not detected and max_err<.00001 and min_bottom>1 and max_top<0
def delta(key):return [round(x-y,2) for x,y in zip(points[445][key],points[258][key])]
assert len(verified)==200 and frames==3360
report=dict(verified_frames=240,covered_by_paper=full_window,nearest_wick_to_eye_px=round(min(eye_to_candle)*1920,2),lantern_objects=len(b.data.collections["10 | Open camellia lantern"].objects),stationary_wick=True,images_packed=[im.name for im in files],vdb_frame_links=frames,vdb_files_loaded=len(verified),fire_offsets={o.name:o['phase'] for o in clouds},anchor_error_m=max_err,upper_edge_max=max_top,lower_edge_min=min_bottom,
    eye_proximity=detected,petal_count=len(petals),wall_torches=len(rows),near_delta_px=delta('near_torch'),
    far_delta_px=delta('far_torch'),points=points)
(out/'projection.json').write_text(json.dumps(report,indent=2))
print(str(report)[:465])




