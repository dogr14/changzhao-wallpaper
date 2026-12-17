"""Reuse the approved opening, encode through the new empty bridge."""
import imageio_ffmpeg as ff
from PIL import Image
from pathlib import Path
import json,subprocess
root=Path(__file__).resolve().parents[1]/'05_render/preview'
out=root/'shot01_bridge'
scene=json.loads((out/'scene.json').read_text())
assert not any('shot02_test' in path for path in scene['packed'])
alpha=255
frames=[]
for i in range(1,295):
    frame=(root/'shot01_leaves' if i<=236 else out)/'clip'/f'f{i:04}.png'
    with Image.open(frame) as im:
        assert im.size==(960,540)
        alpha=min(alpha,im.getextrema()[-1][0])
    frames.append(frame)
assert alpha==255,alpha
report={'alpha_min':alpha}
for name,start,end in [('shot01_bridge_v04',1,294),('maple_to_bridge',181,294),('shot01_cut',1,240)]:
    path=out/(name+'.mp4')
    cmd=[ff.get_ffmpeg_exe(),'-v','error','-y','-f','image2pipe','-framerate','30','-c:v','png','-i','-',
         '-an','-c:v','libx264','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for frame in frames[start-1:end]:process.stdin.write(frame.read_bytes())
        process.stdin.close()
        assert process.wait()==0
    count,duration=ff.count_frames_and_secs(str(path))
    assert count==end-start+1 and abs(duration-count/30)<.02
    report[name]=dict(count=count,seconds=duration)
print(report)
(out/'checks.json').write_text(json.dumps(report,indent=2))
