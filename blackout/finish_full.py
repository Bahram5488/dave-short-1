"""Assemble the full 60 s video.
python finish_full.py clip SCENE FRAMEDIR NFRAMES CLIPDIR   -> graded 1080x1920 clip, no text
python finish_full.py final CLIPDIR WORKDIR OUT.mp4         -> joins clips, adds sound, captions, follow card"""
import sys, os, subprocess as sp, numpy as np, wave
here=os.path.dirname(os.path.abspath(__file__)); run=lambda *a: sp.run(['ffmpeg','-v','error','-y',*a],check=True)
def clip(name,fr,n,dst):
    n=int(n); fr=os.path.abspath(fr); wk=f'{dst}/tmp_{name}'; os.makedirs(f'{wk}/seq',exist_ok=True)
    have=[f for f in range(1,n+1) if os.path.exists(f'{fr}/{f:04d}.png')]; src={f:f'{fr}/{f:04d}.png' for f in have}
    runs=[]; i=0
    while i<len(have)-1:                       # maximal runs rendered every 3rd frame
        j=i
        while j+1<len(have) and have[j+1]-have[j]==3: j+=1
        if j>i: runs.append(have[i:j+1]); i=j
        else: i+=1
    for k,r in enumerate(runs):
        d=f'{wk}/r{k}'; os.makedirs(d,exist_ok=True)
        for q,f in enumerate(r+[r[-1]]*2):
            l=f'{d}/s{q:04d}.png'; os.path.lexists(l) and os.remove(l); os.symlink(src[f],l)
        run('-framerate','8','-i',f'{d}/s%04d.png','-vf','minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none',f'{d}/o%04d.png')
        for f in range(r[0],r[-1]):
            o=f'{d}/o{f-r[0]+1:04d}.png'
            if f not in have and os.path.exists(o): src[f]=os.path.abspath(o)
    held=[]; last=src[have[0]]
    for f in range(1,n+1):
        if f in src: last=src[f]
        else: held.append(f)
        l=f'{wk}/seq/{f:04d}.png'; os.path.lexists(l) and os.remove(l); os.symlink(last,l)
    print(name,'rendered',len(have),'held',held)
    dn='hqdn3d=1:1:2:2' if name=='stars' else 'hqdn3d=2:2:5:5' if name in('tap','candle') else 'hqdn3d=3:3:9:9'
    run('-framerate','24','-i',f'{wk}/seq/%04d.png','-vf',f'{dn},scale=1080:1920:flags=lanczos,unsharp=5:5:0.4,noise=alls=3:allf=t,vignette=PI/6,format=yuv420p','-c:v','libx264','-crf','17','-preset','medium','-threads','2',f'{dst}/{name}.mp4')
SCENES=[('kitchen',0,8),('street',8,8),('fridge',16,8),('tap',24,8),('phone',32,8),('candle',40,10),('stars',50,10)]
#        file, scene start + offset, caption chunks (start,end in voice file, text)
VO=[(1,8.7,((0,1.45,'Traffic lights go dark.'),(1.5,3.3,'Every street becomes a guess.'))),
    (2,16.6,((0,2.0,'Your fridge has about 4 hours.'),(2.3,3.2,'After that...'),(3.35,5.0,'the food starts to turn.'))),
    (3,24.6,((0,1.15,'Then the pumps stop.'),(1.35,2.3,'The tap slows...'),(2.4,3.9,'to one last drop.'))),
    (4,32.8,((0,.75,'No towers.'),(.8,1.5,'No signal.'),(1.65,2.6,'3 percent...'),(2.78,3.7,'then nothing.'))),
    (5,40.9,((0,2.25,'With no heating, the cold moves in.'),(2.5,4.36,'Now you can see your own breath.'))),
    (6,50.6,((0,.85,'But look up.'),(1.0,2.55,'For the first time in your life...'),(2.78,4.83,'the whole city can see the stars.'))),
    (7,57.3,())]
