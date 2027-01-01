"""Blender building blocks for the zip line Short: materials, world, characters, rigging helpers.
World: X = house -> school, Y = away from camera, Z = up. Soil is cut open at y=0."""
import bpy, math, random
import numpy as np
from mathutils import Vector as V, Matrix as M, Euler
pi=math.pi
SKY=(.66,.64,.68)
# ---------- maths ----------
def cl(x,a=0.,b=1.): return max(a,min(b,x))
def ss(t,a,b):
    x=cl((t-a)/(b-a)); return x*x*(3-2*x)
def lin(t,a,b): return cl((t-a)/(b-a))
def mix(a,b,k): return a+(b-a)*k
def back(t,a,b):
    x=cl((t-a)/(b-a))-1; return 1+2.7*x**3+1.7*x*x
# ---------- scene ----------
def reset(w=720,h=1280,samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    s=bpy.context.scene; r=s.render
    r.engine='CYCLES'; c=s.cycles
    c.device='CPU'; c.samples=samples; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    c.use_light_tree=False; c.use_adaptive_sampling=True; c.adaptive_threshold=.05
    c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=2; c.transparent_max_bounces=40
    c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4
    r.resolution_x=w; r.resolution_y=h; r.use_persistent_data=True
    r.image_settings.file_format='PNG'
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=.72
    w_=bpy.data.worlds.new('w'); s.world=w_; w_.use_nodes=True
    nt=w_.node_tree; bg=nt.nodes['Background'] if 'Background' in nt.nodes else nt.nodes.new('ShaderNodeBackground')
    out=next((n for n in nt.nodes if n.type=='OUTPUT_WORLD'),None) or nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs[0],out.inputs[0])
    tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'],sx.inputs[0]); nt.links.new(sx.outputs[2],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
    e=cr.color_ramp.elements; e[0].position=0; e[0].color=(.86,.76,.72,1); e[1].position=.45; e[1].color=(.55,.54,.64,1)
    bg.inputs[1].default_value=1.0
    l=bpy.data.lights.new('sun','SUN'); l.energy=2.6; l.angle=.12; l.color=(1,.93,.84)
    o=bpy.data.objects.new('sun',l); o.rotation_euler=(math.radians(48),0,math.radians(-32)); link(o)
    cam=bpy.data.cameras.new('cam'); cam.sensor_fit='HORIZONTAL'; cam.sensor_width=36; cam.lens=60; cam.clip_end=500
    co=bpy.data.objects.new('cam',cam); link(co); s.camera=co
def link(o): bpy.context.scene.collection.objects.link(o); return o
def cam(tx,tz,width,yaw=0,pitch=4,ty=1.5,shake=0,t=0):
    """Frame `width` metres at the target; yaw>0 looks from the left, pitch>0 looks down."""
    c=bpy.context.scene.camera; d=width*c.data.lens/36
    y,p=math.radians(yaw),math.radians(pitch)
    dr=V((math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),-math.sin(p)))
    tg=V((tx+shake*math.sin(t*71),ty,tz+shake*math.sin(t*93+1)))
    c.location=tg-dr*d; c.rotation_euler=dr.to_track_quat('-Z','Y').to_euler()
