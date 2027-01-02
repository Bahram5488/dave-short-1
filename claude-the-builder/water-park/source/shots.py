import json
from world import *
TL=json.load(open('tl.json')); LN=TL['lines']; WD=TL['words']; TOT=TL['total']
_i=[0]
for l in LN: _i.append(_i[-1]+len(l[2].split()))
def W(line,word,n=0):
    "start time of word in line (1-based line)"
    c=[x for x in WD[_i[line-1]:_i[line]] if x[0].lower().strip('.,!?')==word]; return c[n][1]
def E_(line): return LN[line-1][1]
def S_(line): return LN[line-1][0]
def ease(x): x=clamp(x); return x*x*(3-2*x)
w=None
def setworld(x): 
    global w; w=x
def hosepath(t,end):
    w.hose.o.hide_render=False; w.noz.o.hide_render=False
    w.hose.set(catmull([(-9.9,1.1,0.1),(-9.7,1.2,3),(-9.2,1.7,5.2),(-7.9,2.1,6.3),(-7.1,2.5,7.0),tuple(np.array(end)+V(-.5,-.1,.10)),tuple(end)],40),.055)
    w.noz.set([np.array(end)-V(.05,0,0),np.array(end)+V(.16,.02,-.03)],[.075,.055])
def dropstream(t,src,dirn,N=40,g=9.8,sp=2.4,life=.45,r=.05,add=None):
    rs=np.random.RandomState(1); a=((np.arange(N)/N+t/life)%1)*life; j=rs.normal(0,.06,(N,3)); d=np.array(dirn,float)
    x=np.array(src)+a[:,None]*(d*sp+j*3)+np.c_[0*a,0*a,-.5*g*a*a]; return x,np.full(N,r)*rs.uniform(.6,1.3,N)
NBX=8.6
def neighbor(t,mode='laugh',x=NBX,y=.2,yaw=math.pi+.35):
    w.nb.show(True); b=abs(math.sin(t*11))*.05
    if mode=='laugh': w.nb.pose('laugh',off=dict(chest=(-.02*math.sin(t*22),0,0),head=(-.03*math.sin(t*22),0,.02*math.sin(t*22)))); w.nb.face(.9+.1*math.sin(t*22),.55,.2); w.nb.stand(x,y,yaw,b,1.22)
    elif mode=='hips': w.nb.pose('hips'); w.nb.face(-1,1,-.6); w.nb.stand(x,y,yaw,0,1.22)
# ---------- shots: f(t,T,g)
def s1(t,T,g):
    w.state('sheet',water=False); un=ease(t/.75)*SHEET.L; w.sheet.set(0,un); k=w.kidc; neighbor(g,'hips')
    for o in w.sposts: o.hide_render=bool(un<SHEET.L*.75)
    jt=max(0,W(1,'jump')-.35-0)
    if t<.75:  # holding the roll at top
        k.pose('drop'); k.stand(-6.75,2.9,0,6.55); k.face(0)
    elif t<jt: 
        b=ease((t-.75)/max(.1,jt-.75)); k.pose('stand','cheer',b); k.stand(-6.75,2.9,-.25,6.55+.04*abs(math.sin(t*9))); k.face(0,1.1)
    else:
        a=t-jt; q=clamp(a/.42); p,T_,S,U=SHEET.at(.9)
        if q<1: pos=lerp(V(-6.75,2.9,7.3),p+U*.22,q)+V(0,0,1.3*4*q*(1-q)*.6); k.pose('cheer','sit',ease(q)); k.place(pos,lerp(V(1,-.2,0),T_,q)); k.face(1,1.25)
        else: w.slider(k,.9+1.2*(a-.42)*2.2,SHEET,t=g); k.face(1,1.25)
    z=ease((t-.1)/.9); z2=ease((t-1.1)/1.2); w.camera(lerp(lerp(V(-3.6,-3.8,8.3),V(2.0,-12.5,7.6),z),V(.6,-7.5,7.6),z2),lerp(lerp(V(-6.0,2.8,7.15),V(-3.3,2.4,4.6),z),V(-4.6,2.8,5.7),z2),46)
def slide_u(t,t0,stop):  # dry slide decel to stop
    x=clamp((t-t0)/(stop-t0)); return 2.0+2.9*(1-(1-x)**2.2)
