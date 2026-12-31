import bpy, json, gzip, math, random, numpy as np
from mathutils import Vector, Matrix
import os
R=os.environ.get('MPFB_DATA',os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets/anny/data/mpfb2'))+'/'
def conv(a): a=np.asarray(a,float); return np.stack([a[...,0],-a[...,2],a[...,1]],-1)*.1
def load():
    V=[];F={};g=None
    for l in open(R+'3dobjs/base.obj'):
        if l.startswith('g '): g=l.split()[1]
        elif l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '): F.setdefault(g,[]).append([int(t.split('/')[0])-1 for t in l.split()[1:]])
    return conv(V),F
def target(n,N):
    d=np.zeros((N,3))
    for l in gzip.open(R+'targets/'+n+'.target.gz','rt'):
        p=l.split()
        if len(p)==4 and p[0][0]!='#': d[int(p[0])]=[float(x) for x in p[1:]]
    return conv(d)
def mat(name,col,rough=.5,sss=0,**k):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough
    if sss:
        b.inputs['Subsurface Weight'].default_value=sss
        b.inputs['Subsurface Radius'].default_value=(1,.35,.2);b.inputs['Subsurface Scale'].default_value=.012
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m,b
def bump(m,b,scale,strength,dist=.001,tex='ShaderNodeTexNoise'):
    nt=m.node_tree;t=nt.nodes.new(tex);t.inputs['Scale'].default_value=scale
    c=nt.nodes.new('ShaderNodeTexCoord');u=nt.nodes.new('ShaderNodeBump')
    u.inputs['Strength'].default_value=strength;u.inputs['Distance'].default_value=dist
    nt.links.new(c.outputs['Object'],t.inputs['Vector']);nt.links.new(t.outputs[0],u.inputs['Height']);nt.links.new(u.outputs[0],b.inputs['Normal'])
def mesh(name,V,faces,m,keys=None,smooth=True):
    used=sorted({i for f in faces for i in f});ix={v:i for i,v in enumerate(used)}
    me=bpy.data.meshes.new(name);me.from_pydata(V[used].tolist(),[],[[ix[i] for i in f] for f in faces]);me.update()
    if smooth: me.shade_smooth()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);me.materials.append(m)
    if keys:
        o.shape_key_add(name='Basis')
        for k,d in keys.items():
            s=o.shape_key_add(name=k);s.data.foreach_set('co',(V[used]+d[used]).ravel());s.value=0;s.slider_max=2
    return o,used
SHAPE={'macrodetails/caucasian-male-young':1,'macrodetails/universal-male-young-averagemuscle-averageweight':1,
 'eyes/l-eye-scale-incr':.75,'eyes/r-eye-scale-incr':.75,'nose/nose-scale-horiz-incr':.45,'nose/nose-point-up':.4,'nose/nose-scale-depth-incr':.35,
 'ears/l-ear-wing-incr':.7,'ears/r-ear-wing-incr':.7,'ears/l-ear-scale-incr':.35,'ears/r-ear-scale-incr':.35,
 'mouth/mouth-scale-horiz-incr':.45,'chin/chin-width-incr':.25,'head/head-scale-vert-incr':.25,'neck/neck-scale-horiz-decr':.3}
