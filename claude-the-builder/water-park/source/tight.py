import json,subprocess
d=json.load(open('timing.json')); t=0.0; out=[]; words=[]; parts=[]; wi=0
for i,(s,e,l) in enumerate(d['lines']):
    gap={1:.85,11:.45}.get(i,.30); n=len(l.split()); a=max(0,s-.06); b=e+.12
    parts.append((a,b,gap-.18 if i<12 else .25)); off=t-a
    out.append((s+off,e+off,l)); words+=[(w,x+off,y+off) for w,x,y in d['words'][wi:wi+n]]; wi+=n
    t+=b-a+parts[-1][2]
f=''.join(f"[0]atrim={a}:{b},asetpts=N/SR/TB,afade=t=in:d=0.02,afade=t=out:st={b-a-.04}:d=0.04,apad=pad_dur={g}[p{i}];" for i,(a,b,g) in enumerate(parts))
f+=''.join(f'[p{i}]' for i in range(len(parts)))+f"concat=n={len(parts)}:v=0:a=1,loudnorm=I=-15:TP=-1.5[o]"
subprocess.run(['ffmpeg','-y','-v','error','-i','voice.mp3','-filter_complex',f,'-map','[o]','-ar','48000','vo.wav'],check=True)
json.dump(dict(lines=out,words=words,total=t),open('tl.json','w'))
for o in out: print('%.2f %.2f %s'%tuple(o))
print(t)
