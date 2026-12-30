"""Scenes 1-6. Usage: SCENE=street python scenes.py OUTDIR WIDTH SAMPLES FRAMES [THREADS]"""
from lib import *
SC=os.environ['SCENE']; TAU=math.tau
cd=D.cameras.new('c'); cam=D.objects.new('c',cd); S.collection.objects.link(cam); S.camera=cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.clip_start=.02; cd.clip_end=900
def aim(p,t,lens=None,focus=None,fs=None):
    cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    if lens: cd.lens=lens
    if focus: cd.dof.use_dof=True; cd.dof.focus_distance=focus
    if fs: cd.dof.aperture_fstop=fs
def light(kind,loc,col,e,tgt=None,size=.05,**k):
    q=D.lights.new('q',kind); q.color=col; q.energy=e
    if kind=='SUN': q.angle=size
    elif kind=='AREA': q.size=size
    else: q.shadow_soft_size=size
    for a,v in k.items(): setattr(q,a,v)
    o=D.objects.new('q',q); S.collection.objects.link(o); o.location=loc
    if tgt: o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
def sky(lo,hi,s=1):
    wd=D.worlds.new('w'); S.world=wd; wd.use_nodes=True; n,l=wd.node_tree.nodes,wd.node_tree.links; bg=n['Background']
    tx=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); l.new(tx.outputs['Generated'],sx.inputs[0]); rp=n.new('ShaderNodeValToRGB'); l.new(sx.outputs[2],rp.inputs[0])
    e=rp.color_ramp.elements; e[0].color=(*lo,1); e[1].color=(*hi,1); e[1].position=.5; l.new(rp.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=s; return wd,n,l,bg,rp,tx
def haze(b,dens,an=.45):
    m=D.materials.new('haze'); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); v=n.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value=dens; v.inputs['Anisotropy'].default_value=an
    o=n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(v.outputs[0],o.inputs['Volume']); return box(*b,m,0),v.inputs['Density']
def glassm(name,col=(1,1,1),rough=0,ior=1.45):  # clear glass that lets light through its shadow
    m=mat(name,col,rough,Transmission_Weight=1,IOR=ior); n,l=m.node_tree.nodes,m.node_tree.links; t=n.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(*[c*.9 for c in col],1)
    p=n.new('ShaderNodeLightPath'); x=n.new('ShaderNodeMixShader'); l.new(p.outputs['Is Shadow Ray'],x.inputs[0]); l.new(n['Principled BSDF'].outputs[0],x.inputs[1]); l.new(t.outputs[0],x.inputs[2]); l.new(x.outputs[0],n['Material Output'].inputs['Surface']); return m
def empty(*ch):
    e=D.objects.new('e',None); S.collection.objects.link(e)
    for c in ch: c.parent=e
    return e
def text(s,loc,size,m,align='CENTER',rot=(0,0,0)):
    c=D.curves.new('t','FONT'); c.body=s; c.size=size; c.align_x=align; c.align_y='CENTER'; o=D.objects.new('t',c); S.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; c.materials.append(m); return o
def ball(loc,r,m,sc=(1,1,1),sub=4):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=r,location=loc); o=bpy.context.object; o.scale=sc; return fin(o,m,0,True)
def show(o,v): o.hide_render=not v
def flick(f,k=0): return 1+.10*math.sin(f*.31+k)+.07*math.sin(f*.83+k*2.1)+.05*math.sin(f*1.37+k*3.3)
S.view_settings.exposure=.35

