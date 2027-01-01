from lib import *
import json,os
W=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'words.json')))
YZ=1.5
def s_window(t0=0):
    """A: tie the rope at the window, grab on, jump. Also the last shot, so the loop closes."""
    world(-14,30); house(0,facade=False); d=Char(); rope=Cable('rope',300,.026); wrap=Cable('rope',300,.026)
    A=(0.0,4.42); B=(22,3.5)
    wrap.set([(-.07+.125*math.cos(a),1.5+.125*math.sin(a),4.36+.013*a) for a in np.linspace(0,2*pi*3.2,160)])
    tail=Tube(14,mat('rope',(.5,.3,.1)),9); knot=ball((.07,1.37,4.42),(.06,.055,.065),mat('rope',(.5,.3,.1)))
    def up(t):
        L=t-55.28+0 if t>50 else t; loop=t>50
        if loop:              # finishes exactly on the pose of t=0
            T=57.145; k=ss(t,55.28,56.3); tie=(t-T); x=mix(-1.15,-.42,k); walk=(1-k)
        else: tie=t; x=-.42; walk=0
        ph=tie*7.5; pull=.5+.5*math.sin(ph)
        rope.set(span(A,B,None,.35+(.05*math.sin(tie*15)*(1-ss(t,1.8,2.4)) if not loop else .05*math.sin(tie*15))))
        tz=[(.07,1.37,4.40),(.12-.10*pull,1.30,4.33),(.10-.24*pull,1.24,4.25-.02*pull),(-.02-.16*pull,1.2,4.1)]; tp=np.array([np.array(tz[0])*(1-q)**3+3*q*(1-q)**2*np.array(tz[1])+3*q*q*(1-q)*np.array(tz[2])+q**3*np.array(tz[3]) for q in np.linspace(0,1,14)]); tail.set(tp,.022)
        g=0 if loop else ss(t,2.35,2.75); j=0 if loop else lin(t,2.98,3.9)
        if j<=0:
            hr=V((mix(.50-.20*pull,.62,g),-.17,mix(1.22-.05*pull,1.34,g))); hl=V((mix(.46+.06*pull,.56,g),.02,mix(1.30+.04*pull,1.38,g)))
            st=math.sin(walk*9)*.16*(walk>0.02); cr=.07*ss(t,2.72,2.98) if not loop else 0
            d.pose(hr=hr,hl=hl,lean=.13+cr,pz=.75-cr*1.2,hp=.16-.2*g,hy=.0,fr=(st-.02,-.085,max(0,st)*.3),fl=(-st+.04,.085,max(0,-st)*.3),eyes=-.3,brow=.3+g*.5,mouth=.0+.55*g)
            d.put(x+.06*ss(t,2.6,2.98)*(not loop),1.25,3.22 if x>-.6 else 3.22,-22)
        else:
            s=j*.92; gx=.25+2.2*s*s+.9*s; gz=sagz(gx,A,B,None,.35)-.03; d.hang(gx,YZ-.05,gz,yaw=-26,swing=.35*math.sin(s*3),kick=.9*math.sin(s*7),mouth=1,brow=1)
        k=ss(t,2.6,3.5) if not loop else 0; z=.06*math.sin(0)
        cam(.15+.9*k,4.02-.12*k,3.5+1.1*k,yaw=-9,pitch=5,ty=1.4)
    return up