def final(cl,wk,out):
    os.makedirs(wk,exist_ok=True); R=48000; T=60; N=R*T; t=np.arange(N)/R; rng=np.random.default_rng(5)
    def load(p): return np.frombuffer(sp.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
    def flt(x,lo,hi):
        X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/R)+1e-6; return np.fft.irfft(X/(1+(f/hi)**4)/(1+(lo/f)**4),len(x))
    env=lambda pts: np.interp(t,*zip(*pts))
    mix=np.zeros(N)
    def put(x,at,g=1): i=int(at*R); x=x[:N-i]; mix[i:i+len(x)]+=x*g
    tt=lambda d: np.arange(int(d*R))/R
    ns=lambda lo,hi: (lambda x:x/x.std())(flt(rng.normal(size=N),lo,hi))
    k=load(f'{here}/blackout-teaser.mp4')[:8*R].copy(); k[-R//5:]*=np.linspace(1,.0,R//5); put(k,0)
    # beds
    mix+=ns(60,420)*.02*env([(0,0),(7.8,0),(8.2,1),(15.8,1),(16.2,.25),(39.8,.35),(40.3,.7),(50,.7),(50.6,1),(60,.8)])
    mix+=sum(np.sin(2*np.pi*f*t+f)*(1+.2*np.sin(t*.7+f)) for f in(55,82.4,110.3))*.02*env([(0,0),(7.8,0),(8.3,1),(50,1),(51,.6),(60,.6)])
    mix+=sum(np.sin(2*np.pi*f*t+f)*(1+.35*np.sin(t*(.5+i*.13)+i)) for i,f in enumerate((220,277.2,329.6,440,554.4,659.3)))*.013*env([(0,0),(50.5,0),(54,1),(59,1),(60,0)])
    def boom(at,g=.5): u=tt(1.6); put(np.sin(2*np.pi*(38*u+11*(1-np.exp(-u*4))))*np.exp(-u*2.6),at,g)
    def drip(at,g=.3): u=tt(.35); put(np.sin(2*np.pi*(950*u+900*u*u*4))*np.exp(-u*26)+.4*np.sin(2*np.pi*2300*u)*np.exp(-u*60),at,g); put(np.sin(2*np.pi*(950*u+900*u*u*4))*np.exp(-u*20),at+.13,g*.25)
    def click(at,g=.5): u=tt(.08); put(rng.normal(size=len(u))*np.exp(-u*160),at,g)
    for s in(16,24,32,40): boom(s,.28)
    # street: signals drop out, engines approach
    mix+=np.sin(2*np.pi*120*t)*.02*env([(0,0),(7.95,0),(8.05,1),(9.6,1),(9.7,0),(60,0)]); click(9.63,.35); boom(9.65,.5)
    eng=ns(35,170)*(1+.4*np.sin(2*np.pi*27*t)); mix+=eng*.05*env([(0,0),(8,0),(9,.3),(15.6,1.2),(16.05,0),(60,0)]); mix+=ns(500,2600)*.012*env([(0,0),(8,0),(10,.3),(15.6,1),(16.05,0),(60,0)])
    # fridge: torch click, slow drips
    click(16.15,.3); [drip(a,.16) for a in(17.9,19.4,20.6,22.1,23.2)]
    # tap: stream hiss thins, then single drops (frames 128 and 164 release, ~7 frames to land)
    mix+=ns(900,6500)*.045*env([(0,0),(23.95,0),(24.05,1),(25,1),(27.6,.25),(28.7,0),(60,0)])*(1+.25*np.sin(2*np.pi*9*t)*env([(0,0),(25,0),(28,1),(60,1)])); drip(24+134/24,.42); drip(24+170/24,.42)
    # phone: battery warnings, shutdown
    def beep(at,fs,g=.1):
        for i,f in enumerate(fs): u=tt(.16); put(np.sin(2*np.pi*f*u)*np.minimum(1,u*200)*np.exp(-u*14),at+i*.13,g)
    beep(32+61/24,(880,660)); beep(32+99/24,(880,660)); beep(32+126/24,(784,587,440),.12); boom(32+150/24,.45)
    # candles: crackle and breath
    for a in rng.uniform(40.1,49.8,60): click(a,rng.uniform(.02,.10))
    for i in range(3): a=40+(16+74*i)/24; mix+=ns(700,3200)*.035*env([(0,0),(a,0),(a+.35,1),(a+1.3,0),(60,0)] if a>0 else [(0,0)])
    # voice, ducking everything else
    vo=np.zeros(N)
    for i,at,_ in VO: v=load(f'{here}/vo_{i}.mp3'); v*=.62/np.abs(v).max(); j=int(at*R); v=v[:N-j]; vo[j:j+len(v)]+=v
    e=flt(np.abs(vo),0.0001,6); mix=mix*(1-.45*np.clip(e/.08,0,1))+vo; mix[-R//2:]*=np.linspace(1,0,R//2); mix=np.tanh(mix*1.15)*.92
    w=wave.open(f'{wk}/full.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((mix*32767).astype('<i2').tobytes()); w.close()
    ts=lambda s:f'0:{int(s//60):02d}:{s%60:05.2f}'
    caps=[(.45,2.2,'Tonight, at 9:47...'),(3.0,4.1,'the power goes out.'),(4.25,5.5,'Not just your house.'),(5.8,7.6,'EVERYWHERE.')]+[(at+a,at+b+.1,x) for _,at,c in VO for a,b,x in c]
    ev=''.join(f"Dialogue: 0,{ts(a)},{ts(b)},D,{{\\fad(90,90)}}{x}\n" for a,b,x in caps)
    for l,x in ((1,r'{\an5\pos(540,850)\bord0\shad0\1c&H4A9BFF&\fad(300,0)\fscx85\fscy85\t(0,300,\fscx100\fscy100)\p1}m 120 0 l 640 0 b 760 0 760 180 640 180 l 120 180 b 0 180 0 0 120 0'),(2,r'{\an5\pos(540,850)\bord0\shad0\1c&H101010&\fs112\fad(300,0)}FOLLOW'),(2,r'{\an5\pos(540,1020)\fs76\fad(500,0)}for more')): ev+=f"Dialogue: {l},{ts(57)},{ts(60)},D,{x}\n"
    open(f'{wk}/full.ass','w').write("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: D,Inter,74,&H00FFFFFF,&H40000000,&H80000000,1,1,3,3,2,110,110,430\n[Events]\nFormat: Layer,Start,End,Style,Text\n"+ev)
    ins=[x for n,_,_ in SCENES for x in('-i',f'{cl}/{n}.mp4')]; m=len(SCENES)
    run(*ins,'-i',f'{wk}/full.wav','-filter_complex',''.join(f'[{i}:v]' for i in range(m))+f'concat=n={m}:v=1:a=0,fade=t=out:st=59.6:d=0.4,ass={wk}/full.ass,format=yuv420p[v]','-map','[v]','-map',f'{m}:a','-c:v','libx264','-crf','19','-preset','medium','-c:a','aac','-b:a','192k','-movflags','+faststart',out)
if __name__=='__main__': {'clip':clip,'final':final}[sys.argv[1]](*sys.argv[2:])
