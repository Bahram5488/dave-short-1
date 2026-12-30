import bpy,math,random
import numpy as np
from mathutils import Vector,Matrix,Euler,noise
from scipy.interpolate import CubicSpline
S=bpy.context.scene
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global S; S=bpy.context.scene
def n3(p,f=1,seed=0):
    p=np.asarray(p)*f; r=np.random.RandomState(seed); o=0
    for i in range(5):
        k=r.randn(3)*(1+.7*i); o=o+np.sin(p@k+r.rand()*6.28+1.3*np.sin(p@(r.randn(3)*(1+.5*i))+i))/(1+.5*i)
    return o/2.6
# ---------- materials ----------
FOG={}
def foggroup():
    g=bpy.data.node_groups.new('Fog','ShaderNodeTree')
    g.interface.new_socket('S',in_out='INPUT',socket_type='NodeSocketShader')
    g.interface.new_socket('Out',in_out='OUTPUT',socket_type='NodeSocketShader')
    N=g.nodes;L=g.links
    i=N.new('NodeGroupInput');o=N.new('NodeGroupOutput')
    cam=N.new('ShaderNodeCameraData');d=N.new('ShaderNodeValue');d.outputs[0].default_value=.03;FOG['d']=d
    m=N.new('ShaderNodeMath');m.operation='MULTIPLY';L.new(cam.outputs['View Distance'],m.inputs[0]);L.new(d.outputs[0],m.inputs[1])
    n=N.new('ShaderNodeMath');n.operation='MULTIPLY';n.inputs[1].default_value=-1;L.new(m.outputs[0],n.inputs[0])
    e=N.new('ShaderNodeMath');e.operation='EXPONENT';L.new(n.outputs[0],e.inputs[0])
    s=N.new('ShaderNodeMath');s.operation='SUBTRACT';s.inputs[0].default_value=1;L.new(e.outputs[0],s.inputs[1])
    lp=N.new('ShaderNodeLightPath');q=N.new('ShaderNodeMath');q.operation='MULTIPLY';L.new(s.outputs[0],q.inputs[0]);L.new(lp.outputs['Is Camera Ray'],q.inputs[1])
    geo=N.new('ShaderNodeNewGeometry');sx=N.new('ShaderNodeSeparateXYZ');L.new(geo.outputs['Incoming'],sx.inputs[0])
    ng=N.new('ShaderNodeMath');ng.operation='MULTIPLY';ng.inputs[1].default_value=-1;L.new(sx.outputs[2],ng.inputs[0])
    r=ramp(N);L.new(maprange(N,L,ng.outputs[0]),r.inputs[0])
    em=N.new('ShaderNodeEmission');L.new(r.outputs[0],em.inputs[0])
    mx=N.new('ShaderNodeMixShader');L.new(q.outputs[0],mx.inputs[0]);L.new(i.outputs[0],mx.inputs[1]);L.new(em.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],o.inputs[0])
    return g
def maprange(N,L,s):
    m=N.new('ShaderNodeMapRange');m.inputs[1].default_value=-.6;m.inputs[2].default_value=.8;L.new(s,m.inputs[0]);return m.outputs[0]
def ramp(N):
    r=N.new('ShaderNodeValToRGB');c=r.color_ramp;c.elements[0].color=(.004,.05,.085,1);c.elements[1].color=(.25,.75,.8,1)
    e=c.elements.new(.45);e.color=(.012,.17,.25,1);e=c.elements.new(.7);e.color=(.05,.38,.47,1);return r
