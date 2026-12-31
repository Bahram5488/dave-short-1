from run import *
FAST={'s01','s04','s05','s06','s07','s13'}
for i,(n,a) in enumerate(CUTS[:-1]):
    try:
        b=CUTS[i+1][1];N=round(b*24)-round(a*24);todo=[f for f in range(0,N+1,1 if n in FAST else 2) if not os.path.exists(f'out/{n}/{f:04d}.png')]
        if not todo:continue
        lib.MATS.clear();lib._P.clear();bpy.ops.wm.read_factory_settings(use_empty=True);sc=dave.cycles(540,960,8);sc.cycles.max_bounces=3;sc.render.use_persistent_data=True;sc.cycles.adaptive_threshold=.08
        u=globals()[n]();os.makedirs('out/'+n,exist_ok=True);t=time.time()
        for f in todo:
            u(f/24,f/N);sc.render.filepath=os.path.abspath(f'out/{n}/{f:04d}.png');bpy.ops.render.render(write_still=True)
        print('DONE',n,len(todo),round(time.time()-t),flush=True)
    except Exception as e:
        import traceback;print('ERR',n,flush=True);traceback.print_exc()
print('ALLDONE',flush=True)