def s2(t,T,g):  # dry, grabs
    w.state('sheet',water=False); w.sheet.set(0,SHEET.L); st=W(2,'halfway')-S_(2)+.15; u=slide_u(t,0,st); k=w.kidc; jit=.03*math.sin(t*60)*(t<st)
    w.slider(k,u+jit,SHEET,'sit',g); k.pose('sit','burn',ss(st-.3,st+.05,t),off=dict(chest=(.10*math.exp(-max(0,t-st)*6)*(t>st),0,0))); k.face(1 if t<st else .0 if t<st+.2 else -1,1.25,.5)
    p=SHEET.at(u)[0]; c=p; w.camera(c+V(3.1,-5.6,1.2),c+V(.25,0,.40),36,.012*(t<st),t)
    n=18; rs=np.random.RandomState(2); a=(np.arange(n)/n+t*1.6)%1; q=p+V(.25,0,.08)+np.c_[rs.uniform(-.25,.35,n)-.3*a,rs.uniform(-.3,.3,n),a*.9]; w.smoke.set(q,(.03+.10*a)*(1-a)**.5*ss(.1,.8,t))
def fire(c,t,amt,T_,S,U,wd=.5):
    n=26; rs=np.random.RandomState(5); a=(np.arange(n)/n+t*2.1)%1; x=rs.uniform(-.1,.75,n); y=rs.uniform(-.28,.28,n)
    q=c+np.outer(x,T_)+np.outer(y,S)+np.outer(a*.55*amt,(0,0,1)); r=.115*amt*(1-a)*(.5+.5*rs.rand(n)); w.fire.set(q,r,(.8,.8,1.7)); w.fire2.set(q+V(0,-.03,-.03),r*.62,(.8,.8,1.7))
def s2b(t,T,g): # burning + neighbour laughing
    w.state('sheet',water=False); w.sheet.set(0,SHEET.L); k=w.kidc; u=4.9; p,T_,S,U=SHEET.at(u); k.place(p+U*.2,T_,U); k.pose('burn',off=dict(haL=(.05*math.sin(t*30),0,.05),haR=(-.05*math.sin(t*30),0,.05),ftL=(0,0,.06+.05*math.sin(t*25)),ftR=(0,0,.06-.05*math.sin(t*25)))); k.face(1,1.35,.9,0); r=ss(0,.5,t); setcol(k.lm,lerp(V(*k.skin),V(.85,.09,.03),r)); fire(p,t,ss(.1,.5,t),T_,S,U)
    w.camera(p+V(2.9-.2*t,-3.6,1.0),p+V(.35,0,.35),38,.015,t)
def s2c(t,T,g):
    w.state('sheet',water=False); w.sheet.set(0,SHEET.L); w.kidc.show(False); neighbor(g,'laugh'); w.camera((5.3+.2*t,-3.4,1.9),(8.5,.2,1.5),36)
def s3(t,T,g): # hose
    w.state('sheet'); w.sheet.set(0,SHEET.L); w.flow(g,2.2); setcol(w.kidc.lm,w.kidc.skin); k=w.kidc; k.pose('hose'); k.stand(-6.9,2.55,.25,6.55); k.face(0,1); end=V(-6.28,2.95,7.42); hosepath(t,end)
    u=ease((t-.25)/1.35)*SHEET.L; w.sheetw.set(0,max(.05,u)); q,r=dropstream(t,end+V(.15,0,0),(1,0,-.4),sp=1.2,life=.25); w.drops.set(q,r if t>.1 else r*0)
    z=ease(t/T); w.camera(lerp(V(-2.2,-6.5,8.6),V(1.8,-12.0,7.0),z),lerp(V(-6.0,2.8,6.9),V(-3.2,2.8,4.3),z),44)
def s3b(t,T,g): # between you and the plastic
    w.state('sheet'); w.sheet.set(0,SHEET.L); w.flow(g,3.); wset(w.swm,body=.25); w.sheetw.set(0,SHEET.L); u=2.2+t*1.15; k=w.kidc; p,T_,S,U=w.slider(k,u,SHEET,'sit',g,lift=.24); k.face(1,1.2)
    n=150; rs=np.random.RandomState(3); a=(np.arange(n)/n+t*2.2)%1; x=.95-a*1.7; q=p+np.outer(x,T_)+np.outer(rs.uniform(-.62,-.2,n),-S*-1)+np.outer(.10+.05*rs.rand(n)+.12*np.maximum(0,.2-a),U); w.drops.set(q,rs.uniform(.008,.028,n))
    w.camera(p+V(1.9,-4.3,.9),p+T_*.25+V(0,0,.42),34)
