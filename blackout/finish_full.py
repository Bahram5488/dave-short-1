"""Assemble the full video. Narration comes from voice.py; scene lengths follow it.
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
# name, first frame used (chosen so the key moment lands on its word)
SCENES=[('kitchen',1),('street',15),('fridge',25),('tap',32),('phone',16),('candle',8),('stars',20)]
FPS=24; GAP=.35   # breath between scenes
def final(cl,wk,out):
    import json
    os.makedirs(wk,exist_ok=True); R=48000; V=json.load(open(f'{here}/voice/words.json')); rng=np.random.default_rng(5)
    dur=[round((V[i]['dur']+GAP)*FPS)/FPS for i in range(6)]; dur.append(round((V[6]['dur']+GAP+V[7]['dur']+1.1)*FPS)/FPS)
    st=[sum(dur[:i]) for i in range(7)]; T=sum(dur); N=int(T*R); t=np.arange(N)/R; F=lambda s,f: st[s]+(f-SCENES[s][1])/FPS; E=lambda s: st[s]+dur[s]
    follow=st[6]+V[6]['dur']+GAP; voice_at=st+[follow]
    def load(p): return np.frombuffer(sp.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
    def flt(x,lo,hi):
        X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/R)+1e-6; return np.fft.irfft(X/(1+(f/hi)**4)/(1+(lo/f)**4),len(x))
    env=lambda *p: np.interp(t,*zip(*p)); mix=np.zeros(N); tt=lambda d: np.arange(int(d*R))/R
    def put(x,at,g=1): i=int(at*R); x=x[:max(0,N-i)]; mix[i:i+len(x)]+=x*g
    ns=lambda lo,hi: (lambda x:x/x.std())(flt(rng.normal(size=N),lo,hi))
    def boom(at,g=.5): u=tt(1.6); put(np.sin(2*np.pi*(38*u+11*(1-np.exp(-u*4))))*np.exp(-u*2.6),at,g)
    def drip(at,g=.3): u=tt(.35); w=2*np.pi*(950*u+3600*u*u); put(np.sin(w)*np.exp(-u*26)+.4*np.sin(2*np.pi*2300*u)*np.exp(-u*60),at,g); put(np.sin(w)*np.exp(-u*20),at+.13,g*.25)
    def click(at,g=.5): u=tt(.08); put(rng.normal(size=len(u))*np.exp(-u*160),at,g)
    def beep(at,fs,g=.1):
        for i,f in enumerate(fs): u=tt(.16); put(np.sin(2*np.pi*f*u)*np.minimum(1,u*200)*np.exp(-u*14),at+i*.13,g)
    # kitchen: hum follows the lamp flicker, then power-down
    pw=np.ones(N)
    for f,v in ((56,.35),(57,.9),(59,.12),(60,.5),(61,1),(66,.2),(67,.7),(68,.05),(69,.55),(70,.25),(71,.06),(72,0)): pw[int(F(0,f)*R):]=v
    pw=flt(pw,0,60); mix+=sum(a*np.sin(2*np.pi*60*k*t+k) for k,a in((1,.5),(2,1),(3,.3),(4,.35),(6,.15)))*.035*pw
    mix+=ns(800,5000)*(np.sin(2*np.pi*120*t)>.6)*.05*pw*((t>F(0,55))&(t<F(0,72))); boom(F(0,71),.6); click(F(0,71),.5)
    for f in(80,90,100,110,118): boom(F(0,f),.13)
    # beds
    d0=F(0,72); mix+=ns(60,420)*.02*env((0,0),(d0,0),(d0+1,1),(E(1),1),(E(1)+.2,.3),(E(3),.35),(st[5]+.2,.7),(T,.8))
    mix+=sum(np.sin(2*np.pi*f*t+f)*(1+.2*np.sin(t*.7+f)) for f in(55,82.4,110.3))*.022*env((0,0),(d0,0),(d0+.8,1),(st[6],1),(st[6]+.6,.6),(T,.6))
    mix+=sum(np.sin(2*np.pi*f*t+f)*(1+.35*np.sin(t*(.5+i*.13)+i)) for i,f in enumerate((220,277.2,329.6,440,554.4,659.3)))*.014*env((0,0),(st[6],0),(st[6]+1.8,1),(T-.5,1),(T,0))
    for i in range(1,7): boom(st[i],.24)
    off=F(1,43); mix+=np.sin(2*np.pi*120*t)*.02*env((0,0),(st[1]-.02,0),(st[1]+.02,1),(off,1),(off+.04,0),(T,0)); click(off,.35); boom(off,.45)
    en=env((0,0),(st[1],0),(st[1]+.8,.4),(E(1)-.1,1.2),(E(1)+.05,0),(T,0)); mix+=ns(35,170)*(1+.4*np.sin(2*np.pi*27*t))*.05*en+ns(500,2600)*.011*en
    click(st[2]+.12,.3); [drip(st[2]+a,.15) for a in(1.3,2.4,3.3,4.3,5.0)]
    mix+=ns(900,6500)*.045*env((0,0),(st[3]-.03,0),(st[3]+.03,1),(F(3,45),1),(F(3,90),.25),(F(3,112),0),(T,0)); drip(F(3,135),.5)
    beep(F(4,62),(880,660)); beep(F(4,100),(880,660)); beep(F(4,126),(784,587,440),.12); boom(F(4,150),.45)
    for a in rng.uniform(st[5],E(5),32): click(a,rng.uniform(.02,.10))
    for f in(16,90): a=F(5,f); mix+=ns(700,3200)*.03*env((0,0),(a,0),(a+.3,1),(a+1.1,0),(T,0))
    vo=np.zeros(N)
    for i,at in enumerate(voice_at): v=load(f'{here}/voice/{i}.wav')*.68; j=int(at*R); v=v[:N-j]; vo[j:j+len(v)]+=v
    e=flt(np.abs(vo),0,6); mix=mix*(1-.45*np.clip(e/.08,0,1))+vo; q=int(.35*R); mix[-q:]*=np.linspace(1,0,q); mix=np.tanh(mix*1.15)*.92
    w=wave.open(f'{wk}/full.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((mix*32767).astype('<i2').tobytes()); w.close()
    # captions: up to 4 words, broken at punctuation, each held until the next
    caps=[]
    for i in range(7):
        g=[]
        ww=V[i]['words']
        for z,(s,e_,x) in enumerate(ww):
            g.append((s,e_,x)); txt=' '.join(y[2] for y in g); nx=ww[z+1][2] if z+1<len(ww) else ''
            if x[-1] in '.,' or ((len(g)==4 or len(txt)>17) and not (nx and nx[-1] in '.,' and len(txt+nx)<=22)): caps.append([voice_at[i]+g[0][0],voice_at[i]+g[-1][1]+.05,' '.join(y[2] for y in g).rstrip(',')]); g=[]
        if g: caps.append([voice_at[i]+g[0][0],voice_at[i]+g[-1][1]+.05,' '.join(y[2] for y in g)])
    for a,b in zip(caps,caps[1:]): a[1]=b[0] if b[0]-a[1]<.3 else a[1]+.15
    caps[-1][1]=follow
    ts=lambda s:f'0:{int(s//60):02d}:{s%60:05.2f}'; ev=''.join(f"Dialogue: 0,{ts(a)},{ts(b)},D,{{\\fscx88\\fscy88\\t(0,80,\\fscx100\\fscy100)}}{x}\n" for a,b,x in caps)
    for l,x in ((1,r'{\an5\pos(540,850)\bord0\shad0\1c&H4A9BFF&\fad(150,0)\fscx85\fscy85\t(0,200,\fscx100\fscy100)\p1}m 120 0 l 640 0 b 760 0 760 180 640 180 l 120 180 b 0 180 0 0 120 0'),(2,r'{\an5\pos(540,850)\bord0\shad0\1c&H101010&\fs112\fad(150,0)}FOLLOW'),(2,r'{\an5\pos(540,1020)\fs76\fad(250,0)}for more')): ev+=f"Dialogue: {l},{ts(follow)},{ts(T)},D,{x}\n"
    open(f'{wk}/full.ass','w').write("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: D,Inter,82,&H00FFFFFF,&H40000000,&H80000000,1,1,4,3,2,110,110,430\n[Events]\nFormat: Layer,Start,End,Style,Text\n"+ev)
    ins=[x for n,_ in SCENES for x in('-i',f'{cl}/{n}.mp4')]; m=len(SCENES)
    fc=''.join(f'[{i}:v]trim=start_frame={a-1}:end_frame={a-1+round(dur[i]*FPS)},settb=1/{FPS},setpts=N,fps={FPS}[c{i}];' for i,(_,a) in enumerate(SCENES))+''.join(f'[c{i}]' for i in range(m))
    run(*ins,'-i',f'{wk}/full.wav','-filter_complex',fc+f'concat=n={m}:v=1:a=0,ass={wk}/full.ass,format=yuv420p[v]','-map','[v]','-map',f'{m}:a','-r',str(FPS),'-c:v','libx264','-crf','19','-preset','medium','-c:a','aac','-b:a','192k','-movflags','+faststart',out)
    print('total',round(T,2),'starts',[round(x,2) for x in st]); print([(round(a,2),x) for a,_,x in caps])
if __name__=='__main__': {'clip':clip,'final':final}[sys.argv[1]](*sys.argv[2:])
