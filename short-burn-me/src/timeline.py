"""Shared timeline: voice lines -> absolute times, shots, captions."""
import json,os
A=os.path.join(os.path.dirname(__file__),'..','audio')
# line, pause after it
SEQ=[('h1',.10),('h2',.30),('b',.18),('c',.22),('d',.22),('e',.35),('f',.25),('g',.25),('h',.35),('i',.45),('j',.35),('k',.35),('l',.60),('m',.75),('n',.35),('o',.0)]
L={};t=.12
for i,g in SEQ:
    w=json.load(open(f'{A}/{i}.json'))['words']
    e=w[-1]['e']; L[i]=dict(t=t,end=t+e,words=[(x['w'],t+x['s'],t+x['e']) for x in w]); t+=e+g
DUR=round(t-.25,2)
def W(l,k): return L[l]['words'][k][1]
# image, start, fx, camera(zoom0,zoom1,panx,pany)
SHOTS=[
 ('01',0,'lamp',(1.06,1.16,10,0)),
 ('02',L['h2']['t']-.06,'ash',(1.05,1.18,-35,0)),
 ('03',L['b']['t']-.1,'lamp',(1.04,1.13,22,0)),
 ('04',L['c']['t']-.1,'lamp',(1.06,1.15,-20,0)),
 ('05',L['d']['t']-.1,'torch',(1.03,1.17,0,10)),
 ('06',L['e']['t']-.1,'dread',(1.04,1.12,15,0)),
 ('06b',W('e',5)-.08,'dread',(1.12,1.30,-10,-10)),
 ('03b',L['f']['t']-.1,'lamp',(1.10,1.18,-20,0)),
 ('07',W('f',6)-.08,'fire',(1.03,1.12,0,10)),
 ('08',W('f',11)-.08,'bigfire',(1.05,1.14,0,-20)),
 ('09',L['g']['t']-.08,'ash',(1.04,1.14,-30,0)),
 ('10',W('g',9)-.08,'sea',(1.04,1.14,30,0)),
 ('11',L['h']['t']-.1,'dust',(1.03,1.12,20,0)),
 ('12',L['i']['t']-.1,'rise',(1.04,1.16,0,-20)),
 ('13',W('i',5)-.08,'searise',(1.04,1.16,0,-20)),
 ('14',W('i',10)-.08,'vortex',(1.02,1.35,0,0)),
 ('15',L['j']['t']-.12,'mist',(1.02,1.10,0,0)),
 ('16',L['k']['t']-.1,'mist',(1.05,1.13,15,0)),
 ('17',L['l']['t']-.1,'mist',(1.04,1.15,0,0)),
 ('18',L['m']['t']-.15,'dawn',(1.03,1.12,0,-10)),
 ('19',L['n']['t']-.1,'rain',(1.04,1.14,-20,0)),
 ('20',L['o']['t']-.1,'night',(1.04,1.12,12,0)),
]
CAPS=[]
for i,_ in SEQ:
    g=[]
    for k,(w,s,e) in enumerate(L[i]['words']):
        g.append((w,s,e))
        if len(g)==3 or len(' '.join(x[0] for x in g))>13 or w[-1] in '.,:?': CAPS.append(g);g=[]
    if g: CAPS.append(g)
if __name__=='__main__':
    print(DUR); [print(s[0],round(s[1],2)) for s in SHOTS]