# ---------- materials ----------
MATS={}
def mat(name,col,rough=.6,metal=0,var=0,scale=6,bump=0,bscale=30,sss=0,emit=0,haze=False,coat=0,coord='Object'):
    if name in MATS: return MATS[name]
    m=bpy.data.materials.new(name); MATS[name]=m; m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    b=next(n for n in N if n.type=='BSDF_PRINCIPLED'); out=next(n for n in N if n.type=='OUTPUT_MATERIAL')
    c=(*col,1); b.inputs['Base Color'].default_value=c; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.02,.008,.005); b.inputs['Subsurface Scale'].default_value=1
    if coat: b.inputs['Coat Weight'].default_value=coat
    if emit: b.inputs['Emission Color'].default_value=c; b.inputs['Emission Strength'].default_value=emit
    if var or bump:
        tc=N.new('ShaderNodeTexCoord')
    if var:
        n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=5; L.new(tc.outputs[coord],n.inputs['Vector'])
        r=N.new('ShaderNodeValToRGB'); L.new(n.outputs[0],r.inputs[0]); e=r.color_ramp.elements
        e[0].position=.3; e[1].position=.7; e[0].color=(*[x*(1-var) for x in col],1); e[1].color=(*[min(1,x*(1+var)) for x in col],1); L.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bscale; n.inputs['Detail'].default_value=4; L.new(tc.outputs[coord],n.inputs['Vector'])
        bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02; L.new(n.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    if haze: add_haze(m)
    return m
def add_haze(m,a=16,b_=120,mx=.82):
    nt=m.node_tree;N=nt.nodes;L=nt.links; out=next(n for n in N if n.type=='OUTPUT_MATERIAL'); src=out.inputs[0].links[0].from_socket
    cd=N.new('ShaderNodeCameraData'); mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=a; mr.inputs[2].default_value=b_; mr.inputs[4].default_value=mx
    em=N.new('ShaderNodeEmission'); em.inputs[0].default_value=(.84,.76,.73,1); em.inputs[1].default_value=.95
    lp=N.new('ShaderNodeLightPath'); mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; ms=N.new('ShaderNodeMixShader')
    L.new(cd.outputs['View Distance'],mr.inputs[0]); L.new(mr.outputs[0],mu.inputs[0]); L.new(lp.outputs['Is Camera Ray'],mu.inputs[1])
    L.new(mu.outputs[0],ms.inputs[0]); L.new(src,ms.inputs[1]); L.new(em.outputs[0],ms.inputs[2]); L.new(ms.outputs[0],out.inputs[0])
def soil_mat(name='soil',col=(.33,.215,.135)):
    if name in MATS: return MATS[name]
    m=mat(name,col,.95); nt=m.node_tree;N=nt.nodes;L=nt.links; b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    g=N.new('ShaderNodeNewGeometry')
    def noise(s,d=6,dist=0):
        n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=s; n.inputs['Detail'].default_value=d; n.inputs['Distortion'].default_value=dist; L.new(g.outputs['Position'],n.inputs['Vector']); return n
    a=noise(.9,8,.4); r=N.new('ShaderNodeValToRGB'); L.new(a.outputs[0],r.inputs[0]); e=r.color_ramp.elements
    e[0].position=.3;e[1].position=.72; e[0].color=(*[x*.72 for x in col],1); e[1].color=(*[x*1.3 for x in col],1); L.new(r.outputs[0],b.inputs['Base Color'])
    f=noise(3.2,7,1.2); r2=N.new('ShaderNodeValToRGB'); L.new(f.outputs[0],r2.inputs[0]); e=r2.color_ramp.elements; e[0].position=.44;e[1].position=.56
    h=noise(14,5); ad=N.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.35; L.new(h.outputs[0],ad.inputs[0]); L.new(r2.outputs[0],ad.inputs[2])
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.55; bp.inputs['Distance'].default_value=.06; L.new(ad.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    return m
def tex_mat(name,kind,c1,c2,mortar,scale,rough=.8):
    """Brick or siding, mapped by world position so walls line up."""
    if name in MATS: return MATS[name]
    m=mat(name,c1,rough); nt=m.node_tree;N=nt.nodes;L=nt.links; b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    g=N.new('ShaderNodeTexCoord'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Object'],sp.inputs[0])
    ad=N.new('ShaderNodeMath'); L.new(sp.outputs[0],ad.inputs[0]); L.new(sp.outputs[1],ad.inputs[1]); co=N.new('ShaderNodeCombineXYZ'); L.new(ad.outputs[0],co.inputs[0]); L.new(sp.outputs[2],co.inputs[1])
    t=N.new('ShaderNodeTexBrick'); L.new(co.outputs[0],t.inputs['Vector']); t.inputs['Color1'].default_value=(*c1,1); t.inputs['Color2'].default_value=(*c2,1); t.inputs['Mortar'].default_value=(*mortar,1)
    t.inputs['Scale'].default_value=scale
    if kind=='siding': t.inputs['Brick Width'].default_value=40; t.inputs['Row Height'].default_value=.2; t.inputs['Mortar Size'].default_value=.012; t.inputs['Mortar Smooth'].default_value=.6
    else: t.inputs['Mortar Size'].default_value=.018; t.inputs['Mortar Smooth'].default_value=.2
    L.new(t.outputs[0],b.inputs['Base Color']); bp=N.new('ShaderNodeBump'); bp.invert=True; bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.02; L.new(t.outputs[1],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    return m
def puff_mat(name,col,dens=.7,emit=0):
    if name in MATS: return MATS[name]
    m=mat(name,col,1,emit=emit); nt=m.node_tree;N=nt.nodes;L=nt.links; b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    tc=N.new('ShaderNodeTexCoord'); ln=N.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; L.new(tc.outputs['Object'],ln.inputs[0])
    mr=N.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value=1; mr.inputs[2].default_value=.1; L.new(ln.outputs['Value'],mr.inputs[0])
    oi=N.new('ShaderNodeObjectInfo'); n=N.new('ShaderNodeTexNoise'); n.noise_dimensions='4D'; n.inputs['Scale'].default_value=1.7; L.new(tc.outputs['Object'],n.inputs['Vector'])
    mm=N.new('ShaderNodeMath');mm.operation='MULTIPLY';mm.inputs[1].default_value=50;L.new(oi.outputs['Random'],mm.inputs[0]);L.new(mm.outputs[0],n.inputs['W'])
    n2=N.new('ShaderNodeMapRange'); n2.inputs[1].default_value=.35;n2.inputs[2].default_value=.65; L.new(n.outputs[0],n2.inputs[0])
    a=N.new('ShaderNodeMath');a.operation='MULTIPLY';L.new(mr.outputs[0],a.inputs[0]);L.new(n2.outputs[0],a.inputs[1])
    c=N.new('ShaderNodeMath');c.operation='MULTIPLY';L.new(a.outputs[0],c.inputs[0]); L.new(oi.outputs['Alpha'],c.inputs[1])
    d=N.new('ShaderNodeMath');d.operation='MULTIPLY';d.inputs[1].default_value=dens;L.new(c.outputs[0],d.inputs[0]); L.new(d.outputs[0],b.inputs['Alpha'])
    return m
# ---------- meshes ----------
def mesh(name,vs,fs,m,smooth=True,parent=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs],[],fs); me.update()
    if m: me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=link(bpy.data.objects.new(name,me)); o.parent=parent; return o
def inst(o,loc=(0,0,0),rot=(0,0,0),sc=1,parent=None):
    n=link(bpy.data.objects.new(o.name,o.data)); n.location=loc; n.rotation_euler=rot; n.scale=(sc,)*3 if not hasattr(sc,'__len__') else sc; n.parent=parent
    for md in o.modifiers:
        k=n.modifiers.new(md.name,md.type)
        if md.type=='BEVEL': k.width=md.width;k.segments=md.segments
    return n
def empty(parent=None,loc=(0,0,0)):
    o=link(bpy.data.objects.new('e',None)); o.parent=parent; o.location=loc; return o
def box(x0,x1,y0,y1,z0,z1,m,bev=.015,parent=None,name='box'):
    c=V(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)); h=V((x1-x0,y1-y0,z1-z0))/2
    vs=[(sx*h.x,sy*h.y,sz*h.z) for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)]
    o=mesh(name,vs,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,False,parent); o.location=c
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=min(bev,min(h)*.9); b.segments=2
    return o
def ball(c,r,m,parent=None,seg=24,name='ball'):
    r=(r,)*3 if not hasattr(r,'__len__') else r
    vs=[];fs=[];k=seg//2
    for i in range(k+1):
        a=pi*i/k
        for j in range(seg): b=2*pi*j/seg; vs.append((math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)))
    for i in range(k):
        for j in range(seg): q=(j+1)%seg; fs.append((i*seg+j,(i+1)*seg+j,(i+1)*seg+q,i*seg+q))
    o=mesh(name,vs,fs,m,True,parent); o.location=c; o.scale=r; return o
class Tube:
    """Smooth tube through points; update with set()."""
    def __init__(s,n,m,ring=12,parent=None,name='tube'):
        s.n,s.k=n,ring; fs=[(i*ring+j,i*ring+(j+1)%ring,(i+1)*ring+(j+1)%ring,(i+1)*ring+j) for i in range(n-1) for j in range(ring)]
        fs+= [tuple(range(ring))[::-1],tuple(range((n-1)*ring,n*ring))]
        s.o=mesh(name,np.zeros((n*ring,3)),fs,m,True,parent); a=np.arange(ring)*2*pi/ring; s.c,s.s=np.cos(a),np.sin(a)
    def set(s,pts,rad,up=(0,1,0)):
        """rad: scalar, per point, or (per point, 2) for [side-along-up, other]."""
        p=np.asarray(pts,float); r=np.asarray(rad,float)
        if r.ndim==0: r=np.full((s.n,2),r)
        elif r.ndim==1: r=np.stack([r,r],1)
        t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9
        u=np.asarray(up,float)[None]-(t@np.asarray(up,float))[:,None]*t; u/=np.linalg.norm(u,axis=1,keepdims=True)+1e-9; w=np.cross(t,u)
        v=p[:,None]+u[:,None]*(s.c[None,:,None]*r[:,None,:1])+w[:,None]*(s.s[None,:,None]*r[:,None,1:])
        me=s.o.data; me.vertices.foreach_set('co',v.reshape(-1).astype('f')); me.update(); s.o.update_tag(); return s
def rod(a,b,r,m,parent=None,ring=12):
    flat=abs((V(b)-V(a)).normalized().y)<.9
    return Tube(2,m,ring,parent).set([a,b],r,up=(0,1,0) if flat else (1,0,0)).o
