import numpy as np, json, wave, subprocess, sys
sys.argv=['x']; SR=48000
TL=json.load(open('tl.json')); WD=TL['words']; LN=TL['lines']; TOT=TL['total']; I=[0]
for l in LN: I.append(I[-1]+len(l[2].split()))
def W(l,w,n=0): return [x for x in WD[I[l-1]:I[l]] if x[0].lower().strip('.,!?')==w][n][1]
S_=lambda l:LN[l-1][0]; E_=lambda l:LN[l-1][1]
N=int(TOT*SR); mix=np.zeros(N+SR*3); rs=np.random.RandomState(1)
def bp(x,lo,hi):
    F=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); F*=1/(1+(lo/np.maximum(f,1))**4)/(1+(f/hi)**4); return np.fft.irfft(F,len(x))
def noise(d,lo,hi): x=bp(rs.normal(size=int(d*SR)),lo,hi); return x/np.abs(x).max()
def env(n,a,r): t=np.arange(n)/SR; d=n/SR; return np.clip(t/a,0,1)*np.clip((d-t)/r,0,1)
def add(x,t,g): i=int(max(0,t)*SR); j=min(len(mix),i+len(x)); mix[i:j]+=x[:j-i]*g
def whoosh(d=.6): n=int(d*SR); t=np.arange(n)/n; a=noise(d,300,1200); b=noise(d,1200,5000); return (a*(1-t)+b*t)*np.sin(np.pi*t)**2
def splash(d=1.3): n=int(d*SR); t=np.arange(n)/SR; return noise(d,350,6500)*np.exp(-t*4.5)*np.clip(t/.008,0,1)+.7*np.sin(2*np.pi*(95*t-25*t*t))*np.exp(-t*12)
def pop(f=420): t=np.arange(int(.12*SR))/SR; return np.sin(2*np.pi*(f*t+f*3*t*t))*np.exp(-t*32)
def thud(): t=np.arange(int(.4*SR))/SR; return np.sin(2*np.pi*(85*t-60*t*t))*np.exp(-t*11)+.25*noise(.4,80,900)*np.exp(-t*25)
def bubble(f): t=np.arange(int(.09*SR))/SR; return np.sin(2*np.pi*(f*t+f*4*t*t))*np.exp(-t*35)
def water(d): n=int(d*SR); m=1+.35*np.interp(np.arange(n)/SR,np.arange(0,d+1,.07),rs.normal(size=len(np.arange(0,d+1,.07)))); return noise(d,500,3800)*m*env(n,.25,.3)
def ding(f=1320): t=np.arange(int(.7*SR))/SR; return (np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*2*f*t))*np.exp(-t*7)
def boing(): t=np.arange(int(.5*SR))/SR; return np.sin(2*np.pi*(210*t+14*np.sin(2*np.pi*9*t)/9))*np.exp(-t*6)
def squeak(d=.8): n=int(d*SR); t=np.arange(n)/SR; f=650+120*np.sin(2*np.pi*7*t)-260*t/d; return (np.sin(2*np.pi*np.cumsum(f)/SR)*.5+.5*noise(d,900,2600))*env(n,.03,.25)
def sizzle(d): return noise(d,2500,9000)*env(int(d*SR),.1,.2)
def motor(d): t=np.arange(int(d*SR))/SR; return (np.sin(2*np.pi*58*t)+.5*np.sign(np.sin(2*np.pi*116*t))*.4+.15*noise(d,200,900))*env(len(t),.4,.3)
# cues
add(whoosh(.75),0,.30); add(whoosh(.45),W(1,'jump')-.3,.25); add(squeak(1.1),W(2,'grabs')-.1,.16); add(boing(),W(2,'halfway')+.15,.22); add(sizzle(1.4),W(2,'and')+.2,.16)
n=.0
for k in range(4): add(pop(210-14*k),E_(2)+.15+k*.16,.16)
add(water(S_(4)-S_(3)),S_(3)+.1,.13); add(whoosh(.9),W(3,'and',1),.38)
for k in range(8): add(pop(300+45*k),S_(4)+.1+k*.19,.22)
add(water(E_(6)-W(4,'but')),W(4,'but'),.10); add(whoosh(.8),W(4,'and',1)+.1,.42); add(boing(),S_(5)+.55,.2); add(whoosh(1.5),W(5,'now')+.2,.28)
h=W(6,'hit')+.02; add(splash(.9),h,.40); add(thud(),h,.8); [add(ding(1500+200*k),h+.25+.13*k,.07) for k in range(4)]
for k in range(5): add(thud(),S_(7)-.05+.2*k,.28); add(noise(.16,300,2500)*env(int(.16*SR),.01,.12),S_(7)+.2*k,.12)
add(water(1.1),S_(7)+.9,.16); c=W(7,'deep',1)-.06+.73; add(splash(1.6),c,.55)
for k in range(16): add(bubble(rs.uniform(260,620)),c+.35+k*.085+rs.uniform(0,.05),.12)
add(water(S_(9)-S_(8)),S_(8),.22); p=W(9,'pump')-.01; add(whoosh(.35),p-.3,.2); add(thud(),p,.9); add(motor(S_(12)-p),p+.2,.035)
for k in range(14): add(bubble(300+30*(k%6)),W(9,'it')+.05+k*.1,.10)
add(whoosh(1.3),W(9,'and'),.2); add(water(2.5),W(9,'the',2),.12); add(splash(1.),W(9,'the',2)+1.75,.28)
add(boing()[::1],S_(10)+.5,.14); [add(bubble(170+20*k),S_(10)+.7+.14*k,.18) for k in range(8)]
add(pop(500),S_(11),.2); add(noise(2.0,1800,6000)*env(2*SR,.3,.5),S_(11)+.3,.04)
kl=W(11,'kill')-.1; [add(pop(700+60*k),kl+.045*k+.05,.20) for k in range(13)]; add(ding(1760),E_(11)-.1,.14); add(ding(2217),E_(11)+.02,.12)
add(splash(1.),S_(12)+.9,.25); add(water(3.),S_(12),.08); add(pop(250),W(12,'even'),.25); add(ding(1560),W(13,'well')-.05,.12)
mix=mix[:N]
v=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','vo.wav','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout,np.float32); v=np.pad(v,(0,max(0,N-len(v))))[:N]
e=np.convolve(np.abs(v),np.ones(4800)/4800,'same'); duck=1-.45*np.clip(e/.05,0,1); out=v+mix*duck*.9
out=np.tanh(out*1.05)/1.05; out/=max(1,np.abs(out).max()/.95)
w=wave.open('mix.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype(np.int16).tobytes()); w.close()
print(len(out)/SR, 'voice rms',np.sqrt((v**2).mean()),'fx rms',np.sqrt(((mix*duck*.9)**2).mean()))
