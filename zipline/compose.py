"""python compose.py frames_dir out.mp4 [fps]: captions + synthesised sound effects + narration."""
import sys,os,json,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
H=os.path.dirname(os.path.abspath(__file__)); fr,out=sys.argv[1:3]; FPS=int(sys.argv[3]) if len(sys.argv)>3 else 24
W=json.load(open(H+'/words.json')); D=W['dur']; SR=48000; N=int(D*SR); rng=np.random.default_rng(1)
# ---------- sound ----------
mixb=np.zeros(N+SR*3)
def put(x,t,g): i=int(t*SR); x=x[:max(0,len(mixb)-i)]; mixb[i:i+len(x)]+=x*g
def noise(d,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),rng.normal(size=int(d*SR)))
def T(d): return np.arange(int(d*SR))/SR
def env(d,a,r): t=T(d); return np.minimum(1,t/a)*np.minimum(1,(d-t)/r).clip(0)
def tone(f,d,dec): t=T(d); f=np.broadcast_to(f,t.shape); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*dec)
def whoosh(d,lo=300,hi=2500): return noise(d,lo,hi)*np.sin(np.pi*T(d)/d)**2
def thud(f=70): return tone(f*np.exp(-T(.5)*6)+35,.5,9)+noise(.5,80,500)*np.exp(-T(.5)*25)*.8
def crash(): return noise(1.5,120,6000)*np.exp(-T(1.5)*3.5)+sum(np.r_[np.zeros(int(k*SR)),noise(.15,400,4000)*np.exp(-T(.15)*40)*.8,np.zeros(int(1.5*SR))][:int(1.5*SR)] for k in rng.uniform(.1,1.0,12))
def clack(f=1800): return (tone(f,.12,45)+tone(f*1.53,.12,60)*.6+noise(.12,1500,8000)*np.exp(-T(.12)*90))
def roll(d): t=T(d); return noise(d,500,3500)*(.6+.4*np.sin(2*np.pi*13*t))*env(d,.3,.3)
def fire(d): x=noise(d,200,1800)*.5; c=(rng.random(len(x))<.0006)*rng.normal(size=len(x))*14; return (x+sosfilt(butter(1,[900,7000],'band',fs=SR,output='sos'),c))*env(d,.15,.2)
def creak(d): t=T(d); return np.sign(np.sin(2*np.pi*np.cumsum(60+90*t/d+18*np.sin(t*9))/SR))*env(d,.3,.05)
def boing(d=1.1): t=T(d); return np.sin(2*np.pi*(170*t+9*np.sin(2*np.pi*9*t)*np.exp(-t*2)))*np.exp(-t*3.2)
def cheer(d):
    t=T(d); x=noise(d,500,2600)*.5
    for k in range(9): f=rng.uniform(420,900)*(1+.1*np.sin(2*np.pi*rng.uniform(3,6)*t+k)); x=x+sosfilt(butter(1,[700,2600],'band',fs=SR,output='sos'),np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)))*.16*(.5+.5*np.sin(2*np.pi*rng.uniform(1,2.5)*t+k*2))
    return x*env(d,.15,.35)
def birds():
    x=np.zeros(N)
    for s in np.arange(1,D-1,2.3):
        for j in range(rng.integers(2,5)):
            d=.09; t=T(d); f0=rng.uniform(2800,4200); y=np.sin(2*np.pi*np.cumsum(f0+900*np.sin(np.pi*t/d))/SR)*np.sin(np.pi*t/d); i=int((s+j*.13+rng.uniform(0,.6))*SR); x[i:i+len(y)]+=y*rng.uniform(.3,1)
    return x