def bez(a,b,c,n,k=.5):
    """Limb centreline a->b->c with a softly rounded joint."""
    a,b,c=(np.asarray(x,float) for x in(a,b,c)); m1=a+(b-a)*(1-k*.5); m2=b+(c-b)*(k*.5); out=[]
    L=[np.linalg.norm(m1-a),np.linalg.norm(m2-m1),np.linalg.norm(c-m2)]; tot=sum(L)
    for i in range(n):
        d=tot*i/(n-1)
        if d<L[0]: out.append(a+(m1-a)*d/L[0])
        elif d<L[0]+L[1]: q=(d-L[0])/L[1]; out.append((1-q)**2*m1+2*q*(1-q)*b+q*q*m2)
        else: out.append(m2+(c-m2)*(d-L[0]-L[1])/L[2])
    return np.array(out)
# ---------- character ----------
def sculpt_head(skin,parent,sc=1):
    n=64;k=40;vs=[];fs=[]
    bumps=[((1,0,-.13),.17,.105),((1,0,.06),.07,.10),((.80,0,-.66),.10,.30),((.85,.42,-.22),.045,.26),((.85,-.42,-.22),.045,.26),((.92,.33,.08),-.055,.17),((.92,-.33,.08),-.055,.17),((.9,.3,.34),.03,.25),((.9,-.3,.34),.03,.25),((.97,0,-.46),.035,.16),((-.9,0,.3),.07,.6)]
    for i in range(k+1):
        a=pi*i/k
        for j in range(n):
            b=2*pi*j/n; d=np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]); r=1.
            for c,h,s in bumps: c=np.array(c);c=c/np.linalg.norm(c); r+=h*math.exp(-((d-c)**2).sum()/(s*s))
            z=d[2]; w=1-.24*max(0,-z)**1.5; vs.append((d[0]*r*.98*(1-.08*max(0,-z)),d[1]*r*.84*w,z*r*1.1))
    for i in range(k):
        for j in range(n): q=(j+1)%n; fs.append((i*n+j,(i+1)*n+j,(i+1)*n+q,i*n+q))
    o=mesh('head',vs,fs,skin,True,parent); o.scale=(.155*sc,)*3; return o
def hair_mesh(m,parent,style=0):
    rnd=random.Random(style); n=72;k=36;vs=[];fs=[]
    for i in range(k+1):
        a=pi*i/k
        for j in range(n):
            b=2*pi*j/n; d=(math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a))
            line=-.45 if style!=2 else -.95
            edge=mix(line,.52+.07*math.sin(d[1]*9),ss(d[0],-.05,.62))      # hairline: low at the back, high in front
            on=ss(d[2]-edge,-.10,.10); r=.90+on*(.24+.035*math.sin(b*17+d[2]*5)+.02*math.sin(b*31))
            vs.append((d[0]*r*1.0-.03,d[1]*r*.90,d[2]*r*1.1+.02))
    for i in range(k):
        for j in range(n): q=(j+1)%n; fs.append((i*n+j,(i+1)*n+j,(i+1)*n+q,i*n+q))
    o=mesh('hair',vs,fs,m,True,parent); o.scale=(.155,)*3
    return o
