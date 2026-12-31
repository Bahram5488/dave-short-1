import sys,os,math,random,json,numpy as np
sys.path.insert(0,'../dave-3d')
import bpy
from mathutils import Vector,Matrix
import dave
from dave import mat,bump,mesh
sn=lambda t,f,p=0:math.sin(2*math.pi*(f*t+p))
def ease(x): x=max(0,min(1,x));return x*x*(3-2*x)
def new(o,par=None):
    bpy.context.scene.collection.objects.link(o)
    if par:o.parent=par
    return o
def empty(n='E',par=None): return new(bpy.data.objects.new(n,None),par)
def pymesh(n,v,f,m,par=None,smooth=False):
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(x) for x in v],[],f)
    if smooth:me.shade_smooth()
    if m:me.materials.append(m)
    return new(bpy.data.objects.new(n,me),par)
def boxes(n,bs,m,par=None):
    v=[];f=[]
    for x,y,z,a,b,c in bs:
        i=len(v);v+=[(x+sx*a/2,y+sy*b/2,z+sz*c) for sz in(0,1) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
        f+=[tuple(i+j for j in q) for q in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
    return pymesh(n,v,f,m,par)
def lathe(n,prof,m,seg=48,par=None):
    v=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z) for r,z in prof for i in range(seg)]
    f=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(prof)-1) for i in range(seg)]
    return pymesh(n,v,f,m,par,True)
def sky(hor,zen,st=1,power=.5):
    w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background']
    tc=nt.nodes.new('ShaderNodeTexCoord');s=nt.nodes.new('ShaderNodeSeparateXYZ');r=nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'],s.inputs[0]);nt.links.new(s.outputs[2],r.inputs[0]);nt.links.new(r.outputs[0],bg.inputs[0])
    r.color_ramp.elements[0].color=(*hor,1);r.color_ramp.elements[1].position=power;r.color_ramp.elements[1].color=(*zen,1);bg.inputs[1].default_value=st;return bg
def sun(el,az,e,col,ang=.02):
    l=bpy.data.lights.new('s','SUN');l.energy=e;l.color=col;l.angle=ang;o=new(bpy.data.objects.new('s',l))
    def aim(el,az):
        d=Vector((math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)));o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    aim(math.radians(el),math.radians(az));o['x']=0;return o,l,lambda a,b:aim(math.radians(a),math.radians(b))
def area(loc,to,size,e,col):
    l=bpy.data.lights.new('a','AREA');l.size=size;l.energy=e;l.color=col;o=new(bpy.data.objects.new('a',l));o.location=loc;o.rotation_euler=(Vector(loc)-Vector(to)).to_track_quat('Z','Y').to_euler();return o
HZ=[(.8,.7,.55),1,60,700]
def haze(m,k=.9):
    nt=m.node_tree;o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');src=o.inputs[0].links[0].from_socket;n=nt.nodes.new
    c=n('ShaderNodeCameraData');mr=n('ShaderNodeMapRange');mr.inputs[1].default_value=HZ[2];mr.inputs[2].default_value=HZ[3];mr.inputs[4].default_value=k
    e=n('ShaderNodeEmission');e.inputs[0].default_value=(*HZ[0],1);e.inputs[1].default_value=HZ[1];mi=n('ShaderNodeMixShader')
    nt.links.new(c.outputs['View Distance'],mr.inputs[0]);nt.links.new(mr.outputs[0],mi.inputs[0]);nt.links.new(src,mi.inputs[1]);nt.links.new(e.outputs[0],mi.inputs[2]);nt.links.new(mi.outputs[0],o.inputs[0]);return m
