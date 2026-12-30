import numpy as np,subprocess
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
sr=44100;D=34.2;N=int(sr*D);r=np.random.RandomState(1)
raw=subprocess.run(['ffmpeg','-v','error','-i','vo.mp3','-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout
vo=np.frombuffer(raw,'f4').copy();vo=np.r_[vo,np.zeros(max(0,N-len(vo)))][:N];vo/=abs(vo).max()
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],'band',fs=sr,output='sos'),x)
def lpf(x,b,o=2): return sosfilt(butter(o,b,'low',fs=sr,output='sos'),x)
L=np.zeros((N,2))
def put(x,t,g=1,pan=0):
    i=int(t*sr);x=x[:max(0,N-i)];L[i:i+len(x),0]+=x*g*(1-max(0,pan));L[i:i+len(x),1]+=x*g*(1+min(0,pan))
def T(d): return np.arange(int(d*sr))/sr
def nz(d): return r.randn(int(d*sr))
def crack(big=1):
    t=T(.9);x=nz(.9)*np.exp(-t*90)*1.2+bp(nz(.9),300,3500)*np.exp(-t*16)*1.1+np.sin(2*np.pi*(45*t+60*(1-np.exp(-t*18))/18*2))*np.exp(-t*6)*1.1*big
    return np.tanh(x*1.6)
def whoosh(d,a=300,b=2500,pk=.6):
    t=T(d)/d;e=np.where(t<pk,(t/pk)**2,((1-t)/(1-pk))**1.5);return bp(nz(d),a,b)*e
def bubs(d,n,lo=400,hi=1400):
    x=np.zeros(int(d*sr))
    for _ in range(n):
        q=T(.05+.06*r.rand());f=lo+(hi-lo)*r.rand();s=np.sin(2*np.pi*(f*q+f*4*q*q))*np.exp(-q*45)*r.rand();i=r.randint(0,max(1,len(x)-len(q)));x[i:i+len(q)]+=s
    return x
def click(f=1800): t=T(.08);return (np.sin(2*np.pi*f*t)*np.exp(-t*90)+nz(.08)*np.exp(-t*200)*.6)
# underwater bed
bed=lpf(nz(D),260)*.5;put(bed/abs(bed).max(),0,.09);put(bubs(D,70),0,.035,.3)
# music: low pulsing tension bass + plucks, in A minor, 110bpm
beat=60/110;notes=[55,55,65.41,49];t=0;i=0
while t<D-.05:
    stop=9.3<t<10.17 or 20.9<t<21.6
    if not stop:
        q=T(beat*.95);f=notes[(i//8)%4];x=np.tanh(2*np.sin(2*np.pi*f*q))*np.exp(-q*5);put(lpf(x,420),t,.17)
        if i%2: put(click(5200)*.5,t,.05,.2)
        s=T(.5);f2=f*4*[1,1.5,1.2,2][i%4]*(1 if notes[(i//8)%4]!=65.41 else [1,1,1.04167,1][i%4]);put(np.sin(2*np.pi*f2*s+1.2*np.sin(2*np.pi*f2*2*s))*np.exp(-s*8),t+beat/2,.045,-.3)
    t+=beat;i+=1
# SFX
put(whoosh(.5),1.45,.5);put(whoosh(.7,200,1200),1.75,.45)
for tt in(2.75,3.1): put(np.sin(2*np.pi*130*T(.12))*np.exp(-T(.12)*35),tt,.5)
put(whoosh(.35),3.5,.4)
for k in range(7): put(click(900+130*k),6.1+k*.125,.32)
put(click(500),7.02,.7)
rise=whoosh(1.0,500,5000,.98);put(rise,9.17,.35)
put(crack(),10.2,.95);put(whoosh(1.9,250,3000,.12),10.22,.7);put(bubs(2,60),10.3,.18)
put(whoosh(1.6,300,4000,.6),12.2,.5,.4)
put(whoosh(.3),14.15,.3);put(bubs(1.6,40),16.4,.2)
q=T(1.3);put(np.sin(2*np.pi*(90*q+70*q*q))*np.sin(np.pi*q/1.3),16.5,.22)
put(whoosh(.85,200,6000,.95),18.6,.8);q=T(2.0);put((np.sin(2*np.pi*(180*q+60*q*q))+.6*np.sin(2*np.pi*(271*q+90*q*q)))*(q/2.0)**1.2*(1+.4*np.sin(2*np.pi*17*q)),19.45,.13);put(np.sin(2*np.pi*48*T(.8))*np.exp(-T(.8)*5),19.4,.5)
put(crack(1.3),21.62,1.0);put(crack(.8),21.68,.35,.5);put(bubs(1.4,60),21.8,.18)
q=T(.35);put(np.sin(2*np.pi*(700*q-800*q*q))*np.exp(-q*7),23.78,.3);put(np.sin(2*np.pi*75*T(.3))*np.exp(-T(.3)*14),23.75,.7);put(bubs(1.6,22,500,900),24.1,.2)
for k in range(95):  # colony crackle
    tt=25.8+r.rand()*5.6;put(crack(.2)[:4000]*np.exp(-T(4000/sr)*60)[:4000],tt,(.05+.2*r.rand()**2),r.rand()*1.6-.8)
for tt in(28.4,30.0):
    q=T(1.4);put(np.sin(2*np.pi*1050*q)*np.exp(-q*3.2),tt,.13)
q=T(3.4);put(lpf(np.sign(np.sin(2*np.pi*38*q))*(.6+.4*np.sin(2*np.pi*3.2*q)),160)*np.sin(np.pi*q/3.4),28.1,.35)
put(whoosh(.4),31.4,.35);put(bubs(2.4,26,500,1100),31.8,.18)
# small room tail + duck under voice
ir=nz(.9)*np.exp(-T(.9)*6);ir/=np.sqrt((ir**2).sum());wet=np.stack([fftconvolve(L[:,c],ir)[:N] for c in(0,1)],1);mix=L+.22*wet
env=np.sqrt(np.maximum(0,lpf(vo**2,6)));env/=env.max();mix*=(1-.42*np.clip(env*2.2,0,1))[:,None]
out=mix*.62+vo[:,None]*.95
f=int(.01*sr);out[:f]*=np.linspace(0,1,f)[:,None];out[-f:]*=np.linspace(1,0,f)[:,None]
out=np.tanh(out*1.05);out/=abs(out).max()*1.06
wavfile.write('mix.wav',sr,(out*32767).astype('i2'))