CHARS=[]
class Char:
    """Local frame: +x forward, +y left, +z up, origin between the feet. Pose with pose(), place with .root."""
    def __init__(s,name='dave',top=(.02,.30,.27),pants=(.10,.11,.17),shoe=(.72,.05,.03),hair=(.055,.022,.010),skin=(.80,.46,.32),style=0,pack=True,sc=1):
        R=s.root=empty(); s.sc=sc; R.scale=(sc,)*3
        p=name; cloth=mat(p+'top',top,.85,var=.10,scale=9,bump=.25,bscale=60); pm=mat(p+'pant',pants,.85,var=.08,bump=.2,bscale=70); sk=s.skin=mat(p+'skin',skin,.5,sss=.25); sh=mat(p+'shoe',shoe,.4); wh=mat('white',(.85,.84,.80),.45); hm=mat(p+'hair',hair,.55,bump=.6,bscale=25)
        s.torso=Tube(16,cloth,28,R); s.hip=Tube(8,pm,24,R); s.neck=Tube(4,sk,14,R)
        s.hem=Tube(3,cloth,28,R); s.arm=[Tube(20,cloth,16,R) for _ in(0,1)]; s.leg=[Tube(24,pm,18,R) for _ in(0,1)]; s.cuff=[Tube(3,cloth,16,R) for _ in (0,1)]
        s.hand=[]; s.foot=[]
        for sd in(0,1):
            h=empty(R); q=1 if sd else -1
            ball((.0,0,.035),(.027,.040,.046),sk,h,16)
            for i in range(4):
                y=(-.030+.020*i); Tube(6,sk,8,h).set([(0,y,.06),(.006,y,.088),(.022,y,.102),(.040,y,.098),(.050,y,.080),(.048,y,.064)],[.0115,.0115,.011,.0105,.010,.008])
            Tube(5,sk,8,h).set([(0,-q*.03,.03),(.018,-q*.046,.045),(.034,-q*.044,.062),(.046,-q*.032,.07),(.052,-q*.02,.072)],[.013,.0125,.012,.011,.008]); s.hand.append(h)
            f=empty(R); ball((.045,0,.045),(.115,.048,.050),sh,f,20); ball((.0,0,.07),(.055,.046,.055),sh,f,16); ball((.045,0,.012),(.122,.053,.022),wh,f,20); s.foot.append(f)
        H=s.head=empty(R); s.skull=sculpt_head(sk,H)
        if style>=0: hair_mesh(hm,H,style)
        s.tuft=[]; CHARS.append(s)
        if style==0:
            for a,b in((-.02,.05),(.03,0),(.01,-.05)): s.tuft.append(Tube(5,hm,7,H).set([(a,b,.17),(a+.005,b*1.1,.205),(a+.025,b*1.3,.232),(a+.055,b*1.4,.243),(a+.08,b*1.5,.236)],[.022,.019,.014,.009,.002]).o)
        for q in(-1,1):
            ball((-.005,q*.126,-.008),(.026,.016,.037),sk,H,16)
            ball((.124,q*.047,.014),(.024,.024,.027),mat('eye',(.9,.9,.88),.15),H,20)
        s.pup=[ball((.143,q*.048,.014),(.0085,.0135,.0155),mat('iris',(.012,.008,.006),.1),H,16) for q in(-1,1)]
        s.lid=[ball((.121,q*.047,.016),(.028,.028,.030),sk,H,16) for q in(-1,1)]
        s.brow=[Tube(5,hm,8,H).set([(.147-.012*abs(j-1),q*(.024+.012*j),.060+.004*math.sin(j*.8)) for j in range(5)],[.003,.006,.0065,.005,.002]).o for q in(-1,1)]
        s.mouth=ball((.136,0,-.075),(.012,.03,.012),mat('mouth',(.16,.02,.02),.5),H,16)
        s.smile=Tube(7,mat('smile',(.45,.14,.11),.5),8,H).set([(.147-.9*(y*y)*4,y,-.073+y*y*9) for y in np.linspace(-.036,.036,7)],[.002,.004,.0045,.0045,.0045,.004,.002]).o
        s.pack=None
        if pack:
            om=mat('pack',(.80,.28,.03),.7,bump=.2,bscale=60); s.pack=empty(R); ball((-.165,0,0),(.085,.13,.17),om,s.pack,24); ball((-.225,0,-.05),(.05,.095,.085),mat('pack2',(.62,.19,.02),.7),s.pack,20)
            s.strap=[Tube(8,mat('strap',(.35,.11,.02),.7),8,R) for _ in(0,1)]
        s.pose()
    def ik(s,a,c,l1,l2,pole):
        a,c=V(a),V(c); d=c-a; L=min(d.length,(l1+l2)*.999); u=d.normalized(); c=a+u*L
        x=(l1*l1-l2*l2+L*L)/(2*L); h=math.sqrt(max(0,l1*l1-x*x)); p=V(pole); p=(p-u*p.dot(u)).normalized(); return a+u*x+p*h,c
    def pose(s,hr=(.03,-.24,.66),hl=(.03,.24,.66),fr=(0,-.085,0),fl=(0,.085,0),px=0,pz=.76,lean=0,hy=0,hp=0,eyes=0,mouth=0,brow=0,twist=0,footp=(0,0),lids=0,hdir=None,roll=0):
        """hr/hl hand targets, fr/fl ankle targets(ground), px/pz pelvis, lean fwd rad, hy/hp head yaw/pitch."""
        P=V((px,0,pz)); up=V((math.sin(lean),0,math.cos(lean))); fw=V((math.cos(lean),0,-math.sin(lean)))
        q=[0,.04,.1,.17,.24,.30,.35,.39,.42,.445,.462,.475,.485,.492,.497,.50]; rw=[.135,.142,.142,.138,.142,.152,.160,.162,.156,.140,.115,.090,.070,.058,.050,.046]; rd=[.105,.112,.110,.104,.106,.112,.114,.110,.100,.088,.076,.066,.058,.052,.048,.045]
        pts=[P+up*(x-.03)+fw*(.018*math.sin(x/.5*pi)) for x in q]; s.torso.set(pts,np.stack([rw,rd],1))
        s.hem.set([P+up*z for z in(-.05,-.035,-.01)],[(.134,.106),(.146,.117),(.144,.113)])
        s.hip.set([P+up*z for z in(-.14,-.125,-.10,-.07,-.04,0,.03,.05)],[(.05,.05),(.10,.085),(.125,.098),(.133,.104),(.134,.104),(.13,.10),(.12,.09),(.1,.08)])
        nk=P+up*.455; hc=P+up*.64+fw*.025; s.neck.set([nk,nk+(hc-nk)*.3,nk+(hc-nk)*.6,hc],[.055,.050,.050,.05])
        s.head.location=hc; s.head.rotation_euler=Euler((roll,lean*.5+hp,hy),'XYZ')
        for i,(h,f) in enumerate(((hr,fr),(hl,fl))):
            sd=-1 if i==0 else 1; sh=P+up*.385+V((0,sd*.145,0)); h=V(h); raise_=cl((h.z-sh.z)/.35); sh=sh+up*.035*raise_-V((0,sd*.02*raise_,0))
            e,c=s.ik(sh,h,.255,.235,(-.8+.9*raise_,sd*.55,-.45*(1-raise_)) )
            cen=bez(sh+V((0,-sd*.05,-.01)),e,c,20); r=np.interp(np.linspace(0,1,20),[0,.12,.45,.55,.95,1],[.060,.062,.050,.047,.038,.034]); s.arm[i].set(cen,r)
            d=(c-e).normalized(); s.cuff[i].set([c-d*.02,c-d*.006,c+d*.008],[.039,.042,.038])
            x=V((1,0,0)) if hdir is None else V(hdir); x=x-d*x.dot(d)
            if x.length<.25: x=V((0,0,1))-d*d.z
            x.normalize(); y=d.cross(x); s.hand[i].matrix_local=M.Translation(c)@M((x,y,d)).transposed().to_4x4()
            f=V(f)+V((0,0,.085)); hip=P+V((0,sd*.075,-.05)); k,a=s.ik(hip,f,.345,.335,(1,sd*.12,0))
            s.leg[i].set(bez(hip,k,a-V((0,0,.02)),24,.45),np.interp(np.linspace(0,1,24),[0,.15,.5,.9,1],[.088,.088,.064,.054,.056]))
            s.foot[i].location=a-V((0,0,.085)); s.foot[i].rotation_euler=(0,footp[i],0)
        if s.pack:
            s.pack.matrix_local=M.Translation(P+up*.24)@M((fw,V((0,1,0)),up)).transposed().to_4x4()
            for i in(0,1):
                y=(-1,1)[i]*.095; s.strap[i].set([P+up*u+fw*x+V((0,y,0)) for x,u in((-.1,.33),(-.07,.415),(-.01,.437),(.055,.415),(.100,.35),(.119,.28),(.108,.2),(.05,.13))],[(.020,.008)]*8)
        for i,p in enumerate(s.pup): p.location.y=(-1,1)[i]*.048+eyes*.010
        s.mouth.scale=(.014,.016+.012*mouth,.002+.030*mouth); s.mouth.hide_render=mouth<.05; s.smile.hide_render=mouth>=.05
        for i,l in enumerate(s.lid): l.location=(.121-.012*(1-lids),(-1,1)[i]*.047,.024-.012*lids if lids else .026)
        for b in s.brow: b.location.z=.014*brow
    def put(s,x,y,z,yaw=0,tilt=0): s.root.matrix_world=M.Translation((x,y,z))@M.Rotation(tilt,4,'Y')@M.Rotation(math.radians(yaw),4,'Z')@M.Scale(s.sc,4)
    HANG=(.05,1.715)
    def hang(s,x,y,z,yaw=-28,swing=0,kick=0,**k):
        """Hang from a grip at world (x,y,z)."""
        gx,gz=s.HANG; a=dict(hr=(gx,-.13,gz-.085),hl=(gx,.13,gz-.085),fr=(-.06-kick*.25,-.08,.02+abs(kick)*.10),fl=(-.02+kick*.22,.08,.03+abs(kick)*.05),pz=.755,footp=(.55,.45)); a.update(k); s.pose(**a)
        s.root.matrix_world=M.Translation((x,y,z))@M.Rotation(swing,4,'Y')@M.Rotation(math.radians(yaw),4,'Z')@M.Scale(s.sc,4)@M.Translation((-gx,0,-gz))