def street():
    asphalt=mat('asphalt',(.022,.023,.026),.24,var=.2,vscale=1.1,bump=.5,bscale=45); side=mat('side',(.12,.12,.12),.55,var=.15,vscale=2,bump=.3,bscale=30); line=mat('line',(.5,.5,.46),.5,bump=.2)
    metal=mat('metal',(.03,.032,.035),.4,.6); paint=mat('paint',(.02,.025,.045),.16,.3,Coat_Weight=1); paint2=mat('paint2',(.10,.012,.01),.18,.2,Coat_Weight=1); rub=mat('rub',(.01,.01,.01),.8); win=mat('win',(.005,.006,.008),.05)
    box(-5,5,-6,200,-.2,0,asphalt,0); [box(a,b,-6,200,-.2,.14,side,.03) for a,b in((-9,-5),(5,9))]
    for y in range(-4,120,5): box(-.07,.07,y,y+2.4,0,.004,line,0)
    for i in range(9): box(-4.5+i*1.05,-3.95+i*1.05,13.2,15.8,0,.004,line,0)
    city,wave=citymat()
    for sd in(-1,1):
        y=-6
        while y<190:
            w=random.uniform(11,19); d=9+random.uniform(0,1.2); h=random.uniform(12,34); a=sorted((sd*d,sd*(d+14))); box(*a,y,y+w-.3,0,h,city,.05); y+=w
    lm,LAMP=emis('lamp',(1,.62,.3),0); lamps=[]
    for i,y in enumerate((5,19,33,47,61)):
        for sd in(-1,1):
            tube([(sd*6,y,0),(sd*6,y,5),(sd*5.6,y,6.1),(sd*4.4,y,6.3)],.06,metal); box(sd*4.4-.3,sd*4.4+.3,y-.12,y+.12,6.2,6.32,metal,.03); box(sd*4.4-.24,sd*4.4+.24,y-.08,y+.08,6.18,6.2,lm,0)
            lamps.append((light('SPOT',(sd*4.4,y,6.1),(1,.62,.3),0,(sd*4.2,y,0),.1,spot_size=2.2,spot_blend=.8),i))
    sigs=[]
    for sd,x in((1,2.6),(-1,-2.6)):
        tube([(sd*5.5,16.6,0),(sd*5.5,16.6,5.0),(sd*5.2,16.6,5.4),(x,16.6,5.4)],.07,metal); box(x-.2,x+.2,16.45,16.75,4.35,5.5,rub,.03)
        for j,c in enumerate(((1,.03,.015),(1,.4,.02),(.03,1,.3))):
            m,s=emis('sig',c,0); q=ball((x,16.44,5.28-.36*j),.125,m,(1,.35,1)); sigs.append((j,s))
    sl=light('POINT',(2.6,16.1,5.2),(1,.05,.02),0,None,.1); sl2=light('POINT',(-2.6,16.1,5.2),(1,.05,.02),0,None,.1)
    def car(x,y,pt,r=0):
        prof=[(-2.1,.35),(-2.15,.62),(-1.95,.82),(-1.0,.93),(-.35,1.36),(.95,1.40),(1.65,1.0),(2.1,.92),(2.15,.5),(2.05,.32)]; n=len(prof); ws=[.84 if z<1 else .64 for _,z in prof]
        vs=[(-w,a,z) for (a,z),w in zip(prof,ws)]+[(w,a,z) for (a,z),w in zip(prof,ws)]; fs=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]
        me=D.meshes.new('car'); me.from_pydata(vs,[],fs); o=D.objects.new('car',me); S.collection.objects.link(o); fin(o,pt,.07,True); p=[o]
        v=[(-.60,-.98,.955),(.60,-.98,.955),(.52,-.40,1.33),(-.52,-.40,1.33)]; me=D.meshes.new('ws'); me.from_pydata([(a,b-.03,c+.03) for a,b,c in v],[],[(0,1,2,3)]); g=D.objects.new('ws',me); S.collection.objects.link(g); p.append(fin(g,win))
        for a in(-.80,.80):
            for b in(-1.3,1.3):
                w=lathe([(0,-.1),(.3,-.1),(.33,-.07),(.33,.07),(.3,.1),(0,.1)],(a,b,.33),rub,32); w.rotation_euler=(0,math.pi/2,0); p.append(w)
        for a in(-.6,.6):
            p.append(ball((a,-2.13,.66),.1,head,(1.5,.4,.7))); L=light('SPOT',(a,-2.22,.66),(.86,.92,1),900,(a*1.1,-22,.1),.05,spot_size=.85,spot_blend=.7); p.append(L)
        p.append(box(-.45,.45,-2.17,-2.12,.42,.55,rub,.02)); e=empty(*p); e.location=(x,y,0); e.rotation_euler[2]=r; return e
    head,_=emis('head',(.86,.93,1),60)
    c1=car(-2.3,44,paint); c2=car(2.4,30,paint2,.10)
    sky((.018,.026,.05),(.003,.006,.016)); light('SUN',(0,0,9),(.55,.7,1),.12,(3,6,0),.01); haze((-8.9,8.9,-5.9,150,.0,24),.017,.55); S.view_settings.exposure=.5
    def setup(f):
        p=1 if f<40 else {40:.3,41:.9,42:.1,43:.6,44:.8,45:.15,46:.4}.get(f,0)
        for L,i in lamps: L.data.energy=520*(p if i<2 else (1 if f<40+i*4 else 0))
        LAMP.default_value=22*p; wave.default_value=-.1 if f<44 else -.1+1.3*sm(44,62,f)
        for j,s in sigs: s.default_value=(26*p if j==0 else 0)
        sl.data.energy=sl2.data.energy=50*p; t=f/192
        c1.location=(-2.3,44-26*sm(30,230,f)*1.2,0); c2.location=(2.4,30-3*sm(0,120,f),0)
        aim((.5-.5*t,-3.6+2.2*t,1.45),(0,16,3.1-.6*t),30,17,2.0); S.cycles.film_exposure=1+.5*sm(46,90,f)
    return setup

