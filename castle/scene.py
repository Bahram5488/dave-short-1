"""Moonlit castle - every model, material, light and movement is generated here.

  python scene.py --mode real --start 0 --end 239 --out frames/real
  python scene.py --mode toy  --start 0 --end 65  --out frames/toy
Needs: pip install bpy numpy   (Blender as a Python module)
"""
import argparse, math, os, random
import bpy, numpy as np
from mathutils import Vector, noise

ap = argparse.ArgumentParser()
ap.add_argument("--mode", choices=["real", "toy"], default="real")
ap.add_argument("--start", type=int, default=0)
ap.add_argument("--end", type=int, default=0)
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--out", default="frames")
ap.add_argument("--width", type=int, default=720)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--save-blend", default="")
ap.add_argument("--frames", default="", help="render only these, e.g. 60,205")
A = ap.parse_args()
TOY = A.mode == "toy"
FPS = 24
WATER = -5.0
R_ARCH, SPRING = 1.9, 3.2          # gate opening: half-width, height where the arch starts
random.seed(7); rng = np.random.default_rng(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
def smooth(a, b, t):
    t = min(1, max(0, (t - a) / (b - a))); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- materials
class NT:
    def __init__(s, tree): s.t = tree; s.n = tree.nodes; s.l = tree.links
    def __call__(s, kind, inputs=None, **props):
        n = s.n.new(kind)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (inputs or {}).items():
            if hasattr(v, "is_output"): s.l.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    def math(s, op, a, b=0.0, clamp=False):
        return s("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]
    def ramp(s, fac, stops):
        n = s("ShaderNodeValToRGB", {0: fac}); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(0.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = (*c, 1)
        return n.outputs[0]
    def noise(s, vec, scale, detail=6, rough=0.6):
        return s("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs[0]
    def mix(s, fac, a, b, blend="MIX"):
        n = s("ShaderNodeMixRGB", {0: fac, 1: a, 2: b}, blend_type=blend); return n.outputs[0]

FOG = (0.050, 0.085, 0.135, 1)
def with_fog(g, shader, amount=1.0):
    """Cheap, noise-free mist: grows with distance, thickest near the water."""
    if TOY: return shader
    d = g("ShaderNodeCameraData").outputs["View Distance"]
    pos = g("ShaderNodeNewGeometry").outputs["Position"]
    z = g("ShaderNodeSeparateXYZ", {0: pos}).outputs[2]
    dist = g.math("SUBTRACT", 1, g.math("EXPONENT", g.math("MULTIPLY", d, -0.0085)))
    low = g.math("EXPONENT", g.math("MULTIPLY", g.math("MAXIMUM", g.math("ADD", z, 5.0), 0), -0.17))
    drift = g("ShaderNodeVectorMath", {0: pos, 1: (0, 0, 0)}, operation="ADD", name="drift").outputs[0]
    wisps = g.noise(drift, 0.10, 3)
    lowd = g.math("SUBTRACT", 1, g.math("EXPONENT", g.math("MULTIPLY", d, -0.03)))
    low = g.math("MULTIPLY", g.math("MULTIPLY", low, lowd), g.math("MULTIPLY", wisps, 1.5))
    f = g.math("MULTIPLY", g.math("ADD", dist, low), amount, True)
    f = g.math("MULTIPLY", f, g("ShaderNodeLightPath").outputs["Is Camera Ray"])
    em = g("ShaderNodeEmission", {0: FOG, 1: 1.0}).outputs[0]
    return g("ShaderNodeMixShader", {0: f, 1: shader, 2: em}).outputs[0]

def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    g = NT(m.node_tree); g.n.clear(); return m, g
def finish(m, g, shader, fog=1.0):
    o = g("ShaderNodeOutputMaterial"); g.l.new(with_fog(g, shader, fog), o.inputs[0]); return m

def plastic(name, colours):
    """Toy look: glossy plastic, one palette colour per block."""
    m, g = material(name)
    t = g("ShaderNodeAttribute", attribute_name="tint").outputs["Fac"]
    r = g("ShaderNodeValToRGB", {0: t}); r.color_ramp.interpolation = "CONSTANT"; e = r.color_ramp.elements
    while len(e) < len(colours): e.new(0.5)
    for i, c in enumerate(colours): e[i].position = i / len(colours); e[i].color = (*c, 1)
    b = g("ShaderNodeBsdfPrincipled", {"Base Color": r.outputs[0], "Roughness": 0.28, "Coat Weight": 0.3})
    return finish(m, g, b.outputs[0])
RED, BLUE, YEL, TAN, GRN = (.62,.03,.03), (.03,.16,.58), (.85,.47,.03), (.78,.55,.30), (.08,.42,.12)

def stone(name, dark, light, wet=0.0, moss=0.25, toy=(TAN,)):
    if TOY: return plastic(name, toy)
    m, g = material(name)
    p = g("ShaderNodeNewGeometry").outputs["Position"]
    nrm = g("ShaderNodeSeparateXYZ", {0: g("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
    t = g("ShaderNodeAttribute", attribute_name="tint").outputs["Fac"]
    big, mid, fine = g.noise(p, 0.6, 4), g.noise(p, 3.5, 8, .65), g.noise(p, 22, 6, .7)
    v = g.math("ADD", g.math("MULTIPLY", t, 0.42), g.math("MULTIPLY", mid, 0.58))
    col = g.ramp(v, [(0.2, dark), (0.8, light)])
    col = g.mix(0.75, col, g.ramp(fine, [(0.3, (.45,.45,.45)), (0.65, (1.15,1.12,1.08))]), "MULTIPLY")
    col = g.mix(g.math("MULTIPLY", g.ramp(big, [(.45,(0,0,0)), (.7,(1,1,1))]), .55), col, (.035,.032,.030,1))
    mossf = g.math("MULTIPLY", g.ramp(g.noise(p, 1.7, 7), [(.52,(0,0,0)), (.62,(1,1,1))]),
                   g.math("ADD", g.math("MULTIPLY", nrm, .7), .3, True))
    col = g.mix(g.math("MULTIPLY", mossf, moss, True), col, (.030,.048,.012,1))
    pits = g("ShaderNodeTexVoronoi", {"Vector": p, "Scale": 9.0}).outputs[0]
    h = g.math("ADD", g.math("ADD", g.math("MULTIPLY", mid, 1.0), g.math("MULTIPLY", fine, .35)), g.math("MULTIPLY", pits, .35))
    bump = g("ShaderNodeBump", {"Height": h, "Strength": .75, "Distance": .06}).outputs[0]
    dry = g.math("ADD", .62, g.math("MULTIPLY", fine, .35))
    if wet:
        pud = g.math("MULTIPLY", g.ramp(g.noise(p, .9, 4), [(.36,(0,0,0)), (.58,(1,1,1))]), wet)
        rough = g.mix(pud, dry, (.13,.13,.13,1)); col = g.mix(pud, col, g.mix(1, col, (.5,.5,.55,1), "MULTIPLY"))
    else: rough = dry
    b = g("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": rough, "Normal": bump})
    return finish(m, g, b.outputs[0])

def simple(name, col, rough=.6, metal=0.0, toy=None, fog=1.0, bump=0, sheen=0):
    if TOY: return plastic(name, (toy or col[:3],))
    m, g = material(name); p = g("ShaderNodeNewGeometry").outputs["Position"]
    n = g.noise(p, 6, 6)
    c = g.mix(.6, (*col, 1), g.ramp(n, [(.3,(.45,.45,.45)), (.7,(1.3,1.3,1.3))]), "MULTIPLY")
    inp = {"Base Color": c, "Roughness": rough, "Metallic": metal, "Sheen Weight": sheen}
    if bump: inp["Normal"] = g("ShaderNodeBump", {"Height": g.noise(p, 30, 5), "Strength": bump, "Distance": .02}).outputs[0]
    return finish(m, g, g("ShaderNodeBsdfPrincipled", inp).outputs[0], fog)

def wood_mat():
    if TOY: return plastic("wood", (BLUE,))
    m, g = material("wood"); tc = g("ShaderNodeTexCoord").outputs["Object"]
    t = g("ShaderNodeAttribute", attribute_name="tint").outputs["Fac"]
    off = g("ShaderNodeCombineXYZ", {0: 0.0, 1: g.math("MULTIPLY", t, 40), 2: 0.0}).outputs[0]
    v = g("ShaderNodeVectorMath", {0: tc, 1: off}, operation="ADD").outputs[0]
    v = g("ShaderNodeVectorMath", {0: v, 1: (22, 1, 1.1)}, operation="MULTIPLY").outputs[0]
    grain = g.noise(v, 1.2, 9, .65)
    c = g.ramp(grain, [(.3, (.030,.014,.007)), (.72, (.20,.095,.042))])
    c = g.mix(g.math("MULTIPLY", t, .5), c, (.05,.028,.016,1))
    bp = g("ShaderNodeBump", {"Height": grain, "Strength": .8, "Distance": .025}).outputs[0]
    return finish(m, g, g("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .55, "Normal": bp}).outputs[0])

def glow(name, col, strength):
    m, g = material(name)
    e = g("ShaderNodeEmission", {0: (*col, 1), 1: strength}, name="glow")
    o = g("ShaderNodeOutputMaterial"); g.l.new(e.outputs[0], o.inputs[0]); return m

WALL = stone("wall", (.10,.093,.088), (.34,.32,.295), moss=.35, toy=(TAN,TAN,YEL,TAN,TAN,TAN))
TRIM = stone("trim", (.17,.16,.148), (.42,.395,.36), moss=.2, toy=(RED,YEL))
FAR = stone("far", (.085,.083,.085), (.25,.245,.24), moss=.2, toy=(TAN,TAN,TAN,YEL))
ROAD = stone("road", (.055,.052,.05), (.20,.185,.17), wet=1.0, moss=.35, toy=(TAN,BLUE,YEL,TAN,RED,TAN))
MORTAR = stone("mortar", (.05,.047,.044), (.12,.112,.105), toy=((.7,.48,.26),))
ROCK = stone("rock", (.045,.045,.048), (.22,.215,.21), moss=.5, toy=(GRN,))
SLATE = stone("slate", (.022,.026,.035), (.085,.095,.115), moss=.12, toy=(RED,))
INNER = stone("inner", (.25,.20,.15), (.52,.44,.34), moss=0, toy=(TAN,))
WOOD = wood_mat()
IRON = simple("iron", (.045,.045,.05), .45, .9, toy=(.1,.1,.1))
CLOAK = simple("cloak", (.17,.012,.018), .85, toy=RED, bump=.3, sheen=.4)
LEATHER = simple("leather", (.05,.028,.016), .6, toy=BLUE)
BARK = simple("bark", (.06,.04,.028), .9, toy=(.3,.15,.05), bump=.6)
NEEDLE = simple("needle", (.020,.045,.020), .7, toy=GRN)
DRAGON = simple("dragon", (.012,.013,.018), .6, fog=.35)
WINDOW = glow("window", (1, .47, .13), 0.0)
FLAME = glow("flame", (1, .36, .06), 0.0)
LANT = glow("lantern", (1, .52, .16), 45)
INGLOW = glow("inglow", (1, .72, .40), 7)

# ---------------------------------------------------------------- mesh helpers
def add_mesh(name, V, F, mat, tint=None, flat=False, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V] if not isinstance(V, np.ndarray) else V.tolist(), [],
                   F.tolist() if isinstance(F, np.ndarray) else F)
    me.materials.append(mat)
    if tint is not None: me.attributes.new("tint", "FLOAT", "POINT").data.foreach_set("value", np.asarray(tint, np.float32))
    me.polygons.foreach_set("use_smooth", [not flat] * len(me.polygons)); me.update()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def cube_template(n):
    """Cube surface as an n x n grid per side, welded."""
    idx, V, F = {}, [], []
    def vid(p):
        k = tuple(round(c, 5) for c in p)
        if k not in idx: idx[k] = len(V); V.append(k)
        return idx[k]
    s = [-1, -.86] + list(np.linspace(-.86, .86, n)[1:-1]) + [.86, 1]
    for ax in range(3):
        for sg in (-1, 1):
            for i in range(len(s) - 1):
                for j in range(len(s) - 1):
                    q = []
                    for a, b in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)):
                        p = [0, 0, 0]; p[ax] = sg; p[(ax+1) % 3] = s[a]; p[(ax+2) % 3] = s[b]; q.append(vid(p))
                    F.append(q if sg > 0 else q[::-1])
    return np.array(V), np.array(F)
TPL = {k: cube_template(k) for k in (2, 4)}

class Stones:
    """Collects many individually worn blocks into one mesh."""
    def __init__(s, detail=2, wear=.035, bevel=.05):
        s.T, s.Fq = TPL[detail]; s.wear, s.bev = wear, bevel; s.V, s.F, s.C, s.n = [], [], [], 0
    def add(s, c, size, axes=None):
        h = np.array(size) / 2; r = min(s.bev, h.min() * .6) * rng.uniform(.6, 1.3)
        inner = np.clip(s.T * h, -(h - r), h - r); out = s.T * h - inner
        L = np.linalg.norm(out, axis=1, keepdims=True); P = inner + out / np.maximum(L, 1e-6) * np.minimum(L, r)
        if not TOY and s.wear:
            ph = rng.uniform(0, 6.3, (3, 3)); k = rng.uniform(1.5, 5, (3, 3)); amp = min(s.wear, h.min() * .25)
            P = P + amp * np.sin(P @ k + ph[0]) * np.sin(P[:, [1, 2, 0]] @ k.T + ph[1])
            P[:, 2] += P[:, 0] * rng.normal(0, .012)
        if axes is not None: P = P @ np.array(axes)
        s.V.append(P + np.array(c)); s.F.append(s.Fq + s.n); s.C.append(np.full(len(P), rng.random())); s.n += len(P)
    def build(s, name, mat, parent=None):
        return add_mesh(name, np.vstack(s.V), np.vstack(s.F), mat, np.concatenate(s.C), parent=parent)

def rows(z0, z1, h):
    n = max(1, round((z1 - z0) / h)); e = np.linspace(z0, z1, n + 1)
    e[1:-1] += rng.uniform(-.12, .12, n - 1) * h; return list(zip(e[:-1], e[1:]))
def split(a, b, w):
    out = [a]
    while b - out[-1] > w * 1.6: out.append(out[-1] + w * rng.uniform(.65, 1.35))
    out.append(b); return list(zip(out[:-1], out[1:]))

def wall(st, origin, u, n, width, z0, z1, w=.9, h=.45, d=.5, hole=None):
    """Coursed masonry facing direction n. hole(za, zb) -> half-width of the opening."""
    u, n = np.array(u, float), np.array(n, float); O = np.array(origin, float)
    for za, zb in rows(z0, z1, h):
        hw = hole(za, zb) if hole else 0
        spans = [(-width/2, -hw), (hw, width/2)] if hw else [(-width/2, width/2)]
        for a, b in spans:
            for p, q in split(a, b, w):
                c = O + u * (p + q) / 2 + n * rng.uniform(-.05, .05); c[2] += (za + zb) / 2
                st.add(c, (q - p - .02, d, zb - za - .02), (u, n, (0, 0, 1)))

def box(name, c, s, mat, parent=None):
    st = Stones(2, 0, .03); st.add(c, s); return st.build(name, mat, parent)

def round_tower(st, cx, cy, r, z0, z1, h=.55, w=.95, d=.45):
    for za, zb in rows(z0, z1, h):
        n = max(8, int(2 * math.pi * r / w)); ph = rng.uniform(0, 6.3)
        for i in range(n):
            a = ph + 2 * math.pi * i / n; o = np.array((math.cos(a), math.sin(a), 0)); u = np.array((-o[1], o[0], 0))
            st.add((cx + o[0]*r, cy + o[1]*r, (za+zb)/2), (2*math.pi*r/n*1.03, d, zb-za-.02), (u, o, (0,0,1)))

def cone(name, cx, cy, r, z, h, mat, n=28, sides_square=False):
    """Slate spire: overlapping rings of tiles with a slight flare."""
    st = Stones(2, .015, .02); rowsn = max(5, int(h / .42))
    for i in range(rowsn):
        t = i / rowsn; rr = r * (1 - t) ** 1.12 + .05; m = max(5, int(2*math.pi*rr/.5))
        sl = math.atan2(r, h); ph = (i % 2) * math.pi / m
        for k in range(m):
            a = ph + 2*math.pi*k/m; o = np.array((math.cos(a), math.sin(a), 0)); u = np.array((-o[1], o[0], 0))
            up = -o * math.sin(sl) + np.array((0, 0, math.cos(sl))); nn = np.cross(up, u); nn = -nn if nn @ o < 0 else nn
            st.add((cx+o[0]*rr, cy+o[1]*rr, z+h*t), (2*math.pi*rr/m*1.12, .12, h/rowsn*1.6), (u, nn, up))
    st.build(name, mat)
    tube(name+"tip", [(cx,cy,z+h-.4), (cx,cy,z+h+1.2)], [.07,.02], IRON)

def tube(name, pts, rad, mat, n=10, parent=None):
    V, F = [], []
    pts = [Vector(p) for p in pts]
    for i, p in enumerate(pts):
        d = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        a = d.orthogonal().normalized(); b = d.cross(a)
        for k in range(n):
            t = 2*math.pi*k/n; V.append(p + (a*math.cos(t) + b*math.sin(t)) * rad[i])
    for i in range(len(pts)-1):
        for k in range(n): F.append([i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k])
    F += [list(range(n))[::-1], list(range((len(pts)-1)*n, len(pts)*n))]
    return add_mesh(name, V, F, mat, [0.1]*len(V), parent=parent)

# ---------------------------------------------------------------- bridge
road = Stones(4, .03, .06); y = -46.0
while y < 0:
    d = rng.uniform(.55, .85)
    for a, b in split(-2.55, 2.55, .85):
        road.add(((a+b)/2, y+d/2, -.2 + rng.uniform(-.035, .035)), (b-a-.035, d-.035, .4))
    y += d
road.build("road", ROAD)
par = Stones(4, .035, .07)
for sx in (-1, 1):
    for za, zb, w, th in ((-.6, .0, 1.3, .62), (.0, .5, 1.1, .5), (.5, .88, 1.0, .5), (.88, 1.1, 1.5, .72)):
        for a, b in split(-46, -.4, w):
            par.add((sx*2.85 + rng.uniform(-.02,.02), (a+b)/2, (za+zb)/2), (th, b-a-.02, zb-za-.015))
par.build("parapet", WALL)
box("deck", (0, -23, -.65), (5.6, 46, .5), MORTAR)
piers = Stones(2, .05, .08)
for py in (-40, -30, -20, -10):
    for za, zb in rows(-9, -.7, .6):
        t = max(0, (za + 4) / 3.4); grow = 1.1 + 2.7 * max(0, t) ** 2.2
        for sx in (-1, 1):
            for a, b in split(py-grow, py+grow, 1.2): piers.add((sx*2.7, (a+b)/2, (za+zb)/2), (.7, b-a-.02, zb-za-.02))
        for a, b in split(-2.7, 2.7, 1.1): piers.add(((a+b)/2, py-grow, (za+zb)/2), (b-a, .6, zb-za-.02))
    box("core", (0, py, -5), (5, 1.8, 9), MORTAR)
piers.build("piers", WALL)

# ---------------------------------------------------------------- gatehouse
RING = .72
def gate_hole(za, zb):
    R = R_ARCH + RING - .1
    if za < SPRING: return R
    return math.sqrt(max(0, R*R - (za - SPRING)**2)) if za - SPRING < R else 0
gs = Stones(4, .05, .07)
wall(gs, (0, 0, 0), (1,0,0), (0,-1,0), 7.4, -.3, 8.6, hole=gate_hole)
for sx in (-1, 1):                                            # projecting buttress towers
    X = sx * 4.6
    wall(gs, (X, -1.0, 0), (1,0,0), (0,-1,0), 2.3, -6, 9.4, w=1.0, h=.55)
    wall(gs, (X - sx*1.0, -.1, 0), (0,1,0), (-sx,0,0), 1.9, -.6, 9.4, w=.8, h=.55)
    wall(gs, (X + sx*1.0, 2, 0), (0,1,0), (sx,0,0), 6, -6, 9.4, w=1.0, h=.55)
    box("bcore", (X, 1.9, 1.6), (1.7, 5.4, 15.4), MORTAR)
gs.build("gatewall", WALL)
tr = Stones(4, .03, .06)
nv = 17
for i in range(nv):                                           # arch voussoirs
    a = math.pi * (i + .5) / nv; o = np.array((math.cos(a), 0, math.sin(a))); u = np.array((-o[2], 0, o[0]))
    ln = RING + (.28 if i == nv // 2 else rng.uniform(-.05, .05))
    tr.add(np.array((0, -.22, SPRING)) + o*(R_ARCH + ln/2), (math.pi*(R_ARCH+.36)/nv*.96, .75, ln), (u, (0,1,0), o))
for sx in (-1, 1):
    for za, zb in rows(-.2, SPRING, .5): tr.add((sx*(R_ARCH+.36), -.22, (za+zb)/2), (rng.uniform(.62,.85), .75, zb-za-.02))
def crown(x0, x1, y, z, axis=0):                              # corbels + cornice + battlements
    for a, b in split(x0, x1, .62):
        tr.add(((a+b)/2, y-.25, z-.35), (.34, .75, .6))
    for a, b in split(x0-.15, x1+.15, 1.0): tr.add(((a+b)/2, y-.3, z+.12), (b-a-.02, 1.0, .34))
    n = max(2, round((x1-x0)/1.15)); w = (x1-x0)/n
    for i in range(n):
        if i % 2 == 0: tr.add((x0+w*(i+.5), y-.35, z+.75), (w*1.02, .6, .95))
    for a, b in split(x0, x1, 1.0): tr.add(((a+b)/2, y-.3, z+.42), (b-a-.02, .55, .3))
crown(-3.4, 3.4, -.1, 8.8)
for sx in (-1, 1): crown(sx*4.6-1.25, sx*4.6+1.25, -1.1, 9.6)
tr.build("trim", TRIM)
# mortar plate behind the stones, with an arch-shaped hole
arc = [(-R_ARCH-.1, -.5)] + [(-(R_ARCH+.1)*math.cos(math.pi*i/24), SPRING+(R_ARCH+.1)*math.sin(math.pi*i/24)) for i in range(25)] + [(R_ARCH+.1, -.5)]
V, F = [], []
for i, (x, z) in enumerate(arc): V += [(x, .12, z), (x*1.9, .12, 9 if 0 < i < len(arc)-1 else -.5)]
for i in range(len(arc)-1): F.append([2*i, 2*i+2, 2*i+3, 2*i+1])
add_mesh("plate", V, F, MORTAR, [.5]*len(V), flat=True)
box("roof", (0, 3, 8.8), (9, 5.6, .4), MORTAR)

# ---- vaulted hall behind the doors
def arch_strip(R, sp, y0, y1, n=28):
    pts = [(-R, -.05)] + [(-R*math.cos(math.pi*i/n), sp+R*math.sin(math.pi*i/n)) for i in range(n+1)] + [(R, -.05)]
    V, F = [], []
    for x, z in pts: V += [(x, y0, z), (x, y1, z)]
    for i in range(len(pts)-1): F.append([2*i, 2*i+1, 2*i+3, 2*i+2])
    return V, F
V, F = arch_strip(2.5, 3.3, .1, 17); add_mesh("hall", V, F, INNER, [.6]*len(V))
rib = Stones(2, .02, .04)
for ry in np.arange(1.6, 17, 2.2):
    for i in range(15):
        a = math.pi*(i+.5)/15; o = np.array((math.cos(a),0,math.sin(a))); u = np.array((-o[2],0,o[0]))
        rib.add(np.array((0,ry,3.3))+o*2.28, (.51,.5,.42), (u,(0,1,0),o))
    for sx in (-1,1):
        for za, zb in rows(0,3.3,.65): rib.add((sx*2.28,ry,(za+zb)/2), (.42,.5,zb-za-.015))
y = 0.0
while y < 17:
    for a, b in split(-2.5, 2.5, 1.0): rib.add(((a+b)/2, y+.45, -.12), (b-a-.02, .88, .2))
    y += .9
rib.build("ribs", INNER)
V = [(-1.15,16.8,1.2),(1.15,16.8,1.2)] + [(1.15*math.cos(math.pi*i/16),16.8,3.6+1.15*math.sin(math.pi*i/16)) for i in range(17)]
add_mesh("hallwindow", V, [list(range(len(V)))], INGLOW)
for x in (-.55, 0, .55): tube("mull", [(x,16.7,1.2),(x,16.7,4.7)], [.04,.04], IRON)
for z in (2, 2.8, 3.6): tube("mull", [(-1.15,16.7,z),(1.15,16.7,z)], [.04,.04], IRON)
box("hallend", (0, 17.2, 3), (6, .3, 7), INNER)

# ---- doors
hinges = []
for sx in (-1, 1):
    e = bpy.data.objects.new("hinge", None); scene.collection.objects.link(e); e.location = (sx*R_ARCH, .35, 0); hinges.append(e)
    pl = Stones(4, .008, .02); n = 6; w = R_ARCH / n
    for i in range(n):
        xc = R_ARCH - w*(i+.5); top = SPRING + math.sqrt(max(0, R_ARCH**2 - (xc + w*.2)**2)) - .02
        pl.add((-sx*w*(i+.5), 0, top/2), (w-.018, .14, top))
    pl.build("planks", WOOD, e)
    ir = Stones(2, 0, .015)
    for z in (.55, 1.75, 2.95):
        ir.add((-sx*R_ARCH*.47, -.09, z), (R_ARCH*.9, .04, .15))
        for i in range(n): ir.add((-sx*w*(i+.5), -.125, z), (.07, .05, .07))
    ir.build("bands", IRON, e)
    ring = [(-sx*(R_ARCH-.28)+.13*math.cos(t), -.15, 1.45+.13*math.sin(t)) for t in np.linspace(0, 2*math.pi, 20)]
    tube("ring", ring, [.02]*20, IRON, 6, e)

# ---- torches
torches = []
def lamp(name, loc, col, power, size=.12, kind="POINT"):
    l = bpy.data.lights.new(name, kind); l.color = col; l.energy = power
    if kind == "POINT": l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l); o.location = loc; scene.collection.objects.link(o); return o
def flame_mesh(name, s):
    V, F = [], []; H, N = 12, 12
    for i in range(H):
        t = i/(H-1); r = s*.32*math.sin(math.pi*min(1, t*.93+.07))**.8*(1-t*.55)
        for k in range(N): V.append((r*math.cos(2*math.pi*k/N), r*math.sin(2*math.pi*k/N), s*1.5*t))
    for i in range(H-1):
        for k in range(N): F.append([i*N+k, i*N+(k+1)%N, (i+1)*N+(k+1)%N, (i+1)*N+k])
    return add_mesh(name, V, F, FLAME)
for sx in (-1, 1):
    x = sx*3.02
    tube("arm", [(x,-.2,2.35),(x,-.5,2.4),(x,-.62,2.75)], [.035,.035,.04], IRON)
    tube("cup", [(x,-.62,2.7),(x,-.62,2.82),(x,-.62,3.0)], [.05,.13,.17], IRON, 14)
    fl = flame_mesh("flame", .42); fl.location = (x,-.62,2.92)
    torches.append((fl, fl.data.vertices[:] and np.array([v.co[:] for v in fl.data.vertices]), lamp("torch", (x,-.85,3.35), (1,.44,.14), 0)))
hall_lamps = [lamp("hall", (0, yy, 3.6), (1,.60,.28), 0, .4) for yy in (3.8, 8.2, 12.6)]

# ---------------------------------------------------------------- castle behind
far = Stones(2, .05, .08); win = []; ftr = Stones(2, .03, .06)
def tower(x, y, r, z0, z1, spire, windows=()):
    round_tower(far, x, y, r, z0, z1)
    add_mesh("core", *arch_core(x, y, r-.12, z0, z1), MORTAR, [.5]*48)
    for i in range(int(2*math.pi*(r+.3)/.7)):                 # corbel ring
        a = 2*math.pi*i/int(2*math.pi*(r+.3)/.7); o = np.array((math.cos(a),math.sin(a),0)); u = (-o[1],o[0],0)
        ftr.add((x+o[0]*(r+.2),y+o[1]*(r+.2),z1-.3), (.36,.7,.6), (u,o,(0,0,1)))
        ftr.add((x+o[0]*(r+.25),y+o[1]*(r+.25),z1+.1), (.76,.8,.3), (u,o,(0,0,1)))
        if not spire and i % 2 == 0: ftr.add((x+o[0]*(r+.3),y+o[1]*(r+.3),z1+.7), (.78,.5,.95), (u,o,(0,0,1)))
    if spire: cone("spire", x, y, r+.55, z1+.2, spire, SLATE)
    for a, z in windows: window(x+math.sin(a)*(r+.2), y-math.cos(a)*(r+.2), z, a)
def arch_core(x, y, r, z0, z1, n=24):
    V = [(x+r*math.cos(2*math.pi*k/n), y+r*math.sin(2*math.pi*k/n), z) for z in (z0, z1) for k in range(n)]
    return V, [[k,(k+1)%n,n+(k+1)%n,n+k] for k in range(n)] + [list(range(n,2*n))]
def window(x, y, z, a=0, w=.42, h=1.5):
    ux, uy, nx, ny = math.cos(a), math.sin(a), math.sin(a), -math.cos(a)
    pts = [(-w,0),(w,0),(w,h)] + [(w*math.cos(t), h+w*1.5*math.sin(t)) for t in np.linspace(.4,2.75,7)] + [(-w,h)]
    V = [(x+u*ux+nx*.06, y+u*uy+ny*.06, z+v) for u, v in pts]
    add_mesh("win", V, [list(range(len(V)))], WINDOW)
    for sx in (-1,1): ftr.add((x+sx*(w+.12)*ux+nx*.1, y+sx*(w+.12)*uy+ny*.1, z+h/2), (.24,.34,h+.1), ((ux,uy,0),(nx,ny,0),(0,0,1)))
    ftr.add((x+nx*.12,y+ny*.12,z-.12), (w*2+.7,.5,.2), ((ux,uy,0),(nx,ny,0),(0,0,1)))
    for i in range(7):
        t = math.pi*(i+.5)/7; o2 = (math.cos(t), math.sin(t)*1.45); L = math.hypot(*o2)
        axu = np.array((-o2[1]/L*ux, -o2[1]/L*uy, o2[0]/L)); axo = np.array((o2[0]/L*ux, o2[0]/L*uy, o2[1]/L))
        ftr.add((x+o2[0]*(w+.13)*ux+nx*.1, y+o2[0]*(w+.13)*uy+ny*.1, z+h+o2[1]*(w+.1)), (.3,.34,.24), (axu,(nx,ny,0),axo))
    for zz in (h*.4, h*.85): tube("bar", [(x-w*ux+nx*.1,y-w*uy+ny*.1,z+zz),(x+w*ux+nx*.1,y+w*uy+ny*.1,z+zz)], [.025]*2, IRON, 5)
    tube("bar", [(x+nx*.1,y+ny*.1,z),(x+nx*.1,y+ny*.1,z+h+w)], [.025]*2, IRON, 5)
def block(cx, y, w, z0, z1, depth, roof=0, passage=False):
    wall(far, (cx,y,0), (1,0,0), (0,-1,0), w, z0, z1, 1.1, .6, .5, hole=(lambda a, b: 3.0 if a < 6.4 else 0) if passage else None)
    for sx in (-1,1): wall(far, (cx+sx*w/2,y+depth/2,0), (0,1,0), (sx,0,0), depth, z0, z1, 1.1, .6, .5)
    if passage:                                               # leave room for the vaulted hall
        for sx in (-1,1): box("k", (sx*(w/4+1.5),y+depth/2+.1,(z0+z1)/2), (w/2-3.1,depth-.2,z1-z0-.1), MORTAR)
        box("k", (0,y+depth/2+.1,7.4), (6.2,depth-.2,2), MORTAR)
    else: box("k", (cx,y+depth/2+.1,(z0+z1)/2), (w-.3,depth-.2,z1-z0-.1), MORTAR)
    if roof:
        L = math.hypot(depth/2, roof); st = Stones(2,.015,.02); m = int(L/.5)
        for i in range(m):
            t = (i+.5)/m
            for a, b in split(cx-w/2-.3, cx+w/2+.3, .6):
                st.add(((a+b)/2, y-.4+t*(depth/2+.4), z1+t*roof), (b-a+.01,.12,L/m*1.5), ((1,0,0),(0,-roof/L,(depth/2)/L),(0,(depth/2)/L,roof/L)))
        st.build("roof", SLATE)
    else:
        for i, (a, b) in enumerate(split(cx-w/2, cx+w/2, .8)):
            if i % 2 == 0: ftr.add(((a+b)/2,y-.1,z1+.45), (b-a,.6,.95))
        for a, b in split(cx-w/2-.1, cx+w/2+.1, 1.0): ftr.add(((a+b)/2,y-.15,z1-.05), (b-a,.9,.3))
block(0, 6, 26, -4, 8.5, 3, passage=True)                                   # curtain wall
block(0, 18, 13, 0, 17, 9, roof=6)                            # great hall
for x in (-4.3, -1.5, 1.5, 4.3): window(x, 17.75, 12.4, 0, .5, 2.0)
tower(-8.3, 15, 2.3, -2, 20, 9, ((.35,16.5),(-.1,12),(.5,8.8)))
tower(8.6, 16, 2.0, -2, 17.5, 8, ((-.4,14),(.1,10.5)))
tower(3.4, 27, 2.9, 0, 28, 12, ((-.25,24),(-.3,19.5)))
tower(-3.2, 24, 1.6, 0, 24.5, 8, ((.1,21.5),))
tower(-13.6, 7, 2.5, -8, 11.5, 0, ((.45,8),))
tower(14, 7.5, 2.4, -8, 12.5, 6.5, ((-.5,9.3),(-.4,5.6)))
far.build("farwalls", FAR); ftr.build("fartrim", TRIM)

# ---------------------------------------------------------------- rocks
def fbm_rock(name, c, s, seed, sub=6):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3 if TOY else sub); o = bpy.context.object; o.name = name; me = o.data
    off = Vector((seed*13.7, seed*3.1, seed*7.7)); sv = Vector(s)
    for v in me.vertices:
        p = Vector((v.co.x*sv.x, v.co.y*sv.y, v.co.z*sv.z))
        if TOY: v.co = p + Vector((0,0,0)); continue
        q = p*.22 + off; d = noise.ridged_multi_fractal(q, .9, 2.1, 7, 1.0, 2.0)
        cr = noise.fractal(Vector((p.x*.7,p.y*.7,p.z*.16))+off, .8, 2.2, 6)
        v.co = p + v.normal * ((d-1.1)*min(s)*.20 + cr*min(s)*.22)
    o.location = c; me.materials.append(ROCK); me.polygons.foreach_set("use_smooth", [not TOY]*len(me.polygons)); return o
for i, (c, s) in enumerate([((-10,4,-5),(6,4.5,8)), ((10.5,3.5,-5),(6,4,7)), ((-17,9,-5),(8,7,10)), ((18,10,-5),(8,7,10)),
        ((0,20,-10),(17,10,8)), ((-7,-1.5,-6),(2.6,2.4,4.6)), ((7.6,-2,-6),(2.6,2.6,4.2)), ((-13,-6,-6),(2.6,2.2,3)),
        ((12,-9,-6),(2.2,2.4,3.2)), ((-27,16,-6),(9,8,8)), ((29,18,-6),(10,8,9)), ((8.5,-15,-5.6),(1.5,1.2,1.4)), ((-9,-14,-5.6),(1.4,1.6,1.2))]):
    fbm_rock(f"rock{i}", c, s, i+1)
for i, (c, s) in enumerate([((-70,120,-8),(50,20,24)), ((60,140,-8),(60,20,30)), ((0,170,-8),(70,20,20))]): fbm_rock(f"hill{i}", c, s, 40+i, 5)

# ---------------------------------------------------------------- pines
def pine(seed):
    r = random.Random(seed); H = 9.0; V, F = [], []
    def tri(a, b, c): n = len(V); V.extend((a,b,c)); F.append((n,n+1,n+2))
    z = 1.0
    while z < H-.15:
        t = (z-1)/(H-1); L = 2.5*(1-t)**.85*r.uniform(.8,1.1)+.12; nb = r.randint(7,10) if t < .85 else 5; ph = r.random()*6.3
        for k in range(nb):
            a = ph+2*math.pi*k/nb+r.uniform(-.25,.25); l = L*r.uniform(.7,1.12); dr = r.uniform(.25,.5)*(1-t*.8)
            d = Vector((math.cos(a),math.sin(a),0)); s = Vector((-d.y,d.x,0)); m = max(5, int(l/.085))
            for j in range(m):
                u = (j+.5)/m; p = d*(l*u)+Vector((0,0,z-dr*l*u*u*.9+.12*l*u*u*u)); tl = (.10+.42*(1-u)*min(1,u*5))*(l/1.8)**.5
                for sg in (-1,1):
                    tip = p+s*(sg*tl)+d*(tl*.75)+Vector((0,0,-tl*r.uniform(.15,.5)))
                    w = d*.035; tri(p-w, p+w, tip)
                    for q in (.35,.6,.85):                    # needles along each twig
                        b = p.lerp(tip,q); nl=.13
                        tri(b-d*.02, b+d*.02, b+d*nl+Vector((0,0,r.uniform(-.09,.05)))); tri(b-s*.02, b+s*.02, b+s*(sg*nl)+Vector((0,0,r.uniform(-.10,.02))))
        z += r.uniform(.20,.32)*(1.15-t*.45)
    me = bpy.data.meshes.new("pine"); me.from_pydata([v[:] for v in V], [], F); me.materials.append(NEEDLE); return me
def put(me, loc, s, rz):
    o = bpy.data.objects.new("i", me); o.location = loc; o.scale = (s,s,s*random.uniform(.95,1.2)); o.rotation_euler = (random.uniform(-.04,.04),random.uniform(-.04,.04),rz)
    scene.collection.objects.link(o)
if TOY:
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.7, depth=8, location=(0,0,0)); o = bpy.context.object
    o.data.transform(__import__("mathutils").Matrix.Translation((0,0,5))); o.data.materials.append(NEEDLE); PINES = [o.data]; o.location=(0,0,-90)
else: PINES = [pine(s) for s in range(4)]
trunk = tube("trunk", [(0,0,-1.5),(0,0,4),(0,0,8.9)], [.17,.1,.015], BARK); trunk.location = (0,0,-90)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); placed = []; tries = 0
while len(placed) < 95 and tries < 4000:
    tries += 1; x = random.uniform(-36,36); y = random.uniform(-12,30)
    if abs(x) < 6.9 or (abs(x) < 17 and y > 5.2) or any((x-a)**2+(y-b)**2 < 1.6 for a,b in placed): continue
    ok, loc, nor, _, ob, _ = scene.ray_cast(dg, (x,y,45), (0,0,-1))
    if not ok or not ob.name.startswith("rock") or nor.z < .1 or loc.z < -4.2: continue
    placed.append((x,y)); s = random.uniform(.55,1.05); rz = random.random()*6.3
    st0 = random.getstate(); put(random.choice(PINES), loc, s, rz); put(trunk.data, loc, s, rz)

print("pines", len(placed), "near", sum(abs(a)<13 and b<6 for a,b in placed), flush=True)
# ---------------------------------------------------------------- water, sky, moon
m, g = material("water"); p = g("ShaderNodeNewGeometry").outputs["Position"]
mv = g("ShaderNodeVectorMath", {0: p, 1: (0,0,0)}, operation="ADD", name="flow").outputs[0]
h = g.math("ADD", g.noise(mv, .55, 3), g.math("MULTIPLY", g.noise(mv, 2.6, 4), .22))
bp = g("ShaderNodeBump", {"Height": h, "Strength": .22, "Distance": .35}).outputs[0]
finish(m, g, g("ShaderNodeBsdfPrincipled", {"Base Color": (.02,.32,.38,1) if TOY else (.004,.012,.018,1), "Roughness": .2 if TOY else .045, "IOR": 1.33, "Specular IOR Level": .5 if TOY else .9, "Normal": bp}).outputs[0], .8)
add_mesh("water", [(-300,-80,WATER),(300,-80,WATER),(300,400,WATER),(-300,400,WATER)], [[0,1,2,3]], m)
WATERMAT = m

MOON_DIR = Vector((.19, 1, .79)).normalized()
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True; g = NT(w.node_tree); g.n.clear()
gen = g("ShaderNodeTexCoord").outputs["Generated"]; zz = g("ShaderNodeSeparateXYZ", {0: gen}).outputs[2]
if TOY:
    sky = g.ramp(zz, [(0,(.42,.66,.88)), (.6,(.10,.30,.66))]); strength = .9
else:
    sky = g.ramp(zz, [(0,(.050,.085,.135)), (.25,(.020,.042,.082)), (.8,(.005,.011,.028))])
    dotm = g("ShaderNodeVectorMath", {0: gen, 1: MOON_DIR}, operation="DOT_PRODUCT").outputs["Value"]
    halo = g.math("ADD", g.math("MULTIPLY", g.math("POWER", g.math("MAXIMUM", dotm, 0), 220), .16), g.math("MULTIPLY", g.math("POWER", g.math("MAXIMUM", dotm, 0), 22), .055))
    cl = g("ShaderNodeVectorMath", {0: gen, 1: (1.6,1.6,5.5)}, operation="MULTIPLY").outputs[0]
    cl = g("ShaderNodeVectorMath", {0: cl, 1: (0,0,0)}, operation="ADD", name="clouds").outputs[0]
    cloud = g.ramp(g.noise(cl, 1.7, 9, .58), [(.46,(0,0,0)), (.72,(1,1,1))])
    vor = g("ShaderNodeTexVoronoi", {"Vector": gen, "Scale": 95.0})
    star = g.math("LESS_THAN", vor.outputs[0], .055)
    br = g("ShaderNodeSeparateXYZ", {0: vor.outputs[1]}).outputs[0]
    star = g.math("MULTIPLY", g.math("MULTIPLY", star, g.math("POWER", br, 5)), g.math("SUBTRACT", 1.0, cloud, True))
    sky = g.mix(1, sky, g("ShaderNodeCombineXYZ", {0: star, 1: star, 2: g.math("MULTIPLY", star, 1.15)}).outputs[0], "ADD")
    lit = g.math("ADD", .035, g.math("MULTIPLY", halo, 2.6))
    ccol = g("ShaderNodeCombineXYZ", {0: g.math("MULTIPLY", lit, .8), 1: g.math("MULTIPLY", lit, .95), 2: g.math("MULTIPLY", lit, 1.2)}).outputs[0]
    sky = g.mix(g.math("MULTIPLY", cloud, .75), sky, ccol)
    sky = g.mix(1, sky, g("ShaderNodeCombineXYZ", {0: g.math("MULTIPLY", halo, .75), 1: g.math("MULTIPLY", halo, .9), 2: halo}).outputs[0], "ADD"); strength = 1.0
g.l.new(g("ShaderNodeBackground", {0: sky, 1: strength}).outputs[0], g("ShaderNodeOutputWorld").inputs[0])

sun = lamp("sun", (0,0,0), (1,.95,.86) if TOY else (.60,.76,1.0), 3.6 if TOY else .85, kind="SUN"); sun.data.angle = .02
sun.rotation_euler = Vector((-.55,.62,-.75) if TOY else (.72,.62,-.62)).to_track_quat("-Z","Y").to_euler()
if not TOY:
    rim = lamp("moonrim", (0,0,0), (.62,.78,1), 1.5, kind="SUN"); rim.data.angle = .03; rim.rotation_euler = (-MOON_DIR).to_track_quat("-Z","Y").to_euler()
    m, g = material("moon"); gg = g("ShaderNodeTexCoord").outputs["Object"]
    mare = g.ramp(g.noise(gg, 1.5, 5, .55), [(.40,(.42,.46,.52)), (.60,(1,.98,.93))])
    crat = g.ramp(g.noise(gg, 7, 8, .7), [(.3,(.7,.7,.7)), (.65,(1.1,1.1,1.1))])
    e = g("ShaderNodeEmission", {0: g.mix(1, mare, crat, "MULTIPLY"), 1: 1.35}).outputs[0]
    g.l.new(e, g("ShaderNodeOutputMaterial").inputs[0])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1); moon = bpy.context.object
    moon.data.materials.append(m); moon.scale = (23,23,23); moon.visible_shadow = False; moon.visible_diffuse = False

# ---------------------------------------------------------------- the traveller
hero = bpy.data.objects.new("hero", None); scene.collection.objects.link(hero)
CN, CH = 96, 44
def cloak_verts(ph):
    """Hood + cloak surface. ph = walk phase; folds sway and trail behind the step."""
    out = np.zeros((CH, CN, 3)); th = np.linspace(0, 2*math.pi, CN, endpoint=False)
    prof = [(0,.44),(.12,.41),(.45,.335),(.85,.285),(1.15,.265),(1.36,.245),(1.46,.185),(1.52,.135),(1.58,.145),(1.68,.165),(1.79,.150),(1.88,.095),(1.93,.012)]
    zs = np.interp(np.linspace(0,1,CH), np.linspace(0,1,len(prof)), [a for a,_ in prof]); rs = np.interp(np.linspace(0,1,CH), np.linspace(0,1,len(prof)), [b for _,b in prof])
    for i,(z,r) in enumerate(zip(zs,rs)):
        low = max(0, 1-z/1.4)**1.1
        fold = 1+low*(.10*np.sin(9*th+1.2*math.sin(ph)+z*1.5)+.055*np.sin(17*th-ph*.5+2*z)+.04*np.sin(5*th+ph))
        sx = r*fold*(1.08 if z < 1.4 else .92); sy = r*fold*(.80 if z < 1.4 else 1.0)
        out[i,:,0] = np.cos(th)*sx+low*.05*math.sin(ph-z*2)
        out[i,:,1] = np.sin(th)*sy-low*(.13+.05*math.sin(2*ph-z*3))+(.03 if z > 1.5 else 0)
        out[i,:,2] = z+.045+low*.03*np.sin(6*th+ph*2)
    return out.reshape(-1,3)
F = [[i*CN+k, i*CN+(k+1)%CN, (i+1)*CN+(k+1)%CN, (i+1)*CN+k] for i in range(CH-1) for k in range(CN)]
cloak = add_mesh("cloak", cloak_verts(0), F, CLOAK, [.1]*(CN*CH), parent=hero)
boots = []
for sx in (-1,1):
    b = tube("boot", [(0,-.12,.05),(0,.0,.06),(0,.16,.045)], [.05,.06,.045], LEATHER, 10, hero)
    tube("leg", [(0,-.05,.05),(0,-.02,.5)], [.055,.07], LEATHER, 10, b); boots.append((sx,b))
arm = bpy.data.objects.new("arm", None); scene.collection.objects.link(arm); arm.parent = hero; arm.location = (.24,0,1.3)
tube("sleeve", [(-.04,0,.02),(.10,.05,-.26),(.20,.16,-.40)], [.085,.078,.07], CLOAK, 14, arm)
tube("hand", [(.20,.16,-.40),(.23,.20,-.45)], [.034,.03], simple("skin",(.45,.27,.18),toy=YEL), 10, arm)
lan = bpy.data.objects.new("lan", None); scene.collection.objects.link(lan); lan.parent = arm; lan.location = (.24,.21,-.46)
tube("lh", [(.05*math.cos(t),0,-.05+.05*math.sin(t)) for t in np.linspace(0,math.pi,9)], [.007]*9, IRON, 6, lan)
tube("ltop", [(0,0,-.05),(0,0,-.09),(0,0,-.125)], [.02,.05,.085], IRON, 8, lan); tube("lbot", [(0,0,-.335),(0,0,-.365)], [.08,.085], IRON, 8, lan)
for k in range(4): a=k*math.pi/2+.78; tube("lp", [(.07*math.cos(a),.07*math.sin(a),-.12),(.07*math.cos(a),.07*math.sin(a),-.34)], [.007]*2, IRON, 6, lan)
tube("lfl", [(0,0,-.31),(0,0,-.265),(0,0,-.19)], [.022,.036,.005], LANT, 10, lan)
if not TOY: ll = lamp("lant", (0,0,-.24), (1,.54,.20), 26, .05); ll.parent = lan

# ---------------------------------------------------------------- dragon (crosses the moon)
if not TOY:
    drag = bpy.data.objects.new("dragon", None); scene.collection.objects.link(drag)
    sp = [(-7.6,0,.5),(-6,0,.15),(-4,0,-.05),(-2,0,0),(-.6,0,.1),(.8,0,.1),(1.8,0,.35),(2.8,0,.95),(3.6,0,1.25),(4.2,0,1.2),(4.9,0,1.0)]
    tube("body", sp, [.03,.10,.2,.42,.68,.66,.42,.27,.24,.30,.09], DRAGON, 16, drag)
    add_mesh("tailfin", [(-7.4,0,.45),(-8.3,.55,.6),(-9.0,0,.75),(-8.3,-.55,.6)], [[0,1,2,3]], DRAGON, parent=drag)
    for sx in (-1,1):
        tube("horn", [(4.05,sx*.16,1.4),(3.5,sx*.34,1.85),(3.0,sx*.4,2.0)], [.08,.05,.01], DRAGON, 8, drag)
        tube("leg", [(-1.4,sx*.4,-.2),(-2.2,sx*.5,-.75),(-3.1,sx*.45,-.7)], [.24,.14,.05], DRAGON, 8, drag)
    wings = []
    for sx in (-1,1): wings.append((sx, add_mesh("wing", [(0,0,0)]*23, [[i,i+1,i+2] for i in range(21)], DRAGON, parent=drag)))
    def wing_mesh(sx, a):
        """Shoulder -> wrist -> finger tips, with scalloped membrane between the fingers."""
        el, tip = math.sin(a)*.62+.12, math.sin(a-.9)*.75
        def pt(x, s): i = min(s,3.0); o = max(0,s-3.0); return Vector((x, sx*(.35+i*math.cos(el)+o*math.cos(el+tip)), .35+i*math.sin(el)+o*math.sin(el+tip)))
        wrist = pt(1.35,3.0); tips = [pt(.1,8.4),pt(-1.9,7.2),pt(-3.0,5.2),pt(-3.0,3.0),pt(-2.3,.0)]; sh = pt(.8,0)
        V = [sh,wrist]; F = []; ed = []
        for i in range(4):
            p,q = tips[i],tips[i+1]
            for k in range(7): t=k/7; b=p.lerp(q,t); ed.append(b.lerp(wrist,.26*math.sin(math.pi*t)))
        ed.append(tips[4]); V += ed
        F = [(1,2+i,3+i) for i in range(len(ed)-1)]+[(0,1,2+len(ed)-1)]
        for q in [sh]+tips[:4]:                                # bones
            d=(q-wrist).normalized(); s=d.orthogonal().normalized(); u=d.cross(s); n=len(V); r=.10
            V += [wrist+s*r,wrist+u*r,wrist-s*r,wrist-u*r,q]; F += [(n,n+1,n+4),(n+1,n+2,n+4),(n+2,n+3,n+4),(n+3,n,n+4)]
        return V, F
    def flap(a):
        for sx, o in wings:
            V, F = wing_mesh(sx, a); me = o.data; me.clear_geometry(); me.from_pydata([v[:] for v in V], [], F)
            if not me.materials: me.materials.append(DRAGON)
            me.update()

# ---------------------------------------------------------------- camera + per-frame animation
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.lens = 25; cam.data.clip_end = 2000
def n1(t, s): return noise.noise(Vector((t, s*17.3, 0)))
def hero_y(t): return -22.5 + 2.05*t + (.0 if t < 7 else .15*(t-7)**2)
def update(f):
    t = f / FPS
    k = smooth(0, 11, t)
    y = -31 + 1.75*t + 1.0*smooth(5, 10, t)
    bob = .03*math.sin(t*5.2)
    cam.location = (1.35-1.15*k+.06*n1(t*.5,1), y, 2.55-.35*k+bob*.4+.05*n1(t*.6,2))
    tgt = Vector((.35-.35*k, 4, 7.4+.5*k)); d = tgt-cam.location; q = d.to_track_quat("-Z","Y"); cam.rotation_euler = q.to_euler()
    cam.rotation_euler.rotate_axis("Z", .006*n1(t*.5,3))
    # hero walk (step cycle locked to ground speed so the boots do not slide)
    hy = hero_y(t); ph = hy*math.pi/.72
    hero.location = (-.72+.72*smooth(2,8,t), hy, .02+.022*abs(math.sin(ph))); hero.rotation_euler = (-.03, .022*math.sin(ph), -.05*smooth(1,3,t)*(1-smooth(5,8,t)))
    cloak.data.vertices.foreach_set("co", cloak_verts(ph).ravel()); cloak.data.update()
    for sx, b in boots:
        s = math.sin(ph+(0 if sx > 0 else math.pi)); c = math.cos(ph+(0 if sx > 0 else math.pi)); b.location = (sx*.11, .30*s, max(0,c)*.10); b.rotation_euler = (-.3*max(0,c),0,0)
    arm.rotation_euler = (.10*math.sin(ph+.5),0,0); lan.rotation_euler = (.16*math.sin(ph-.4),.09*math.sin(ph*.5),0)
    if TOY:
        op = 0; WATERMAT.node_tree.nodes["flow"].inputs[1].default_value = (t*.15, t*.3, 0)
        for fl,_,_ in torches: fl.hide_render = True
    else:
        WATERMAT.node_tree.nodes["flow"].inputs[1].default_value = (t*.15, t*.3, t*.25)
        for mm in bpy.data.materials:
            if mm.node_tree and "drift" in mm.node_tree.nodes: mm.node_tree.nodes["drift"].inputs[1].default_value = (t*.7, t*.2, t*.1)
        w.node_tree.nodes["clouds"].inputs[1].default_value = (t*.018, 0, t*.006)
        for i,(fl,base,l) in enumerate(torches):
            on = smooth(3.3+.45*i, 3.8+.45*i, t); pop = 1+1.2*math.exp(-((t-3.7-.45*i)/.13)**2)
            fk = on*pop*(1+.22*n1(t*7,i+5)+.12*n1(t*15,i+9)); l.data.energy = 330*fk; l.location.x = (-3.02 if i == 0 else 3.02)+.05*n1(t*9,i)
            fl.hide_render = on < .02; P = base.copy(); hh = P[:,2]/.63
            P[:,0] += hh**1.5*.13*np.array([n1(t*5-h*1.6,i+20) for h in hh])*1.6; P[:,1] += hh**1.5*.12*np.array([n1(t*5-h*1.6,i+30) for h in hh])*1.6
            P[:,2] *= max(.05,fk)**.6; fl.data.vertices.foreach_set("co", P.ravel()); fl.data.update()
        FLAME.node_tree.nodes["glow"].inputs[1].default_value = 22
        WINDOW.node_tree.nodes["glow"].inputs[1].default_value = 2.0*smooth(4.3,5.6,t)*(1+.08*n1(t*4,50))
        op = smooth(5.6, 8.6, t)
        for l in hall_lamps: l.data.energy = 620*smooth(5.3,6.4,t)
        INGLOW.node_tree.nodes["glow"].inputs[1].default_value = 7*smooth(5.3,6.4,t)
        moon.location = cam.location+MOON_DIR*600
        u = (t-6.6)/3.4; right = MOON_DIR.cross(Vector((0,0,1))).normalized(); up = right.cross(MOON_DIR)
        drag.hide_render = False; drag.location = cam.location+MOON_DIR*150+right*(34-54*u)+up*(-1+5*u+.5*math.sin(t*4.6))
        fwd = (-right*1+up*.12-MOON_DIR*.45).normalized(); drag.rotation_euler = fwd.to_track_quat("X","Z").to_euler(); drag.rotation_euler.rotate_axis("X", .85+.12*math.sin(t*1.7)); drag.scale = (1.35,)*3; flap(t*4.6)
    for sx, e in zip((-1,1), hinges): e.rotation_euler = (0,0,sx*-1.42*op*-1)

r = scene.render; r.engine = "CYCLES"; c = scene.cycles; c.device = "CPU"; c.samples = A.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 2; c.caustics_reflective = False; c.sample_clamp_indirect = 3
r.resolution_x = A.width; r.resolution_y = A.width*16//9; r.use_persistent_data = True; r.use_motion_blur = False
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"; scene.view_settings.exposure = 0.0 if TOY else .9
r.image_settings.file_format = "PNG"; os.makedirs(A.out, exist_ok=True)
if A.save_blend: update(A.start); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save_blend))
for f in ([int(x) for x in A.frames.split(',')] if A.frames else range(A.start, A.end+1, A.step)):
    path = os.path.abspath(f"{A.out}/{f:04d}.png")
    if os.path.exists(path): continue                          # resumable
    update(f); c.seed = f; r.filepath = path; bpy.ops.render.render(write_still=True); print("done", f, flush=True)
