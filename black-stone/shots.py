from lib import *
import lib
def ground(c1,c2,size=400,z=0,sc=.15,bs=2.5):
    m,b=mat('ground',c1,.95);vary(m,b,c1,c2,sc);bump(m,b,bs,.35,.06);haze(m);return boxes('gr',[(0,0,z-1,size*2,size*2,1)],m)
def arcade(n,w,h,m,par,depth=1.2):
    """row of n arches along x, centred"""
    v=[];f=[];r=w*.36;sp=h*.52
    for k in range(n):
        x0=(k-n/2)*w;c=x0+w/2;arc=[(c-r,0),(c-r,sp)]+[(c-r*math.cos(a),sp+r*1.15*math.sin(a)) for a in np.linspace(0,math.pi,13)[1:-1]]+[(c+r,sp),(c+r,0)]
        top=[(x0,0),(x0,sp)]+[(x0+w*(i-1)/10,h) for i in range(1,12)]+[(x0+w,sp),(x0+w,0)]
        for y in(-depth/2,depth/2):
            i=len(v);v+=[(a,y,b) for a,b in arc]+[(a,y,b) for a,b in top];L=len(arc)
            for j in range(L-1): f.append((i+j,i+j+1,i+L+j+1,i+L+j))
        a0=len(v)-4*L;b0=len(v)-2*L
        for j in range(L-1): f.append((a0+j,a0+j+1,b0+j+1,b0+j))
    o=pymesh('arc',v,f,m,par);boxes('par',[(0,0,h,n*w,depth*1.3,.7)],m,par).parent=par;return o
def mecca(crowd=0,dusk=False,seed=2,dens=1,near=None):
    random.seed(seed);np.random.seed(seed)
    HZ[0]=(.75,.33,.16) if dusk else (.80,.70,.56);HZ[1]=.7 if dusk else .95;HZ[2]=50;HZ[3]=650
    ground((.42,.33,.23),(.55,.45,.33))
    k,b=mat('kiswah',(.012,.012,.014),.75);bump(k,b,1,.6,.12,'ShaderNodeTexNoise')
    # vertical folds
    nt=k.node_tree;mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.6,1.6,.06);t=next(n for n in nt.nodes if n.type=='TEX_NOISE');src=t.inputs['Vector'].links[0].from_socket;nt.links.new(src,mp.inputs[0]);nt.links.new(mp.outputs[0],t.inputs['Vector'])
    g,b=mat('gold',(.72,.45,.12),.38,Metallic=.85);bump(g,b,9,.9,.05);st,b=mat('kst',(.36,.32,.28),.9);bump(st,b,3,.5,.04)
    K=empty('Kaaba');K.rotation_euler.z=math.radians(38)
    boxes('k',[(0,0,.9,11,12.8,12.2)],k,K);boxes('kb',[(0,0,0,11.7,13.5,.9)],st,K);boxes('band',[(0,0,9.3,11.08,12.88,.95)],g,K);boxes('door',[(1.8,-6.42,2.1,1.9,.16,3.1)],g,K);boxes('kt',[(0,0,13.1,11.2,13,.25)],k,K)
    # empty/filled stone spot at corner is too small to read from here
    pl,b=mat('plaster',(.62,.50,.36),.9);vary(pl,b,(.55,.43,.30),(.70,.58,.43),.5);haze(pl)
    dk=haze(mat('shade',(.10,.07,.05),1)[0])
    for a in range(4):
        e=empty('side');e.rotation_euler.z=a*math.pi/2;p=empty('p',e);p.location=(0,58,0);arcade(24,4.9,6.4,pl,p);q=empty('q',e);q.location=(0,63,0);arcade(26,4.9,6.4,pl,q);boxes('bk',[(0,69,0,140,1,7.4)],dk,e);boxes('rf',[(0,63,6.9,130,11,.4)],pl,e)
    hs=[]
    for _ in range(420):
        a=random.uniform(0,6.283);r=random.uniform(80,210);x,y=r*math.cos(a),r*math.sin(a)
        if max(abs(x),abs(y))<78: continue
        hs.append((x,y,0,random.uniform(7,14),random.uniform(7,14),random.uniform(5,11)+(r-80)*.05))
    hm,b=mat('house',(.5,.37,.25),.95);vary(hm,b,(.42,.30,.20),(.60,.46,.32),.08);haze(hm);boxes('houses',hs,hm)
    for x,y in((66,66),(-66,66)): lathe('min',[(2.6,0),(2.4,14),(3,14.2),(3,15),(1.8,15.2),(1.7,22),(2,22.2),(0,26)],pl,20).location=(x,y,0)
    # mountains
    n=96;R=[];v=[];f=[]
    for j,(r,h) in enumerate(((230,0),(290,.5),(350,1),(430,.8),(520,.1))):
        for i in range(n):
            a=2*math.pi*i/n;hh=h*(48+26*math.sin(a*3+1)+18*math.sin(a*7)+14*math.sin(a*13+2)+random.uniform(-9,9));v.append((r*math.cos(a),r*math.sin(a),max(0,hh)-1))
    for j in range(4):
        for i in range(n): f.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    mm,b=mat('mt',(.30,.21,.15),1);vary(mm,b,(.22,.15,.10),(.38,.27,.19),.03);haze(mm);pymesh('mt',v,f,mm)
    rings=[]
    if crowd:
        MS=[person('ihram','down',.12),person('ihram','dua',.12),person('ihram','down',.12),person('woman','down',.12),person('robe','down',.12),person('ihram','dua',.12),person('woman','down',.12)]
        r=10.8
        while r<crowd:
            e=empty('ring');n=int(2*math.pi*r/1.15*dens*max(.35,1-(r-10)/(crowd*1.5)));its=[]
            for i in range(n):
                a=2*math.pi*(i+random.uniform(-.38,.38))/n;rr=r+random.uniform(-.45,.45);o=new(bpy.data.objects.new('p',random.choice(MS)),e);o.location=(rr*math.cos(a),rr*math.sin(a),0);o.rotation_euler.z=a+math.pi+random.uniform(-.25,.25);s=random.uniform(.93,1.05);o.scale=(s,s,s);its.append((o,random.random()))
            rings.append((e,r,its));r+=1.15
    def upd(t):
        for e,r,its in rings:
            e.rotation_euler.z=1.15*t/r*(1-.25*min(1,(r-10)/25))
            for o,p in its:o.location.z=.028*abs(sn(t,.85,p));o.rotation_euler.y=.035*sn(t,.85,p)
    return upd
