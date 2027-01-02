# one-word captions as PNG overlays, style of the zip line short
import json,os; from PIL import Image,ImageDraw,ImageFont,ImageFilter
TL=json.load(open('tl.json')); W=TL['words']; T=TL['total']; os.makedirs('cap',exist_ok=True); f=ImageFont.truetype('../nunito.ttf',104); L=[]
def card(w):
    im=Image.new('RGBA',(1080,260),(0,0,0,0)); sh=Image.new('RGBA',im.size,(0,0,0,0)); k=dict(font=f,anchor='mm',stroke_width=15); ImageDraw.Draw(sh).text((540,138),w,fill=(8,12,36,150),stroke_fill=(8,12,36,150),**k); im=Image.alpha_composite(im,sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).text((540,128),w,fill='white',stroke_fill=(13,18,48),**k); return im
Image.new('RGBA',(1080,260),(0,0,0,0)).save('cap/blank.png'); t=0
for i,(w,a,b) in enumerate(W):
    w=w.strip('.,!?'); w=w[0].upper()+w[1:]; card(w).save(f'cap/{i:03d}.png'); n=W[i+1][1] if i+1<len(W) else T
    if a-t>.02: L.append(('blank.png',a-t)); t=a
    e=n if n-b<.25 else b+.15; L.append((f'{i:03d}.png',e-a)); t=e
if T-t>0: L.append(('blank.png',T-t))
open('cap/list.txt','w').write(''.join(f"file '{a}'\nduration {d:.4f}\n" for a,d in L)+f"file '{L[-1][0]}'\n"); print(len(L),sum(d for _,d in L))
