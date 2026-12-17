"""Full verification of the wall loop, gallery and slow contact check."""
import json
from pathlib import Path
from PIL import Image
import check_gallery_v02 as codec,check_katana_v03 as third
out=codec.preview/'shot03_gallery_v05'
codec.out=third.out=out
if __name__=='__main__':
    report=third.check()
    for start,n,name in [(1,780,'loop_v05'),(481,300,'gallery_v05')]:
        filters=[codec.colour,codec.final]
        if start==1:filters.insert(1,codec.pace)
        report[name]=codec.encode(name,codec.inputs('',start)+['-vf',','.join(filters)],n,start=start)
    with Image.open(out/'key/f0674.png') as im:
        assert im.size==(3840,2160) and im.getextrema()[3]==(255,255)
    report['hand_motion']=json.loads((codec.root/'02_processed/shot03_hand_v05/composite_checks.json').read_text())
    (out/'checks.json').write_text(json.dumps(report,indent=2))
