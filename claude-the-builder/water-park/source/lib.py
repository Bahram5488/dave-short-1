import bpy, numpy as np, math, random
from mathutils import Matrix, Vector
V=lambda *a: np.array(a,float)
FOG=(.80,.81,.82)
def lerp(a,b,t): return a+(b-a)*t
def clamp(x,a=0.,b=1.): return max(a,min(b,x))
def ss(a,b,x):
    t=clamp((x-a)/(b-a)); return t*t*(3-2*t)
def back(x):  # overshoot pop
    x=clamp(x); return 1+2.2*(x-1)**3+1.2*(x-1)**2
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w
    try: w.use_nodes=True
    except Exception: pass
    n=w.node_tree.nodes; l=w.node_tree.links; n.clear()
    o=n.new('ShaderNodeOutputWorld'); m=n.new('ShaderNodeMixShader'); lp=n.new('ShaderNodeLightPath')
    a=n.new('ShaderNodeBackground'); b=n.new('ShaderNodeBackground')
    a.inputs[0].default_value=(.72,.83,1,1); a.inputs[1].default_value=.85
    tc=n.new('ShaderNodeTexCoord'); sp=n.new('ShaderNodeSeparateXYZ'); r=n.new('ShaderNodeValToRGB')
    l.new(tc.outputs['Generated'],sp.inputs[0]); l.new(sp.outputs[2],r.inputs[0])
    r.color_ramp.elements[0].position=.02; r.color_ramp.elements[0].color=(*FOG,1)
    r.color_ramp.elements[1].position=.6; r.color_ramp.elements[1].color=(.50,.66,.82,1)
    l.new(r.outputs[0],b.inputs[0]); l.new(lp.outputs['Is Camera Ray'],m.inputs[0]); l.new(a.outputs[0],m.inputs[1]); l.new(b.outputs[0],m.inputs[2]); l.new(m.outputs[0],o.inputs[0])
    sun=bpy.data.lights.new('sun','SUN'); sun.energy=3.3; sun.angle=.09; sun.color=(1,.93,.82)
    so=bpy.data.objects.new('sun',sun); s.collection.objects.link(so); so.rotation_euler=(math.radians(48),math.radians(12),math.radians(-32))
    return s
_g=None
def foggroup():
    global _g
    if _g: return _g
    g=bpy.data.node_groups.new('fog','ShaderNodeTree'); _g=g
    g.interface.new_socket('S',in_out='INPUT',socket_type='NodeSocketShader'); g.interface.new_socket('S',in_out='OUTPUT',socket_type='NodeSocketShader')
    n=g.nodes; l=g.links; i=n.new('NodeGroupInput'); o=n.new('NodeGroupOutput'); c=n.new('ShaderNodeCameraData'); mr=n.new('ShaderNodeMapRange')
    mr.inputs[1].default_value=20; mr.inputs[2].default_value=75; mr.inputs[3].default_value=0; mr.inputs[4].default_value=.97
    e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*FOG,1); m=n.new('ShaderNodeMixShader'); lp=n.new('ShaderNodeLightPath'); mu=n.new('ShaderNodeMath'); mu.operation='MULTIPLY'
    l.new(c.outputs['View Distance'],mr.inputs[0]); l.new(mr.outputs[0],mu.inputs[0]); l.new(lp.outputs['Is Camera Ray'],mu.inputs[1]); l.new(mu.outputs[0],m.inputs[0]); l.new(i.outputs[0],m.inputs[1]); l.new(e.outputs[0],m.inputs[2]); l.new(m.outputs[0],o.inputs[0])
    return g
def _mat(name):
    m=bpy.data.materials.new(name)
    try: m.use_nodes=True
    except Exception: pass
    m.node_tree.nodes.clear(); return m,m.node_tree.nodes,m.node_tree.links
def _out(n,l,sh):
    f=n.new('ShaderNodeGroup'); f.node_tree=foggroup(); o=n.new('ShaderNodeOutputMaterial'); l.new(sh,f.inputs[0]); l.new(f.outputs[0],o.inputs[0])
