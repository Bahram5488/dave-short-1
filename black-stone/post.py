import json,subprocess,os
from concurrent.futures import ThreadPoolExecutor
CUTS=[('s01',0),('s02',2.6),('s03',6.0),('s04',11.0),('s05',14.6),('s06',18.6),('s07',21.3),('s08',25.4),('s09',28.9),('s10',33.6),('s11',36.6),('s12',39.9),('s13',45.6),('s14',50.6),('s15',59.2),('s16',65.3),('s17',68.5),('s18',74.6),(None,80.0)]
GAM={'s03':'1.0','s10':'1.0','s16':'1.0','s13':'1.65','s14':'1.5','s07':'1.35','s12':'1.3','s15':'1.35','s17':'1.45'}
FAST={'s01','s04','s05','s06','s07','s13'};ff=lambda *a:subprocess.run(['ffmpeg','-v','error','-y',*a],check=True)
os.makedirs('clips',exist_ok=True)
def clip(i):
    n,a=CUTS[i];N=round(CUTS[i+1][1]*24)-round(a*24)
    if n in FAST: src=['-framerate','24','-i',f'out/{n}/%04d.png'];vf=''
    else: src=['-framerate','12','-pattern_type','glob','-i',f'out/{n}/*.png'];vf='minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none,'
    ff(*src,'-vf',vf+'tpad=stop_mode=clone:stop=6,scale=1080:1920:flags=lanczos,unsharp=5:5:.55,eq=contrast=1.10:saturation=1.16:gamma='+GAM.get(n,'1.2')+',vignette=PI/9','-frames:v',str(N),'-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p',f'clips/{n}.mp4')
import sys
if 'words' not in sys.argv:  # 'python post.py words' only redoes captions and sound
    with ThreadPoolExecutor(4) as p:list(p.map(clip,range(18)))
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
    nx=groups[i+1][0][0] if i+1<len(groups) else 79.5
    for k,w in enumerate(g):
        a=w[0];b=g[k+1][0] if k+1<len(g) else min(nx,w[1]+.35)
        s+=f"Dialogue: 0,{ts(a)},{ts(b)},D,"+' '.join(('{\\c&H35C8FF&}'+x[2]+'{\\c&HFFFFFF&}') if j==k else x[2] for j,x in enumerate(g))+'\n'
for k,y in enumerate(range(930,952)):
    a=40.1+k*5.0/22;s+=f"Dialogue: 1,{ts(a)},{ts(a+5.0/22 if y<951 else 45.55)},Y,{y}\n"
open('cap.ass','w').write(s)
ff('-f','concat','-i','list.txt','-i','mix.wav','-vf','ass=cap.ass:fontsdir=fonts,fade=t=out:st=79.4:d=0.6','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-t','80','-movflags','+faststart','black-stone.mp4')
