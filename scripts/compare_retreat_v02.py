"""Compare both decoded loops at matching timestamps. No frame synthesis."""
from pathlib import Path
import numpy as np,cv2 as cv,subprocess,json
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
here=root/'05_render/preview'
out=here/'two_act_loop_v02'
ff=subprocess.check_output([str(root/'.venv-wallpaper/Scripts/python.exe'),'-c','import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())'],text=True).strip()
cv.setNumThreads(3)
def window(p):
    c=cv.VideoCapture(str(p))
    buf=[]
    for f in range(1,439):
        ok,im=c.read()
        assert ok
        if f>=379:buf.append(cv.resize(im,(960,540),interpolation=cv.INTER_AREA))
    c.release()
    return buf
old=window(here/'two_act_loop_v01/two_act_loop_v01.mp4')
new=window(out/'two_act_loop_v02.mp4')
font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',25)
label=Image.new('RGB',(1920,60),'#18151e')
d=ImageDraw.Draw(label)
d.text((22,11),'修复前   /   V0.1',font=font,fill='#dbcbd5')
d.text((982,11),'修复后   /   V0.2',font=font,fill='#f6d09e')
header=cv.cvtColor(np.asarray(label),cv.COLOR_RGB2BGR)
dst=out/'retreat_compare.mp4'
cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x600','-r','30','-i','-',
     '-vf','scale=out_color_matrix=bt709:out_range=limited,format=yuv420p','-an','-c:v','libx264','-crf','14',
     '-preset','fast','-threads','5','-g','60','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(dst)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for repeats in (1,4):
        for k in range(60):
            top=header.copy()
            for x in [0,960]:
                cv.putText(top,('1.00x' if repeats==1 else '0.25x')+'    F%03d'%(k+379),(x+705,38),cv.FONT_HERSHEY_SIMPLEX,.77,(148,185,240) if k==29 else (205,198,198),1,cv.LINE_AA)
                top[-3:,x:x+16*(k+1)]=(126,169,228)
            img=np.vstack([top,np.hstack([old[k],new[k]])])
            for _ in range(repeats):proc.stdin.write(img.tobytes())
    proc.stdin.close()
    assert proc.wait()==0
c=cv.VideoCapture(str(dst))
n=0
while True:
    ok,im=c.read()
    if not ok:break
    assert im.shape==(600,1920,3)
    n+=1
assert n==300 and c.get(cv.CAP_PROP_FPS)==30
c.release()
print('verified comparison',n)