def day(): sky((.86,.78,.66),(.22,.42,.72),.85,.6);sun(42,-70,4.6,(1,.86,.68))
def duskl(az=100,el=9): sky((.95,.42,.16),(.10,.09,.20),.55,.55);sun(el,az,4.2,(1,.45,.18),.03)
def riders(n,seed=5,spread=(10,30),leader=True,col='brown'):
    random.seed(seed);C=[camel(pm('brown')),camel(pm('dark'))];M=[person('rider','ride',.2),person('rider','ride',.2)];L=person('leader','ride',.3);out=[];wood,_=mat('wood',(.10,.06,.03),.8);steel,_=mat('steel',(.6,.6,.6),.3,Metallic=1.)
    fl,b=mat('flag',(.02,.02,.022),.8)
    for i in range(n):
        lead=leader and i==0;x,y=(0,0) if lead else (random.uniform(-1,1)*spread[0],random.uniform(.12,1)*spread[1])
        r,b,u=put_camel(random.choice(C),(x,y,0),L if lead else random.choice(M));flag=None
        if lead or random.random()<.55:
            s=lathe('sp',[(.018,0),(.018,3.1),(.05,3.12),(0,3.45)],wood,8,b);s.location=(-.33,-.42,2.15);s.rotation_euler=(.12,-.08,0)
            if lead or random.random()<.3:
                nx=14;v=[(0,0,0)]*(nx*2);f=[(j*2,j*2+2,j*2+3,j*2+1) for j in range(nx-1)];flag=pymesh('fl',v,f,fl,s,True);flag.location=(0,0,2.1)
        out.append((r,b,u,flag,random.random(),(x,y)))
    def upd(t,sp=5.5,f=1.5,amp=30):
        for r,b,u,fg,p,(x,y) in out:
            u(t+p*3,f*(1+.12*(p-.5)),amp);r.location.x=x;r.location.y=y-sp*t
            if fg:
                for j,vv in enumerate(fg.data.vertices):
                    k=j//2;q=k/13;vv.co=(.10*q*sn(t,2.2,-q*1.1+p)*1.5,1.5*q,(.85 if j%2 else 0)-.12*q*q+.05*sn(t,2.6,-q+p)*q)
                fg.data.update()
        return out
    upd.items=out;return upd
def dunes(c1,c2,size=260,n=170,amp=5,seed=1,ridge=None):
    rng=np.random.default_rng(seed);xs=np.linspace(-size,size,n)
    def h(x,y):
        z=0
        for fx,fy,a,p in((.017,.028,1,0),(.031,-.014,.6,1.3),(.05,.043,.25,2.1)): 
            q=np.sin(x*fx+y*fy+p+.6*np.sin(x*.013+p));z=z+a*(1-np.abs(q))**1.4
        z=amp*z-amp*.6
        if ridge: z=z*.35+ridge[1]*np.exp(-((y-ridge[0]-3*np.sin(x*.05))/ridge[2])**2)
        return z
    X,Y=np.meshgrid(xs,xs);Z=h(X,Y);v=np.stack([X,Y,Z],-1).reshape(-1,3);f=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)]
    m,b=mat('sand',c1,.95);nt=m.node_tree;w=nt.nodes.new('ShaderNodeTexWave');w.inputs['Scale'].default_value=1.1;w.inputs['Distortion'].default_value=5;w.inputs['Detail'].default_value=2;w.inputs['Detail Scale'].default_value=.6;tc=nt.nodes.new('ShaderNodeTexCoord');bu=nt.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.35;bu.inputs['Distance'].default_value=.12
    nt.links.new(tc.outputs['Object'],w.inputs['Vector']);nt.links.new(w.outputs[1],bu.inputs['Height']);nt.links.new(bu.outputs[0],b.inputs['Normal']);haze(m)
    o=pymesh('dune',v,f,m,None,True);s=o.modifiers.new('s','SUBSURF');s.levels=1;s.render_levels=1;return h
