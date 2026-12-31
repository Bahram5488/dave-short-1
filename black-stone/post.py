import json,subprocess,os
from concurrent.futures import ThreadPoolExecutor
CUTS=[('s01',0),('s02',2.6),('s03',6.0),('s04',11.0),('s05',14.6),('s06',18.6),('s07',21.3),('s08',25.4),('s09',28.9),('s10',33.6),('s11',36.6),('s12',39.9),('s13',45.6),('s14',50.6),('s15',59.2),('s16',65.3),('s17',68.5),('s18',74.6),(None,80.0)]
GAM={'s03':'1.0','s10':'1.0','s16':'1.0','s13':'1.65','s14':'1.5','s07':'1.35','s12':'1.3','s15':'1.35','s17':'1.45'}
FAST={'s01','s04','s05','s06','s07','s13'};ff=lambda *a:subprocess.run(['ffmpeg','-v','error','-y',*a],check=True)
os.makedirs('clips',exist_ok=True)
TM=json.load(open('timing.json'));T=TM['T']
def M(x):
    q=TM['pts']
    for (a,b),(c,d) in zip(q,q[1:]):
        if a<=x<=c:return b+(d-b)*(x-a)/(c-a)
def clip(i):
    n,a=CUTS[i];b=CUTS[i+1][1];N0=round(b*24)-round(a*24);N=round(M(b)*24)-round(M(a)*24);k=N/N0;fr=24 if n in FAST else 12
    print(n,'stretch %.2f'%k,flush=True)
    mi='minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none,'
    src=['-framerate','%.5f'%(fr/k),'-pattern_type','glob','-i',f'out/{n}/*.png'];pre=mi
    if n=='s01' and os.path.isdir('out/s01b'):src=['-framerate','24','-i','out/s01b/%04d.png'];pre=''  # rendered at the new speed by re01.py
    if n=='s13':  # the sack must land (frame 72) on the word "back"
        q=round(M(48.6)*24)-round(M(a)*24);k0=(q-36)/36;k2=(N-q)/(N0-72);src=['-framerate','24','-i','out/s13/%04d.png']
        # only the slow camera move before the sack appears is stretched; the fall keeps its real speed
        pre=f"setpts='if(lt(N,36),N*{k0:.5f},if(lt(N,72),{q}-72+N,{q}+(N-72)*{k2:.5f}))/24/TB',"+mi
    ff(*src,'-vf',pre+'tpad=stop_mode=clone:stop=12,scale=1080:1920:flags=lanczos,unsharp=5:5:.55,eq=contrast=1.10:saturation=1.16:gamma='+GAM.get(n,'1.2')+',vignette=PI/9','-frames:v',str(N),'-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p',f'clips/{n}.mp4')
import sys
if 'words' not in sys.argv:  # 'python post.py words' only redoes captions and sound
    with ThreadPoolExecutor(4) as p:list(p.map(clip,[i for i in range(18) if not os.path.exists(f'clips/{CUTS[i][0]}.mp4')]))
open('list.txt','w').write(''.join(f"file 'clips/{n}.mp4'\n" for n,_ in CUTS[:-1]))
W=json.load(open('words.json'));ts=lambda x:'%d:%02d:%05.2f'%(x//3600,x//60%60,x%60);groups=[];g=[]
for w in W:
    if g and (w[3]!=g[-1][3] or len(g)>=4 or len(' '.join(x[2] for x in g)+w[2])>17 or g[-1][2][-1] in '.,:?'): groups.append(g);g=[]
    g.append(w)
groups.append(g)
s="""[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: D,Mont900,96,&H00FFFFFF,&H00000000,&H80000000,0,1,8,3,2,40,40,440
Style: Y,Mont900,170,&H00FFFFFF,&H00000000,&H80000000,0,1,8,4,8,40,40,250
[Events]
Format: Layer, Start, End, Style, Text
"""
for i,g in enumerate(groups):
    nx=groups[i+1][0][0] if i+1<len(groups) else T-.5
    for k,w in enumerate(g):
        a=w[0];b=g[k+1][0] if k+1<len(g) else min(nx,w[1]+.35)
        s+=f"Dialogue: 0,{ts(a)},{ts(b)},D,"+' '.join(('{\\c&H35C8FF&}'+x[2]+'{\\c&HFFFFFF&}') if j==k else x[2] for j,x in enumerate(g))+'\n'
for k,y in enumerate(range(930,952)):
    a=M(40.1+k*5.0/22);b=M(40.1+(k+1)*5.0/22) if y<951 else M(45.55);s+=f"Dialogue: 1,{ts(a)},{ts(b)},Y,{y}\n"
open('cap.ass','w').write(s)
ff('-f','concat','-i','list.txt','-i','mix.wav','-vf',f'ass=cap.ass:fontsdir=fonts,fade=t=out:st={T-.6:.2f}:d=0.6','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-t',str(T),'-movflags','+faststart','black-stone.mp4')