def s3c(t,T,g): # fly
    w.state('sheet'); wset(w.swm,body=.35); w.sheet.set(0,SHEET.L); w.flow(g,5); w.sheetw.set(0,SHEET.L); hosepath(t,V(-6.28,2.95,7.42)); k=w.kidc; neighbor(g,'hips'); u=5.2+t*9.5
    if u<SHEET.L-.3: p,_,_,_=w.slider(k,u,SHEET,'sit',g)
    else: p=SHEET.P[-1]+V((u-SHEET.L+.3)*.45,0,0); k.place(p+V(0,0,.24),(1,0,0)); k.pose('sit')
    k.face(1,1.3); x=np.arange(50)/50; rs=np.random.RandomState(6); q=p+np.c_[-x*2.2-.1,rs.uniform(-.7,.7,50)*(1+x),.1+1.0*x*(1-x)*2*rs.rand(50)]; w.drops.set(q,.07*(1-x)*rs.uniform(.4,1,50)); z=ease(t/T)
    w.camera((lerp(1.6,6.0,z),-6.3,2.0),p+V(-.1,0,.55),44)
def s4(t,T,g): # build chute
    w.state('chute',water=False,kiddie=True); L=w.path.L; u=ease(t/(T-.35))*L; w.ch.set(0,max(u,.05)); 
    for uu,a,b in w.cposts:
        k=back((u-uu+.9)/1.6); 
        for o in(a,b): o.hide_render=bool(k<=0.02)
        a.scale=(1,1,max(k,.01)); b.hide_render=bool(u<uu+.4)
    w.kidc.pose('cheer'); w.kidc.stand(-6.8,2.9,-.3,6.95+.05*abs(math.sin(g*9))); w.kidc.face(1,1.1); neighbor(g,'hips')
    z=ease(t/T); hx=w.path.at(u)[0]; w.camera(lerp(V(-3.2,-15,9),V(-1.0,-18.5,8.5),z),lerp(V(-4.2+.45*(hx[0]+6),1.5,5.6),V(-.5,0,3.8),ease(t/T*1.1)),50)
def fixposts():
    for uu,a,b in w.cposts: a.scale=(1,1,1)
TURN=9.0+.6 # arc length where the turn starts (approx)
def s4b(t,T,g): # ride to the turn
    w.state('chute',kiddie=True); w.ch.set(0,w.path.L); fixposts(); w.flow(g,5); k=w.kidc; u=3.0+t*5.1*(1+.1*t); u=min(u,10.3); p,T_,S,U=w.slider(k,u,t=g); k.face(1 if u<7 else 1,1.15 if u<7 else 1.45,.2 if u<7 else .9)
    q=ss(6.5,10.3,u); w.camera(p+V(-3.4,-.9-.5*q,2.4),p+V(2.2,.35+.5*q,-.25),50)
def s4c(t,T,g): # flies off
    w.state('chute',kiddie=True); fixposts(); w.ch.set(0,w.path.L); w.flow(g,5); k=w.kidc; neighbor(g,'hips',y=-1.2); 
    u=8.6+t*6.5; t0=(10.2-8.6)/6.5
    if t<t0: p=w.slider(k,u,t=g)[0]; k.face(1,1.3,.6)
    else:
        a=t-t0; p0,T_,S,U=w.path.at(10.2); p=p0+U*.25+V(5.2*a,.35*a,2.6*a-3.3*a*a); k.pose('fly',off=dict(haL=(0,0,.1*math.sin(t*20)),haR=(0,0,-.1*math.sin(t*20)))); k.place(p,(1,-.35,.15),spin=a*2.6); k.face(1,1.5,1); 
        rs=np.random.RandomState(8); n=40; q=p0+np.c_[rs.uniform(1,5,n)*a,rs.normal(0,.8,n)*a,rs.uniform(1,4,n)*a-4.9*a*a]; w.drops.set(q,rs.uniform(.03,.09,n))
        w.nb.face(.7,1.4,.5); w.nb.pose('hips','cheer',ss(.3,.5,a)); 
    w.camera((lerp(4.5,7.5,ease(t/T)),-11.5,5.4),(lerp(4.0,7.9,ease(t/T)),1,4.4),50)
