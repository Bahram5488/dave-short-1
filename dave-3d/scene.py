import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,time,math,random,os;bpy.ops.wm.read_factory_settings(use_empty=True)
from dave import *
frames=eval(sys.argv[1]);W,Hh,S=map(int,sys.argv[2].split(','));out=sys.argv[3];os.makedirs(out,exist_ok=True)
FPS=24;D=build();sc=cycles(W,Hh,S);sc.render.fps=FPS;arm=D['arm'];random.seed(3)
def new(o): sc.collection.objects.link(o);return o
# world: gradient + soft clouds
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;N=nt.nodes.new;Lk=nt.links.new;bg=nt.nodes['Background']
tc=N('ShaderNodeTexCoord');sx=N('ShaderNodeSeparateXYZ');Lk(tc.outputs['Generated'],sx.inputs[0]);r=N('ShaderNodeValToRGB');Lk(sx.outputs[2],r.inputs[0])
r.color_ramp.elements[0].color=(.62,.78,.92,1);r.color_ramp.elements[1].position=.55;r.color_ramp.elements[1].color=(.07,.24,.62,1)
mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,1,2.6);no=N('ShaderNodeTexNoise');no.inputs['Scale'].default_value=2.6;no.inputs['Detail'].default_value=7;no.inputs['Roughness'].default_value=.52
Lk(tc.outputs['Generated'],mp.inputs[0]);Lk(mp.outputs[0],no.inputs['Vector']);cr=N('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.53;cr.color_ramp.elements[1].position=.66;Lk(no.outputs[0],cr.inputs[0])
mx=N('ShaderNodeMix');mx.data_type='RGBA';Lk(cr.outputs[0],mx.inputs[0]);Lk(r.outputs[0],mx.inputs[6]);mx.inputs[7].default_value=(1,.97,.93,1);Lk(mx.outputs[2],bg.inputs[0]);bg.inputs[1].default_value=.85
l=bpy.data.lights.new('s','SUN');l.energy=5.2;l.angle=.02;l.color=(1,.87,.68);lo=new(bpy.data.objects.new('s',l));lo.rotation_euler=(math.radians(48),0,math.radians(48))
# distance haze wrapper
def haze(m):
    nt=m.node_tree;o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');src=o.inputs[0].links[0].from_socket
    c=nt.nodes.new('ShaderNodeCameraData');mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=40;mr.inputs[2].default_value=900;mr.inputs[4].default_value=.88
    e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(.60,.76,.92,1);e.inputs[1].default_value=.85;mi=nt.nodes.new('ShaderNodeMixShader')
    pw=nt.nodes.new('ShaderNodeMath');pw.operation='POWER';pw.inputs[1].default_value=.6
    nt.links.new(c.outputs['View Distance'],mr.inputs[0]);nt.links.new(mr.outputs[0],pw.inputs[0]);nt.links.new(pw.outputs[0],mi.inputs[0]);nt.links.new(src,mi.inputs[1]);nt.links.new(e.outputs[0],mi.inputs[2]);nt.links.new(mi.outputs[0],o.inputs[0]);return m
def facade(i,c):
    m,b=mat('fac%d'%i,c,.7);nt=m.node_tree;L=nt.links.new;n=nt.nodes.new
    g=n('ShaderNodeNewGeometry');s=n('ShaderNodeSeparateXYZ');t=n('ShaderNodeTexCoord');p=n('ShaderNodeSeparateXYZ');L(g.outputs['Normal'],s.inputs[0]);L(t.outputs['Object'],p.inputs[0])
    a=n('ShaderNodeMath');a.operation='ADD';L(p.outputs[0],a.inputs[0]);L(p.outputs[1],a.inputs[1]);cx=n('ShaderNodeCombineXYZ');L(a.outputs[0],cx.inputs[0]);L(p.outputs[2],cx.inputs[1])
    k=n('ShaderNodeTexBrick');k.offset=0;k.inputs['Scale'].default_value=1;k.inputs['Brick Width'].default_value=2.6;k.inputs['Row Height'].default_value=3.4;k.inputs['Mortar Size'].default_value=.62;k.inputs['Mortar Smooth'].default_value=0
    k.inputs['Color1'].default_value=(.05,.10,.16,1);k.inputs['Color2'].default_value=(.16,.26,.36,1);k.inputs['Mortar'].default_value=(*c,1);L(cx.outputs[0],k.inputs['Vector'])
    ab=n('ShaderNodeMath');ab.operation='GREATER_THAN';ab.inputs[1].default_value=.5;L(s.outputs[2],ab.inputs[0]);q=n('ShaderNodeMix');q.data_type='RGBA';L(ab.outputs[0],q.inputs[0]);L(k.outputs[0],q.inputs[6]);q.inputs[7].default_value=(c[0]*.7,c[1]*.7,c[2]*.7,1)
    L(q.outputs[2],b.inputs['Base Color']);return haze(m)
fac=[facade(i,c) for i,c in enumerate([(.62,.50,.38),(.52,.22,.14),(.72,.68,.6),(.42,.44,.47),(.66,.38,.22),(.35,.27,.22)])]
city=new(bpy.data.objects.new('City',None));flat=lambda n,c:haze(mat(n,c,.9)[0])
def boxes(name,bs,m):
    v=[];f=[]
    for x,y,z,a,b,c in bs:
        i=len(v);v+=[(x+sx*a/2,y+sy*b/2,z+sz*c) for sz in(0,1) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
        f+=[tuple(i+j for j in q) for q in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.materials.append(m);o=new(bpy.data.objects.new(name,me));o.parent=city
B={i:[] for i in range(6)};roof=[];walk=[];lines=[];cars={0:[],1:[],2:[]};trees=[]
Y0,Y1=-420,1300
for ix in range(-9,9):
    for iy in range(int(Y0/46),int(Y1/46)):
        x0=ix*46+23;y0=iy*46;walk.append((x0,y0,0,34,34,.25))
        for a in(-1,1):
            for b in(-1,1):
                cxx,cy=x0+a*8.2,y0+b*8.2;h=random.choice([9,12,16,20,26,34])*random.uniform(.85,1.2)
                if ix in(-1,0): h=min(h,17)
                elif random.random()<.12:h*=1.9
                if random.random()<.1: 
                    trees+=[(cxx+random.uniform(-5,5),cy+random.uniform(-5,5)) for _ in range(5)];continue
                B[random.randrange(6)].append((cxx,cy,.2,15.2,15.2,h));roof+=[(cxx,cy,h+.2,15.8,15.8,.6),(cxx+random.uniform(-4,4),cy+random.uniform(-4,4),h+.8,3.5,3,2)]
        for k in range(4): trees.append((x0+random.choice([-16,16]),y0+random.uniform(-15,15)))
        X=ix*46
        for k in range(5): lines.append((X,y0-20+k*9.2,.03,.3,4,.02))
        for k in range(3): cars[random.randrange(3)]+=(lambda q,p:[(q,p,.4,1.9,4.4,.9),(q,p+.2,1.3,1.6,2.3,.6)])(X+random.choice([-3,3]),y0+random.uniform(-20,20))
for i in B: boxes('b%d'%i,B[i],fac[i])
boxes('roof',roof,flat('roof',(.38,.35,.32)));boxes('walk',walk,flat('walk',(.45,.43,.40)));boxes('lines',lines,flat('ln',(.85,.82,.7)))
boxes('ground',[(0,400,-1,3000,4000,1)],flat('road',(.09,.09,.10)))
for i,c in enumerate([(.65,.06,.04),(.8,.8,.8),(.07,.2,.5)]): boxes('car%d'%i,cars[i],flat('car%d'%i,c))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1);tm=bpy.context.object.data
for v in tm.vertices: v.co*=random.uniform(.82,1.15)
tm.materials.append(flat('leaf',(.09,.22,.045)));bpy.data.objects.remove(bpy.context.object)
for x,y in trees:
    if abs(x)>260: continue
    o=new(bpy.data.objects.new('t',tm));s=random.uniform(2,3.4);o.location=(x,y,s*1.1);o.scale=(s,s,s*1.15);o.parent=city
# Dave root
ALT=34;root=new(bpy.data.objects.new('Root',None));arm.parent=root
hb=arm.data.bones['head'];hp=hb.head_local.copy();piv=new(bpy.data.objects.new('Piv',None));arm.parent=piv;arm.location=-hp;piv.parent=root
def rot(b,ax,deg):
    p=arm.pose.bones[b];p.rotation_mode='QUATERNION';r=arm.data.bones[b].matrix_local.to_3x3();R3=Matrix.Rotation(math.radians(deg),3,ax);return p,r,R3
def pose(b,*rs):
    p,r,M=rot(b,'X',0)
    for ax,d in rs: M=Matrix.Rotation(math.radians(d),3,ax)@M
    p.rotation_quaternion=(r.inverted()@M@r).to_quaternion()
# mug + coffee
mugm,b=mat('mug',(.85,.84,.8),.18,Coat_Weight=.6);cof,b=mat('coffee',(.10,.035,.012),.06,Coat_Weight=1.)
prof=[(0,0),(.036,0),(.041,.004),(.042,.095),(.040,.098),(.038,.095),(.037,.008),(0,.006)];seg=40
v=[(r*math.cos(a),r*math.sin(a),z-.05) for r,z in prof for a in[2*math.pi*i/seg for i in range(seg)]]
f=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(prof)-1) for i in range(seg)]
me=bpy.data.meshes.new('mug');me.from_pydata(v,[],f);me.shade_smooth();me.materials.append(mugm);mug=new(bpy.data.objects.new('Mug',me))
bpy.ops.mesh.primitive_torus_add(major_radius=.027,minor_radius=.0065,location=(.047,0,0),rotation=(math.pi/2,0,0));h=bpy.context.object;h.data.shade_smooth();h.data.materials.append(mugm);h.parent=mug
mb=bpy.data.metaballs.new('cof');mb.resolution=.008;mb.render_resolution=.006;mb.threshold=.2;mb.materials.append(cof);mo=new(bpy.data.objects.new('Cof',mb));els=[mb.elements.new() for _ in range(26)]
cam=new(bpy.data.objects.new('c',bpy.data.cameras.new('c')));sc.camera=cam;cam.data.lens=31;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=5.6;cam.data.dof.focus_object=D['eyes'][0]
SPEED=62;sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.45
for f in(0,200): city.location=(3,-150+SPEED*f/FPS,-ALT);city.keyframe_insert('location',frame=f)
for layer in city.animation_data.action.layers:
    for st in layer.strips:
        for cb in st.channelbags:
            for fc in cb.fcurves:
                for k in fc.keyframe_points:k.interpolation='LINEAR'