def vary(m,b,c1,c2,scale,detail=6,stretch=(1,1,1)):
    nt=m.node_tree;n=nt.nodes.new;t=n('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=detail
    c=n('ShaderNodeTexCoord');mp=n('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;r=n('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.65;r.color_ramp.elements[0].color=(*c1,1);r.color_ramp.elements[1].color=(*c2,1)
    nt.links.new(c.outputs['Object'],mp.inputs[0]);nt.links.new(mp.outputs[0],t.inputs['Vector']);nt.links.new(t.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],b.inputs['Base Color'])
cam=None
def camera(lens=35):
    global cam
    cam=new(bpy.data.objects.new('c',bpy.data.cameras.new('c')));bpy.context.scene.camera=cam;cam.data.lens=lens;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36;cam.data.clip_end=5000;return cam
def look(p,t,roll=0):
    cam.location=p;cam.rotation_euler=(Vector(p)-Vector(t)).to_track_quat('Z','Y').to_euler()
    if roll:cam.rotation_euler.rotate_axis('Z',math.radians(roll))
def dof(o,f): cam.data.dof.use_dof=True;cam.data.dof.focus_object=o;cam.data.dof.aperture_fstop=f
# ---------- people ----------
_P={}
def people():
    if _P: return _P
    V,F=dave.load();N=len(V)
    for n in('macrodetails/caucasian-male-young','macrodetails/universal-male-young-averagemuscle-averageweight'): V=V+dave.target(n,N)
    W=json.load(open(dave.R+'rigs/standard/weights.default.json'))['weights']
    J=lambda n:V[sorted({i for f in F['joint-'+n] for i in f})].mean(0)
    def wt(keys,s):
        w=np.zeros(N)
        for n,l in W.items():
            if n.endswith('.'+s) and any(n.startswith(k) for k in keys):
                for i,x in l:w[i]+=x
        return np.clip(w,0,1)[:,None]
    AR=('upperarm','lowerarm','wrist','metacarpal','finger');FO=AR[1:]
    A={s:wt(AR,s) for s in'LR'};B={s:wt(FO,s) for s in'LR'}
    _P.update(V=V,F=F,J=J,A=A,B=B,z0=V[:13378,2].min());return _P
def posed(up,fo):
    """up/fo: dict side->target direction of upper / fore arm"""
    P=people();V=P['V'].copy()
    for s,p in(('L','l'),('R','r')):
        S,E,H=P['J'](p+'-shoulder'),P['J'](p+'-elbow'),P['J'](p+'-hand')
        r1=np.array(Vector(E-S).rotation_difference(Vector(up[s])).to_matrix());f1=r1@(H-E);r2=np.array(Vector(f1).rotation_difference(Vector(fo[s])).to_matrix())
        X=(V-S)@r1.T+S;E2=(E-S)@r1.T+S;Y=(X-E2)@r2.T+E2
        X=X*(1-P['B'][s])+Y*P['B'][s];V=V*(1-P['A'][s])+X*P['A'][s]
    V[:,2]-=P['z0'];return V
MATS={}
def pm(k):
    if k not in MATS:
        c={'skin':(.36,.19,.11),'skin2':(.22,.11,.06),'white':(.80,.76,.68),'cream':(.62,.54,.42),'black':(.025,.024,.028),'dark':(.045,.03,.025),'hair':(.012,.009,.008),'red':(.22,.03,.02),'brown':(.13,.075,.04)}[k]
        m,b=mat(k,c,.8 if k[:4]!='skin' else .5);
        if k in('white','cream','black','dark','red','brown'): bump(m,b,14,.55,.03)
        MATS[k]=m
    return MATS[k]
def person(kind,pose,detail=.22):
    """returns a mesh datablock of a clothed pilgrim, feet at 0, facing -Y"""
    P=people();F=P['F'];d=lambda x,y,z:(x,y,z)
    PO={'down':({'L':d(.12,0,-1),'R':d(-.12,0,-1)},{'L':d(.03,-.25,-1),'R':d(-.03,-.25,-1)}),
        'dua':({'L':d(.25,-.45,-.8),'R':d(-.25,-.45,-.8)},{'L':d(-.15,-.75,.75),'R':d(.15,-.75,.75)}),
        'reach':({'L':d(.12,0,-1),'R':d(-.15,-.9,.25)},{'L':d(.03,-.25,-1),'R':d(0,-1,.2)}),
        'ride':({'L':d(.2,-.55,-.8),'R':d(-.3,-.35,-.6)},{'L':d(-.1,-1,-.1),'R':d(-.1,-.6,.8)})}[pose]
    V=posed(*PO);R=P['V'];z=R[:,2]-P['z0'];ey=P['J']('l-eye')[2]-P['z0'];cen=lambda f:z[f].mean()
    ax=np.abs(R[:,0]);sx=P['J']('l-shoulder')[0]
    parts=[];sk='skin' if random.random()<.6 else 'skin2'
    parts.append(('b',F['body'],pm(sk),0))
    T=F['helper-tights'];wa=P['J']('pelvis')[2]-P['z0']
    lower=[f for f in F['helper-skirt']]
    if kind=='ihram':
        top=[f for f in T if cen(f)>wa-.02 and cen(f)<ey-.185 and ax[f].mean()<sx*1.5 and not(R[f,0].mean()<-.05 and cen(f)>ey-.40+.9*(R[f,0].mean()+.05))]
        parts+=[('t',top,pm('white'),.035),('s',lower,pm('white'),.03)]
    else:
        c={'robe':'cream','woman':random.choice(['white','black','cream']),'rider':'dark','leader':'red'}[kind]
        top=[f for f in T if cen(f)>wa-.05 and cen(f)<ey-.17 and (ax[f].mean()<sx*3.2 )]
        parts+=[('t',top,pm(c),.035),('s',lower,pm(c),.045)]
    V0=V;obs=[]
    for n,fs,m,off in parts:
        o,_=mesh(n,V0,fs,m);obs.append(o)
        if off:
            a=o.modifiers.new('m','SMOOTH');a.iterations=6;a=o.modifiers.new('d','DISPLACE');a.mid_level=0;a.strength=off
            a=o.modifiers.new('s','SUBSURF');a.levels=1
        elif detail<1: a=o.modifiers.new('d','DECIMATE');a.ratio=detail
    h=P['J']('head')-np.array([0,0,P['z0']]);hc=np.array([0,V0[P['F']['body'][0][0]][1]*0+P['J']('l-eye')[1]+.085,ey+.035])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=14,radius=1,location=hc);o=bpy.context.object;o.data.shade_smooth();obs.append(o)
    if kind=='ihram': o.scale=(.083,.098,.105);o.location+=Vector((0,.022,.022));o.data.materials.append(pm('hair'))
    elif kind in('rider','leader'):
        o.scale=(.115,.13,.085);o.location+=Vector((0,.012,.065));o.data.materials.append(pm('black' if kind=='rider' else 'white'))
    else:
        o.scale=(.10,.115,.135);o.location+=Vector((0,.03,.005));o.data.materials.append(pm(c))
        if kind=='woman':
            c2=lathe('v',[(.07,ey+.05),(.10,ey-.05),(.12,ey-.14),(.21,ey-.24),(.27,ey-.42),(.29,ey-.62)],pm(c),20);c2.scale=(1,.72,1);c2.location=(0,hc[1]+.02,0);obs.append(c2)
    dg=bpy.context.evaluated_depsgraph_get();vs=[];fs=[];mi=[];ms=[]
    for o in obs:
        e=o.evaluated_get(dg);me=e.to_mesh();k=len(vs);vs+=[tuple(o.matrix_world@v.co) for v in me.vertices];mm=o.data.materials[0]
        if mm not in ms:ms.append(mm)
        for p in me.polygons:fs.append([k+i for i in p.vertices]);mi.append(ms.index(mm))
    me=bpy.data.meshes.new('person');me.from_pydata(vs,[],fs);[me.materials.append(m) for m in ms];me.polygons.foreach_set('material_index',mi);me.shade_smooth()
    for o in obs:bpy.data.objects.remove(o)
    return me
