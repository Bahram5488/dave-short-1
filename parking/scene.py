"""The Last Parking Spot - world, action and cameras.
  python scene.py --start 0 --end 1439 --out frames        (existing frames are skipped, so it can be resumed)
Needs: pip install bpy numpy scikit-image"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
ap = argparse.ArgumentParser()
ap.add_argument("--start", type=int, default=0); ap.add_argument("--end", type=int, default=1439); ap.add_argument("--frames", default="")
ap.add_argument("--out", default="frames"); ap.add_argument("--width", type=int, default=720); ap.add_argument("--samples", type=int, default=12); ap.add_argument("--noblur", action="store_true")
A = ap.parse_args(); A.out = os.path.abspath(A.out)
bpy.ops.wm.read_factory_settings(use_empty=True)
from assets import *
FPS = 24; PI = math.pi; sc = bpy.context.scene
def n1(t, s): return noise.noise(Vector((t, s*17.31, s*3.7)))

# ================================================================= world
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; g = NT(w.node_tree); g.n.clear()
SUN_EL, SUN_AZ = math.radians(36), math.radians(228)            # low afternoon sun, behind-left of the hero camera
sky = g("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING"); sky.sun_disc = False; sky.sun_elevation = SUN_EL; sky.sun_rotation = SUN_AZ; sky.air_density = 1.; sky.aerosol_density = 1.4
gen = g("ShaderNodeTexCoord").outputs["Generated"]; gx, gy, gz = g.xyz(gen); zz = g.m("MAXIMUM", gz, .03)
cv = g("ShaderNodeCombineXYZ", {0: g.m("DIVIDE", gx, g.m("ADD", zz, .12)), 1: g.m("DIVIDE", gy, g.m("ADD", zz, .12)), 2: 0.}).outputs[0]
cl = g.m("MULTIPLY", g.ramp(g.noise(cv, .75, 10, .56), [(.50, (0,)*3), (.70, (1,)*3)]), g.m("MULTIPLY", gz, 6, True))
cc = g.mix(g.ramp(g.noise(cv, 1.9, 6), [(.35, (0,)*3), (.7, (1,)*3)]), (9.5, 9.3, 9.0, 1), (5.2, 5.6, 6.4, 1))
g.l.new(g("ShaderNodeBackground", {0: g.mix(g.m("MULTIPLY", cl, .8), sky.outputs[0], cc), 1: .115}).outputs[0], g("ShaderNodeOutputWorld").inputs[0])
SD = Vector((math.sin(SUN_AZ)*math.cos(SUN_EL), math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL)))
l = bpy.data.lights.new("sun", "SUN"); l.energy = 4.6; l.angle = .0095; l.color = (1, .90, .76); ob("sun", l, rot=(-SD).to_track_quat("-Z", "Y").to_euler())

def asphalt():
    m, g = new_mat("asphalt"); p = g.pos(); x, y, z = g.xyz(p)
    st = g("ShaderNodeTexVoronoi", {"Vector": p, "Scale": 85.}); s1 = g.xyz(st.outputs[1])[0]; big = g.noise(p, .22, 5); mid = g.noise(p, 1.6, 7, .65)
    c = g.ramp(s1, [(0, (.030, .030, .032)), (.75, (.075, .074, .072)), (1, (.21, .20, .19))]); c = g.mix(1, c, g.ramp(big, [(.3, (.72,)*3), (.7, (1.25, 1.22, 1.18))]), "MULTIPLY"); c = g.mix(1, c, g.ramp(mid, [(.25, (.72,)*3), (.7, (1.12,)*3)]), "MULTIPLY")
    warp = g("ShaderNodeVectorMath", {0: p, 1: g("ShaderNodeVectorMath", {0: g("ShaderNodeTexNoise", {"Vector": p, "Scale": 1.3, "Detail": 6.}).outputs[1], 1: (.9,)*3}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    ck = g("ShaderNodeTexVoronoi", {"Vector": warp, "Scale": .23}, feature="DISTANCE_TO_EDGE").outputs[0]; crack = g.m("MULTIPLY", g.step(ck, .0035, .004), g.step(.48, g.noise(p, .13, 2), .06))
    seal = g.m("MULTIPLY", g.step(ck, .014, .003), g.step(g.noise(p, .13, 2), .44, .04)); c = g.mix(g.m("MULTIPLY", seal, .8), c, (.012, .012, .013, 1)); c = g.mix(crack, c, (.008, .008, .008, 1))
    oil = g.m("MULTIPLY", g.ramp(g.noise(p, .75, 4), [(.60, (0,)*3), (.72, (1,)*3)]), .65); c = g.mix(oil, c, (.012, .011, .012, 1))
    h = g.m("ADD", g.m("SUBTRACT", g.m("MULTIPLY", st.outputs[0], -1.), g.m("MULTIPLY", crack, 4)), g.m("MULTIPLY", mid, .8))
    return out(m, g, pbsdf(g, col=c, rough=g.mix(oil, (.83,)*3+(1,), (.42,)*3+(1,)), nrm=g.bump(h, .55, .006)))
def worn_paint(name, col):
    m, g = new_mat(name); p = g.pos(); wear = g.ramp(g.noise(p, 9, 8, .72), [(.36, (0,)*3), (.47, (1,)*3)]); s = pbsdf(g, col=g.mix(g.noise(p, 2, 4), (*col, 1), tuple(c*.62 for c in col)+(1,)), rough=.7)
    return out(m, g, g("ShaderNodeMixShader", {0: g.m("MULTIPLY", wear, .93), 1: g("ShaderNodeBsdfTransparent").outputs[0], 2: s}).outputs[0])
def quad(name, x0, y0, x1, y1, z, mat): return ob(name, mesh(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat))
ASPH = asphalt(); GRASS = flat("grass", (.055, .085, .022), .95, var=.6, scale=1.5, bump=1., bscale=40); WHITE = worn_paint("line", (.72, .71, .66)); YELL = worn_paint("yel", (.74, .46, .03)); KERB = flat("kerb", (.36, .35, .33), .9, var=.35, scale=4, bump=.5, bscale=50)
quad("grass", -2800, -2800, 2800, 2800, -.10, GRASS); quad("ground", -35, -29, 35, 47, 0, ASPH); quad("east", 41, -29, 109, 47, 0, ASPH)
B = 2.6; g = Geo()
def bays(x0, n, y0, y1):
    for i in range(n+1): g.box((x0+i*B, (y0+y1)/2, .003), (.10, abs(y1-y0), .002), WHITE)
ROWS = [(-2.5, 2.5, 0), (2.7, 7.7, PI), (14.4, 19.4, 0), (19.6, 24.6, PI), (-14.6, -9.6, PI), (-19.8, -14.8, 0)]     # y0, y1, heading
NB = 12
for y0, y1, h in ROWS: bays(-NB*B-B/2, 2*NB+1, y0, y1); bays(75-NB*B-B/2, 2*NB+1, y0, y1)
for yy in (2.6, 19.5, -14.7): g.box((0, yy, .003), (NB*2*B+B, .10, .002), WHITE); g.box((75, yy, .003), (NB*2*B+B, .10, .002), WHITE)
for x0 in (0, 75):
    for i, yy in enumerate((-6.05, 11.05, -23.5)):
        for x in np.arange(-24, 25, 12.):                       # lane arrows
            s = 1 if i % 2 == 0 else -1; g.box((x0+x, yy, .003), (1.7, .16, .002), WHITE); g.add([(x0+x+s*.8, yy-.42, .004), (x0+x+s*1.8, yy, .004), (x0+x+s*.8, yy+.42, .004)], [(0, 1, 2)], WHITE)
for i in range(16): g.box((-6+i*.8, 28, .003), (.45, 6.5, .002), YELL if i % 2 else WHITE)
for x0, x1 in ((-35, 35), (41, 109)):                           # kerbs
    for yy in (-29, 47): g.box(((x0+x1)/2, yy, .05), (x1-x0, .16, .14), KERB, bev=.02)
    for xx in (x0, x1): g.box((xx, 9, .05), (.16, 76, .14), KERB, bev=.02)
ob("marks", g.build("marks"))

# --------------------------------------------------------------- greenery
def leaf_mat(name, a, b):
    m, g = new_mat(name); r = g("ShaderNodeAttribute", attribute_name="tint").outputs["Fac"]; c = g.mix(r, (*a, 1), (*b, 1))
    d = pbsdf(g, col=c, rough=.42); t = g("ShaderNodeBsdfTranslucent", {0: g.mix(1, c, (1.5, 1.7, .6, 1), "MULTIPLY")}).outputs[0]; return out(m, g, g("ShaderNodeMixShader", {0: .33, 1: d, 2: t}).outputs[0])
LEAF = leaf_mat("leaf", (.020, .050, .008), (.070, .125, .020)); HLEAF = leaf_mat("hleaf", (.014, .040, .008), (.040, .085, .016)); BARK = flat("bark", (.10, .075, .052), .92, var=.5, scale=9, bump=1., bscale=30)
def leaves(P, size, mat, name, up=.35):
    n = len(P); r = rng; d = r.normal(size=(n, 3)); d[:, 2] = np.abs(d[:, 2])*up+.1; d /= np.linalg.norm(d, axis=1, keepdims=True); a = np.cross(d, r.normal(size=(n, 3))); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(d, a); s = size*r.uniform(.6, 1.3, (n, 1))
    V = np.stack([P-a*s, P-b*s*.45+d*s*.12, P+a*s, P+b*s*.45+d*s*.12], 1).reshape(-1, 3); me = mesh(name, V, np.arange(4*n).reshape(-1, 4), mat, smooth_=False); me.attributes.new("tint", "FLOAT", "POINT").data.foreach_set("value", np.repeat(r.random(n), 4).astype(np.float32)); return me
def tree(seed):
    r = random.Random(seed); g = Geo(); tips = []
    def br(p, d, L, rad, lvl):
        pts, rr = [p], [rad]; q = p.copy(); dd = d.copy()
        for k in range(5): dd = (dd+Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.3, .6)))*.16).normalized(); q = q+dd*L/5; pts.append(q.copy()); rr.append(rad*(1-.11*(k+1)))
        g.tube(pts, rr, BARK, max(4, 9-lvl*2)); 
        if lvl >= 3: tips.extend(pts[2:]); return
        for k in range(4 if lvl else 6): i = r.randint(2, 5); a = r.random()*6.28; s = Vector((math.cos(a), math.sin(a), r.uniform(.1, .8))).normalized(); br(pts[i], (dd*.45+s*.8).normalized(), L*r.uniform(.55, .75), rr[i]*.6, lvl+1)
    br(Vector((0, 0, -.1)), Vector((0, 0, 1)), 3.0, .17, 0); T = np.array([t[:] for t in tips]); P = T[rng.integers(0, len(T), 17000)]+rng.normal(0, .24, (17000, 3)); return g.build("trunk"), leaves(P, .085, LEAF, "leaves")
TREES = [tree(s) for s in (1, 2, 3)]
def put_tree(x, y, s): t = TREES[random.randrange(3)]; rz = random.random()*6.28; [ob("t", m, loc=(x, y, 0), rot=(0, 0, rz), scale=s) for m in t]
HL, HH, HW = 2.0, 1.25, .8; u = rng.uniform(-1, 1, (11000, 3)); q = np.abs(u).argmax(1); u[np.arange(11000), q] = np.sign(u[np.arange(11000), q])*rng.uniform(.88, 1.04, 11000)
HEDGE = leaves(u*np.array((HL/2, HW/2, HH/2))+np.array((0, 0, HH/2)), .036, HLEAF, "hedge", .8); hg = Geo(); hg.box((0, 0, HH/2), (HL, HW*.82, HH*.9), flat("hcore", (.010, .016, .006), .95)); HCORE = hg.build("hcore")
hedges = []
def hedge(x, y, rz=0): hedges.append((x, y, [ob("h", m, loc=(x, y, 0), rot=(0, 0, rz+random.choice((0, PI)))) for m in (HEDGE, HCORE)]))
for x in np.arange(-34, 35, 2.): hedge(x, -30)
for y in np.arange(-28, 47, 2.): hedge(-36, y, PI/2); hedge(38, y, PI/2)
for i in range(46): tx = random.uniform(-75, 130); put_tree(tx, random.uniform(-52, -36) if not -12 < tx < 62 else random.uniform(-35, -33), random.uniform(.9, 1.5) if not -12 < tx < 62 else .55); put_tree(random.uniform(-62, -39), random.uniform(-40, 70), random.uniform(.9, 1.5)); put_tree(random.uniform(-80, 135), random.uniform(62, 90), random.uniform(1.1, 1.8))
for i in range(420): a_, d_ = random.uniform(-.75, .75), random.uniform(95, 900); put_tree(20+d_*math.sin(a_)*1.4, d_*math.cos(a_)+20, random.uniform(1.4, 2.4))
for y in (-24, -10, 4, 18): put_tree(38, y+random.uniform(-2, 2), .8)
TREEBAYS = {(0, -7), (1, -7), (0, 7), (1, 7), (2, -7), (3, 7), (4, -7), (4, 7)}
for r_, i in TREEBAYS: y0, y1, _ = ROWS[r_]; put_tree(i*B, (y0+y1)/2, .82); kg = Geo(); kg.box((i*B, (y0+y1)/2, .06), (2.3, 4.9, .14), KERB, bev=.03); kg.box((i*B, (y0+y1)/2, .09), (2.0, 4.6, .12), GRASS); ob("isl", kg.build("isl"))

# --------------------------------------------------------------- the shop
def text(s, loc, size, mat, rot=(PI/2, 0, 0), ext=.03, align="CENTER"):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = size; c.extrude = ext; c.bevel_depth = min(.008, ext*.3); c.align_x = align; c.align_y = "CENTER"; c.materials.append(mat); return ob("text", c, loc=loc, rot=rot)
m, gg = new_mat("brick"); p = gg.obj(); x, y, z = gg.xyz(p); bc = gg("ShaderNodeCombineXYZ", {0: gg.m("ADD", x, y), 1: z, 2: 0.}).outputs[0]
br_ = gg("ShaderNodeTexBrick", {"Vector": bc, "Color1": (.30, .115, .065, 1), "Color2": (.19, .070, .042, 1), "Mortar": (.32, .30, .27, 1), "Scale": 1., "Mortar Size": .006, "Brick Width": .225, "Row Height": .075}); BRICK = out(m, gg, pbsdf(gg, col=gg.mix(1, br_.outputs[0], gg.ramp(gg.noise(p, 1.1, 6), [(.3, (.7,)*3), (.7, (1.15,)*3)]), "MULTIPLY"), rough=.88, nrm=gg.bump(gg.m("ADD", gg.m("MULTIPLY", br_.outputs[1], -1.), gg.m("MULTIPLY", gg.noise(p, 40), .3)), .6, .012)))
m, gg = new_mat("clad"); p = gg.obj(); x, y, z = gg.xyz(p); gr = gg.m("PINGPONG", gg.m("MULTIPLY", x, 5.), .5); CLAD = out(m, gg, pbsdf(gg, col=gg.mix(gg.noise(p, .8, 6), (.012, .085, .045, 1), (.022, .13, .070, 1)), rough=.38, metal=.2, nrm=gg.bump(gg.ramp(gr, [(.1, (0,)*3), (.2, (1,)*3)]), .8, .03)))
m, gg = new_mat("shopin"); p = gg.obj(); x, y, z = gg.xyz(p); sh = gg("ShaderNodeTexVoronoi", {"Vector": gg("ShaderNodeVectorMath", {0: p, 1: (3.2, 1, 2.6)}, operation="MULTIPLY").outputs[0], "Scale": 1.6}, distance="CHEBYCHEV"); shelf = gg.step(gg.m("FRACT", gg.m("MULTIPLY", z, 1.7)), .16, .03); SHOPIN = out(m, gg, gg("ShaderNodeEmission", {0: gg.mix(shelf, gg.mix(.45, sh.outputs[1], (.75, .62, .42, 1)), (.10, .08, .06, 1)), 1: gg.m("ADD", .35, gg.m("MULTIPLY", gg.step(3.1, z, .3), 1.2))}).outputs[0])
g = Geo(); FR = flat("frame2", (.06, .065, .07), .4, .6); CONC = flat("conc", (.42, .41, .385), .85, var=.3, scale=1.2, bump=.4, bscale=30); WLIT = flat("signw", (.86, .85, .80), .35, var=.04); LG = glass("shopglass", (.72, .78, .78), 1.3)
SY = 40.
for sx in (-1, 1): g.box((sx*22, SY+3, 3.2), (16, 6, 6.4), BRICK); g.box((sx*13.7, SY-.3, 3.), (.7, .8, 6.), CONC, bev=.03)
g.box((0, SY+3, 5.7), (60, 6.4, 3.0), CLAD, bev=.02); g.box((0, SY-.1, 4.15), (60.3, 6.8, .22), CONC, bev=.02); g.box((0, SY+3, 7.28), (60.4, 6.7, .16), FR); g.box((0, SY-2.2, 3.95), (17, 3.6, .22), CONC, bev=.02)
for x in (-8, 8): g.tube([(x, SY-3.7, 0), (x, SY-3.7, 3.9)], .10, FR, 14)
g.add([(-13.4, SY+3.5, 0), (13.4, SY+3.5, 0), (13.4, SY+3.5, 4), (-13.4, SY+3.5, 4)], [(0, 1, 2, 3)], SHOPIN); g.add([(-13.4, SY+.1, 0), (13.4, SY+.1, 0), (13.4, SY+.1, 4), (-13.4, SY+.1, 4)], [(0, 1, 2, 3)], LG)
for x in np.arange(-13.4, 13.5, 1.914): g.box((x, SY+.05, 2.05), (.07, .12, 4.1), FR)
for z in (.12, 2.6): g.box((0, SY+.05, z), (26.8, .12, .08), FR)
g.box((0, SY-1, .06), (60, 4.5, .13), CONC); ob("shop", g.build("shop"))
text("BIG TROLLEY", (0, SY-.36, 5.75), 2.2, WLIT, ext=.10); RSIGN = flat("signr", (.65, .03, .02), .4, var=.05); YSIGN = flat("signy", (.85, .55, .03), .4, var=.05)
for x, a, b_, c in ((-19.5, "MELONS", "2 for 1", RSIGN), (19.5, "BAGUETTES", "FRESH TODAY", YSIGN)): pg = Geo(); pg.box((x, SY-.06, 2.6), (6.2, .06, 2.0), c, bev=.01); ob("poster", pg.build("poster")); text(a, (x, SY-.11, 2.95), .85, WLIT, ext=.01); text(b_, (x, SY-.11, 2.1), .6, WLIT, ext=.01)
POLE = flat("pole", (.30, .31, .32), .45, .7)
def lamp_post(x, y): g = Geo(); g.tube([(x, y, 0), (x, y, 7.2)], [.085, .055], POLE, 12); g.box((x, y, .15), (.4, .4, .3), CONC, bev=.03); [g.box((x+s*.75, y, 7.2), (1.3, .26, .10), POLE, bev=.03) for s in (-1, 1)]; ob("lamp", g.build("lamp"))
for x in (-21, 0.0, 21): lamp_post(x+1.3, 19.5); lamp_post(x+75, 2.6)
lamp_post(-14.3, 2.6); lamp_post(19.5, 2.6); lamp_post(-27.3, -14.7); lamp_post(16.9, -14.7)
g = Geo(); BL = flat("bluesign", (.02, .10, .36), .35, var=.05)       # sign for the empty overflow car park
SX, SGY = 47.5, 4.
for x in (SX-4.6, SX+4.6): g.tube([(x, SGY, 0), (x, SGY, 9)], .13, POLE, 12)
g.box((SX, SGY-.05, 7.6), (12.2, .12, 5.2), BL, bev=.02); ob("bsign", g.build("bsign")); text("OVERFLOW CAR PARK", (SX, SGY-.13, 9.1), 1.02, WLIT, ext=.01); text("450 FREE SPACES", (SX, SGY-.13, 7.6), 1.22, WLIT, ext=.01); text("(always empty)", (SX, SGY-.13, 6.1), .85, WLIT, ext=.01)

# ================================================================= cast
COLS = [(.50, .51, .53), (.02, .022, .026), (.62, .62, .60), (.33, .016, .016), (.025, .06, .16), (.12, .125, .13), (.72, .71, .67), (.05, .11, .07), (.42, .20, .03), (.20, .23, .27), (.10, .02, .03), (.03, .14, .22)]
granny = Car("granny", (.36, .60, .52)); parked = []
r_ = random.Random(4)
for ri, (y0, y1, h) in enumerate(ROWS):
    for i in range(-NB, NB+1):
        if (ri == 0 and i == 0) or (ri, i) in TREEBAYS or (ri > 3 and r_.random() < .25): continue
        c = Car(r_.choice(("hatch", "sedan", "suv", "hatch")), r_.choice(COLS)); c.set(i*B+r_.uniform(-.12, .12), (y0+y1)/2+r_.uniform(-.2, .2), h+(PI if r_.random() < .3 else 0)+r_.uniform(-.02, .02)); c.row, c.i = ri, i; parked.append(c)
actors = [Car(k, c) for k, c in (("hatch", (.55, .02, .015)), ("suv", (.02, .022, .026)), ("sedan", (.60, .60, .58)), ("hatch", (.70, .40, .02)), ("sedan", (.02, .07, .22)), ("suv", (.33, .34, .35)), ("hatch", (.05, .16, .10)), ("sedan", (.28, .02, .03)))]
wrecks = [Car(k, c, crush=q, seed=i+2) for i, (k, c, q) in enumerate((("hatch", (.55, .02, .015), 1.), ("suv", (.02, .022, .026), .8), ("sedan", (.60, .60, .58), 1.), ("hatch", (.70, .40, .02), .9), ("sedan", (.02, .07, .22), 1.), ("suv", (.33, .34, .35), .9), ("hatch", (.05, .16, .10), .8), ("sedan", (.28, .02, .03), 1.)))]
WPOS = [(-6.2, -5.4, .4, 0, 0), (6.9, -5.2, 1.9, 0, 0), (-5.25, .3, .45, 2.86, PI), (12.6, -6.4, -.7, 0, 0), (-3.6, 10.6, 1.2, 0, 0), (7.8, .6, 2.75, 1.42, .10), (-10.5, 10.4, -1., 0, 0), (17.5, 9.8, 2.2, 0, 0)]
revl = [emit("revl", (1, .96, .9), 0.), emit("indl", (1, .32, .02), 0.)]
g = Geo()
for sx in (-1, 1): g.lathe([(.032, .0), (.024, .03), (.001, .036)], (sx*.555, -3.15/2+.03, .52), revl[0], "y", 18, -1); g.lathe([(.036, -.01), (.037, .0)], (sx*.555, -3.15/2+.03, .52), CHROME, "y", 18, -1)
o = ob("rev", g.build("rev"), granny.body); granny.parts.append(o); text("0LD 1ADY", (0, -3.15/2-.022, CARS["granny"]["tail"]*.70), .098, flat("ink", (.01, .01, .01), .5), ext=.001).parent = granny.body
fl_ = bpy.data.lights.new('fill', 'AREA'); fl_.size = .5; fl_.color = (1, .95, .88); fill = ob('fill', fl_, granny.body, (-.05, 1.15, 1.25), rot=(1.25, 0, PI)); fill.visible_glossy = False
ind_g = Geo(); ind_g.box((-.80, 2.27, .66), (.20, .06, .09), revl[1], bev=.02); ind = ob("ind", ind_g.build("ind"), wrecks[1].body); wrecks[1].parts.append(ind); indl = bpy.data.lights.new("il", "POINT"); indl.color = (1, .32, .03); indl.shadow_soft_size = .06; ilo = ob("il", indl, wrecks[1].body, (-.80, 2.42, .66))

JE = cloth("jean", (.035, .06, .13), pattern="pants"); BK = cloth("blk", (.03, .031, .036), pattern="pants"); KH = cloth("khaki", (.20, .155, .10), pattern="pants"); GY = cloth("grey", (.10, .10, .11), pattern="pants"); C = lambda n, *a, **k: cloth(n, *a, **k)
P = {}
P["granny"] = Person(C("fl", (.42, .20, .27), (.7, .66, .6), "floral"), GY, 4, "granny", (.86, .85, .84), .02, "long", .90, glasses=True, fem=True, old=True, seed=1)
P["dad"] = Person(C("dad", (.03, .09, .24), (.55, .55, .52), "check"), KH, 0, "short", (.05, .028, .015), .05, "short", 1.03, shoes=(.55, .54, .52), mouth=1, seed=3)
P["mum"] = Person(C("mum", (.45, .06, .05)), JE, 0, "long", (.10, .045, .016), .01, "long", .96, fem=True, seed=2, shades=True)
P["kid1"] = Person(C("k1", (.60, .36, .02)), JE, 0, "short", (.10, .05, .02), .0, "short", .70, shoes=(.5, .05, .04), seed=4); P["kid2"] = Person(C("k2", (.10, .34, .40), (.65, .65, .6), "stripes"), GY, 0, "long", (.14, .07, .025), .0, "short", .62, shoes=(.6, .6, .6), fem=True, seed=5)
P["worker"] = Person(C("wk", (.05, .09, .16)), BK, 2, "cap", (.012, .010, .008), .02, vest=C("hv", (.62, .78, .01), pattern="hivis"), cap=C("cp", (.012, .10, .05)), seed=6)
P["rider"] = Person(C("rd", (.44, .045, .035), (.62, .60, .56), "stripes"), JE, 1, "short", (.02, .014, .010), .01, mouth=1, shoes=(.55, .55, .52), seed=7)
P["duelA"] = Person(C("da", (.62, .61, .57)), GY, 1, "bun", (.03, .016, .010), 0, "long", .97, fem=True, seed=8); P["duelB"] = Person(C("db", (.10, .13, .11)), KH, 3, "bald", (.015, .012, .010), .06, "short", 1.02, shades=True, seed=9)
LOOK = [((.05, .16, .11), (.42, .42, .36), "check", "long", 1, "long", 1), ((.50, .49, .46), None, None, "short", 0, "short", 0), ((.02, .02, .025), None, None, "short", 3, "short", 0), ((.30, .10, .22), None, None, "bun", 2, "short", 1), ((.10, .16, .30), (.5, .5, .5), "stripes", "short", 4, "long", 0), ((.48, .30, .05), None, None, "long", 3, "long", 1), ((.24, .25, .26), None, None, "bald", 0, "long", 0), ((.30, .03, .03), (.05, .05, .05), "check", "short", 1, "long", 0), ((.12, .28, .30), None, None, "long", 4, "short", 1), ((.55, .52, .44), (.12, .16, .3), "stripes", "short", 2, "short", 0)]
crowd = []
for i, (c1, c2, pt, hr, sk, sl, fm) in enumerate(LOOK): crowd.append(Person(C(f"c{i}", c1, c2, pt), (JE, BK, KH, GY)[i % 4], sk, hr, ((.02, .013, .008), (.09, .045, .018), (.20, .12, .05), (.03, .02, .015))[0 if sk in (2, 3) else i % 4], (.0, .03, .0, .01, .05)[i % 5], sl, (.95, 1.02, 1.0, .94, 1.05)[i % 5], fem=bool(fm), mouth=i % 2, shades=i in (1, 5), shoes=((.03, .03, .035), (.55, .54, .52))[i % 2], seed=10+i)); P[f"c{i}"] = crowd[-1]

# --------------------------------------------------------------- props
STEEL = flat("steel", (.56, .57, .58), .24, 1., var=.08); g = Geo(); RH = flat("handle", (.02, .22, .10), .4)
def lp(z, f, k=0.): return [(-.20-.07*k, .46, z), (.20+.07*k, .46, z), (.20+.07*k, -.42, z+f), (-.20-.07*k, -.42, z+f), (-.20-.07*k, .46, z)]
for i in range(9): q = i/8; g.tube(lp(.50+.42*q, .0+.02*q, q), .0045 if 0 < i < 8 else .007, STEEL, 5)
for i in range(15): q = i/14; y = lerp(.46, -.42, q); [g.tube([(s*.20, y, .50), (s*.27, y, .93)], .0032, STEEL, 4) for s in (-1, 1)]; g.tube([(-.20, y, .50), (.20, y, .50)], .0032, STEEL, 4)
for i in range(9): x = lerp(-1, 1, i/8); [g.tube([(x*.20, y, .50), (x*.27, y, .93)], .0032, STEEL, 4) for y in (.46, -.42)]; g.tube([(x*.20, .46, .50), (x*.20, -.42, .50)], .0032, STEEL, 4)
for s in (-1, 1): g.tube([(s*.24, .42, .13), (s*.25, -.40, .16), (s*.26, -.46, .60), (s*.27, -.52, 1.0)], .013, STEEL, 8); g.tube([(s*.20, .40, .50), (s*.24, .10, .15)], .010, STEEL, 6); [g.lathe([(.001, -.014), (.058, -.014), (.062, 0), (.058, .014), (.001, .014)], (s*.24, y, .062), RUBBER, "x", 16) for y in (.42, -.38)]; [g.tube([(s*.24, y, .15), (s*.24, y, .062)], .010, STEEL, 6) for y in (.42, -.38)]
g.tube([(-.27, -.52, 1.0), (.27, -.52, 1.0)], .017, RH, 10); TROL = g.build("trolley"); trolleys = [ob("trolley", TROL) for _ in range(64)]
sh = Geo()                                                     # trolley shelter
for x in (-14.4, -7.0):
    for y in (24.9, 27.0): sh.tube([(x, y, 0), (x, y, 2.3)], .04, POLE, 8)
sh.box((-10.7, 25.95, 2.35), (7.8, 2.5, .05), glass("shelterg", (.6, .66, .66))); ob("shelter", sh.build("shelter")); parktrol = [ob("pt", TROL, loc=(-14+.26*i, 25.5, 0), rot=(0, 0, -PI/2)) for i in range(18)]
m, gg = new_mat("melon"); p = gg.obj(); x, y, z = gg.xyz(p); an = gg.m("ARCTAN2", y, x); wv = gg.m("SINE", gg.m("ADD", gg.m("MULTIPLY", an, 11), gg.m("MULTIPLY", gg.noise(p, 16, 5), 5))); MEL = out(m, gg, pbsdf(gg, col=gg.ramp(gg.m("ADD", gg.m("MULTIPLY", wv, .5), .5), [(.35, (.012, .055, .012)), (.62, (.13, .25, .055))]), rough=.24, coat=.3))
FLESH = flat("flesh", (.55, .035, .030), .22, var=.35, scale=30, bump=.5, bscale=90, coat=.4, sss=.1); RIND = flat("rind", (.55, .62, .38), .5)
def lathe_mesh(prof, mat, n=28): g = Geo(); g.lathe(prof, (0, 0, 0), mat, "z", n); return g.build("lm")
MELON = lathe_mesh([(.135*math.sin(a), -.155*math.cos(a)) for a in np.linspace(.001, PI-.001, 18)], MEL); g = Geo(); g.lathe([(.135*math.sin(a), -.15*math.cos(a)) for a in np.linspace(.001, PI/2, 10)], (0, 0, 0), MEL, "z", 24); g.lathe([(.135, 0), (.124, .003)], (0, 0, 0), RIND, "z", 24); g.lathe([(.124, .003), (.08, .012), (.001, .004)], (0, 0, 0), FLESH, "z", 24); HALF = g.build("half")
def chunk(sd, mat, s):
    r = np.random.default_rng(sd); g = Geo(); g.lathe([(s*math.sin(a), -s*math.cos(a)) for a in np.linspace(.01, PI-.01, 26)], (0, 0, 0), mat, "z", 34); me = g.build("chunk"); co = np.array([v.co[:] for v in me.vertices]); co = co*r.uniform(.5, 1.3, 3)+np.array([noise.noise_vector(Vector(v)*(1.6/s)+Vector((sd, 0, 0))) for v in co])*s*.55+np.array([noise.noise_vector(Vector(v)*(6./s)+Vector((0, sd, 0))) for v in co])*s*.13; me.vertices.foreach_set("co", co.astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); [me.attributes.remove(me.attributes[q]) for q in ("sharp_edge", "sharp_face") if q in me.attributes]; me.update(); return me
FC = [chunk(i, FLESH, .035) for i in range(5)]; m, gg = new_mat("bread"); p = gg.obj(); x, y, z = gg.xyz(p); cut = gg.m("PINGPONG", gg.m("ADD", gg.m("MULTIPLY", y, 9.), gg.m("MULTIPLY", x, 10.)), .5); cm = gg.m("MULTIPLY", gg.ramp(cut, [(.08, (1,)*3), (.17, (0,)*3)]), gg.step(.012, z, .015)); BREAD = out(m, gg, pbsdf(gg, col=gg.mix(cm, gg.mix(gg.noise(p, 22, 6), (.24, .085, .018, 1), (.50, .24, .07, 1)), (.68, .48, .24, 1)), rough=.6, nrm=gg.bump(gg.m("ADD", gg.noise(p, 60, 6), gg.m("MULTIPLY", cm, -1.)), .7, .008)))
g = Geo(); ys = np.linspace(-.33, .33, 24); g.tube([(0, y, 0) for y in ys], [.031*max(.12, 1-(abs(y)/.33)**5)**.5 for y in ys], BREAD, 16); BAG = g.build("bag"); CR = [chunk(20+i, BREAD, .011) for i in range(3)]; ORNG = lathe_mesh([(.042*math.sin(a), -.042*math.cos(a)) for a in np.linspace(.001, PI-.001, 10)], flat("orange", (.72, .20, .012), .4, bump=.4, bscale=160), 14)
CARD = flat("card", (.36, .23, .12), .8, var=.2); g = Geo(); g.box((0, 0, .14), (.42, .32, .28), CARD, bev=.006); BOXM = g.build("bx"); leafclump = leaves(rng.normal(0, .05, (14, 3)), .04, HLEAF, "lc")
melons = [ob("melon", MELON) for _ in range(26)]; halves = [ob("half", HALF) for _ in range(28)]; chunks = [ob("chunk", FC[i % 5]) for i in range(110)]; bags = [ob("bag", BAG) for _ in range(14)]; crumbs = [ob("crumb", CR[i % 3]) for i in range(60)]; oranges = [ob("orange", ORNG) for _ in range(46)]; boxes = [ob("box", BOXM) for _ in range(12)]; clumps = [ob("clump", leafclump) for _ in range(170)]
GLS = glass("shard", (.6, .7, .68)); shards = [ob("shard", mesh("sh", [(0, 0, 0), (.05, .01, 0), (.02, .045, 0)], [(0, 1, 2)], GLS)) for _ in range(40)]
# helicopter
s = SDF((-1.2, -6.2, .2), (1.2, 2.6, 3.2), .05); s.ell((0, .7, 1.55), (.86, 1.65, .95)); s.ell((0, -.6, 1.95), (.55, 1.5, .6), .3); s.cap((0, -1.2, 1.95), (0, -5.8, 2.25), .34, .12, .3); s.cap((0, -5.5, 2.2), (0, -6., 3.0), .13, .06, .1, (.4, 1, 1)); V, F = s.mesh()
m, gg = new_mat("heli"); p = gg.obj(); x, y, z = gg.xyz(p); win = gg.m("MULTIPLY", gg.step(gg.m("ADD", 1.32, gg.m("MULTIPLY", gg.step(y, .9, .02), .22)), z, .02), gg.m("MULTIPLY", gg.step(-.15, y, .02), gg.step(z, 2.18, .02))); fr = gg.m("MAXIMUM", gg.step(gg.m("ABSOLUTE", gg.m("SUBTRACT", y, .85)), .05, .01), gg.m("MULTIPLY", gg.step(gg.m("ABSOLUTE", x), .035, .01), gg.step(.9, y))); win = gg.m("MULTIPLY", win, gg.m("SUBTRACT", 1., fr)); stripe = gg.step(gg.m("ABSOLUTE", gg.m("SUBTRACT", z, gg.m("ADD", 1.12, gg.m("MULTIPLY", y, -.12)))), .10, .01); hc = gg.mix(stripe, (.60, .60, .58, 1), (.50, .03, .02, 1)); HM = out(m, gg, pbsdf(gg, col=gg.mix(win, hc, (.012, .016, .020, 1)), rough=gg.mix(win, (.28,)*3+(1,), (.03,)*3+(1,)), coat=1.))
heli = ob("heli"); hp = [ob("hb", mesh("hb", V, F, HM), heli)]; g = Geo()
for sx in (-1, 1): g.tube([(sx*.85, 2.2, .32), (sx*.85, 1.9, .16), (sx*.85, -1.3, .16)], .045, POLE, 10); [g.tube([(sx*.45, y, .9), (sx*.85, y, .18)], .035, POLE, 8) for y in (1.3, -.6)]
BLADE, gb = new_mat("blade"); xb = gb.m("ABSOLUTE", gb.xyz(gb.obj())[0]); out(BLADE, gb, gb("ShaderNodeMixShader", {0: gb.ramp(gb.m("DIVIDE", xb, 5.), [(.45, (0,)*3), (.97, (1,)*3)]), 1: pbsdf(gb, col=(.02, .02, .022, 1), rough=.4), 2: gb("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0])     # tips fade so the spinning disc has no hard rim
g.tube([(0, 0, 2.3), (0, 0, 2.95)], .09, POLE, 10); g.box((0, -5.2, 2.2), (1.5, .35, .05), HM, bev=.02); hp.append(ob("hd", g.build("hd"), heli)); g = Geo(); [g.box((s*2.55, 0, 0), (4.7, .24, .03), BLADE, bev=.01) for s in (-1, 1)]; g.box((0, 0, 0), (.6, .22, .12), POLE, bev=.03); rotor = ob("rotor", g.build("rotor"), heli, (0, 0, 2.95)); hp.append(rotor)
m, gg = new_mat("disc"); DISC = out(m, gg, gg("ShaderNodeMixShader", {0: gg.ramp(gg.m("DIVIDE", gg("ShaderNodeVectorMath", {0: gg.obj()}, operation="LENGTH").outputs["Value"], 6.), [(.50, (.10,)*3), (.92, (0,)*3)]), 1: gg("ShaderNodeBsdfTransparent").outputs[0], 2: pbsdf(gg, col=(.05, .05, .05))}).outputs[0]); g = Geo(); g.lathe([(.3, 0), (4.9, 0)], (0, 0, 0), DISC, "z", 48); hp.append(ob("disc", g.build("disc"), heli, (0, 0, 2.97))); g = Geo(); [g.tube([(0, .2, .3), (sx*.6, .2+sy*1.1, -3.55)], .018, POLE, 6) for sx in (-1, 1) for sy in (-1, 1)]; cable = ob("cable", g.build("cable"), heli); hp.append(cable)
# smoke, dust and fire: soft camera-facing puffs; object colour = (seed, density, age)
def puff(name, col, fire=False):
    m, g = new_mat(name); p = g.obj(); c = g("ShaderNodeSeparateColor", {0: g("ShaderNodeObjectInfo").outputs["Color"]}).outputs; sd = g("ShaderNodeCombineXYZ", {0: g.m("MULTIPLY", c[0], 40), 1: g.m("MULTIPLY", c[0], 17), 2: g.m("MULTIPLY", c[2], 1.3)}).outputs[0]; q = g("ShaderNodeVectorMath", {0: p, 1: sd}, operation="ADD").outputs[0]
    r = g("ShaderNodeVectorMath", {0: p}, operation="LENGTH").outputs["Value"]; nz = g.noise(q, 1.5, 7, .58); nz2 = g.noise(g("ShaderNodeVectorMath", {0: q, 1: (-.10, .16, 0)}, operation="ADD").outputs[0], 1.5, 7, .58); a = g.ramp(g.m("SUBTRACT", g.m("ADD", nz, .42), g.m("MULTIPLY", r, .92)), [(.12, (0,)*3), (.62, (1,)*3)]); a = g.m("MULTIPLY", a, c[1], True)
    lit = g.m("ADD", .75, g.m("MULTIPLY", g.m("SUBTRACT", nz, nz2), 4.5), True)
    if fire: e = g("ShaderNodeEmission", {0: g.ramp(g.m("SUBTRACT", g.m("ADD", nz, .25), g.m("MULTIPLY", r, .55)), [(.15, (.25, .02, .002)), (.38, (1, .20, .015)), (.62, (1, .62, .18))]), 1: 5.5}).outputs[0]
    else: e = g("ShaderNodeEmission", {0: g.mix(lit, tuple(k*.35 for k in col)+(1,), (*col, 1)), 1: 1.}).outputs[0]
    return out(m, g, g("ShaderNodeMixShader", {0: a, 1: g("ShaderNodeBsdfTransparent").outputs[0], 2: e}).outputs[0])
PM = dict(smoke=puff("smoke", (.13, .13, .14)), dust=puff("dust", (.62, .55, .46)), fire=puff("fire", (1, 1, 1), True), white=puff("white", (.80, .82, .85))); PUFFS = {}
for k, n in (("smoke", 170), ("dust", 60), ("fire", 16), ("white", 24)):
    me = mesh(k, [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], PM[k]); PUFFS[k] = [ob(k, me) for _ in range(n)]
    for o in PUFFS[k]: o.visible_shadow = k != "fire" and k != "white"; o.visible_diffuse = False
cam = ob("cam", bpy.data.cameras.new("cam")); sc.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_end = 3000

# ================================================================= direction helpers
used = {}; TRACK = []
def near(p): return (Vector(p)-cam.location).length
def look(p, tgt, lens=28, shake=.0, t=0, roll=0, focus=None, f=None):
    p, tgt = Vector(p), Vector(tgt); p += Vector((n1(t*1.1, 1), n1(t*1.2, 2), n1(t*1.3, 3)))*(.015+shake); tgt += Vector((n1(t*1.7, 4), n1(t*1.6, 5), n1(t*1.9, 6)))*(.02+shake*2)
    TRACK.append((p.copy(), tgt.copy())); cam.location = p; cam.rotation_euler = (tgt-p).to_track_quat("-Z", "Y").to_euler(); cam.rotation_euler.rotate_axis("Z", roll); cam.data.lens = lens; cam.data.dof.use_dof = f is not None
    if f: cam.data.dof.focus_distance = (Vector(focus or tgt)-p).length; cam.data.dof.aperture_fstop = f
def fwd(h): return Vector((-math.sin(h), math.cos(h), 0))
cnt = {}
def spr(kind, p, size, dens, age, seed):
    i = cnt.get(kind, 0)
    if i >= len(PUFFS[kind]) or dens < .01: return
    cnt[kind] = i+1; o = PUFFS[kind][i]; o.hide_render = False; o.location = p; o.scale = (size,)*3; o.color = ((seed*.137) % 1, max(0, min(1, dens)), age, 1); d = cam.location-Vector(p); dd = max(.01, d.length); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    if dd < size*2.6+1: o.color[1] *= max(0, dd/(size*2.6+1)-.45)/.55
def plume(kind, base, t, n, rise=1.5, size=.5, grow=1.0, dens=.6, life=2.5, wind=(.5, .25), seed=0, start=-99):
    """Continuous column of puffs. All positions depend only on t, so any frame can be rendered alone."""
    for k in range(n):
        a = ((t+seed*.37)/life+k/n) % 1; born = t-a*life
        if born < start: continue
        s = math.floor((t+seed*.37)/life+k/n)*7+k+seed*13; r = random.Random(s); p = Vector(base)+Vector((r.uniform(-.2, .2)+wind[0]*a*life, r.uniform(-.2, .2)+wind[1]*a*life, rise*a*life)); spr(kind, p, size+grow*a*life, dens*min(1, a*7)*(1-a)**1.1, t*.35+k, s)
def burst(kind, base, t, n, spd=3., size=.5, grow=1.2, dens=.8, life=1.8, seed=0, flat_=.5):
    if not 0 < t < life: return
    for k in range(n): r = random.Random(seed*31+k); d = Vector((r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(0, 1))*flat_)).normalized(); q = 1-math.exp(-t*2.6); spr(kind, Vector(base)+d*spd*q*r.uniform(.3, 1)*.7+Vector((.3*t, .15*t, .4*t)), size*r.uniform(.6, 1.3)+grow*q, dens*(1-t/life)**1.3, t*.6+k, seed*31+k)
def throw(o, p0, v0, t, spin=(3, 5, 2), floor=.03, bounce=.3, drag=0., slide=1.):
    """Ballistic flight with bounces, solved in closed form."""
    o.hide_render = t < 0
    if t < 0: return False
    x, y, z = p0; vx, vy, vz = v0; T = t; hit = 0; sl = 1.
    for _ in range(5):
        disc = vz*vz+2*9.81*max(0, z-floor); tf = (vz+math.sqrt(disc))/9.81
        if T < tf: break
        x += vx*tf; y += vy*tf; T -= tf; vz = (9.81*tf-vz)*bounce; z = floor; vx *= .55; vy *= .55; hit += 1
        if vz < .35: vz = 0; k = 1-math.exp(-T*2.2/slide); x += vx*k*slide/2.2; y += vy*k*slide/2.2; o.location = (x, y, floor); tt = t-T+k*slide/2.2; o.rotation_euler = tuple(s*tt for s in spin); return True
    o.location = (x+vx*T, y+vy*T, z+vz*T-4.905*T*T); o.rotation_euler = tuple(s*t for s in spin); return hit > 0
def splat(i0, p, t, seed, n=8):
    """A melon bursting at p."""
    if t < 0: return
    r = random.Random(seed)
    for k in range(2): throw(halves[(i0*2+k) % len(halves)], (*p[:2], max(.06, p[2])), (r.uniform(-2, 2), r.uniform(-2, 2), r.uniform(1, 2.6)), t, (r.uniform(-6, 6), r.uniform(-6, 6), 2), .07, .2)
    for k in range(n): throw(chunks[(i0*n+k) % len(chunks)], (*p[:2], max(.06, p[2])), (r.gauss(0, 2.4), r.gauss(0, 2.4), r.uniform(1, 4.5)), t, (9, 7, 5), .018, .15)
def person(n, x, y, h, pose, z=0, rot=None):
    p = P[n]; p.show(True); used[n] = 1; R, r = pose; p.pose(R, r); p.root.location = (x, y, z); p.root.rotation_euler = rot or (0, 0, h); return p
def sit(p, car, seat=(-.30, .10), z=None, look_=0., head=0., grip_=1.):
    """Seated pose inside a car body."""
    R = dict(pelvis=RX(.12), spine=RX(.05), chest=RX(-.10), head=RZ(look_)@RX(-.05+head)); 
    for q in "RL": legs(R, q, 1.45, .95, .1, .08); arms(R, q, 1.25, .95*grip_, .55)
    P[p].show(True); used[p] = 1; P[p].pose(R, (0, 0, 0)); P[p].root.parent = car.body; P[p].root.location = (seat[0], seat[1]-.22+(.07 if p == 'granny' else 0), (z if z is not None else .535 if p == 'granny' else .62)-.95*P[p].scale); P[p].root.rotation_euler = (0, 0, 0)
def stare(t, i, tgt, x, y): return pose_stand(t, i, 0), math.atan2(-(tgt[0]-x), tgt[1]-y)
def drive(c, x, y, h, dist, steer=0, lean=(0, 0), z=0, roll=0, pitch=0): c.show(True); c.set(x, y, h, z, roll, pitch, dist, steer, lean)
def pose_shock(t, i): R, r = pose_stand(t, i); R["spine"] = RX(.06); R["head"] = RX(.05); arms(R, "R", 1.15, .5, 1.75 if i % 2 else .5); arms(R, "L", 1.15, .5, 1.75 if i % 3 == 0 else .4); return R, r
def wreckage(t, still=False):
    for i, (c, (x, y, h, z, roll)) in enumerate(zip(wrecks, WPOS)): c.show(True); c.set(x, y, h, z, roll)
    for i, (x, y) in enumerate(((-6.4, -4.2), (7.9, -4.9), (-5.2, .2), (13.4, -5.2), (-3.0, 11.6), (8.0, -.9))): plume("smoke", (x, y, 2.7 if i in (2, 5) else 1.0), t, 13, 1.7, .32, .62, .95, 4.2, (.42, .2), i+1)
    plume("fire", (-5.2, .3, 2.85), t, 7, 1.5, .28, .05, 1., .6, (.1, .05), 3)
    r = random.Random(5)
    for i, o in enumerate(halves[:18]): o.hide_render = False; o.location = (r.uniform(-9, 9), r.uniform(-8.6, -3.4), .07); o.rotation_euler = (r.uniform(-.7, .7), r.uniform(-.7, .7), r.random()*6)
    for o in chunks[:90]: o.hide_render = False; o.location = (r.uniform(-9, 9), r.uniform(-8.8, -3.0), .015); o.rotation_euler = (r.random()*6,)*3
    for o in oranges[:34]: o.hide_render = False; o.location = (r.uniform(-9, 9), r.uniform(-8.8, -3.0), .042)
    for o in boxes[:9]: o.hide_render = False; o.location = (r.uniform(-9, 9), r.uniform(-8.6, -7.2), 0); o.rotation_euler = (r.choice((0, 1.57)), 0, r.random()*6); o.location.z = .16 if o.rotation_euler[0] else 0
    for o in bags[2:10]: o.hide_render = False; o.location = (r.uniform(-7, 7), r.uniform(-8.6, -3.2), .033); o.rotation_euler = (0, 0, r.random()*6)
    for i, (x, y, h, tip) in enumerate(((-2.9, -7.9, .4, 1.5), (3.8, -8.3, 2., 0), (9.8, -7.5, 4., 1.5), (-8.4, -8.2, 1., 1.5), (2.6, 9.4, 1., 1.5))): o = trolleys[40+i]; o.hide_render = False; o.location = (x, y, .28 if tip else 0); o.rotation_euler = (0, tip, h)
def reset():
    cnt.clear(); used.clear()
    for c in actors+wrecks: c.show(False)
    for c in parked: c.show(True)
    for o in trolleys+melons+halves+chunks+bags+crumbs+oranges+boxes+clumps+shards+hp+[x for v in PUFFS.values() for x in v]: o.hide_render = True
    for p in P.values(): p.show(False); p.root.parent = None
    for x, y, os_ in hedges:
        for o in os_: o.hide_render = False
    for b in bags: b.parent = None
    fill.data.energy = 0; granny.show(True); granny.set(0, 0, 0); revl[0].node_tree.nodes["glow"].inputs[1].default_value = 0; revl[1].node_tree.nodes["glow"].inputs[1].default_value = 0; indl.energy = 0
def rev(on): revl[0].node_tree.nodes["glow"].inputs[1].default_value = 9 if on else 0
CROWDPOS = [(-4.6, -3.6), (-3.3, -8.4), (3.4, -4.0), (4.5, -7.8), (-5.4, -7.0), (5.6, -3.7), (-2.4, -9.3), (2.4, -9.5), (-7.6, -8.6), (7.2, -8.9)]
FAMILY = [("mum", -2.15, -5.9, 0), ("kid1", -.80, -6.5, 0), ("kid2", .35, -6.6, 0)]
def family(t, freeze=False, h=0):
    for i, (n, x, y, _) in enumerate(FAMILY):
        R, r = pose_stand(t, i); wob = 0 if freeze else .07*math.sin(t*9+i*2)
        for q in "RL": arms(R, q, .04+wob, 0, .06)
        legs(R, "R", 0, .03, 0, .26); legs(R, "L", 0, .03, 0, .26); R["head"] = RZ(0 if freeze else .5*math.sin(t*3+i)); person(n, x, y, h, (R, (0, 0, -.035)))
def dad_lying(t, x=1.95, y=-5.2, freeze=False):
    R = {}; w_ = 0 if freeze else .10*math.sin(t*7)
    for i, q in enumerate("RL"): arms(R, q, .25+w_*(1-2*i), 0, .08); legs(R, q, .02, .04, -.3, .42+w_*.4)
    R["head"] = RX(.25)@RZ(0 if freeze else .4*math.sin(t*4)); person("dad", x, y, 0, (R, (0, 0, 0)), z=.13, rot=(-PI/2, 0, .3))

# ================================================================= the shots (t = seconds inside the shot)
def s_wide(t, D):                                              # calm Saturday
    look((-13+1.5*t, -17.5+.7*t, 5.2-.45*t), (0, 1.5, 1.2), 27, t=t); sit("granny", granny); a = t+3
    for i, (x, y, h, sp) in enumerate(((-8, -7.6, -PI/2, 1.25), (5.5, -5.0, PI/2, 1.1), (3, 9.5, 0, 1.2), (-4, 11.5, -1.2, 1.2), (10, -8.0, 1.8, 1.15))): f = fwd(h)*sp*a; person(f"c{i}", x+f.x, y+f.y, h, pose_walk(sp*a/.72*PI/1.0+i))
    o = trolleys[0]; o.hide_render = False; f = fwd(-PI/2)*(1.25*a+.95); o.location = (-8+f.x, -7.6, 0); o.rotation_euler = (0, 0, -PI/2); x = -26+4.2*t; drive(actors[2], x, -5.1, -PI/2, x)
def gback(t): return -1.35*smooth(.6, 3.4, t)
def s_rev(t, D):                                               # reversing lights come on
    y = gback(t); look((1.55-.2*t, -5.9+.12*t, .52), (-.05, -1.2+y*.5, .78), 38, t=t, f=3.2, focus=(0, -1.6+y, .7)); granny.set(0, y, 0, dist=y, lean=(.006*math.sin(t*30)*(t < .5), 0)); rev(t > .45); sit("granny", granny, look_=-.3*smooth(.4, 1, t))
    plume("white", (-.45, -1.75+y, .22), t, 9, .25, .05, .28, .28, 1.1, (-.1, -.55), 2)
def s_heads(t, D):                                             # everyone notices
    granny.set(0, -1.35, 0); rev(True); sit("granny", granny); look((.7, -14.6+.35*t, 1.62), (-.1, -5, 1.0), 41, .0, t, f=4, focus=(0, -9.4, 1.4)); tg = (0, -2)
    for i, (x, y, h0) in enumerate(((-2.3, -8.4, 1.9), (-1.25, -9.6, -1.6), (.75, -7.6, 2.3), (1.7, -9.7, -2.0), (2.7, -8.0, -1.3), (-3.1, -7.2, 2.2), (-.45, -7.4, -1.9))):
        k = smooth(.45+.03*i, .70+.03*i, t); h1 = math.atan2(-(tg[0]-x), tg[1]-y); dh = (h1-h0+PI) % (2*PI)-PI; body = h0+dh*(.25+.75*smooth(.8, 1.2, t))*k; R, r = pose_stand(t, i); rest = h0+dh*k-body; R["head"] = RZ(max(-1.2, min(1.2, rest))); person(f"c{i}", x, y, body, (R, r))
        if i in (1, 4): b = bags[i]; b.hide_render = False; b.parent = P[f"c{i}"].grip["R"]; b.location = (0, .1, -.05); b.rotation_euler = (.3, 0, 0)
def s_stampede(t, D):                                          # forty engines
    look((8.2, -5.7, .62), (-6, -6.1, 1.0), 30, .03+.05*smooth(.8, 2.4, t), t, .02*math.sin(t*2)); granny.set(0, -1.35, 0); rev(True); sit("granny", granny)
    for i, c in enumerate(actors):
        v = 13.5+i % 3*1.4; lane = (-4.2, -6.4, -8.5)[i % 3]; x = -23-7.0*(i//3)-(i % 3)*2.1+v*t; wv = .45*math.sin(t*2.6+i*1.9); y = lane+wv; h = -PI/2+.09*math.cos(t*2.6+i*1.9)+(.12*math.sin(t*5) if i == 1 else 0); hop = max(0, math.sin(t*4+i*2.1))**6*.22 if i in (0, 4) else 0
        if x > 7.0 and abs(y+5.7) < 1.25: y += math.copysign(1.4*smooth(6, 9, x), y+5.7)
        drive(c, x, y, h, x, -.12*math.cos(t*2.6+i*1.9), (.02+.012*math.sin(t*17+i), .03*math.sin(t*2.6+i*1.9)), hop, pitch=hop*.35)
        for k in range(5): a = (t*2.2+k/5+i*.13) % 1; spr("dust", (x-2.2-a*3.4, y+n1(k+i, 3)*1.2, .25+a*.8), .25+a*1.5, .42*(1-a)*min(1, a*6), t*.4+k, i*7+k)
    for i, (x, y) in enumerate(((3.6, -4.4), (1.2, -8.8))): s = min(1, t); person(f"c{i}", x+3.4*t, y+(.9 if i == 0 else -.5)*t*1.6, -PI/2+(.6 if i == 0 else -.4), pose_run(t*13+i, 1))
def s_hedge(t, D):                                             # through the hedge, slow motion
    T = t*.30; look((-3.4+.4*t, -20.2, 1.0), (-.6, -27.5, 1.35), 30, .03, t); granny.set(0, -1.35, 0); T0 = .22; y = -31.5+14*(T-.02); air = max(0, T-.10); z = max(0, 3.6*air-4.905*air*air); c = actors[3]; drive(c, 0, y, .05, y*1.6, 0, (0, 0), z, roll=.10*T, pitch=.16-.55*air)
    for x, yy, os_ in hedges:
        if yy == -30 and abs(x) < 1.5 and y > -31.3:
            for o in os_: o.hide_render = True
    for i, o in enumerate(clumps):
        r = random.Random(i); ts = T-r.uniform(.05, .13); p0 = (r.uniform(-1.3, 1.3), -30+r.uniform(-.3, .5), r.uniform(.1, 1.3)); throw(o, p0, (r.gauss(0, 2.3), r.uniform(1, 11), r.uniform(.5, 5.2)), ts, (r.uniform(-9, 9), r.uniform(-9, 9), 4), .03, .1); o.scale = (r.uniform(.5, 1.5),)*3
    burst("dust", (0, -29.8, .4), T-.06, 10, 2.5, .4, 1.1, .45, 1.6, 4); c2 = crowd[1]; person("c1", -2.6-1.2*T, -24.8, -2.4, pose_run(T*14, 1)); person("c3", 2.5+2.2*T, -25.4+T, -.9, pose_run(T*14+2, 1))
def s_heli(t, D):                                              # air-dropped
    drop = 1.15; hz = 9.6; look((-6.2, -13.6+.5*t, .85), (1.6, -5.9, lerp(5.6, 1.6, smooth(.9, 1.75, t))), 29, .04+.10*math.exp(-((t-2.0)/.18)**2), t); granny.set(0, -1.35, 0); rev(True); heli.location = (2.5+.15*math.sin(t*2)+max(0, t-1.6)**2*1.5, -6.0, hz+max(0, t-drop)*1.1); heli.rotation_euler = (.04*math.sin(t*3), .05*math.sin(t*2.3)+.10*smooth(1.6, 2.6, t), -1.1)
    for o in hp: o.hide_render = False
    rotor.rotation_euler = (0, 0, t*47); tt = max(0, t-drop); fall = hz-4.55-4.905*tt*tt; land = math.sqrt(2*(hz-4.55)/9.81); c = actors[5]; b = t-drop-land
    if b < 0: drive(c, 2.5, -6.0, -1.1, 0, 0, (0, 0), fall, roll=.05*math.sin(t*2), pitch=.04*math.sin(t*2.6))
    else: sq = math.exp(-b*3.2); z = max(0, .55*math.sin(min(PI, b*8)))*(b*8 < PI); d = 9*max(0, b-.55)**2; f = fwd(-1.1)*d; drive(c, 2.5+f.x, -6+f.y, -1.1, d, 0, (.05*sq*math.sin(b*16), .04*sq*math.cos(b*13)), z); c.body.location.z = -.10*sq*abs(math.cos(b*13)); burst("dust", (2.5, -6, .1), b, 16, 3.6, .3, 1.2, .5, 1.6, 9, .12)
    for i, (x, y) in enumerate(((.2, -8.6), (5.6, -8.2), (-1.8, -7.0), (6.2, -4.4))): dx, dy = x-2.5, y+6; k = max(0, t-.8)*2.8; L = math.hypot(dx, dy); hh = math.atan2(-dx, dy); person(f"c{i+4}", x+dx/L*k, y+dy/L*k, hh, pose_run(t*12+i, 1) if t > .8 else pose_shock(t, i))
def s_family(t, D):                                            # human barricade
    look((-2.8+.4*t, -13.0+.25*t, 1.35), (.1, -5.0, .75), 36, .02, t); granny.set(0, -1.35-.02*t, 0); rev(True); sit("granny", granny); run = 1.15; x1, y1 = 1.95, -5.2
    if t < run: k = t/run; person("dad", lerp(5.6, 2.2, k), lerp(-9.6, -6.0, k), .75, pose_run(t*13))
    elif t < run+.45:
        k = (t-run)/.45; R = {}; q = smooth(0, 1, k)
        for i, s_ in enumerate("RL"): arms(R, s_, lerp(-.5, .25, q), 0, .1); legs(R, s_, .35*(1-q)*(1-2*i), .5*(1-q), 0, .42*q)
        person("dad", lerp(2.2, x1, k), lerp(-6., y1, k), 0, (R, (0, 0, 0)), z=lerp(0, .13, q)+.55*math.sin(PI*k), rot=(-PI/2*q, 0, lerp(.75, .3, q)))
    else: dad_lying(t)
    for i, (n, x, y, _) in enumerate(FAMILY):
        a = 1.25+.22*i; k = min(1, t/a); sx, sy = x-4.5, y-4.6
        if k < 1: person(n, lerp(sx, x, k), lerp(sy, y, k), -.78, pose_run(t*(15+3*i)+i))
        else:
            R, r = pose_stand(t, i); u = smooth(0, .25, t-a); wob = .07*math.sin(t*9+i*2)
            for q in "RL": arms(R, q, lerp(1.3, .04, u)+wob, 0, .06); legs(R, q, 0, .03, 0, .26*u)
            R["head"] = RZ(.5*math.sin(t*3+i)); person(n, x, y, lerp(-.78, PI, u), (R, (0, 0, -.035*u)))
    for i in range(3): c = actors[(0, 4, 6)[i]]; x = -16+3.2*i+10*min(t, 1.5)-3.3*min(t, 1.5)**2; x = min(x, -5.4-i*.3) if i == 2 else x-3; drive(c, x, (-4.3, -6.6, -8.4)[i], -PI/2, x, 0, (-.05*math.exp(-max(0, t-1.4)*3)*(t > 1.2), 0))
def s_train(t, D):                                             # sixty trolleys and one man
    look((-1.8, -10.6, 1.25), (lerp(-7.5, 7.5, smooth(.5, 4.4, t)), -5.9, 1.05), 34, .03, t); granny.set(0, -1.4, 0); rev(True); v = 7.2; head = -13+v*t; N = 44
    path = lambda s: (s, -6.0+.75*math.sin(s*.42))
    for i in range(N): o = trolleys[i]; o.hide_render = False; s = head-i*.235; x, y = path(s); x2, y2 = path(s+.05); o.location = (x, y, .012*abs(math.sin(t*40+i))); o.rotation_euler = (0, 0, math.atan2(-(x2-x), y2-y))
    s = head-N*.235-.38; x, y = path(s); R = dict(pelvis=RX(-.12), spine=RX(.16+.07*math.sin(t*9)), head=RX(.10)@RZ(.4*math.sin(t*4))); arms(R, "R", -1.05+.3*math.sin(t*11), .1, .35); arms(R, "L", -1.0+.3*math.cos(t*10), .1, .4); legs(R, "R", .28, .5, 0, .14); legs(R, "L", .15, .35, 0, .14); person("rider", x, y, -PI/2+.12*math.sin(t*5), (R, (0, 0, -.05)), z=.24)
    for i, (x0, y0, sg) in enumerate(((-3.2, -6.4, -1), (.8, -5.4, 1), (4.2, -6.6, -1), (6.4, -5.6, 1))):          # people leap aside
        ta = (x0-1.6+13)/v; k = max(0, t-ta+.35); hh = PI if sg < 0 else 0
        if k == 0: person(f"c{i}", x0, y0, PI/2, pose_shock(t, i) if t > ta-1.1 else pose_stand(t, i))
        elif k < .7: q = k/.7; R, r = pose_run(1.1); arms(R, "R", -.9, .9, .1); arms(R, "L", -.9, .9, .1); person(f"c{i}", x0, y0+sg*2.6*q, hh, (R, r), z=1.7*q*(1-q)*1.6+.12*q, rot=(-1.45*smooth(0, .8, q), 0, hh))
        else: R, r = pose_run(1.1); arms(R, "R", -.9, .9, .1); arms(R, "L", -.9, .9, .1); person(f"c{i}", x0, y0+sg*(2.6+.4*(1-math.exp(-(k-.7)*5))), hh, (R, r), z=.12, rot=(-1.45, 0, hh))
    for i, o in enumerate(oranges[:26]): r = random.Random(i); tb = r.uniform(.3, 3.8); xs = path(-13+v*tb)[0]; throw(o, (xs, -6, .9), (r.uniform(2, 6), r.uniform(-2.6, 2.6), r.uniform(1.5, 4)), t-tb, (7, 5, 3), .042, .45)
def melonfall(t, n, x0, x1, y0, y1, seed, T0, T1):
    for i in range(n):
        r = random.Random(seed+i); ti = lerp(T0, T1, (i+r.random())/n); fl = r.uniform(.75, 1.1); lx, ly = r.uniform(x0, x1), r.uniform(y0, y1); vx, vy = r.uniform(-5, 5), r.uniform(-3, 3); a = t-ti
        if a < 0: continue
        if a < fl: throw(melons[i % len(melons)], (lx-vx*fl, ly-vy*fl, .15+4.905*fl*fl-3.5*fl), (vx, vy, 3.5), a, (5, 3, 6), .1)
        else: splat(i % 13, (lx, ly, .1), a-fl, seed+i)
def s_worker(t, D):                                            # the only calm man alive
    v = 1.28; x = -5.6+v*t; look((x+2.9-.12*t, -9.9, 1.25), (x+.45, -6.0, 1.10), 29, .012, t, f=5.6, focus=(x, -6.6, 1.2)); granny.set(0, -1.45, 0); rev(True); sit("granny", granny); R, r = pose_walk(v*t/.72*PI)
    for q in "RL": arms(R, q, 1.18, .62, .55)
    person("worker", x, -6.7, -PI/2, (R, r))
    for i in range(7): o = trolleys[i]; o.hide_render = False; o.location = (x+1.02+.235*i, -6.7, 0); o.rotation_euler = (0, 0, -PI/2)
    melonfall(t, 24, -5, 7, -5.4, -2.9, 100, -.8, D-.2)
    for i in range(6):                                          # runners behind and in front
        r = random.Random(i+40); s = 1 if i % 2 else -1; x0 = (-9 if s > 0 else 8)-s*2.2*(i//2); y = (-4.6, -5.3, -3.9, -8.1, -4.2, -4.9)[i]; person(f"c{i}", x0+s*3.9*(t-(1.6 if i > 2 else 0)), y+.3*math.sin(t*2+i), -s*PI/2, pose_run(t*12.5+i, i % 3 != 2))
    x2 = 15-9.5*t; drive(actors[7], x2, -4.6+.4*math.sin(t*3), PI/2+.55*math.sin(t*2.3), -x2, .3*math.sin(t*2.3), (0, .05*math.sin(t*2.3)))
    for k in range(6): a = (t*1.8+k/6) % 1; spr("dust", (x2+2.2+a*3, -4.5, .25+a*.7), .25+a*1.2, .4*(1-a)*min(1, a*6), t*.4+k, 80+k)
    te = t-3.2; c = actors[1]                                   # a car cartwheels past in the row behind
    if te > -1.4: q = te+1.4; drive(c, 12-7.5*q, 10.5, PI/2, q*8, 0, (0, 0), max(.0, 5.2*q-3.0*q*q)+.75, roll=q*4.2)
    burst("fire", (4.0, 11, 1.2), te+.9, 9, 4.5, .8, 1.7, 1., .75, 5); burst("smoke", (4.0, 11, 1.6), te+.8, 18, 5, .8, 2.2, .85, 3.6, 6)
    throw(boxes[0], (x+3, -4.2, 1.8), (-2.5, -.5, 4), t-1.0, (4, 3, 2), .1, .25); throw(boxes[1], (x-1, -3.6, 2.2), (1.5, -.3, 4), t-2.6, (3, 5, 2), .1, .25)
def s_duel(t, D):                                              # baguettes at dawn
    look((1.0+2.0*math.sin(.25*t-.35), -10.3+.35*t, 1.12), (.0, -6.4, 1.12), 28, .02, t, f=4, focus=(0, -6.5, 1.2)); granny.set(0, -1.5, 0); rev(True); sit("granny", granny); be = t*1.85; k = be % 1; hit = math.exp(-((k-.5)/.10)**2); n = int(be); lun = .20*math.sin(be*PI)
    for i, (nm, x, h, s) in enumerate((("duelA", -.70, -PI/2, 1), ("duelB", .70, PI/2, -1))):
        a = lerp((n+i) % 2, 1-(n+i) % 2, smooth(.68, 1, k)); R = dict(pelvis=RZ(.55), spine=RX(-.10)@RZ(-.15), head=RZ(-.45)); u = smooth(0, .5, k)-smooth(.55, 1, k); arms(R, "R", lerp(.55-.4*u, .2-1.1*(1-u), a), .95+.25*u, .45-.3*u); arms(R, "L", .75+.15*math.sin(be*3+i), -.35, .8); ad = lun*(1 if i == 0 else 1); legs(R, "R", .62, .55, 0, .05); legs(R, "L", -.42, .22, .2, .05); person(nm, x+ad, -6.5, h, (R, (0, 0, -.12))); b = bags[i]; b.hide_render = False; b.parent = P[nm].grip["R"]; b.location = (0, .29, -.05); b.rotation_euler = (-.42+.3*hit, 0, 0); b.scale = (1.15,)*3
    for i, o in enumerate(crumbs): j = i % 6; tb = (j+.5)/1.85; r = random.Random(i); throw(o, (lun*0+.02, -6.2, 1.42), (r.gauss(0, 1.1), r.gauss(0, 1.1), r.uniform(.2, 2.4)), t-tb, (9, 9, 9), .008, .2)
    x = 5.5-1.28*t; R, r = pose_walk(1.28*t/.72*PI)
    for q in "RL": arms(R, q, 1.18, .62, .55)
    person("worker", x, -4.2, PI/2, (R, r))
    for i in range(9): o = trolleys[i]; o.hide_render = False; o.location = (x-1.02-.235*i, -4.2, 0); o.rotation_euler = (0, 0, PI/2)
    for i in range(3): s = (1, -1, 1)[i]; person(f"c{i+2}", -s*7+s*3.8*(t-.5*i), (-3.5, -3.2, -8.9)[i] if i < 2 else -3.7, -s*PI/2, pose_run(t*12.5+i, 1))
    melonfall(t, 9, -5, 5, -3.9, -2.9, 300, -.6, D-.4); plume("smoke", (-6, 3, 1.5), t, 14, 1.8, .5, .8, .7, 3.4, (.7, .1), 4)
def crowd_stare(t, tgt, shock=True, skip=()):
    for i, (x, y) in enumerate(CROWDPOS):
        if i in skip: continue
        po, h = stare(t, i, tgt, x, y); person(f"c{i}", x, y, h, pose_shock(t, i) if shock and i % 2 else po)
GY = -1.5
def s_freeze(t, D):                                            # silence
    look((-6.4+.35*t, -13.4+.2*t, 2.3), (0, -3.0, 1.0), 33, 0, t); granny.set(0, GY-.10*t, 0, dist=-.1*t); rev(True); sit("granny", granny); wreckage(t); crowd_stare(t, (0, -2)); family(t, True, 0); dad_lying(t, freeze=True); m_ = melons[0]; m_.hide_render = False; k = 3.4*(1-math.exp(-t*.9)); m_.location = (-4.2+k, -8.9+.25*k, .137); m_.rotation_euler = (PI/2, k/.137, 0)
    R, r = pose_stand(t, 3); [arms(R, q, 1.18, .62, .55) for q in "RL"]; person("worker", 8.6, -6.6, PI/2, (R, r))
def s_tick(t, D):                                              # tick... tick... tick
    x, y, h, _, _ = WPOS[1]; wreckage(t); f = fwd(h); look((x+f.x*4.1-1.3+.10*t, y+f.y*4.1-1.5, .62), (x+f.x*2.1-.1, y+f.y*2.1-.35, .72), 44, 0, t, f=2.8, focus=(x+f.x*2.3, y+f.y*2.3-.7, .66)); on = (t*1.5) % 1 < .5; revl[1].node_tree.nodes["glow"].inputs[1].default_value = 16 if on else .15; indl.energy = 9 if on else 0; granny.set(0, GY-.4, 0); rev(True); crowd_stare(t, (0, -2), skip=(5, 9)); family(t, True)
def s_metre(t, D):                                             # one metre
    y = GY-.4-1.0*t/D*.95; look((4.3-.2*t, -7.4, .80), (-.6, -3.4, .85), 33, 0, t, f=5.6, focus=(.7, -3.5, .8)); granny.set(0, y, 0, dist=y, lean=(.003*math.sin(t*22), 0)); rev(True); sit("granny", granny, look_=.25); wreckage(t); plume("white", (-.45, -1.75+y, .22), t, 9, .25, .05, .28, .28, 1.1, (-.1, -.45), 2)
    for i, (x, yy) in enumerate(((-4.4, -2.9), (-4.9, -4.0), (-4.2, -5.2), (-5.3, -6.0), (-4.6, -7.1), (-6.0, -3.3), (-6.3, -5.0))): po, h = stare(t, i, (0, y), x, yy); lean = .16*smooth(0, D, t); po[0]["spine"] = RX(-lean); person(f"c{i}", x, yy, h, po)
def s_milk(t, D):                                              # she has a thought
    fill.data.energy = 24.
    y = GY-1.35; granny.set(0, y, 0); rev(t < .5); look((.42-.03*t, y+3.35-.12*t, 1.30), (-.24, y+.25, 1.06), 62, 0, t, f=4, focus=(-.3, y+.35, 1.1)); wreckage(t); sit("granny", granny, look_=-.35*smooth(.9, 1.5, t)+.35*smooth(2.1, 2.5, t), head=.16*smooth(.7, 1.2, t)-.16*smooth(2.1, 2.5, t), grip_=1); crowd_stare(t, (0, -4), skip=(6,))
def s_back(t, D):                                              # ...and drives back in
    y0 = GY-1.35; k = smooth(.35, 3.9, t); y = lerp(y0, 0, k); look((-4.3+.25*t, -12.6+.35*t, 1.75), (.1, -2.6, .95), 34, 0, t); granny.set(0, y, 0, dist=y, lean=(.012*math.exp(-max(0, t-3.9)*4)*math.cos(max(0, t-3.9)*14)*(t > 3.7), 0)); sit("granny", granny); wreckage(t); family(t, True, 0)
    dad_lying(t, freeze=True); drop = t-4.4
    for i, (x, yy) in enumerate(CROWDPOS):
        if i == 6: continue                                     # would stand in front of the camera
        po, h = stare(t, i, (0, y), x, yy); R, r = pose_shock(t, i) if i % 2 else po; q = smooth(4.3+.06*i, 5.0+.06*i, t); arms(R, "R", lerp(1.2, 1.5, q), .1, .1); arms(R, "L", lerp(1.2, 1.5, q), .1, .1); R["spine"] = RX(-.32*q); R["head"] = RX(-.40*q); person(f"c{i}", x, yy, h, (R, (0, 0, -.01)))
    for j, i in enumerate((3, 1, 0)): x, yy = CROWDPOS[i]; throw(bags[10+j], (x, yy+.35, .8), (.1, .3, 0), drop-.1*j, (1.5, .4, 0), .033, .2)
def s_crane(t, D):                                             # the reveal
    k = smooth(.2, D-.8, t); look((lerp(-2, 21, k), lerp(-13.5, -53, k), lerp(2.2, 29, k)), (lerp(0, 36, k), lerp(-2, -2, k), lerp(1.0, 0, k)), lerp(30, 20.5, k), 0, t); wreckage(t); sit("granny", granny); family(t, True, 0); dad_lying(t, freeze=True)
    for i, (x, yy) in enumerate(CROWDPOS): (R, r), h = stare(t, i, (0, 0) if t < 2.6 or i % 2 else (45, -6), x, yy); R["spine"] = RX(-.32); R["head"] = RX(-.3); person(f"c{i}", x, yy, h, (R, r))
    for i in range(8): plume("smoke", ((-22, 5), (24, 17), (-15, 17), (12, -13), (-24, -12), (21, -5), (-6, 22), (29, 4))[i]+(1.4,), t+3, 9, 2.6, .6, .95, .95, 5.0, (.8, .3), 20+i)
SHOTS = [(s_wide, 2.5), (s_rev, 2.5), (s_heads, 2.), (s_stampede, 3.), (s_hedge, 2.5), (s_heli, 3.), (s_family, 3.5), (s_train, 5.), (s_worker, 6.5), (s_duel, 3.5), (s_freeze, 3.5), (s_tick, 2.5), (s_metre, 4.), (s_milk, 3.5), (s_back, 5.5), (s_crane, 7.)]
CUTS = []; f0 = 0
for fn, d in SHOTS: CUTS.append((f0, f0+round(d*FPS), fn, d)); f0 += round(d*FPS)
TOTAL = f0
def update(f):
    base = int(math.floor(f+.5)) if abs(f-round(f)) < .45 else int(f)
    for a, b, fn, d in CUTS:
        if a <= A_CUR[0] < b:
            if a not in CLEAR:                                  # parked cars that would block this camera are left out for the whole shot
                TRACK.clear(); CLEAR[a] = set()
                for q in ((0, .04, .08, .12, .16, .2) if fn is s_crane else () if fn is s_wide else (0, .25, .5, .75, 1)): reset(); fn(q*d, d)
                for p, tg in TRACK:
                    p, tg = p.xy, tg.xy; L = (tg-p).length; e = (tg-p)/L; nr = Vector((-e.y, e.x))
                    for i, c in enumerate(parked):
                        if c.row > 3: v = Vector(c.root.location.xy)-p; al = v.dot(e); 
                        if c.row > 3 and (v.length < 3.4 or (0 < al < L and abs(v.dot(nr)) < al*.50+2.2)): CLEAR[a].add(i)
            reset(); [parked[i].show(False) for i in CLEAR[a]]; fn((f-a)/FPS, d); return
A_CUR = [0]; CLEAR = {}

r = sc.render; r.engine = "CYCLES"; k = sc.cycles; k.device = "CPU"; k.samples = A.samples; k.use_adaptive_sampling = True; k.adaptive_threshold = .04; k.use_denoising = True; k.denoiser = "OPENIMAGEDENOISE"
k.max_bounces = 6; k.diffuse_bounces = 2; k.glossy_bounces = 3; k.transmission_bounces = 2; k.transparent_max_bounces = 28; k.caustics_reflective = k.caustics_refractive = False; k.sample_clamp_indirect = 4
r.resolution_x = A.width; r.resolution_y = A.width*16//9; r.use_persistent_data = True; r.fps = FPS; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .12; r.image_settings.file_format = "PNG"; os.makedirs(A.out, exist_ok=True)
r.use_motion_blur = not A.noblur; r.motion_blur_shutter = .5
def handler(scene, dg=None): update(scene.frame_current_final)
if __name__ == "__main__":
    print("frames", TOTAL, [c[0] for c in CUTS], flush=True); sc.frame_end = TOTAL
    if r.use_motion_blur: bpy.app.handlers.frame_change_pre.append(handler)
    import time
    for f in ([int(x) for x in A.frames.split(",")] if A.frames else range(A.start, A.end+1)):
        path = f"{A.out}/{f:04d}.png"
        if f >= TOTAL or os.path.exists(path): continue
        t0 = time.time(); A_CUR[0] = f; k.seed = f; r.filepath = path; sc.frame_set(f); update(f); bpy.ops.render.render(write_still=True); print("done", f, round(time.time()-t0, 1), flush=True)