def clay(name,col,rough=.55,noise=0,scale=6,col2=None,emit=0,metal=0,attr=None,vstretch=None,sss=0):
    m,n,l=_mat(name); p=n.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal
    if emit: p.inputs['Emission Color'].default_value=(*col,1); p.inputs['Emission Strength'].default_value=emit
    if col2 is not None:
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=4; r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.65
        r.color_ramp.elements[0].color=(*col,1); r.color_ramp.elements[1].color=(*col2,1); g=n.new('ShaderNodeNewGeometry'); mp=n.new('ShaderNodeMapping'); l.new(g.outputs['Position'],mp.inputs[0])
        if vstretch: mp.inputs['Scale'].default_value=vstretch
        l.new(mp.outputs[0],t.inputs['Vector']); l.new(t.outputs[0],r.inputs[0]); l.new(r.outputs[0],p.inputs['Base Color'])
    _out(n,l,p.outputs[0]); m['p']=1; return m
def setcol(m,col):
    for x in m.node_tree.nodes:
        if x.type=='BSDF_PRINCIPLED': x.inputs['Base Color'].default_value=(*col,1)
def water(name,tint=(.45,.80,.95),body=.16,bodycol=(.10,.50,.80),flow=False,wave=1.):
    m,n,l=_mat(name); tr=n.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(*tint,1); tr.name='tint'
    d=n.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(*bodycol,1); d.name='body'; mx=n.new('ShaderNodeMixShader'); mx.inputs[0].default_value=body; mx.name='bmix'
    g=n.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.08; fr=n.new('ShaderNodeFresnel'); fr.inputs[0].default_value=1.33
    m2=n.new('ShaderNodeMixShader'); nt=n.new('ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=2.2; bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25*wave
    mp=n.new('ShaderNodeMapping'); mp.name='map'
    if flow: tc=n.new('ShaderNodeTexCoord'); l.new(tc.outputs['UV'],mp.inputs[0]); mp.inputs['Scale'].default_value=(4,1.1,1)
    else: tc=n.new('ShaderNodeNewGeometry'); l.new(tc.outputs['Position'],mp.inputs[0])
    l.new(mp.outputs[0],nt.inputs['Vector']); l.new(nt.outputs[0],bp.inputs['Height'])
    l.new(bp.outputs[0],g.inputs['Normal']); l.new(bp.outputs[0],fr.inputs['Normal'])
    l.new(tr.outputs[0],mx.inputs[1]); l.new(d.outputs[0],mx.inputs[2]); (l.new(fr.outputs[0],m2.inputs[0]) if name!='poolw' else topfres(n,l,fr,m2)); l.new(mx.outputs[0],m2.inputs[1]); l.new(g.outputs[0],m2.inputs[2]); last=m2.outputs[0]
    if flow:
        r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.55; r.color_ramp.elements[1].position=.68; l.new(nt.outputs[0],r.inputs[0])
        w=n.new('ShaderNodeBsdfDiffuse'); w.inputs[0].default_value=(.95,.98,1,1); m3=n.new('ShaderNodeMixShader'); l.new(r.outputs[0],m3.inputs[0]); l.new(last,m3.inputs[1]); l.new(w.outputs[0],m3.inputs[2]); last=m3.outputs[0]
    _out(n,l,last); return m
def topfres(n,l,fr,m2):
    g=n.new('ShaderNodeNewGeometry'); s=n.new('ShaderNodeSeparateXYZ'); a=n.new('ShaderNodeMath'); a.operation='ABSOLUTE'; b=n.new('ShaderNodeMath'); b.operation='MULTIPLY'; l.new(g.outputs['True Normal'],s.inputs[0]); l.new(s.outputs[2],a.inputs[0]); l.new(a.outputs[0],b.inputs[0]); l.new(fr.outputs[0],b.inputs[1]); l.new(b.outputs[0],m2.inputs[0])
def wset(m,off=None,tint=None,bodycol=None,body=None):
    n=m.node_tree.nodes
    if off is not None: n['map'].inputs['Location'].default_value=off
    if tint is not None: n['tint'].inputs[0].default_value=(*tint,1)
    if bodycol is not None: n['body'].inputs[0].default_value=(*bodycol,1)
    if body is not None: n['bmix'].inputs[0].default_value=body
def obj(name,data,mat=None,parent=None):
    o=bpy.data.objects.new(name,data); bpy.context.scene.collection.objects.link(o)
    if mat: data.materials.append(mat)
    if parent: o.parent=parent
    return o
def mesh(name,v,f,mat=None,smooth=False,uv=None,parent=None):
    m=bpy.data.meshes.new(name); m.from_pydata([tuple(x) for x in v],[],[tuple(map(int,x)) for x in f]); m.update()
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    if uv is not None:
        u=m.uv_layers.new(name='UV'); idx=np.zeros(len(m.loops),int); m.loops.foreach_get('vertex_index',idx); u.data.foreach_set('uv',np.asarray(uv,float)[idx].ravel())
    return obj(name,m,mat,parent)
def box(name,lo,hi,mat,bevel=0,parent=None):
    lo=np.array(lo,float);hi=np.array(hi,float); c=(lo+hi)/2;h=(hi-lo)/2
    v=[(x*h[0],y*h[1],z*h[2]) for x in(-1,1) for y in(-1,1) for z in(-1,1)]
    o=mesh(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mat,parent=parent); o.location=c
    if bevel: b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=3
    return o
def sphere_data(seg=24,ring=14):
    v=[(0,0,1)];f=[]
    for i in range(1,ring):
        a=math.pi*i/ring
        for j in range(seg): b=2*math.pi*j/seg; v.append((math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)))
    v.append((0,0,-1)); e=len(v)-1
    for j in range(seg):
        k=(j+1)%seg; f.append((0,1+j,1+k)); f.append((e,e-seg+k,e-seg+j))
        for i in range(ring-2): a=1+i*seg; f.append((a+j,a+seg+j,a+seg+k,a+k))
    return np.array(v),f