# ---------- stone corner ----------
def rock(m,r,seed,sub=5,amp=.12):
    from mathutils import noise
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1);o=bpy.context.object
    for v in o.data.vertices:
        p=v.co.copy();k=1+amp*noise.noise(p*1.7+Vector((seed,0,0)))*1.8+amp*.35*noise.noise(p*6+Vector((0,seed,0)));v.co=Vector((p.x*r[0],p.y*r[1],p.z*r[2]))*k
    o.data.shade_smooth();o.data.materials.append(m);return o
def corner(mode):
    """mode: whole | hole | silver . wall corner points at -Y; stone centre at z=0"""
    w,b=mat('wall',(.30,.27,.24),.85);nt=w.node_tree;vary(w,b,(.20,.175,.15),(.38,.34,.29),3.5);bump(w,b,7,.8,.03)
    bs=[];random.seed(8);z=-2.2
    from math import sqrt
    W=empty('W');W.rotation_euler.z=math.radians(45)
    core=[];H=[.42,.36,.46,.62,.62,.40,.44,.38,.45]
    objs=[]
    for i,h in enumerate(H):
        off=.35 if i%2 else 0
        for side in(0,1):
            x=0. if side==0 else .61
            while x<4:
                L=random.uniform(.6,1.05)+(off if x==0 else 0);j=random.uniform(-.008,.008)
                if side==0: bs.append((x+L/2,-0+.3+j,z,L-.018,.6,h-.018))
                elif x>0 or True: bs.append((.3+j,x+L/2,z,.6,L-.018,h-.018))
                x+=L
        z+=h
    o=boxes('blocks',bs,w,W);bv=o.modifiers.new('b','BEVEL');bv.width=.012;bv.segments=2
    mo,_=mat('mortar',(.20,.17,.14),1);c=boxes('mort',[(2.05,2.05,-2.2,4,4,4.2)],mo,W)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=1,location=(0,.10,0));cut=bpy.context.object;cut.scale=(.215,.34,.27)
    from mathutils import noise
    for v in cut.data.vertices: v.co*=1+.07*noise.noise(v.co*3)
    cut.hide_render=True;dark,_=mat('hole',(.07,.055,.045),1);cut.data.materials.append(dark)
    for q in(o,c): d=q.modifiers.new('x','BOOLEAN');d.object=cut;d.operation='DIFFERENCE';d.solver='EXACT'
    bs2,b=mat('bstone',(.013,.010,.010),.42,Coat_Weight=.12);vary(bs2,b,(.006,.006,.007),(.032,.018,.014),9);bump(bs2,b,38,.7,.006)
    sv,b=mat('silver',(.80,.79,.77),.24,Metallic=1.);bump(sv,b,30,.18,.01)
    st=None
    def ring(R,z0):
        prof=[(1.0,.00),(1.03,.055),(1.14,.10),(1.34,.115),(1.56,.075),(1.66,-.02),(1.68,-.30)]
        e=empty('ring');x=lathe('ring',[(r*R,z) for r,z in prof],sv,72,e);x.data.shade_smooth();e.rotation_euler=(math.pi/2,0,0);e.scale=(1,1.25,1);e.location=(0,z0,0)
        rv=[]
        for i in range(24):
            a=2*math.pi*i/24;bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.011,location=(1.45*R*math.cos(a),1.45*R*math.sin(a),.10));q=bpy.context.object;q.data.shade_smooth();q.data.materials.append(sv);q.parent=e
        return e
    if mode=='whole': st=rock(bs2,(.185,.14,.235),3,5,.075);st.location=(0,.02,0)
    if mode=='silver':
        ring(.165,-.045);rs,b=mat('resin',(.012,.009,.008),.35);bk=rock(rs,(.18,.05,.23),9,4,.03);bk.location=(0,.0,0)
        random.seed(4)
        for i,(x,z,s) in enumerate(((-.055,.10,.05),(.045,.115,.042),(.0,.02,.058),(-.09,.01,.036),(.092,.035,.04),(-.045,-.085,.046),(.055,-.07,.044),(.005,-.145,.034))):
            q=rock(bs2,(s*1.12,.022,s*random.uniform(.95,1.2)),i*3.3,5,.13);q.location=(x,-.052,z)
    return st,dark
