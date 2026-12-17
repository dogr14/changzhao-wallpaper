"""Generate the two-act master preview from the V01 PNGs and the new Blender retreat."""
from pathlib import Path
import sys,json,subprocess,shutil
import two_act_loop as base
from PIL import Image
out=base.OUT.parent/'two_act_loop_v02'
clip=out/'clip'
clip.mkdir(parents=True,exist_ok=True)
start,end=359,469
ff=base.ff.get_ffmpeg_exe()
def call(args):
    subprocess.run([ff,'-hide_banner','-loglevel','error','-y','-filter_threads','5','-filter_complex_threads','5']+args,check=True)
def prepare():
    for f in range(1,481):
        if not start<=f<=end:
            name=f'f{f:04}.png'
            shutil.copy2(base.CLIP/name,clip/name)
def encoder(count,dest):
    return ['-an','-frames:v',str(count),'-c:v','libx264','-crf','14','-preset','medium','-threads','5',
        '-maxrate','14M','-bufsize','28M','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-g','60','-pix_fmt','yuv420p','-movflags','+faststart',str(out/dest)]
def report_for(file,n):
    keep={1,2,240,241,358,359,469,470,479,480,*range(400,422)} if n==480 else set()
    data=base.decode_video(out/file,1280,720,n,keep)
    frames=data.pop('_frames')
    data.pop('kept_frames')
    if frames:
        data['rgb_mae']={str(i):base.rgb_mae(frames[480 if i==1 else i-1],frames[i]) for i in keep if (i==1 or i-1 in frames)}
    return data
def build():
    if not (clip/'f0001.png').exists():prepare()
    raw=sorted((out/'raw').glob('f*.png'))
    assert [int(p.stem[1:]) for p in raw]==list(range(start,end+1))
    call(['-framerate','30','-start_number',str(start),'-i',str(out/'raw/f%04d.png'),'-vf',
        "curves=all='0/0.011 0.06/0.088 0.16/0.196 0.35/0.379 0.64/0.647 1/1',format=rgba",
        '-frames:v',str(end-start+1),'-compression_level','3','-threads','4','-start_number',str(start),str(clip/'f%04d.png')])
    for f in range(1,481):
        name=f'f{f:04}.png'
        if not start<=f<=end:
            assert (clip/name).read_bytes()==(base.CLIP/name).read_bytes()
        else:
            with Image.open(clip/name) as im:
                assert im.size==(1280,720) and im.getchannel('A').getextrema()==(255,255)
    print('Verified PNG sequence',flush=True)
    graph='[0:v]'+','.join([base.COLOUR,base.PACE,base.FINAL])+',split[full][part];[part]trim=start_frame=240:end_frame=480,setpts=PTS-STARTPTS[dojo]'
    call(['-threads','3','-framerate','30','-start_number','1','-i',str(clip/'f%04d.png'),'-filter_complex',graph,
          '-map','[full]']+encoder(480,'two_act_loop_v02.mp4')+['-map','[dojo]']+encoder(240,'dojo_v02.mp4'))
    report=dict(rebuilt=[start,end],source_unchanged=[[1,358],[470,480]],third_act=False)
    report['loop']=report_for('two_act_loop_v02.mp4',480)
    report['dojo']=report_for('dojo_v02.mp4',240)
    print(report,flush=True)
    (out/'checks.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    if '--prepare' in sys.argv:prepare()
    else:build()
