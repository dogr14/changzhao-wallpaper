from pathlib import Path
from PIL import Image,ImageStat
import imageio_ffmpeg as ff
import json,subprocess
out=Path(__file__).resolve().parents[1]/'05_render/preview/shot01_leaves'
report=json.loads((out/'paths.json').read_text())
assert not report['possible_eye_overlaps'] and not report['other_leaves_in_solo']
for i in range(1,295):
    with Image.open(out/'clip'/f'f{i:04}.png') as im:
        assert im.size==(960,540) and im.getextrema()[3]==(255,255),i
report['cut_alpha']={}
for i in [240,241]:
    with Image.open(out/'isolate'/f'f{i:04}.png') as im:
        lo,hi=im.getextrema()[3]
        mean=ImageStat.Stat(im).mean[3]
        assert lo>=245 and mean>254
        report['cut_alpha'][i]=dict(minimum=lo,average=mean)
for name,start,frames in [('shot01_maple_v03',1,294),('maple_transition',181,114)]:
    dest=out/(name+'.mp4')
    subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-y','-framerate','30','-start_number',str(start),
        '-i',str(out/'clip/f%04d.png'),'-frames:v',str(frames),'-an','-c:v','libx264','-crf','14',
        '-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],check=True)
    count,sec=ff.count_frames_and_secs(str(dest))
    assert count==frames and abs(sec-frames/30)<.02
    report[name]={'frames':count,'seconds':sec,'bytes':dest.stat().st_size}
(out/'checks.json').write_text(json.dumps(report,indent=2))
print(report)
