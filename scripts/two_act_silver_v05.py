"""Two-act preview. Grade each scene, suppress out-of-focus Cycles stipple, then encode CFR."""
from pathlib import Path
import json,shutil,subprocess,sys
import two_act_loop as base
import two_act_repair_v02 as codec
from PIL import Image
out=base.OUT.parent/'two_act_loop_v05'
clip=out/'clip';clip.mkdir(exist_ok=True,parents=True)
old=base.OUT.parent/'two_act_loop_v02'
codec.out=out
def run(args):codec.call(args)
def frames(start):return ['-threads','3','-framerate','30','-start_number',str(start),'-i',str(out/'raw/f%04d.png')]
def dest(start,n):return ['-frames:v',str(n),'-compression_level','3','-threads','4','-start_number',str(start),str(clip/'f%04d.png')]
prev=out.parent/'two_act_loop_v04'
def forest():
    for f in range(1,241):
        name=f'f{f:04}.png'
        shutil.copy2(prev/'clip'/name,clip/name)
    for f in range(475,481):
        name=f'f{f:04}.png'
        shutil.copy2(out.parent/'two_act_loop_v03'/'raw'/name,out/'raw'/name)
def hall():
    # Only soften the defocused walls around the animated subject. Keep the wick sharp on the focus pull.
    cam=json.loads((old/'camera.json').read_text())['after']
    mask=out/'softness.gray'
    def ease(t):
        t=min(1,max(0,t));return t*t*(3-2*t)
    with mask.open('wb') as fp:
        for f in range(241,481):
            x,y,z=cam[str(f)]
            center=640+(.011-x)*1050/(1.44+z)
            falloff=ease((f-248)/14)*(1-ease((f-455)/12))
            for j in range(24):
                row=bytearray()
                band=ease((j*30+15-225)/65)*ease((425-j*30-15)/52)
                for i in range(320):
                    u=i*4+2
                    near=143 if u<center else 162
                    a=ease((abs(u-center)-(178*(1-band)+near*band))/(46-31*band))
                    if u>center:a*=1-ease((f-435)/14)
                    row.append(round(a*falloff*240))
                fp.write(row)
    graph=("[0:v]curves=all='0/0.011 0.06/0.088 0.16/0.196 0.35/0.379 0.64/0.647 1/1',format=gbrp,split[orig][d];"
           "[d]gblur=sigma=1.42:steps=3[soft];[1:v]scale=1280:720:flags=bilinear,format=gbrp[m];"
           "[orig][soft][m]maskedmerge,format=rgba[done]")
    run(frames(241)+['-f','rawvideo','-pixel_format','gray','-video_size','320x24','-framerate','30','-i',str(mask),'-filter_complex',graph,'-map','[done]']+dest(241,240))
def encode():
    report={'new_blender_frames':[[241,474]],'preserved':[1,240],'third_act':False}
    for f in range(1,481):
        name=f'f{f:04}.png'
        if f<=240:
            assert (prev/'clip'/name).read_bytes()==(clip/name).read_bytes()
        else:
            with Image.open(out/'raw'/name) as raw:
                assert raw.size==(1280,720) and raw.getchannel('A').getextrema()==(255,255),f
        with Image.open(clip/name) as im:
            assert im.size==(1280,720) and im.getchannel('A').getextrema()==(255,255),f
    report['opaque']=480
    graph='[0:v]'+','.join([base.COLOUR,base.PACE,base.FINAL])+',split[full][part];[part]trim=start_frame=240:end_frame=480,setpts=PTS-STARTPTS[dojo]'
    run(['-threads','3','-framerate','30','-start_number','1','-i',str(clip/'f%04d.png'),'-filter_complex',graph,
          '-map','[full]']+codec.encoder(480,'two_act_loop_v05.mp4')+['-map','[dojo]']+codec.encoder(240,'dojo_v05.mp4'))
    report['loop']=codec.report_for('two_act_loop_v05.mp4',480)
    report['dojo']=codec.report_for('dojo_v05.mp4',240)
    # Show the true seam away from the start of a video player.
    graph='[0:v]split=2[a][b];[a]trim=start_frame=420:end_frame=480,setpts=PTS-STARTPTS[end];[b]trim=end_frame=60,setpts=PTS-STARTPTS[start];[end][start]concat=n=2:v=1:a=0[v]'
    run(['-i',str(out/'two_act_loop_v05.mp4'),'-filter_complex',graph,'-map','[v]']+codec.encoder(120,'return_v05.mp4'))
    report['return']=codec.report_for('return_v05.mp4',120)
    print(report,flush=True)
    (out/'checks.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    if '--forest' in sys.argv:forest()
    elif '--hall' in sys.argv:hall()
    elif '--encode' in sys.argv:encode()
    else:forest();hall();encode()
