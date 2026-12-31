import subprocess
# (start,end,words,active index), timed to the original short's captions
C=[(.08,.17,'What would happen',None),(.17,.25,'What would happen',0),(.25,.33,'What would happen',1),(.33,.67,'What would happen',2),(.67,.83,'to you,',0),(.83,1.08,'to you,',1),
(1.08,1.17,'if the Earth stopped',0),(1.17,1.33,'if the Earth stopped',1),(1.33,1.5,'if the Earth stopped',2),(1.5,1.83,'if the Earth stopped',3),(1.83,2.17,'spinning right now?',0),(2.17,2.33,'spinning right now?',1),(2.33,2.92,'spinning right now?',2),(2.92,3.25,'Ask Dave.',0),(3.25,4.05,'Ask Dave.',1)]
ts=lambda x:'0:00:%05.2f'%x
s="""[Script Info]
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: D,Inter Display,84,&H00FFFFFF,&H00000000,&H80000000,-1,1,8,3,2,40,40,470
[Events]
Format: Layer, Start, End, Style, Text
"""
for a,b,w,i in C:
    w=w.split();s+=f"Dialogue: 0,{ts(a)},{ts(b)},D,"+' '.join('{\\c&H2FD0FF&}'+x+'{\\c&HFFFFFF&}' if k==i else x for k,x in enumerate(w))+'\n'
open('c.ass','w').write(s)
subprocess.run(['ffmpeg','-v','error','-y','-framerate','24','-i','full/%04d.png','-i','../short-1-earth-stops.mp4','-filter_complex','[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:.5,eq=contrast=1.13:saturation=1.22:brightness=.01,ass=c.ass[v]','-map','[v]','-map','1:a','-t','4','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-af','afade=t=out:st=3.9:d=0.1','-movflags','+faststart','dave-3d-test.mp4'],check=True)
