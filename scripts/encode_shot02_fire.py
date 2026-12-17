"""Encode the approved camera range, plus a synchronized comparison. Decode every output."""
from pathlib import Path
import json,subprocess
from PIL import Image,ImageStat
import imageio_ffmpeg as ff
parent=Path(__file__).resolve().parents[1]/'05_render/preview'
first=parent/'shot01_detail'
prev=parent/'shot02_dojo'
out=parent/'shot02_fire'
report=json.loads((out/'projection.json').read_text())
assert report['vdb_frame_links']==3600 and report['vdb_files_loaded']==200
assert report['verified_frames']==240 and not report['eye_proximity'] and report['anchor_error_m']<1e-6
exe=ff.get_ffmpeg_exe()
def path(i):return (first if i<241 else out)/'clip'/f'f{i:04}.png'
stats={'luma':{},'fire_min_alpha':{},'opaque_pngs':0}
for i in range(240,481):
    with Image.open(path(i)) as im:
        assert im.mode=='RGBA' and im.size==(1280,720)
        assert im.getextrema()[3][0]==255,(i,im.getextrema()[3])
        if i>240:stats['opaque_pngs']+=1
        if i in (240,241,306,354,408,417,435,445) or i>=449:
            stats['luma'][i]=round(ImageStat.Stat(im.convert('L')).mean[0],3)
stats['handoff_luma_difference']=round(abs(stats['luma'][240]-stats['luma'][241]),3)
assert stats['handoff_luma_difference']<1
for i in range(475,481):
    with Image.open(out/f'fire/f{i:04}.png') as im:
        assert im.mode=='RGBA' and im.size==(640,360)
        stats['fire_min_alpha'][i]=im.getextrema()[3][0]
        assert stats['fire_min_alpha'][i]==255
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
for name,start in [('shot02_fire_v02',241),('shot01_02_v02',1)]:
    target=out/(name+'.mp4')
    args=base+['-f','image2pipe','-framerate','30','-c:v','png','-threads','4','-i','-','-vf',vf]+enc(target)
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for i in range(start,481):proc.stdin.write(path(i).read_bytes())
        proc.stdin.close()
        assert proc.wait()==0
    validate(target,1280,481-start)
target=out/'left_v01_right_v02.mp4'
args=base.copy()
for folder in (prev,out):
    args+=['-framerate','30','-start_number','241','-threads','3','-i',str(folder/'clip/f%04d.png')]
args+=['-filter_complex','[0:v]'+vf+'[a];[1:v]'+vf+'[b];[a][b]hstack=inputs=2:shortest=1[v]','-map','[v]','-frames:v','240']+enc(target,26)
subprocess.run(args,check=True)
validate(target,2560,240)
(out/'checks.json').write_text(json.dumps(stats,indent=2))

