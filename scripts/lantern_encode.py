"""Encode the approved camera range, plus a synchronized comparison. Decode every output."""
from pathlib import Path
import json,subprocess
from PIL import Image,ImageStat
import imageio_ffmpeg as ff
parent=Path(__file__).resolve().parents[1]/'05_render/preview'
first=parent/'shot01_detail'
prev=parent/'shot02_fire'
out=parent/'shot02_lantern'
report=json.loads((out/'projection.json').read_text())
assert report['vdb_frame_links']==3360 and report['vdb_files_loaded']==200
assert report['verified_frames']==240 and not report['eye_proximity'] and report['anchor_error_m']<1e-6
exe=ff.get_ffmpeg_exe()
def path(i):return (first if i<241 else (prev if i<359 else out))/'clip'/f'f{i:04}.png'
stats={'luma':{},'paper_min_alpha':{},'opaque_pngs':0}
for i in range(240,481):
    with Image.open(path(i)) as im:
        assert im.mode=='RGBA' and im.size==(1280,720)
        assert im.getextrema()[3][0]==255,(i,im.getextrema()[3])
        if i>240:stats['opaque_pngs']+=1
        if i in (240,241,306,354,357,358,359,360,385,405,408,417,435,445) or i>=449:
            stats['luma'][i]=round(ImageStat.Stat(im.convert('L')).mean[0],3)
stats['handoff_luma_difference']=round(abs(stats['luma'][240]-stats['luma'][241]),3)
assert stats['handoff_luma_difference']<1
stats['retained_v02_frames']=[241,358]
stats['adjoining_luma_difference']=round(abs(stats['luma'][358]-stats['luma'][359]),3)
assert stats['adjoining_luma_difference']<1.0
stats['compare']={'left':'V0.2','right':'V0.3','interval':[361,480],'speed':[1,0.5]}
for i in range(475,481):
    with Image.open(out/f'screen/f{i:04}.png') as im:
        assert im.mode=='RGBA' and im.size==(640,360)
        stats['paper_min_alpha'][i]=im.getextrema()[3][0]
        assert stats['paper_min_alpha'][i]==255
def validate(video,w,expected):
    reader=ff.read_frames(str(video))
    meta=next(reader)
    count=0
    for frame in reader:
        assert len(frame)==w*720*3
        count+=1
    assert meta['size']==(w,720) and meta['fps']==30 and meta['codec']=='h264'
    assert count==expected and abs(meta['duration']-count/30)<.01
    stats[video.stem]={'frames':count,'seconds':meta['duration'],'bytes':video.stat().st_size,
        'Mbit_s':round(video.stat().st_size*8/(meta['duration']*1e6),3),'fps':meta['fps'],'codec':meta['codec'],'size':meta['size']}
    print(video.name,stats[video.stem],flush=True)
vf='scale=out_color_matrix=bt709:out_range=limited,format=yuv420p,hqdn3d=1.15:1:1.6:1.35'
def enc(target,rate=14):
    return ['-an','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-c:v','libx264','-threads','6','-preset','medium','-crf','14','-maxrate',str(rate)+'M','-bufsize',str(rate*2)+'M',
        '-g','60','-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
base=[exe,'-v','error','-y']
for name,start in [('shot02_lantern_v03',241),('shot01_02_v03',1)]:
    target=out/(name+'.mp4')
    args=base+['-f','image2pipe','-framerate','30','-c:v','png','-threads','4','-i','-','-vf',vf]+enc(target)
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for i in range(start,481):proc.stdin.write(path(i).read_bytes())
        proc.stdin.close()
        assert proc.wait()==0
    validate(target,1280,481-start)
target=out/'left_fire_right_lantern.mp4'
args=base.copy()
for folder in (prev,out):
    args+=['-framerate','30','-start_number','361','-threads','3','-i',str(folder/'clip/f%04d.png')]
args+=['-filter_complex','[0:v]'+vf+'[a];[1:v]'+vf+'[b];[a][b]hstack=inputs=2:shortest=1,split=2[n][s];[s]setpts=2*(PTS-STARTPTS),tpad=stop_mode=clone:stop_duration=0.1,fps=30,trim=end_frame=240[t];[n][t]concat=n=2:v=1:a=0[v]','-map','[v]','-r','30','-frames:v','360']+enc(target,26)
subprocess.run(args,check=True)
validate(target,2560,360)
def review_block():
    target=out/'blocking.mp4'
    args=base.copy()
    for p in ('block','shadow'):
        args+=['-framerate','30','-start_number','385','-i',str(out/p/'f%04d.png')]
    args+=['-filter_complex','[0:v][1:v]hstack=inputs=2:shortest=1,format=yuv420p','-c:v','libx264','-crf','15','-movflags','+faststart',str(target)]
    subprocess.run(args,check=True)
    reader=ff.read_frames(str(target))
    info=next(reader)
    count=sum(1 for _ in reader)
    assert info['size']==(1024,288) and count==96 and info['fps']==30
    stats['blocking']={'frames':count,'size':info['size'],'seconds':info['duration']}
review_block()
(out/'checks.json').write_text(json.dumps(stats,indent=2))



