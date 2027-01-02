from lib import *
PX0,PX1,PY0,PY1=-6.5,-1.5,-3.,1.
LP=(-3.3,-1.0) # landing point
def arr(*o):return [np.array(x,float) for x in o]
# sheet path
SHEET=Path(catmull([(-6.45,3,6.95),(-5.2,3,5.92),(-3.2,3,4.28),(-1.2,3,2.62),(.4,3,1.25),(1.9,3,.30),(3.4,3,.07),(5.0,3,.05)],240))
def chute_path(bank=1.):
    P=[];R=[]
    for x in np.linspace(-6.0,3,90): P.append((x,3,7.05-.27*(x+6)))
    z0=P[-1][2]
    for a in np.linspace(0,math.pi,70)[1:]: P.append((3+2*math.sin(a),1+2*math.cos(a),z0-.95*a/math.pi))
    z1=P[-1][2]
    for x in np.linspace(3,-1.2,60)[1:]:
        f=(3-x)/4.2; P.append((x,-1,lerp(z1,1.05,1-(1-f)**1.35) if f<1 else 1.05))
    P=np.array(P)
    for p in P:
        r=0
        if p[0]>1.2:
            a=ss(1.2,3.2,p[0]); r=a
        R.append(-r*bank*math.radians(50))
    # T direction: curve turns right (clockwise from above) -> outer side is left(+side); raise outer side
    return Path(P,-np.array(R))
def halfpipe(r=.55,a0=-82,a1=82,n=17):
    a=np.radians(np.linspace(a0,a1,n)); return np.c_[r*np.sin(a),r-r*np.cos(a)]