def dust(n,box,seed=1,r=.004,col=(1,.8,.55),e=1.):
    random.seed(seed);m=bpy.data.materials.new('du');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();a=nt.nodes.new('ShaderNodeEmission');a.inputs[0].default_value=(*col,1);a.inputs[1].default_value=e;o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(a.outputs[0],o.inputs[0])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1);me=bpy.context.object.data;bpy.data.objects.remove(bpy.context.object);me.materials.append(m);P=[]
    for _ in range(n):
        q=new(bpy.data.objects.new('d',me));s=r*random.uniform(.4,1.2);q.scale=(s,s,s);P.append((q,[random.uniform(-b,b) for b in box],random.random()))
    def upd(t,c=(0,0,0),v=(.05,0,.02)):
        for q,p,f in P:
            q.location=[c[i]+((p[i]+v[i]*t+.02*sn(t,.2+f*.2,f+i*.3)+box[i])%(2*box[i]))-box[i] for i in range(3)]
    return upd
def arm_mesh():
    P=people();V=posed({'L':(.12,0,-1),'R':(-.05,-1,.02)},{'L':(0,-.2,-1),'R':(0,-1,.0)});F=P['F'];S=P['J']('r-shoulder');R=P['V']
    fs=[f for f in F['body'] if P['A']['R'][f].mean()>.5];o,_=mesh('Arm',V,fs,pm('skin'));s=o.modifiers.new('s','SUBSURF');s.levels=1;s.render_levels=2
    m=pm('skin');b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Subsurface Weight'].default_value=.25;b.inputs['Subsurface Radius'].default_value=(1,.35,.2);b.inputs['Subsurface Scale'].default_value=.01;b.inputs['Base Color'].default_value=(.42,.235,.145,1);b.inputs['Roughness'].default_value=.55
    cl=[f for f in F['helper-tights'] if P['A']['R'][f].mean()>.5 and P['B']['R'][f].mean()<.75 ];c,_=mesh('Slv',V,cl,pm('white'));a=c.modifiers.new('m','SMOOTH');a.iterations=5;a=c.modifiers.new('d','DISPLACE');a.mid_level=0;a.strength=.035;a=c.modifiers.new('s','SUBSURF');a.levels=2;a=c.modifiers.new('t','SOLIDIFY');a.thickness=.006
    fi=[i for f in F['body'] for i in f if P['A']['R'][i]>.5];tip=V[fi][V[fi][:,1].argmin()]
    e=empty('arm');o.parent=e;c.parent=e;o.location=c.location=-Vector(tip);return e
# ================= SHOTS: each returns upd(t,u) =================
def s01():
    mecca(dusk=True);duskl(-150,18);camera(30);rd=riders(20,7,(9,20));
    def u(t,k): rd(t,7,1.7,34);[setattr(i[0].location,'y',i[0].location.y-30) for i in rd.items];[setattr(i[0].location,'x',i[0].location.x+2.2) for i in rd.items];look((-3+.5*t,-49+1.2*t,1.1),(1.2,0,5.4),1.5*sn(t,.6))
    return u
def lit(mode,warm=True):
    sky((.35,.30,.27),(.10,.12,.18),.45);r=corner(mode);area((-1.7,-2.0,1.5),(0,0,0),.7,75,(1,.80,.56));area((2.2,-1.3,.4),(0,0,0),1.2,14,(.55,.70,1));return r
def s02():
    lit('hole');camera(50);d=dust(60,(.7,.5,.9),2,.0035)
    def u(t,k): d(t,(0,-.7,0));look((.42-.30*k,-2.5+1.25*ease(k),.12),(0,0,0),2-2*k)
    return u
def s03():
    c=mecca(34,dens=1.);day();camera(33)
    def u(t,k): c(t);a=math.radians(-122+13*k);look((58*math.cos(a),58*math.sin(a),36-7*k),(0,0,3.5))
    return u