def mat(name,col=(.8,.8,.8),rough=.4,sss=0,coat=0,vcol=False,bump=0,bscale=30,emit=None,metal=0,vary=0,sheen=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear()
    b=N.new('ShaderNodeBsdfPrincipled');o=N.new('ShaderNodeOutputMaterial')
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.12
    if sss: b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Radius'].default_value=(.12,.05,.03);b.inputs['Subsurface Scale'].default_value=.6
    if emit: b.inputs['Emission Color'].default_value=(*emit[0],1);b.inputs['Emission Strength'].default_value=emit[1]
    tc=N.new('ShaderNodeTexCoord');nz=N.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=bscale;nz.inputs['Detail'].default_value=5;L.new(tc.outputs['Object'],nz.inputs['Vector'])
    if vcol or vary:
        mx=N.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=vary or .5
        if vcol:
            a=N.new('ShaderNodeVertexColor');a.layer_name='Col';L.new(a.outputs[0],mx.inputs[6])
        else: mx.inputs[6].default_value=(*col,1)
        cr=N.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.35;cr.color_ramp.elements[1].position=.62;cr.color_ramp.elements[0].color=(.35,.3,.3,1);cr.color_ramp.elements[1].color=(1.15,1.12,1.1,1)
        L.new(nz.outputs[0],cr.inputs[0]);L.new(cr.outputs[0],mx.inputs[7]);L.new(mx.outputs[2],b.inputs['Base Color'])
    if bump:
        bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.03;L.new(nz.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    f=N.new('ShaderNodeGroup');f.node_tree=FOG['g'];L.new(b.outputs[0],f.inputs[0]);L.new(f.outputs[0],o.inputs[0])
    return m
def bubmat(name,glass=False):
    m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();o=N.new('ShaderNodeOutputMaterial')
    lw=N.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.35
    if glass:
        t=N.new('ShaderNodeBsdfRefraction');t.inputs['IOR'].default_value=.86;t.inputs['Roughness'].default_value=0;t.inputs[0].default_value=(.93,1,1,1)
    else: t=N.new('ShaderNodeBsdfTransparent')
    g=N.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.05
    e=N.new('ShaderNodeEmission');e.inputs[0].default_value=(.45,.9,1,1);e.inputs[1].default_value=.55
    a=N.new('ShaderNodeAddShader');L.new(g.outputs[0],a.inputs[0]);L.new(e.outputs[0],a.inputs[1])
    mx=N.new('ShaderNodeMixShader');L.new(lw.outputs['Facing'],mx.inputs[0]);L.new(t.outputs[0],mx.inputs[1]);L.new(a.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],o.inputs[0]);return m
def emitmat(name,col,st):
    m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;N.clear();o=N.new('ShaderNodeOutputMaterial');e=N.new('ShaderNodeEmission')
    e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st;m.node_tree.links.new(e.outputs[0],o.inputs[0]);m['e']=1;return m
# ---------- mesh ----------
def mesh(name,V,F,m,parent=None,col=None,smooth=True):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in V],[],[tuple(f) for f in F])
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if col is not None:
        a=me.color_attributes.new('Col','FLOAT_COLOR','POINT');c=np.ones((len(V),4),'f');c[:,:3]=col;a.data.foreach_set('color',c.ravel())
    me.update();o=bpy.data.objects.new(name,me);S.collection.objects.link(o)
    if m: me.materials.append(m)
    if parent: o.parent=parent
    return o
def loft(name,ctrl,m,parent=None,n=40,k=32,colf=None,ex=2.0,disp=0,df=6,cap=True,side=(0,1,0),flat=0):
    """ctrl rows: x,y,z,halfwidth(side),halfheight"""
    c=np.array(ctrl,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c[:,:3],axis=0),axis=1)+1e-6)];d/=d[-1]
    u=np.linspace(0,1,n); P=CubicSpline(d,c[:,:3])(u) if len(c)>2 else np.array([np.interp(u,d,c[:,i]) for i in range(3)]).T
    from scipy.interpolate import PchipInterpolator as PI
    R=PI(d,c[:,3:5])(u); 
    T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    s=np.array(side,float);U=np.cross(T,s);U/=np.linalg.norm(U,axis=1)[:,None]+1e-9;U*=-1;Sd=np.cross(U,T)*1.0
    if (Sd@s).mean()<0: Sd=-Sd
    a=np.linspace(0,2*np.pi,k,endpoint=False);ca,sa=np.cos(a),np.sin(a)
    cx=np.sign(ca)*np.abs(ca)**(2/ex);cy=np.sign(sa)*np.abs(sa)**(2/ex)
    V=(P[:,None]+Sd[:,None]*(cx[None,:,None]*R[:,0][:,None,None])+U[:,None]*(cy[None,:,None]*R[:,1][:,None,None])).reshape(-1,3)
    if disp:
        ctr=np.repeat(P,k,axis=0);nn=V-ctr;V=V+nn*(disp*n3(V,df,3))[:,None]
    F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(n-1) for j in range(k)]
    if cap: F+= [tuple(range(k))[::-1],tuple((n-1)*k+j for j in range(k))]
    col=None
    if colf: col=np.array(colf(np.repeat(u,k),np.tile(sa,n),V))
    return mesh(name,V,F,m,parent,col)