def s_burn():
    """B: slide, smoke, fire, drop into the hedge."""
    world(-14,30,road=None); d=Char(); rope=Cable('rope',300,.026); A=(-6,4.9); B=(22,3.3); fl=[flames(None,7,1,i) for i in(0,1)]; E_=[empty() for _ in(0,1)]
    for e,f in zip(E_,fl):
        for o in f: o.parent=e
    sm=Puffs(26,puff_mat('smoke',(.55,.54,.53),.75)); school(20); hx=12.4
    hm=mat('hedge',(.10,.19,.05),.8,var=.45,scale=6); r=np.random.default_rng(3); n=12000; p=r.uniform(-1,1,(n,3)); ax=r.integers(0,3,n); p[np.arange(n),ax]=np.sign(p[np.arange(n),ax])*r.uniform(.9,1.04,n); p=p*np.array([1.25,.55,.5])+np.array([0,0,.5]); u=r.normal(size=(n,3));u/=np.linalg.norm(u,axis=1,keepdims=True); s_=np.cross(u,r.normal(size=(n,3)));s_/=np.linalg.norm(s_,axis=1,keepdims=True)
    hv=np.stack([p-u*.06,p+s_*.03,p+u*.06,p-s_*.03],1).reshape(-1,3); H=mesh('hedge',hv,[(i,i+1,i+2,i+3) for i in range(0,4*n,4)],hm,False); H.location=(hx,1.5,0); bx=box(-1.15,1.15,-.48,.48,.0,.94,mat('hin',(.04,.08,.02),.9),.1); bx.location=(hx,1.5,.47)
    lv=debris(40,hm,(.02,.05),4); tl=6.42
    def px(t): return -1+2.5*(t-3.3)+.42*(t-3.3)**2
    xl=px(tl); zl=sagz(xl,A,B,None,.35)
    def up(t):
        x=px(min(t,tl)); z=sagz(x,A,B,None,.35); rope.set(span(A,B,(x,.10*(1-ss(t,tl,tl+.15))),.35)); heat=ss(t,4.1,5.6); fire=ss(t,6.0,6.35)
        if t<tl: g=(x,YZ,z-.11); d.hang(*g,yaw=-30,swing=.16+.10*math.sin(t*5),kick=.5*math.sin(t*6)+fire*.7*math.sin(t*25),mouth=mix(.25,1,ss(t,5.0,5.9)),brow=mix(.3,1.3,heat),hp=-.35*ss(t,5,5.6),eyes=0)
        else:
            s=t-tl; gx=xl+3.2*s; gz=zl-.1-4.9*s*s; fl_=max(gz,1.05); land=gz<1.05
            sw=.2+s*.9; d.hang(min(gx,hx+.1),YZ,fl_ if not land else 1.15+.12*math.exp(-6*(s-.66))*math.sin(22*(s-.66)),yaw=-34,swing=sw if not land else .55,kick=1.2*math.sin(s*20)*(not land),mouth=1 if not land else .0,brow=1.2,hr=(.16,-.30,1.50),hl=(.10,.30,1.52))
            if land: d.hang(hx+.05,YZ,1.95,yaw=-38,swing=.18,hr=(.1,-.3,1.47),hl=(.1,.3,1.47),mouth=.0,brow=.6,eyes=-.4)
        bpy.context.view_layer.update()
        hw=[h.matrix_world.translation for h in d.hand]
        for e,f,h in zip(E_,fl,hw): e.location=h; flicker(f,t,fire*.95*(1-ss(t,7.05,7.2)*.5))
        P=[]
        for i in range(26):
            age=((t*1.6+i/26)%1); tb=t-age/1.6*1
            if tb>4.1:
                bx_=px(min(tb,tl)) if tb<tl else hw[0].x; bz=sagz(bx_,A,B,None,.35) if tb<tl else hw[0].z; P.append((bx_+.06*math.sin(i*9),YZ-.25,bz+.05+age*.55,.10+.32*age,(1-age)*min(1,age*7)*ss(tb,4.1,5.4)))
            else: P.append((0,0,0,0,0))
        burst(lv,t-(tl+.62),(hx,1.2,1.0),(2.2,1,3.2),spread=(.8,.3,.1))
        k=ss(t,tl-.1,tl+.7); c=x+.55*(1-k); cam(mix(c,hx-.3,k),mix(z-.75,1.55,k),mix(mix(4.2,2.7,ss(t,4.1,5.9)),4.3,k),yaw=-8,pitch=4,shake=.03*math.exp(-7*max(0,t-tl-.64))*(t>tl+.64),t=t)
        sm.set(P)
    return up
def s_trolley():
    """C: rope is swapped for steel, trolley clicks on."""
    world(-10,24,road=None); rope=Cable('rope',420,.030); st=Cable('steel',420,.026); tr=Trolley(); z=4.3; d=Char()
    clamp=empty(); rod((-.13,0,0),(.13,0,0),.050,mat('tred',(.62,.045,.03),.35),clamp); [rod((x-.012,0,0),(x+.012,0,0),.06,mat('steel2',(.5,.5,.5),.3,1),clamp) for x in(-.13,.13)]
    def up(t):
        k=mix(-1.3,1.5,ss(t,7.55,9.0)); st.set([(-4,z),(k,z)]); rope.set([(k,z),(max(k+.1,4),z)]); clamp.location=(k,YZ,z)
        q=lin(t,9.35,9.95); h=(1-q*q)*1.1; b=.05*math.exp(-9*max(0,t-9.95))*abs(math.sin(25*max(0,t-9.95))); ro=.0*t; tr.put(0+max(0,t-10.45)**2*.5,YZ,z+h+b+.026,swing=.15*math.sin(8*max(0,t-9.95))*math.exp(-2*max(0,t-9.95)),yaw=-22)
        for c in tr.root.children_recursive: c.hide_render=t<9.3
        g=tr.grip(); u=ss(t,9.95,10.35); d.hang(g.x,g.y,g.z-.75*(1-u),yaw=-22,mouth=.0,brow=.5,hp=-.2)
        cam(0.05,z-.02-.28*ss(t,9.5,10.5),mix(1.05,1.45,ss(t,9.2,10.6)),yaw=-14,pitch=3)
    return up
def s_glide():
    """D: wheels rolling in close-up, then pull out to the glide."""
    world(-10,34,road=None,seed=8); st=Cable('steel',700,.024); tr=Trolley(); d=Char(); A=(-6,5.0); B=(34,3.3); school(33)
    def up(t):
        s=t-10.84; x=-1+3.0*s+.5*s*s; z=sagz(x,A,B,None,.2); sl=(sagz(x+.1,A,B,None,.2)-z)/.1; st.set(span(A,B,None,.2)); tr.put(x,YZ,z+.024,slope=sl,swing=.10+.05*math.sin(t*4)); g=tr.grip(); k=ss(t,11.9,13.0)
        d.hang(*g,yaw=-28,swing=.16+.06*math.sin(t*4),kick=.35*math.sin(t*4),mouth=.7*k,brow=.6); cam(x+mix(.02,.35,k),z+mix(-.03,-1.05,k),mix(.95,4.4,k),yaw=mix(-16,-6,k),pitch=mix(2,4,k))
    return up
