"""CFR 30 fps delivery and frame-by-frame playback checks for the two-act loop."""
from pathlib import Path
import json,sys,subprocess
import cv2 as cv
import numpy as np
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v06'
ff=subprocess.check_output([str(root/'.venv-wallpaper/Scripts/python.exe'),'-c','import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())'],text=True).strip()
def run(*args):
 subprocess.run([ff,'-hide_banner','-v','error','-y','-filter_threads','3','-filter_complex_threads','4',*args],cwd=out,check=True)
master='two_act_loop_v06.mp4'
lite='two_act_loop_v06_720p.mp4'
parts={'maples_v06.mp4':[0,1,2,3], 'dojo_v06.mp4':[4,5,6,7],
       'leaf_v06.mp4':[3,4], 'return_v06.mp4':[7,0]}
def params(light):
 return ['-an','-c:v','libx264','-threads','4' if light else '6','-preset','medium',
         '-crf','17' if light else '15','-maxrate','8M' if light else '20M','-bufsize','16M' if light else '40M',
         '-profile:v','high','-level:v','4.0','-g','60','-keyint_min','60','-sc_threshold','0',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-pix_fmt','yuv420p',
         '-fps_mode','passthrough','-movflags','+faststart']
def encode(n=480):
 # Exactly one output frame per render. No optical resampling or time remapping.
 graph=('[0:v]split=2[a][b];[a]scale=out_color_matrix=bt709:out_range=limited,format=yuv420p[v];'
        '[b]scale=1280:720:flags=lanczos:out_color_matrix=bt709:out_range=limited,format=yuv420p[l]')
 run('-threads','4','-framerate','30','-start_number','1','-i','clip/f%04d.png',
     '-filter_complex',graph,'-map','[v]','-frames:v',str(n),*params(False),master,
     '-map','[l]','-frames:v',str(n),*params(True),lite)
def split():
 # Closed two-second GOPs allow excerpts, including the loop point, without re-encoding.
 work=out/'segments';work.mkdir(exist_ok=True)
 run('-i',master,'-map','0:v','-c','copy','-f','segment','-segment_frames','60,120,180,240,300,360,420',
     '-reset_timestamps','1','segments/p%d.mp4')
 for file,ids in parts.items():
    listing=work/(file+'.txt')
    listing.write_text(''.join("file 'p%d.mp4'\n"%i for i in ids),encoding='ascii')
    run('-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',file)
def decoded(file,n=480,expect=None):
 path=out/file
 v=cv.VideoCapture(str(path))
 assert v.isOpened() and abs(v.get(cv.CAP_PROP_FPS)-30)<.001
 dim=(1280,720) if file==lite else (1920,1080)
 prev=None;diff={};ts=[];samples=[]
 while True:
    ok,a=v.read()
    if not ok:break
    ts.append(float(v.get(cv.CAP_PROP_POS_MSEC)))
    assert a.shape[1::-1]==dim
    i=len(ts)
    if prev is None:first=a
    else:diff[i]=round(float(np.mean(cv.mean(cv.absdiff(a,prev))[:3])),4)
    samples.append(a[::64,::64].copy())
    prev=a
 v.release()
 assert len(ts)==n,(file,len(ts),n)
 dt=np.diff(ts)
 assert np.max(np.abs(dt-1000/30))<.12,(file,dt.min(),dt.max())
 if expect is not None:assert np.array_equal(samples,expect),file
 else:
    diff[1]=round(float(np.mean(cv.mean(cv.absdiff(first,prev))[:3])),4)
    (out/(path.stem+'_differences.json')).write_text(json.dumps(diff,indent=1))
 info=dict(file=file,bytes=path.stat().st_size,codec='H264',size=dim,fps=30,frames=n,seconds=n/30,mbps=round(path.stat().st_size*8*30/n/1.e6,3),
      min_interval_ms=round(min(dt),4),max_interval_ms=round(max(dt),4),duplicate_pairs=[i for i in diff if diff[i]==0])
 if expect is None:
    info['rgb_mae']={k:diff[k] for k in [1,2,239,240,241,242,*range(404,413),478,479,480]}
 print(info,flush=True)
 return info,samples
def verify():
 stats=[json.loads((out/f'pass_{s}.json').read_text()) for s in (1,241)]
 assert [p['frame'] for group in stats for p in group]==list(range(1,481))
 info,samples=decoded(master)
 report=dict(loop=info,lite=decoded(lite)[0],third_act=False)
 for file,ids in parts.items():
    expected=[a for i in ids for a in samples[i*60:(i+1)*60]]
    report[file]=decoded(file,len(expected),expected)[0]
 (out/'checks.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
 if '--verify' not in sys.argv:
    if '--split' not in sys.argv:encode()
    split()
 verify()