def ball(name,p,r,m,parent=None,sub=3,scale=(1,1,1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=r,location=p);o=bpy.context.object;o.name=name;o.scale=scale
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));o.data.materials.append(m)
    if parent:o.parent=parent
    return o
def empty(name,p=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None);S.collection.objects.link(o);o.location=p;o.parent=parent;return o
def curve(name,pts,r0,r1,m,parent=None):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=1;cu.bevel_resolution=2;s=cu.splines.new('POLY');s.points.add(len(pts)-1)
    s.use_smooth=True
    o=bpy.data.objects.new(name,cu);S.collection.objects.link(o);cu.materials.append(m);o.parent=parent;setcurve(o,pts,r0,r1);return o
def setcurve(o,pts,r0,r1):
    n=len(pts)
    for i,(q,p) in enumerate(zip(o.data.splines[0].points,pts)): q.co=(*p,1);q.radius=r0+(r1-r0)*i/(n-1)
    o.data.update_tag()
CREAM=np.array([.95,.42,.1]);RED=np.array([.55,.03,.008]);DK=np.array([.13,.01,.012]);WHT=np.array([.95,.68,.38])
def mixc(a,b,k): k=np.clip(k,0,1)[:,None];return a*(1-k)+b*k
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
def segcol(u,s,V):
    c=mixc(CREAM,RED,ss(.25,.45,u+.1*n3(V,5,1))*(1-ss(.8,.92,u)))
    c=mixc(c,WHT,ss(.1,-.8,s)*.7); return c
def carcol(u,s,V):
    q=n3(V,4.6,5)+.4*n3(V,11,2); c=mixc(CREAM,RED,ss(-.35,.0,q+.35*s)); c=mixc(c,DK,ss(.35,.6,q)*.7);c=mixc(c,WHT,ss(-.1,-.8,s)*.8);return c
def clawcol(u,s,V):
    q=n3(V,4.8,8)+.4*n3(V,12,4); c=mixc(CREAM*.95,RED,ss(-.35,.05,q+.3*s)); c=mixc(c,DK,ss(.3,.55,q)*.75); c=mixc(c,WHT,ss(-.35,-.9,s)*.6); c=mixc(c,DK*1.3,ss(.72,.85,u)*.8); c=mixc(c,WHT,ss(.93,.99,u)); return c
def daccol(u,s,V):
    c=mixc(RED,DK,ss(.3,.75,u)); return mixc(c,WHT,ss(.88,.97,u))
def legcol(u,s,V): return mixc(np.array([.75,.3,.25]),np.array([.95,.75,.55]),.5+.5*np.sin(u*38))
M={}
def materials():
    M.update(shell=mat('shell',rough=.32,sss=.25,coat=.6,vcol=True,bump=.25,bscale=16,vary=.45),
     leg=mat('leg',rough=.4,sss=.4,coat=.3,vcol=True),ant=mat('ant',(.85,.25,.1),.4,sss=.2),
     eye=mat('eye',(.004,.004,.006),.05,coat=1),dark=mat('dark',(.02,.004,.004),.7),fan=mat('fan',rough=.35,sss=.5,coat=.4,vcol=True,vary=.3),
     sand=mat('sand',(.36,.235,.12),.95,bump=.9,bscale=22,vary=.35),rock=mat('rock',(.2,.17,.17),.9,bump=1,bscale=7,vary=.7),
     alg=mat('alg',(.3,.05,.16),.9,bump=1,bscale=9,vary=.7),cor=mat('cor',(.85,.07,.12),.7,sss=.3,bump=.8,bscale=26,vary=.3),cor2=mat('cor2',(.85,.38,.03),.7,sss=.3,bump=.8,bscale=26,vary=.3),
     grass=mat('grass',(.08,.3,.07),.5,sss=.2,vary=.3,bscale=4),skin=mat('skin',(.78,.43,.3),.45,sss=.5,vcol=True,bump=.2,bscale=26,vary=.05),nail=mat('nail',(.95,.3,.2),.3,sss=.2,coat=.4),
     fish=mat('fish',rough=.3,sss=.3,coat=.6,vcol=True,bump=.15,bscale=40),fin=mat('fin',(1,.27,.03),.4,sss=.3),white=mat('white',(.9,.9,.88),.15,coat=1),
     hull=mat('hull',(.1,.115,.12),.55,metal=.3,bump=.3,bscale=2,vary=.5),brass=mat('brass',(.4,.25,.08),.4,metal=1),
     bub=bubmat('bub'),big=bubmat('big',True),hot=emitmat('hot',(1,.42,.1),11),speck=mat('speck',(.8,.8,.7),.9,emit=((.5,.8,.8),.25)))
