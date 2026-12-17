"""Reopen all delivery files in Blender and verify packed media and frame ranges."""
from pathlib import Path
import bpy as b, json
root=Path(__file__).resolve().parents[1]
summary={}
for act in (1,2,3):
    for look in ('A','B'):
        path=root/f'04_blender/scenes/shot0{act}_sakura_{look}_v02.blend'
        b.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
        s=b.context.scene
        images=[im for im in b.data.images if im.source=='FILE' and im.users>0]
        missing=[i.name for i in images if not i.packed_file]
        packed={i.name:list(i.size) for i in images if i.packed_file}
        costume=[o for c in s.collection.children if c.name.startswith(('11 |','12 |')) for o in c.objects]
        report=dict(look=look,act=act,frames=[s.frame_start,s.frame_end],size=[s.render.resolution_x,s.render.resolution_y],
            layers='complete' if act==3 else 'overlay',objects=len(s.objects),decoration_objects=len(costume),
            mesh_faces=sum(len(o.data.polygons) for o in costume if o.type=='MESH'),packed=packed,unpacked=missing,bytes=path.stat().st_size)
        summary[path.name]=report
        print(path.name,report['frames'],len(costume),report['mesh_faces'],len(packed),missing,flush=True)
        assert not missing and s.camera and len(costume)>0
        assert report['frames']==[[1,240],[241,480],[481,780]][act-1]
        assert ([887,1774] in packed.values())==(look=='A')
        if act==3:assert [8256,5504] in packed.values() and [1254,1254] in packed.values()
(root/'05_render/preview/shot03_gallery_v02/scenes.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf8')