def sph(name,loc,scale,mat,parent=None,seg=24):
    v,f=sphere_data(seg,max(8,seg//2+2)); o=mesh(name,v,f,mat,True,parent=parent); o.location=loc; o.scale=(scale,)*3 if np.isscalar(scale) else scale; return o
class Tube:
    def __init__(s,name,mat,npts=12,parent=None,res=5):
        c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=1; c.bevel_resolution=res; c.use_fill_caps=True
        sp=c.splines.new('POLY'); sp.points.add(npts-1); sp.use_smooth=True; s.sp=sp; s.n=npts; s.o=obj(name,c,mat,parent)
    def set(s,p,r):
        p=np.asarray(p,float); r=np.broadcast_to(np.asarray(r,float),(len(p),))
        x=np.linspace(0,len(p)-1,s.n); i=np.clip(np.floor(x).astype(int),0,len(p)-2); f=(x-i)
        q=p[i]*(1-f[:,None])+p[i+1]*f[:,None]; rr=r[i]*(1-f)+r[i+1]*f
        s.sp.points.foreach_set('co',np.c_[q,np.ones(s.n)].ravel()); s.sp.points.foreach_set('radius',rr); s.o.data.update_tag()
        return s
def catmull(P,n=200):
    P=np.asarray(P,float); P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); out=[]; k=len(P)-3
    for x in np.linspace(0,k-1e-9,n):
        i=int(x);t=x-i;a,b,c,d=P[i:i+4]; out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return np.array(out)
class Path:
    def __init__(s,P,roll=None):
        s.P=np.asarray(P,float); d=np.linalg.norm(np.diff(s.P,axis=0),axis=1); s.s=np.r_[0,np.cumsum(d)]; s.L=s.s[-1]; s.roll=np.zeros(len(P)) if roll is None else roll
    def at(s,u):
        u=clamp(u,0,s.L); p=np.array([np.interp(u,s.s,s.P[:,k]) for k in range(3)]); e=.15
        q=np.array([np.interp(clamp(u+e,0,s.L),s.s,s.P[:,k])-np.interp(clamp(u-e,0,s.L),s.s,s.P[:,k]) for k in range(3)]); T=q/np.linalg.norm(q)
        side=np.cross((0,0,1),T); side/=np.linalg.norm(side); up=np.cross(T,side); r=np.interp(u,s.s,s.roll)
        return p,T,side*math.cos(r)+up*math.sin(r),up*math.cos(r)-side*math.sin(r)
def sweep(path,prof,u0,u1,n):
    """prof: (k,2) side/up offsets, returns verts, uv"""
    vs=[];uv=[]; w=np.r_[0,np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))]
    for u in np.linspace(u0,u1,n):
        p,T,S,U=path.at(u); pr=prof(u) if callable(prof) else prof
        vs.append(p+pr[:,:1]*S+pr[:,1:]*U); uv.append(np.c_[w,np.full(len(pr),u)])
    return np.vstack(vs),np.vstack(uv)