def s5(t,T,g): # bank morph
    w.state('chute',kiddie=True,bank=round(ss(.3,1.25,t)+.12*math.sin(clamp((t-1.25)/.35)*math.pi*2)*(t>1.25)*(1-clamp((t-1.25)/.5)),3)); fixposts(); w.flow(g,4); k=w.kidc; k.show(False)
    z=ease(t/T); w.camera(lerp(V(-1.2,-5.8,8.6),V(-2.0,-5.2,7.6),z),(3.7,1,3.9),44)
def s5b(t,T,g): # ride through turn
    w.state('chute',kiddie=True,bank=1); w.flow(g,5); k=w.kidc; u=6.6+t*(11.6/T); p,T_,S,U=w.slider(k,u,t=g); k.face(1,1.15)
    w.camera(lerp(V(-1.2,-4.6,8.6),V(-3.4,-5.4,6.0),ease(t/T)),p*.75+V(3.2,1,4.0)*.25,44)
    rs=np.random.RandomState(4); n=40; a=rs.rand(n); q=p+np.outer(-a*1.3,T_)+np.outer(rs.uniform(-.5,.5,n),S)+np.outer(.1+.5*a*(1-a)*4*rs.rand(n),U); w.drops.set(q,.06*(1-a))
def launch(a,v=4.2,up=.6):
    p0=w.path.P[-1]; return p0+V(-v*a,0,.25+up*a-4.9*a*a)
def s6(t,T,g): # kiddie pool
    w.state('chute',kiddie=True,bank=1); w.flow(g,5); k=w.kidc; neighbor(g,'laugh',y=-1.5); hit=W(6,'hit')-S_(6)+.12; t0=hit-.50; L=w.path.L
    if t<t0: p=w.slider(k,L-.05-(t0-t)*5.5,t=g)[0]; k.face(1,1.2)
    else:
        a=min(t-t0,hit-t0); p=launch(a,4.0,.5); p[2]=max(p[2],.30); k.place(p,(-1,0,-.1*(t<hit)),(0,0,1)); k.face(1,1.3)
        if t>=hit:
            b=t-hit; sq=math.exp(-b*5)*math.sin(b*25)*.1; k.pose('sit','burn',ss(0,.25,b),off=dict(head=(0,0,-.10*math.exp(-b*8)))); k.place(p,(-1,-.55,0),sc=1+sq*.5); k.face(-1,.35+.0*b,1); w.splash((p[0],p[1],.35),b,80,.9)
            for i,o in enumerate(w.kid[:3]): o.scale=(1+.18*math.exp(-b*4),1+.18*math.exp(-b*4),1-.3*math.exp(-b*5))
            n=5; an=b*5+np.arange(n)*2*math.pi/n; h=p+V(.05,-.05,1.35); w.stars.set(h+np.c_[.42*np.cos(an),.42*np.sin(an),.05*np.sin(an*2)],.065*ss(.15,.3,b))
    z=ease((t-.15)/hit); w.camera(lerp(V(.6,-9.2,4.2),V(-3.6,-6.2,2.0),z),lerp(V(1.0,-1,2.5),V(-3.6,-1,.75),z),46,.07*math.exp(-max(0,t-hit)*6)*(t>hit),t)
def s7(t,T,g): # dig
    d=3.0*ease(t/(T*.62)); lv=-d+.1+ease((t-T*.5)/(T*.48))*(d-.35); w.state('chute',bank=1,depth=max(d,.03),level=lv if t>T*.5 else None,water=True); w.flow(g,5); w.waves(g,.03); w.kidc.pose('cheer'); w.kidc.stand(-.7,-1.9,math.pi+.9,.02+.06*abs(math.sin(g*9))); w.kidc.face(1,1.1)
    if t<T*.62:
        n=40; rs=np.random.RandomState(1); a=(np.arange(n)/n+t*2)%1; x=rs.uniform(PX0,PX1,n); q=np.c_[x,rs.uniform(-3,-1,n),-d*.9+a*(d+1.8)-1.5*a*a]; w.dirt.set(q,.10*rs.rand(n)*(1-a)+.02)
    w.camera(lerp(V(-1.5,-14.5,3.2),V(-2.6,-13.,2.3),ease(t/T)),(-2.7,0,-.3),47)