def bus(x,y,z=0):
    R=empty(loc=(x,y,z)); ye=mat('bus',(.80,.42,.02),.35,coat=.5); bk=mat('dark',(.03,.03,.035),.5); gl=mat('wind',(.10,.15,.18),.1,coat=.5); ch=mat('steel2',(.55,.56,.58),.3,1)
    box(-1.2,1.2,0,7,.45,2.95,ye,.16,R); box(-1.1,1.1,-.5,.3,.45,1.35,ye,.12,R); box(-1.02,1.02,-.03,.02,1.5,2.6,mat('cabin',(.16,.15,.15),.9),.03,R); box(-1.25,1.25,-.62,-.5,.35,.6,bk,.03,R); box(-.6,.6,-.54,-.48,.72,1.12,bk,.02,R)
    for i in range(5): box(-.55,.55,-.56,-.52,.75+.075*i,.785+.075*i,ch,.005,R)
    for q in(-1,1): ball((q*.85,-.5,.93),(.15,.05,.15),mat('head',(1,.93,.75),.2,emit=1.5),R); box(q*.9-.17,q*.9+.17,-.25,.5,0,.8,bk,.08,R); box(q*1.32-.05,q*1.32+.05,-.3,-.2,1.75,2.2,bk,.02,R); rod((q*1.15,-.05,2.2),(q*1.32,-.25,2.1),.02,bk,R); ball((q*.7,-.03,2.8),(.09,.03,.07),mat('amber',(1,.25,.02),.3,emit=1.5),R)
    box(-.55,.55,-.04,0,2.68,2.92,bk,.01,R); return R
def s_sag():
    """E: the cable dips and Dave stalls over the road."""
    world(-14,34,road=(7,12)); st=Cable('steel',500,.026); tr=Trolley(); d=Char(); A=(-4,4.9); B=(22,4.75); house(-4,facade=True); school(22); xe=9.25
    b=bus(9.6,16); dr=Char('driver',top=(.16,.20,.34),hair=(.25,.25,.25),style=1,pack=False,skin=(.55,.30,.19)); dr.root.parent=b; ar=arrow(mat('arrow',(.95,.12,.04),.4,emit=.5),None,.9,.09)
    dr.pose(hr=(.30,-.15,.95),hl=(.30,.15,.95),brow=1.3,mouth=.5)
    def up(t):
        s=t-14.05
        if t<18.2: u=lin(t,14.05,18.2); x=mix(-1.0,xe,1-(1-u)**1.8)
        else: q=t-18.2; x=xe-.35*math.sin(q*3.2)*math.exp(-1.2*q)
        dip=1.35*ss(t,14.1,16.4); k=(x+4)/26; z0=sagz(x,A,B,(x,dip*4*k*(1-k)),.1); st.set(span(A,B,(x,dip*4*k*(1-k)),.1)); sw=-.5*math.sin(3.2*max(0,t-17.9))*math.exp(-.9*max(0,t-17.9))+.12*(t<18)
        tr.put(x,YZ,z0+.026,swing=sw); stare=ss(t,19.55,19.9); d.hang(*tr.grip(),yaw=mix(-28,-40,stare),swing=sw,kick=.4*math.sin(t*5)*(1-stare),mouth=.6*(1-ss(t,17.2,18.0)),brow=mix(.5,1.4,stare),hy=-.55*stare,hp=.1*stare,eyes=-.3*stare)
        by=mix(30,3.9,1-(1-lin(t,17.3,19.5))**2.2); b.location=(9.75,by,0); dr.root.matrix_local=M.Translation((.62,-.12,.70))@M.Rotation(-pi/2-.35*stare,4,'Z')@M.Scale(1.0,4)
        a=ss(t,14.9,15.3)*(1-ss(t,16.9,17.2)); ar.hide_render=a<.03; ar.scale=(max(a,.01),)*3; ar.rotation_euler=(0,pi/2,0); ar.location=(x+.75,1.2,z0-.25-.08*math.sin(t*9))
        k=ss(t,14.3,16.2); m=ss(t,17.3,19.2); cam(mix(mix(x+.6,x+.5,k),9.45,m),mix(mix(3.6,3.0,k),1.75,m),mix(mix(5,6.4,k),4.9,m),yaw=-4,pitch=mix(3,4,m))
    return up
