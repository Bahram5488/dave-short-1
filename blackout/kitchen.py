"""Blackout sample shot. Usage: python kitchen.py OUTDIR WIDTH SAMPLES FRAMES(e.g. 1,80 or 1-192:2) [THREADS]"""
import bpy, sys, math, random, time, os
from mathutils import Vector
out, W, SPP, FR = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
TH = int(sys.argv[5]) if len(sys.argv) > 5 else 0
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; D = bpy.data; FPS = 24; END = 192

# ---------- materials ----------
def mat(name, col=(.8,.8,.8), rough=.5, metal=0, bump=0, bscale=60, var=0, vscale=6, **kw):
    m = D.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (*col,1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for k,v in kw.items(): b.inputs[k.replace('_',' ')].default_value = v
    g = n.new('ShaderNodeNewGeometry')
    def noise(sc, det=6):
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = det
        l.new(g.outputs['Position'], t.inputs['Vector']); return t
    if bump:
        t = noise(bscale); u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .004
        l.new(t.outputs[0], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
    if var:
        t = noise(vscale); r = n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.3; r.inputs['From Max'].default_value=.7
        r.inputs['To Min'].default_value = max(.03, rough-var); r.inputs['To Max'].default_value = min(1, rough+var)
        l.new(t.outputs[0], r.inputs['Value']); l.new(r.outputs[0], b.inputs['Roughness'])
    return m
def wood(name, dark, light, axis='X', rough=.38, plank=0):
    m = mat(name, light, rough); n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    g = n.new('ShaderNodeNewGeometry'); mp = n.new('ShaderNodeMapping'); l.new(g.outputs['Position'], mp.inputs[0])
    mp.inputs['Scale'].default_value = (1.2,16,16) if axis=='X' else ((16,1.2,16) if axis=='Y' else (16,16,1.2))
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2.2; t.inputs['Detail'].default_value=9; t.inputs['Distortion'].default_value=.7
    l.new(mp.outputs[0], t.inputs['Vector']); r = n.new('ShaderNodeValToRGB'); l.new(t.outputs[0], r.inputs[0])
    r.color_ramp.elements[0].position=.32; r.color_ramp.elements[0].color=(*dark,1); r.color_ramp.elements[1].position=.68; r.color_ramp.elements[1].color=(*light,1)
    col = r.outputs[0]; h = t.outputs[0]
    if plank:
        k = n.new('ShaderNodeTexBrick'); mp2 = n.new('ShaderNodeMapping'); l.new(g.outputs['Position'], mp2.inputs[0]); mp2.inputs['Rotation'].default_value=(0,0,math.pi/2)
        l.new(mp2.outputs[0], k.inputs['Vector']); k.inputs['Scale'].default_value=1; k.inputs['Brick Width'].default_value=1.3; k.inputs['Row Height'].default_value=plank
        k.inputs['Mortar Size'].default_value=.0025; k.inputs['Color1'].default_value=(1,1,1,1); k.inputs['Color2'].default_value=(.5,.47,.43,1); k.inputs['Mortar'].default_value=(.03,.02,.02,1)
        x = n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1
        l.new(col, x.inputs[6]); l.new(k.outputs[0], x.inputs[7]); col = x.outputs[2]
    l.new(col, b.inputs['Base Color']); u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.25; u.inputs['Distance'].default_value=.002
    l.new(h, u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal']); return m
def emis(name, col, s):
    m = D.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear()
    e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=s
    o=n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0],o.inputs[0]); return m, e.inputs[1]
wall = mat('wall',(.60,.55,.47),.85,bump=.35,bscale=90); ceil = mat('ceil',(.7,.68,.64),.9,bump=.2)
floor = wood('floor',(.10,.05,.025),(.32,.18,.09),'Y',.34,.14); table = wood('table',(.13,.06,.03),(.42,.23,.11),'X',.3)
cab = mat('cab',(.045,.085,.085),.42,var=.1,bump=.05); stone = mat('stone',(.55,.53,.5),.18,var=.1)
frame = mat('frame',(.72,.7,.65),.4,bump=.08); steel = mat('steel',(.55,.56,.58),.26,1,var=.08); brass = mat('brass',(.75,.5,.2),.25,1,var=.08)
black = mat('black',(.012,.012,.014),.32,var=.08); ceramic = mat('ceramic',(.78,.74,.66),.16,var=.05,Coat_Weight=.4); coffee = mat('coffee',(.02,.008,.003),.04)
leaf = mat('leaf',(.05,.16,.035),.4,Subsurface_Weight=.1); terra = mat('terra',(.42,.16,.08),.8,bump=.3); paper = mat('paper',(.7,.66,.56),.8); cover = mat('cover',(.28,.035,.03),.55,bump=.1,bscale=300)
apple = mat('apple',(.45,.03,.02),.22,var=.08); tile = mat('tile',(.62,.63,.6),.14,var=.06)
fridge = mat('fridge',(.5,.52,.53),.3,.85,var=.07)
def mixglass():
    m = D.materials.new('pane'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; n.clear()
    t=n.new('ShaderNodeBsdfTransparent'); g=n.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.02; f=n.new('ShaderNodeFresnel'); x=n.new('ShaderNodeMixShader'); o=n.new('ShaderNodeOutputMaterial')
    l.new(f.outputs[0],x.inputs[0]); l.new(t.outputs[0],x.inputs[1]); l.new(g.outputs[0],x.inputs[2]); l.new(x.outputs[0],o.inputs[0]); return m
pane = mixglass()
def cloth():
    m=D.materials.new('sheer'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; n.clear()
    t=n.new('ShaderNodeBsdfTranslucent'); d=n.new('ShaderNodeBsdfDiffuse'); p=n.new('ShaderNodeBsdfTransparent')
    for q in (t,d): q.inputs[0].default_value=(.75,.72,.66,1)
    a=n.new('ShaderNodeMixShader'); a.inputs[0].default_value=.5; b=n.new('ShaderNodeMixShader'); b.inputs[0].default_value=.22; o=n.new('ShaderNodeOutputMaterial')
    l.new(t.outputs[0],a.inputs[1]); l.new(d.outputs[0],a.inputs[2]); l.new(a.outputs[0],b.inputs[1]); l.new(p.outputs[0],b.inputs[2]); l.new(b.outputs[0],o.inputs[0]); return m
sheer = cloth()

# ---------- geometry ----------
def fin(o, m, bev=0, smooth=False):
    o.data.materials.append(m)
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3
    if smooth: o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    return o
def box(x0,x1,y0,y1,z0,z1,m,bev=.004,rot=0):
    v=[(sx,sy,sz) for sx in(-.5,.5) for sy in(-.5,.5) for sz in(-.5,.5)]
    d=(x1-x0,y1-y0,z1-z0); me=D.meshes.new('box'); me.from_pydata([tuple(a*b for a,b in zip(p,d)) for p in v],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    o=D.objects.new('box',me); S.collection.objects.link(o); o.location=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2); o.rotation_euler[2]=rot; return fin(o,m,bev)
def lathe(prof, loc, m, n=64, sub=0):
    vs=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for r,z in prof for i in range(n)]
    fs=[(a*n+i,a*n+(i+1)%n,(a+1)*n+(i+1)%n,(a+1)*n+i) for a in range(len(prof)-1) for i in range(n)]
    me=D.meshes.new('l'); me.from_pydata(vs,[],fs); o=D.objects.new('l',me); S.collection.objects.link(o); o.location=loc
    return fin(o,m,0,True)
def tube(pts, r, m, cyc=False):
    c=D.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=6; s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1); s.use_cyclic_u=cyc
    for b,p in zip(s.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type='AUTO'
    o=D.objects.new('t',c); S.collection.objects.link(o); c.materials.append(m); return o
X,Y0,Y1,Z=1.75,-3.2,2.0,2.7; wx,wz0,wz1=.72,1.12,2.32
box(-X,X,Y0,Y1,-.1,0,floor,0); box(-X-.2,X+.2,Y0,Y1+.2,Z,Z+.1,ceil,0)
box(-X-.2,-X,Y0,Y1+.2,0,Z,wall,0); box(X,X+.2,Y0,Y1+.2,0,Z,wall,0); box(-X-.2,X+.2,Y0-.2,Y0,0,Z,wall,0)
box(-X,-wx,Y1,Y1+.2,0,Z,wall,0); box(wx,X,Y1,Y1+.2,0,Z,wall,0); box(-wx,wx,Y1,Y1+.2,0,wz0,wall,0); box(-wx,wx,Y1,Y1+.2,wz1,Z,wall,0)
f=.05
for a in ((-wx,-wx+f),(wx-f,wx),(-f/2,f/2)): box(*a,Y1+.06,Y1+.12,wz0,wz1,frame,.005)
for a in ((wz0,wz0+f),(wz1-f,wz1),(1.86,1.89)): box(-wx,wx,Y1+.065,Y1+.115,*a,frame,.005)
box(-wx-.06,wx+.06,Y1-.05,Y1+.06,wz0-.035,wz0,frame,.006); box(-wx,wx,Y1+.088,Y1+.092,wz0,wz1,pane,0)
# tiles under window
for i in range(24):
    for j in range(1):
        x=-X+.146*i; box(x+.002,min(x+.144,X),Y1-.012,Y1,.93,1.075,tile,.003)
# base cabinets + worktop
box(-X,.92,1.42,Y1,.1,.88,cab,0); box(-X,.92,1.48,Y1,0,.1,black,0); box(-X,.93,1.38,Y1,.88,.92,stone,.006)
for i in range(5):
    x=-X+.534*i; box(x+.006,x+.528,1.40,1.42,.115,.70,cab,.004); box(x+.05,x+.484,1.394,1.402,.16,.655,cab,.006); box(x+.006,x+.528,1.40,1.42,.712,.87,cab,.004)
    tube([(x+.2,1.375,.79),(x+.267,1.37,.79),(x+.334,1.375,.79)],.005,brass)
# tap, jars, kettle, plant, clock
tube([(.05,1.86,.92),(.05,1.86,1.16),(.05,1.80,1.22),(.05,1.70,1.19),(.05,1.69,1.13)],.012,steel)
lathe([(0,0),(.09,0),(.1,.02),(.095,.12),(.065,.19),(.02,.205),(.02,.225),(0,.23)],(-.52,1.68,.92),steel); tube([(-.6,1.68,1.08),(-.58,1.68,1.2),(-.46,1.68,1.2),(-.44,1.68,1.08)],.008,black)
for x,h,m in ((.36,.17,ceramic),(.49,.13,terra)): lathe([(0,0),(.048,0),(.052,.01),(.052,h),(.04,h+.012),(.04,h+.03),(0,h+.034)],(x,1.78,.92),m)
lathe([(0,0),(.06,0),(.085,.14),(.09,.15),(.08,.15),(.075,.13),(0,.13)],(-.98,1.74,.92),terra)
for k in range(34):
    a=random.uniform(0,6.28); L=random.uniform(.12,.3); up=random.uniform(.1,.34); w=.028; b=Vector((-.98,1.74,1.04)); d=Vector((math.cos(a),math.sin(a)*.6,0)); s=Vector((-d.y,d.x,0)).normalized()
    vs=[];N=7
    for i in range(N+1):
        t=i/N; p=b+d*L*t+Vector((0,0,up*math.sin(t*2.1))); q=s*w*math.sin(math.pi*min(1,t*.96+.03)); vs+=[p-q,p+Vector((0,0,-.006)),p+q]
    fs=[(3*i+j,3*i+j+1,3*i+j+4,3*i+j+3) for i in range(N) for j in(0,1)]
    me=D.meshes.new('leaf'); me.from_pydata(vs,[],fs); o=D.objects.new('leaf',me); S.collection.objects.link(o); fin(o,leaf,0,True)
box(.62,.86,1.66,1.80,.92,1.03,black,.012); led,LED=emis('led',(1,.09,.02),6)
tc=D.curves.new('clk','FONT'); tc.body='9:47'; tc.size=.082; tc.align_x='CENTER'; tc.align_y='CENTER'; tc.extrude=.0005; to=D.objects.new('clk',tc); S.collection.objects.link(to); to.location=(.74,1.657,.973); to.rotation_euler=(math.pi/2,0,0); tc.materials.append(led)
# fridge
box(.98,X-.02,1.3,Y1,.03,.72,fridge,.012); box(.98,X-.02,1.3,Y1,.73,1.86,fridge,.012)
tube([(1.05,1.27,.85),(1.05,1.25,.9),(1.05,1.25,1.5),(1.05,1.27,1.55)],.011,steel)
# shelf on left wall side of window
for x in(-1.72,): box(x,-.86,1.76,Y1,1.72,1.75,table,.004)
for i in range(4): lathe([(0,0),(.03,0),(.036,.02),(.04,.1),(.036,.1),(.032,.02),(0,.015)],(-1.22+.1*i,1.86,1.75),ceramic)
# table + chair + props
T=.75; ty=.12
lathe([(0,T-.035),(.50,T-.035),(.515,T-.022),(.515,T-.008),(.505,T),(0,T)],(0,ty,0),table,128); lathe([(0,T-.035),(.05,T-.035),(.04,.4),(.06,.08),(.27,.03),(.28,0),(0,0)],(0,ty,0),black)
def chair(x,y,r):
    e=D.objects.new('e',None); S.collection.objects.link(e); parts=[box(-.21,.21,-.2,.2,.43,.46,table,.012)]
    for a in(-.18,.18):
        parts+=[tube([(a,-.17,.44),(a*1.1,-.19,0)],.015,table),tube([(a*1.1,.2,0),(a,.18,.45),(a,.23,.9)],.016,table)]
    parts+=[box(-.2,.2,.2,.225,.74,.88,table,.01),box(-.18,.18,.19,.21,.58,.64,table,.008)]
    for p in parts: p.parent=e
    e.location=(x,y,0); e.rotation_euler[2]=r
chair(-.62,.62,.7); chair(.72,.5,-.9)
mx,my=.10,ty-.16
lathe([(0,0),(.034,0),(.039,.006),(.041,.09),(.0395,.093),(.037,.09),(.035,.01),(0,.008)],(mx,my,T),ceramic); lathe([(0,.074),(.0366,.074)],(mx,my,T),coffee)
tube([(mx+.039,my,T+.075),(mx+.068,my,T+.068),(mx+.066,my,T+.035),(mx+.038,my,T+.022)],.0055,ceramic)
lathe([(0,.004),(.05,.004),(.085,.016),(.086,.013),(.05,0),(0,0)],(mx,my,T-.001),ceramic)
for i,(m,h,r) in enumerate(((cover,.024,.3),(paper,.018,.12))): box(-.33,-.14,ty-.18,ty+.08,T+.024*i,T+.024*i+h,m,.003,r)
box(.24,.315,ty-.2,ty-.045,T,T+.009,black,.004,-.35); ph,PH=emis('phone',(.55,.7,1),1.2); box(.244,.311,ty-.196,ty-.049,T+.0091,T+.0095,ph,0,-.35)
lathe([(0,.004),(.09,.004),(.15,.06),(.153,.058),(.095,0),(0,0)],(-.02,ty+.22,T),terra)
for x,y,z in((-.06,.2,.05),(.03,.25,.052),(-.01,.17,.055),(.0,.22,.1)): lathe([(.004,.026),(.018,.034),(.034,.02),(.037,0),(.028,-.026),(.012,-.034),(0,-.03)],(x,ty+y,T+z),apple,32)
# pendant
pz=1.66
lathe([(.022,.17),(.03,.16),(.05,.15),(.12,.10),(.165,.03),(.17,0),(.166,0),(.16,.03),(.116,.095),(.048,.143),(.0,.15)],(0,ty,pz),black).modifiers.new('s','SUBSURF').render_levels=2; tube([(0,ty,pz+.17),(0,ty,2.2),(0,ty,Z)],.0035,black)
bm,BULB=emis('bulb',(1,.62,.28),45); lathe([(0,-.035),(.018,-.03),(.029,-.01),(.029,.01),(.016,.04),(.012,.06)],(0,ty,pz+.06),bm,32)
pl=D.lights.new('pend','POINT'); pl.color=(1,.66,.36); pl.shadow_soft_size=.03; po=D.objects.new('pend',pl); S.collection.objects.link(po); po.location=(0,ty,pz-.0)
# curtains
def curtain(x0,x1):
    n=140; vs=[];ph=random.random()*6
    for k in range(13):
        z=2.42-k*(2.42-1.0)/12; s=1-.12*math.sin(math.pi*k/12)
        for i in range(n+1):
            u=i/n; vs.append((x0+(x1-x0)*u*s+(0 if x0<0 else (x1-x0)*(1-s)),1.93+.028*math.sin(u*46+ph+.3*math.sin(k*.4))+.008*math.sin(u*97+k*.5),z))
    fs=[(k*(n+1)+i,k*(n+1)+i+1,(k+1)*(n+1)+i+1,(k+1)*(n+1)+i) for k in range(12) for i in range(n)]
    me=D.meshes.new('c'); me.from_pydata(vs,[],fs); o=D.objects.new('c',me); S.collection.objects.link(o); fin(o,sheer,0,True)
curtain(-.9,-.5); curtain(.5,.9); tube([(-1,1.93,2.43),(0,1.93,2.43),(1,1.93,2.43)],.009,brass)
# city
def citymat():
    m=D.materials.new('city'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; b=n['Principled BSDF']; b.inputs['Base Color'].default_value=(.05,.055,.07,1); b.inputs['Roughness'].default_value=.7
    def M(op,a,c=None):
        q=n.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,c)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: l.new(v,q.inputs[i])
        return q.outputs[0]
    g=n.new('ShaderNodeNewGeometry'); s=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'],s.inputs[0]); oi=n.new('ShaderNodeObjectInfo')
    h=M('DIVIDE',M('ADD',s.outputs[0],s.outputs[1]),1.9); v=M('DIVIDE',s.outputs[2],3.0)
    msk=M('MULTIPLY',M('MULTIPLY',M('GREATER_THAN',M('FRACT',h),.22),M('LESS_THAN',M('FRACT',h),.78)),M('MULTIPLY',M('GREATER_THAN',M('FRACT',v),.28),M('LESS_THAN',M('FRACT',v),.78)))
    c=n.new('ShaderNodeCombineXYZ'); l.new(M('FLOOR',h),c.inputs[0]); l.new(M('FLOOR',v),c.inputs[1]); l.new(oi.outputs['Random'],c.inputs[2]); w=n.new('ShaderNodeTexWhiteNoise'); l.new(c.outputs[0],w.inputs[0])
    wave=n.new('ShaderNodeValue'); order=M('ADD',M('MULTIPLY',M('DIVIDE',M('SUBTRACT',s.outputs[1],60),380),.75),M('MULTIPLY',oi.outputs['Random'],.2))
    on=M('GREATER_THAN',M('SUBTRACT',1,order),wave.outputs[0]); lit=M('MULTIPLY',M('GREATER_THAN',w.outputs[0],.5),on)
    r=n.new('ShaderNodeValToRGB'); sp=n.new('ShaderNodeSeparateColor'); l.new(w.outputs[1],sp.inputs[0]); l.new(sp.outputs[0],r.inputs[0]); r.color_ramp.elements[0].color=(1,.45,.14,1); r.color_ramp.elements[1].color=(1,.78,.5,1); q=r.color_ramp.elements.new(.93); q.color=(.5,.75,1,1)
    l.new(r.outputs[0],b.inputs['Emission Color']); l.new(M('MULTIPLY',M('MULTIPLY',msk,lit),M('ADD',.5,M('MULTIPLY',sp.outputs[1],2.6))),b.inputs['Emission Strength'])
    return m,wave.outputs[0]
city,WAVE=citymat()
for y in range(70,420,18):
    x=-y*.32-15
    while x<y*.32+15:
        w=random.uniform(10,19); h=-26+y*.075+random.uniform(-6,7)+(random.random()<.16)*random.uniform(10,30)*(.4+y/420)
        box(x,x+w,y,y+random.uniform(9,13),-60,h,city,0); x+=w+random.uniform(2,8)
# moon light + sky
sun=D.lights.new('moon','SUN'); sun.color=(.56,.72,1); sun.angle=math.radians(.6); so=D.objects.new('moon',sun); S.collection.objects.link(so)
so.rotation_euler=Vector((-.20,-1,-.62)).to_track_quat('-Z','Y').to_euler()
wd=D.worlds.new('w'); S.world=wd; wd.use_nodes=True; n,l=wd.node_tree.nodes,wd.node_tree.links; bg=n['Background']
tx=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); l.new(tx.outputs['Generated'],sx.inputs[0]); rp=n.new('ShaderNodeValToRGB'); l.new(sx.outputs[2],rp.inputs[0])
rp.color_ramp.elements[0].color=(.055,.075,.13,1); rp.color_ramp.elements[1].color=(.004,.009,.026,1); rp.color_ramp.elements[1].position=.5; l.new(rp.outputs[0],bg.inputs[0]); SKY=bg.inputs[1]
fill=D.lights.new('fill','AREA'); fill.color=(.45,.62,1); fill.size=2.4; fo=D.objects.new('fill',fill); S.collection.objects.link(fo); fo.location=(-.6,-2.6,2.55); fo.rotation_euler=(.5,0,-.2); fo.visible_volume_scatter=False
# haze
hz=D.materials.new('haze'); hz.use_nodes=True; n=hz.node_tree.nodes; n.clear(); vs=n.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value=.10; vs.inputs['Anisotropy'].default_value=.45
o=n.new('ShaderNodeOutputMaterial'); hz.node_tree.links.new(vs.outputs[0],o.inputs['Volume']); box(-X+.001,X-.001,Y0+.001,Y1-.001,.001,Z-.001,hz,0)
# dust
de=D.objects.new('dust',None); S.collection.objects.link(de); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.0011); d0=bpy.context.object; dm=d0.data; dm.materials.append(paper)
for i in range(420):
    o=d0 if i==0 else D.objects.new('d',dm)
    if i: S.collection.objects.link(o)
    o.location=(random.uniform(-1.1,1.1),random.uniform(-.8,1.8),random.uniform(.7,2.3)); o.parent=de