def s7b(t,T,g): # plunge, slow softly
    w.state('chute',bank=1,depth=3,level=-.25); w.flow(g,5); k=w.kidc; L=w.path.L; t0=.35; h=.38
    if t<t0: k.face(1,1.2); w.slider(k,L-.05-(t0-t)*5.5,t=g); w.waves(g)
    elif t<t0+h: a=t-t0; p=launch(a,4.0,.9); k.pose('sit'); k.place(p,(-1,0,0)); k.face(1,1.25); w.waves(g)
    else:
        b=t-t0-h; q=launch(h,4.0,.9); dz=1.75*(1-math.exp(-b*2.6)); rise=ss(1.1,2.4,b)*.55; p=V(q[0]-1.0*(1-math.exp(-b*2.4)),-1.3-.6*ss(0,1,b),q[2]-dz-.3+rise); k.pose('sit','swim',ss(.1,.8,b),off=dict(haL=(0,.08*math.sin(t*5),.1*math.sin(t*5)),haR=(0,-.08*math.sin(t*5),.1*math.sin(t*5)),ftL=(.1*math.sin(t*6),0,0),ftR=(-.1*math.sin(t*6),0,0))); k.place(p,(-1,-.9*ss(.2,1,b),0)); k.face(0,1.05)
        w.waves(g,.04,(q[0],-1),b,.35); w.splash((q[0],-1,-.2),b,80,1.1)
        n=60; rs=np.random.RandomState(9); a=(rs.rand(n)+b*.55)%1; life=(b*.55+.02>a)*math.exp(-b*.35); top=-.35; z0=p[2]+.1; c=np.c_[lerp(q[0],p[0],rs.rand(n))+rs.normal(0,.25,n),p[1]+rs.normal(0,.2,n)-.15,np.minimum(z0+a*2.2+rs.normal(0,.3,n),top)]; w.bub.set(c,rs.uniform(.03,.09,n)*life)
    w.camera(lerp(V(-2.4,-10.5,1.6),V(-3.4,-8.6,.2),ease(t/1.6)),lerp(V(-2.8,-1,.4),V(-4.2,-1,-.9),ease(t/1.6)),40)
def s8(t,T,g): # flood
    f=ss(.9,T-.3,t); lv=lerp(-.25,.0,ss(0,.9,t)); w.state('chute',bank=1,depth=3,level=min(lv,-.005)); w.flow(g,5); hosepath(t,V(-6.1,2.95,7.45)); q,r=dropstream(t,V(-5.95,3,7.42),(1,0,-.4),sp=1.2,life=.25)
    h=.02+.50*f
    if t>.85: w.flood.hide_render=False; w.flood.scale.z=h; w.flood.location.z=h/2; w.waves(g,.0)
    else: w.waves(g,.03)
    lz=h if t>.85 else lv
    # waterfall at cut edge
    if f>.05:
        n=90; rs=np.random.RandomState(3); a=(np.arange(n)/n+t*1.5)%1; x=rs.uniform(-9,6.5,n); w.drops.set(np.c_[x,-3.05-.35*a,h-a*a*3.5],rs.uniform(.03,.07,n)*f)
    k=w.kidc; bob=.05*math.sin(g*3); w.ring.hide_render=False; rx=-3.6+.2*math.sin(g); w.ring.location=(rx,-1.7,lz+.05+bob); w.ring.rotation_euler=(.06*math.sin(g*2.3),.06*math.cos(g*2),0); k.pose('swim',off=dict(haL=(-.05,0,-.05),haR=(-.05,0,-.05))); k.place((rx,-1.7,lz+bob-.02),(-.1,-1,0)); k.face(-1 if t>1 else 0,1.2,.9 if t>1 else 0)
    w.ball.hide_render=False; w.ball.location=(.6+1.2*f,-1.6,max(.28,h+.1)+bob); w.ball.rotation_euler=(g*1.2,0,g); w.gnome.hide_render=False
    for o in w.gnome.children:o.hide_render=False
    w.gnome.location=(1.6+.8*f,-2.3,max(.2,h+.05)-bob); w.gnome.rotation_euler=(0,0,math.pi+.4*math.sin(g))
    w.nb.show(True); w.nb.pose('cheer','shrug',.5+.5*math.sin(g*6)); w.nb.face(1,1.2,-.9); w.nb.stand(8.6,-1.2,math.pi+.4,0,1.22)
    z=ease(t/T); w.camera(lerp(V(-2.5,-12.5,3.2),V(-.4,-18.0,5.6),z),lerp(V(-3.2,0,.4),V(-.9,0,1.5),z),46)