def s_rip():
    """F: a tight cable tears the wall off and Dad is in the bath."""
    world(-14,26,road=None,seed=5); R=house(0,facade=True,bath=True); st=Cable('steel',500,.030); tc,ty=house.tub; dad=Char('dad',top=(.80,.46,.32),skin=(.80,.46,.32),hair=(.10,.05,.03),style=-1,pack=False,sc=1.12); cap=ball((-.01,0,.055),(.168,.150,.135),mat('cap',(.85,.35,.45),.5),dad.head)
    plate=box(-.02,.06,1.22,1.78,4.18,4.72,mat('steel2',(.5,.5,.5),.3,1),.02); plate.parent=R; plate.location-=V((0,1.5,4.3)); B=(24,4.1)
    db=debris(46,mat('wood',(.33,.17,.075),.6),(.03,.16),1); ds=Puffs(22,puff_mat('dust',(.62,.56,.50),.7)); am=mat('arrow',(.95,.12,.04),.4,emit=.5); ar=[arrow(am,None,.8,.085) for _ in(0,1)]
    br=rod((0,0,-.18),(0,0,.16),.014,mat('wood',(.3,.2,.1))); brb=ball((0,0,.2),(.035,.05,.07),mat('foam',(.92,.94,.97),.6)); brb.parent=br; duck=empty(loc=(tc+.62,1.35,3.83)); dy=mat('duck',(.95,.62,.03),.3,coat=.5); ball((0,0,0),(.09,.065,.06),dy,duck); ball((.055,0,.08),.045,dy,duck); ball((.10,0,.075),(.025,.018,.01),mat('beak',(.9,.2,.02),.4),duck)
    tR=26.05
    for o in [x.o for x in dad.leg]+[c for f in dad.foot for c in f.children]: o.hide_render=True
    def up(t):
        tight=ss(t,21.3,22.7); tr_=ss(t,23.4,25.9); q=max(0,t-tR); sh=.022*tr_*(q==0)
        R.location=(sh*math.sin(t*80)+.05*tr_*(q==0)+6.5*q*q+2.2*q,1.5,4.3-1.1*q*q); R.rotation_euler=(0,.55*q+.004*tr_*math.sin(t*67),-.25*min(q,.8))
        P=R.matrix_basis if False else M.Translation(R.location)@R.rotation_euler.to_matrix().to_4x4()@V((.06,0,.15))
        st.set([(x,z+.02*tr_*math.sin(x*3+t*90)*(q==0)) for x,z in span((P.x,P.z),B,None,mix(1.3,.03,tight)+.6*min(q,1))],y=YZ)
        sur=ss(t,26.3,26.6); wv=ss(t,26.95,27.2); dad.pose(hr=V((.24,-.20,1.16))*(1-wv)+V((.16,-.42,1.48+.0))*wv+V((0,.07*math.sin(t*16)*wv,.05*math.sin(t*13)*(1-sur))),hl=(.28,.14,1.0),brow=.2+1.2*sur,mouth=.8*sur*(1-wv)+.3*wv,hy=-.5*sur,lids=0,pz=.76); dad.put(tc-.45,ty,2.98,-32)
        bpy.context.view_layer.update(); h=dad.hand[0].matrix_world; br.location=h@V((.03,0,.06)); br.rotation_euler=(.3,.5,0)
        a=ss(t,23.5,23.8)*(1-ss(t,25.9,26.05)); 
        for i,o in enumerate(ar): o.hide_render=a<.03; o.scale=(max(.01,a*(1+.12*math.sin(t*14))),)*3; o.location=(.55+1.25*i+.1*math.sin(t*14),1.25,4.85); 
        burst(db,q,(0,1.2,4.3),(3.2,1.5,3.2),bias=(2.6,-.6,0),spread=(.3,.4,1.2)); ds.set([(-.2+1.9*min(q,1.2)*math.cos(i*2.1)*(.5+i%3*.3)-.8,.35,3.3+i%7*.35+q*.3,.3+.9*min(q,1)+.03*(i%5),.9*ss(q,0,.1)*(1-ss(q,.25,1.0))) for i in range(22)] if q else [])
        k=ss(t,22.8,25.6); m=ss(t,26.05,26.9); cam(mix(mix(1.6,.5,k),-4.55,m),mix(mix(4.1,4.35,k),4.2,m),mix(mix(5.9,4.7,k),4.6,m),yaw=mix(12,2,m),pitch=4,shake=.02*tr_*(q==0)+.07*math.exp(-5*q)*(q>0),t=t)
    return up
TX=2.5
def s_tower():
    """G: the tower goes up, then the back-stay and its buried concrete block."""
    world(-14,26,road=None,seed=6,hole=(-5.2,-3.0)); house(-7.5,facade=True); T=tower(TX,4.2); st=Cable('steel',500,.030); sy=Cable('steel',360,.030); top=(TX-.15,6.4); bl=V((-4.1,0,-2.75)); cm=mat('conc',(.42,.415,.40),.9,var=.16,scale=4,bump=.4,bscale=25)
    dk=soil_mat('soil2',(.20,.125,.075)); n=40; r=random.Random(3); L=[(-5.15+.08*math.sin(i*1.7),-.0-3.65*i/18) for i in range(19)]; Rr=[(-3.05+.08*math.sin(i*2.1+1),-3.65+3.65*i/18) for i in range(19)]
    pit=mesh('pit',[(x,-.012,z) for x,z in L+Rr],[tuple(range(38))],dk,False); cov=[]
    B=box(-.86,.86,-.16,.3,-.62,.62,cm,.05); ring=Tube(24,mat('steel2',(.5,.5,.5),.3,1),10); ring.set([(bl.x+.18+.11*math.cos(a),-.1,bl.z+.68+.13*math.sin(a)) for a in np.linspace(0,2*pi,24)],.025); pour=Tube(14,cm,14); am=mat('arrow',(.95,.12,.04),.4,emit=.5); gm=mat('arrowg',(.95,.62,.04),.4,emit=.5); a1=arrow(am,None,1.0,.10); a2=[arrow(gm,None,.62,.075) for _ in range(3)]; d=Char()
    clods=debris(40,dk,(.03,.10),8)
    def up(t):
        k=back(t,27.95,28.95); T.location.z=-7.2*(1-k) if k<1 else 0; T.location.z=min(.12,T.location.z); tz=T.location.z
        for c in T.children_recursive: c.hide_render=t<27.95
        burst(clods,t-28.0,(TX,.6,.05),(1.6,.8,3.0),spread=(.8,.4,.05)); g=ss(t,29.0,29.5); st.show(g>.02); st.set(span((top[0],top[1]),(mix(top[0]+.3,24,g),mix(top[1],4.6,g)),None,.2*g))
        d.pose(hr=(.25,-.2,1.35) if t<31.2 else (.03,-.24,.66),hl=(.03,.24,.66),brow=.6,hy=-.3,mouth=.4*(t<30)); d.put(TX+.35,1.35,4.25+min(0,tz),-35)
        q=ss(t,30.1,32.2); e=(mix(top[0],bl.x+.18,q),mix(top[1],bl.z+.8,q)); sy.show(t>30.05); m=np.linspace(0,1,40); u0=6.4/(6.4-bl.z-.8); sy.set([(mix(top[0],e[0],u),mix(1.5,-.2,min(1,u*q/u0)),mix(top[1],e[1],u)) for u in m])
        f=ss(t,32.45,33.9); B.location=(bl.x,0,bl.z-.62*(1-f)); B.scale.z=max(.01,f); B.hide_render=f<.02; ring.o.hide_render=t<32.0; pz=ss(t,32.35,32.75); pour.o.hide_render=not 32.35<t<33.85
        zt=.4; zb=mix(zt-.1,bl.z-.62+1.24*f,pz); w=.11*(1-ss(t,33.6,33.85)); pour.set([(bl.x-.42+.02*math.sin(i+t*20),-.12,mix(zt,zb,i/13)) for i in range(14)],[w*(1+.12*math.sin(i*1.7+t*30)) for i in range(14)])
        a=ss(t,34.05,34.3); pu=.08*math.sin(t*10); a1.hide_render=a<.02; a1.scale=(max(.01,a),)*3; dr=V((top[0]-bl.x,0,top[1]-bl.z)).normalized(); a1.rotation_euler=(0,-math.atan2(dr.z,dr.x),0); a1.location=V((bl.x+.95,-.22,bl.z+1.25))+dr*pu
        for i,o in enumerate(a2): o.hide_render=a<.02; o.scale=(max(.01,a),)*3; o.rotation_euler=(0,pi/2,0); o.location=(bl.x-.55+.55*i,-.25,bl.z-.68-.5*pu)
        c=ss(t,30.2,32.3); z=ss(t,33.6,35.0); cam(mix(TX-.2,bl.x+.35,c),mix(3.6,-1.55,c),mix(7.2,5.0,c)-.5*z,yaw=mix(-5,3,c),pitch=mix(2,3,c),ty=mix(1.5,0,c),shake=.04*math.exp(-4*max(0,t-28.5))*(t>28.5),t=t)
    return up