def make_shrimp(name='s'):
    r=empty(name);b=empty(name+'b',(0,0,0),r);O={'root':r,'body':b}
    # carapace
    loft('car',[(-.62,0,.62,.3,.33),(-.3,0,.68,.35,.38),(.1,0,.7,.35,.37),(.45,0,.68,.28,.28),(.7,0,.66,.17,.17),(.86,0,.66,.06,.05),(1.0,0,.69,.008,.008)],M['shell'],b,60,48,carcol,disp=.03)
    # abdomen: overlapping tergites on an arched spine
    sp=CubicSpline([0,1,2,3,4,5,6,7],[(-.5,.63),(-.78,.68),(-1.06,.7),(-1.34,.66),(-1.6,.57),(-1.83,.44),(-2.03,.32),(-2.25,.24)])
    for i in range(6):
        rr=.35-.032*i; pts=[]
        for q,kk in ((0,.86),(.2,.95),(.6,1.0),(.95,1.05),(1.25,1.09),(1.3,1.04)):
            x,z=sp(i+q);pts.append((x,0,z,rr*kk*.92,rr*kk))
        loft('seg',pts,M['shell'],b,26,44,segcol,disp=.02)
        if i<5:
            for sd in(-1,1):
                x,z=sp(i+.6);loft('plp',[(x,sd*.14,z-rr*.7,.05,.03),(x+.03,sd*.17,z-rr*1.05,.07,.025),(x-.06,sd*.18,z-rr*1.45,.012,.01)],M['leg'],b,10,10,legcol,side=(1,0,0))
    # tail fan
    for ang,l,w in((0,.5,.1),(.38,.52,.13),(-.38,.52,.13),(.75,.46,.13),(-.75,.46,.13)):
        d=np.array([-math.cos(ang),math.sin(ang),-.12]);p0=np.array([-2.1,.06*np.sign(ang),.27+.02*(abs(ang)<.1)])
        sd=np.cross(d,[0,0,1]);sd/=np.linalg.norm(sd)
        loft('fan',[(*(p0+d*l*q),w*k,.028*k+.004) for q,k in((0,.35),(.3,.75),(.65,1),(.9,.75),(1,.15))],M['fan'],b,20,20,lambda u,s,V:mixc(mixc(CREAM,RED,ss(.35,.5,u)),np.array([.25,.1,.45]),ss(.72,.85,u)),side=tuple(sd))
    # eyes
    for sd in(-1,1):
        loft('stalk',[(.6,sd*.1,.76,.05,.05),(.72,sd*.15,.84,.055,.055),(.78,sd*.17,.87,.05,.05)],M['shell'],b,10,16,carcol)
        ball('eye',(.81,sd*.18,.89),.082,M['eye'],b)
    # legs
    for i in range(4):
        for sd in(-1,1):
            x=.32-.24*i;fx=x+.22-.24*i
            loft('leg',[(x,sd*.2,.45,.05,.05),(x+.06,sd*.48,.55,.042,.042),(fx,sd*.7,.3,.03,.03),(fx+.03,sd*.82,-.01,.01,.01)],M['leg'],b,40,12,legcol,side=(1,0,0))
    # maxillipeds + small claw (far side +y)
    for sd in(-1,1): loft('mx',[(.55,sd*.08,.45,.04,.04),(.8,sd*.1,.42,.035,.035),(.92,sd*.06,.55,.012,.012)],M['leg'],b,16,12,legcol)
    loft('arm2',[(.4,.24,.48,.05,.05),(.75,.42,.42,.05,.05),(1.0,.45,.5,.06,.06),(1.2,.42,.53,.07,.085),(1.45,.36,.5,.012,.015)],M['shell'],b,34,18,clawcol)
    loft('dac2',[(1.2,.42,.6,.035,.035),(1.36,.38,.64,.03,.03),(1.48,.35,.56,.008,.008)],M['shell'],b,14,12,daccol)
    # big claw
    loft('arm',[(.35,-.22,.47,.09,.09),(.6,-.42,.5,.1,.11),(.8,-.5,.58,.09,.1),(1.0,-.5,.64,.12,.13)],M['shell'],b,30,24,carcol)
    c=empty(name+'c',(.95,-.5,.64),b);O['claw']=c
    loft('palm',[(-.03,0,0,.08,.08),(.1,0,.0,.17,.2),(.35,0,.02,.25,.33),(.7,0,.02,.26,.36),(.98,0,-.04,.21,.29),(1.16,0,-.15,.145,.17),(1.4,0,-.2,.11,.12),(1.62,0,-.17,.07,.075),(1.78,0,-.08,.012,.014)],M['shell'],c,80,48,clawcol,disp=.035,df=5)
    loft('socket',[(1.12,0,.01,.04,.02),(1.26,0,-.055,.075,.03),(1.4,0,-.085,.05,.02)],M['dark'],c,12,18)
    d=empty(name+'d',(.98,0,.14),c);O['dac']=d
    loft('dact',[(-.1,0,-.02,.08,.08),(.06,0,.05,.13,.13),(.28,0,.06,.115,.12),(.52,0,.0,.09,.09),(.72,0,-.1,.055,.06),(.84,0,-.22,.01,.012)],M['shell'],d,50,36,daccol)
    loft('plunger',[(.25,0,.02,.07,.09),(.27,0,-.06,.055,.07),(.285,0,-.12,.025,.035)],M['shell'],d,12,20,lambda u,s,V:np.tile(RED*.8,(len(u),1)),side=(0,1,0))
    O['ant']=[curve('ant',[(0,0,0)]*26,.02,.003,M['ant'],b) for _ in range(2)]+[curve('antn',[(0,0,0)]*12,.017,.004,M['ant'],b) for _ in range(4)]
    return O
