"""Render a synchronized, camera-tracked inspection video from the two lossless frame sequences.
Run with the cv-retouch interpreter. The final wallpaper frames are read only.
"""
from pathlib import Path
import json, subprocess
import numpy as np
import cv2 as cv
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[1]
prev=root/'05_render/preview'
old=prev/'shot03_gallery_v04'; new=prev/'shot03_gallery_v05'
data=root/'02_processed/shot03_hand_v05'
motion=json.loads((data/'motion.json').read_text())
first,last=571,740
W,H=1280,640
ff=subprocess.check_output([str(root/'.venv-wallpaper/Scripts/python.exe'),'-c','import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())'],text=True).strip()
target=new/'hand_half_speed.mp4'
font=lambda n,b=False:ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n)
base=Image.new('RGB',(W,H),'#15131B')
dr=ImageDraw.Draw(base)
for x,text,tag,col in [(32,'上一版','V0.4','#c8bbc5'),(648,'调整后','V0.5','#f1c994')]:
    dr.text((x,16),text,fill=col,font=font(27,True))
    dr.text((x+100,25),tag,fill='#b0a5af',font=font(18))
dr.text((1247,24),'远手局部   /   0.5×',fill='#e4d4c8',font=font(18),anchor='ra')
template=cv.cvtColor(np.array(base),cv.COLOR_RGB2BGR)
template[606:609,32:1032]=(69,60,69)
cmd=[ff,'-v','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size',f'{W}x{H}','-framerate','15','-i','-',
     '-vf','fps=30,scale=out_color_matrix=bt709:out_range=limited,format=yuv420p',
     '-c:v','libx264','-crf','13','-threads','5','-preset','medium','-g','30',
     '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','-an',str(target)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for f in range(first,last+1):
        x,y,_=motion[str(f)]['back']
        center=(min(1179.5,max(99.5,x+18)),min(633.5,max(85.5,y-9)))
        board=template.copy()
        for src,left in ((old,32),(new,648)):
            frame=cv.imread(str(src/'clip'/f'f{f:04}.png'))
            assert frame.shape==(720,1280,3)
            patch=cv.getRectSubPix(frame,(200,172),center)
            board[64:580,left:left+600]=cv.resize(patch,(600,516),interpolation=cv.INTER_CUBIC)
        progress=int(1000*(f-first+1)/(last-first+1))
        board[606:609,32:32+progress]=(148,201,241)
        cv.putText(board,f'F{f:04} / {last:04}',(1077,614),cv.FONT_HERSHEY_SIMPLEX,.66,(208,204,222),1,cv.LINE_AA)
        proc.stdin.write(board.tobytes())
        if f==674:cv.imwrite(str(new/'hand_review_poster.png'),board)
    proc.stdin.close()
    if proc.wait():raise RuntimeError('encoding failed')
cap=cv.VideoCapture(str(target));n=0
assert cap.isOpened() and cap.get(cv.CAP_PROP_FPS)==30
while True:
    ok,frame=cap.read()
    if not ok:break
    assert frame.shape==(H,W,3)
    n+=1
cap.release()
assert n==2*(last-first+1),n
review={'source_range':[first,last],'output_frames':n,'size':[W,H],'fps':30,'speed':0.5,'duration':round(n/30,3),'bytes':target.stat().st_size}
print(review)
(new/'review_checks.json').write_text(json.dumps(review,indent=2))