def s_taller():
    """H: the tower keeps growing; Dave launches far too fast."""
    world(-14,40,road=None,seed=7); T=tower(TX,12.5); st=Cable('steel',500,.030); d=Char(); tr=Trolley(); sy=Cable('steel',360,.03); B=(33,4.0); school(33)
    def up(t):
        h=mix(4.2,12.5,ss(t,35.4,37.2)); T.location.z=h-12.5; A=(TX-.15,h+2.2); s=max(0,t-38.15); x=TX+.75+3.2*s+7*s*s; z=sagz(x,A,B,None,.25); sl=(sagz(x+.1,A,B,None,.25)-z)/.1; st.set(span(A,B,None,.25)); sy.set([(A[0],1.5,A[1]),(-6.5,0,0)]); tr.put(x,YZ,z+.03,slope=sl,swing=-.55*ss(s,0,.6)*(s>0),dist=x)
        u=ss(t,37.2,37.7); g=tr.grip()
        if u<1 or s<=0: d.pose(hr=(.30,-.13,1.0+.5*u),hl=(.30,.13,1.0+.5*u),hp=.35,hy=-.2,brow=1.2,mouth=.3,lean=.05); d.put(TX+.42,1.45,h+.05,-28); 
        else: d.hang(*g,yaw=-28,swing=-.55*ss(s,0,.6),kick=.8*math.sin(t*19),mouth=1,brow=1.4)
        f=ss(t,37.0,37.9); m=ss(s,.15,.75) if s>0 else 0; cam(mix(TX+.5,x+.9,max(m,.0)),mix(mix(3.5,h-1.4,ss(t,35.3,37.2)),z-.9,m),mix(mix(7.4,5.2,f),6.2,m),yaw=mix(-6,10,f),pitch=mix(-6,16,f)*(1-.5*m),shake=.03*m,t=t)
    return up
