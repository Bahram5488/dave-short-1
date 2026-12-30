"""Interpolate sparse frames, synthesise sound, add captions. Usage: python finish.py FRAMEDIR WORKDIR OUT.mp4"""
import sys, os, subprocess as sp, numpy as np, wave
fr, wk, out = sys.argv[1:4]; os.makedirs(wk, exist_ok=True); here=os.path.dirname(os.path.abspath(__file__)); R=48000; N=R*8
run=lambda *a: sp.run(['ffmpeg','-v','error','-y',*a],check=True)
# --- picture: slow parts were rendered every 3rd frame, flicker every frame
def seg(first,last,name):
    n=(last-first)//3+1
    with open(f'{wk}/{name}.txt','w') as f:
        for i in list(range(n))+[n-1]*2: f.write(f"file '{os.path.abspath(fr)}/{first+3*i:04d}.png'\nduration 0.125\n")
    d=f'{wk}/{name}'; os.makedirs(d,exist_ok=True)
    run('-f','concat','-safe','0','-r','8','-i',f'{wk}/{name}.txt','-vf','settb=1/8,setpts=N,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none',f'{d}/%04d.png')
    return {first+i:f'{d}/{i+1:04d}.png' for i in range(last-first+1)}
m={}; m.update(seg(1,52,'a')); m.update(seg(80,191,'b'))
seq=[]
for f in range(1,193):
    p=f'{fr}/{f:04d}.png'; q=p if os.path.exists(p) else m.get(f)
    if q is None or not os.path.exists(q): q=seq[-1]; print('hold',f)
    seq.append(os.path.abspath(q))
os.makedirs(f'{wk}/seq',exist_ok=True)
for i,q in enumerate(seq):
    l=f'{wk}/seq/{i+1:04d}.png'
    if os.path.lexists(l): os.remove(l)
    os.symlink(q,l)
# --- sound
t=np.arange(N)/R; rng=np.random.default_rng(3)
def lp(x,fc):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/R); return np.fft.irfft(X/(1+(f/fc)**4),len(x))
pw=np.ones(N); 
for f,v in {56:.35,59:.12,60:.5,61:1,65:.9,66:.2,67:.7,68:.05,69:.55,70:.25,71:.06,72:0}.items(): pw[int((f-1)/24*R):]=v
pw=lp(pw,60); hum=sum(a*np.sin(2*np.pi*60*k*t+k) for k,a in((1,.5),(2,1),(3,.3),(4,.35),(6,.15)))*.035*pw
buzz=lp(rng.normal(size=N),5000)*(np.sin(2*np.pi*120*t)>.6)*.12*pw*((t>55/24)&(t<72/24))
t0=71/24; u=np.clip(t-t0,0,None); on=t>=t0
down=on*np.sin(2*np.pi*(38*u+45*(1-np.exp(-u*4))/4))*np.exp(-u*1.7)*.55; click=on*lp(rng.normal(size=N),3500)*np.exp(-u*70)*.9
wind=lp(rng.normal(size=N),420); wind/=wind.std(); wind*=.022*(.6+.4*np.sin(2*np.pi*.17*t))*np.clip((t-3)/2,0.15,1)
pad=sum(np.sin(2*np.pi*f*t+f) for f in(55,82.4,110.3))*.022*np.clip((t-3.3)/2.5,0,1)
city=np.zeros(N)
for c in(3.4,3.8,4.25,4.7,5.05): v=np.clip(t-c,0,None); city+=(t>=c)*(np.sin(2*np.pi*48*v)*np.exp(-v*9)*.2)
vr=np.frombuffer(sp.run(['ffmpeg','-v','error','-i',f'{here}/sample_vo.mp3','-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
vo=np.zeros(N)
for a,b,at in((0,1.80,.45),(1.93,3.25,2.95),(3.45,4.72,4.2),(4.80,5.70,5.75)):
    c=vr[int(a*R):int(b*R)].copy(); k=int(.015*R); c[:k]*=np.linspace(0,1,k); c[-k:]*=np.linspace(1,0,k); i=int(at*R); vo[i:i+len(c)]+=c
vo*=.6/np.abs(vo).max(); mix=hum+buzz+down+click+wind+pad+city+vo; mix[-R//3:]*=np.linspace(1,0,R//3); mix=np.tanh(mix*1.15)*.92
w=wave.open(f'{wk}/a.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((mix*32767).astype('<i2').tobytes()); w.close()
# --- captions
caps=((.45,2.2,'Tonight, at 9:47...'),(3.0,4.1,'the power goes out.'),(4.25,5.5,'Not just your house.'),(5.8,7.6,'EVERYWHERE.'))
ts=lambda s:f'0:00:{s:05.2f}'
open(f'{wk}/c.ass','w').write("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: D,Inter,74,&H00FFFFFF,&H40000000,&H80000000,1,1,3,3,2,80,80,430\n[Events]\nFormat: Layer,Start,End,Style,Text\n"+''.join(f"Dialogue: 0,{ts(a)},{ts(b)},D,{{\\fad(120,150)}}{x}\n" for a,b,x in caps))
run('-framerate','24','-i',f'{wk}/seq/%04d.png','-i',f'{wk}/a.wav','-vf',f"hqdn3d=3:3:9:9,scale=1080:1920:flags=lanczos,unsharp=5:5:0.4,noise=alls=3:allf=t,vignette=PI/6,ass={wk}/c.ass,format=yuv420p",'-c:v','libx264','-crf','20','-preset','medium','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out)