def gridfaces(n,k): return [(i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1) for i in range(n-1) for j in range(k-1)]
class Strip:
    def __init__(s,name,path,prof,mat,n=120,solid=0,uvscroll=False):
        s.path=path;s.prof=prof;s.n=n; v,uv=sweep(path,prof,0,path.L,n); s.o=mesh(name,v,gridfaces(n,len(prof)),mat,True,uv)
        if solid: m=s.o.modifiers.new('s','SOLIDIFY'); m.thickness=solid; m.offset=-1
    def set(s,u0,u1,prof=None,path=None):
        if prof is not None: s.prof=prof
        if path is not None: s.path=path
        v,uv=sweep(s.path,s.prof,u0,max(u1,u0+.01),s.n); me=s.o.data; me.vertices.foreach_set('co',v.ravel())
        idx=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',idx); me.uv_layers[0].data.foreach_set('uv',uv[idx].ravel()); me.update()
class Blobs:
    def __init__(s,name,N,mat,seg=10):
        s.v,f=sphere_data(seg,7); k=len(s.v); s.N=N; F=[tuple(x+i*k for x in q) for i in range(N) for q in f]
        s.o=mesh(name,np.zeros((N*k,3)),F,mat,True); s.hide()
    def set(s,c,r,sc=None):
        c=np.asarray(c,float).reshape(-1,3); r=np.broadcast_to(np.asarray(r,float),(len(c),)); C=np.zeros((s.N,3)); C[:]=(0,0,-90); R=np.zeros(s.N); m=min(s.N,len(c)); C[:m]=c[:m]; R[:m]=r[:m]
        v=s.v if sc is None else s.v*np.array(sc)
        s.o.data.vertices.foreach_set('co',(C[:,None]+R[:,None,None]*v[None]).ravel()); s.o.data.update(); s.o.hide_render=False
    def hide(s): s.o.hide_render=True
# ---------------- characters
def P(**k):
    b=dict(chest=(0,0,.46),head=(.03,0,.90),elL=(0,.30,.22),haL=(.10,.29,-.02),elR=(0,-.30,.22),haR=(.10,-.29,-.02),knL=(.03,.11,-.36),ftL=(0,.12,-.70),knR=(.03,-.11,-.36),ftR=(0,-.12,-.70)); b.update(k); return {a:V(*c) for a,c in b.items()}
POSE=dict(stand=P(),
 sit=P(chest=(-.16,0,.43),head=(-.10,0,.88),elL=(-.10,.42,.66),haL=(-.06,.50,1.04),elR=(-.10,-.42,.66),haR=(-.06,-.50,1.04),knL=(.38,.13,.13),ftL=(.74,.15,.02),knR=(.38,-.13,.13),ftR=(.74,-.15,.02)),
 burn=P(chest=(-.05,0,.46),head=(.03,0,.90),elL=(.14,.34,.32),haL=(.36,.20,.20),elR=(.14,-.34,.32),haR=(.36,-.20,.20),knL=(.36,.13,.20),ftL=(.70,.15,.02),knR=(.36,-.13,.20),ftR=(.70,-.15,.02)),
 fly=P(chest=(.12,0,.45),head=(.22,0,.86),elL=(.1,.42,.62),haL=(.18,.62,.86),elR=(.1,-.42,.62),haR=(.18,-.62,.86),knL=(-.08,.22,-.34),ftL=(-.28,.34,-.58),knR=(.1,-.2,-.34),ftR=(-.05,-.34,-.62)),
 cheer=P(elL=(.02,.38,.66),haL=(.04,.40,1.05),elR=(.02,-.38,.66),haR=(.04,-.40,1.05)),
 laugh=P(chest=(-.09,0,.46),head=(-.14,0,.90),elL=(.16,.34,.34),haL=(.20,.08,.22),elR=(.25,-.28,.46),haR=(.58,-.24,.56)),
 hips=P(elL=(-.04,.44,.26),haL=(.02,.20,.06),elR=(-.04,-.44,.26),haR=(.02,-.20,.06)),
 nose=P(chest=(-.04,0,.46),head=(-.06,0,.9),elL=(.10,.36,.34),haL=(.20,.05,.84),elR=(.0,-.38,.3),haR=(.2,-.5,.3)),
 hose=P(elL=(.08,.34,.28),haL=(.38,.10,.30),elR=(.10,-.32,.26),haR=(.34,-.06,.22)),
 swim=P(elL=(.14,.42,.48),haL=(.28,.66,.42),elR=(.14,-.42,.48),haR=(.28,-.66,.42),knL=(.08,.15,-.34),ftL=(-.08,.17,-.66),knR=(.16,-.15,-.32),ftR=(.05,-.17,-.66)),
 drop=P(elR=(.16,-.30,.36),haR=(.50,-.22,.42),elL=(.0,.36,.26),haL=(.02,.20,.06)),
 shrug=P(elL=(.06,.36,.24),haL=(.22,.50,.40),elR=(.06,-.36,.24),haR=(.22,-.50,.40)))
