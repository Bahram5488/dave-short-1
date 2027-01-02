import sys,time,os; from shots import *; import shots
def setup(w,res,sm,thr):
    s=w.s; s.render.engine='CYCLES'; c=s.cycles; c.samples=sm; c.use_light_tree=False; w.s.world.cycles.sampling_method='NONE'; c.use_denoising=True; c.denoising_quality='FAST'; c.denoising_prefilter='FAST'; c.diffuse_bounces=1; c.glossy_bounces=1; c.max_bounces=2; c.transparent_max_bounces=10; c.caustics_reflective=False; c.caustics_refractive=False; s.render.use_persistent_data=True; c.seed=3
    s.render.resolution_x,s.render.resolution_y=res; s.render.threads_mode='FIXED'; s.render.threads=thr; s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=96
if __name__=='__main__':
    out=sys.argv[1]; res=tuple(map(int,sys.argv[2].split('x'))); sm=int(sys.argv[3]); k,n=map(int,sys.argv[4].split('/')); fr=sys.argv[5]; os.makedirs(out,exist_ok=True)
    w=World(); setworld(w); setup(w,res,sm,1)
    N=int(TOT*24)
    if fr=='mid': L=[]; [L.append(int((a+(e-a)*q)*24)) for (a,_),e in zip(CUT,[c[0] for c in CUT[1:]]+[TOT]) for q in(.25,.8)]
    elif fr=='anim': L=list(range(0,N,4))
    elif fr=='all': L=list(range(N))
    else: L=[int(x) for x in fr.split(',')]
    if fr=='all': A=L[::8]; B=[x for x in L if x%8]; L=A[k::n]+B[len(B)*k//n:len(B)*(k+1)//n]
    else: L=L[k::n]
    for f in L:
        p=f'{out}/{f:05d}.jpg'
        if os.path.exists(p): continue
        t=time.time()
        try: nm=frame(f)
        except Exception as e:
            import traceback; print('!!',f,traceback.format_exc()[-400:],flush=True); continue
        w.s.render.filepath=p+'.tmp.jpg'; bpy.ops.render.render(write_still=True); os.rename(p+'.tmp.jpg',p); print('##',f,nm,round(time.time()-t,2),flush=True)