# ---------- cable ----------
class Cable:
    def __init__(s,kind='steel',n=260,r=.022):
        m=mat('steel',(.42,.43,.46),.28,1) if kind=='steel' else mat('rope',(.55,.36,.17),.95,var=.25,scale=30,bump=.6,bscale=120)
        s.n,s.r=n,r; s.ns=6 if kind=='steel' else 3; s.t=[Tube(n,m,7) for _ in range(s.ns)]; s.pitch=.16 if kind=='steel' else .2
    def set(s,pts,y=1.5):
        """pts: (x,z) or (x,y,z) polyline, resampled."""
        p=np.array([(a[0],y,a[1]) if len(a)==2 else a for a in pts],float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        u=np.linspace(0,d[-1],s.n); q=np.stack([np.interp(u,d,p[:,i]) for i in range(3)],1)
        t=np.gradient(q,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; a=np.cross(t,(0,1,0)); a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-9; b=np.cross(t,a)
        long=d[-1]/s.n>s.pitch/4
        for i,tb in enumerate(s.t):
            ph=(0 if long else 1)*2*pi*u/s.pitch+2*pi*i/s.ns; off=s.r*.55; tb.set(q+off*(np.cos(ph)[:,None]*a+np.sin(ph)[:,None]*b),s.r*(.52 if s.ns==6 else .62))
    def show(s,v):
        for t in s.t: t.o.hide_render=not v
def sagz(x,A,B,load=None,sag=.15):
    """Height of a cable from A to B (x,z); load=(x,dip) makes a V with a slight natural curve."""
    k=(x-A[0])/(B[0]-A[0]); z=mix(A[1],B[1],k)-sag*4*k*(1-k)
    if load:
        l=(load[0]-A[0])/(B[0]-A[0]); l=cl(l,.01,.99); z-=load[1]*(k/l if k<l else (1-k)/(1-l))
    return z
def span(A,B,load=None,sag=.15,n=80): return [(x,sagz(x,A,B,load,sag)) for x in sorted(set(np.linspace(A[0],B[0],n))|({load[0]} if load else set()))]
class Trolley:
    def __init__(s):
        R=s.root=empty(); red=mat('tred',(.62,.045,.03),.35,coat=.4); st=mat('steel2',(.55,.56,.58),.3,1); dk=mat('dark',(.03,.03,.035),.5); br=mat('brass',(.75,.50,.16),.3,1); s.w=[]
        for x in(-.11,.11):
            w=empty(R,(x,0,.078)); pr=[(-.030,.030),(-.030,.080),(-.022,.082),(-.008,.060),(.008,.060),(.022,.082),(.030,.080),(.030,.030)]
            n=40; vs=[(r*math.cos(2*pi*j/n),y,r*math.sin(2*pi*j/n)) for y,r in pr for j in range(n)]; fs=[(i*n+j,i*n+(j+1)%n,((i+1)%8)*n+(j+1)%n,((i+1)%8)*n+j) for i in range(8) for j in range(n)]
            mesh('wheel',vs,fs,st,True,w).data.polygons.foreach_set('use_smooth',[False]*len(fs))
            for j in range(5): a=2*pi*j/5; Tube(2,br,10,w).set([(0.012*math.cos(a),-.018,0.012*math.sin(a)),(.036*math.cos(a),-.018,.036*math.sin(a))],.0085)
            for j in range(6): a=2*pi*(j+.5)/6; rod((.055*math.cos(a),-.0315,.055*math.sin(a)),(.055*math.cos(a),-.028,.055*math.sin(a)),.0115,dk,w)
            Tube(2,br,20,w).set([(0,-.05,0),(0,.05,0)],.015,up=(1,0,0)); s.w.append(w)
        def plate(y):
            out=[(-.155,.078),(-.15,.11),(-.12,.13),(.12,.13),(.15,.11),(.155,.078),(.10,-.06),(.05,-.14),(-.05,-.14),(-.10,-.06)]
            n=len(out); vs=[(x,y-.006,z) for x,z in out]+[(x,y+.006,z) for x,z in out]; fs=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i)[::-1] for i in range(n)]
            return mesh('plate',vs,fs,red,False,R)
        plate(.045); out=box(-.13,.13,-.052,-.040,.066,.090,red,.005,R); box(-.014,.014,-.052,-.040,-.13,.09,red,.005,R)
        for x in(-.11,.11): Tube(2,br,6,R).set([(x,-.066,.078),(x,-.05,.078)],.017,up=(1,0,0))
        s.h=empty(R,(0,0,-.10)); rod((0,0,0),(0,0,-.30),.013,st,s.h); b=s.bar=empty(s.h,(0,0,-.30)); Tube(2,dk,14,b).set([(0,-.21,0),(0,.21,0)],.017,up=(1,0,0)); [ball((0,y,0),.021,red,b,12) for y in(-.215,.215)]
    def put(s,x,y,z,slope=0,swing=0,yaw=-28,dist=None):
        s.root.matrix_world=M.Translation((x,y,z))@M.Rotation(-slope,4,'Y'); s.h.rotation_euler=(0,slope+swing,0); s.bar.rotation_euler=(0,0,math.radians(yaw))
        for w in s.w: w.rotation_euler=(0,(x if dist is None else dist)/.06,0)
        s.x,s.y,s.z,s.sl,s.sw=x,y,z,slope,swing
    def grip(s):
        p=V((s.x,s.y,s.z))+M.Rotation(-s.sl,3,'Y')@V((0,0,-.10)); return p+M.Rotation(s.sw,3,'Y')@V((0,0,-.30))
# ---------- world ----------
def grass_patch(m,sz=2.,n=5200,h=.13,seed=1):
    r=np.random.default_rng(seed); x,y=r.uniform(0,sz,(2,n)); a=r.uniform(0,2*pi,n); hh=h*r.uniform(.5,1.25,n); w=.0065; le=hh*r.uniform(.1,.6,n); b=r.uniform(0,2*pi,n)
    dx,dy=np.cos(a)*w,np.sin(a)*w; lx,ly=np.cos(b)*le,np.sin(b)*le
    v=np.stack([np.stack([x-dx,y-dy,0*x],1),np.stack([x+dx,y+dy,0*x],1),np.stack([x+dx*.7+lx*.35,y+dy*.7+ly*.35,hh*.6],1),np.stack([x-dx*.7+lx*.35,y-dy*.7+ly*.35,hh*.6],1),np.stack([x+lx,y+ly,hh],1)],1).reshape(-1,3)
    me=bpy.data.meshes.new('grass'); i=np.arange(n)*5; fs=[t for k in i.tolist() for t in((k,k+1,k+2,k+3),(k+3,k+2,k+4))]; me.from_pydata(v.tolist(),[],fs); me.materials.append(m); return me
def tree(seed=0,h=5.2,leaf=(.33,.42,.29)):
    R=empty(); r=np.random.default_rng(seed); bark=mat('bark',(.10,.060,.038),.9,var=.3,bump=.8,bscale=12,haze=True); lm=mat('leaf%d'%(seed%3),tuple(np.array(leaf)*(1+.12*(seed%3-1))),.7,var=.3,scale=2.2,haze=True)
    th=h*.42; Tube(8,bark,12,R).set([(.06*math.sin(i*1.1+seed),.0,th*1.35*i/7) for i in range(8)],np.linspace(.17,.07,8))
    cs=[(0,0,h*.72,h*.27)]
    for i in range(8):
        a=2*pi*i/8+r.uniform(0,.6); d=h*r.uniform(.16,.25); z=h*r.uniform(.52,.86); cs.append((math.cos(a)*d,math.sin(a)*d,z,h*r.uniform(.13,.2)))
        Tube(4,bark,7,R).set([(0,0,th*.9),(math.cos(a)*d*.4,math.sin(a)*d*.4,mix(th,z,.45)),(math.cos(a)*d*.8,math.sin(a)*d*.8,mix(th,z,.8)),(math.cos(a)*d,math.sin(a)*d,z)],[.06,.045,.03,.015])
    n=9000; c=np.array(cs); w=c[:,3]**2; k=r.choice(len(c),n,p=w/w.sum()); d=r.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); p=c[k,:3]+d*(c[k,3]*r.uniform(.62,1.08,n)**.6)[:,None]
    u=d*.5+r.normal(size=(n,3))*.5; u/=np.linalg.norm(u,axis=1,keepdims=True); s_=np.cross(u,r.normal(size=(n,3))); s_/=np.linalg.norm(s_,axis=1,keepdims=True); L=(h*.021*r.uniform(.7,1.3,n))[:,None]
    v=np.stack([p-u*L,p+s_*L*.42,p+u*L,p-s_*L*.42],1).reshape(-1,3); me=bpy.data.meshes.new('leaves'); me.from_pydata(v.tolist(),[],[(i,i+1,i+2,i+3) for i in range(0,4*n,4)]); me.materials.append(lm); o=link(bpy.data.objects.new('leaves',me)); o.parent=R; return R