def s04():
    HZ[0]=(1,.46,.17);HZ[1]=.75;HZ[2]=25;HZ[3]=260;h=dunes((.50,.27,.12),(.6,.35,.18),ridge=(6,3.6,13));sky((1,.50,.17),(.16,.10,.20),.8,.6);sun(7,84,4.5,(1,.5,.2),.05);camera(62);rd=riders(26,9,(15,42))
    m=bpy.data.materials.new('sund');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(1,.72,.34,1);e.inputs[1].default_value=3.2;o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],o.inputs[0]);bpy.ops.mesh.primitive_circle_add(vertices=64,radius=58,fill_type='NGON',location=(35,900,95),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(m)
    def u(t,k):
        rd(t,6,1.6,33)
        for i in rd.items:
            o=i[0];o.location.y+=11;q=[h(o.location.x,o.location.y+d) for d in(-1.2,1.2)];o.location.z=float(sum(q)/2);o.rotation_euler.x=math.atan2(q[1]-q[0],2.4)
        look((2.5,-32,float(h(2.5,-32))+2.0),(.8,8,5.6),1.2*sn(t,.5))
    return u
def s05():
    HZ[0]=(1,.46,.17);HZ[1]=.7;HZ[2]=15;HZ[3]=230;h=dunes((.50,.27,.12),(.6,.35,.18));sky((1,.50,.17),(.14,.10,.22),.8,.6);sun(13,150,5,(1,.55,.25),.04);area((-5,-6,3),(0,0,3),4,120,(1,.6,.35));camera(55);rd=riders(15,12,(9,20))
    def u(t,k):
        rd(t,0,1.25,24);y=-1.6*t
        for i in rd.items:
            o=i[0];o.location.y+=y;q=[h(o.location.x,o.location.y+d) for d in(-1.2,1.2)];o.location.z=float(sum(q)/2)
        g=rd.items[0][0].location;look((g.x-3.6+.5*k,g.y-8.8+1.6*k,g.z+1.5),(g.x+.1,g.y,g.z+2.75),sn(t,.5))
    return u
def s06():
    mecca(dusk=True,seed=4);duskl(-28,12);camera(30);rd=riders(16,15,(9,14),leader=False);random.seed(6);cl=pm('cream')
    from mathutils import noise
    for i in range(26):
        n=14;s=random.uniform(.6,1.1);se=random.uniform(0,90);v=[((x/(n-1)-.5)*2.2*s,(y/(n-1)-.5)*1.3*s,max(.015,.13+.24*noise.noise(Vector((x*.33+se,y*.33,0))))) for y in range(n) for x in range(n)];f=[(y*n+x,y*n+x+1,(y+1)*n+x+1,(y+1)*n+x) for y in range(n-1) for x in range(n-1)]
        o=pymesh('cloth',v,f,cl,None,True);o.location=(random.uniform(-7,9),random.uniform(-39,-14),0);o.rotation_euler.z=random.uniform(0,6);o.modifiers.new('s','SUBSURF')
    def u(t,k):
        rd(t,5,1.5,32)
        for i in rd.items:i[0].location.x+=3;i[0].location.y-=21
        look((-1.5+.7*k,-42.5+1.4*k,.75),(1.5,-10,3.4),-1.5)
    return u
def s07():
    st,_=lit('whole');camera(50);d=dust(70,(.7,.5,.9),3,.004);iron,_=mat('iron',(.12,.12,.13),.4,Metallic=1.);bar=lathe('bar',[(.0,0),(.012,.02),(.022,.10),(.022,1.4)],iron,12);random.seed(3);w=bpy.data.materials['wall'];ch=[]
    for i in range(34):
        q=rock(w,[random.uniform(.008,.032)]*3,i,2,.3);ch.append((q,random.uniform(-.2,.2),random.uniform(-.2,.2),random.uniform(-.55,.55),random.uniform(-1.3,-.3),random.uniform(.1,.9),random.uniform(0,.5)))
    def u(t,k):
        d(t,(0,-.7,0));p=ease((t-1.35)/1.5);sh=(.010*sn(t,7)+.006*sn(t,11))*(1-p)*min(1,t*2)
        st.location=(sh+.06*p,.02-.62*p,-.10*p**2);st.rotation_euler=(.35*p,.25*p,sh*3+.3*p);a=-.25+.18*sn(t,1.8)*(1-p);bar.location=(.20+.9*p,-.10-.2*p,-.03);bar.rotation_euler=(1.15+a*.5,.55+.6*p,-.3)
        for q,x,z,vx,vy,vz,dl in ch:
            s=t-.6-dl*2.6
            if s<0:q.location=(0,.9,0)
            else:q.location=(x*.9+vx*s,-.12+vy*s*.6,z+vz*s-4.9*s*s);q.rotation_euler=(s*7,s*5,0)
        look((-.55+.25*k,-2.15+.2*k+.0,.18),(0,-.05*p,0),1+sh*60)
    return u
def s08():
    camera(50);D=json.load(open('dl/package/land-50m.json'));T=D['transform'];A=[]
    for a in D['arcs']:
        x=y=0;L=[]
        for dx,dy in a:x+=dx;y+=dy;L.append((x*T['scale'][0]+T['translate'][0],y*T['scale'][1]+T['translate'][1]))
        A.append(L)
    B=(26,66,6,42)
    def clip(P):
        for ax,lim,s in((0,B[0],1),(0,B[1],-1),(1,B[2],1),(1,B[3],-1)):
            O=[]
            for i in range(len(P)):
                a,b=P[i-1],P[i];ia,ib=(a[ax]-lim)*s>=0,(b[ax]-lim)*s>=0
                if ia!=ib:q=(lim-a[ax])/(b[ax]-a[ax]);O.append((a[0]+q*(b[0]-a[0]),a[1]+q*(b[1]-a[1])))
                if ib:O.append(b)
            P=O
            if not P:return P
        return P
    X=lambda lo,la:((lo-45)*.92*.1,(la-24)*.1);cu=bpy.data.curves.new('land','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=.035;cu.bevel_depth=.006
    for g in D['objects']['land']['geometries']:
        for poly in(g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]):
            for ring in poly:
                P=[]
                for i in ring:P+=(A[i] if i>=0 else A[~i][::-1])[:-1]
                P=clip(P)
                if len(P)>7:
                    s=cu.splines.new('POLY');s.points.add(len(P)-1);s.use_cyclic_u=True
                    for q,p in zip(s.points,P):q.co=(*X(*p),0,1)
    m,b=mat('land',(.55,.38,.21),.9);vary(m,b,(.42,.27,.14),(.66,.48,.28),2.2);bump(m,b,5,.8,.03);cu.materials.append(m);new(bpy.data.objects.new('land',cu))
    sea,b=mat('sea',(.02,.07,.10),.35);bump(sea,b,14,.5,.01);boxes('sea',[(0,0,-1.03,30,30,1)],sea);sky((.5,.45,.4),(.3,.33,.4),.5);sun(32,140,3.6,(1,.80,.56),.03)
    def em(c,s):
        m=bpy.data.materials.new('em');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);e.inputs[1].default_value=s;o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],o.inputs[0]);return m
    M,H=X(39.83,21.42),X(49.6,25.4);red=em((.75,.03,.01),1.1);wh=em((1,.95,.85),1.3);n=60;pts=[(M[0]+(H[0]-M[0])*i/n,M[1]+(H[1]-M[1])*i/n+.10*math.sin(math.pi*i/n),.055) for i in range(n+1)];ds=[]
    for i in range(0,n,2):
        a,b=Vector(pts[i]),Vector(pts[i+1]);o=boxes('d',[(0,0,0,(b-a).length*1.25,.016,.008)],red);o.location=a;o.rotation_euler.z=math.atan2(b.y-a.y,b.x-a.x);ds.append((o,i/n))
    f=bpy.data.fonts.load(os.path.abspath('fonts/m900.ttf'));pins=[]
    for p,s,dx,dy in((M,'MECCA',.10,-.20),(H,'AL-AHSA',-.16,.10)):
        o=lathe('pin',[(0,0),(.034,0),(.034,.02),(0,.02)],wh,32);o.location=(*p,.045);t=bpy.data.curves.new('t','FONT');t.body=s;t.font=f;t.size=.125;t.align_x='CENTER';t.extrude=.004;t.materials.append(wh);q=new(bpy.data.objects.new('t',t));q.location=(p[0]+dx,p[1]+dy,.055);pins.append((o,q))
    def u(t,k):
        g=ease((t-.5)/2.2)
        for o,a in ds:o.hide_render=a>g
        pins[1][1].hide_render=g<.9;x=M[0]+(H[0]-M[0])*(.46+.08*k);look((x,-2.1+.12*k,2.75-.25*k),(x,.0,0),0)
    return u
