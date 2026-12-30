import sys;sys.path.insert(0,'/tmp/claude-0/s/229111434566/scratchpad')
from rig import *
G={}
def cl(x):return max(0,min(1,x))
def sm(a,b,t): x=cl((t-a)/(b-a));return x*x*(3-2*x)
def eo(a,b,t): return 1-(1-cl((t-a)/(b-a)))**3
def lp(a,b,k): return tuple(x+(y-x)*k for x,y in zip(a,b))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1);_i=bpy.context.object.data
IV=np.array([v.co for v in _i.vertices]);IF=[tuple(p.vertices) for p in _i.polygons]
def cloud(name,n,m):
    V=np.concatenate([IV*0]*n);F=[tuple(a+k*len(IV) for a in f) for k in range(n) for f in IF];return mesh(name,V,F,m)
def setcloud(o,P,r,st=None):
    k=len(IV);d=IV[None]*np.asarray(r)[:,None,None]
    if st is not None:d=d*np.asarray(st)[:,None,:]
    o.data.vertices.foreach_set('co',(P[:,None]+d).astype('f').ravel());o.data.update()
def dup(O,name):
    r=O['root'];mp={}
    def rec(o,p):
        c=o.copy();S=R['S'];S.collection.objects.link(c);c.parent=p;mp[o]=c
        for ch in o.children: rec(ch,c)
    rec(r,None);return {k:(mp[v] if not isinstance(v,list) else []) for k,v in O.items()}
def build(res=(540,960),spp=6):
    setup();G['s']=make_shrimp();G['fish']=make_fish();G['finger']=make_finger();G['sub'],G['prop']=make_sub()
    G['sub'].rotation_mode='XYZ'
    pose(G['s'],0,.4)
    G['col']=[dup(G['s'],f'c{i}') for i in range(6)]
    for O,(x,y,a,z) in zip(G['col'],((-2.3,1.0,2.6,.95),(2.9,1.3,.5,1.0),(-1.6,-2.6,-2.5,.95),(3.0,-3.2,-.5,1.05),(.6,3.2,1.2,.9),(-3.6,-.8,3.4,.8))):
        O['root'].location=(x,y,0);O['root'].rotation_euler=(0,0,a);O['root'].scale=(z*.8,)*3
    join_env(make_env());fast(res,spp)
    G['jet']=cloud('jet',420,M['bub']);G['big']=ball('big',(0,0,0),1,M['big'],None,5);G['bigv']=np.array([v.co for v in G['big'].data.vertices])
    G['hot']=ball('hot',(0,0,0),1,M['hot'],None,4);G['shock']=ball('shock',(0,0,0),1,M['bub'],None,5)
    G['smoke']=cloud('smoke',26,M['bub']);G['speck']=cloud('speck',500,M['speck'])
    r=np.random.RandomState(2);G['sp0']=r.rand(500,3)*[16,16,7]+[-6,-9,.1];setcloud(G['speck'],G['sp0'],.004+.009*r.rand(500)**3)
    G['cone']=loft('cone',[(0,0,0,.03,.03),(.3,0,0,.1,.1),(.7,0,0,.13,.13),(1,0,0,.04,.04)],M['bub'],None,30,24,disp=.3,df=9)
    G['r']=np.random.RandomState(7).rand(420,6)
def show(o,v):
    o.hide_render=not v
    for c in o.children: show(c,v)
TIP=np.array([2.62,-.5,.62])
def flash(p,e,col=(1,.6,.3)):
    f=R['flash'];f.location=p;f.data.energy=e;f.data.color=col
def jet(k,L,spread=1,t=0):
    """k 0..1 progress; bubbles in a tapering plume along +x"""
    q=G['r'];u=q[:,0]**.8*k;x=u*L;rad=(.04+.13*np.sin(np.minimum(1,u*1.1)*np.pi)+.12*q[:,1]*u)*spread*q[:,2]**.6;a=q[:,3]*6.28+t*2*(q[:,1]-.3)
    P=TIP+np.stack([x-.15,rad*np.cos(a),rad*np.sin(a)+.05*k*u],1);r=(.008+.045*q[:,4]**4)*min(1,k*4)
    setcloud(G['jet'],P,r,np.stack([1+3*(1-k)*q[:,5],q[:,0]*0+1,q[:,0]*0+1],1))
    G['cone'].location=TIP-np.array([.2,0,0]);G['cone'].scale=(max(.01,k*L*.8),1.1*spread,1.1*spread);G['cone'].rotation_euler=(t*5,0,0)
