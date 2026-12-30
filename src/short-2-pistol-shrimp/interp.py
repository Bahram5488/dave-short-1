import cv2,os,numpy as np
from post import shot,B,N
from multiprocessing import Pool
g=np.mgrid[0:960,0:540].astype('f4');X,Y=g[1],g[0]
def one(i):
    a,b,o=(f'{B}{d}/{j:04d}.png' for d,j in(('raw',i-1),('raw',i+1),('interp',i)))
    if os.path.exists(f'{B}raw/{i:04d}.png') or not os.path.exists(b) or shot(i-1)!=shot(i+1): return
    A,C=cv2.imread(a),cv2.imread(b);ga,gc=(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY) for q in(A,C))
    d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);f=d.calc(ga,gc,None);r=d.calc(gc,ga,None)
    w=lambda I,fl:cv2.remap(I,X-.5*fl[...,0],Y-.5*fl[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    cv2.imwrite(o,cv2.addWeighted(w(A,f),.5,w(C,r),.5,0))
if __name__=='__main__':
    os.makedirs(B+'interp',exist_ok=True)
    with Pool(4) as p:p.map(one,range(1,N-1,2))