def pose(O,t,openA=0,claw=(0,0,0),bob=1,ph=0):
    O['dac'].rotation_euler=(0,-openA,0);O['claw'].rotation_euler=claw
    O['body'].rotation_euler=(0,.012*bob*math.sin(t*2.4+ph),.012*bob*math.sin(t*1.7+ph));O['body'].location=(0,0,.012*bob*math.sin(t*2.9+ph))
    for j,o in enumerate(O['ant']):
        sd=1 if j%2 else -1; long=j<2;n=26 if long else 12;L=2.3 if long else .7;P=[]
        for i in range(n):
            q=i/(n-1);w=math.sin(t*(2.2+j*.3)+ph+j*2-q*3)*q
            if long:P.append((.75+L*(q*.55-q*q*.75),sd*(.1+L*.42*q+.12*w),.7+L*(.75*q-.45*q*q)+.12*w))
            else:P.append((.82+L*q*.8,sd*(.06+.05*(j>3)+.25*q+.06*w),.72+L*(.45+.25*(j>3))*q*(1.2-.5*q)+.07*w))
        setcurve(o,P,.02 if long else .017,.003)
def make_fish():
    r=empty('fish');O={'root':r}
    def fc(u,s,V):
        c=mixc(np.array([.9,.75,.35]),np.array([.1,.42,.6]),ss(-.3,.4,s)); c=mixc(c,np.array([.03,.12,.3]),ss(.45,.8,np.sin(u*26+n3(V,3)))*.7*ss(-.3,.2,s)); return c
    loft('fb',[(.62,0,0,.05,.05),(.52,0,.0,.15,.15),(.3,0,.01,.2,.24),(0,0,.01,.19,.28),(-.4,0,.02,.12,.19),(-.75,0,.02,.05,.09),(-.85,0,.02,.03,.09)],M['fish'],r,60,40,fc)
    mo=ball('mouth',(.625,0,-.03),.05,M['dark'],r,3,(.45,1,.6));O['mouth']=mo
    def fin(P,th=.012):
        n=len(P);V=[(p[0],p[1]-th,p[2]) for p in P]+[(p[0],p[1]+th,p[2]) for p in P]
        return mesh('fin',V,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],M['fin'],r,smooth=False)
    tl=fin([(0,0,.07),(-.2,0,.27),(-.4,0,.32),(-.34,0,.12),(-.31,0,0),(-.34,0,-.12),(-.4,0,-.32),(-.2,0,-.27),(0,0,-.07)]);tl.location=(-.82,0,.02);O['tail']=tl
    fin([(.2,0,.22),(.08,0,.48),(-.1,0,.46),(-.35,0,.36),(-.55,0,.26),(-.6,0,.12),(-.2,0,.2)]);fin([(-.05,0,-.22),(-.2,0,-.42),(-.45,0,-.32),(-.55,0,-.1)])
    O['pec']=[]
    for sd in(-1,1):
        p=fin([(0,0,.05),(-.2,0,.13),(-.3,0,.02),(-.24,0,-.1),(0,0,-.05)],.008);p.location=(.18,sd*.2,-.06);p.rotation_euler=(0,0,-sd*.7);O['pec'].append((p,sd))
    O['eye']=[]
    for sd in(-1,1):
        e=ball('fe',(.42,sd*.15,.1),.092,M['white'],r);p=ball('fp',(.445,sd*.208,.105),.058,M['eye'],r,3,(1,.65,1));O['eye'].append((e,p,sd))
    return O