EXPR=['mouth-open','mouth-corner-puller','mouth-elevation','mouth-depression','mouth-parling','eye-left-opened-up','eye-right-opened-up','eye-left-closure','eye-right-closure','eyebrows-left-up','eyebrows-right-up','eyebrows-left-inner-up','eyebrows-right-inner-up','mouth-retraction','mouth-upward-retraction','mouth-part-later']
def build(keys=EXPR):
    V,F=load();N=len(V)
    for n,w in SHAPE.items(): V=V+w*target(n,N)
    K={}
    for k in keys:
        try:K[k]=target('expression/units/caucasian/'+k,N)
        except FileNotFoundError: pass
    # skin: warm variation + redness on nose/cheeks/ears comes from vertex colour
    skin,b=mat('skin',(.66,.36,.24),.48,.35);b.inputs['Specular IOR Level'].default_value=.4
    bump(skin,b,420,.18,.0008)
    va=skin.node_tree.nodes.new('ShaderNodeVertexColor');va.layer_name='Col';skin.node_tree.links.new(va.outputs[0],b.inputs['Base Color'])
    shirt,b=mat('shirt',(.02,.36,.30),.85,Sheen_Weight=.3);bump(shirt,b,900,.4,.001,'ShaderNodeTexNoise')
    jeans,b=mat('jeans',(.035,.055,.12),.9);bump(jeans,b,1100,.5,.001)
    shoe,b=mat('shoe',(.75,.74,.7),.5)
    teeth,b=mat('teeth',(.85,.82,.74),.2,.2);tongue,b=mat('tongue',(.5,.1,.09),.3,.3)
    H=V[:,2]
    body,used=mesh('Body',V,F['body'],skin,K)
    hz=V[used];top=hz[:,2].max()
    col=np.tile([.68,.375,.25,1.],(len(used),1))
    fc=lambda p,r:np.exp(-((hz-p)**2).sum(1)/r**2)[:,None]
    red=np.array([.70,.20,.14,1.])
    def blend(w,c):
        nonlocal col; col=col*(1-w)+np.array(c)*w
    eye=[np.mean(V[sorted({i for f in F['helper-%s-eye'%s] for i in f})],0) for s in 'lr']
    er=[np.ptp(V[sorted({i for f in F['helper-%s-eye'%s] for i in f})][:,0])/2 for s in 'lr']
    face=hz[(np.abs(hz[:,0])<.02)&(hz[:,2]>eye[0][2]-.09)&(hz[:,2]<eye[0][2])]
    nose=face[face[:,1].argmin()]
    blend(.55*fc(nose,.02),red)
    for s in(1,-1): blend(.4*fc(np.array([s*.05,nose[1]+.035,nose[2]+.003]),.028),red); blend(.5*fc(np.array([s*np.abs(hz[hz[:,2]>eye[0][2]-.03][:,0]).max(),nose[1]+.11,eye[0][2]-.01]),.03),red)
    # lips: region under the nose displaced most by lip volume targets
    lw=(np.linalg.norm(target('mouth/mouth-upperlip-volume-incr',N),axis=1)+np.linalg.norm(target('mouth/mouth-lowerlip-volume-incr',N),axis=1))[used]
    blend((np.clip(lw/lw.max()*2.5,0,1)*.75)[:,None],[.55,.17,.14,1.])
    ca=body.data.color_attributes.new('Col','FLOAT_COLOR','POINT');ca.data.foreach_set('color',col.ravel())
    objs=[(body,used)]
    # clothes from tights helper
    T=F['helper-tights'];Tu=sorted({i for f in T for i in f});P=V.copy()
    neckz=eye[0][2]-.225
    J=lambda n:np.mean(V[sorted({i for f in F['joint-'+n] for i in f})],0)
    waist=J('pelvis')[2]+.0;elb=J('l-elbow');sho=J('l-shoulder');ank=J('l-ankle')
    adir=(elb-sho)/np.linalg.norm(elb-sho);al=np.linalg.norm(elb-sho)
    def armt(p):
        q=np.array([abs(p[0]),p[1],p[2]])-sho;t=q@adir
        return t/al if np.linalg.norm(q-t*adir)<.13 and q[0]>.02 and t>0 else 0
    cen=lambda f:V[f].mean(0)
    sf=[f for f in T if cen(f)[2]>waist-.09 and (armt(cen(f))<.72) and abs(cen(f)[0])<elb[0]*.95 and cen(f)[2]<neckz+.2]
    pf=[f for f in T if cen(f)[2]<waist-.01 and cen(f)[2]>ank[2]+.02 and armt(cen(f))<.7 and abs(cen(f)[0])<sho[0]*1.25]
    so,su=mesh('Shirt',P,sf,shirt);po,pu=mesh('Pants',P,pf,jeans)
    ff=[f for f in F['body'] if cen(f)[2]<ank[2]+.015];sh,shu=mesh('Shoes',V,ff,shoe)
    objs+=[(so,su),(po,pu),(sh,shu)]
    to,tu=mesh('Teeth',V,F['helper-upper-teeth']+F['helper-lower-teeth'],teeth,K)
    tg,tgu=mesh('Tongue',V,F['helper-tongue'],tongue,K);objs+=[(to,tu),(tg,tgu)]
    # rig
    r=json.load(open(R+'rigs/standard/rig.default.json'));r=r.get('bones',r)
    W=json.load(open(R+'rigs/standard/weights.default.json'))['weights']
    arm=bpy.data.objects.new('Rig',bpy.data.armatures.new('Rig'));bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
    def pt(e):
        if e['strategy']=='CUBE': return J(e['cube_name'].replace('joint-',''))
        if e['strategy']=='VERTEX': return V[e['vertex_index']]
        return V[e['vertex_indices']].mean(0)
    for n,b in r.items():
        e=arm.data.edit_bones.new(n);e.head=pt(b['head']);e.tail=pt(b['tail']);e.roll=b['roll']
        if e.length<1e-4:e.tail=e.head+Vector((0,0,.01))
    for n,b in r.items():
        if b['parent']: arm.data.edit_bones[n].parent=arm.data.edit_bones[b['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')
    for o,u in objs:
        ix={v:i for i,v in enumerate(u)}
        for n,ws in W.items():
            l=[(ix[i],w) for i,w in ws if i in ix and w>0]
            if l:
                vg=o.vertex_groups.new(name=n)
                for i,w in l: vg.add([i],w,'REPLACE')
        if o.name=='Shirt':
            vg=o.vertex_groups.new(name='flap')
            for i,v in enumerate(u):
                z=V[v][2];w=max(min(1,(armt(V[v])-.2)*1.3),min(1,max(0,(waist+.22-z)/.22)))
                vg.add([i],max(.12,min(1,w)),'REPLACE')
        a=o.modifiers.new('a','ARMATURE');a.object=arm;o.parent=arm
        if o.name in('Shirt','Pants','Shoes'):
            q=o.modifiers.new('sm','SMOOTH');q.iterations={'Shirt':8,'Pants':4,'Shoes':14}[o.name];q.factor=.5
            d=o.modifiers.new('d','DISPLACE');d.mid_level=0;d.strength={'Shirt':.021,'Pants':.009,'Shoes':.013}[o.name]
        s=o.modifiers.new('s','SUBSURF');s.levels=1;s.render_levels=2 if o.name in('Body','Shirt') else 1
        if o.name in('Shirt','Pants'):
            t=bpy.data.textures.new(o.name+'w','CLOUDS');t.noise_scale=.13;t.noise_depth=1
            e=bpy.data.objects.new(o.name+'Wind',None);bpy.context.collection.objects.link(e)
            d=o.modifiers.new('wind','DISPLACE');d.texture=t;d.texture_coords='OBJECT';d.texture_coords_object=e;d.mid_level=.45;d.strength=.06 if o.name=='Shirt' else .012
            if o.name=='Shirt': d.vertex_group='flap'
            k=o.modifiers.new('th','SOLIDIFY');k.thickness=.004;k.offset=-1
    # hide body under clothes
    vg=body.vertex_groups.new(name='hide')
    for i,p in enumerate(hz):
        if abs(p[0])<elb[0]*.85 and ((p[2]<neckz-.03 and armt(p)<.55 and p[2]>waist-.06) or (p[2]<waist and p[2]>ank[2]+.05 and abs(p[0])<sho[0]*1.25) or p[2]<ank[2]-.005): vg.add([i],1,'REPLACE')
    mk=body.modifiers.new('mask','MASK');mk.vertex_group='hide';mk.invert_vertex_group=True
    # eyes
    head=arm.data.bones['head']
    def tohead(o,mw=None):
        o.parent=arm;o.parent_type='BONE';o.parent_bone='head'
        o.matrix_parent_inverse=(head.matrix_local@Matrix.Translation((0,head.length,0))).inverted()
    em,b=mat('eye',(1,1,1),.08,Coat_Weight=1.);nt=em.node_tree;tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeVectorMath');sp.operation='NORMALIZE'
    xyz=nt.nodes.new('ShaderNodeSeparateXYZ');ramp=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(tc.outputs['Object'],sp.inputs[0]);nt.links.new(sp.outputs[0],xyz.inputs[0])
    ac=nt.nodes.new('ShaderNodeMath');ac.operation='ARCCOSINE';mu=nt.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=-1
    nt.links.new(xyz.outputs[1],mu.inputs[0]);nt.links.new(mu.outputs[0],ac.inputs[0]);nt.links.new(ac.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
    cr=ramp.color_ramp;els=[(0,(.004,.004,.004)),(.155,(.004,.004,.004)),(.175,(.28,.15,.05)),(.36,(.13,.055,.02)),(.40,(.02,.01,.008)),(.43,(.82,.79,.75)),(1,(.8,.68,.62))]
    while len(cr.elements)<len(els): cr.elements.new(.5)
    for e,(p,c) in zip(cr.elements,els): e.position=p;e.color=(*c,1)
    eyes=[]
    for c,rr in zip(eye,er):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=rr*.99,location=c);o=bpy.context.object;o.data.shade_smooth();o.data.materials.append(em);tohead(o);eyes.append(o)
    # hair + brows, as real strands (rest-space); wind applied by caller
    rng=np.random.default_rng(4);hm,b=mat('hair',(.055,.024,.011),.42)
    bt=[f for f in F['body'] if cen(f)[2]>eye[0][2]-.05]
    cx=np.array([0,nose[1]+.105,eye[0][2]+.02])
    tri=[];
    hairline=eye[0][2]+.068
    for f in bt:
        c=cen(f);back=(c[1]-nose[1])
        if back<.03: continue
        lim=hairline+max(0,.012-0*c[0]) if back<.075 else (eye[0][2]+.045-(back-.075)*.5 if back<.105 else eye[0][2]+.005-(back-.105)*.85)
        if .07<back<.135 and c[2]<eye[0][2]+.028: continue
        if c[2]>lim:
            for a in range(1,len(f)-1): tri.append((f[0],f[a],f[a+1]))
    tri=np.array(tri);A,B,C=V[tri[:,0]],V[tri[:,1]],V[tri[:,2]];nr=np.cross(B-A,C-A);ar=np.linalg.norm(nr,axis=1);nr/=ar[:,None]
    def strands(n,L,seg):
        t=rng.choice(len(tri),n,p=ar/ar.sum());u=rng.random((n,2));s=u.sum(1)>1;u[s]=1-u[s]
        p=A[t]+u[:,:1]*(B[t]-A[t])+u[:,1:]*(C[t]-A[t]);return p,nr[t]
    p,nn=strands(26000,.06,8)
    # clumps
    ci=rng.choice(len(p),420,replace=False);d=((p[:,None]-p[ci][None])**2).sum(2);cl=d.argmin(1)
    hair=dict(root=p,n=nn,clump=cl,ci=ci,rnd=rng.random((len(p),3)),crnd=rng.random((420,4)),cx=cx,eyez=eye[0][2],nose=nose)
    # brows follow body mesh vertices so they move with expressions
    bv=[i for i,q in enumerate(hz)]
    br=[]
    for s in(1,-1):
        for k in range(420):
            a=rng.random();x=s*(.014+.047*a);z=eye[0][2]+.0235+.009*math.sin(a*2.6)-.004*a+rng.normal()*.0022*(1.1-a*.6)
            br.append((x,z,a,s))
    from mathutils.bvhtree import BVHTree
    bvh=BVHTree.FromPolygons([tuple(q) for q in V],bt)
    brow=[]
    for x,z,a,s in br:
        h=bvh.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)))
        if h[0]: brow.append((np.array(h[0]),np.array(h[1]),s,a,F and h[2]))
    ix={v:i for i,v in enumerate(used)}
    bd=dict(p=np.array([q[0] for q in brow]),n=np.array([q[1] for q in brow]),s=np.array([q[2] for q in brow]),a=np.array([q[3] for q in brow]),v=np.array([[ix[i] for i in bt[q[4]]][:4] for q in brow]))
    def curves(name,n,seg,rad):
        cu=bpy.data.hair_curves.new(name);cu.add_curves([seg]*n);o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o);cu.materials.append(hm)
        ra=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT');ra.data.foreach_set('value',np.tile(rad*np.linspace(1,.25,seg),n).astype('f'));tohead(o);return o
    ho=curves('Hair',len(p),8,.00033);bo=curves('Brows',len(brow),4,.00028)
    return dict(V=V,F=F,arm=arm,body=body,teeth=to,tongue=tg,hair=hair,ho=ho,bo=bo,bd=bd,eyes=eyes,K=K,used=used,eyec=eye,shirt=so,pants=po)
