"""Check the Blender plates, then create silent CFR proof movies. Run from .venv-wallpaper."""
from pathlib import Path
import json,subprocess,sys,statistics
from PIL import Image,ImageStat
import imageio_ffmpeg as ff
base=Path(__file__).resolve().parents[1]
out=base/'05_render/preview/shot01_detail'
exe=ff.get_ffmpeg_exe()
scene=json.loads((out/'scene.json').read_text())
qa=json.loads((out/'paths.json').read_text())
assert not qa['other_leaves_in_solo'] and not qa['possible_eye_overlaps']
assert qa['max_gap_m']<1.e-6 and qa['max_pin_error_m']<1.e-6 and qa['bridge_only_frames']==54
assert scene['textures']['portrait.png']==[8256,5504]
weak={}
levels={}
def inspect(p):
    with Image.open(p) as im:
        assert im.mode=='RGBA' and im.size==(1280,720),p
        lo,hi=im.getextrema()[3]
        if lo!=255:weak[p.name]=lo
        return round(ImageStat.Stat(im.convert('L')).mean[0],3)
if '--quick' in sys.argv:
    frames=sorted((out/'clip').glob('f????.png'))
    levels={p.name:inspect(p) for p in frames[:-1]}
    print('Frames checked',len(levels),'alpha issues',weak,'last',frames[-1].name)
    sys.exit()
for f in range(1,295):
    levels[f]=inspect(out/f'clip/f{f:04}.png')
print('Alpha issues',weak,flush=True)
assert not weak,weak
report={'alpha_min':255,'checked':294,'size':[1280,720],'fps':30,'cut_alpha':{},
        'luma_8bit':{f:levels[f] for f in [1,66,89,127,168,193,205,219,230,240,241,258,280,294]},
        'cut_mean_luma_change':round(abs(levels[241]-levels[240]),3)}
for f in [240,241]:
    with Image.open(out/f'isolate/f{f:04}.png') as im:
        lo=im.getextrema()[3][0]
        average=ImageStat.Stat(im).mean[3]
        report['cut_alpha'][f]={'minimum':lo,'mean':average}
        assert average>254.97 and lo>=245
for part,n,frames in [('shot01_detail_v05',1,294),('shot01_cut_v05',1,240),('maple_to_bridge_v05',181,114)]:
    path=out/(part+'.mp4')
    # Encode the lossless PNG sequence. Denoising is limited to playback copies.
    cmd=[exe,'-v','error','-y','-framerate','30','-start_number',str(n),'-i',str(out/'clip/f%04d.png'),
         '-frames:v',str(frames),'-an','-vf','scale=out_color_matrix=bt709:out_range=limited,format=yuv420p,hqdn3d=1.15:1:1.6:1.35',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-c:v','libx264','-threads','6','-preset','medium','-crf','14','-maxrate','14M','-bufsize','20M',
         '-g','60','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    subprocess.run(cmd,check=True)
    count,seconds=ff.count_frames_and_secs(str(path))
    assert count==frames and abs(seconds-frames/30)<.01
    read=ff.read_frames(str(path),pix_fmt='rgb24')
    meta=next(read)
    assert meta['fps']==30 and tuple(meta['size'])==(1280,720) and meta['codec']=='h264'
    decoded=0
    for pixels in read:
        decoded+=1
        assert len(pixels)==1280*720*3
    assert decoded==frames
    report[part]={'frames':frames,'seconds':seconds,'size_bytes':path.stat().st_size,
        'Mbit_s':round(8*path.stat().st_size/1e6/seconds,3),'decoder':meta['codec'],'format':meta['pix_fmt']}
    print(part,report[part],flush=True)
(out/'checks.json').write_text(json.dumps(report,indent=2))
print(report['luma_8bit'],report['cut_alpha'])