def s_smash():
    """I: a Dave-shaped hole in the school wall."""
    world(-6,44,road=None,seed=9); X=22; school(X); st=Cable('steel',500,.030); d=Char(); tr=Trolley(); A=(2,12); B=(X,4.35); Th=40.42
    c=bpy.data.materials; hm=mat('hole',(.012,.009,.008),1); rim=mat('rim',(.30,.10,.065),.9,var=.4,bump=1,bscale=10); hx=X-.035; hy,hz=1.95,2.45
    H=empty(loc=(hx,hy,hz)); 
    def blob(parts,mm,off,g):
        for a,b,ra,rb in parts: Tube(8,mm,14,H).set([(off,mix(a[0],b[0],q),mix(a[1],b[1],q)) for q in np.linspace(0,1,8)],[(.02,mix(ra,rb,q)+g) for q in np.linspace(0,1,8)],up=(1,0,0))
        for (y,z,r_) in((0,.72,.20),(0,.18,.17),(-.47,.86,.08),(.47,.86,.08),(-.32,-.82,.10),(.32,-.82,.10),(.36,.43,.088),(-.36,.43,.088),(.2,-.4,.105),(-.2,-.4,.105),(0,-.1,.19),(.1,.38,.12),(-.1,.38,.12)): ball((off,y,z),(.02,r_+g,r_+g),mm,H,20)
    parts=[((0,.8),(0,.3),.11,.19),((0,.45),(0,-.1),.21,.19),((.1,.38),(.36,.43),.08,.08),((-.1,.38),(-.36,.43),.08,.08),((.36,.43),(.47,.86),.08,.07),((-.36,.43),(-.47,.86),.08,.07),((.08,-.05),(.2,-.4),.11,.09),((-.08,-.05),(-.2,-.4),.11,.09),((.2,-.4),(.32,-.82),.09,.08),((-.2,-.4),(-.32,-.82),.09,.08)]
    blob(parts,rim,0,.045); blob(parts,hm,-.03,0); cr=mat('crack',(.05,.02,.015),1); r=random.Random(4)
    for i in range(11):
        a=2*pi*i/11+.2; p=[(0-.01,math.cos(a)*.55,math.sin(a)*.95)]; 
        for j in range(5): a2=a+r.uniform(-.7,.7); p.append((-.01,p[-1][1]+math.cos(a2)*.17,p[-1][2]+math.sin(a2)*.17))
        Tube(6,cr,6,H).set(p,[(.01,w) for w in(.03,.022,.017,.012,.008,.002)],up=(1,0,0))
    db=debris(60,tex_mat('brick','brick',(.34,.085,.055),(.42,.13,.08),(.5,.43,.36),3),(.04,.13),2); ds=Puffs(24,puff_mat('dust',(.62,.56,.50),.75)); sp=mat('speed',(.95,.95,.98),.5,emit=.8); ln=[rod((-1.3,0,0),(0,0,0),.008,sp) for _ in range(10)]
    def up(t):
        q=max(0,t-Th); u=lin(t,39.03,Th); x=mix(3.5,X-.15,u**1.25); z=sagz(x,A,(X,4.35),None,.2); st.set(span(A,B,None,.2),y=hy); hid=q>0
        tr.put(min(x,X-.5),hy,sagz(min(x,X-.5),A,B,None,.2)+.03,slope=-.38,swing=-.6*(q==0)+.9*math.sin(9*q)*math.exp(-2*q)*(q>0))
        if not hid: d.hang(*tr.grip(),yaw=-20,swing=-.6,kick=.9*math.sin(t*25),mouth=1,brow=1.5)
        for c_ in d.root.children_recursive: c_.hide_render=hid or (c_.hide_render if c_ in(d.mouth,d.smile) else False)
        for c_ in H.children: c_.hide_render=not hid
        for i,o in enumerate(ln): o.hide_render=hid or u<.1; o.location=(x-.7-.25*(i%4)-.3*math.sin(i*7+t*40),hy-.5+.2*(i%5),z-.3-.19*i); o.rotation_euler=(0,.38,0)
        burst(db,q,(X-.2,hy,hz),(1.6,2.4,2.6),bias=(-3.0,-.8,1),spread=(.1,.45,.8)); ds.set([(X-.5-1.5*q*(.4+i%3*.3),hy+math.cos(i*2.4)*(.3+1.2*q)-.5,hz+math.sin(i*1.9)*(.6+.7*q),.35+.9*min(q,1),.85*ss(q,0,.06)*(1-ss(q,.15,.85))) for i in range(24)] if q else [])
        k=ss(t,39.9,Th+.12); cam(mix(x+.8,X-.1,k),mix(z-.9,hz+.05,k),mix(6,4.9,k)-.9*ss(q,.2,1.1),yaw=mix(18,52,k),pitch=mix(6,3,k),ty=mix(1.8,hy,k),shake=.10*math.exp(-6*q)*(q>0)+.02*(q==0),t=t)
    return up
def spring_pts(x0,x1,z,n,turns,r=.085): return [(mix(x0,x1,i/(n-1)),YZ+r*math.cos(2*pi*turns*i/(n-1)),z(mix(x0,x1,i/(n-1)))+r*math.sin(2*pi*turns*i/(n-1))) for i in range(n)]
BX=18.0
class Brake:
    def __init__(s):
        s.sp=Tube(420,mat('spring',(.95,.55,.03),.3,.3,coat=.5),9); s.b=empty(); box(-.10,.10,-.13,.13,-.14,.14,mat('bblock',(.06,.20,.42),.45,coat=.3),.025,s.b); box(-.135,-.10,-.11,.11,-.12,.12,mat('rubber',(.03,.03,.03),.8),.015,s.b); s.e=empty(); box(0,.1,-.15,.15,-.16,.16,mat('steel2',(.5,.5,.5),.3,1),.02,s.e)
    def set(s,x0,x1,z): s.sp.set(spring_pts(x0+.1,x1,z,420,22),.0135); s.b.location=(x0,YZ,z(x0)); s.e.location=(x1,YZ,z(x1))
def s_gentle():
    """J: a gentle slope, and the brake slides into place."""
    world(-14,40,road=None,seed=10); T=tower(TX,9.1); school(22,plat=2.72); st=Cable('steel',700,.030); A=(TX-.15,6.8); B=(21.9,4.85); Z=lambda x:sagz(x,A,B,None,.15); br=Brake(); d=Char(); tr=Trolley(); am=mat('arrowg',(.95,.62,.04),.4,emit=.5); ar=arrow(am,None,1.6,.13)
    def up(t):
        steep=1-ss(t,41.55,42.35); A2=(A[0],A[1]+4.5*steep); T.location.z=4.5*(steep-1); z=lambda x:sagz(x,A2,B,None,.15); st.set(span(A2,B,None,.15)); k=ss(t,42.85,43.7); f=back(t,43.0,43.75); br.set(mix(13.2,BX,min(1,f)) if f<1 else BX-.06*(f-1),mix(15.2,20.6,min(1,f)),z); 
        d.pose(brow=.6,hr=(.3,-.15,1.45),hl=(.3,.15,1.45)); d.put(TX+.2,1.45,4.65+4.5*steep,-28); tr.put(TX+.6,YZ,z(TX+.6)+.03,slope=-.08)
        a=ss(t,42.1,42.4)*(1-ss(t,42.8,43)); ar.hide_render=a<.03; ar.scale=(max(.01,a),)*3; ar.location=(4.6,1.2,z(5)+.45); ar.rotation_euler=(0,.11,0); cam(mix(TX+2.3,18.6,k),mix(4.9+2.6*steep,4.3,k),mix(7.6,5.2,k),yaw=mix(0,-5,k),pitch=3)
    return up
