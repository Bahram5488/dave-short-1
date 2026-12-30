"""Shared materials, geometry helpers and render loop. Scene scripts take: OUTDIR WIDTH SAMPLES FRAMES(e.g. 1,80 or 1-192:2) [THREADS]"""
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
def sm(a,b,x): t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
R=S.render; R.engine='CYCLES'; R.resolution_x=W; R.resolution_y=W*16//9; R.use_persistent_data=True
if TH: R.threads_mode='FIXED'; R.threads=TH
C=S.cycles; C.device='CPU'; C.samples=SPP; C.use_adaptive_sampling=True; C.adaptive_threshold=.03; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'
C.max_bounces=6; C.diffuse_bounces=3; C.glossy_bounces=3; C.transparent_max_bounces=12; C.volume_bounces=0; C.sample_clamp_indirect=4; C.caustics_reflective=C.caustics_refractive=False
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.35; R.image_settings.file_format='PNG'
def frames(s):
    for p in s.split(','):
        if '-' in p: a,b=p.split('-'); b,_,st=b.partition(':'); yield from range(int(a),int(b)+1,int(st or 1))
        else: yield int(p)
def run(setup):
    os.makedirs(out,exist_ok=True)
    for f in frames(FR):
        fn=os.path.abspath(f'{out}/{f:04d}.png')
        if os.path.exists(fn): continue
        setup(f); C.seed=f; R.filepath=fn[:-4]+'.tmp.png'; t=time.time(); bpy.ops.render.render(write_still=True); os.rename(R.filepath,fn); print('FRAME',f,round(time.time()-t,1),'s',flush=True)
