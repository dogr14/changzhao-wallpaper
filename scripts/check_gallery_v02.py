"""Encode the two wallpaper versions from PNGs. Inspect coverage, shadows and decoded loop junctions."""
import argparse, hashlib, json, subprocess
from pathlib import Path
import imageio_ffmpeg as ff
from PIL import Image, ImageStat, ImageChops

root=Path(__file__).resolve().parents[1]
preview=root/'05_render/preview'
out=preview/'shot03_gallery_v02'
ffmpeg=ff.get_ffmpeg_exe()
joints=[(240,241),(358,359),(480,481),(745,746),(780,1)]
sample=(1,117,168,310,410,576,637,674,745,754)
def old(i):
    shot='shot01_detail' if i<=240 else 'shot02_fire' if i<=358 else 'shot02_lantern' if i<=480 else 'shot03_gallery'
    return preview/shot/f'clip/f{i:04}.png'
def frame(style,i):
    return out/style/f'clip/f{i:04}.png'
def stats(im):
    hist=im.convert('L').histogram()
    n=sum(hist)
    return dict(luma=round(sum(i*f for i,f in enumerate(hist))/n,2),under18_pct=round(100*sum(hist[:18])/n,3),
                above246_pct=round(100*sum(hist[247:])/n,3))
def error(a,b):
    return round(sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3,4)
def junctions(f):
    return {f'{a}-{b}':error(f[a],f[b]) for a,b in joints if a in f and b in f}
def verify(style):
    m=json.loads((root/'01_analysis/shot03_gallery/portrait.json').read_text(encoding='utf-8-sig'))
    assert hashlib.sha256((root/m['source']).read_bytes()).hexdigest().upper()==m['sha256']
    with Image.open(root/m['rgba']) as im:assert im.size==(8256,5504)
    assert not json.loads((out/f'eyes_{style}.json').read_text())
    report=dict(original_sha256=m['sha256'],eye_conflicts=[],opaque=0,defects=[],shadows={},mask_min={})
    for i in range(739,753):
        with Image.open(out/f'B/mask/f{i:04}.png') as im:
            assert im.size==(640,360)
            report['mask_min'][i]=im.getextrema()[3][0]
    report['occluded']=[i for i,x in report['mask_min'].items() if x==255]
    assert 745 in report['occluded'] and 746 in report['occluded']
    j={}
    for i in range(1,781):
        with Image.open(frame(style,i)) as im:
            assert im.mode=='RGBA' and im.size==(1280,720)
            if im.getextrema()[3]==(255,255):report['opaque']+=1
            else:report['defects'].append(i)
            if i in sample:
                with Image.open(old(i)) as prev:report['shadows'][i]={'v01':stats(prev),'v02':stats(im)}
            if any(i in pair for pair in joints):j[i]=im.convert('RGB')
    report['source_rgb_mae']=junctions(j)
    print(style,report['opaque'],report['defects'],report['source_rgb_mae'],flush=True)
    (out/style/'coverage.json').write_text(json.dumps(report, indent=2))
    assert not report['defects'] and max(report['source_rgb_mae'][k] for k in ('480-481','780-1'))<3
    return report

def inputs(style,start=1):
    return ['-threads','3','-framerate','30','-start_number',str(start),'-i',str(out/style/'clip/f%04d.png')]
def encode(name,args,count,wh=(1280,720),start=1):
    dest=out/(name+'.mp4')
    cmd=[ffmpeg,'-hide_banner','-loglevel','error','-y','-filter_threads','5','-filter_complex_threads','5',*args,
         '-frames:v',str(count),'-an','-c:v','libx264','-preset','medium','-threads','6','-crf','14',
         '-maxrate','26M' if wh[0]>1280 else '14M','-bufsize','52M' if wh[0]>1280 else '28M',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','60',
         '-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    subprocess.run(cmd,check=True)
    reader=ff.read_frames(str(dest))
    info=next(reader)
    assert info['size']==wh and info['fps']==30 and info['codec']=='h264'
    j={}
    for n,buf in enumerate(reader,1):
        i=n+start-1
        assert len(buf)==wh[0]*wh[1]*3
        if wh[0]==1280 and any(i in pair for pair in joints):j[i]=Image.frombytes('RGB',wh,buf)
    assert count==n and abs(info['duration']-n/30)<.01,(name,count,n)
    report=dict(file=dest.name,bytes=dest.stat().st_size,codec=info['codec'],size=wh,frames=n,seconds=info['duration'],
                fps=30,average_mbps=round(dest.stat().st_size*8/info['duration']/1e6,3),decoded_rgb_mae=junctions(j))
    print(report,flush=True)
    if n==780:assert max(report['decoded_rgb_mae'][k] for k in ('480-481','780-1'))<3
    return report

colour='scale=out_color_matrix=bt709:out_range=limited'
# Only the two slow stretches move. At each end of the stretch the slope is exactly 1.
pace=("format=yuv444p,settb=expr=1/30000,setpts='PTS-8000*pow(sin(PI*clip((N-44)/140,0,1)),2)"
      "-10000*pow(sin(PI*clip((N-271)/138,0,1)),2)',framerate=fps=30:interp_start=0:interp_end=255:flags=0,"
      "tpad=stop_mode=clone:stop_duration=0.1")
final='format=yuv420p,hqdn3d=1.15:1:1.6:1.35'
def master(style):
    return encode('loop_'+style+'_v02',inputs(style)+['-vf',','.join([colour,pace,final])],780)
def act3():
    return encode('gallery_B_v02',inputs('B',481)+['-vf',colour+','+final],300,start=481)
def compare():
    # Show both versions at the render cadence, side by side, without cropping.
    args=[];filters=[]
    for i,start in enumerate((78,281,620)):
        for variant in 'AB':
            args+=['-t','3']+inputs(variant,start)
        filters.append(f'[{2*i}:v][{2*i+1}:v]hstack=inputs=2:shortest=1,setpts=PTS-STARTPTS[p{i}]')
    filters.append('[p0][p1][p2]concat=n=3:v=1:a=0,'+colour+','+final+'[out]')
    return encode('compare_A_B_v02',args+['-filter_complex',';'.join(filters),'-map','[out]'],270,(2560,720))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['A','B','compare','all'],default='all',nargs='?')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    for v in 'BA':
        if args.mode in (v,'all'):
            data=verify(v)
            if not args.check:
                data['loop']=master(v)
                if v=='B':data['gallery']=act3()
                (out/v/'checks.json').write_text(json.dumps(data,indent=2))
    if args.mode in ('compare','all') and not args.check:
        data={'comparison':compare()}
        for v in 'AB':
            data[v]=json.loads((out/v/'checks.json').read_text())
            with Image.open(out/f'{v}/key/f0674.png') as im:
                assert im.size==(3840,2160) and im.getextrema()[3]==(255,255)
        (out/'checks.json').write_text(json.dumps(data,indent=2))
