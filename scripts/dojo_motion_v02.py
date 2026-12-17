from pathlib import Path
import numpy as np,cv2 as cv,json,sys
cv.setNumThreads(4)
here=Path('05_render/preview')
out=here/'two_act_loop_v02'
base=here/'two_act_loop_v01'
def probe(name,file):
    rows=[]
    cap=cv.VideoCapture(str(file)) if file else None
    prev=None
    for f in range(1,481):
        if cap:
            ok,frame=cap.read()
            assert ok
            t=cap.get(cv.CAP_PROP_POS_MSEC)
            if f<240:continue
            g=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
        else:
            if f<240:continue
            g=cv.imread(str(base/f'clip/f{f:04}.png'),0);t=(f-1)*1000/30
        if prev is not None:
            p=cv.goodFeaturesToTrack(prev,800,.006,14)
            q,s,err=cv.calcOpticalFlowPyrLK(prev,g,p,None,winSize=(29,29),maxLevel=3)
            ok=(s.ravel()==1)&(err.ravel()<15)
            d=(q-p).reshape(-1,2)[ok]
            xy=p.reshape(-1,2)[ok]
            mat,_=cv.estimateAffinePartial2D(xy,xy+d,ransacReprojThreshold=.8) if len(d)>4 else (None,None)
            if mat is None:mat=np.array([[1.,0.,640],[0,1,360]])
            tx,ty=mat@np.array([640,360,1])-np.array([640,360])
            speed=np.percentile(np.linalg.norm(d,axis=1),[50,85]) if len(d) else [0,0]
            rows.append([f,t,float(cv.absdiff(g,prev).mean()),*speed,tx,ty,(mat[0,0]-1)*1000])
        prev=g
    rows=np.array(rows)
    np.savetxt(out/(name+'.csv'),rows,fmt='%.5f',delimiter=',',header='frame,time,mae,median,p85,dx,dy,scale')
    if cap:
        assert not cap.read()[0]
        print(name,np.percentile(np.diff(rows[:,1]),[0,50,100]))
if __name__=='__main__':
    if len(sys.argv)==1:
        probe('png',None);probe('v01',base/'two_act_loop_v01.mp4')
    else:probe('v02',out/'two_act_loop_v02.mp4')

