import numpy as np,subprocess
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
sr=44100;D=32.6;N=int(sr*D);r=np.random.RandomState(1)
raw=subprocess.run(['ffmpeg','-v','error','-i','goat/vo.mp3','-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout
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

def tone(f,d,k=8,h=(1,.5,.25,.12)): 
    t=T(d);return sum(a*np.sin(2*np.pi*f*(i+1)*t)*np.exp(-t*k*(1+.5*i)) for i,a in enumerate(h))
def ding(): return np.r_[tone(1319,.09,10),tone(1976,.7,7)]
def popS(f=500): t=T(.13);return np.sin(2*np.pi*(f*t+f*5*t*t))*np.exp(-t*22)
def chomp(): t=T(.1);return (bp(nz(.1),700,4000)*np.exp(-t*45)+.5*np.sin(2*np.pi*170*t)*np.exp(-t*40))
def baa(f=330,d=.75):
    t=T(d);v=1+.045*np.sin(2*np.pi*9*t);ph=2*np.pi*np.cumsum(f*v*(1-.12*t/d))/sr
    x=np.sign(np.sin(ph))*.5+((ph/np.pi)%2-1);x=bp(x,500,1300)*1.1+bp(x,1900,3000)*.8
    return x*(.6+.4*np.sin(2*np.pi*9*t))*np.minimum(1,t*25)*np.minimum(1,(d-t)*9)
# happy ukulele loop, C G Am F at 124 bpm
b=60/124;ch=[(262,330,392,523),(247,294,392,494),(262,330,440,523),(262,349,440,523)];bs=[131,98,110,87.3]
t=0;i=0
while t<D-.1:
    q=(i//8)%4
    if not 26.65<t<27.44:
        if i%8 in(0,3,4,6,7):
            for k,f in enumerate(ch[q]): put(tone(f,.5,9),t+k*.011*(1 if i%2==0 else -1)+.04,.055,-.25)
        if i%4==0: put(tone(bs[q],.55,5,(1,.3)),t,.26)
        if i%4==2: put(bp(nz(.09),1500,7000)*np.exp(-T(.09)*45),t,.11,.2)
        if i%8 in(0,5): put(np.sin(2*np.pi*(55*T(.2)+4*(1-np.exp(-T(.2)*30))))*np.exp(-T(.2)*16),t,.4)
    t+=b/2;i+=1
for c in(2.29,6.04,8.56,13.61,15.3,18.32,20.2,22.15,25.57,28.89): put(whoosh(.3,400,3500),c-.05,.3)
put(baa(),.72,.3);put(popS(300),1.55,.6);put(ding(),1.62,.4)
for k in range(14): put(chomp(),2.55+k*.225,.33,r.rand()*.6-.3)
put(popS(),5.05,.5);put(tone(196,.35,6),7.55,.25);put(tone(147,.6,4),7.85,.28)
for k in range(9): put(bp(nz(.05),2000,6000)*np.exp(-T(.05)*50),7+k*.13,.05,.4)
for c in(10.29,11.19): put(popS(400),c,.45)
for c in(10.6,10.68,11.5,11.58): put(whoosh(.12,900,6000),c,.6)
put(ding(),12.7,.45);put(baa(360,.5),13.0,.2)
x=sum(baa(f,1.3)*0+bp(nz(1.3),300,1800)*.3 for f in(1,));put(x*np.sin(np.pi*T(1.3)/1.3),13.7,.35)
put(ding(),14.75,.4)
for k in range(8): put(chomp(),15.6+k*.3,.25)
t2=T(1.6);put(np.sin(2*np.pi*(900*t2-230*t2*t2))*np.minimum(1,(1.6-t2)*4)*.6,16.45,.16,.3)
for k in range(4): put(crack(.6)[:9000]*np.exp(-T(9000/sr)*18)[:9000],16.65+k*.38,.32)
put(tone(140,.4,6),17.1,.35)
for k in range(12): put(click(2200 if k%2 else 1600),18.45+k*.14,.18)
put(whoosh(.5,120,900),20.2,.6)
for k in range(11): put(popS(350+k*45),20.76+k*.115,.33,((k*3)%7-3)/5);put(baa(270+((k*53)%160),.4),21.0+k*.11,.1,((k*3)%7-3)/5)
for k in range(75): put(bp(nz(.07),120,900)*np.exp(-T(.07)*40),22.2+k*.044+r.rand()*.02,.5,r.rand()*1.2-.6)
for k in range(8): put(baa(260+r.rand()*170,.55),22.4+k*.38,.13,r.rand()*1.4-.7)
for k in range(3): put(tone(1568+k*200,.3,12),23.2+k*.7,.12)
for k in range(3): put(chomp(),26.05+k*.17,.35)
put(tone(98,.7,3),26.78,.4);put(tone(92,.6,3),27.1,.35)
for k in range(9): put(chomp(),27.62+k*.14,.42,(k%3-1)*.5);put(bp(nz(.12),500,2500)*np.exp(-T(.12)*20),27.65+k*.14,.18)
put(popS(420),28.15,.5);put(ding(),29.6,.35);put(whoosh(.35,300,3000),30.65,.4)
for k in range(12): put(tone(1200+r.rand()*1500,.25,16),30.8+k*.12,.07,r.rand()-.5)
put(crack(.4)[:8000]*np.exp(-T(8000/sr)*22)[:8000],31.3,.4);put(ding(),31.38,.45);put(baa(340,.8),31.75,.34)
# small room tail + duck under voice
ir=nz(.9)*np.exp(-T(.9)*6);ir/=np.sqrt((ir**2).sum());wet=np.stack([fftconvolve(L[:,c],ir)[:N] for c in(0,1)],1);mix=L+.22*wet
env=np.sqrt(np.maximum(0,lpf(vo**2,6)));env/=env.max();mix*=(1-.42*np.clip(env*2.2,0,1))[:,None]
out=mix*.62+vo[:,None]*.95
f=int(.01*sr);out[:f]*=np.linspace(0,1,f)[:,None];out[-f:]*=np.linspace(1,0,f)[:,None]
out=np.tanh(out*1.05);out/=abs(out).max()*1.06
wavfile.write('goat/mix.wav',sr,(out*32767).astype('i2'))