def s09():
    HZ[0]=(1,.52,.25);HZ[1]=.8;HZ[2]=30;HZ[3]=300;h=dunes((.55,.31,.15),(.6,.35,.18),amp=4,ridge=(14,5,12));sky((1,.55,.25),(.18,.16,.34),.85,.6);sun(9,60,4.5,(1,.55,.26),.05);camera(50);rd=riders(9,21,(1,1),leader=False);wd,_=mat('crate',(.12,.06,.025),.8);items=rd.items
    cr=boxes('crate',[(0,.15,2.2,.95,.7,.62)],wd,items[3][1]);[bpy.data.objects.remove(c) for c in list(items[3][1].children) if c.name.startswith(('r','sp'))]
    def u(t,k):
        rd(t,0,.75,24)
        for i,it in enumerate(items):
            o=it[0];x=8.5-i*4.6+1.5*t;y=14+1.2*math.sin(i);o.rotation_euler.z=math.pi/2;o.location=(x,y,float(h(x,y)))
        look((-3+1.1*t,-19,float(h(-3+1.1*t,-19))+2.2),(-3+1.3*t,14,7.6))
    return u
def s10():
    c=mecca(30,seed=9,dens=.95);day();camera(30)
    def u(t,k): c(t);look((-15+2.4*k,-29+1.5*k,2.7+.3*k),(-1,0,6.0))
    return u
def s11():
    lit('hole');camera(50);a=arm_mesh();d=dust(40,(.7,.5,.9),5,.003)
    def u(t,k): d(t,(0,-.7,0));p=ease(t/1.35);a.rotation_euler=(math.radians(8),0,math.radians(208-3*p));a.location=(.20-.22*p,-.62+.72*p+.004*sn(t,.6),-.08+.04*p);look((-.85+.12*k,-1.95+.25*k,.30),(.02,-.12,-.01),0)
    return u
def s12():
    corner('hole');bg=sky((.45,.42,.40),(.14,.19,.30),.5);so,l,aim=sun(30,-90,4,(1,.8,.6),.03);camera(50)
    def u(t,k):
        c=(t*.55)%1;az=-168+156*c;aim(12+46*math.sin(math.pi*c),az);day=math.sin(math.pi*c)**.6;l.energy=5.5*day;l.color=(1,.62+.28*day,.35+.45*day);bg.inputs[1].default_value=.10+.5*day;look((.15-.3*k,-2.7+.6*k,.05),(0,0,0))
    return u
