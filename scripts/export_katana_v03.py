"""Portable visual prop export. Run in the studio scene. The native shaders remain in the .blend."""
from pathlib import Path
from mathutils import Vector
import bpy as b,json,struct
root=Path(__file__).resolve().parents[1]
asset=root/'04_blender/assets/katana_v03'
asset.mkdir(exist_ok=True,parents=True)
s=b.context.scene
assert s.name=='Study | Gilded iris'
sources=[o for c in s.collection.children if c.name[:2] in ('15','16') for o in c.objects]
assert len(sources)>10
for o in list(s.objects):o.select_set(False)
for o in sources:
    o.hide_set(False);o.select_set(True)
    if o.type=='CURVE':b.context.view_layer.objects.active=o
b.ops.object.convert(target='MESH')
b.ops.object.select_all(action='DESELECT')
for c in s.collection.children:
    if c.name[:2] in ('15','16'):
        for o in c.objects:o.select_set(True)
# Convert the artwork to standard glTF PBR material connections, leaving the original Blender shader untouched.
for m in b.data.materials:
    if not m.name.startswith('Iris |'):continue
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    im=next((n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'),None)
    if im:
        m.node_tree.links.new(im.outputs[0],p.inputs['Base Color'])
    for slot in ['Emission Color','Normal']:
        for edge in list(p.inputs[slot].links):m.node_tree.links.remove(edge)
    p.inputs['Emission Strength'].default_value=0
    p.inputs['Coat Weight'].default_value=0
    p.inputs['Sheen Weight'].default_value=0
# Visual centering and vertical display in a Y-up viewer.
base=b.data.objects['Gallery | hand registration']
base.location=(.135,0,1.335)
base.rotation_euler=(1.57079632679,.034,0)
for o in s.objects:
    if o.name.startswith('Wind | pendant'):o.rotation_euler.z-=.376
b.context.view_layer.update()
path=asset/'ayaka_katana_v03.glb'
b.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_yup=True,export_texcoords=True,export_normals=True,export_animations=False,export_cameras=False,export_lights=False,export_image_format='AUTO')
data=path.read_bytes();magic,ver,length,head,typ=struct.unpack_from('<4s4I',data)
assert magic==b'glTF' and length==len(data) and ver==2
doc=json.loads(data[20:20+head])
assert 'cameras' not in doc and all('uri' not in img for img in doc['images'])
assert all('Velvet' not in node['name'] for node in doc['nodes'])
print('Packed',len(doc['meshes']),'meshes',len(doc['materials']),'materials',len(doc['images']),'images',len(data),'bytes')
# Clean-scene import check before delivery.
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(path))
reloaded=[o for o in b.context.scene.objects if o.type=='MESH']
assert len(reloaded)>=15 and sum(len(o.data.polygons) for o in reloaded)>40000
print('GLB import verified',len(reloaded),'mesh objects')
