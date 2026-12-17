"""Read-only image checks and FFmpeg assembly of the revised wood / gold version."""
from pathlib import Path
from PIL import Image
import json,sys,hashlib
import check_gallery_v02 as codec
out=codec.preview/'shot03_gallery_v03'
codec.out=out
def frame(i):return out/f'clip/f{i:04}.png'
def check():
    report={'opaque':0,'source_rgb_mae':{},'bad':[],'samples':{}}
    joints={}
    for i in range(1,781):
        with Image.open(frame(i)) as im:
            assert im.mode=='RGBA' and im.size==(1280,720)
            if im.getextrema()[3]==(255,255):report['opaque']+=1
            else:report['bad'].append(i)
            if i in codec.sample:report['samples'][i]=codec.stats(im)
            if any(i in j for j in codec.joints):joints[i]=im.convert('RGB')
    report['source_rgb_mae']=codec.junctions(joints)
    print(report['opaque'],report['bad'],report['source_rgb_mae'],flush=True)
    (out/'audit.json').write_text(json.dumps(report,indent=2))
    assert not report['bad'] and max(report['source_rgb_mae'][s] for s in ['480-481','780-1'])<3
    return report
if __name__=='__main__':
    report=check()
    if '--check' in sys.argv:sys.exit(0)
    for start,n,name in [(1,780,'loop_v03'),(481,300,'gallery_v03')]:
        f=[codec.colour,codec.final]
        if start==1:f.insert(1,codec.pace)
        report[name]=codec.encode(name,codec.inputs('',start)+['-vf',','.join(f)],n,start=start)
    for name,wh in [('studio/f0001',(1600,2400)),('oblique/f0001',(800,1200)),('key/f0674',(3840,2160))]:
        with Image.open(out/(name+'.png')) as im:
            assert im.size==wh
            if 'A' in im.getbands():assert im.getextrema()[3]==(255,255)
            report[name]=list(im.size)
    (out/'checks.json').write_text(json.dumps(report,indent=2))