def s_brake():
    """K: the trolley meets the block and the spring eases Dave to a stop on the deck."""
    world(-6,40,road=None,seed=10); school(22,plat=2.72); st=Cable('steel',800,.028); A=(TX-.15,6.8); B=(21.9,4.85); Z=lambda x:sagz(x,A,B,None,.15); br=Brake(); tr=Trolley(); d=Char(); th=44.82; x1=BX-.30; cmp=1.35; sk=Puffs(8,puff_mat('dust',(.62,.56,.5),.5))
    def up(t):
        q=max(0,t-th); v=4.2
        if q==0: x=x1-v*(th-t); push=0
        else: x=x1+cmp*(1-math.exp(-v*.55*q))*1.0-.0; x=min(x,x1+cmp); push=x-x1
        st.set(span(A,B,None,.15)); br.set(BX+push,20.6,Z); sw=.06*(q==0)+(-.62*math.sin(3.6*q)*math.exp(-1.15*q) if q else 0); sl=-.1; tr.put(x,YZ,Z(x)+.028,slope=sl,swing=sw); k=ss(t,46.6,48.0); toe=ss(t,47.6,48.4)
        d.hang(*tr.grip(),yaw=-28,swing=sw,kick=.35*math.sin(t*5)*(1-k),mouth=.8*(q<.6)+.0,brow=.9-.5*toe,hp=.25*toe); z=Z(x)
        cam(mix(min(x+mix(.5,1.05,ss(t,44.1,44.8)),BX+.75),x+.1,k),mix(Z(BX)-.15,Z(BX)-1.0,k),mix(mix(2.9,2.25,ss(t,44.1,45)),4.4,k),yaw=-9,pitch=4,shake=.02*math.exp(-7*q)*(q>0),t=t)
    return up
def helmet(c):
    H=empty(c.head); m=mat('helm',(.80,.05,.04),.25,coat=.7); n=36;k=12; pr=[(math.sin(a),math.cos(a)) for a in np.linspace(.02,pi/2+.12,k)]
    mesh('helm',[(r*math.cos(2*pi*j/n)*.198-.006,r*math.sin(2*pi*j/n)*.172,z*.175+.060) for r,z in pr for j in range(n)],[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(k-1) for j in range(n)],m,True,H).modifiers.new('s','SOLIDIFY').thickness=.014
    for y in(-.06,0,.06): Tube(12,mat('white',(.85,.84,.8),.45),8,H).set([(.200*math.cos(a)-.006,y*math.sin(a)+y*.3,.179*math.sin(a)+.062) for a in np.linspace(.35,pi-.3,12)],[(.010,.006)]*12)
    for q in(-1,1): Tube(6,mat('dark',(.03,.03,.035),.5),6,H).set([(.0,q*.158,.03),(.01,q*.150,-.04),(.03,q*.125,-.10),(.045,q*.08,-.145),(.05,q*.03,-.160),(.05,0,-.162)],.006)
    for o in c.tuft: o.hide_render=True      # the quiff would poke through the shell
    return H
def harness(c):
    m=mat('harn',(.05,.20,.55),.6); R=c.root; out=[]
    for q in(-1,1): out.append(Tube(20,m,8,R).set([(.0+.104*math.cos(a)*1.02,q*.075+.107*math.sin(a),.66) for a in np.linspace(0,2*pi,20)],[(.020,.008)]*20,up=(0,0,1)).o)
    out.append(Tube(28,m,8,R).set([(.118*math.cos(a),.148*math.sin(a),.775) for a in np.linspace(0,2*pi,28)],[(.024,.009)]*28,up=(0,0,1)).o); out.append(box(.112,.135,-.03,.03,.755,.795,mat('steel2',(.5,.5,.5),.3,1),.006,R)); return out
def s_helmet():
    """L: harness snaps on, helmet drops on."""
    world(-14,26,road=None,seed=6); tower(TX,4.2); d=Char(); hn=harness(d); he=helmet(d); st=Cable('steel',300,.03); A=(TX-.15,6.4); st.set(span(A,(24,4.6),None,.15)); tr=Trolley()
    def up(t):
        a=back(t,49.75,50.1); b=lin(t,50.3,50.62); q=max(0,t-50.62); sq=.05*math.exp(-9*q)*math.cos(20*q)*(q>0)
        for o in hn: o.hide_render=t<49.75; o.scale=(mix(1.7,1,a),mix(1.7,1,a),1)
        he.location=(0,0,(1-b*b)*.9)
        for o in d.tuft: o.hide_render=b>.96
        he.scale=(1,1,1); u=ss(t,50.85,51.15); d.pose(pz=.755-sq,brow=.9-.5*ss(t,50.6,50.8),hy=-.15,hp=-.28*(1-b)+.05,mouth=.6*u,hr=V((.10,-.26,.72))*(1-u)+V((.27,-.22,1.18))*u,eyes=-.2,lids=0); d.put(TX+.25,1.4,4.25,-42); tr.put(TX+.9,YZ,sagz(TX+.9,A,(24,4.6),None,.15)+.03,slope=-.08)
        cam(TX+.28,mix(5.15,5.38,ss(t,50,50.6)),mix(2.1,1.5,ss(t,50,50.6)),yaw=-10,pitch=3)
    return up