def fridgescene():
    lin=mat('liner',(.72,.75,.77),.32,bump=.05,var=.06); gl=glassm('shelf',(.85,.97,.93)); clear=glassm('clear'); water=glassm('water',(.93,.98,1),0,1.33); ice=glassm('ice',(.88,.95,1),.12,1.31)
    milk=mat('milk',(.75,.76,.78),.45); blue=mat('blue',(.02,.10,.38),.4); jam=mat('jam',(.22,.008,.01),.1); lid=mat('lid',(.6,.42,.14),.3,.9); green=mat('green',(.06,.2,.03),.5,bump=.6,bscale=30); chz=mat('chz',(.75,.42,.06),.5,Subsurface_Weight=.15)
    tom=mat('tom',(.55,.03,.015),.16,Subsurface_Weight=.08); plate=mat('plate',(.75,.73,.68),.15,Coat_Weight=.4); juice=mat('juice',(.7,.26,.01),.2); mold=mat('mold',(.16,.2,.13),.95,bump=1,bscale=200)
    box(-.36,.36,.32,.36,0,1.3,lin,0); box(-.40,-.36,-.3,.36,0,1.3,lin,.01); box(.36,.40,-.3,.36,0,1.3,lin,.01); box(-.4,.4,-.3,.36,-.04,0,lin,.01); box(-.4,.4,-.3,.36,1.3,1.34,lin,.01)
    for z in(.30,.62,.98): box(-.355,.355,-.22,.315,z-.006,z,gl,.002); box(-.355,.355,-.232,-.218,z-.014,z+.006,lin,.004)
    for a in(-.35,.005): box(a,a+.345,-.2,.3,.02,.26,gl,.012)
    for i in range(6): ball((-.27+.09*(i%3),-.05+.12*(i//3),.09),.055,green,(1,1,.9),3)
    for i in range(3): ball((.08+.1*i,-.05,.08),.05,juice,(1,1,.95),3)
    box(-.31,-.19,.05,.17,.62,.84,milk,.006); box(-.312,-.188,.048,.172,.68,.74,blue,.002); me=box(-.31,-.19,.105,.115,.84,.89,milk,.002)
    lathe([(0,0),(.042,0),(.045,.01),(.045,.09),(.036,.11),(.036,.12)],(-.09,.1,.62),clear); lathe([(0,.004),(.041,.004),(.041,.08),(0,.08)],(-.09,.1,.62),jam); lathe([(.039,.11),(.039,.132),(0,.132)],(-.09,.1,.62),lid)
    lathe([(0,0),(.04,0),(.042,.01),(.042,.15),(.018,.21),(.018,.25),(0,.25)],(.27,.16,.62),juice); lathe([(.021,.24),(.021,.262),(0,.262)],(.27,.16,.62),blue)
    lathe([(0,.004),(.07,.004),(.12,.018),(.122,.015),(.075,0),(0,0)],(.11,-.02,.62),plate); toms=[ball((.11+x,-.02+y,.62+z),.036,tom,(1,1,.86)) for x,y,z in((-.045,0,.038),(.04,-.02,.038),(.0,.045,.038),(.0,.0,.095))]
    molds=[ball((.11+x,-.02+y,.62+z),r,mold,(1,.5,1),3) for x,y,z,r in((-.055,-.031,.05,.014),(.05,-.05,.045,.016),(.005,-.028,.112,.013))]
    lathe([(0,0),(.05,0),(.09,.05),(.098,.095),(.094,.095),(.086,.052),(.047,.006),(0,.006)],(-.14,-.1,.3),plate); wat=lathe([(0,0),(.05,0),(.082,.046),(.084,.05),(0,.05)],(-.14,-.1,.307),water)
    cubes=[]
    for x,y,z,r in((-.03,-.03,.03,.3),(.032,-.02,.03,1),(0,.035,.03,.6),(-.02,.0,.068,.2),(.025,.015,.07,.9)): c=box(-.14+x-.02,-.14+x+.02,-.1+y-.02,-.1+y+.02,.31+z-.018,.31+z+.02,ice,.005,r); cubes.append((c,c.location.z))
    lathe([(0,.004),(.06,.004),(.1,.016),(.102,.013),(.065,0),(0,0)],(.17,-.03,.3),plate); box(.11,.23,-.08,.02,.312,.365,chz,.006,.3)
    puddle=lathe([(0,.003),(.09,.003),(.1,.0015),(.103,0),(0,0)],(-.05,-.15,.3001),mixglass()); drops=[]
    for i in range(9): drops.append(ball((-.3+.075*i+random.uniform(-.02,.02),-.226,.613),.0045,water,(1,1,1.3),3))
    for i in range(150): ball((random.uniform(-.34,.34),.318,random.uniform(.33,1.2)),random.uniform(.0015,.004),water,(1,.5,1.1),2)
    sky((.01,.014,.028),(.01,.014,.028)); light('AREA',(-1.0,-1.5,1.6),(.5,.68,1),6,(0,0,.5),.5); to=light('SPOT',(.35,-1.35,.95),(1,.93,.82),26,(0,0,.5),.012,spot_size=.62,spot_blend=.5); haze((-.355,.355,-1.6,.31,.001,1.29),.22,.5)
    def setup(f):
        t=f/192; m=sm(20,185,f); s=1-.62*m
        for c,z in cubes: c.scale=(s,s,s); c.location.z=z-(z-.325)*.55*m
        wat.scale=(.55+.45*m,.55+.45*m,.12+1.0*m); puddle.scale=(.05+1.15*m,.05+.6*m,1)
        b=tom.node_tree.nodes['Principled BSDF']; a=(.55,.03,.015); d=(.075,.022,.010); q=sm(70,180,f); b.inputs['Base Color'].default_value=(*[i+(j-i)*q for i,j in zip(a,d)],1); b.inputs['Roughness'].default_value=.16+.5*q
        for o in toms: o.scale=(1+.04*q,1+.04*q,.86-.22*q)
        for o in toms[:3]: o.location.z=.658-.006*q
        toms[3].location.z=.712-.021*q; molds[2].location.z=.730-.027*q
        for i,o in enumerate(molds): k=max(.001,sm(105+i*12,190,f)); o.scale=(k,.5*k,k)
        for i,o in enumerate(drops): k=.2+.8*((t*2.2+i*.37)%1); o.scale=(k,k,1.3*k)
        tg=Vector((-.13+.26*sm(15,110,f)+.02*math.sin(f*.06),0,.42+.24*sm(40,130,f))); to.rotation_euler=(tg-to.location).to_track_quat('-Z','Y').to_euler()
        aim((.02+.05*math.sin(t*2),-1.18+.22*t,.70),(0,.0,.53+.05*t),44,1.1-.2*t,5)
    return setup

def tapscene():
    steel=mat('steel',(.6,.61,.63),.12,1,var=.06); sink=mat('sink',(.5,.51,.53),.28,1,var=.12,bump=.05); stone=mat('stone',(.55,.53,.5),.18,var=.1); water=glassm('water',(.95,.98,1),0,1.33); tile=mat('tile',(.55,.57,.56),.12,var=.06); frame=mat('frame',(.7,.68,.63),.4); dark=mat('dark',(.01,.01,.01),.5); wallm=mat('w',(.5,.46,.4),.85,bump=.3)
    leaf=mat('leaf',(.05,.16,.035),.4); terra=mat('terra',(.42,.16,.08),.8,bump=.3)
    for b in((-1,-.36,-.4,.4),(.36,1,-.4,.4),(-.36,.36,-.4,-.24),(-.36,.36,.22,.4)): box(*b,-.04,0,stone,.004)
    box(-.36,.36,-.24,.22,-.24,-.23,sink,0); box(-.36,.36,.21,.22,-.24,-.003,sink,0); box(-.36,-.35,-.24,.22,-.24,-.003,sink,0); box(.35,.36,-.24,.22,-.24,-.003,sink,0); lathe([(0,.002),(.035,.002),(.045,.004),(.048,0)],(0,-.02,-.23),dark)
    for i in range(14): box(-1+.146*i+.002,-1+.146*i+.144,.4,.412,0,.144,tile,.003)
    box(-1.5,1.5,.4,.55,.16,.2,frame,.006); box(-1.5,-.62,.42,.55,.2,1.6,wallm,0); box(.62,1.5,.42,.55,.2,1.6,wallm,0); box(-1.5,1.5,.42,.55,-.4,.16,wallm,0); [box(a-.02,a+.02,.46,.5,.2,1.6,frame,.004) for a in(-.6,0.0,.6)]
    lathe([(0,0),(.032,0),(.034,.006),(.024,.02),(.02,.05),(.02,.07)],(0,.28,0),steel); tube([(0,.28,.05),(0,.28,.28),(0,.22,.365),(0,.11,.375),(0,.03,.30),(0,.02,.25)],.0135,steel); lathe([(.0095,0),(.0165,0),(.0175,.004),(.0175,.034),(.0135,.038)],(0,.02,.216),steel)
    tube([(.02,.28,.055),(.05,.28,.07),(.105,.27,.10)],.006,steel); lathe([(0,0),(.05,0),(.07,.11),(.074,.12),(.065,.12),(0,.105)],(-.34,.33,0),terra)
    for k in range(22):
        a=random.uniform(0,TAU); d=random.uniform(.05,.14); tube([(-.34,.33,.1),(-.34+math.cos(a)*d*.5,.33+math.sin(a)*d*.35,.22),(-.34+math.cos(a)*d,.33+math.sin(a)*d*.6,.2+random.uniform(-.03,.09))],.004,leaf)
    city,wv=citymat(); wv.default_value=2
    for y in range(70,300,22):
        x=-y*.4
        while x<y*.4: w=random.uniform(10,19); box(x,x+w,y,y+10,-60,-20+y*.1+random.uniform(-8,12),city,0); x+=w+4
    N=26; me=D.meshes.new('st'); st=lathe([(.0085,-i*.44/N) for i in range(N+1)],(0,.02,.218),water,20); base=[v.co.copy() for v in st.data.vertices]
    bead=ball((0,.02,.212),.0075,water); drop=ball((0,.02,.2),.0062,water); wet=lathe([(0,.002),(.06,.002),(.075,.001),(.08,0)],(0,.0,-.2295),water); rip=[lathe([(.9,0),(.95,.05),(1,0)],(0,.02,-.2275),water) for _ in range(2)]
    sky((.05,.07,.125),(.006,.012,.034)); light('SUN',(0,0,0),(.56,.72,1),6,(-.34,-1,-.66),.01); light('AREA',(-.9,-.9,.7),(.45,.62,1),2.2,(0,.1,.1),.6); haze((-.99,.99,-1.4,.40,-.23,1.5),.05,.5); light('SPOT',(.75,.34,.75),(.75,.87,1),30,(0,.02,.05),.03,spot_size=.8,spot_blend=.6); light('SPOT',(-.7,.1,.6),(.6,.78,1),9,(0,.02,0),.05,spot_size=.8,spot_blend=.6)
    rel=(128,164)
    def setup(f):
        t=f/192; flow=1-.86*sm(24,104,f); on=f<112
        for i,(v,b) in enumerate(zip(st.data.vertices,base)):
            d=-b.z/.44; r=flow*(1-.42*math.sqrt(d))*(1+(1-flow)*.55*math.sin(d*(24+10*(1-flow))-f*1.9)); k=.003*(1-flow)*math.sin(d*9-f*.7)*d; v.co=(b.x*r+k,b.y*r,b.z if on else 0)
        st.data.update(); show(st,on)
        last=max([r for r in rel if r<=f],default=None); g=0
        if f>=112: st0=112 if last is None else last; nx=next((r for r in rel if r>f),None); g=sm(st0,nx,f) if nx else .35*sm(st0,240,f)
        show(bead,f>=106); k=.35+.75*g; bead.scale=(k,k,k*(1+.5*g**3)); bead.location.z=.2165-.0065*k
        show(drop,False)
        for r in rip: show(r,False)
        if last is not None:
            dt=(f-last)/24; z=.202-.5*9.81*dt*dt
            if z>-.222: show(drop,True); drop.location.z=z; drop.scale=(1,1,1.12)
            else:
                u=dt-.295
                for i,r in enumerate(rip):
                    q=u-.12*i
                    if 0<q<.7: show(r,True); a=.015+.16*q; r.scale=(a,a,.05*(1-q/.7))
        aim((.20-.10*t,-.66+.10*t,.40),(0,.05,.085),38,.77-.10*t,3.2)
    return setup

def phonescene():
    tablem=wood('table',(.13,.06,.03),(.42,.23,.11),'X',.26); body=mat('body',(.015,.015,.018),.22,.6); glass=mat('glass',(.004,.004,.005),.03,Coat_Weight=1); cover=mat('cover',(.28,.035,.03),.55,bump=.1,bscale=300); paper=mat('paper',(.7,.66,.56),.8); wallm=mat('w',(.45,.42,.38),.85,bump=.3); ceramic=mat('ceramic',(.78,.74,.66),.16,Coat_Weight=.4); frame=mat('frame',(.7,.68,.63),.4)
    box(-1.2,1.2,-.8,.8,-.04,0,tablem,.01); box(-2.5,-.5,1.6,1.75,-1,2.2,wallm,0); box(.5,2.5,1.6,1.75,-1,2.2,wallm,0); box(-.5,.5,1.6,1.75,-1,.15,wallm,0); box(-.02,.02,1.64,1.7,.15,2.2,frame,0); box(-.5,.5,1.64,1.7,.72,.75,frame,0)
    for i,(m,h) in enumerate(((cover,.03),(paper,.025),(cover,.022))): box(-.13,.13,.055,.24,.03*i,.03*i+h,m,.003,.06*i)
    mg=lathe([(0,0),(.034,0),(.039,.006),(.041,.09),(.0395,.093),(.037,.09),(.035,.01),(0,.008)],(.2,.12,0),ceramic); tube([(.239,.12,.075),(.268,.12,.068),(.266,.12,.035),(.238,.12,.022)],.0055,ceramic)
    ems={}
    def E(k,c,s): ems[k]=(emis(k,c,s)); return ems[k][0]
    w,h=.074,.158; p=[box(-w/2,w/2,-h/2,h/2,-.008,0,body,.006),box(-w/2+.002,w/2-.002,-h/2+.002,h/2-.002,-.0005,.0004,glass,.0)]
    scr=box(-w/2+.004,w/2-.004,-h/2+.004,h/2-.004,.0004,.0006,E('bg',(.02,.035,.09),1),0); p.append(scr); Wt=E('wt',(.85,.9,1),3.2); Rd=E('rd',(1,.05,.03),5); Dm=E('dm',(.45,.52,.68),1.2); Cd=E('cd',(.10,.12,.2),1)
    ui=[text('3:12',(0,.042,.0011),.024,Wt),text('No Service',(-.031,.068,.0011),.0052,Wt,'LEFT'),text('Wednesday, 31 December',(0,.0605,.0011),.0045,Dm),box(-.031,.031,-.028,.012,.0007,.0009,Cd,0),text('Emergency calls only',(0,.002,.0012),.0048,Wt),text('Message not delivered',(0,-.0085,.0012),.0044,Dm),text('Mum: "Are you okay?"',(0,-.0185,.0012),.0044,Dm)]
    b3=[text(s,(.0165,.068,.0011),.0052,Rd,'RIGHT') for s in('3%','2%','1%')]; bat=[box(.019,.030,.0655,.0705,.0007,.0009,Dm,0),box(.0196,.0294,.0661,.0699,.0009,.001,E('bk',(.01,.01,.02),1),0),box(.0199,.0215,.0664,.0696,.001,.0011,Rd,0)]
    off=[text('Powering off',(0,0,.0011),.0062,Wt)]; ph=empty(*p,*ui,*b3,*bat,*off); ph.location=(0,-.005,.078); ph.rotation_euler=(math.radians(68),0,0)
    gl=light('AREA',(0,-.03,.09),(.5,.65,1),.12,(0,-.6,.0),.07); sky((.03,.045,.085),(.004,.009,.026)); light('SUN',(0,0,0),(.56,.72,1),1.6,(-.35,-1,-.75),.01); light('AREA',(-1,-.5,1),(.45,.6,1),1.2,(0,0,0),.5); haze((-1.9,1.9,-1.3,1.55,.001,1.9),.12)
    base={k:v[1].default_value for k,v in ems.items()}
    def setup(f):
        t=f/192; a=f<126; o=126<=f<150; dim=1-.35*sm(60,120,f); lv=(dim if a else (.55 if o else 0))*(.35 if 96<=f<99 or 114<=f<117 else 1)
        for x in ui+bat: show(x,a)
        for i,x in enumerate(b3): show(x,a and i==(0 if f<62 else 1 if f<100 else 2))
        show(off[0],o); show(scr,a or o)
        for k,(m,s) in ems.items(): s.default_value=base[k]*lv
        gl.data.energy=.12*lv; aim((.05-.05*t,-.50+.10*t,.155),(.01,0,.078),46,.49-.1*t,4); S.cycles.film_exposure=1+.9*sm(150,185,f)
    return setup

def candlescene():
    tablem=wood('table',(.10,.05,.025),(.36,.19,.09),'X',.3); wallm=mat('w',(.42,.38,.33),.88,bump=.35,bscale=80); fl=wood('fl',(.08,.04,.02),(.26,.14,.07),'Y',.36,.14); wax=mat('wax',(.8,.7,.5),.45,Subsurface_Weight=.6,Subsurface_Scale=.02); blan=mat('blan',(.17,.055,.04),.95,bump=.9,bscale=170); hair=mat('hair',(.02,.013,.01),.6,bump=1,bscale=120); brass=mat('brass',(.7,.45,.18),.28,1); frame=mat('frame',(.6,.57,.52),.45); frost=glassm('frost',(.85,.93,1),.35); ceramic=mat('ceramic',(.7,.66,.58),.2); black=mat('bl',(.01,.01,.01),.7); pic=mat('pic',(.09,.11,.12),.4)
    box(-2.2,2.2,-3,2.4,-.1,0,fl,0); box(-2.2,-.95,2.2,2.4,0,2.7,wallm,0); box(.05,2.2,2.2,2.4,0,2.7,wallm,0); box(-.95,.05,2.2,2.4,0,1.0,wallm,0); box(-.95,.05,2.2,2.4,2.2,2.7,wallm,0); box(-2.4,-2.2,-3,2.4,0,2.7,wallm,0); box(2.2,2.4,-3,2.4,0,2.7,wallm,0); box(-2.2,2.2,-3,2.4,2.7,2.8,wallm,0)
    for a in(-.95,-.47,.01): box(a,a+.04,2.24,2.3,1,2.2,frame,.004)
    for z in(1.0,1.58,2.16): box(-.95,.05,2.24,2.3,z,z+.04,frame,.004)
    box(-.95,.05,2.27,2.275,1,2.2,frost,0); box(.55,1.15,2.17,2.2,1.35,1.95,black,.006); box(.6,1.1,2.165,2.171,1.4,1.9,pic,0)
    box(-.95,.95,.55,1.35,.70,.74,tablem,.01); [box(a-.03,a+.03,b-.03,b+.03,0,.70,tablem,.004) for a in(-.88,.88) for b in(.62,1.28)]
    fm=D.materials.new('flame'); fm.use_nodes=True; n,l=fm.node_tree.nodes,fm.node_tree.links; n.clear(); g=n.new('ShaderNodeTexCoord'); s=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Generated'],s.inputs[0]); r=n.new('ShaderNodeValToRGB'); l.new(s.outputs[2],r.inputs[0]); e=r.color_ramp.elements; e[0].color=(.05,.12,.9,1); e[1].color=(1,.42,.08,1); q=e.new(.22); q.color=(1,.5,.13,1); q=e.new(.5); q.color=(1,.68,.28,1); em=n.new('ShaderNodeEmission'); em.inputs[1].default_value=26; l.new(r.outputs[0],em.inputs[0]); o=n.new('ShaderNodeOutputMaterial'); l.new(em.outputs[0],o.inputs[0])
    fl_=[]
    for i,(x,y,h) in enumerate(((.33,.80,.15),(.47,.92,.09),(-.62,.95,.12),(.62,.78,.055))):
        lathe([(0,.012),(.045,.012),(.055,.02),(.058,.018),(.05,.0),(0,0)],(x,y,.74),brass); lathe([(.026,0),(.026,h-.006),(.022,h),(.012,h-.005),(0,h-.006)],(x,y,.752),wax); tube([(x,y,.752+h-.008),(x+.001,y,.752+h+.012)],.0012,black)
        for k in range(4): a=random.uniform(0,TAU); q=random.uniform(.02,.05); tube([(x+.0255*math.cos(a),y+.0255*math.sin(a),.75+h),(x+.0265*math.cos(a),y+.0265*math.sin(a),.75+h-q)],.003,wax)
        F=lathe([(0,0),(.0055,.006),(.0085,.016),(.0075,.028),(.004,.042),(.001,.054),(0,.056)],(x,y,.752+h+.004),fm,24); F.visible_shadow=False; fl_.append((F,light('POINT',(x,y,.752+h+.032),(1,.52,.2),7,None,.012)))
    lathe([(0,0),(.034,0),(.039,.006),(.041,.09),(.0395,.093),(.037,.09),(.035,.01),(0,.008)],(.12,.78,.74),ceramic)
    # figure wrapped in a blanket, seen from behind in three-quarter view
    n_=160; prof=[(.40,.0),(.41,.2),(.40,.45),(.37,.7),(.33,.9),(.285,1.03),(.20,1.13),(.125,1.19),(.10,1.22)]; pts=[]
    for k in range(49):
        u=k/48*(len(prof)-1); i=min(int(u),len(prof)-2); w=u-i; pts.append(tuple(a+(b-a)*w for a,b in zip(prof[i],prof[i+1])))
    fg=lathe(pts,(-.16,.12,0),blan,n_)
    for v in fg.data.vertices:
        a=math.atan2(v.co.y,v.co.x); z=v.co.z; k=1+(.055*math.sin(a*7+z*3)+.03*math.sin(a*13-z*6+1)+.02*math.sin(a*23+z*9))*max(0,1-z/1.2)+.012*math.sin(z*28+a*2); v.co.x*=k*1.08; v.co.y*=k*.78
    fg.modifiers.new('s','SUBSURF').render_levels=1; col=lathe([(.115,0),(.15,.02),(.165,.06),(.15,.10),(.125,.09)],(-.16,.135,1.155),blan,96); hd=ball((-.155,.15,1.335),.105,hair,(.86,1.0,1.18)); ball((-.13,.10,1.45),.045,hair,(1.1,1,.9))
    # breath: soft noisy puff leaving to the right of the face
    bm=D.materials.new('breath'); bm.use_nodes=True; n,l=bm.node_tree.nodes,bm.node_tree.links; n.clear(); tc=n.new('ShaderNodeTexCoord'); ln=n.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; l.new(tc.outputs['Object'],ln.inputs[0]); nt=n.new('ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=2.6; nt.inputs['Detail'].default_value=4; l.new(tc.outputs['Object'],nt.inputs['Vector'])
    mr=n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=1; mr.inputs['From Max'].default_value=.1; l.new(ln.outputs['Value'],mr.inputs[0]); nr=n.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value=.42; nr.inputs['From Max'].default_value=.72; l.new(nt.outputs[0],nr.inputs[0]); m1=n.new('ShaderNodeMath'); m1.operation='MULTIPLY'; l.new(mr.outputs[0],m1.inputs[0]); l.new(nr.outputs[0],m1.inputs[1]); oi=n.new('ShaderNodeObjectInfo'); m2=n.new('ShaderNodeMath'); m2.operation='MULTIPLY'; l.new(m1.outputs[0],m2.inputs[0]); l.new(oi.outputs['Alpha'],m2.inputs[1]); vs=n.new('ShaderNodeVolumeScatter'); vs.inputs['Anisotropy'].default_value=.55; l.new(m2.outputs[0],vs.inputs['Density']); o=n.new('ShaderNodeOutputMaterial'); l.new(vs.outputs[0],o.inputs['Volume'])
    puffs=[]
    for i in range(3): q=ball((0,0,0),1,bm,sub=3); puffs.append(q)
    sky((.05,.07,.125),(.006,.012,.034)); light('SUN',(0,0,0),(.56,.72,1),2.6,(.30,-1,-.55),.01); light('AREA',(-1.6,-2.2,2.3),(.42,.58,1),12,(0,.3,1),1.2); haze((-2.19,2.19,-2.9,2.19,.001,2.69),.05)
    def setup(f):
        t=f/240
        for i,(F,L) in enumerate(fl_): k=flick(f,i*1.7); F.scale=(1,1,.8+.25*k); F.rotation_euler=(.06*math.sin(f*.17+i),.10*math.sin(f*.23+i*2),0); L.data.energy=7*k
        for i,q in enumerate(puffs):
            u=(f-18-74*i)/66
            if 0<u<1: show(q,True); a=.035+.17*u**.7; q.location=(.02+.34*u**.8,.27+.12*u,1.31+.10*u*u); q.scale=(a*1.35,a,a*.85); q.color=(1,1,1,60*(1-u)**1.3*min(1,u*8)); q.rotation_euler=(u*.6,0,i)
            else: show(q,False)
        aim((.62-.18*t,-2.25+.28*t,1.40),(.20,.6,1.13),35,2.55-.28*t,2.4)
    return setup

def starscene():
    wd,n,l,bg,rp,tx=sky((.020,.034,.066),(.0025,.005,.016)); cur=rp.outputs[0]
    def mth(op,a,b=None):
        q=n.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: l.new(v,q.inputs[i])
        return q.outputs[0]
    # milky way: a tilted great circle, broken up by noise
    dt=n.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; l.new(tx.outputs['Generated'],dt.inputs[0]); dt.inputs[1].default_value=Vector((.80,-.18,.30)).normalized(); ns=n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=3.6; ns.inputs['Detail'].default_value=11; ns.inputs['Roughness'].default_value=.62; l.new(tx.outputs['Generated'],ns.inputs['Vector'])
    ds=mth('ADD',mth('SUBTRACT',dt.outputs['Value'],.04),mth('MULTIPLY',mth('SUBTRACT',ns.outputs[0],.5),.28)); band=mth('EXPONENT',mth('MULTIPLY',mth('MULTIPLY',ds,ds),-38)); core=mth('MULTIPLY',band,mth('POWER',mth('MULTIPLY',ns.outputs[0],1.55),4.5)); STARS=n.new('ShaderNodeValue').outputs[0]
    def add(fac,colr):
        global_=n.new('ShaderNodeMix'); global_.data_type='RGBA'; global_.blend_type='ADD'; l.new(fac,global_.inputs[0]); global_.clamp_factor=False; l.new(cur,global_.inputs[6]); global_.inputs[7].default_value=(*colr,1); return global_.outputs[2]
    cur=add(mth('MULTIPLY',core,mth('MULTIPLY',STARS,.13)),(.75,.72,1))
    for sc,th,br,c in((60,.050,2.2,(.85,.92,1)),(130,.075,.9,(1,.93,.82)),(240,.10,.42,(.8,.88,1))):
        v=n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=sc; l.new(tx.outputs['Generated'],v.inputs['Vector']); sp=n.new('ShaderNodeSeparateColor'); l.new(v.outputs['Color'],sp.inputs[0]); q=mth('MULTIPLY',mth('LESS_THAN',v.outputs['Distance'],mth('MULTIPLY',sp.outputs[1],th*1.6)),mth('MULTIPLY',mth('POWER',sp.outputs[0],3 if sc<200 else 1.5),br)); cur=add(mth('MULTIPLY',mth('MULTIPLY',q,STARS),mth('ADD',.45,mth('MULTIPLY',band,1.3))),c)
    l.new(cur,bg.inputs[0])
    city,wv=citymat(); wv.default_value=2; roof=mat('roof',(.09,.09,.10),.7,bump=.4,bscale=20,var=.15); metal=mat('metal',(.05,.05,.055),.4,.7); cw,_=emis('cw',(1,.48,.15),5)
    for y in range(45,420,16):
        x=-y*.45-15
        while x<y*.45+15:
            w=random.uniform(9,18); h=-20+y*.035+random.uniform(-7,8)+(random.random()<.22 and abs(x+6)>y*.10+6)*random.uniform(8,24); box(x,x+w,y,y+random.uniform(8,12),-60,h,city,0)
            if random.random()<.45: a=x+random.uniform(1,w-2); z=h-random.uniform(2,12); box(a,a+.9,y-.06,y,z,z+1.3,cw,0)
            if random.random()<.3: box(x+w*.4,x+w*.4+.15,y+3,y+3.15,h,h+random.uniform(3,8),metal,0)
            x+=w+random.uniform(1.5,7)
    box(-12,12,-8,6,-1,0,roof,0); box(-12,12,5.6,6,0,.75,roof,.03); box(-3.6,-2.2,3.4,4.6,0,1.1,metal,.03); tube([(2.6,5,0),(2.6,5,2.3)],.03,metal); tube([(2.0,5,2.0),(3.2,5,2.0)],.015,metal); tube([(2.2,5,1.75),(3.0,5,1.75)],.015,metal)
    light('SUN',(0,0,0),(.56,.72,1),1.0,(-.6,.6,-.5),.01); haze((-250,250,8,420,-60,-6),.0028,.3); S.view_settings.exposure=.6
    def setup(f):
        t=f/240; e=sm(0,190,f); STARS.default_value=.35+1.15*sm(10,120,f); aim((.1,-1.6+.5*t,1.6),(.05,18,1.2+9.2*e),25,6.0,5.6); S.cycles.film_exposure=1+.5*e
    return setup
run({'street':street,'fridge':fridgescene,'tap':tapscene,'phone':phonescene,'candle':candlescene,'stars':starscene}[SC]())
