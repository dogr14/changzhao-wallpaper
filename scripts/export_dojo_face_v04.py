"""Two-act preview. Grade each scene, suppress out-of-focus Cycles stipple, then encode CFR."""
from pathlib import Path
import json,shutil,subprocess,sys
import two_act_loop as base
import two_act_repair_v02 as codec
from PIL import Image
out=base.OUT.parent/'two_act_loop_v04'
clip=out/'clip';clip.mkdir(exist_ok=True,parents=True)
old=base.OUT.parent/'two_act_loop_v03'
codec.out=out
def run(args):codec.call(args)
def encode():
    report={'local_face_pass':[242,453],'preserved':[[1,241],[454,480]],'third_act':False}
    for f in range(1,481):
        name=f'f{f:04}.png'
        if f<=241 or f>=454:
            assert (old/'clip'/name).read_bytes()==(clip/name).read_bytes()
        with Image.open(clip/name) as im:
            assert im.size==(1280,720) and im.getchannel('A').getextrema()==(255,255),f
    report['opaque']=480
    graph='[0:v]'+','.join([base.COLOUR,base.PACE,base.FINAL])+',split[full][part];[part]trim=start_frame=240:end_frame=480,setpts=PTS-STARTPTS[dojo]'
    run(['-threads','3','-framerate','30','-start_number','1','-i',str(clip/'f%04d.png'),'-filter_complex',graph,
          '-map','[full]']+codec.encoder(480,'two_act_loop_v04.mp4')+['-map','[dojo]']+codec.encoder(240,'dojo_v04.mp4'))
    report['loop']=codec.report_for('two_act_loop_v04.mp4',480)
    report['dojo']=codec.report_for('dojo_v04.mp4',240)
    # Show the true seam away from the start of a video player.
    graph='[0:v]split=2[a][b];[a]trim=start_frame=420:end_frame=480,setpts=PTS-STARTPTS[end];[b]trim=end_frame=60,setpts=PTS-STARTPTS[start];[end][start]concat=n=2:v=1:a=0[v]'
    run(['-i',str(out/'two_act_loop_v04.mp4'),'-filter_complex',graph,'-map','[v]']+codec.encoder(120,'return_v04.mp4'))
    report['return']=codec.report_for('return_v04.mp4',120)
    print(report,flush=True)
    (out/'checks.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':encode()