# camera
cd=D.cameras.new('c'); cam=D.objects.new('c',cd); S.collection.objects.link(cam); S.camera=cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.lens=33; cd.dof.use_dof=True; cd.dof.aperture_fstop=2.2; cd.clip_start=.05; cd.clip_end=500

# ---------- animation (written per frame) ----------
def sm(a,b,x): t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def power(f):
    if f<56: return 1
    seq={56:.35,57:.9,58:.95,59:.12,60:.5,61:1,62:1,63:1,64:1,65:.9,66:.2,67:.7,68:.05,69:.55,70:.25,71:.06}
    return seq.get(f,0)
def setup(f):
    p=power(f); pl.energy=38*p; BULB.default_value=45*p**1.5+(.9*math.exp(-(f-72)/5) if f>=72 else 0)
    LED.default_value=6*(p>.15); PH.default_value=1.2
    WAVE.default_value=-.1+1.2*sm(76,122,f)*1.0 if f>=76 else -.1
    ad=sm(80,150,f); S.cycles.film_exposure=1+1.5*ad; sun.energy=1.2+4.2*ad; SKY.default_value=1; fill.energy=2.2*ad
    t=f/END; e=t*t*(3-2*t)*.6+t*.4; y=-2.45+.42*e; j=.004
    cam.location=(.10-.10*e+j*math.sin(f*.05),y,1.42+.03*e+j*math.sin(f*.071+1)); tgt=Vector((.0,1.0,1.17+.06*e)); d=tgt-cam.location
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cd.dof.focus_distance=2.2-.42*e+ .5*sm(80,125,f)
    de.location=(.02*math.sin(f*.02),-.0006*f,-.0005*f)