def bubble(p,r,wob,t):
    v=G['bigv'];d=1+wob*(np.sin(v@[3,1,2]+t*9)+.7*np.sin(v@[-2,4,1]+t*13)+.5*np.sin(v@[5,-3,6]-t*17))[:,None]
    G['big'].data.vertices.foreach_set('co',(v*d).astype('f').ravel());G['big'].data.update();G['big'].location=p;G['big'].scale=(r,)*3
def smoke(t,p,amp=1):
    q=G['r'][:26];a=(t*.55+q[:,0])%1;P=np.array(p)+np.stack([.12*np.sin(a*7+q[:,1]*6)*a+.05*(q[:,3]-.5),.12*np.cos(a*6+q[:,2]*6)*a,a*1.5],1)
    setcloud(G['smoke'],P,(.012+.03*q[:,4]**2)*np.minimum(1,a*6)*np.minimum(1,(1-a)*5)*amp)
def fishpose(t,p,yaw=0,roll=0,pitch=0,shock=0,sp=9,am=.3):
    F=G['fish'];F['root'].location=p;F['root'].rotation_euler=(roll,pitch,yaw);F['tail'].rotation_euler=(0,0,am*math.sin(t*sp))
    for f,s in F['pec']: f.rotation_euler=(0,0,-s*(.7+.35*math.sin(t*sp*.8)))
    F['mouth'].scale=(.45,1+.6*shock+.12*math.sin(t*6),.6+1.3*shock+.25*math.sin(t*6))
    for e,q,s in F['eye']:
        e.scale=(1+.35*shock,)*3;q.scale=tuple(np.array((1,.65,1))*(1-.55*shock));q.location=(.445+.0*shock,s*(.208+.062*shock),.105)