FLAT=np.array([(-.55,.20),(-.53,.06),(-.45,.01),(-.25,0),(0,0),(.25,0),(.45,.01),(.53,.06),(.55,.20)]); 
FLAT=np.c_[np.interp(np.linspace(0,8,17),range(9),FLAT[:,0]),np.interp(np.linspace(0,8,17),range(9),FLAT[:,1])]
PIPE=halfpipe()
class World:
    def __init__(w,grass=True):
        w.s=reset(); s=w.s; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=.28; rs=np.random.RandomState(4)
        soil=clay('soil',(.30,.17,.085),.95,col2=(.45,.28,.15),scale=1.1,vstretch=(.5,1,2.2)); gr=clay('gr',(.10,.20,.035),.9,col2=(.16,.27,.05),scale=.7); gtop=clay('gtop',(.13,.25,.04),.9)
        w.gl=box('gl',(-400,PY0,-9),(PX0,500,0),soil); w.g2=box('g2',(PX1,PY0,-9),(400,500,0),soil); box('g3',(PX0,PY1+.012,-9),(PX1,500,0),soil)
        w.bot=box('bot',(PX0,PY0,-1),(PX1,PY1,0),soil)
        for a,b in(((-400,PY0-.02),(PX0,500)),((PX1,PY0-.02),(400,500)),((PX0,PY1),(PX1,500))): box('gt',(a[0],a[1],-.13),(b[0],b[1],.012),gr)
        w.plug=box('plug',(PX0,PY0-.02,-.13),(PX1,PY1,.012),gr)
        # stones in soil
        st=clay('stone',(.33,.29,.24),.9); 
        for i in range(34):
            x=rs.uniform(-13,13); z=rs.uniform(-5,-.5)
            if PX0-.3<x<PX1+.3: continue
            sph('st',(x,PY0,z),(rs.uniform(.08,.28),.06,rs.uniform(.06,.17)),st,seg=10)
        if grass: w.grass=w.mkgrass(lambda x,y:~((x>PX0)&(x<PX1)&(y<PY1)),gtop,60000,1); w.grass2=w.mkgrass(lambda x,y:((x>PX0)&(x<PX1)&(y<PY1)),gtop,60000,2)
        else: w.grass=w.grass2=None
        # pool
        tile=clay('tile',(.62,.84,.88),.3); w.tile=tile; cop=clay('cop',(.85,.80,.72),.6)
        w.walls=[box('wl',(PX0-.10,PY0+.01,-1),(PX0+.06,PY1,0),tile),box('wr',(PX1-.06,PY0+.01,-1),(PX1+.10,PY1,0),tile),box('wb',(PX0,PY1-.06,-1),(PX1,PY1+.10,0),tile)]
        w.floor=box('fl',(PX0,PY0+.01,-.05),(PX1,PY1,.08),tile)
        w.lines=[box('ln',(PX0,PY1-.075,-.012),(PX1,PY1-.05,.012),clay('tl',(.40,.66,.74),.4)) for _ in range(9)]
        w.cop=[box('c1',(PX0-.35,PY0,0),(PX0,PY1+.3,.10),cop,.03),box('c2',(PX1,PY0,0),(PX1+.35,PY1+.3,.10),cop,.03),box('c3',(PX0,PY1,0),(PX1,PY1+.3,.10),cop,.03)]
        w.wm=water('poolw',tint=(.60,.88,.97),body=.07); n=34; w.wn=n; xs=np.linspace(PX0+.06,PX1-.06,n); ys=np.linspace(PY0+.02,PY1-.06,n)
        X,Y=np.meshgrid(xs,ys,indexing='ij'); w.wxy=(X,Y); top=np.c_[X.ravel(),Y.ravel(),np.zeros(n*n)]
        f=gridfaces(n,n); fr=[i*n for i in range(n)]; v=list(top)+[(x,PY0+.02,-1) for x in xs]; f+=[(i*n,n*n+i,n*n+i+1,(i+1)*n) for i in range(n-1)]
        w.pw=mesh('pw',v,f,w.wm,True); w.fm=water('floodw',tint=(.66,.88,.96),body=.20,bodycol=(.25,.62,.85)); w.flood=box('flood',(-45,PY0+.005,0),(60,60,1),w.fm)
        # house
        wall=clay('wall',(.78,.66,.50),.8); roof=clay('roof',(.36,.11,.07),.8); wh=clay('white',(.85,.84,.80),.5); gl=clay('glass',(.16,.30,.40),.12); dr=clay('door',(.08,.25,.28),.5)
        y0,y1=1.5,8.5
        mesh('house',[(-9.5,y0,0),(-3.5,y0,0),(-3.5,y0,4),(-6.5,y0,6.4),(-9.5,y0,4),(-9.5,y1,0),(-3.5,y1,0),(-3.5,y1,4),(-6.5,y1,6.4),(-9.5,y1,4)],[(0,1,2,3,4),(9,8,7,6,5),(1,6,7,2),(5,0,4,9)],wall)
        for sgn in(1,-1):
            a=V(-6.5,0,6.55);b=V(-6.5+sgn*3.45,0,3.72); nrm=V(sgn*.63,0,.77)*.16
            v=[(*(p+q)[[0]],yy,(p+q)[2]) for yy in(y0-.35,y1+.35) for p,q in((a,0*nrm),(b,0*nrm),(b,nrm),(a,nrm))]
            mesh('roof',v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],roof)
            for k in range(1,9): 
                q=a*(1-k/9)+b*(k/9)+nrm; o=box('sh',(-.02,y0-.35,-.02),(.02,y1+.35,.03),clay('rl',(.27,.08,.05),.8) if 'rl' not in bpy.data.materials else bpy.data.materials['rl']); o.location=(q[0],(y0+y1)/2,q[2])
        for (x,z) in((-8.1,2.6),(-4.9,2.6)):
            box('wf',(x-.62,y0-.08,z-.72),(x+.62,y0+.02,z+.72),wh,.02); box('wg',(x-.5,y0-.1,z-.6),(x+.5,y0-.06,z+.6),gl); box('wc',(x-.03,y0-.12,z-.6),(x+.03,y0-.08,z+.6),wh); box('wc',(x-.5,y0-.12,z-.03),(x+.5,y0-.08,z+.03),wh)
        box('dr',(-7,y0-.07,0),(-6,y0+.02,2.1),dr,.02); sph('kn',(-6.15,y0-.1,1.0),.05,wh); box('ch',(-8.6,5,5),(-7.9,5.8,7.3),clay('brick',(.40,.17,.11),.9),.03)
        # fence
        v=[];f=[]
        def addb(lo,hi):
            b=len(v); v.extend([(x,y,z) for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])]); f.extend([tuple(b+i for i in q) for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))])
        for y in np.arange(-2.9,14,.34): addb((7.6,y,0),(7.66,y+.24,1.25+.03*math.sin(y*9)))
        addb((7.66,-2.9,.3),(7.73,14,.42)); addb((7.66,-2.9,.9),(7.73,14,1.02)); mesh('fence',v,f,clay('fen',(.75,.70,.62),.7))
        # trees
        w.trees(rs)
        # sheet
        w.tarp=clay('tarp',(.90,.55,.03),.28); sp=np.c_[np.linspace(-.85,.85,15),.035*np.cos(np.linspace(-9,9,15))]; w.sheet=Strip('sheet',SHEET,sp,w.tarp,130,.02)
        w.swm=water('sheetw',tint=(.70,.90,.98),body=.35,bodycol=(.35,.72,.92),flow=True); w.sheetw=Strip('sheetw',SHEET,np.c_[np.linspace(-.62,.62,11),.075+.0*np.linspace(0,1,11)],w.swm,130)
        pole=clay('pole',(.85,.36,.06),.5); w.pole=pole; w.sposts=[]
        for x,h in((-2.2,3.36),(-.6,2.06)):
            for y in(2.05,3.95): w.sposts.append(cyl('sp',(x,y,0),(x,y,h),.07,pole))
            w.sposts.append(cyl('sp',(x,2.05,h-.03),(x,3.95,h-.03),.055,pole))
        # chute
        w.cp0=chute_path(0); w.cp1=chute_path(1); w.cm=clay('chute',(.92,.50,.02),.25); w.ch=Strip('chute',w.cp0,FLAT,w.cm,260,.035)
        w.cwm=water('chutew',tint=(.70,.90,.98),body=.35,bodycol=(.30,.70,.92),flow=True); w.chw=Strip('chutew',w.cp0,np.c_[np.linspace(-.42,.42,9),np.full(9,.05)],w.cwm,260)
        w.cposts=[]; L=w.cp0.L
        for u in list(np.arange(2.2,L-.3,1.9)):
            p,T,S,U=w.cp0.at(u)
            if p[1]>2.5 and p[0]<-3.3: continue
            a=cyl('cpst',(p[0],p[1],0),(p[0],p[1],p[2]-.1),.085,pole); b=cyl('cpst',tuple(p-S*.24+V(0,0,-.13)),tuple(p+S*.24+V(0,0,-.13)),.075,pole)
            w.cposts.append((u,a,b))
        # start deck
        dk=clay('deck',(.50,.30,.15),.8,col2=(.60,.38,.2),scale=3); w.deck=[box('dk',(-7.5,2.2,6.95),(-5.95,3.8,7.07),dk,.02)]
        for x in(-7.4,-6.05):
            for y in(2.28,3.72): w.deck.append(cyl('dl',(x,y,4.6),(x,y,7.0),.06,pole)); 
        for y in(2.28,3.72): w.deck+= [cyl('dr',(-7.4,y,7.0),(-7.4,y,7.9),.045,pole),cyl('dr',(-7.4,y,7.85),(-6.2,y,7.85),.04,pole)]
        # kiddie pool
        cols=[(.85,.12,.10),(.92,.80,.25),(.08,.42,.75)]; w.kid=[]
        for i,c in enumerate(cols): w.kid.append(torus('kp%d'%i,(LP[0],LP[1],.13+.2*i),1.15,.125,clay('kp%d'%i,c,.25)))
        w.kid.append(sph('kw',(LP[0],LP[1],.40),(1.1,1.1,.04),water('kw',tint=(.6,.88,.97),body=.35)))
        # hose
        w.hose=Tube('hose',clay('hose',(.05,.33,.10),.4),40,None,4); w.noz=Tube('noz',clay('noz',(.80,.45,.05),.3),4); 
        # pump + pipes
        red=clay('pump',(.60,.045,.03),.3); gm=clay('gm',(.15,.16,.18),.4,metal=.6); w.pump=bpy.data.objects.new('pump',None); s.collection.objects.link(w.pump); w.pump.location=(-.55,-2.4,0)
        w.pm=[box('pb',(-.42,-.3,.06),(.42,.3,.2),gm,.03,w.pump),cyl('pc',(-.05,0,.5),(.52,0,.5),.27,red,w.pump),cyl('pv',(-.18,-.22,.48),(-.18,.22,.48),.33,red,w.pump),cyl('pe',(.5,0,.5),(.6,0,.5),.20,gm,w.pump),sph('pbt',(-.18,-.24,.48),.09,gm,w.pump)]
        w.fan=[box('fb',(-.03,-.01,-.24),(.03,.02,.24),bpy.data.materials['white'],0,w.pump) for _ in range(2)]
        for b in w.fan: b.location=(-.18,-.235,.48)
        pipe=water('pipe',tint=(.86,.93,.96),body=.10,bodycol=(.7,.85,.95)); w.inP=catm([(-2.2,-2.5,-2.2),(-2.2,-2.5,-1),(-2.2,-2.5,.25),(-1.9,-2.45,.52),(-1.1,-2.4,.5),(-.75,-2.4,.5)])
        up=[(1.6,-2.4,1),(1.6,-2.4,4),(1.6,-2.4,7.2),(1.2,-2.1,7.9),(-2,0.3,8.2),(-5.3,2.6,8.2),(-5.75,2.95,7.95),(-5.75,3,7.55)]
        w.outA=catm([(-.55,-2.4,.72),(-.35,-2.4,.95),(.4,-2.4,.6),(1.4,-2.4,.5)]+up); w.outB1=catm([(-.55,-2.4,.72),(-.55,-2.4,1.9),(-.4,-2.4,2.55),(.25,-2.4,2.65),(.6,-2.4,2.5),(.6,-2.4,2.05)]); w.outB2=catm([(.6,-2.4,.5),(.9,-2.4,.3),(1.4,-2.4,.4)]+up)
        w.pipes={k:Tube('pp'+k,pipe,90,None,5) for k in('in','A','B1','B2')}
        for k,p in(('in',w.inP),('A',w.outA),('B1',w.outB1),('B2',w.outB2)): w.pipes[k].set(p.P,.10)
        w.fl=clay('flow',(.05,.42,.85),.15); w.fld=clay('flowd',(.12,.26,.04),.3); w.b1=Blobs('fb1',90,w.fl); w.b2=Blobs('fb2',60,w.fld)
        # tank
        gls=water('tankg',tint=(.93,.97,.98),body=.03,wave=0); w.tw=water('tankw',tint=(.55,.62,.25),body=.4,bodycol=(.16,.28,.04)); sand=clay('sand',(.68,.47,.22),.95,col2=(.78,.58,.32),scale=9); tk=(.6,-2.4)
        w.tank=[cyl('tg',(*tk,.25),(*tk,2.05),.56,gls),cyl('tt',(*tk,2.02),(*tk,2.14),.60,gm),cyl('tb',(*tk,0),(*tk,.27),.60,gm),cyl('ts',(*tk,.62),(*tk,1.28),.53,sand),cyl('tw',(*tk,1.285),(*tk,2.0),.53,w.tw),cyl('tc',(*tk,.28),(*tk,.615),.53,water('tcl',tint=(.4,.8,.98),body=.3))]
        w.dirt=Blobs('dirt',110,clay('dirt',(.07,.055,.02),.9),8); w.chl=Blobs('chl',14,clay('chl',(.92,.93,.92),.4)); w.germ=Blobs('germ',16,clay('germ',(.22,.50,.05),.5),12); w.germe=Blobs('germe',32,cm('eyeb',(.012,.01,.01)) if 0 else clay('ge',(.01,.01,.01),.3),8)
        w.drops=Blobs('drops',240,clay('drops',(.50,.80,.95),.08),8); w.bub=Blobs('bub',70,water('bub',tint=(.9,.97,1),body=.45,bodycol=(.85,.95,1),wave=0),10); w.smoke=Blobs('smoke',40,clay('smk',(.62,.62,.62),.95),10)
        w.fire=Blobs('fire',26,clay('fire',(1,.13,.0),.8,emit=1.1),10); w.fire2=Blobs('fire2',26,clay('fire2',(1,.48,.01),.8,emit=1.3),10); w.stars=Blobs('stars',6,clay('star',(1,.7,.05),.4,emit=.8),8)
        # ring float
        w.ring=torus('ring',(0,0,0),.36,.13,clay('ring',(.90,.30,.42),.3)); w.ball=sph('ball',(0,0,0),.28,clay('ball',(.85,.10,.08),.3)); w.gnome=sph('duck',(0,0,0),.2,clay('duck',(.95,.70,.05),.3)); w.duckh=sph('dh',(.14,0,.24),.13,bpy.data.materials['duck'],w.gnome); 
        w.duckh.scale=(.65,.65,.65); w.duckh.location=(.6,0,1.1); sph('db',(1.25,0,1.05),(.25,.2,.1),bpy.data.materials['pole'],w.gnome,10)
        # cast
        w.kidc=Char('kid'); w.nb=Char('nb',top=(.48,.05,.05),shorts=(.35,.30,.20),skin=(.80,.50,.34),hair=(.16,.07,.03),style='beard')
        cast=[dict(top=(.85,.30,.03),shorts=(.05,.10,.35),hair=(.03,.015,.01),skin=(.50,.28,.16)),dict(top=(.80,.20,.35),shorts=(.10,.35,.45),hair=(.45,.14,.03),style='long'),dict(top=(.85,.55,.03),shorts=(.12,.28,.10),hair=(.02,.01,.01),style='bun',skin=(.80,.54,.36)),dict(top=(.20,.42,.75),shorts=(.30,.20,.12),hair=(.62,.38,.12)),dict(top=(.16,.42,.12),shorts=(.70,.55,.10),style='cap',skin=(.35,.18,.10)),dict(top=(.42,.18,.60),shorts=(.08,.08,.10),hair=(.05,.02,.01),style='long',skin=(.62,.38,.24))]
        w.q=[Char('q%d'%i,**c) for i,c in enumerate(cast)]
        c=bpy.data.cameras.new('cam'); w.cam=obj('cam',c); s.camera=w.cam; c.sensor_fit='VERTICAL'; c.clip_end=300
    def mkgrass(w,mask,mat,n,seed):
        rs=np.random.RandomState(seed); 
        x=rs.uniform(-16,16,n*2); y=PY0+(rs.uniform(0,1,n*2)**1.5)*20; 
        if seed==2: x=rs.uniform(PX0,PX1,14000); y=rs.uniform(PY0,PY1,14000)
        k=mask(x,y)&~((x<-3.5)&(x>-9.5)&(y>1.5)); x,y=x[k],y[k]; m=len(x); a=rs.uniform(0,6.28,m); h=rs.uniform(.09,.20,m); wd=.014+.0012*(y-PY0); b=rs.normal(0,.05,(m,2))
        dx,dy=np.cos(a)*wd,np.sin(a)*wd; v=np.stack([np.c_[x-dx,y-dy,np.zeros(m)],np.c_[x+dx,y+dy,np.zeros(m)],np.c_[x+b[:,0],y+b[:,1],h]],1).reshape(-1,3)
        me=bpy.data.meshes.new('grass'); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(m*3); me.loops.foreach_set('vertex_index',np.arange(m*3)); me.polygons.add(m); me.polygons.foreach_set('loop_start',np.arange(m)*3); me.update(calc_edges=True); return obj('grass',me,mat)
    def trees(w,rs):
        leaf=clay('leaf',(.10,.20,.05),.7,col2=(.20,.32,.10),scale=3); bark=clay('bark',(.16,.09,.055),.9); n=3600
        d=rs.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; r=rs.uniform(.82,1.02,n); k=1+.10*np.sin(d[:,0]*5+1)*np.cos(d[:,1]*4)+.07*np.sin(d[:,2]*7); c=d*(r*k)[:,None]*V(1.5,1.5,1.15)
        t=np.cross(d,rs.normal(size=(n,3))); t/=np.linalg.norm(t,axis=1)[:,None]; b=np.cross(d,t)+d*rs.uniform(-.5,.9,n)[:,None]; l=rs.uniform(.11,.19,n)[:,None]
        v=np.stack([c-t*l,c-b*l*.5,c+t*l,c+b*l*.5],1).reshape(-1,3); me=bpy.data.meshes.new('leaves'); me.from_pydata(v.tolist(),[],[(4*i,4*i+1,4*i+2,4*i+3) for i in range(n)]); me.materials.append(leaf)
        core,fc=sphere_data(20,12); cm_=bpy.data.meshes.new('core'); cm_.from_pydata((core*V(1.25,1.25,.95)).tolist(),[],fc); cm_.materials.append(leaf)
        for x,y,sc in((10.5,6,1.25),(13.5,1.5,1.1),(3.2,11,1.4),(7.0,15,1.5),(-1,14,1.3),(-12.5,5,1.3),(-12,12,1.5),(13,11,1.6),(-16,2.5,1.2),(17,6,1.3),(0,22,1.5),(10,23,1.6),(-8,20,1.6),(18,17,1.6),(-18,13,1.5),(4.5,19,1.4),(-4,27,1.7),(15,28,1.8)):
            z=2.7*sc
            for m in(me,cm_): o=obj('tree',m); o.location=(x,y,z); o.scale=(sc,)*3; o.rotation_euler=(0,0,x*3.1)
            Tube('trunk',bark,8).set([(x,y,-.1),(x+.06,y,1),(x-.04,y,z-.5)],[.20*sc,.13*sc,.10*sc])
    # ---- state
    def state(w,phase,depth=0.,level=None,bank=0.,water=True,tank=False,kiddie=False,build=1.):
        """phase: sheet|chute"""
        hide=lambda o,h: setattr(o,'hide_render',bool(h))
        sh=phase=='sheet'
        for o in [w.sheet.o,w.sheetw.o]+w.sposts: hide(o,not sh)
        hide(w.sheetw.o,not(sh and water))
        for o in [w.ch.o,w.chw.o]+w.deck+[x for c in w.cposts for x in c[1:]]: hide(o,sh)
        hide(w.chw.o,sh or not water)
        for o in w.kid: hide(o,not kiddie)
        w.setpool(depth,level)
        for b in(w.b1,w.b2,w.dirt,w.chl,w.germ,w.germe,w.drops,w.bub,w.smoke,w.fire,w.fire2,w.stars): b.hide()
        for p in w.pipes.values(): hide(p.o,True)
        for o in w.pm+w.fan+w.tank: hide(o,True)
        for o in(w.hose.o,w.noz.o,w.ring,w.ball,w.gnome,w.flood): hide(o,True)
        for o in w.gnome.children: hide(o,True)
        w.kidc.show(True); w.nb.show(False)
        for c in w.q: c.show(False)
        if not sh: w.setbank(bank)
    def setbank(w,b):
        if getattr(w,'_b',None)==b: return
        for u,_,bar in w.cposts: bar.hide_viewport=False; bar.scale=(1,1,1) if b<.05 or abs(chute_path(1).at(u)[2][2])<.15 else (.001,.001,.001)
        w._b=b; w.path=chute_path(b); w.prof=FLAT*(1-b)+PIPE*b; w.ch.set(0,w.path.L,w.prof,w.path)
        wp=np.c_[np.linspace(-.42,.42,9),np.full(9,.05)]; x=wp[:,0]; wp[:,1]=.05+b*(.55-np.sqrt(.55**2-x**2)-.0)*.72; w.chw.set(0,w.path.L,wp,w.path)
    def setpool(w,d,level=None):
        has=d>.02; w.depth=d
        w.bot.scale=(1,1,9-d); w.bot.location.z=-(9+d)/2
        w.plug.hide_render=has
        if w.grass2: w.grass2.hide_render=has
        for o in w.walls: o.hide_render=not has; o.scale.z=max(d,.01); o.location.z=-d/2+.005
        w.floor.hide_render=not has; w.floor.location.z=-d+.02
        for i,o in enumerate(w.lines): z=-.33*(i+.6); o.location.z=z; o.hide_render=(not has) or z<-d
        for o in w.cop: o.hide_render=not has
        if level is None and has:
            for o in w.cop+w.walls+w.lines+[w.floor]: o.hide_render=True
        w.pw.hide_render=level is None; w.level=level
    def waves(w,t,amp=.03,center=None,age=0,pow=0):
        if w.level is None: return
        X,Y=w.wxy; Z=w.level+amp*(np.sin(2.1*X+2.6*t)+np.sin(2.9*Y-2.1*t+1)+.6*np.sin(3.3*X-2.7*Y+3.4*t))/2
        if center is not None and age>0:
            R=np.hypot(X-center[0],Y-center[1]); Z=Z+pow*math.exp(-age*1.4)*np.cos(5*(R-2.2*age))*np.exp(-((R-2.2*age)**2)*.8)
        n=w.wn; v=np.zeros((n*n+n,3)); v[:n*n]=np.c_[X.ravel(),Y.ravel(),Z.ravel()]; v[n*n:]=np.c_[X[:,0],np.full(n,PY0+.02),np.full(n,-w.depth+.08)]
        w.pw.data.vertices.foreach_set('co',v.ravel()); w.pw.data.update()
    def flow(w,t,sp=3.2):
        for m in(w.swm,w.cwm): wset(m,off=(0,-t*sp,0))
        wset(w.wm,off=(t*.35,t*.2,t*.3)); wset(w.fm,off=(t*.5,t*.2,t*.3))
    def pumpon(w,t,tank=False,y=0,flow=True,dirty=0.,reach=99):
        w.pump.location.z=y
        for o in w.pm+w.fan: o.hide_render=False
        for i,o in enumerate(w.fan): o.rotation_euler=(0,t*9+i*math.pi/2,0)
        ks=('in','B1','B2') if tank else ('in','A')
        for k in ks: w.pipes[k].o.hide_render=False
        if tank:
            for o in w.tank: o.hide_render=False
        if flow:
            a=[];d=[]; off=(t*2.6)%.36; tot=0
            for k in ks:
                p={'in':w.inP,'A':w.outA,'B1':w.outB1,'B2':w.outB2}[k]
                for u in np.arange(off,p.L,.36):
                    if tot+u<reach: (d if (tank and dirty>.5 and k!='B2') else a).append(p.at(u)[0])
                tot+=p.L
            if a: w.b1.set(a,.085)
            if d: w.b2.set(d,.085)
    def splash(w,c,age,N=200,pw=1.,seed=0):
        if age<0 or age>1.6: return
        rs=np.random.RandomState(seed); a=rs.uniform(0,6.28,N); h=rs.uniform(.4,2.1,N)*pw; u=rs.uniform(2.5,6.5,N)*pw**.5
        x=np.c_[c[0]+np.cos(a)*(h*age+.25),c[1]+np.sin(a)*(h*age+.25),c[2]+u*age-4.9*age*age]; r=rs.uniform(.018,.07,N)*pw**.5*(x[:,2]>c[2]-.1); w.drops.set(x,r)
    def camera(w,pos,tgt,fov=38,shake=0,t=0,roll=0):
        p=V(*pos)+shake*V(math.sin(t*71),math.sin(t*83+1),math.sin(t*97+2)); d=Vector(V(*tgt)-p); w.cam.location=p; w.cam.rotation_mode='QUATERNION'; w.cam.rotation_quaternion=d.to_track_quat('-Z','Y'); w.cam.data.angle_y=math.radians(fov)
    def slider(w,c,u,path=None,pose='sit',t=0,lift=.17,pp=None,**k):
        path=path or w.path; p,T,S,U=path.at(u); wob=.03*math.sin(t*17)
        c.pose(pose,off=dict(haL=(0,wob,wob),haR=(0,-wob,-wob)),**k); c.place(p+U*(lift+.05),T,U); return p,T,S,U
def catm(P): return Path(catmull(P,160))
def cyl(name,a,b,r,mat,parent=None):
    a=Vector(a);b=Vector(b); n=24; v=[];h=(b-a).length
    for z in(0,h):
        for i in range(n): v.append((r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z))
    f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]
    o=mesh(name,v,f,mat,parent=parent); o.data.polygons.foreach_set('use_smooth',[True]*n+[False]*2); o.matrix_local=Matrix.Translation(a)@(b-a).to_track_quat('Z','Y').to_matrix().to_4x4(); return o
def torus(name,loc,R,r,mat):
    v=[];n,k=40,14
    for i in range(n):
        for j in range(k): a=2*math.pi*i/n;b=2*math.pi*j/k; v.append(((R+r*math.cos(b))*math.cos(a),(R+r*math.cos(b))*math.sin(a),r*math.sin(b)))
    o=mesh(name,v,[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n) for j in range(k)],mat,True); o.location=loc; return o
