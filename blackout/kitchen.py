"""Scene 0: the kitchen loses power. Usage: python kitchen.py OUTDIR WIDTH SAMPLES FRAMES [THREADS]"""
from lib import *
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
run(setup)
