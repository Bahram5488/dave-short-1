import sys,time,os
import bpy
from shots import *
FPS=12
def go(name,frames=None,size=(540,960),spp=8,out='out'):
    lib.MATS.clear();lib._P.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
    i=[c[0] for c in CUTS].index(name);a,b=CUTS[i][1],CUTS[i+1][1];n0,n1=round(a*FPS),round(b*FPS);sc=dave.cycles(*size,spp);sc.cycles.max_bounces=3;sc.render.use_persistent_data=True;sc.cycles.adaptive_threshold=.08
    t=time.time();u=globals()[name]();print(name,'build',round(time.time()-t,1),flush=True);os.makedirs(out,exist_ok=True)
    for f in(frames if frames is not None else range(n0,n1)):
        if frames is not None:f=n0+int(f*(n1-n0-1))
        p=os.path.abspath(f'{out}/{f:04d}.png')
        if os.path.exists(p) and frames is None:continue
        tt=(f-n0)/FPS;u(tt,(f-n0)/(n1-n0));sc.render.filepath=p;t=time.time();bpy.ops.render.render(write_still=True);print('F',name,f,round(time.time()-t,1),flush=True)
if __name__=='__main__':
    m=sys.argv[1]
    for s in sys.argv[2].split(',') if sys.argv[2]!='all' else [c[0] for c in CUTS[:-1]]:
        try:
            if m=='prev':go(s,[float(x) for x in sys.argv[3].split(',')],(270,480),6,'prev')
            else:go(s)
        except Exception as e:
            import traceback;print('ERR',s);traceback.print_exc()
