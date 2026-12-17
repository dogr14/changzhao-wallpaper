"""Keep V04 bit-for-bit outside the hand region. Audit the moving contact in 4K and the full preview."""
from pathlib import Path
import numpy as np, cv2 as cv,sys,os,json,shutil
from PIL import Image
root=Path(__file__).resolve().parents[1]
p=root/'05_render/preview'
v4=p/'shot03_gallery_v04'
v5=p/'shot03_gallery_v05'
work=root/'02_processed/shot03_hand_v05'
motion=json.loads((work/'motion.json').read_text())
def smooth(t):
    s=np.clip(t,0,1)
    return s*s*(3-2*s)
def frame(folder,i):
    return folder/f'f{i:04}.png'
def compose(i,kind='clip'):
    prev=frame(v4/kind,i);dst=frame(v5/kind,i)
    raw=frame(v5/('render_'+kind),i)
    raw.parent.mkdir(exist_ok=True)
    # Rerendered Blender PNGs include sample metadata. Preserve a separate raw copy before compositing.
    with Image.open(dst) as check:
        fresh=check.info.get('File','').endswith('shot03_grip_v05.blend')
    if fresh or not raw.exists():shutil.copy2(dst,raw)
    rec=motion[str(i)];scale=3 if kind=='key' else 1
    box=np.array(rec['box'])*scale
    (x0,y0),(x1,y1)=np.floor(box.min(0)).astype(int),np.ceil(box.max(0)).astype(int)
    w=1280*scale;h=720*scale
    pad=14*scale
    l,r=max(0,x0-pad),min(w,x1+pad)
    t,b=max(0,y0-pad),min(h,y1+pad)
    if r<=l or t>=b:
        shutil.copy2(prev,dst)
        return {'f':i,'delta_pixels':0,'outside':0}
    with Image.open(prev) as im:
        col=im.info.get('icc_profile');buf=np.array(im)
    with Image.open(raw) as im:
        assert im.size==(w,h)
        top=np.array(im.crop((l,t,r,b)))
    yy,xx=np.mgrid[t:b,l:r]
    # A feather beyond the projected bounds catches depth-of-field and shutter blur, with no new screen-space matte.
    fade=smooth(1-np.maximum.reduce([x0-xx,xx-x1,y0-yy,yy-y1])/pad)
    lower=buf[t:b,l:r]
    diff=(top.astype(np.float32)-lower)*fade[:,:,None]
    lower[:]=np.rint(lower+diff).astype(np.uint8)
    assert buf[:,:,3].min()==255
    # Camera-jitter diagnostics in the three-channel hand area.
    delta=np.abs(diff[:,:,:3]).max(2)
    changed=int((delta>2).sum())
    if not changed:
        shutil.copy2(prev,dst)
    else:
        tmp=dst.with_suffix('.tmp.png')
        Image.fromarray(buf).save(tmp,icc_profile=col,compress_level=3)
        os.replace(tmp,dst)
    check=cv.imread(str(dst),cv.IMREAD_UNCHANGED);src=cv.imread(str(prev),cv.IMREAD_UNCHANGED)
    d=cv.absdiff(check,src)
    d[t:b,l:r]=0
    out=int(d.max());assert out==0
    return dict(f=i,delta_pixels=changed,outside=out,roi=[int(z) for z in (l,t,r,b)])
def compare_key():
    key=compose(674,'key')
    pre=cv.imread(str(frame(v4/'key',674)))[1180:1820,1360:2160]
    post=cv.imread(str(frame(v5/'key',674)))[1180:1820,1360:2160]
    assert np.array_equal(pre,cv.imread(str(work/'grip_before.png')))
    cv.imwrite(str(v5/'hand_compare.png'),np.hstack([pre,post]))
    cv.imwrite(str(work/'grip_after.png'),post)
    return key
def analysis():
    for i in (*range(1,555),*range(746,781)):
        shutil.copy2(frame(v4/'clip',i),frame(v5/'clip',i))
    traces=[];comps=[];patches=[];samples=[];last=None;last_delta=None
    use=[577,592,606,618,635,651,674,699,713,724,730,734]
    for i in range(555,746):
        comps.append(compose(i))
        rec=motion[str(i)]
        x,y,z=rec['back'];u,v,q=rec['prop'];d=q-z
        if 575<=i<=737:
            x1,y1,_=rec['index'];x2,y2,_=rec['wrist']
            assert d>0 and x1<u<x2
            pix=cv.imread(str(frame(v5/'clip',i)))
            patch=cv.getRectSubPix(pix,(156,126),(x+19,y-6))
            if i in use:patches.append(cv.resize(patch,(335,270),interpolation=cv.INTER_CUBIC))
            delta=np.array([u-x,v-y])
            drift=0 if last_delta is None else float(np.linalg.norm(last_delta-delta))
            last_delta=delta
            skin=patch[39:66,45:67]
            if last is not None:samples.append((i,round(float(cv.absdiff(last,skin).mean()),3)))
            last=skin
            traces.append([i,round(d,6),round(drift,4)])
    # The final few frames include intentional post occlusion. Display those next to the visible frames.
    sheet=np.vstack([np.hstack(patches[k:k+4]) for k in range(0,len(patches),4)])
    cv.imwrite(str(v5/'motion_contact.png'),sheet)
    key=compare_key()
    active=[r['f'] for r in comps if r['delta_pixels']>0]
    assert sum(r['outside'] for r in comps)==0
    assert all(frame(v4/'clip',i).read_bytes()==frame(v5/'clip',i).read_bytes() for i in (*range(1,555),*range(746,781)))
    report=dict(composite=comps,key=key,changed=[min(active),max(active)],outside_max_delta=0,untouched_frames=589,
        measured=[575,737],depth_margin=min(r[1] for r in traces),max_relative_motion=max(traces,key=lambda r:r[2]),
        max_motion_in_hold=max([r for r in traces if 635<r[0]<=711],key=lambda r:r[2]),skin_motion=samples,
        sheet_frames=use,trace=traces)
    print('Active',report['changed'],'relative step',report['max_relative_motion'],'hold',report['max_motion_in_hold'],'largest changes',sorted(samples,key=lambda x:-x[1])[:6])
    (work/'composite_checks.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    if '--key' in sys.argv:print(compare_key())
    else:analysis()
