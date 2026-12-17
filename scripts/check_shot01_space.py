"""Read-only pixel checks; encode the 30 fps proof from Blender's output."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageStat

root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot01_space'
def inspect(sequence):
    report={}
    for path in sequence:
        with Image.open(path) as im:
            assert im.mode=='RGBA',path
            report[path.name]=im.getextrema()[3][0]
    assert min(report.values())==255,[(k,v) for k,v in report.items() if v<255]
    return {'frames':len(report),'alpha_min':min(report.values())}
if 'clip' in sys.argv:
    import imageio_ffmpeg
    frames=[out/f'clip/clip_{f:04}.png' for f in range(1,241)]
    data=inspect(frames)
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    movie=out/'shot01_space_v02.mp4'
    subprocess.run([ffmpeg,'-loglevel','error','-y','-framerate','30','-start_number','1',
        '-i',str(out/'clip/clip_%04d.png'),'-frames:v','240','-c:v','libx264','-preset','medium',
        '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
    count,seconds=imageio_ffmpeg.count_frames_and_secs(str(movie))
    assert (count,seconds)==(240,8.0)
    data.update(decoded_frames=count,seconds=seconds,bytes=movie.stat().st_size)
    (out/'clip_checks.json').write_text(json.dumps(data,indent=2))
else:
    data=inspect([*out.glob('key_*.png'),*out.glob('plate_*.png'),*out.glob('clean_*.png')])
    projection=json.loads((out/'projection.json').read_text())
    assert projection['max_reprojection_error_px_1080p']<.01
    assert projection['leaf_objects']==46 and len(projection['packed'])==4
    pos=projection['positions']
    data['horizontal_travel_px_1_to_85']={k:round(pos['85'][k][0]-p[0],3) for k,p in pos['1'].items()}
    samples={}
    for name,(x,y,w,h) in {'raised_wrist':(630,287,11,13),'side_hair':(592,137,15,27),
                            'cheek':(552,195,14,12),'shadow_arm':(298,397,21,13),
                            'far_woods':(301,62,24,20)}.items():
        def measure(tag):
            with Image.open(out/(tag+'_0168.png')) as im:
                assert im.size==(1920,1080)
                roi=(x*2,y*2,(x+w)*2,(y+h)*2)
                return [round(r,2) for r in ImageStat.Stat(im.crop(roi)).mean[:3]]
        on,off=measure('key'),measure('off')
        samples[name]=dict(on=on,off=off,delta=[round(a-b,2) for a,b in zip(on,off)])
    data['light_test_168_srgb8']=samples
    assert samples['side_hair']['delta'][0]>3 and samples['raised_wrist']['delta'][0]>3
    data['layers']={}
    for path in sorted((out/'layers').glob('*.png')):
        with Image.open(path) as im:
            alpha=im.getextrema()[3]
            # Generated foliage has partially transparent leaf edges and 254 peak alpha.
            assert im.size==(1920,1080) and alpha[0]==0 and alpha[1]>=(250 if path.name[:2] in ('07','08') else 255),path
            data['layers'][path.stem]=dict(bbox=im.getbbox(),alpha=alpha)
    assert len(data['layers'])==9
    (out/'space_checks.json').write_text(json.dumps(data,indent=2))
print(json.dumps(data))

