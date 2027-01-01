"""python render.py out_dir WIDTHxHEIGHT samples still LETTER:time ...   or   python render.py out_dir WxH samples frames LETTER..."""
import sys,os,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from shots import *
FPS=int(os.environ.get('FPS',24)); out,res,sm,mode,*a=sys.argv[1:]; w,h=map(int,res.split('x')); os.makedirs(out,exist_ok=True)
def go(fn,times):
    reset(w,h,int(sm)); up=fn()
    for name,t in times:
        p=os.path.join(out,name+'.png')
        if os.path.exists(p) and mode=='frames': continue
        k=time.time(); up(t); bpy.context.scene.cycles.seed=7; bpy.context.scene.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p); print('FRAME',name,round(time.time()-k,1),flush=True)
D={c[0]:(c[1],CUTS[i+1][1],c[2]) for i,c in enumerate(CUTS[:-1])}
if mode=='still':
    g={}
    for x in a: l,t=x.split(':'); g.setdefault(l,[]).append((l+t,float(t)))
    for l,ts in g.items(): go(D[l][2],ts)
else:
    for l in a:
        s,e,fn=D[l]; fr=[('f%05d'%f,f/FPS) for f in range(int(W['dur']*FPS)+1) if s<=f/FPS+1e-6<e]
        if any(not os.path.exists(os.path.join(out,n+'.png')) for n,_ in fr): go(fn,fr)
