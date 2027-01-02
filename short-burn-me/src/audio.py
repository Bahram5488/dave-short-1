"""Mix voice with synthesized wind/fire/sea/impact beds. No musical instruments."""
import numpy as np,soundfile as sf,subprocess,os
from scipy.signal import butter,sosfilt
from timeline import *
SR=44100; N=int((DUR)*SR); r=np.random.default_rng(1); T=np.arange(N)/SR
def bp(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
def n(): return r.normal(0,1,N)
def slow(f): 
    k=int(DUR*f)+3; return np.interp(T*f,np.arange(k),r.random(k))
def nm(x): return x/np.abs(x).max()
wind=nm(bp(n(),120,480)*(.3+.9*slow(.8))+bp(n(),500,1100)*slow(1.1)**2*.5)
gust=nm(bp(n(),200,2600)*(.3+slow(2.5)))
fire=nm(bp(n(),60,500)*(.6+.4*slow(6)))*.5
for s in r.integers(0,N-2000,int(DUR*16)): fire[s:s+900]+=r.normal(0,1,900)*np.exp(-np.arange(900)/r.uniform(30,160))*r.uniform(.1,.7)
sea=nm(bp(n(),80,1400)*(.25+.75*(.5+.5*np.sin(T*1.5))**2))
rain=nm(bp(n(),1500,9000)); deep=nm(bp(n(),35,90))
def env(a,b,fi=.15,fo=.3): return np.clip(np.minimum((T-a)/fi,(b-T)/fo),0,1)
S={s[0]:(s[1],(SHOTS[i+1][1] if i+1<len(SHOTS) else DUR)) for i,s in enumerate(SHOTS)}
m=wind*.10+deep*.10
for i,g in(('02',.30),('09',.32),('10',.14)): m+=gust*env(*S[i])*g
for i,g in(('01',.10),('03',.08),('04',.06),('05',.08),('06',.08),('03b',.08),('07',.26),('08',.48)): m+=fire*env(*S[i])*g
for i,g in(('10',.34),('13',.34)): m+=sea*env(*S[i])*g
m+=rain*env(*S['19'],.4,.5)*.11
def add(x,t,g):
    a=int(t*SR); b=min(N,a+len(x)); m[a:b]+=x[:b-a]*g
def boom(d=2.4,f=46): 
    t=np.arange(int(d*SR))/SR; return np.sin(2*np.pi*(f*t+14*(1-np.exp(-t*9))/9*1.5))*np.exp(-t*2.1)
for i,g in(('02',.35),('06b',.45),('08',.5),('15',.6),('18',.5)): add(boom(),S[i][0],g)
t=S['06'][0]
while t<S['06b'][1]-.3: add(boom(.35,58),t,.34); add(boom(.3,52),t+.22,.22); t+=.92
a,b=S['12'][0],S['14'][1]; k=np.clip((T-a)/(b-a),0,1)*(T<b); m+=nm(bp(n(),900,7000))*k**2.2*.42*env(a,b,.1,.05)   # grains gathering
hush=1-.85*env(S['14'][1]+.05,S['18'][0],.1,.3); m*=hush; 
add(boom(),S['15'][0],.5)
v=np.zeros(N)
for i in L:
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{A}/{i}.mp3','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout,np.float32)
    s=int(L[i]['t']*SR); e=min(N,s+len(x)); v[s:e]+=x[:e-s]
en=np.convolve(np.abs(v)[::100],np.ones(60)/60,'same').repeat(100); en=np.pad(en,(0,max(0,N-len(en))))[:N]
m*=1-.5*np.clip(en/.08,0,1)
ir=np.exp(-np.arange(int(1.1*SR))/SR*5)*r.normal(0,1,int(1.1*SR)); ir/=np.sqrt((ir**2).sum())
wet=np.fft.irfft(np.fft.rfft(v,2*N)*np.fft.rfft(ir,2*N))[:N]
o=v+wet*.05+m*.62; o*=.9/np.abs(o).max(); f=int(.04*SR); o[-f:]*=np.linspace(1,0,f)
sf.write('/root/gen/mix.wav',np.stack([o,o],1),SR)
