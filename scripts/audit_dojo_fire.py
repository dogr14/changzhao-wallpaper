"""Read-only image analysis. Compare overexposed cores and matched-time motion in a fixed near-light window."""
from pathlib import Path
import json
from PIL import Image
from statistics import mean,correlation
parent=Path(__file__).resolve().parents[1]/'05_render/preview'
result={'frames':[270,404],'windows_xyxy':[[15,132,132,254],[1148,132,1265,254]],'criteria':'PNG 1280x720, R>=250 and G>=238, mean pixel count per torch per frame. Changes measured from red excess over blue.'}
for name in ('shot02_dojo','shot02_fire'):
    clipped=[]
    power=[]
    for f in range(270,405):
        with Image.open(parent/name/f'clip/f{f:04}.png') as im:
            assert im.size==(1280,720)
            a=im.load()
            two=[]
            for x,y,X,Y in result['windows_xyxy']:
                peak=excess=0
                for u in range(x,X):
                    for v in range(y,Y):
                        r,g,b,_=a[u,v]
                        peak+=int(r>=250 and g>=238)
                        excess+=max(r-b-72,0)
                clipped.append(peak)
                two.append(excess)
            power.append(two)
    changes=[[b[j]-a[j] for a,b in zip(power,power[1:])] for j in (0,1)]
    result[name]={'mean_peak_yellow_pixels':round(float(mean(clipped)),2),'brightness_change_correlation':round(float(correlation(*changes)),3)}
print(result)
(parent/'shot02_fire/torch_comparison.json').write_text(json.dumps(result,indent=2))