put(noise(D,100,700)*(1),0,.006); put(birds(),0,.006)
for t in(.35,1.2,2.0): put(noise(.3,500,3000)*env(.3,.08,.15),t,.05)
put(whoosh(.9),2.95,.12); put(roll(3)*1,3.4,.05); put(noise(1.9,2500,9000)*env(1.9,1.2,.2),4.4,.035); put(fire(1.2),6.0,.16); put(whoosh(.6,200,1200),6.4,.1); put(noise(.6,800,7000)*np.exp(-T(.6)*8),7.04,.22)
put(noise(1.3,1200,6000)*env(1.3,.3,.3),7.6,.05); put(clack(),9.0,.1); put(clack(1400),9.95,.22); put(clack(1900),10.02,.12); put(roll(3.1),10.85,.10); put(whoosh(1.2),11.9,.05)
put(roll(3.9)*np.linspace(1,.25,int(3.9*SR)),14.05,.07); put(creak(1.6),15.3,.018); put(noise(2.1,70,260)*env(2.1,1.5,.3),17.4,.13); put(noise(.45,2500,6500)*env(.45,.05,.3),19.3,.04)
for f in(370,466): put(np.sign(tone(f,.35,0))*env(.35,.02,.05),19.75,.018)
put(tone(np.linspace(140,420,int(1.4*SR)),1.4,.4)*env(1.4,.2,.2),21.3,.03); put(creak(2.5),23.5,.035); put(crash(),26.05,.34); put(thud(),26.05,.4); put(boing(.5),26.95,.0)
for j in range(4): put(tone(900+200*j,.05,40),27.0+.12*j,.05)
put(noise(1.0,60,400)*env(1.0,.2,.2),27.95,.2); put(thud(60),28.6,.42); put(whoosh(1.9,300,1800),30.1,.05); put(noise(1.5,150,1200)*env(1.5,.1,.3),32.4,.10); put(thud(48),34.05,.35)
for j in range(7): put(clack(900+90*j),35.4+.27*j,.07)
put(whoosh(2.3,300,5000),38.1,.15); put(noise(1.4,600,6000)*np.linspace(0,1,int(1.4*SR))**2,39.02,.22); put(thud(85),40.42,.7); put(crash(),40.42,.42); put(clack(700),41.1,.07); put(clack(620),41.28,.05)
put(tone(np.linspace(700,260,int(.8*SR)),.8,1),41.55,.04); put(whoosh(.9),42.85,.07); put(clack(1100),43.72,.16)
put(roll(.72),44.13,.10); put(clack(600),44.82,.28); put(thud(90),44.82,.2); put(boing(1.6),44.9,.08); put(creak(1.2),45.6,.008); put(thud(80),48.2,.12)
put(clack(1700),50.0,.14); put(clack(2100),50.07,.1); put(thud(120),50.62,.3); put(clack(1000),50.62,.1); put(roll(1.0),51.25,.10); put(boing(.9),52.1,.05); put(cheer(1.5),51.95,.10); put(cheer(2.0),53.28,.07)
put(whoosh(.4),55.2,.06); put(noise(.3,500,3000)*env(.3,.08,.15),56.35,.05)
_,vo=wavfile.read(H+'/vo.wav'); vo=vo.astype(float)/32768; vo=vo.mean(1) if vo.ndim>1 else vo; vo=np.pad(vo,(0,max(0,N-len(vo))))[:N]
mixb[:SR*3]+=mixb[N:N+SR*3]*0   # nothing may ring past the loop point
m=vo+mixb[:N]*.9; f=int(.006*SR); m[:f]*=np.linspace(0,1,f); m[-f:]*=np.linspace(1,0,f); m=np.tanh(m*1.05)/np.tanh(1.05)*.95
wavfile.write(out+'.wav',SR,(m*32767).astype('int16'))
# ---------- picture ----------
font=ImageFont.truetype(H+'/Nunito-Black.ttf',92); small=ImageFont.truetype(H+'/Nunito-Black.ttf',40)
def caption(txt,fnt,sw):
    b=ImageDraw.Draw(Image.new('L',(1,1))).textbbox((0,0),txt,font=fnt,stroke_width=sw); im=Image.new('RGBA',(b[2]-b[0]+40,b[3]-b[1]+40)); o=(20-b[0],20-b[1]); sh=Image.new('RGBA',im.size); ImageDraw.Draw(sh).text((o[0],o[1]+5),txt,font=fnt,fill=(5,8,25,200),stroke_width=sw,stroke_fill=(5,8,25,200)); im=Image.alpha_composite(im,sh.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(im).text(o,txt,font=fnt,fill='white',stroke_width=sw,stroke_fill=(10,14,38)); return im
ws=W['words']; C=[caption(w.strip('.,!').capitalize(),font,10) for w,_,_ in ws]; note=caption("Don't try this at home",small,5)
files=sorted(f for f in os.listdir(fr) if f.endswith('.png') and '.tmp' not in f)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i',out+'.wav','-c:v','libx264','-preset','slow','-crf','20','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',str(D),out],stdin=subprocess.PIPE)
for f in files:
    n=int(f[1:6]); t=n/FPS; im=Image.open(os.path.join(fr,f)).convert('RGB').resize((1080,1920),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,45,2))
    i=max([k for k,w in enumerate(ws) if w[1]<=t+.02] or [0]); c=C[i]; a=t-ws[i][1]
    if a<.07: s=.86+.14*max(0,a)/.07; c=c.resize((int(c.width*s),int(c.height*s)),Image.LANCZOS)
    im.paste(c,(540-c.width//2,1075-c.height//2),c)
    if t<2.9: im.paste(note,(540-note.width//2,1560),note)
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); print('ok',len(files))
