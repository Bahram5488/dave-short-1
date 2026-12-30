from model import *
import model
R={}
def setup():
    clear();FOG['g']=foggroup();materials();S=bpy.context.scene;R['S']=S
    S.render.engine='CYCLES';c=S.cycles;c.samples=28;c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.max_bounces=5;c.diffuse_bounces=2;c.glossy_bounces=2;c.transmission_bounces=5;c.transparent_max_bounces=10;c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=3
    S.render.use_persistent_data=True;S.render.resolution_x=720;S.render.resolution_y=1280;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Punchy';S.view_settings.exposure=.3
    w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links;N.clear()
    o=N.new('ShaderNodeOutputWorld');b=N.new('ShaderNodeBackground');tc=N.new('ShaderNodeTexCoord');sx=N.new('ShaderNodeSeparateXYZ');r=ramp(N)
    L.new(tc.outputs['Generated'],sx.inputs[0]);L.new(maprange(N,L,sx.outputs[2]),r.inputs[0]);L.new(r.outputs[0],b.inputs[0]);L.new(b.outputs[0],o.inputs[0])
    lp=N.new('ShaderNodeLightPath');m=N.new('ShaderNodeMapRange');L.new(lp.outputs['Is Camera Ray'],m.inputs[0]);m.inputs[3].default_value=1.5;m.inputs[4].default_value=1;L.new(m.outputs[0],b.inputs[1])
    # sun = spot with animated caustic gobo
    def light(n,t,p,tgt,e,col,size):
        l=bpy.data.lights.new(n,t);l.energy=e;l.color=col;ob=bpy.data.objects.new(n,l);S.collection.objects.link(ob);ob.location=p
        ob.rotation_euler=(Vector(tgt)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        if t=='AREA':l.size=size
        else:l.shadow_soft_size=size
        R[n]=ob;return l
    k=light('key','SPOT',(-3,-6,15),(0,0,0),11000,(1,.9,.72),.12);k.spot_size=1.6;k.spot_blend=.6
    k.use_nodes=True;N=k.node_tree.nodes;L=k.node_tree.links;e=next(n for n in N if n.type=='EMISSION')
    tc=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeVectorMath');mp.operation='SCALE';mp.inputs[3].default_value=16;L.new(tc.outputs['Normal'],mp.inputs[0])
    nz=N.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.2;L.new(mp.outputs[0],nz.inputs['Vector'])
    ad=N.new('ShaderNodeVectorMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=(.6,)*3;L.new(nz.outputs['Color'],ad.inputs[0]);L.new(mp.outputs[0],ad.inputs[2])
    v=N.new('ShaderNodeTexVoronoi');v.voronoi_dimensions='4D';v.feature='SMOOTH_F1';v.inputs['Scale'].default_value=1.3;L.new(ad.outputs[0],v.inputs['Vector']);R['cau']=v
    p=N.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=3;L.new(v.outputs['Distance'],p.inputs[0])
    q=N.new('ShaderNodeMath');q.operation='MULTIPLY_ADD';q.inputs[1].default_value=5;q.inputs[2].default_value=.45;L.new(p.outputs[0],q.inputs[0]);L.new(q.outputs[0],e.inputs[1])
    light('fill','AREA',(5,-7,3),(0,0,.5),260,(.6,.9,1),5);light('rim','AREA',(-3,6,5),(0,0,.5),700,(.4,.9,1),4)
    light('flash','POINT',(0,0,-50),(0,0,0),0,(1,.6,.3),.1)
    cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);S.collection.objects.link(co);S.camera=co;cam.dof.use_dof=True;cam.sensor_fit='VERTICAL';cam.sensor_width=36;cam.sensor_height=36;R['cam']=co
def cam(p,tgt,lens=50,f=None,fs=.12,roll=0):
    c=R['cam'];c.location=p;q=(Vector(tgt)-Vector(p)).to_track_quat('-Z','Y');c.rotation_euler=(q@Euler((0,0,roll)).to_quaternion()).to_euler()
    c.data.lens=lens;c.data.dof.focus_distance=f or (Vector(tgt)-Vector(p)).length;c.data.dof.aperture_fstop=fs*2
def shoot(path):
    R['S'].render.filepath=path;bpy.ops.render.render(write_still=True)
def join_env(E):
    """merge all static scenery into one object per material"""
    by={}
    for o in list(bpy.data.objects):
        if o.type=='MESH' and o.parent==E:
            by.setdefault(o.data.materials[0].name,[]).append(o)
    bpy.context.view_layer.update()
    for mn,os in by.items():
        V=[];F=[];b=0
        for o in os:
            me=o.data;n=len(me.vertices);v=np.empty(n*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);w=np.array(o.matrix_world)
            V.append(v@w[:3,:3].T+w[:3,3]);F+=[tuple(b+i for i in p.vertices) for p in me.polygons];b+=n
        mesh('env_'+mn,np.concatenate(V),F,bpy.data.materials[mn])
        for o in os: bpy.data.objects.remove(o)
def fast(res=(540,960),spp=8):
    S=R['S'];c=S.cycles;c.samples=spp;c.use_adaptive_sampling=False;c.diffuse_bounces=1;c.glossy_bounces=1;c.max_bounces=4;c.transmission_bounces=3
    S.render.resolution_x,S.render.resolution_y=res
    for m in M.values():
        for n in m.node_tree.nodes:
            if n.type=='TEX_NOISE': n.inputs['Detail'].default_value=2