def mixpose(a,b,t):
    a=POSE[a] if isinstance(a,str) else a; b=POSE[b] if isinstance(b,str) else b
    return {k:a[k]*(1-t)+b[k]*t for k in a}
def bend(a,b,c,n=10):
    t=np.linspace(0,1,n)[:,None]; m=2*b-(a+c)/2; m=b*.35+m*.65
    return (1-t)**2*a+2*t*(1-t)*m+t*t*c
M={}
def cm(name,col,**k):
    if name not in M: M[name]=clay(name,col,**k)
    return M[name]
class Char:
    def __init__(s,name,top=(.02,.42,.42),shorts=(.9,.32,.05),skin=(.86,.58,.42),hair=(.10,.045,.02),style='short',legs=True):
        s.r=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(s.r); r=s.r
        sk=clay(name+'sk',skin,.5); s.sk=sk; tp=clay(name+'tp',top,.7); sh=clay(name+'sh',shorts,.7); ha=clay(name+'ha',hair,.6); s.lm=clay(name+'lg',skin,.5); s.skin=skin
        wh=cm('eyew',(.9,.9,.9),rough=.25); bk=cm('eyeb',(.012,.01,.01),rough=.2); mo=cm('mouth',(.16,.012,.015)); to=cm('tongue',(.75,.16,.16))
        s.torso=Tube(name+'t',tp,16,r); s.neck=Tube(name+'nk',sk,6,r); s.pel=sph(name+'pl',(0,0,0),(.165,.185,.14),sh,r)
        s.arm={};s.hand={};s.leg={};s.foot={};s.th={}
        for k in 'LR':
            s.arm[k]=Tube(name+'a'+k,tp,14,r); s.hand[k]=sph(name+'h'+k,(0,0,0),.082,sk,r,16); s.leg[k]=Tube(name+'l'+k,s.lm,14,r); s.th[k]=Tube(name+'s'+k,sh,8,r); s.foot[k]=sph(name+'f'+k,(0,0,0),(.13,.075,.065),s.lm,r,16)
        s.sho=sph(name+'sh',(0,0,0),(.15,.205,.11),tp,r)
        s.hd=bpy.data.objects.new(name+'hd',None); bpy.context.scene.collection.objects.link(s.hd); s.hd.parent=r; h=s.hd
        sph(name+'H',(0,0,0),(.245,.235,.26),sk,h,32); sph(name+'n',(.245,0,-.03),.035,sk,h,12)
        for y in(-1,1): sph(name+'ea',(.0,y*.235,-.02),(.045,.03,.06),sk,h,12)
        s.eye=[];s.brow=[]
        for y in(-1,1):
            e=bpy.data.objects.new('e',None); bpy.context.scene.collection.objects.link(e); e.parent=h; e.location=(.205,y*.088,.045); e.rotation_euler=(0,0,y*.33); s.eye.append(e)
            sph('ew',(0,0,0),(.028,.052,.062),wh,e,16); sph('ep',(.022,-y*.006,0),(.014,.028,.034),bk,e,12); sph('eg',(.034,-y*.006+.01,.013),.007,wh,e,8)
            b=Tube('br',ha,5,h,3); s.brow.append(b)
        s.sm=Tube('sm',mo,9,h,3); s.om=sph('om',(.215 if style!='beard' else .238,0,-.125),(.03,.06,.05),mo,h,16); s.tx=.224 if style!='beard' else .252; s.tg=sph('tg',(.222,0,-.135),(.02,.035,.018),to,h,12)
        # hair cap
        v,f=sphere_data(36,22); v=v.copy(); rs=np.random.RandomState(len(name)+3)
        for i,p in enumerate(v):
            lim=(.34 if p[0]>.25 else -.12 if style!='long' else -.95)
            lim+= .10*math.sin(p[1]*9) if p[0]>.25 else 0
            k=1.0 if p[2]>lim else .86; a=math.atan2(p[1],p[0]); k*=1+.035*math.sin(a*7+p[2]*5); v[i]=p*np.array((.275,.268,.295))*k+V(-.018,0,.02)
            if style=='long' and p[2]<0 and p[0]<.1: v[i][2]*=1.25
        mesh(name+'hair',v,f,ha,True,parent=h)
        if style=='short':
            for k in range(3): Tube('tuft',ha,6,h,3).set([(-.02,-.03+.03*k,.28),(.02-.05*k,-.03+.04*k,.35),(.07-.05*k,-.03+.05*k,.36)],[.03,.02,.004])
        if style=='bun': sph('bun',(-.08,0,.33),.11,ha,h)
        if style=='beard': (sph('beard',(.085,0,-.20),(.165,.175,.105),ha,h), sph('must',(.222,.04,-.075),(.03,.055,.02),ha,h,12), sph('must',(.222,-.04,-.075),(.03,.055,.02),ha,h,12))
        if style=='cap':
            c=clay(name+'cap',(.55,.05,.05),.6); sph('cap',(-.01,0,.09),(.29,.285,.235),c,h); sph('brim',(.25,0,.13),(.17,.17,.02),c,h)
        s.objs=[o for o in bpy.data.objects if s._under(o)]
        s.face(); s.pose('stand')
    def _under(s,o):
        while o: 
            if o==s.r: return True
            o=o.parent
        return False
    def show(s,v):
        for o in s.objs: o.hide_render=not v
        s.vis=v
        if v: s.face(*s.fc)
    def face(s,mouth=0,eye=1.,brow=0.,look=0):
        """mouth 0 smile .. 1 open, -1 frown; brow + worried, - angry"""
        s.fc=(mouth,eye,brow); op=mouth>.15
        h=not getattr(s,'vis',True); s.sm.o.hide_render=op or h; s.om.hide_render=(not op) or h; s.tg.hide_render=(not op) or h
        y=np.linspace(-1,1,7); c=.035 if mouth>=0 else -.03
        s.sm.set([(s.tx-.002-.03*q*q,.075*q,-.125+c*q*q) for q in y],[.006,.012,.014,.014,.014,.012,.006])
        if op: s.om.scale=(.035,.05+.02*mouth,.02+.06*mouth); s.tg.location=(s.tx,0,-.125-.045*mouth)
        for e in s.eye: e.scale=(1,eye**.5,eye)
        for b,yy in zip(s.brow,(-1,1)): b.set([(.215,yy*.045,.135+.03*brow+.02*(eye-1)*3),(.222,yy*.09,.15+.02*(eye-1)*3),(.19,yy*.14,.135-.03*brow+.02*(eye-1)*3)],[.01,.015,.008])
    def pose(s,a,b=None,t=0,headturn=0,headtilt=0,off=None):
        p=mixpose(a,b,t) if b else (POSE[a] if isinstance(a,str) else a); p=dict(p)
        if off: 
            for k,v in off.items(): p[k]=p[k]+V(*v)
        c=p['chest']; s.torso.set(bend(V(0,0,0),c*.5+V(.01,0,0),c,8),[.165,.17,.172,.172,.17,.165,.15,.10]); s.sho.location=c-V(0,0,.05)
        for k,y in(('L',1),('R',-1)):
            sh=c+V(0,y*.165,-.04); q=bend(sh,p['el'+k],p['ha'+k]); s.arm[k].set(q,np.linspace(.088,.062,10)); s.hand[k].location=p['ha'+k]
            h=V(0,y*.095,-.02); q=bend(h,p['kn'+k],p['ft'+k]); s.leg[k].set(q,np.linspace(.105,.07,10)); s.th[k].set(q[:5],[.118,.122,.124,.126,.126]); d=p['ft'+k]-p['kn'+k]
            d=d/np.linalg.norm(d); f=s.foot[k]
            if d[2]<-.6: f.location=p['ft'+k]+V(.05,0,0); f.rotation_euler=(0,0,0)
            else: f.location=p['ft'+k]+V(.02,0,.05); f.rotation_euler=(0,-1.2,0)
        s.neck.set([c-V(0,0,.06),p['head']],[.085,.08]); s.hd.location=p['head']; s.hd.rotation_euler=(0,headtilt,headturn)
    def place(s,pos,fwd=(1,0,0),up=(0,0,1),sc=1.,spin=0):
        f=np.array(fwd,float); f/=np.linalg.norm(f); u=np.array(up,float); l=np.cross(u,f); l/=np.linalg.norm(l); u=np.cross(f,l)
        m=Matrix([[f[i],l[i],u[i],0] for i in range(3)]+[[0,0,0,1]])
        if spin: m=m@Matrix.Rotation(spin,4,'Y')
        s.r.matrix_world=Matrix.Translation(Vector(pos))@m@Matrix.Scale(sc,4)
    def stand(s,x,y,yaw=0,z=0,sc=1.): s.place((x,y,z+.765*sc),(math.cos(yaw),math.sin(yaw),0),sc=sc)