def mosque():
    HZ[0]=(.35,.24,.15);HZ[1]=.45;HZ[2]=12;HZ[3]=75;p,b=mat('pil',(.40,.29,.19),.85);vary(p,b,(.30,.21,.13),(.46,.34,.22),1.2);bump(p,b,6,.5,.03);haze(p,.8);fl,b=mat('mat',(.33,.22,.12),.9);vary(fl,b,(.26,.16,.08),(.42,.29,.16),2,4,(1,8,1));bump(fl,b,20,.6,.012);haze(fl,.8)
    boxes('f',[(0,20,-1,60,90,1)],fl);boxes('c',[(0,20,8.4,60,90,1)],p)
    for y in range(0,45,6):
        e=empty('r');e.location=(0,y,0);arcade(9,5.2,7.6,p,e,.9)
    boxes('back',[(0,48,0,60,1,9)],p)
    sky((.3,.25,.2),(.2,.2,.25),.35);area((-6.5,3,7.8),(0,3,0),1.6,900,(1,.80,.52));area((6,-10,5),(0,3,1),5,120,(1,.7,.45));area((0,32,7),(0,30,0),6,1100,(1,.7,.4))
    # light shaft
    m=bpy.data.materials.new('sh');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;e=n('ShaderNodeEmission');e.inputs[0].default_value=(1,.78,.48,1);e.inputs[1].default_value=.35;tr=n('ShaderNodeBsdfTransparent');mi=n('ShaderNodeMixShader');lw=n('ShaderNodeLayerWeight');lw.inputs[0].default_value=.5;iv=n('ShaderNodeMath');iv.operation='SUBTRACT';iv.inputs[0].default_value=1;mu=n('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=.28;o=n('ShaderNodeOutputMaterial');L=nt.links.new;L(lw.outputs[1],iv.inputs[1]);L(iv.outputs[0],mu.inputs[0]);L(mu.outputs[0],mi.inputs[0]);L(tr.outputs[0],mi.inputs[1]);L(e.outputs[0],mi.inputs[2]);L(mi.outputs[0],o.inputs[0])
    a,b=Vector((-6.5,3,7.8)),Vector((0,3,0));c=lathe('shaft',[(1.9,0),(.6,(a-b).length)],m,40);c.location=b;c.rotation_euler=(a-b).to_track_quat('Z','Y').to_euler();c.visible_shadow=False
def sack():
    m,b=mat('sack',(.20,.125,.06),.95);bump(m,b,140,.8,.008);e=empty('sack');from mathutils import noise
    PR=[(0,0),(.22,0),(.36,.03),(.43,.11),(.44,.20),(.40,.31),(.31,.41),(.19,.49),(.095,.545),(.066,.575),(.095,.615),(.15,.67),(.175,.71),(.15,.70),(.0,.60)]
    P2=[];
    for i in range(len(PR)-1):
        for k in range(5): 
            q=k/5;P2.append(tuple(PR[i][c]*(1-q)+PR[i+1][c]*q for c in(0,1)))
    for _ in range(4): P2=[P2[0]]+[tuple((P2[i-1][c]+2*P2[i][c]+P2[i+1][c])/4 for c in(0,1)) for i in range(1,len(P2)-1)]+[P2[-1]]
    o=lathe('sk',P2,m,128)
    for v in o.data.vertices:
        p=v.co.copy();a=math.atan2(p.y,p.x);z=p.z;g=ease((z-.12)/.35);f=1+g*(.10*math.sin(a*9+2.2*math.sin(a*2)+z*3)+.05*math.sin(a*17+1))+.20*noise.noise(Vector((p.x*3.2,p.y*3.2,z*3.2)))*(1-g*.4)+.05*noise.noise(p*11)
        v.co=(p.x*f*1.08+.05*max(0,z-.4),p.y*f*.95,z*(1+.10*noise.noise(Vector((p.x*3,p.y*3,5)))))
    o.data.materials.clear();o.data.materials.append(m);o.parent=e;rp,b=mat('rope',(.42,.30,.16),.9);bump(rp,b,80,.8,.01)
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=.075,minor_radius=.013,location=(0,0,.545+.02*i));q=bpy.context.object;q.data.shade_smooth();q.data.materials.append(rp);q.parent=e
    return e