R=S.render; R.engine='CYCLES'; R.resolution_x=W; R.resolution_y=W*16//9; R.use_persistent_data=True
if TH: R.threads_mode='FIXED'; R.threads=TH
C=S.cycles; C.device='CPU'; C.samples=SPP; C.use_adaptive_sampling=True; C.adaptive_threshold=.03; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'
C.max_bounces=6; C.diffuse_bounces=3; C.glossy_bounces=3; C.transparent_max_bounces=12; C.volume_bounces=0; C.sample_clamp_indirect=4; C.caustics_reflective=C.caustics_refractive=False
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.35; R.image_settings.file_format='PNG'
exec(os.environ.get('TWEAK',''))
def frames(s):
    for p in s.split(','):
        if '-' in p: a,b=p.split('-'); b,_,st=b.partition(':'); yield from range(int(a),int(b)+1,int(st or 1))
        else: yield int(p)
os.makedirs(out,exist_ok=True)
for f in frames(FR):
    fn=os.path.abspath(f'{out}/{f:04d}.png')
    if os.path.exists(fn): continue
    setup(f); C.seed=f; R.filepath=fn[:-4]+'.tmp.png'; t=time.time(); bpy.ops.render.render(write_still=True); os.rename(R.filepath,fn); print('FRAME',f,round(time.time()-t,1),'s',flush=True)