def style(D,t=0,wind=None,amt=0):
    """Set strand positions. wind: direction in head rest space, amt 0..1"""
    h=D['hair'];n=len(h['root']);seg=8;u=np.linspace(0,1,seg)[None,:,None]
    cn=h['n'][h['ci']][h['clump']];cr=h['crnd'][h['clump']];r=h['root']
    front=np.clip((h['nose'][1]+.13-r[:,1])/.08,0,1)[:,None];up=np.clip((r[:,2]-h['eyez']-.03)/.07,0,1)[:,None]
    L=(.022+.05*up+.012*front)*(.8+.4*cr[:,:1])*(.85+.3*h['rnd'][:,:1])
    side=np.sign(r[:,:1])
    comb=np.concatenate([.25+.5*(cr[:,1:2]-.5),-.45*front+.35*(1-front),.15*up-.75*(1-up)],1)+(cr[:,1:4]-.5)*.9
    d=.55*h['n']+.35*cn+0
    P=r[:,None]+L[:,None]*(d[:,None]*u*(1.1-.5*u)+comb[:,None]*u**1.6*.8)
    if amt:
        w=np.asarray(wind);fl=np.sin(t*17+cr[:,3]*40)[:,None]*.35+np.sin(t*31+cr[:,2]*50)[:,None]*.2
        lat=np.stack([np.sin(t*23+cr[:,1]*30),0*side[:,0],np.cos(t*19+cr[:,0]*30)],1)*.25
        Q=r[:,None]+L[:,None]*1.15*(.55*h['n'][:,None]*u+(w*(1+fl*.4)+lat)[:,None]*u**1.3)
        P=P*(1-amt)+Q*amt
    # pull strands to clump centre toward tips
    c=P[h['ci']][h['clump']];P=P+(c-P)*(u**1.2)*.62
    P+= (h['rnd'][:,None]-.5)*.006*u
    D['ho'].data.attributes['position'].data.foreach_set('vector',P.astype('f').ravel());D['ho'].data.update_tag()
    b=D['bd'];me=D['body'].data;off=np.zeros((len(D['used']),3))
    for k in D['K']: off+=me.shape_keys.key_blocks[k].value*D['K'][k][D['used']]
    p=b['p']+off[b['v']].mean(1);u=np.linspace(0,1,4)[None,:,None]
    dr=np.stack([b['s']*(.5+b['a']*.6),0*b['a'],.75-1.1*b['a']],1)
    P=p[:,None]+.0085*(dr[:,None]*u+b['n'][:,None]*(.12+.28*u))
    D['bo'].data.attributes['position'].data.foreach_set('vector',P.astype('f').ravel());D['bo'].data.update_tag()
def express(D,**k):
    for o in(D['body'],D['teeth'],D['tongue']):
        for n,v in k.items():
            kb=o.data.shape_keys.key_blocks.get(n.replace('_','-'))
            if kb: kb.value=v
def cycles(w,h,s):
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=s;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.04
    sc.cycles.max_bounces=5;sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.threads_mode='AUTO';sc.view_settings.view_transform='AgX';sc.render.use_persistent_data=False
    return sc