def copy_tree(R,x,y,s,rz):
    e=empty(); e.location=(x,y,0); e.rotation_euler.z=rz; e.scale=(s,)*3
    for c in R.children: k=link(bpy.data.objects.new(c.name,c.data)); k.parent=e
    return e
def world(x0=-14,x1=30,road=(7,12),trees=True,hole=None,grassy=10,seed=3,bgh=True):
    """Ground with cut face at y=0. road=(x0,x1) runs away from the camera."""
    rnd=random.Random(seed); g=mat('ground',(.15,.225,.085),.95,var=.35,scale=.8,haze=True); gr=mat('grass',(.20,.29,.11),.7,var=.35,scale=1.3,haze=True); soil=soil_mat()
    a,b=x0-60,x1+60; mesh('gnd',[(a,0,0),(b,0,0),(b,70,0),(a,70,0)],[(0,1,2,3)],g); mesh('soil',[(a,0,-16),(b,0,-16),(b,0,0),(a,0,0)],[(0,1,2,3)],soil)
    mesh('lake',[(a-200,70,-.1),(b+200,70,-.1),(b+200,420,-.1),(a-200,420,-.1)],[(0,1,2,3)],mat('lake',(.62,.66,.70),.25,haze=True))
    me=grass_patch(gr); rd=road or (99,99)
    for i in range(int((x1-x0)/2)+1):
        for j in range(int(grassy/2)):
            x=x0+2*i; 
            if x+2>rd[0]-.45 and x<rd[1]+.45 and road:
                continue
            o=link(bpy.data.objects.new('gp',me)); o.location=(x,j*2,0)
    if road:   # fill the gaps beside the kerbs
        for x,w in((math.floor((rd[0]-.45-x0)/2)*2+x0,0),):
            k=rd[0]-.45-2
            for j in range(int(grassy/2)): o=link(bpy.data.objects.new('gp',me)); o.location=(k,j*2,0); o=link(bpy.data.objects.new('gp',me)); o.location=(rd[1]+.45,j*2,0)
    lip=mat('lip',(.10,.185,.035),.95,var=.45,scale=7,bump=1,bscale=18)          # turf roll hanging over the cut
    def turf(xa,xb):
        n=int((xb-xa)/.05);k=12;r=np.random.default_rng(5); vs=[]
        from mathutils import noise
        for i in range(n+1):
            x=xa+(xb-xa)*i/n
            for j in range(k):
                q=j/(k-1); ang=q*pi*.95; d=noise.noise((x*5.5,q*3,0))*.05+noise.noise((x*16,q*9,3))*.035; drop=.24+.05*noise.noise((x*.9,0,9))
                vs.append((x,.10-math.sin(ang)*(.17+d),.02-q*drop+d*.6))
        fs=[(i*k+j,i*k+j+1,(i+1)*k+j+1,(i+1)*k+j) for i in range(n) for j in range(k-1)]; mesh('turf',vs,fs,lip)
    segs=[(x0,x1)] if not road else [(x0,rd[0]-.2),(rd[1]+.2,x1)]
    if hole: segs=[q for s_ in segs for q in(((s_[0],hole[0]),(hole[1],s_[1])) if s_[0]<hole[0]<s_[1] else (s_,))]
    for s_ in segs: turf(*s_)
    if road:
        asp=mat('asph',(.075,.075,.085),.9,var=.2,scale=3,bump=.5,bscale=60,haze=True); box(rd[0],rd[1],-.06,70,-.28,.02,asp,.01); box(rd[0]-.12,rd[1]+.12,-.045,1,-.62,-.28,mat('gravel',(.30,.27,.24),.95,var=.5,scale=16,bump=1,bscale=22),.01)
        k=mat('kerb',(.45,.44,.42),.9,var=.12,haze=True); box(rd[0]-.22,rd[0],-.08,70,-.35,.13,k,.02); box(rd[1],rd[1]+.22,-.08,70,-.35,.13,k,.02)
        mid=(rd[0]+rd[1])/2; ln=mat('line',(.75,.73,.66),.8,haze=True)
        for j in range(20): box(mid-.07,mid+.07,.6+j*3.2,2.2+j*3.2,.018,.028,ln,0)
    st=mat('stone',(.27,.22,.18),.9,var=.3,bump=.6,bscale=8)
    for i in range(46):
        x,z=rnd.uniform(x0,x1),rnd.uniform(-9,-.7); s_=rnd.uniform(.05,.17); o=ball((x,.02,z),(s_*1.3,s_*.6,s_*.8),st,None,10); o.rotation_euler=(0,rnd.uniform(0,3),0)
    if trees:
        T=[tree(i) for i in range(3)]
        for t in T: t.location=(0,-500,0)
        x=x0-4
        while x<x1+6:
            y=rnd.uniform(9,13)
            if not(road and rd[0]-2.3<x<rd[1]+2.3): copy_tree(T[rnd.randrange(3)],x,y,rnd.uniform(.9,1.25),rnd.uniform(0,6))
            x+=rnd.uniform(4.5,6.5)
        x=x0-15
        while x<x1+20:
            if not(road and rd[0]-3<x<rd[1]+3): copy_tree(T[rnd.randrange(3)],x,rnd.uniform(24,40),rnd.uniform(1,1.5),rnd.uniform(0,6))
            x+=rnd.uniform(4,7)
