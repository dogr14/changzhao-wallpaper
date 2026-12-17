from pathlib import Path
import bpy as b,json,hashlib
root=Path(__file__).resolve().parents[1]
s=b.context.scene
assert b.data.filepath.endswith('shot03_light_v06.blend')
assert s.camera and (s.frame_start,s.frame_end,s.frame_current)==(481,780,674)
obj=b.data.objects['03 | Silver ponytail and silk']
ns=obj.data.materials[0].node_tree.nodes
result={'timeline':[481,780],'images':{},'keyed_sun':{}}
for name,path in [('portrait_v05.png','shot03_hand_v05'),('shade.png','shot03_light_v06'),('sun.png','shot03_light_v06')]:
    im=b.data.images[name]
    sha=hashlib.sha256(im.packed_file.data).hexdigest()
    assert sha==hashlib.sha256((root/'02_processed'/path/name).read_bytes()).hexdigest()
    result['images'][name]={'size':list(im.size),'sha256':sha}
assert all(i.packed_file for i in b.data.images if i.source=='FILE' and i.users)
for f in (588,612,639,674,712,732,740):
    s.frame_set(f)
    result['keyed_sun'][f]=round(ns['V06 | Sunset strength'].outputs[0].default_value,4)
assert result['keyed_sun'][612]>result['keyed_sun'][639] and result['keyed_sun'][732]<.35
print(result)
(root/'05_render/preview/shot03_gallery_v06/scene_check.json').write_text(json.dumps(result,indent=2))