def s9(t,T,g): # pump drops in
    w.state('chute',bank=1,depth=3,level=-.25,water=False); w.waves(g,.03); hit=W(9,'pump')-S_(9)+.05; y=max(0,4.9*(hit**2-t**2)) if t<hit else .12*abs(math.sin((t-hit)*14))*math.exp(-(t-hit)*7); w.pumpon(0,y=min(y,8),flow=False); 
    for k_ in('in','A'): w.pipes[k_].o.hide_render= t<hit+.12
    k=w.kidc; k.pose('stand','cheer',ss(hit,hit+.2,t)); k.stand(.55,-2.0,-2.1); k.face(1 if t>hit else 0,1.1); 
    if t>hit:
        b=t-hit; n=20; an=np.arange(n)*.314; w.smoke.set(np.c_[-.55+np.cos(an)*(.4+1.6*b),-2.4+np.sin(an)*(.3+.9*b),.08+.3*b*(1+np.sin(an*3))],.13*max(0,1-b*2.2))
    w.camera((.2,-9.0,1.8),(.0,-2,.95),42,.05*math.exp(-max(0,t-hit)*8)*(t>hit),t)
def s9b(t,T,g): # pulls out of pool
    w.state('chute',bank=1,depth=3,level=-.25,water=False); w.flow(g); w.waves(g,.03); w.pumpon(g,reach=t*3.4); w.kidc.show(False); z=ease(t/T); w.camera(lerp(V(-2.9,-7.6,-.3),V(-1.6,-7.4,.5),z),lerp(V(-2.2,-2.4,-.9),V(-1.0,-2.4,.45),z),38)
def s9c(t,T,g): # up to the top
    w.state('chute',bank=1,depth=3,level=-.25,water=True); w.flow(g,5); w.waves(g); w.kidc.pose('cheer'); w.kidc.stand(-6.85,2.8,-.5,6.98); w.kidc.face(1,1.1); L=w.outA.L; r=2.5+t/T*(L-1.4); w.pumpon(g,reach=w.inP.L+r); wl=ss(T-.3,T+.3,t)*w.path.L*.5; w.chw.set(0,max(.05,wl)) 
    w._b=None; h=w.outA.at(r)[0]; c=V(*h); w.camera(c*V(.75,0,1)+V(.4,-9.0,1.0),c*V(.9,1,1)+V(0,0,-.25),42)
def s9d(t,T,g): # loop wide
    w.state('chute',bank=1,depth=3,level=-.25); w.flow(g,5); w.pumpon(g); w.waves(g,.04); k=w.kidc; L=w.path.L; per=T; u=1+t/T*(L+2.5)
    def put(c,u):
        if u<0: c.show(False);return
        c.show(True); c.face(1,1.15)
        if u<L-.05: w.slider(c,u,t=g)
        else:
            a=(u-L)/7.; 
            if a<.33: c.pose('sit'); c.place(launch(a,4.,.9),(-1,0,0))
            else: b=a-.33; c.pose('swim'); c.place(launch(.33,4,.9)+V(-.6*b,-.5*b,-.6-1.2*b),(-1,-.5,0)); w.splash((-2.5,-1,-.2),b,70,1.1); w.waves(g,.04,(-2.5,-1),b,.35)
    put(k,1+t*9.2); put(w.q[0],t*9.2-5.5); put(w.q[1],t*9.2-12)
    z=ease(t/T); w.camera(lerp(V(2.5,-21,7.2),V(.2,-17.5,5.6),z),lerp(V(-.9,0,3.4),V(-1.6,0,2.5),z),lerp(53,45,z))
GREEN=dict(tint=(.45,.56,.14),bodycol=(.085,.15,.018),body=.48); BLUE=dict(tint=(.60,.88,.97),bodycol=(.10,.50,.80),body=.07)
def watercol(x): wset(w.wm,tint=lerp(V(*BLUE['tint']),V(*GREEN['tint']),x),bodycol=lerp(V(*BLUE['bodycol']),V(*GREEN['bodycol']),x),body=lerp(.07,.48,x))
def germs(t,amt,seed=2,y=-3.0):
    n=13; rs=np.random.RandomState(seed); c=np.c_[rs.uniform(PX0+.5,PX1-.5,n)+.15*np.sin(t*1.7+np.arange(n)),np.full(n,y)-.02,rs.uniform(-2.6,-.6,n)+.10*np.sin(t*2.3+np.arange(n)*2)]; r=rs.uniform(.12,.21,n)*np.broadcast_to(amt,(n,)); w.germ.set(c,r)
    e=np.concatenate([c+np.c_[-.35*r,-.9*r,.2*r],c+np.c_[.35*r,-.9*r,.2*r]]); w.germe.set(e,np.r_[r,r]*.16)
