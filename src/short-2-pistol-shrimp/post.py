import json,os,sys,subprocess,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from multiprocessing import Pool
B='/tmp/claude-0/s/229111434566/scratchpad/';W,H=1080,1920;N=821
W_=json.load(open(B+'words.json'))
CUTS=[0,1.70,3.63,5.33,9.17,10.17,12.28,14.29,16.13,23.43,25.79,28.0,31.59,99]
shot=lambda i:sum(i/24>=c for c in CUTS)
# caption phrases: word counts
G=[(1,'This'),]
P=["This Shrimp|Carries A|GUN.","It's About|The Size Of|Your FINGER.","But One Claw|Is A MONSTER.","When It Hunts,|It Cocks|That Claw OPEN,","Like The Hammer|On A PISTOL.","And Then...|SNAP!","It Fires A|Jet Of Water|At 90 KM/H.","But The Water|Isn't The|SCARY Part.","The Jet Rips|Open A BUBBLE.","And When|That Bubble|COLLAPSES,","It Hits|THOUSANDS|Of Degrees...","And Cracks Like|A GUNSHOT.","The Prey|Is STUNNED|Before It Knows|What Hit It.","And A Whole|Colony Is|So LOUD,","That In|World War Two,|American|SUBMARINES","Hid Behind|The NOISE.","So Before|You Pick A Fight|In The Ocean,|REMEMBER..."]
caps=[];wi=0
for p in P:
    for c in p.split('|'):
        n=len(c.split())
        if '90 KM/H' in c: n=5
        caps.append([c,W_[wi][1],W_[wi+n-1][2]]);wi+=n
assert wi==len(W_),(wi,len(W_))
for a,b in zip(caps,caps[1:]): a[2]=b[1] if b[1]-a[2]<.45 else a[2]+.3
caps[-1][2]=34.05
F=ImageFont.truetype(B+'anton.ttf',116);F2=ImageFont.truetype(B+'anton.ttf',170)
def cap(im,t):
    for c,a,b in caps:
        if a<=t+.004<b:
            f=F2 if c in('SNAP!','GUN.') else F;L=Image.new('L',(W,H),0);d=ImageDraw.Draw(L);y=1290
            d.text((W/2,y),c,font=f,fill=255,anchor='mm')
            s=L.crop((0,1100,W,1480));sh=Image.new('L',s.size,0);sh.paste(s,(0,7));sh=sh.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(9)).point(lambda v:min(255,int(v*1.25)))
            r=im.crop((0,1100,W,1480));r=Image.composite(Image.new('RGB',s.size,(0,8,14)),r,sh.point(lambda v:int(v*.8)));r=Image.composite(Image.new('RGB',s.size,'white'),r,s);im.paste(r,(0,1100));return im
    return im
yy,xx=np.mgrid[0:H,0:W];VG=(1-.38*np.clip(np.hypot((xx-W/2)/(W*.95),(yy-H/2)/(H*.72))-.35,0,1)**1.3).astype('f4')[...,None]
def load(i): return Image.open(f'{B}raw/{i:04d}.png').convert('RGB')
def src(i):
    p=B+'interp/%04d.png'%i
    if os.path.exists(f'{B}raw/{i:04d}.png'): return load(i)
    if os.path.exists(p): return Image.open(p).convert('RGB')
    j=i-1 if shot(i-1)==shot(i) else i+1
    return load(j)
def shake(t):
    a=0
    for t0,k in((10.19,26),(21.62,38),(23.74,16)):
        if t>=t0:a+=k*math.exp(-(t-t0)*7)
    return a*math.sin(t*95),a*math.cos(t*83),a
def fin(i):
    t=i/24;im=src(i).resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2,70,2))
    dx,dy,a=shake(t)
    if a>.5:
        z=1+2.2*a/W;im=im.transform((W,H),Image.AFFINE,(1/z,0,W/2*(1-1/z)+dx/2,0,1/z,H/2*(1-1/z)+dy/2),Image.BICUBIC)
    x=np.asarray(im,'f4')/255
    x=np.clip(x*1.3,0,None);x=x/(1+.22*x**2);x=x+.11*np.sin(2*np.pi*(np.clip(x,0,1)-.5))*np.where(x<1,1,0) # lift + S curve
    l=x.mean(2,keepdims=True);x=l+(x-l)*1.1;x*=np.array([1.05,1.0,.97],'f4')
    hot=np.clip(x-.82,0,1);k=1.0
    if 19.3<t<21.62:k=3.5+1.5*math.sin(t*37)
    s=Image.fromarray((np.clip(hot*2,0,1)*255).astype('u1')).resize((W//4,H//4));gl=sum(np.asarray(s.filter(ImageFilter.GaussianBlur(q)).resize((W,H),Image.BILINEAR),'f4')/255 for q in(6,20,48))
    x+=gl*np.array([.34,.26,.2] if k==1 else [.42,.2,.07],'f4')*k
    fl=.55*math.exp(-(t-21.62)*13) if t>=21.62 else 0
    x=x*VG;x=x+(1-x)*fl
    x+=np.random.RandomState(i).randn(H,W,1).astype('f4')*.008
    im=Image.fromarray((np.clip(x,0,1)*255).astype('u1'));cap(im,t).save(f'{B}out/{i:04d}.jpg',quality=95,subsampling=0)
if __name__=='__main__':
    os.makedirs(B+'out',exist_ok=True);os.makedirs(B+'interp',exist_ok=True)
    if len(sys.argv)>1:
        for a in sys.argv[1:]: fin(int(a))
    else:
        with Pool(4) as p: p.map(fin,range(N),8)