KC=[((.62,.16,.05),(.07,.09,.17),(.02,.012,.01),(.36,.18,.11),1),((.50,.07,.22),(.10,.13,.25),(.30,.12,.03),(.82,.50,.36),2),((.70,.48,.05),(.16,.10,.07),(.015,.01,.01),(.62,.36,.22),1),((.16,.30,.58),(.20,.17,.13),(.42,.24,.07),(.84,.52,.40),1)]
def kids(): return [Char('kid%d'%i,top=a,pants=b,hair=c,skin=s,style=k,pack=False,shoe=(.75,.74,.7),sc=.93+.03*(i%3)) for i,(a,b,c,s,k) in enumerate(KC)]
def s_arrive():
    """M: a perfect landing and a crowd."""
    world(-6,40,road=None,seed=10); school(22,plat=2.72); st=Cable('steel',800,.028); A=(TX-.15,6.8); B=(21.9,4.85); Z=lambda x:sagz(x,A,B,None,.15); br=Brake(); tr=Trolley(); d=Char(); harness(d); helmet(d); K=kids(); P=[(20.5,2.35,2.72,-140),(21.3,2.1,2.72,-150),(16.9,.9,0,-50),(17.75,.75,0,-65)]
    cf=[(ball((0,0,0),(.045,.008,.03),mat('cf%d'%(i%5),[(.85,.08,.06),(.95,.60,.03),(.05,.35,.75),(.1,.55,.2),(.8,.2,.55)][i%5],.5),None,6),random.Random(i)) for i in range(60)]; cf=[(o,[r.uniform(-1,1) for _ in range(6)]) for o,r in cf]
    def up(t):
        u=lin(t,51.3,52.25); x=mix(14.2,19.05,1-(1-u)**2.2); q=max(0,t-52.0); st.set(span(A,B,None,.15)); br.set(max(BX,x+.3),20.6,Z); sw=.05*(1-u)-.45*math.sin(4.5*q)*math.exp(-2.6*q); tr.put(x,YZ,Z(x)+.028,slope=-.1,swing=sw); c=ss(t,52.25,52.6)
        d.hang(*tr.grip(),yaw=mix(-28,-45,c),swing=sw,kick=.4*math.sin(t*6)*(1-c),mouth=.8,brow=.7)
        for i,(k,(a,b,z,y)) in enumerate(zip(K,P)): j=abs(math.sin(t*7+i*1.3)); w=.05*math.sin(t*15+i); k.pose(hr=(.10+w,-.27,1.58),hl=(.10-w,.27,1.58),mouth=.9,brow=.9,pz=.75,hp=-.15 if z else -.45); k.put(a,b,z+.17*j,y)
        for o,r in cf: s=t-52.15-.2*abs(r[5]); o.hide_render=s<0; o.location=(19.2+r[0]*.4+r[3]*2.2*s,1.0+r[1]*.4,4.3+(3.0+1.5*r[4])*s*.9-2.6*s*s); o.rotation_euler=(r[0]*9*s,r[1]*9*s,r[2]*9*s)
        cam(mix(x+.6,19.5,ss(t,51.4,52.3)),3.05,mix(5.6,4.7,ss(t,51.6,53.2)),yaw=-7,pitch=3)
    return up
def s_want():
    """N: everyone wants one."""
    world(-6,40,road=None,seed=10); school(22); K=kids(); d=Char(); harness(d); helmet(d); P=[(16.55,2.5,-52),(17.25,2.9,-72),(18.55,2.9,-108),(19.25,2.45,-128)]
    def up(t):
        for i,(k,(a,b,y)) in enumerate(zip(K,P)): j=abs(math.sin(t*6.5+i*1.1)); w=.06*math.sin(t*14+i*2); sd=i%2; u=(.10+w,(-1)*.25,1.60); v=(.14,.22,1.05); k.pose(hr=u if sd==0 else (.14,-.22,1.05),hl=(.10+w,.25,1.6) if sd else v,mouth=.45+.45*abs(math.sin(t*9+i*2)),brow=.9,hp=-.05); k.put(a,b,.13*j,y)
        g=ss(t,54.45,54.8); d.pose(hr=V((.1,-.26,.72))*(1-g)+V((.26,-.24,1.20))*g,brow=.5+.5*g,mouth=.0,hy=.35*math.sin((t-53.3)*3.2)*(1-g),eyes=.5*math.sin((t-53.3)*3.2)*(1-g)); d.put(17.9,1.5,0,-90); cam(17.9,1.02,mix(3.9,3.1,ss(t,53.3,55.2)),yaw=0,pitch=3,ty=1.8)
    return up
CUTS=[('A',0,s_window),('B',3.45,s_burn),('C',7.314,s_trolley),('D',10.844,s_glide),('E',14.049,s_sag),('F',21.003,s_rip),('G',27.899,s_tower),('H',35.202,s_taller),('I',39.033,s_smash),('J',41.483,s_gentle),('K',44.13,s_brake),('L',49.552,s_helmet),('M',51.25,s_arrive),('N',53.255,s_want),('O',55.287,s_window),('end',W['dur'],None)]
