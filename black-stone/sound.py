import json,re,subprocess,numpy as np
from tts import L
from scipy.signal import butter,sosfilt,fftconvolve
SR=44100;T=80.0;N=int(SR*T);G=[.9,.6,.9,1.1,.5,1.0,.9,1.0,1.1,1.2,.9,.9,0]
raw=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','voice.mp3','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout,'f4')
a=json.load(open('align.json'));say=" \n\n".join(L).replace("Qarmatians","Karmatians");S,E=a['character_start_times_seconds'],a['character_end_times_seconds']
# every sentence is pinned to the start time its shot was cut to
PIN=json.load(open('pins.json'));vo=np.zeros(N+SR*3);W=[];lines=[];p=0;U=[]
for i,l in enumerate(L):
    l2=l.replace("Qarmatians","Karmatians");k=say.index(l2,p);p=k+len(l2)
    for m in re.finditer(r'\S.*?(?<!\.\.)[.:](?=\s|$)',l2):
        U.append((k+m.start(),k+m.end(),i))
assert len(U)==len(PIN),(len(U),len(PIN))
# the shots were built around PIN; NEW is where this narrator says each sentence. M() maps old times to new ones.
env2=np.convolve(raw**2,np.ones(882)/882,'same')
def quiet(a,b):
    i,j=int(max(0,a)*SR),int(b*SR);return (i+int(np.argmin(env2[i:j])))/SR
cutp=[0]+[quiet(E[U[n-1][1]-1]-.10,S[U[n][0]]+.06) for n in range(1,len(U))]+[len(raw)/SR]
NEW=[];end=0
for n,(k,q,i) in enumerate(U):
    s,e=S[k],E[q-1];at=0 if n==0 else end+(.27 if U[n-1][2]==i else .47);NEW.append(at);sh=at-s;end=at+e-s
    seg=raw[int(cutp[n]*SR):int(cutp[n+1]*SR)].copy();f=int(.006*SR);seg[-f:]*=np.linspace(1,0,f)
    if n:seg[:f]*=np.linspace(0,1,f)
    j=max(0,int((cutp[n]+sh)*SR));vo=np.pad(vo,(0,max(0,j+len(seg)-len(vo))));vo[j:j+len(seg)]+=seg;lines.append((at,end))
    for m in re.finditer(r'\S+',say[k:q]):W.append((S[k+m.start()]+sh,E[k+m.end()-1]+sh,m.group().replace("Karmatians","Qarmatians"),i))
T=round((end+1.3)*24)/24;N=int(SR*T)
back=[w for w in W if w[2]=='back.' and w[3]==8][0]
pts=sorted([q for n,q in enumerate(zip(PIN,NEW)) if n!=1]+[(2.6,NEW[1]-.05),(48.6,back[1]+.02),(80.0,T)]);M=lambda x:np.interp(x,[p[0] for p in pts],[p[1] for p in pts])
json.dump({'pts':pts,'T':T},open('timing.json','w'))
vo=np.pad(vo,(0,max(0,N-len(vo))))[:N];json.dump(W,open('words.json','w'));print('length',round(T,2),[tuple(round(x,2) for x in q) for q in lines])
rng=np.random.default_rng(1);t=np.arange(N)/SR
def bp(x,lo,hi):return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
def lfo(f,ph=0):return .5+.5*np.sin(2*np.pi*f*t+ph)
st=np.zeros((2,N))
for c in(0,1):
    n=rng.normal(size=N);st[c]=.055*bp(n,90,380)*(.45+.55*lfo(.11,c)*lfo(.07,1+c))+.02*bp(n,500,1300)*lfo(.17,2+c)**2
def env(a,b,f=.35):
    a,b=M(a),M(b);return np.clip((t-a)/f,0,1)*np.clip((b-t)/f,0,1)
drone=sum(np.sin(2*np.pi*f*t+p)*w for f,p,w in((41,0,1),(41.4,1,1),(61.5,2,.5)));st+=.035*drone*(env(0,6,1.)+env(11,33,1.5)+.6*env(39.5,60,2)+.5*env(68,80,2))
def add(at,x,g,pan=0):
    i=int(M(at)*SR);x=x[:max(0,N-i)];st[0,i:i+len(x)]+=x*g*(1-pan);st[1,i:i+len(x)]+=x*g*(1+pan)
def thud(f0,f1,d,ns=.3):
    q=np.arange(int(d*SR))/SR;f=f1+(f0-f1)*np.exp(-q*18);return (np.sin(2*np.pi*np.cumsum(f)/SR)+ns*bp(rng.normal(size=len(q)),80,900)*np.exp(-q*14))*np.exp(-q*5/d)
# hooves
for a0,b0,r,g in((0,2.6,17,.10),(11.0,14.6,13,.05),(14.6,18.6,7,.06),(18.6,21.3,15,.09)):
    x=a0
    while x<b0: add(x,thud(rng.uniform(85,130),48,.16,.6),g*rng.uniform(.3,1),rng.uniform(-.6,.6));x+=rng.exponential(1/r)
rumble=bp(rng.normal(size=N),25,75);st+=.35*rumble*(env(0,2.7)+.6*env(11,18.6)+env(18.6,21.4))
def murmur(a,b,g):
    x=np.zeros(N)
    for k in range(9):x+=bp(rng.normal(size=N),180+60*k,260+75*k)*lfo(rng.uniform(.7,2.4),rng.uniform(0,6))**2
    st[:]+=g*x*env(a,b,.5)
murmur(6,11,.035);murmur(33.6,36.7,.03);murmur(65.3,68.6,.025);murmur(74.6,80,.035)
for at in(2.6,21.3,45.6):add(at,thud(95,30,1.8,.15),.33)
for x in np.arange(21.7,24.0,.21):
    q=np.arange(int(.18*SR))/SR;add(x+rng.uniform(-.05,.05),bp(rng.normal(size=len(q)),700,3200)*np.exp(-q*28),.22,rng.uniform(-.3,.3))
add(22.7,bp(rng.normal(size=int(1.5*SR)),120,700)*np.hanning(int(1.5*SR)),.35)
x=np.concatenate([thud(120,38,.9,.9)]);add(48.6,x,.75);add(48.6,bp(rng.normal(size=SR),200,1500)*np.exp(-np.arange(SR)/SR*9),.18)
w=int(.8*SR);add(47.8,bp(rng.normal(size=w),300,1400)*np.linspace(0,1,w)**2,.10)
ir=rng.normal(size=int(1.6*SR))*np.exp(-np.arange(int(1.6*SR))/SR*4.2);ir/=np.sqrt((ir**2).sum());m=env(45.6,59.2,.2)
wet=fftconvolve(vo*env(54.8,59.3,.1),ir)[:N];st+=.16*wet
from numpy.lib.stride_tricks import sliding_window_view
e=np.sqrt(np.convolve(vo**2,np.ones(4410)/4410,'same'));duck=1-.45*np.clip(e/.06,0,1);v=vo/np.abs(vo).max()*.8
mix=np.stack([v,v])+st*duck;mix*=np.clip((T-t)/.7,0,1);mix=np.tanh(mix*1.05)
(mix.T.astype('f4')).tofile('mix.f32');subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','mix.f32','-af','loudnorm=I=-14:TP=-1.5:LRA=11','-ar','48000','mix.wav'],check=True)
rms=lambda x:round(float(20*np.log10(np.sqrt((x**2).mean())+1e-9)),1);print('voice',rms(v),'bed',rms(st*duck))
