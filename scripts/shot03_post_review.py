"""Read-only PNG checks. Encode a full-speed cut test followed by the existing 51 frames of shot 1."""
from pathlib import Path
from PIL import Image,ImageStat
import imageio_ffmpeg as ff
import subprocess,json,sys
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview'/('shot03_study_r2' if '--near' in sys.argv else 'shot03_study')
film=out/'film'
first=root/'05_render/preview/shot01_detail/clip'
stats={'first':712,'last':780,'hidden_switch':[745,746],'paper_to_sun':'design only','mask_min':{},'luma':{}}
for i in range(739,753):
    with Image.open(out/f'mask/f{i:04}.png') as im:
        assert im.size==(640,360) and im.mode=='RGBA'
        stats['mask_min'][i]=im.getextrema()[3][0]
stats['occlusion']=[i for i,v in stats['mask_min'].items() if v==255]
assert all(i in stats['occlusion'] for i in range(743,749))
seq=[film/f'f{i:04}.png' for i in range(712,781)]+[first/f'f{i:04}.png' for i in range(1,52)]
for f in seq:
    with Image.open(f) as im:
        assert im.size==(1280,720) and im.mode=='RGBA'
        assert im.getextrema()[3][0]==255,f
        if f.stem in ['f0712','f0745','f0746','f0780','f0001']:
            stats['luma'][f.stem]=round(ImageStat.Stat(im.convert('L')).mean[0],3)
stats['first_scene_luma_delta']=round(abs(stats['luma']['f0780']-stats['luma']['f0001']),3)
dest=out/'return_to_forest.mp4'
args=[ff.get_ffmpeg_exe(),'-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','png','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=limited,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','6','-preset','medium','-crf','13','-movflags','+faststart',str(dest)]
with subprocess.Popen(args,stdin=subprocess.PIPE) as p:
    for f in seq:p.stdin.write(f.read_bytes())
    p.stdin.close()
    assert p.wait()==0
reader=ff.read_frames(str(dest))
meta=next(reader)
count=sum(1 for _ in reader)
assert count==120 and meta['size']==(1280,720) and meta['fps']==30 and meta['duration']==4
stats['video']={'frames':count,'codec':meta['codec'],'fps':meta['fps'],'duration':meta['duration'],'bytes':dest.stat().st_size}
(out/'review.json').write_text(json.dumps(stats,indent=2))
print(stats)
