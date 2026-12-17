"""Verify every PNG, then encode the solo and a two-shot film from source PNGs without the bridge."""
import subprocess,json
from pathlib import Path
from PIL import Image,ImageStat
import imageio_ffmpeg as ff
root=Path(__file__).resolve().parents[1]/'05_render/preview'
out=root/'shot02_dojo'
first=root/'shot01_detail'
report=json.loads((out/'projection.json').read_text())
assert (first/'checks.json').exists() and report['verified_frames']==240
assert report['packed'] and report['anchor_error_m']<1.e-6 and not report['eye_proximity']
exe=ff.get_ffmpeg_exe()
def path(n):return (first if n<=240 else out)/'clip'/f'f{n:04}.png'
checks={'parts':[[1,240,'shot01_detail'],[241,480,'shot02_dojo']],'luma':{},'weak':{},'fire':[]}
for i in range(240,481):
    with Image.open(path(i)) as im:
        assert im.size==(1280,720) and im.mode=='RGBA'
        low=im.getextrema()[3][0]
        if low!=255:checks['weak'][i]=low
        if i in [240,241,252,258,300,354,402,422,440,445,455,465,475,480]:
            checks['luma'][i]=round(ImageStat.Stat(im.convert('L')).mean[0],4)
print(checks,flush=True)
assert not checks['weak']
with Image.open(out/'isolate/f0241.png') as im:
    checks['leaf_mean_alpha']=ImageStat.Stat(im).mean[3]
    assert checks['leaf_mean_alpha']>254.97
checks['luma_jump']=round(abs(checks['luma'][241]-checks['luma'][240]),4)
assert checks['luma_jump']<1
for f in range(475,481):
    with Image.open(out/f'fire/f{f:04}.png') as im:
        assert im.getextrema()[3][0]==255
        checks['fire'].append(f)
for name,a,z in [('shot02_dojo_v01',241,480),('shot01_02_v01',1,480)]:
    target=out/(name+'.mp4')
    args=[exe,'-v','error','-y','-f','image2pipe','-framerate','30','-c:v','png','-threads','4','-i','-',
        '-an','-vf','scale=out_color_matrix=bt709:out_range=limited,format=yuv420p,hqdn3d=1.15:1:1.6:1.35',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-c:v','libx264','-threads','6','-preset','medium','-crf','14','-maxrate','14M','-bufsize','20M',
        '-g','60','-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as p:
        for i in range(a,z+1):p.stdin.write(path(i).read_bytes())
        p.stdin.close()
        assert p.wait()==0
    reader=ff.read_frames(str(target))
    meta=next(reader)
    count=0
    for frame in reader:
        assert len(frame)==1280*720*3
        count+=1
    assert meta['size']==(1280,720) and meta['fps']==30 and meta['codec']=='h264' and count==z-a+1
    assert abs(meta['duration']-count/30)<.01
    checks[name]={'frames':count,'seconds':meta['duration'],'bytes':target.stat().st_size,
        'Mbit_s':round(target.stat().st_size*8/(meta['duration']*1e6),3),'fps':meta['fps'],'codec':meta['codec'],'size':meta['size']}
    print(name,checks[name],flush=True)
(out/'checks.json').write_text(json.dumps(checks,indent=2))
