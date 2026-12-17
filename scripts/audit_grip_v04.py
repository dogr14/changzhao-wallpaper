"""Reopen and validate the saved scene without writing back to the .blend."""
from pathlib import Path
import bpy as b,json,hashlib
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot03_gallery_v04'
work=root/'02_processed/shot03_hand_v04'
s=b.context.scene
assert Path(b.data.filepath).name=='shot03_grip_v04.blend'
assert s.camera and (s.frame_start,s.frame_end)==(481,780)
im=b.data.images['portrait_v04.png']
assert tuple(im.size)==(8256,5504) and im.packed_file
blob=hashlib.sha256(im.packed_file.data).hexdigest()
assert blob==hashlib.sha256((work/'portrait_v04.png').read_bytes()).hexdigest()
portrait=b.data.objects['03 | Silver ponytail and silk']
samples=[n for n in portrait.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE']
assert len(samples)==3 and all(n.image==im for n in samples)
all_images=[k for k in b.data.images if k.source=='FILE' and k.users]
assert all(k.packed_file for k in all_images)
entry=json.loads((root/'01_analysis/shot03_gallery/portrait.json').read_text(encoding='utf-8-sig'))
assert entry['sha256'].lower()==hashlib.sha256((root/entry['source']).read_bytes()).hexdigest()
assert hashlib.sha256((root/'02_processed/shot03_gallery/portrait.png').read_bytes()).hexdigest()==json.loads((work/'registration.json').read_text())['source_sha256']
record={'project':Path(b.data.filepath).name,'frames':[s.frame_start,s.frame_end],'size':[s.render.resolution_x,s.render.resolution_y],
    'saved_at_frame':s.frame_current,'source_verified':True,'portrait_sha256':blob,'texture_nodes':len(samples),'packed':[k.name for k in all_images]}
print(record)
(out/'scene_check.json').write_text(json.dumps(record,indent=2))

