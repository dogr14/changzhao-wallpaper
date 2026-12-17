import hashlib, json, subprocess
from PIL import Image, ImageDraw, ImageChops, ImageStat
from inspect_environment import ROOT, config

base = ROOT/'02_processed/probe'
out = ROOT/'05_render/preview/probe'
manifest = ROOT/'01_analysis/probe/manifest.json'

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def prepare(c):
    w,h = c['canvas']
    layers = []
    for i,(name,z) in enumerate(zip(['Grid','Target','Near'],c['depths'])):
        im = Image.new('RGBA',(w,h))
        d = ImageDraw.Draw(im)
        if i == 0:
            size = max(1,w//24)
            for x in range(0,w,size):
                for y in range(0,h,size):
                    d.rectangle((x,y,x+size-1,y+size-1),['#152943','#1d3954'][(x//size+y//size)%2])
            d.polygon([(w*.07,h*.17),(w*.1,h*.09),(w*.13,h*.17)],'#ffab62')
        elif i == 1:
            x,y,r = w//2,h//2,h//5
            d.ellipse((x-r,y-r,x+r,y+r),fill='#40daca60',outline='#53e5d4',width=5)
            d.line((x-r-24,y,x+r+24,y),'white',2)
            d.line((x,y-r-24,x,y+r+24),'white',2)
        else:
            for x in (w*.16,w*.84):
                d.line((x,h*.62,x,h*.88),'#ffab62',8)
        p = base/(name+'.png')
        im.save(p)
        layers.append(dict(name=name,path=p.relative_to(ROOT).as_posix(),sha256=digest(p),
                           depth=z,scale=1.1 if i==0 else 1))
    data = dict(kind='synthetic',source_sha256=None,config=c,origin='top-left',color='sRGB',
                alpha='straight',depth_direction='farther-positive',layers=layers)
    manifest.write_text(json.dumps(data,indent=2))

from functools import lru_cache

@lru_cache(maxsize=4096)
def over(bg,fg):
    # Blender mixes emission in scene-linear RGB before the Standard view transform.
    if fg[3] == 0:
        return bg
    if fg[3] == 255:
        return fg
    if bg[3] != 255:
        raise ValueError('Calibration needs an opaque plate')
    def linear(v):
        u = v/255
        return u/12.92 if u <= .04045 else ((u+.055)/1.055)**2.4
    def srgb(v):
        return round(255*(12.92*v if v <= .0031308 else 1.055*v**(1/2.4)-.055))
    a = fg[3]/255
    return tuple(srgb(linear(x)*(1-a)+linear(y)*a) for x,y in zip(bg[:3],fg[:3]))+(255,)

def validate(c):
    m = json.loads(manifest.read_text())
    if (m['config'] != c or m['origin']!='top-left' or m['alpha']!='straight' or m['color']!='sRGB'
        or m['depth_direction']!='farther-positive' or [a['depth'] for a in m['layers']] != c['depths']):
        raise ValueError('Manifest mismatch')
    w,h = c['canvas']
    ref = Image.new('RGBA',(w,h))
    for a in m['layers']:
        p = ROOT/a['path']
        with Image.open(p) as im:
            if digest(p)!=a['sha256'] or im.size!=(w,h) or im.mode!='RGBA':
                raise ValueError(p)
            k = a['scale']
            layer = im.resize((w,h),Image.Resampling.NEAREST,
                box=(w*(1-1/k)/2,h*(1-1/k)/2,w*(1+1/k)/2,h*(1+1/k)/2))
            ref.putdata([over(x,y) for x,y in zip(ref.get_flattened_data(),layer.get_flattened_data())])
    ref.save(out/'reference.png')
    return ref

def check(c,ref):
    n = c['frames']
    motion = json.loads((out/'motion.json').read_text())
    x = lambda f: motion['x'][str(f)]
    steps = [x(b)-x(a) for a,b in [(n-1,n),(n,1),(1,2)]]
    frames = [1,1+n//4,1+3*n//4,n+1]
    imgs = [Image.open(out/f'{i}.png').convert('RGBA') for i in frames]
    diff = ImageChops.difference(ref,imgs[0])
    diff.convert('RGB').save(out/'diff.png')
    mae = sum(ImageStat.Stat(diff).mean[:3])/3
    alpha = min(im.getextrema()[3][0] for im in imgs)
    equal = imgs[0].tobytes()==imgs[-1].tobytes()
    def marker(im,y,rgb):
        xs = [i for i in range(im.width) if im.getpixel((i,y))[:3]==rgb]
        return (min(xs)+max(xs))/2
    centers = [[marker(im,int(im.height*y),color) for y,color in
                [(.10,(255,171,98)),(.40,(83,229,212)),(.75,(255,171,98))]] for im in imgs[:3]]
    for i,sign in enumerate([1,-1],1):
        for j,z in enumerate(c['depths']):
            expected = sign*c['travel']*c['lens_mm']*c['canvas'][0]/36*(1/c['depths'][1]-1/z)
            if abs(centers[i][j]-centers[0][j]-expected)>1:
                raise ValueError((centers,expected))
    report = dict(motion,centers=centers,steps=steps,reference_MAE=mae,min_alpha=alpha,loop_equal=equal)
    (out/'checks.json').write_text(json.dumps(report,indent=2))
    print(report)
    if not (equal and alpha==255 and mae<1 and min(steps)>0 and max(steps)/min(steps)<1.01
            and abs(x(frames[1])-c['travel'])<1e-6 and abs(x(frames[2])+c['travel'])<1e-6):
        raise RuntimeError('Check calibration report')

if __name__=='__main__':
    c = config()
    prepare(c)
    ref = validate(c)
    with (ROOT/'logs/probe.log').open('w') as log:
        subprocess.run([c['blender'],'-b','--factory-startup','--python-exit-code','1','-P',
                        str(ROOT/'scripts/build_probe.py')],stdout=log,stderr=subprocess.STDOUT,check=True)
    check(c,ref)