def s10(t,T,g): # green
    x=ss(.35,T-.45,t); w.state('chute',bank=1,depth=3,level=-.25); watercol(x); w.flow(g,5); w.pumpon(g); w.waves(g,.03); germs(g,ss(.8,T-.2,t)); k=w.kidc; k.pose('stand','nose',ss(.5,.9,t)); k.stand(-.75,-1.7,math.pi+.95,.1); k.face(0 if t<.5 else -1,1. if t<.5 else .55,.9)
    w.pipes['A'].o.hide_render=False; z=ease(t/T); w.camera(lerp(V(-2.,-12.,1.9),V(-2.2,-10.8,1.5),z),(-2.5,-1,-.35),46)
def s11(t,T,g): # sand tank
    w.state('chute',bank=1,depth=3,level=-.25); watercol(1); w.flow(g,5); w.waves(g,.03); w.pumpon(g,tank=True,dirty=1); w.kidc.show(False); tk=V(.6,-2.4,0)
    d=back(t/.35); 
    n=110; rs=np.random.RandomState(7); ph=rs.rand(n); a=(ph+t*.75)%1; R=.44*np.sqrt(rs.rand(n)); an=rs.uniform(0,6.28,n); an=np.where(rs.rand(n)<.75,-np.abs(((an)%3.14)),an); R=np.where(rs.rand(n)<.6,.50,R)
    zz=np.where(ph<.55,1.95-a*.62,1.31+.05*rs.rand(n)); k=np.where(ph<.55,1,ss(.2,T,t)); w.dirt.set(tk+np.c_[R*np.cos(an),R*np.sin(an)-.04,zz],rs.uniform(.022,.05,n)*k)
    z=ease(t/T); w.camera(lerp(V(.2,-7.6,2.6),V(.5,-6.2,1.7),z),lerp(V(.3,-2.4,1.3),V(.6,-2.4,1.18),z),36)
def s11b(t,T,g): # chlorine
    kl=W(11,'kill')-W(11,'and')-.05; x=1-ss(kl-.1,T-.1,t); w.state('chute',bank=1,depth=3,level=-.25); watercol(x); w.flow(g,5); w.waves(g,.03); w.pumpon(g,tank=True,dirty=x); k=w.kidc; k.pose('stand','drop',ss(0,.3,t)); k.stand(-1.25,-2.45,math.pi+.25,.1); k.face(0 if t<kl+.2 else 1,1.1)
    rs=np.random.RandomState(2); n=13; cx=rs.uniform(PX0+.5,PX1-.5,n); order=(PX1-cx)/5; amt=np.array([1+.5*math.sin(clamp((t-kl-o*.5)/.18)*math.pi) if t<kl+o*.5+.1 else max(0,1-(t-kl-o*.5-.1)/.12) for o in order]); germs(g,amt)
    m=10; a=t-.3-np.arange(m)*.09; z0=1.25; zz=np.where(a>0,z0-4.9*np.maximum(a,0)**2,z0); un=zz<-.3; zz=np.where(un,-.3-1.3*np.maximum(0,a-.56),zz); w.chl.set(np.c_[-1.85-.35*np.maximum(a,0)*1.5-.05*np.arange(m)%.2,np.full(m,-2.75),zz],np.where(a>0,.065,.0)*(1-clamp((t-kl-.3)/.5)))
    w.camera((-2.2,-10.4,1.3),(-2.7,-1,-.35),46)
def queue(t,end=False):
    xs=[1.3,2.15,3.0,3.85,4.7]
    for i,x in enumerate(xs):
        c=w.q[(i+1)%6]; c.show(True); j=abs(math.sin(t*6+i*1.3))*.07; c.pose('cheer' if i%2 else 'stand','hips' if i%3==0 else 'cheer',.5+.5*math.sin(t*3+i)); c.face(.9 if i%2 else 0,1.1); c.stand(x+1.0,-2.5+.15*math.sin(i*2),math.pi+(.5 if i%2 else .25),j,[.95,.9,1.,1.05,.92][i])