def make_finger():
    r=empty('finger')
    loft('fing',[(0,0,-.02,.06,.06),(0,0,.05,.32,.27),(0,0,.25,.5,.42),(0,0,.7,.56,.5),(0,0,1.3,.535,.48),(0,.03,1.72,.61,.56),(0,.02,2.2,.565,.52),(0,-.05,3.1,.6,.58),(0,-.1,3.7,.7,.66),(0,-.15,6,.72,.7)],M['skin'],r,140,64,side=(1,0,0),disp=.012,df=3,colf=lambda u,s,V:mixc(np.tile([.95,.4,.24],(len(u),1)),np.array([.5,.17,.1]),np.clip(sum(np.exp(-((V[:,2]-z0+.03*np.cos(V[:,0]*3))/.018)**2) for z0 in(1.42,1.5,1.66,1.78,1.9)),0,1)*.55+.3*np.exp(-(V[:,2]/.3)**2)))
    # nail faces -y
    V=[];F=[];n=20
    for i in range(n):
        for j in range(n):
            a=(j/(n-1)-.5)*2;q=i/(n-1);w=.31*(1-.12*(2*q-1)**4);x=a*w
            z=.13+q*.62+a*a*(.1*(1-q)**2-.13*q*q); y=-(.475+.075*ss(0,.4,np.array(q))-.0)*math.sqrt(max(0,1-(x/.6)**2)); y+= .02*max(0,q-.85)*8
            V.append((x,y,z))
    F=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(n-1) for j in range(n-1)]
    o=mesh('nail',V,F,M['nail'],r);sm=o.modifiers.new('s','SOLIDIFY');sm.thickness=.02;sm.offset=0
    return r
def make_sub():
    r=empty('sub')
    loft('hull',[(10,0,.3,.03,.15),(9.5,0,.25,.15,.4),(8,0,.1,.5,.8),(5,0,0,.85,1),(0,0,0,1,1.05),(-5,0,0,.85,.95),(-8,0,.15,.4,.55),(-9.8,0,.3,.05,.2)],M['hull'],r,120,48)
    loft('deck',[(9.6,0,.72,.03,.05),(8,0,.95,.3,.12),(0,0,1.05,.5,.14),(-7,0,.9,.35,.12),(-9.3,0,.6,.04,.05)],M['hull'],r,60,20,ex=5)
    loft('tower',[(0,0,.9,.42,1.5),(0,0,1.9,.4,1.4),(0,0,2.5,.38,1.25),(0,0,2.52,.3,1.1)],M['hull'],r,20,36,side=(0,1,0),ex=2.6)
    for x,h,w in((.3,4.3,.06),(-.1,4.7,.05),(-.5,3.7,.09)): loft('per',[(x,0,2.4,w,w),(x,0,h-.3,w,w),(x,0,h,w*1.2,w*1.2)],M['hull'],r,8,12)
    loft('gun',[(3.2,0,1.7,.09,.09),(5.2,0,1.95,.05,.05)],M['hull'],r,8,12);ball('gm',(3.2,0,1.4),.35,M['hull'],r)
    for x in np.arange(-6,8,.7):
        for sd in(-1,1): loft('rail',[(x,sd*.4,1.05,.015,.015),(x,sd*.4,1.5,.015,.015)],M['hull'],r,3,6)
    for sd in(-1,1): loft('rl',[(-6,sd*.4,1.5,.014,.014),(7.6,sd*.35,1.5,.014,.014)],M['hull'],r,4,6)
    for x in(-7.5,7): 
        for sd in(-1,1): loft('plane',[(x,sd*.3,.1,.5,.05),(x,sd*1.7,.1,.35,.03)],M['hull'],r,6,16,side=(1,0,0))
    loft('rud',[(-8.9,0,-.7,.05,.5),(-8.9,0,.3,.05,.6)],M['hull'],r,6,16)
    p=empty('prop',(-9.7,0,0),r)
    for i in range(4):
        a=i*math.pi/2;loft('bl',[(0,0,0,.1,.03),(0,.35*math.cos(a),.35*math.sin(a),.22,.03),(0,.7*math.cos(a),.7*math.sin(a),.05,.02)],M['brass'],p,8,12,side=(1,0,.3))
    return r,p
