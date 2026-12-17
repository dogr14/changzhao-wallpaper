"""Run in a disposable Blender background process only."""
import bpy, json, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root/'01_analysis/probe/manifest.json').read_text())
c = manifest['config']
w,h = c['canvas']
n = c['frames']
out = root/'05_render/preview/probe'
if not bpy.app.background or manifest['kind'] != 'synthetic':
    raise RuntimeError('Calibration session only')
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.samples = 1
s.cycles.use_denoising = False
s.render.filter_size = 0.01
s.render.resolution_x, s.render.resolution_y = w,h
s.render.resolution_percentage = 100
s.render.fps = c['fps']
s.render.film_transparent = True
s.render.image_settings.file_format = 'PNG'
s.view_settings.view_transform = 'Standard'
s.render.dither_intensity = 0
s.frame_start, s.frame_end = 1,n
group = bpy.data.collections.new('Projection test')
s.collection.children.link(group)

def add(name,data,z):
    o = bpy.data.objects.new(name,data)
    group.objects.link(o)
    o.location.z = z
    o['probe'] = True
    return o

def build():
    for o in list(group.objects):
        if o.get('probe'):
            bpy.data.objects.remove(o,do_unlink=True)
    for name in ['Original_Camera','Animated_Camera']:
        cam = add(name,bpy.data.cameras.new(name),0)
        cam.data.lens = c['lens_mm']
        cam.data.sensor_width = 36
        cam.data.sensor_fit = 'HORIZONTAL'
    s.camera = cam
    # Off-axis projection keeps the subject plane fixed on screen.
    phase = f'sin((frame-1)*2*pi/{n})'
    cam.driver_add('location',0).driver.expression = f"{c['travel']}*{phase}"
    shift = -c['travel']*c['lens_mm']/(36*c['depths'][1])
    cam.data.driver_add('shift_x').driver.expression = f'{shift}*{phase}'
    for layer in manifest['layers']:
        name,z = layer['name'],layer['depth']
        a = z*18/c['lens_mm']*layer['scale']
        b = a*h/w
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0)],[],[(0,1,2,3)])
        uv = mesh.uv_layers.new()
        for loop,xy in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):
            loop.uv = xy
        add(name,mesh,-z)
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mesh.materials.append(mat)
        nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
        nodes.clear()
        def node(t,x,y=0):
            m = nodes.new('ShaderNode'+t)
            m.location = (x,y)
            return m
        tex = node('TexImage',-650)
        tex.image = bpy.data.images.load(str(root/layer['path']),check_existing=True)
        tex.image.alpha_mode = 'STRAIGHT'
        tex.interpolation = 'Closest'
        em = node('Emission',-300,-120)
        mix = node('MixShader',0)
        link(tex.outputs['Color'],em.inputs[0])
        link(tex.outputs['Alpha'],mix.inputs[0])
        link(node('BsdfTransparent',-300,100).outputs[0],mix.inputs[1])
        link(em.outputs[0],mix.inputs[2])
        link(mix.outputs[0],node('OutputMaterial',250).inputs[0])
    return len(s.objects)

counts = [build(),build()]
if counts != [5,5]:
    raise RuntimeError(counts)
bpy.ops.outliner.orphans_purge(do_recursive=True)
s.frame_set(1)
s.render.filepath = '//../../05_render/preview/probe/test_'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/calibration.generated.blend'))
positions = {}
for f in [1,1+n//4,1+3*n//4,n+1,n-1,n,2]:
    s.frame_set(f)
    positions[f] = s.camera.location.x
    if f in [1,1+n//4,1+3*n//4,n+1]:
        s.render.filepath = str(out/f'{f}.png')
        bpy.ops.render.render(write_still=True)
(out/'motion.json').write_text(json.dumps(dict(objects=counts,x=positions),indent=2))
