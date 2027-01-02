"""Photoreal stills -> moving shots: depth parallax, local motion, particles, captions.
usage: render.py IMGDIR OUT.mp4 START END [scale] """
import sys,os,cv2,numpy as np,subprocess
from PIL import Image,ImageDraw,ImageFont
from timeline import *
cv2.setNumThreads(1)
IMG,OUT,F0,F1=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); FPS=30; WD,HT=1080,1920
font=ImageFont.truetype('/root/gen/bg.ttf',88); small=ImageFont.truetype('/root/gen/bg.ttf',34)
yy,xx=np.mgrid[0:HT,0:WD].astype(np.float32); cx,cy=WD/2,HT/2
vig=1-.42*np.clip(((xx-cx)/cx)**2*.55+((yy-cy)/cy)**2*.6,0,1)
rng=np.random.default_rng(3)
def noise(n,w,h,s):
    r=np.random.default_rng(s); o=np.zeros((h,w),np.float32)
    for k in range(4):
        m=n*2**k; o+=cv2.resize(np.pad(r.random((m,m),np.float32),((0,1),(0,1)),mode='wrap'),(w,h),interpolation=cv2.INTER_CUBIC)/2**k
    o-=o.min(); return o/o.max()
FOG=noise(3,WD*2,HT,1); N1=noise(9,WD,HT*2,2); N2=noise(9,WD,HT*2,5)
GR=[cv2.GaussianBlur(rng.normal(0,1,(HT,WD)).astype(np.float32),(0,0),.8)*5.5 for _ in range(6)]
def roll(n,dx,dy,w=WD,h=HT):
    H,W_=n.shape; y=int(dy)%H; x=int(dx)%W_
    return np.take(np.take(n,np.arange(y,y+h)%H,0),np.arange(x,x+w)%W_,1)
cache={}
def load(i):
    if i in cache: return cache[i]
    cache.clear(); im=cv2.imread(f'{IMG}/{i}.png'); h,w=im.shape[:2]; d=cv2.imread(f'{IMG}/{i}.depth.png',0).astype(np.float32)/255
    s=max(WD/w,HT/h); W2,H2=round(w*s),round(h*s)
    im=cv2.resize(im,(W2,H2),interpolation=cv2.INTER_LANCZOS4); d=cv2.resize(d,(W2,H2))
    a,b=(W2-WD)//2,(H2-HT)//2; im=im[b:b+HT,a:a+WD].copy(); d=d[b:b+HT,a:a+WD]
    d=cv2.GaussianBlur(cv2.dilate(d,np.ones((9,9))),(0,0),7)
    f=im.astype(np.float32); B,G,R=cv2.split(f)
    hot=np.clip((R-170)/60,0,1)*np.clip((R-B-50)/60,0,1); hot=cv2.GaussianBlur(hot,(0,0),9)   # flames
    warm=cv2.GaussianBlur(np.clip((R-B)/120,0,1)*np.clip(R/160,0,1),(0,0),60)
    cache[i]=(im,d,hot,warm); return cache[i]