def sn(t,fq,ph=0): return math.sin(2*math.pi*(fq*t+ph))
for fr in frames:
    t=fr/FPS;sc.frame_set(fr)
    root.location=(.03*sn(t,.7),0,.035*sn(t,.9,.2));piv.rotation_euler=(math.radians(52+4*sn(t,.8)),math.radians(9*sn(t,.45,.1)),math.radians(-10+7*sn(t,.5)))
    pose('neck02',('X',-16));pose('neck03',('X',-15));pose('head',('X',-22+3*sn(t,3.1)),('Z',9*sn(t,.6,.35)),('Y',5*sn(t,.9)))
    for s,sg,ph in(('L',1,0),('R',-1,.43)):
        pose('upperarm01.'+s,('Y',-sg*(62+24*sn(t,1.5,ph))),('X',-22+30*sn(t,1.5,ph+.25)))
        pose('lowerarm01.'+s,('Z',sg*(18+16*sn(t,1.9,ph))),('X',-25+18*sn(t,1.9,ph+.1)))
        pose('wrist.'+s,('Y',-sg*14*sn(t,3,ph)))
        for k in range(1,6): pose('finger%d-1.%s'%(k,s),('Y',sg*(6+7*sn(t,2.4,k*.1))))
        pose('upperleg01.'+s,('X',5+20*sn(t,1.6,ph)),('Y',-sg*9));pose('lowerleg01.'+s,('X',32+18*sn(t,1.6,ph+.2)))
    # scream with a gulp in the middle
    m=.92+.08*sn(t,7);bl=max(0,1-abs(t-1.95)/.10)
    express(D,mouth_open=m*1.25,mouth_upward_retraction=.45,mouth_retraction=.35,mouth_depression=.3,eye_left_opened_up=2*(1-bl),eye_right_opened_up=2*(1-bl),eye_left_closure=bl,eye_right_closure=bl,eyebrows_left_up=.8,eyebrows_right_up=.8,eyebrows_left_inner_up=1.7,eyebrows_right_inner_up=1.7)
    for o in bpy.data.objects:
        if o.name.endswith('Wind'): o.location=(.25*sn(t,2.3),.9*t*2.2,.2*sn(t,1.7))
    bpy.context.view_layer.update()
    HM=(arm.matrix_world@arm.pose.bones['head'].matrix@hb.matrix_local.inverted()).to_3x3()
    wd=HM.inverted()@Vector((0,1,.12));style(D,t,wd,.8)
    mp0=Vector((.33-.03*t,-.22-.05*t,.16+.05*sn(t,.6)));mug.location=mp0;mug.rotation_euler=(1.9+t*2.1,.5+t*1.3,t*.8)
    ax=(mug.rotation_euler.to_matrix()@Vector((0,0,1)));rg=random.Random(5)
    for i,e in enumerate(els):
        u=i/len(els);j=[rg.uniform(-1,1) for _ in range(4)]
        q=mp0+ax*.05*(1-u)+Vector((.10*u+.05*sn(t,1.1,u*1.3)*u+.03*j[0]*u,.62*u+.02*j[1],.08*u+.05*sn(t,1.5,u*1.7+.3)*u+.035*j[2]*u));e.co=q;e.radius=.034*(1-.62*u)*(1+.35*j[3])
    cam.location=(.22-.05*t+.008*sn(t,2.7),-1.42+.05*t,.30+.008*sn(t,3.3,.3));tg=Vector((.015,0,-.02+.006*sn(t,2.9)))
    cam.rotation_euler=(tg-cam.location).to_track_quat('-Z','Y').to_euler();cam.rotation_euler.rotate_axis('Z',math.radians(5*sn(t,.35)))
    bpy.context.view_layer.update()
    for e in D['eyes']:
        g=.16*max(0,min(1,(t-1.2)/.12))*max(0,min(1,(2.7-t)/.12));d=HM.inverted()@(cam.location.lerp(mug.matrix_world.translation+Vector((0,-.9,0)),g*2)-e.matrix_world.translation);e.rotation_euler=(-d).to_track_quat('Y','Z').to_euler()
    sc.render.filepath=f'{out}/{fr:04d}.png';t0=time.time();bpy.ops.render.render(write_still=True);print('F',fr,round(time.time()-t0,1),flush=True)
