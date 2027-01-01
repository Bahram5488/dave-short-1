import json,re,subprocess,sys,numpy as np
from scipy.io import wavfile
from an import words,old
n=sys.argv[1]; SR=48000; D=old['dur']; W=words(n); O=old['words']; K=len(O)
subprocess.run(['ffmpeg','-v','error','-y','-i',n+'.mp3','-ac','1','-ar',str(SR),n+'.wav'],check=True); _,x=wavfile.read(n+'.wav'); x=x.astype(float)/32768
# sentence units
U=[];i=0
for k in range(K):
    if W[k][0][-1] in '.!?' and not W[k][0].endswith('...') or k==K-1: U.append((i,k)); i=k+1
# shorten long pauses inside sentences, track time map
def clip(a,b):
    parts=[];tm=[];pos=0; s=max(0,W[a][1]-.03)
    for k in range(a,b+1):
        nx=W[k+1][1] if k<b else None; tm.append(pos+W[k][1]-s-0 if k==a else None)
        if k<b and nx-W[k][2]>.22:
            e=W[k][2]+.11; parts.append((s,e)); s2=nx-.07; tm[-1]=tm[-1]; 
            parts[-1]=(s,e); pos+=e-s; s=s2
    e=min(W[b][2]+.10,(W[b+1][1]-.01)); parts.append((s,e))
    f=int(.008*SR); y=np.zeros(0); mp=[]
    for s,e in parts:
        c=x[int(s*SR):int(e*SR)].copy(); c[:f]*=np.linspace(0,1,f); c[-f:]*=np.linspace(1,0,f); mp.append((s,e,len(y)/SR)); y=np.r_[y,c]
    g=lambda t:next((o+t-s for s,e,o in mp if s-1e-6<=t<=e+1e-6),len(y)/SR)
    return y,[(W[k][0],g(W[k][1]),g(W[k][2])) for k in range(a,b+1)]
C=[clip(a,b) for a,b in U]; tot=sum(len(c[0]) for c in C)/SR
out=np.zeros(int(D*SR)); nw=[]; T0=[O[a][1] for a,b in U]+[D]
from scipy.optimize import minimize
L=np.array([len(c[0])/SR for c in C]); T=np.array(T0); m=len(L); G=.04
def unpack(p): st=np.r_[0,T[1:-1]+p[:m-1]]; r=np.exp(p[m-1:]); return st,r
def cost(p): st,r=unpack(p); return 3*np.sum((st-T[:-1])**2)+40*np.sum((np.log(r)-.10)**2)+30*np.sum(np.diff(np.log(r))**2)
def con(p): st,r=unpack(p); return np.r_[st[1:],D-.01]-(st+L/r)-G*np.r_[np.ones(m-1),0]
q=minimize(cost,np.r_[np.zeros(m-1),np.full(m,.15)],constraints={'type':'ineq','fun':con},method='SLSQP',options={'maxiter':500}); print(q.message); st,R=unpack(q.x)
out=np.zeros(int(D*SR)); nw=[]
for j,(y,w) in enumerate(C):
    wavfile.write('u.wav',SR,(y*32767).astype('int16')); subprocess.run(['ffmpeg','-v','error','-y','-i','u.wav','-af',f'rubberband=tempo={R[j]}:formant=preserved:pitchq=quality','-ar',str(SR),'u2.wav'],check=True)
    z=wavfile.read('u2.wav')[1].astype(float)/32768; i0=int(st[j]*SR); lost=max(0,len(z)-(len(out)-i0)); z=z[:len(out)-i0]; out[i0:i0+len(z)]+=z
    print(f'{T[j]:6.2f} shift={st[j]-T[j]:+.2f} x{R[j]:.2f} lost={lost/SR:.3f}',' '.join(k[0] for k in w)[:50]); nw+=[[k[0],round(st[j]+k[1]/R[j],3),round(st[j]+k[2]/R[j],3)] for k in w]
nw[0][1]=0.0
wavfile.write('fit.wav',SR,(out/max(1,abs(out).max())*32000).astype('int16'))
subprocess.run(['ffmpeg','-v','error','-y','-i','fit.wav','-af','loudnorm=I=-15:TP=-1.5','-ar','48000','-ac','1','vo.wav'],check=True)
json.dump({'dur':D,'beats':old['beats'],'words':nw},open('words.json','w'))
d=[n_[1]-o[1] for n_,o in zip(nw,O)]; print('max word shift vs old',max(d,key=abs),'mean',np.mean(np.abs(d))); print([ (q[0],round(v,2)) for q,v in zip(nw,d) if abs(v)>.45])
