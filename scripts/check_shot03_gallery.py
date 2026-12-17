"""Validate gallery renders, encode PNG sequences once, and verify the decoded transitions."""
from pathlib import Path
import subprocess,json,hashlib,sys
from PIL import Image, ImageStat
import imageio_ffmpeg as ff
from PIL import ImageChops
root=Path(__file__).resolve().parents[1]
preview=root/'05_render/preview'
out=preview/'shot03_gallery'
def frame(i):
    folder=('shot01_detail' if i<=240 else 'shot02_fire' if i<=358 else 'shot02_lantern' if i<=480 else 'shot03_gallery')
    return preview/folder/f'clip/f{i:04}.png'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def delta(a,b):
    return round(sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3,4)
def check():
    project=read(out/'projection.json')
    assert project['frames']==300 and len(project['packed'])==5 and project['packed']['portrait.png']==[8256,5504]
    assert not project['eye_risk']
    mask=read(root/'01_analysis/shot03_gallery/portrait.json')
    assert hashlib.sha256((root/mask['source']).read_bytes()).hexdigest().upper()==mask['sha256']
    assert mask['rgb_changed_vs_WIC']==0 and mask['alpha_changed']==0
    with Image.open(root/mask['rgba']) as im,Image.open(root/mask['mask']) as matte:
        assert im.size==matte.size==(8256,5504) and im.mode=='RGBA' and matte.mode=='L'
        assert len(im.info['icc_profile'])==mask['icc_bytes']
        assert im.getchannel('A').tobytes()==matte.tobytes()
    stats=dict(checked_rgba=True,opaque_count=0,mask_min={},no_eye_collision=True,luma={},alpha_defects=[])
    for i in range(739,753):
        with Image.open(out/f'mask/f{i:04}.png') as im:
            assert im.size==(640,360)
            stats['mask_min'][i]=im.getextrema()[3][0]
    stats['covered']=[k for k,v in stats['mask_min'].items() if v==255]
    assert all(i in stats['covered'] for i in (744,745,746,747))
    stats['handoff']={}
    for i in range(1,781):
        with Image.open(frame(i)) as im:
            assert im.mode=='RGBA' and im.size==(1280,720)
            if im.getextrema()[3][0]!=255:stats['alpha_defects'].append(i)
            else:stats['opaque_count']+=1
            if i in (1,240,241,358,359) or i>=480:
                stats['luma'][i]=round(ImageStat.Stat(im.convert('L')).mean[0],3)
    print('Alpha exceptions',stats['alpha_defects'],'Covered',stats['covered'],flush=True)
    for i,j in [(240,241),(358,359),(480,481),(745,746),(780,1)]:
        with Image.open(frame(i)) as a,Image.open(frame(j)) as b:
            stats['handoff'][f'{i}-{j}']=dict(mean_luma_delta=round(abs(stats['luma'][i]-stats['luma'][j]),3),
                rgb_mae=delta(a.convert('RGB'),b.convert('RGB')))
    print('Handoff',stats['handoff'],flush=True)
    (out/'frame_checks.json').write_text(json.dumps(stats,indent=2))
    assert not stats['alpha_defects']
    assert max(stats['handoff'][k]['rgb_mae'] for k in ('480-481','780-1'))<3
    return stats
def encode(name,sequence):
    dest=out/(name+'.mp4')
    args=[ff.get_ffmpeg_exe(),'-loglevel','error','-y','-f','image2pipe','-framerate','30','-c:v','png','-threads','4','-i','-',
        '-an','-vf','scale=out_color_matrix=bt709:out_range=limited,format=yuv420p,hqdn3d=1.15:1:1.6:1.35',
        '-c:v','libx264','-preset','medium','-threads','6','-crf','14','-maxrate','14M','-bufsize','28M',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','60','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for i in sequence:proc.stdin.write(frame(i).read_bytes())
        proc.stdin.close()
        assert proc.wait()==0
    reader=ff.read_frames(str(dest))
    info=next(reader)
    select={}
    for n,buf in enumerate(reader,1):
        assert len(buf)==1280*720*3
        i=sequence[n-1]
        if i in (480,481,745,746,780,1):
            select[i]=Image.frombytes('RGB',(1280,720),buf)
    assert n==len(sequence) and info['size']==(1280,720) and info['fps']==30 and info['codec']=='h264'
    assert abs(n/30-info['duration'])<.01
    report=dict(duration=info['duration'],frames=n,codec=info['codec'],size=info['size'],fps=30,bytes=dest.stat().st_size,
                average_mbps=round(dest.stat().st_size*8/info['duration']/1e6,3),decoded_rgb_mae={})
    for i,j in [(480,481),(745,746),(780,1)]:
        if i in select and j in select:report['decoded_rgb_mae'][f'{i}-{j}']=delta(select[i],select[j])
    print(name,report,flush=True)
    return report
if __name__=='__main__':
    stats=check()
    if '--check' not in sys.argv:
        stats['videos']={n:encode(n,seq) for n,seq in [('shot03_gallery_v01',range(481,781)),('wallpaper_01_02_03_v01',range(1,781)),('cut_review',list(range(445,547))+list(range(709,781))+list(range(1,37)))]}
        (out/'checks.json').write_text(json.dumps(stats,indent=2))