# ---------- camel ----------
def camel(m):
    mb=bpy.data.metaballs.new('cm');mb.resolution=.06;mb.threshold=.1;o=new(bpy.data.objects.new('cm',mb))
    def el(x,z,r,sx=1,y=0):
        e=mb.elements.new(type='ELLIPSOID');e.co=(y,x,z);e.radius=r*1.55;e.size_x=.8;e.size_y=sx;e.size_z=1
    for a in np.linspace(-.62,.62,6): el(a,1.62,.36-.05*abs(a),1.1)
    el(.12,1.98,.27);el(.12,2.14,.17)
    for u in np.linspace(0,1,11):
        x=-.72-.75*u;zz=1.55-.42*math.sin(u*2.4)+1.0*u**1.5;el(x,zz,.185-.075*u)
    el(-1.55,2.32,.115,1.5);el(-1.72,2.28,.085,1.4)
    el(.82,1.55,.2)
    bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o);me.materials.clear();me.materials.append(m);me.shade_smooth()
    def leg(L,r0,r1): 
        x=lathe('l',[(0,.02),(r0,0),(r0*.8,-L*.4),(r1,-L*.92),(r1*1.25,-L),(0,-L-.02)],m,12);d=x.data;bpy.data.objects.remove(x);return d
    return dict(body=me,up=leg(.72,.155,.075),lo=leg(.80,.078,.05))
def put_camel(C,loc,rider=None,extra=None):
    r=empty('camel');r.location=loc;b=empty('cb',r);new(bpy.data.objects.new('b',C['body']),b);L=[]
    for x,y,p in((-.55,.2,0),(-.55,-.2,.5),(.62,.2,.18),(.62,-.2,.68)):
        u=new(bpy.data.objects.new('u',C['up']),b);u.location=(y,x,1.5);l=new(bpy.data.objects.new('l',C['lo']),u);l.location=(0,0,-.70);L.append((u,l,p))
    if rider:
        q=new(bpy.data.objects.new('r',rider),b);q.location=(0,.0,1.32);q.scale=(1,1,1)
    def upd(t,f=.8,amp=26):
        b.location.z=.04*sn(t,2*f);b.rotation_euler=(math.radians(2.2*sn(t,f)),math.radians(2*sn(t,f,.2)),0)
        for u,l,p in L:
            u.rotation_euler.x=math.radians(amp*sn(t,f,p));l.rotation_euler.x=math.radians(-max(0,sn(t,f,p+.28))*amp*1.5)
    return r,b,upd