def s13():
    mosque();bpy.data.objects.remove(bpy.data.objects['shaft']);e=sack();camera(44);d=dust(110,(4,4,3.5),4,.012,(1,.8,.5),1.1);pf=dust(46,(1,1,1),9,.03,(.55,.40,.24),.8);L=3.0
    def u(t,k):
        d(t,(0,2,3));s=max(0,L-t)
        if t<L:e.location=(-2.4*s,3-1.2*s,4.9*s*s*.55+.0);e.rotation_euler=(-1.6*s,2.6*s,s)
        else:q=t-L;e.location=(0,3,.10*abs(math.sin(q*9))*math.exp(-q*6));e.rotation_euler=(0,.10*math.sin(q*12)*math.exp(-q*5),0)
        pf(t);random.seed(2);q=max(0,t-L)
        for o in[x for x in bpy.data.objects if x.type=='MESH' and x.data.materials and x.name.startswith('d') and x.data.name==PF[0]]:
            a=random.uniform(0,6.283);r=(.35+random.uniform(.3,1.3)*(1-math.exp(-q*2.2)));o.location=(r*math.cos(a),3+r*math.sin(a),.05+random.uniform(.05,.5)*(1-math.exp(-q*2))-.12*q);o.hide_render=t<L
        look((.9-.3*k,-8.5+1.6*k,1.15),(0,4,2.5-.9*ease((t-1.8)/1.4)),0 if t<L else .8*math.sin((t-L)*40)*math.exp(-(t-L)*7))
    PF=[[x for x in bpy.data.objects if x.name.startswith('d')][-1].data.name];return u
def s14():
    mosque();bpy.data.objects.remove(bpy.data.objects['shaft']);e=sack();e.location=(0,3,0);camera(50);d=dust(70,(1.5,1.5,1.2),4,.0045,(1,.8,.5),1.1);p,b=mat('parch',(.72,.56,.35),.85);vary(p,b,(.60,.43,.24),(.78,.63,.42),9);nx,ny=26,20;v=[];f=[]
    for j in range(ny):
        for i in range(nx):
            x,y=i/(nx-1)-.5,j/(ny-1)-.5;ed=.006*math.sin(i*2.1+j)*((i in(0,nx-1)) or (j in(0,ny-1)));v.append((x*.40+ed,y*.27+ed,.012+.35*max(0,abs(x)-.33)**1.5+.004*math.sin(x*9+y*5)))
    f=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)];n=pymesh('note',v,f,p,None,True);n.modifiers.new('s','SUBSURF');N=empty('N');n.parent=N;N.location=(.10,2.35,.012);N.rotation_euler=(math.radians(9),0,math.radians(9))
    # abstract ink lines, deliberately not real lettering
    ink,_=mat('ink',(.03,.015,.01),.9);random.seed(11)
    for r in range(5):
        x=-.13
        while x<.13:
            w=random.uniform(.012,.034);q=[(x+w*i/6,.082-.040*r+.0045*math.sin(i*1.9+r+x*60),.0185) for i in range(7)];vv=[(a,b+s*.0017,c) for a,b,c in q for s in(-1,1)];pymesh('ink',vv,[(i*2,i*2+2,i*2+3,i*2+1) for i in range(6)],ink,N);x+=w+random.uniform(.004,.012)
    def u(t,k): d(t,(0,2.2,.8));z=ease(k*1.1);look((.75-.55*z,.25+.75*z,.62+.12*z),(.02+.06*z,2.85-.42*z,.27-.22*z))
    return u
def s15():
    lit('silver');camera(50);d=dust(40,(.7,.5,.9),7,.003)
    def u(t,k): d(t,(0,-.7,0));a=math.radians(-90-24+40*ease(k));r=2.15-.4*k;look((r*math.cos(a),r*math.sin(a),.16-.1*k),(0,-.02,0))
    return u
def s16():
    c=mecca(30,seed=13,dens=1.);day();camera(38)
    def u(t,k): c(t);a=math.radians(-60-8*k);look((36*math.cos(a),36*math.sin(a),10+1.5*k),(0,0,4.6))
    return u
def s17():
    corner('silver');sky((.10,.10,.13),(.03,.04,.07),.5);k1=area((-1.8,-1.2,1.9),(0,0,0),.35,60,(1,.76,.48));area((1.8,-.8,-.6),(0,0,0),1,7,(.5,.65,1));camera(58);d=dust(60,(.6,.5,.8),8,.003)
    def u(t,k): d(t,(0,-.6,0));k1.location.x=-1.8+2.4*ease(k);k1.rotation_euler=(k1.location-Vector((0,0,0))).to_track_quat('Z','Y').to_euler();look((.30-.25*k,-2.35+.85*ease(k),-.18+.18*k),(0,0,0))
    return u
def s18():
    c=mecca(36,dusk=False,seed=17);HZ[1]=.9;HZ[0]=(1,.62,.34);[setattr(n.inputs[0],'default_value',(1,.60,.33,1)) for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type=='EMISSION'];sky((1,.62,.34),(.20,.26,.50),.75,.6);sun(17,-150,5,(1,.62,.32),.03);camera(30)
    def u(t,k): c(t);z=ease(k);look((-14-14*z,-31-24*z,4+27*z),(0,0,6.5-1.5*z))
    return u
CUTS=[('s01',0),('s02',2.6),('s03',6.0),('s04',11.0),('s05',14.6),('s06',18.6),('s07',21.3),('s08',25.4),('s09',28.9),('s10',33.6),('s11',36.6),('s12',39.9),('s13',45.6),('s14',50.6),('s15',59.2),('s16',65.3),('s17',68.5),('s18',74.6),(None,80.0)]
