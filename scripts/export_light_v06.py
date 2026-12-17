"""Assemble the V0.6 shot from the re-lit interval and lossless files from V0.5."""
from pathlib import Path
import json,shutil,sys
from PIL import Image
import check_gallery_v02 as codec,check_katana_v03 as audit
out=codec.preview/'shot03_gallery_v06'
prev=codec.preview/'shot03_gallery_v05'
codec.out=audit.out=out
def existing():
    for f in (*range(1,565),*range(746,781)):
        name=f'clip/f{f:04}.png'
        shutil.copy2(prev/name,out/name)
if __name__=='__main__':
    if '--prepare' in sys.argv:
        existing();sys.exit(0)
    if not (out/'clip/f0001.png').exists():existing()
    report=audit.check()
    assert all((out/f'clip/f{f:04}.png').read_bytes()==(prev/f'clip/f{f:04}.png').read_bytes() for f in (*range(1,565),*range(746,781)))
    report['unchanged_ranges']=[[1,564],[746,780]]
    for start,n,name in [(481,300,'gallery_v06'),(1,780,'loop_v06')]:
        filters=[codec.colour,codec.final]
        if start==1:filters.insert(1,codec.pace)
        report[name]=codec.encode(name,codec.inputs('',start)+['-vf',','.join(filters)],n,start=start)
    (out/'checks.json').write_text(json.dumps(report,indent=2))

