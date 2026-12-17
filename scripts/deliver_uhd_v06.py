"""Post and encode UHD from the animated V06 scenes. Start after render_uhd_v06."""
import grade_loop_v06 as g
import cv2 as cv
import time, subprocess,json, numpy as np
from pathlib import Path
src=g.out
g.out=src/'uhd'
g.clip=g.out/'clip'
g.clip.mkdir(parents=True,exist_ok=True)
g.size=(3840,2160)
def ready(p):
 if not p.is_file() or p.stat().st_size<20:return False
 with p.open('rb') as h:
    h.seek(-8,2)
    return h.read(4)==b'IEND'
def prepare():
 for start in [1,241]:
    pts=g.init(start==1,src)
    for f in range(start,start+240):
        name=f'f{f:04}.png'
        if ready(g.clip/name):continue
        deadline=time.monotonic()+900
        while not ready(g.out/'raw'/name):
            if time.monotonic()>deadline:raise RuntimeError(name)
            time.sleep(2)
        result=g.finish(f,pts)
        if f%10==0 or f==1:print(result,flush=True)
def deliver():
 ff=subprocess.check_output([str(g.root/'.venv-wallpaper/Scripts/python.exe'),'-c','import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())'],text=True).strip()
 temp=g.out/'encoding.mp4'
 final=src/'two_act_loop_v06_4k.mp4'
 subprocess.run([ff,'-hide_banner','-loglevel','error','-y','-threads','4','-framerate','30','-start_number','1','-i',str(g.clip/'f%04d.png'),
 '-vf','scale=out_color_matrix=bt709:out_range=limited,format=yuv420p','-an','-frames:v','480','-c:v','libx264','-preset','fast','-crf','15','-threads','8',
 '-maxrate','48M','-bufsize','80M','-g','60','-sc_threshold','0','-profile:v','high','-level:v','5.1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(temp)],check=True)
 cap=cv.VideoCapture(str(temp))
 assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-30)<.001
 ts=[];diff={}
 while True:
    ok,a=cap.read()
    if not ok:break
    assert a.shape==(2160,3840,3)
    ts.append(cap.get(cv.CAP_PROP_POS_MSEC))
    frame=cv.resize(a,(960,540),interpolation=cv.INTER_AREA)
    if len(ts)==1:first=frame
    else:diff[len(ts)]=round(float(cv.absdiff(frame,last).mean()),4)
    last=frame
 cap.release()
 diff[1]=round(float(cv.absdiff(last,first).mean()),4)
 assert len(ts)==480 and np.max(np.abs(np.diff(ts)-1000/30))<.12 and min(diff.values())>0
 info=dict(size=g.size,frames=len(ts),fps=30,seconds=16,bytes=temp.stat().st_size,duplicate_frames=0,quarter_size_rgb_mae={i:diff[i] for i in (480,1,2,240,241,242,407,408,409)})
 print(info,flush=True)
 temp.replace(final)
 (g.out/'checks.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':
 prepare()
 deliver()