def frame(t):
    vis=set();s=G['s'];C=G['col'];R['cau'].inputs['W'].default_value=t*.45;flash((0,0,-50),0);FOG['d'].outputs[0].default_value=.03
    G['speck'].location=(.12*math.sin(t*.5),.1*t%1,-.03*t%1);R['key'].data.energy=11000
    s['root'].location=(0,0,0);s['root'].rotation_euler=(0,0,0);sm0=False
    if t<1.70 or t>=31.59:
        k=t/1.7 if t<1.7 else 0; b=1-sm(31.59,34.2,t) if t>2 else 0
        tt=t if t<2 else t-34.2
        pose(s,tt,.45+.3*sm(0,1,k)+.0*b,(0,-.38-.1*b,.12))
        p=lp((5.5,1.9,1.3),(4.7,1.6,1.2),sm(-.3,1.2,k)-sm(-.3,1.2,0));p=lp(p,(4.6,2.5,1.0),b)
        cam(p,(1.4,-.3,1.0),40,fs=.35,f=(Vector(p)-Vector((1.2,-.1,.95))).length)
        vis|={'s'}
        if t>2: vis|={'smoke'};smoke(t,(2.5,-.25,1.45),sm(34.2,33.4,t) if t>33.4 else 1)
    elif t<3.63:
        k=(t-1.7)/1.93;pose(s,t,.3,(0,-.1,0));tap=math.exp(-((t-2.75)/.09)**2)+math.exp(-((t-3.1)/.09)**2);z=1.55+5*(1-eo(1.6,2.35,t))-.46*tap;s['body'].location.z-=.05*tap
        G['finger'].location=(-.1,-.02,z);G['finger'].rotation_euler=(.06,.05*math.sin(t*3),0)
        cam(lp((3.6,-9.4,2.5),(3.2,-8.7,2.2),k),(.15,0,1.75),40,fs=.7);vis|={'s','finger'}
    elif t<5.33:
        k=(t-3.63)/1.7;pose(s,t,.25+.2*math.sin(t*5),(0,-.18,-.06*math.sin(t*2)));cam(lp((4.6,-4.3,1.0),(3.7,-3.9,1.25),sm(0,1,k)),(1.8,-.5,.92),40,fs=.3);vis|={'s'}
    elif t<9.17:
        k=(t-5.33)/3.84;o=1.2*sm(6.1,7.0,t)-.05*math.sin((t-7)*22)*math.exp(-(t-7)*5)*(t>7)+.02*math.sin(t*31)*sm(8.2,9,t)
        pose(s,t,o,(0,-.12,0));cam(lp((2.6,-6.1,1.0),(2.75,-4.5,1.25),sm(0,1,k)),(1.95,-.5,1.02),40,fs=.35);vis|={'s'}
    elif t<10.17:
        k=t-9.17;pose(s,t,1.2,(0,-.02,0));fishpose(t,(4.7,-.45,1.0+.03*math.sin(t*4)),.18+.1*math.sin(t*3));cam(lp((7.7,-1.1,1.25),(7.2,-1.0,1.2),k),(4.0,-.42,1.02),40,fs=.5,f=2.75);vis|={'s','fish'}
    elif t<12.28:
        c=sm(10.17,10.25,t);k=eo(10.21,12.6,t);pose(s,t,1.2*(1-c),(0,-.02+.12*math.exp(-(t-10.2)*4)*c,0));s['root'].location=(-.12*eo(10.2,10.6,t),0,0)
        cam(lp((3.0,-6.6,1.1),(3.9,-6.0,1.2),sm(10.17,12.4,t)),lp((2.7,-.5,.85),(3.3,-.5,.8),sm(10.2,12,t)),47,fs=.7);vis|={'s'}
        if t>10.2: jet(max(.02,k),2.6,1,t);vis|={'jet','cone'};flash(tuple(TIP+[.3,-.4,.2]),160*math.exp(-(t-10.2)*7),(.6,.9,1))
    elif t<14.29:
        k=(t-12.28)/2;pose(s,t,0,(0,0,0));jet(.55+.45*k,4.4,1.25,t);cam(lp((6.9,-1.9,1.05),(6.1,-1.7,1.0),k),(2.2,-.42,.78),40,fs=.35,f=3.6);vis|={'s','jet','cone'}
    elif t<16.13:
        k=(t-14.29)/1.84;pose(s,t,.1,(0,-.1,0));cam(lp((3.4,1.9,1.2),(2.7,1.45,1.1),sm(0,1,k)),(.8,.05,.8),42,fs=.4);vis|={'s'}
    elif t<23.43:
        pose(s,t,0);p=TIP+np.array([.42,0,.12]);gr=eo(16.4,17.8,t);co=sm(18.62,19.38,t)**2;rr=.62*gr*(1-co)+.001
        a=sm(16.13,18.6,t);b=sm(18.6,19.6,t);w=sm(21.45,21.62,t)
        q=lp((3.6,-5.0,1.0),(3.3,-4.2,.85),a);q=lp(q,(3.25,-2.3,.8),b);q=lp(q,(3.4,-5.4,1.1),eo(21.5,21.8,t))
        cam(q,lp(tuple(p-[.15,0,0]),tuple(p),b),40,fs=.35);vis|={'s'}
        if t<19.4: bubble(p,rr,.02+.05*co+.02*gr,t);vis|={'big'}
        if t<17.5: jet(eo(16.0,17.2,t)*.5,1.4,.7,t);vis|={'jet'}
        if 19.3<t<21.75:
            h=sm(19.3,19.55,t)*(1+.18*math.sin(t*37)+.1*math.sin(t*61))*(1-sm(21.5,21.72,t));h*=1+.9*sm(20.3,21.5,t)
            G['hot'].location=p;G['hot'].scale=(.045*h+.001,)*3;flash(tuple(p+[0,-.05,.02]),45*h);vis|={'hot'}
            R['key'].data.energy=11000*(1-.8*sm(19.2,19.6,t))
            jj=G['r'];aa=jj[:,0]*6.28;ph=np.arccos(2*jj[:,1]-1);ra=.12+.35*jj[:,2]+.05*np.sin(t*5+jj[:,3]*9)
            setcloud(G['jet'],p+np.stack([ra*np.sin(ph)*np.cos(aa),ra*np.sin(ph)*np.sin(aa),ra*np.cos(ph)],1),.003+.012*jj[:,4]**4);vis|={'jet'}
        if t>=21.62:
            u=t-21.62;e=eo(0,1.6,u);G['shock'].location=p;G['shock'].scale=(.05+3.2*e,)*3;flash(tuple(p),2600*math.exp(-u*7),(1,.8,.6))
            if u<.75: vis|={'shock'}
            jj=G['r'];aa=jj[:,0]*6.28;ph=np.arccos(2*jj[:,1]-1);ra=(.1+1.3*jj[:,2])*eo(0,1.5,u)
            setcloud(G['jet'],p+np.stack([ra*np.sin(ph)*np.cos(aa),ra*np.sin(ph)*np.sin(aa),ra*np.cos(ph)+.12*u*u],1),(.006+.045*jj[:,4]**4)*(1-.5*cl(u/1.8)));vis|={'jet'}
    elif t<25.79:
        u=t-23.75;h=sm(23.72,23.85,t);e=eo(0,1.4,u)
        fishpose(t,(4.7+.9*e,-.45,1.0+.25*sm(0,2,u)+.03*math.sin(t*3)),.25*(1-h)+.5*h*math.exp(-max(u,0))*math.sin(u*9),math.pi*eo(.15,1.1,u),-.15*h*math.sin(max(u,0)*4),h,9*(1-h)+2*h,.3*(1-h)+.06)
        cam(lp((5.3,-4.4,1.05),(5.9,-3.8,1.2),sm(23.43,25.7,t)),lp((4.75,-.45,1.0),(5.72,-.45,1.15),sm(23.75,24.6,t)),40,fs=.35);vis|={'fish'}
        if 0<u<.45: G['shock'].location=(3.2,-.5,.8);G['shock'].scale=(.6+6*u,)*3;vis|={'shock'}
        if u>.3: smoke(t,(5.55,-.45,1.2),sm(.3,.6,u));vis|={'smoke'}
    else:
        def snaps(O,i,per=.62):
            q=((t+i*.37)%per)/per;O['dac'].rotation_euler=(0,-(1.0*sm(.1,.8,q) if q<.9 else 1.0*(1-sm(.9,.96,q))),0);return math.exp(-q*per*14)
        if t<28.0:
            k=sm(25.79,28.0,t);pose(s,t,.5);B=snaps(s,3);P=[];W=[]
            bpy.context.view_layer.update()
            for i,O in enumerate([s]+C):
                f=snaps(O,i,.55+.07*i);w=O['claw'].matrix_world@Vector((1.95,0,0));P.append(w);W.append(f)
            j=int(np.argmax(W));flash(P[j]+Vector((0,-.3,.2)),260*W[j],(1,.85,.65))
            G['pops']=(P,W);pp=np.array([P[i%7] for i in range(420)]);ww=np.array([W[i%7] for i in range(420)]);jj=G['r'];d=(jj[:,:3]-.5)*(1-ww[:,None])*1.6
            setcloud(G['jet'],pp+d,(.01+.05*jj[:,4]**3)*np.sqrt(ww));vis|={'jet'}
            cam(lp((2.5,-9.5,1.8),(1.6,-12.5,4.3),k),(.1,.1,.7),36,fs=2);vis|={'s','col'}
        else:
            k=(t-28)/3.59;FOG['d'].outputs[0].default_value=.02;pose(s,t,.5);s['root'].location=(-.6,-2.2,0);s['root'].rotation_euler=(0,0,.5)
            f=snaps(s,0,.8);bpy.context.view_layer.update();w=s['claw'].matrix_world@Vector((1.95,0,0));flash(w+Vector((0,-.3,.2)),200*f,(1,.85,.65))
            jj=G['r'];setcloud(G['jet'],np.array(w)+(jj[:,:3]-.5)*(1-f)*1.6,(.008+.04*jj[:,4]**3)*math.sqrt(f)*(jj[:,5]<.3))
            G['sub'].location=(-5+6*k,15-2*k,7.8);G['sub'].rotation_euler=(.03,.02,-.75);G['prop'].rotation_euler=(t*9,0,0)
            cam(lp((2.9,-9.6,.9),(2.5,-9.2,1.0),k),(.3,2,3.6),29,fs=2,f=12);vis|={'s','sub','jet'}
    for n in ('jet','big','hot','shock','smoke','cone'): show(G[n],n in vis)
    show(s['root'],'s' in vis);show(G['fish']['root'],'fish' in vis);show(G['finger'],'finger' in vis);show(G['sub'],'sub' in vis)
    for O in C: show(O['root'],'col' in vis)
