"""Reference still, validation measurements and synchronized comparison of the original rendered frames."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import cv2 as cv,numpy as np,sys,subprocess,json
root=Path(__file__).resolve().parents[1]
p=root/'05_render/preview'
v5=p/'shot03_gallery_v05';v6=p/'shot03_gallery_v06'
track=json.loads((root/'02_processed/shot03_hand_v05/motion.json').read_text())
def media(folder,n):return str(folder/'clip'/f'f{n:04}.png')
def title(board,x,y,ver,name):
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',23)
    draw.text((x,y),ver+'    '+name,fill='#ffcb8e' if ver.endswith('6') else '#d6cddb',font=font)
def plate():
    board=Image.new('RGB',(1560,950),'#140f1b')
    checks={}
    for post,path in enumerate([v5,v6]):
        tag='V0.'+str(5+post)
        with Image.open(path/'key/f0674.png') as im:
            assert im.size==(3840,2160) and im.getchannel('A').getextrema()==(255,255)
            side=16+post*770
            title(board,side+4,12,tag,('原光照','夕阳与廊下阴影')[post])
            box=(3*495,3*0,3*1095,3*700)
            board.paste(im.crop(box).convert('RGB').resize((756,882),Image.Resampling.LANCZOS),(side,54))
            if post:im.crop((2250,70,3090,1300)).save(v6/'face_detail.png')
            arr=np.asarray(im.convert('RGB'))
            reg={}
            for name,(x,y,w,h) in {'rim':(799,141,17,26),'hair':(954,103,45,80),'cheek':(874,231,20,21),'silk':(880,389,43,39),'sleeve':(800,416,66,30),'roof':(331,263,120,91),'sunlit_hand':(544,489,26,27)}.items():
                a=arr[3*y:3*(y+h),3*x:3*(x+w)]
                luma=a@np.array([.2126,.7152,.0722])
                reg[name]={'rect_720p':[x,y,w,h],'Yprime':round(float(luma.mean()),1),'rgb':np.round(a.mean(axis=(0,1)),1).tolist(),'clipped_percent':round(100*float(np.mean(a.max(2)==255)),3)}
            checks[tag]=reg
    board.save(v6/'light_compare.png')
    (v6/'light_samples.json').write_text(json.dumps(checks,indent=2))
    print({i:[(k,c['Yprime']) for k,c in a.items()] for i,a in checks.items()})
def movie():
    ff=subprocess.check_output([str(root/'.venv-wallpaper/Scripts/python.exe'),'-c','import imageio_ffmpeg as m;print(m.get_ffmpeg_exe())'],text=True).strip()
    dest=v6/'compare_v05_v06.mp4'
    cmd=[ff,'-v','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1280x720','-framerate','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=limited,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','14','-threads','5','-g','30','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','-an',str(dest)]
    label=Image.new('RGB',(1280,52),'#15111c')
    title(label,18,9,'V0.5','原光照');title(label,658,9,'V0.6','夕阳与廊下阴影')
    label=cv.cvtColor(np.array(label),cv.COLOR_RGB2BGR)
    signal=[];frames=[592,612,636,656,674,695,719,730];picks=[]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(565,745):
            a,b=(cv.imread(media(path,i)) for path in (v5,v6))
            x,y=track[str(i)]['back'][:2]
            left=min(640,max(0,round(x-72)))
            side=np.hstack([a[:668,left:left+640],b[:668,left:left+640]])
            side[:,639:641]=[85,75,81]
            frame=np.vstack((label,side))
            proc.stdin.write(frame.tobytes())
            if i in frames:picks.append(cv.resize(b,(480,270),interpolation=cv.INTER_AREA))
            if i==674:cv.imwrite(str(v6/'side.png'),frame)
            d=cv.absdiff(a,b).max(axis=2)
            if 634<=i<=710:
                vals=[]
                for arr in (a,b):
                    patch=cv.getRectSubPix(arr,(144,172),(x+304,y-313))
                    vals.append(round(float(cv.cvtColor(patch,cv.COLOR_BGR2GRAY).mean()),3))
                signal.append([i,*vals])
        proc.stdin.close()
        assert proc.wait()==0
    cv.imwrite(str(v6/'motion.png'),np.vstack([np.hstack(picks[i:i+2]) for i in range(0,8,2)]))
    cap=cv.VideoCapture(str(dest));n=0
    while True:
        ok,im=cap.read()
        if not ok:break
        n+=1;assert im.shape[:2]==(720,1280)
    assert cap.get(cv.CAP_PROP_FPS)==30 and n==180
    cap.release()
    stats=dict(frames=n,seconds=n/30,samples=frames,held_face_luma=signal,max_step=float(np.abs(np.diff(np.array(signal)[:,2])).max()))
    (v6/'comparison.json').write_text(json.dumps(stats,indent=2))
    print('Decoded comparison frames',n,'maximum 1-frame luma step',stats['max_step'])
if __name__=='__main__':
    if 'video' in sys.argv:movie()
    else:plate()
