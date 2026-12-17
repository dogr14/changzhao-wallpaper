"""Verify saved files and actual data sources in Blender."""
from pathlib import Path
import json, bpy as b
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot03_gallery_v03'
record={}
for n in ['katana_study_v03','shot02_wood_v03','shot03_katana_v03']:
    path=root/f'04_blender/scenes/{n}.blend'
    b.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    s=b.context.scene
    images=[i for i in b.data.images if i.source=='FILE' and i.users]
    assert all(i.packed_file for i in images) and s.camera
    src={i.name:tuple(i.size) for i in images}
    assert 'indigo_sakura.png' not in src and 'iris.png' not in src
    if 'wood' in n:
        assert b.data.objects['Raised portrait | full sensor'].data.shape_keys.key_blocks['V03 | Straighten photo silhouette'].value==1
        assert 'silk.png' not in src
        volumes=[v for v in b.data.volumes if v.users]
        assert all(Path(b.path.abspath(v.filepath)).exists() for v in volumes)
    else:
        assert src['silk.png']==(887,1774)
        assert len([o for o in s.objects if o.name.startswith('Wind | pendant')])==2
    if 'shot03' in n:
        assert src['portrait.png']==(8256,5504)
        for f in (674,746):
            s.frame_set(f)
            assert all(o.hide_render==(f==746) for c in s.collection.children if c.name.startswith(('15 |','16 |')) for o in c.objects)
    record[n]=dict(camera=s.camera.name,packed=src,frames=[s.frame_start,s.frame_end],bytes=path.stat().st_size)
    print(n,'ok',list(src))
(out/'scenes.json').write_text(json.dumps(record,indent=2))