def house(x1=0,facade=True,upper=True,bath=False):
    """Two-storey house whose right wall is at x1. Returns the group that can rip away (front+right upper wall)."""
    sid=tex_mat('siding','siding',(.70,.62,.47),(.70,.62,.47),(.36,.31,.22),1.0); tr=mat('trim',(.82,.80,.74),.6); roof=tex_mat('roof','brick',(.20,.075,.055),(.26,.10,.07),(.08,.03,.02),3.2); gl=mat('glass',(.30,.42,.50),.08,coat=.6); fl=mat('wood',(.33,.17,.075),.55,var=.25,scale=5); inn=mat('plaster',(.55,.63,.66),.9); inb=mat('plasterb',(.66,.50,.48),.9)
    a=x1-7.4; y0,y1=.7,6
    box(a,x1,y0,y1,0,2.75,sid,.01); box(a-.05,x1+.05,y0-.05,y1,0,.25,mat('found',(.33,.32,.31),.9,var=.1),.01); box(a-.08,x1+.08,y0-.08,y1,2.72,2.95,tr,.02)
    def win(x,z,w=1.1,h=1.2,p=None,y=y0):
        box(x-w/2-.09,x+w/2+.09,y-.07,y+.02,z-h/2-.09,z+h/2+.09,tr,.015,p); box(x-w/2,x+w/2,y-.085,y,z-h/2,z+h/2,gl,.0,p); box(x-.025,x+.025,y-.1,y,z-h/2,z+h/2,tr,.005,p); box(x-w/2,x+w/2,y-.106,y,z-.025,z+.025,tr,.005,p)
    win(x1-1.5,1.5); win(a+1.4,1.5); box(x1-4.3,x1-3.2,y0-.06,y0+.02,.22,2.3,mat('door',(.10,.24,.30),.4,coat=.3),.02); ball((x1-3.35,y0-.1,1.2),.045,mat('brass',(.75,.5,.16),.3,1))
    # upper floor shell
    box(a,x1,y0,y1,2.93,3.0,fl,.005); box(a,x1,y1-.15,y1,3,5.6,inn,0); box(a,a+.15,y0,y1,3,5.6,sid,0); px=x1-4.1; box(px-.06,px+.06,y0+.02,y1,3,5.6,tr,.01)
    box(a+.15,px-.06,y1-.17,y1-.14,3,5.6,inb,0); box(a,x1,y0,y1,5.55,5.68,tr,.01)
    vs=[(a-.35,y0-.35,5.62),(x1+.35,y0-.35,5.62),(x1+.35,y1+.3,5.62),(a-.35,y1+.3,5.62),(a+.9,3.3,7.7),(x1-.9,3.3,7.7)]; mesh('roof',vs,[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(3,2,1,0)],roof,False); box(a-.38,x1+.38,y0-.42,y0-.33,5.55,5.72,tr,.02); box(x1+.3,x1+.42,y0-.42,y1,5.55,5.72,tr,.02)
    l=bpy.data.lights.new('room','AREA'); l.energy=60; l.size=2; l.color=(1,.8,.58); o=link(bpy.data.objects.new('room',l)); o.location=(x1-2,2.4,5.4)
    l=bpy.data.lights.new('room2','AREA'); l.energy=50; l.size=1.6; l.color=(1,.82,.66); o=link(bpy.data.objects.new('room2',l)); o.location=(x1-5.6,2.4,5.4)
    # bedroom furniture
    sh=mat('sheet',(.10,.20,.42),.9,bump=.3,bscale=6); pil=mat('pillow',(.80,.78,.74),.9); box(x1-3.95,x1-1.9,3.3,5.2,3.0,3.35,fl,.03); box(x1-3.9,x1-1.95,3.25,5.15,3.33,3.58,sh,.09); box(x1-3.85,x1-3.35,3.5,5.0,3.55,3.74,pil,.08); box(x1-4.0,x1-3.9,3.25,5.25,3,4.1,fl,.03)
    box(x1-2.9,x1-2.0,y1-.19,y1-.15,4.3,5.2,mat('poster',(.75,.33,.10),.7),.0); ball((x1-2.45,y1-.2,4.75),(.26,.02,.26),mat('poster2',(.9,.78,.35),.7)); rod((x1-1.5,3.5,5.55),(x1-1.5,3.5,5.1),.012,mat('dark',(.03,.03,.035),.5)); ball((x1-1.5,3.5,5.0),.14,mat('lamp',(1,.78,.45),.5,emit=3))
    # bathroom
    if bath:
        w=mat('porc',(.86,.86,.85),.12,coat=.5); c=px-1.55; n=36; prof=[(.30,3.08),(.50,3.1),(.64,3.3),(.70,3.62),(.76,3.66),(.76,3.70),(.68,3.70),(.60,3.35),(.3,3.2)]
        vs=[(c+r*1.45*math.cos(2*pi*j/n),1.75+r*.72*math.sin(2*pi*j/n),z) for r,z in prof for j in range(n)]; mesh('tub',vs,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(8) for j in range(n)],w)
        rnd=random.Random(2); foam=mat('foam',(.92,.94,.97),.6,sss=.1)
        for i in range(90): q=rnd.uniform(0,2*pi); r=rnd.uniform(0,.60); ball((c+r*1.4*math.cos(q),1.75+r*.68*math.sin(q),3.68+rnd.uniform(-.02,.06)),rnd.uniform(.05,.12),foam,None,10)
        tl=mat('tile',(.35,.55,.58),.3); box(a+.15,px-.06,y1-.2,y1-.16,3,4.3,tl,0); house.tub=(c,1.75)
    R=empty(loc=(x1,1.5,4.3)); ox,oz=x1,4.3
    def shift(o): o.location-=V((ox,1.5,oz)); return o
    if facade:
        n0=len(bpy.data.objects); before=set(bpy.data.objects)
        box(a,x1,y0-.02,y0+.1,2.96,5.55,sid,.01,R,'fac'); win(x1-1.6,4.35,p=R,y=y0-.02); win(a+1.7,4.35,p=R,y=y0-.02); box(x1-.13,x1,y0+.1,y1,2.96,5.55,sid,.01,R)
        for o in set(bpy.data.objects)-before: shift(o)
    else:   # cut-open bedroom: right wall is a doorway-sized window with a post
        box(x1-.15,x1,y0,y1,5.15,5.55,sid,.005); box(x1-.15,x1,y0,y1,3,3.16,sid,.005); box(x1-.2,x1+.06,y0-.02,y1,3.14,3.22,tr,.02); box(x1-.2,x1+.05,y0-.02,y1,5.10,5.18,tr,.02); box(x1-.15,x1,2.9,y1,3.16,5.15,sid,.0); box(x1-.17,x1+.03,1.42,1.58,3.2,5.12,tr,.025)
    return R