def s12(t,T,g):
    w.state('chute',bank=1,depth=3,level=-.25); watercol(0); w.flow(g,5); w.waves(g,.04); w.pumpon(g,tank=True,dirty=0); setcol_clean(); w.kidc.show(False); queue(g); L=w.path.L
    c=w.q[0]; c.show(True); u=8+t*7.5; 
    if u<L-.05: w.slider(c,u,t=g); c.face(1,1.2)
    else:
        a=(u-L)/7.5; c.face(1,1.2); c.pose('sit'); c.place(launch(min(a,.4),4,.9)+V(0,0,-1.5*max(0,a-.4)),(-1,0,0)); w.splash((-2.6,-1,-.2),a-.36,70,1.1)
    z=ease(t/T); w.camera(lerp(V(-1.5,-15.5,5.6),V(3.4,-11.5,3.2),z),lerp(V(-.6,0,2.5),V(3.6,-1.5,1.2),z),46)
def setcol_clean(): wset(bpy.data.materials['tankw'],tint=(.45,.82,.95),bodycol=(.15,.55,.85),body=.25)
def s12b(t,T,g): # neighbour at the end of the line
    w.state('chute',bank=1,depth=3,level=-.25); w.flow(g,5); w.waves(g); w.pumpon(g,tank=True); w.kidc.show(False); queue(g); n=w.nb; n.show(True); n.pose('hips',off=dict(head=(0,.03*math.sin(g*3),0))); n.stand(7.05-.9,-2.55,-1.75,0,1.2); lk=ss(T*.45,T*.7,t); n.face(0 if lk>.5 else -1,1.1,.5)
    w.ring.hide_render=False; w.ring.location=(7.05-.9,-2.55,1.02); w.ring.rotation_euler=(0,0,0); w.ring.scale=(.95,.95,.95)
    w.camera(lerp(V(4.9,-8.1,1.9),V(5.6,-7.0,1.75),ease(t/T)),(5.95,-2.4,1.15),38)
def s13(t,T,g): # asks how
    w.state('chute',bank=1,depth=3,level=-.25); w.flow(g,5); w.waves(g); w.pumpon(g,tank=True); n=w.nb; n.show(True); n.pose('shrug',off=dict(haL=(0,0,.05*math.sin(g*9)),haR=(0,0,.05*math.sin(g*9+1)))); n.stand(5.0,-2.3,math.pi+.55,0,1.2); wl=W(13,'well')-S_(13); n.face(.35+.35*math.sin(g*22) if t<wl-.25 else 0,1.15,.4)
    w.ring.hide_render=False; w.ring.location=(5.0,-2.3,1.02); w.ring.rotation_euler=(0,0,0)
    k=w.kidc; k.pose('stand','hips',ease(t/.4)); k.stand(3.45,-2.45,-.45-.9*ss(wl-.25,wl,t),0,1.05); k.face(0 if t<wl else .55,1.0 if t<wl else 1.15,0 if t<wl else -.1)
    z=ease(t/T); w.camera(lerp(V(4.2,-8.8,1.9),V(4.1,-8.0,1.75),z),lerp(V(4.25,-2.3,1.15),V(4.1,-2.3,1.2),z),40)
# timeline
def b(line,word,n=0,d=-.06): return W(line,word,n)+d
CUT=[(0,s1),(S_(2)-.1,s2),(b(2,'and'),s2b),(E_(2)+.1,s2c),(S_(3)-.08,s3),(b(3,'water'),s3b),(b(3,'and',1),s3c),(S_(4)-.1,s4),(b(4,'but'),s4b),(b(4,'and',1)-.15,s4c),(S_(5)-.1,s5),(b(5,'now'),s5b),(S_(6)-.1,s6),(S_(7)-.1,s7),(b(7,'deep',1),s7b),(S_(8)-.1,s8),(S_(9)-.1,s9),(b(9,'it'),s9b),(b(9,'and'),s9c),(b(9,'the',2),s9d),(S_(10)-.1,s10),(S_(11)-.1,s11),(b(11,'and'),s11b),(S_(12)-.1,s12),(b(12,'even'),s12b),(S_(13)-.1,s13)]
def frame(f,fps=24):
    g=f/fps; i=max(j for j,(a,_) in enumerate(CUT) if a<=g+1e-6); a,fn=CUT[i]; e=CUT[i+1][0] if i+1<len(CUT) else TOT; watercol(0) if fn not in(s10,s11,s11b) else None; w.ring.scale=(1,1,1)
    wset(bpy.data.materials['tankw'],tint=(.55,.62,.25),bodycol=(.16,.28,.04),body=.4); w._b=None if i!=getattr(w,'_li',None) else w._b; w._li=i; fn(g-a,e-a,g); return fn.__name__