def parts(n,seed): return np.random.default_rng(seed).random((n,6)).astype(np.float32)
def dots(img,P,t,kind):
    lay=np.zeros((HT//2,WD//2,3),np.float32)
    for a,b,c,d,e,f in P:
        z=.35+c*c*1.3
        if kind=='ash':   x=(a*1.3-(-t*(.55+.6*c)))%1.3-.15; y=(b+.04*np.sin(t*2+d*9)+t*.03)%1; col=(150,160,172); ln=(26*z,3)
        elif kind=='ember': y=1-((b+t*(.16+.25*c))%1.05); x=a+.05*np.sin(t*2.2+d*9+y*6); col=(40,130,255); ln=(0,-5*z)
        elif kind=='rise': y=1.05-((b+t*(.10+.28*c))%1.1); x=a+.025*np.sin(t*1.5+d*9); col=(110,190,255); ln=(0,-4*z)
        elif kind=='rain': y=(b+t*(1.5+c*.6))%1.1-.05; x=(a+.05*y)%1; col=(190,190,190); ln=(1.5,26*z)
        elif kind=='vortex':
            r=(1-((b+t*(.30+.3*c))%1))**1.3; th=a*6.28+t*1.6+(1-r)*4; x=.5+.75*r*np.cos(th); y=.5+.55*r*np.sin(th); col=(120,200,255); ln=(-9*z*np.sin(th),9*z*np.cos(th))
        else: y=(b-t*.015*(1+c))%1; x=(a+.02*np.sin(t*.5+d*9)+t*.008)%1; col=(150,175,200); ln=(0,0)
        k=(.35+.65*e)*(.6+.4*np.sin(t*5+f*9)); p=(x*WD/2,y*HT/2)
        q=lambda v:(int(v[0]*8),int(v[1]*8))
        cv2.line(lay,q(p),q((p[0]+ln[0]/2,p[1]+ln[1]/2)),tuple(float(v*k) for v in col),max(1,int(1.5*z)),cv2.LINE_AA,3)
    lay=lay+cv2.GaussianBlur(lay,(0,0),4)*1.2
    return img+cv2.resize(lay,(WD,HT))
CF={}
def cap(t):
    for k,g in enumerate(CAPS):
        end=min(g[-1][2]+.28,CAPS[k+1][0][1]) if k+1<len(CAPS) else g[-1][2]+.15
        if g[0][1]-.03<=t<end:
            a=max([j for j,x in enumerate(g) if t>=x[1]-.03] or [0])
            if (k,a) not in CF:
                im=Image.new('RGBA',(WD,190)); d=ImageDraw.Draw(im); ws=[x[0].replace('...','…') for x in g]; sp=22
                f=font; tot=sum(d.textlength(w,font=f) for w in ws)+sp*(len(ws)-1)
                if tot>900: f=ImageFont.truetype('/root/gen/bg.ttf',int(88*900/tot)); tot=sum(d.textlength(w,font=f) for w in ws)+sp*(len(ws)-1)
                x=(WD-tot)/2
                for j,w in enumerate(ws):
                    d.text((x,95),w,font=f,fill=(255,213,74) if j==a else (255,250,238),stroke_width=11,stroke_fill=(18,12,22),anchor='lm'); x+=d.textlength(w,font=f)+sp
                CF[(k,a)]=np.array(im).astype(np.float32)
            return CF[(k,a)]
def chip():
    im=Image.new('RGBA',(WD,70)); d=ImageDraw.Draw(im); d.text((WD/2,35),'Sahih al-Bukhari 3481  ·  Sahih Muslim 2756',font=small,fill=(255,250,238),stroke_width=5,stroke_fill=(18,12,22),anchor='mm'); return np.array(im).astype(np.float32)
CHIP=chip()
def over(img,o,y,al=1):
    a=o[...,3:]/255*al; h=o.shape[0]; img[y:y+h]=img[y:y+h]*(1-a)+o[...,2::-1]*a
def shot(k,t):
    i,s,fx,(z0,z1,px,py)=SHOTS[k]; e=SHOTS[k+1][1] if k+1<len(SHOTS) else DUR; u=(t-s)/(e-s); tl=t-s
    im,d,hot,warm=load(i); z=z0+(z1-z0)*u; dd=d-.35
    sway=np.sin(t*.9)*2
    zz=z*(1+dd*.07*(u+.25)); ox=(u-.5)*px+sway; oy=(u-.5)*py+np.cos(t*.7)*2
    mx=(xx-cx)/zz+cx+ox*(.4+1.5*d); my=(yy-cy)/zz+cy+oy*(.4+1.5*d)
    if fx in('lamp','torch','fire','bigfire','dread'):
        amp={'bigfire':20,'fire':11}.get(fx,5); sp=520 if fx=='bigfire' else 330
        h=cv2.remap(hot,mx,my,cv2.INTER_LINEAR)
        mx=mx+(roll(N1,0,t*sp)-.5)*2*amp*h; my=my+(roll(N2,0,t*sp*1.2)-.5)*2.4*amp*h
    if fx in('sea','searise'):
        m=np.clip((yy/HT-.5)*5,0,1)*(1 if fx=='searise' else np.clip(1.3-d*1.4,0,1))
        mx=mx+np.sin(yy*.045+t*2.1+(roll(N1,t*30,0)*7))*5*m; my=my+np.sin(yy*.022-t*1.7+roll(N2,t*25,0)*8)*6*m
    if fx in('ash','dust','dawn','mist','rain','sea'): mx=mx+(1-d)*np.clip(.5-yy/HT,0,1)*(tl-1)*(-9)
    f=cv2.remap(im,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    fl=.5+.5*np.sin(t*11+np.sin(t*7.3)*2)*np.sin(t*5.1+1)
    if fx in('lamp','torch','fire','bigfire','dread'):
        w=cv2.remap(warm,mx,my,cv2.INTER_LINEAR)[...,None]; f*=1+(fl-.45)*(.20 if fx!='dread' else .28)*np.clip(w*1.6+.25,0,1)
    if fx in('ash','dust','mist','dawn','sea','searise','rise','torch'):
        q={'ash':(.42,420,(112,122,138)),'dust':(.16,70,(150,130,110)),'mist':(.34,45,(205,200,192)),'dawn':(.20,40,(150,200,245)),'sea':(.25,160,(120,120,122)),'searise':(.2,60,(110,160,200)),'rise':(.2,60,(70,120,170)),'torch':(.14,50,(60,90,130))}[fx]
        a=np.clip(roll(FOG,-t*q[1] if fx=='ash' else t*q[1],0)*1.5-.55,0,1)*q[0]*(.35+.65*np.clip(yy/HT*1.3-.1,0,1)); a=a[...,None]; f=f*(1-a)+np.array(q[2],np.float32)*a
    K={'lamp':('dust',40),'torch':('dust',40),'dread':('dust',30),'fire':('ember',90),'bigfire':('ember',150),'ash':('ash',230),'sea':('ash',90),'dust':('ash',35),'rise':('rise',260),'searise':('rise',230),'vortex':('vortex',420),'mist':('dust',25),'dawn':('dust',60),'rain':('rain',170),'night':None}[fx]
    if K: f=dots(f,parts(K[1],k+1),t,K[0])
    if fx=='dawn': f*=.72+.42*min(1,tl/1.2)
    if k and tl<.10 and i in('08','14','18'): f=f*(1-tl/.10)+tl/.10*f+60*(1-tl/.10)
    return f
def frame(n):
    t=n/FPS; k=max(j for j,s in enumerate(SHOTS) if s[1]<=t+1e-6); f=shot(k,t)
    f=f*vig[...,None]; f=f+cv2.GaussianBlur(cv2.resize(np.clip(f-175,0,255),(270,480)),(0,0),9).repeat(4,0).repeat(4,1)*.35
    f=(f-118)*1.05+118+np.array([3,0,1.5]); f+=GR[n%6][...,None]
    c0,c1=L['c']['t'],L['d']['end']
    if c0<t<c1: over(f,CHIP,290,min(1,(t-c0)/.3,(c1-t)/.3)*.95)
    c=cap(t)
    if c is not None: over(f,c,1215)
    return np.clip(f,0,255).astype(np.uint8)
if __name__=='__main__':
    if OUT.endswith('.mp4'):
        p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {WD}x{HT} -r {FPS} -i - -c:v libx264 -threads 2 -preset fast -crf 16 -pix_fmt yuv420p {OUT}'.split(),stdin=subprocess.PIPE)
        for n in range(F0,F1): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); sys.exit(p.wait())
    else: cv2.imwrite(OUT,frame(F0))