def school(x=20,y0=.9,plat=None,wall=True):
    br=tex_mat('brick','brick',(.34,.085,.055),(.42,.13,.08),(.50,.43,.36),3.0); tr=mat('trim',(.82,.80,.74),.6); gl=mat('glass',(.30,.42,.50),.08,coat=.6)
    box(x,x+16,y0,10,0,7.2,br,.01); box(x-.12,x+16.1,y0-.12,10.1,7.1,7.5,tr,.03); box(x-.06,x+16,y0-.06,10,0,.4,mat('found',(.33,.32,.31),.9),.01); box(x-.05,x+16,y0-.05,10,3.55,3.75,tr,.01)
    for i in range(5):
        for z in(1.9,5.3): c=x+1.9+i*2.6; box(c-.75,c+.75,y0-.08,y0+.02,z-.85,z+.85,tr,.02); box(c-.65,c+.65,y0-.1,y0,z-.75,z+.75,gl,0); box(c-.03,c+.03,y0-.12,y0,z-.75,z+.75,tr,0); box(c-.65,c+.65,y0-.12,y0,z-.03,z+.03,tr,0)
    def text(s,loc,rot,size,m):
        c=bpy.data.curves.new('t','FONT'); c.body=s; c.size=size; c.extrude=.03; c.align_x='CENTER'; c.align_y='CENTER'; c.materials.append(m); c.font=bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',check_existing=True); o=link(bpy.data.objects.new('t',c)); o.location=loc; o.rotation_euler=rot; return o
    gold=mat('gold',(.85,.62,.18),.35,.6)
    box(x+.5,x+4.9,y0-.14,y0,6.35,7.05,mat('sign',(.06,.11,.20),.5),.02); text('SCHOOL',(x+2.7,y0-.17,6.7),(pi/2,0,0),.56,gold)
    box(x-.14,x,3.2,8.2,6.25,7.0,mat('sign',(.06,.11,.20),.5),.02); text('SCHOOL',(x-.17,5.7,6.62),(pi/2,0,-pi/2),.6,gold)
    if plat is not None:
        wd=mat('deck',(.36,.20,.09),.7,var=.25,scale=6); px=x-3.75
        for i in range(20): box(px+.19*i,px+.19*i+.17,.35,2.9,plat-.08,plat,wd,.012)
        for xx in(px+.1,x-.15):
            for yy in(.45,2.8): box(xx-.07,xx+.07,yy-.07,yy+.07,-.0,plat-.08,wd,.01)
        rod((px+.1,.45,.3),(x-.15,.45,plat-.2),.04,wd); rod((px+.1,2.75,plat),(px+.1,2.75,plat+1),.03,wd); rod((x-.1,2.75,plat),(x-.1,2.75,plat+1),.03,wd); rod((px+.1,2.75,plat+1),(x-.1,2.75,plat+1),.03,wd)
def tower(x,h,y=1.5,w=1.5,plat=True):
    """Lattice tower drawn full height; parent empty lets it be raised."""
    R=empty(); st=mat('tower',(.68,.30,.04),.5,.2,coat=.2); wd=mat('deck',(.36,.20,.09),.7,var=.25,scale=6)
    for sx in(-1,1):
        for sy in(-1,1): rod((x+sx*w/2,y+sy*w/2,0),(x+sx*w/2*.8,y+sy*w/2*.8,h),.06,st,R)
    n=max(2,int(h/1.5))
    for i in range(n):
        z0,z1=h*i/n,h*(i+1)/n; k0,k1=(1-.2*i/n)*w/2,(1-.2*(i+1)/n)*w/2
        for sy in(-1,1): rod((x-k0,y+sy*k0,z0),(x+k1,y+sy*k1,z1),.032,st,R); rod((x+k0,y+sy*k0,z0),(x-k1,y+sy*k1,z1),.032,st,R); rod((x-k1,y+sy*k1,z1),(x+k1,y+sy*k1,z1),.035,st,R)
        for sx in(-1,1): rod((x+sx*k0,y-k0,z0),(x+sx*k1,y+k1,z1),.03,st,R)
    for i in range(10): box(x-1+.2*i,x-1+.2*i+.18,y-.9,y+.9,h-.02,h+.05,wd,.01,R)
    for sy in(.8,): 
        for sx in(-.95,.9): rod((x+sx,y+sy,h),(x+sx,y+sy,h+1),.03,st,R)
        rod((x-.95,y+sy,h+1),(x+.9,y+sy,h+1),.03,st,R)
    for sy in(-.55,.55): rod((x-.15,y+sy,h),(x-.15,y+sy,h+2.2),.06,st,R)
    rod((x-.15,y-.6,h+2.2),(x-.15,y+.6,h+2.2),.07,st,R)
    return R   # cable leaves from (x-.15, h+2.2)
def arrow(m,parent=None,L=.9,w=.07):
    """Flat 3D arrow pointing +x from the origin."""
    o=[(0,w),(L*.6,w),(L*.6,w*2.4),(L,0),(L*.6,-w*2.4),(L*.6,-w),(0,-w)]; n=7; vs=[(x,-.03,z) for x,z in o]+[(x,.03,z) for x,z in o]
    a=mesh('arrow',vs,[(0,1,2,3,4,5,6),tuple(range(13,6,-1))]+[(i,i+7,(i+1)%7+7,(i+1)%7) for i in range(7)],m,False,parent); b=a.modifiers.new('b','BEVEL'); b.width=.012; b.segments=2; return a
class Puffs:
    """Camera-facing soft sprites. set(list of (x,y,z,size,alpha))."""
    def __init__(s,n,m):
        s.o=[mesh('puff',[(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)],[(0,1,2,3)],m,False) for _ in range(n)]
        for o in s.o: o.visible_shadow=False
    def set(s,L):
        c=bpy.context.scene.camera
        for i,o in enumerate(s.o):
            if i<len(L) and L[i][4]>.01 and L[i][3]>0: x,y,z,r,a=L[i]; o.hide_render=False; o.location=(x,y,z); o.scale=(r,)*3; o.color=(1,1,1,a); o.rotation_euler=(0,0,c.rotation_euler.z)
            else: o.hide_render=True
def flames(parent,n=7,sc=1.,seed=0):
    r=random.Random(seed); out=[]
    for i in range(n):
        m=mat('flame%d'%(i%3),[(1,.07,.0),(1,.20,.0),(1,.48,.03)][i%3],1,emit=[1.6,2.0,2.4][i%3]); pr=[(0,0),(.05,.03),(.062,.07),(.05,.13),(.028,.19),(.01,.24),(0,.27)]; k=10
        o=mesh('fl',[(a*math.cos(2*pi*j/k),a*math.sin(2*pi*j/k),z) for a,z in pr for j in range(k)],[(a*k+j,a*k+(j+1)%k,(a+1)*k+(j+1)%k,(a+1)*k+j) for a in range(6) for j in range(k)],m,True,parent); o.location=(r.uniform(-.05,.05),r.uniform(-.15,.15),r.uniform(-.02,.03)); o['s']=sc*(1-.25*(i%3))*r.uniform(.8,1.2); o['p']=r.uniform(0,6); out.append(o)
    return out
def flicker(fl,t,k):
    for o in fl: s=o['s']*k; o.hide_render=s<.02; o.scale=(s,s,max(.01,s*(1+.35*math.sin(t*23+o['p'])))); o.rotation_euler=(.25*math.sin(t*17+o['p']),.25*math.sin(t*19+o['p']*2)-.2,0)
def debris(n,m,size=(.06,.16),seed=0):
    r=random.Random(seed); return [(box(-a,a,-b,b,-c,c,m,.01),[r.uniform(-1,1) for _ in range(6)]) for a,b,c in[(r.uniform(*size),r.uniform(size[0],size[1]*.6),r.uniform(size[0],size[1]*.6)) for _ in range(n)]]
def burst(D,t,o,vel=(4,1.5,3),bias=(0,0,0),floor=.06,spread=(.3,.5,.8)):
    for b,r in D:
        if t<=0: b.hide_render=True; continue
        b.hide_render=False; z=o[2]+r[2]*spread[2]+(bias[2]+abs(r[5])*vel[2])*t-4.9*t*t; b.location=(o[0]+r[0]*spread[0]+(bias[0]+r[3]*vel[0])*t,max(.2,o[1]+r[1]*spread[1]+(bias[1]+r[4]*vel[1])*t),max(floor,z)); k=min(t,1.2); b.rotation_euler=(r[0]*9*k,r[1]*9*k,r[2]*9*k)