def ground(x,y): return .05*np.sin(x*1.1+.6*np.sin(y*.7))+.05*np.sin(y*.9+1)+.012*np.sin(x*9+2*np.sin(y*1.6))
def make_env():
    n=420;g=np.sign(np.linspace(-1,1,n))*np.abs(np.linspace(-1,1,n))**2.2*60
    X,Y=np.meshgrid(g,g);rr=np.hypot(X-.3,Y);Z=ground(X,Y)-.03
    Z=Z*ss(.6,3,rr)-.01+ss(5,30,rr)*.7*np.sin(X*.3)*np.cos(Y*.25)+.01*n3(np.stack([X,Y,X*0],-1).reshape(-1,3),6).reshape(n,n)
    F=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(n-1) for j in range(n-1)]
    mesh('sea',np.stack([X,Y,Z],-1).reshape(-1,3),F,M['sand'])
    R=random.Random(4);E=empty('reef')
    def rock(x,y,s,m='rock'):
        o=ball('rock',(x,y,s*.15),s,M[m],E,5,(1+R.random()*.5,1,.6+R.random()*.4))
        off=Vector((R.random()*50,0,0))
        for v in o.data.vertices: v.co*=1+.33*noise.fractal(v.co/s*1.3+off,1,2,6)
    def coral(x,y,h,m):
        def br(p,d,l,w,k):
            q=p+d*l;loft('cb',[(*p,w,w),(*(p+d*l*.5+Vector((R.gauss(0,.04),R.gauss(0,.04),0))),w*.85,w*.85),(*q,w*.7,w*.7),(*(q+d*w*.8),w*.2,w*.2)],M[m],E,12,12,side=(.3,.9,.1),disp=.08,df=9)
            if k:
                for _ in range(R.choice((2,3))): br(q-d*l*.12,(d+Vector((R.gauss(0,.5),R.gauss(0,.35),.25))).normalized(),l*.8,w*.72,k-1)
        for _ in range(3): br(Vector((x,y,-.1)),Vector((R.gauss(0,.4),R.gauss(0,.4),1)).normalized(),h*.4,h*.075,3)
    for x,y,s,m in((-2.6,3.6,1.5,'rock'),(3.2,4.4,1.9,'alg'),(.4,6.5,2.2,'rock'),(-6,5,2.4,'alg'),(6.8,6.5,2.4,'rock'),(-4.6,.5,.8,'alg'),(-7,-3,1.8,'rock'),(-2,9,3,'alg'),(4,10,3,'rock'),(-1.6,1.9,.3,'rock'),(2.6,2.1,.35,'alg')): rock(x,y,s,m)
    for x,y,h,m in((-1.7,2.9,1.7,'cor'),(2.0,3.3,1.5,'cor2'),(-4.6,3.2,2,'cor2'),(5.2,3.6,2.2,'cor'),(.6,4.6,2.1,'cor'),(-5.2,-.8,1.4,'cor')): coral(x,y,h,m)
    for i in range(60):
        x,y=R.choice(((-3.2,2.4),(4.8,5.0),(-.4,3.8),(6.2,1.6)));x+=R.gauss(0,.35);y+=R.gauss(0,.3);h=.8+R.random()*1.5;b=R.gauss(0,.4)
        loft('gr',[(x,y,-.05,.045,.012),(x+b*.3,y,h*.5,.05,.01),(x+b,y,h,.006,.004)],M['grass'],E,16,8,side=(1,0,0))
    for i in range(260):
        a=R.random()*6.28;d=.9+R.random()**.7*6;s=.015+R.random()**3*.07;o=ball('peb',(d*math.cos(a),d*math.sin(a),s*.3),s,M[R.choice(('rock','alg','white','sand'))],E,2,(1,1,.6))
    return E
