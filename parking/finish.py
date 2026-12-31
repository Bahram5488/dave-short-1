"""Bloom / warm grade / grain, titles, synthesised sound, encode.
  python finish.py FRAMES_DIR out.mp4 [--start F] [--end F] [--sound-only x.wav]     Needs: numpy pillow scipy, ffmpeg"""
import argparse, math, os, subprocess, sys, tempfile
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--start", type=int, default=0); ap.add_argument("--end", type=int, default=1439); ap.add_argument("--sound-only"); ap.add_argument("--jobs", type=int, default=4); A = ap.parse_args()
FPS, W, H, DUR, SR = 24, 1080, 1920, 60, 48000
HERE = os.path.dirname(os.path.abspath(__file__))
WIDE, REV, HEADS, STAMP, HEDGE, HELI, FAMILY, TRAIN, WORKER, DUEL, FREEZE, TICK, METRE, MILK, BACK, CRANE = 0, 2.5, 5, 7, 10, 12.5, 15.5, 19, 24, 30.5, 34, 37.5, 40, 44, 47.5, 53
VOICE = MILK+1.15
def sm(a, b, t): t = np.clip((t-a)/(b-a), 0, 1); return t*t*(3-2*t)

# ------------------------------------------------------------------ picture
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); VIG = (1-.22*np.clip((((xx/W-.5)*1.1)**2+((yy/H-.5)*.95)**2)*2, 0, 1))[..., None]
def label(text, size, y, font="Inter-SemiBold"):
    im = Image.new("L", (W, H)); d = ImageDraw.Draw(im); f = ImageFont.truetype(f"/usr/share/fonts/opentype/inter/{font}.otf", size); d.text((W/2, y), text, 255, font=f, anchor="mm")
    m = np.asarray(im, np.float32)/255; sh = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), np.float32)/255; return m[..., None], np.clip(sh*1.5, 0, 1)[..., None]
TITLES = [(label("SATURDAY, 10:04 AM", 52, 1500), .35, 2.2), (label("“I forgot the milk.”", 58, 1500), VOICE, VOICE+2.1)]
def frame(f):
    t = f/FPS; a = np.asarray(Image.open(f"{A.src}/{f:04d}.png").convert("RGB").resize((W, H), Image.LANCZOS), np.float32)/255
    q = a[::4, ::4]; hot = np.clip(q-.80, 0, 1)*2.0; b = np.zeros_like(q)
    for s, k in ((3, .20), (12, .16), (40, .12)): b += k*np.stack([gaussian_filter(hot[..., c], s) for c in range(3)], -1)
    b = np.stack([np.asarray(Image.fromarray(b[..., c]).resize((W, H), Image.BILINEAR)) for c in range(3)], -1); a = 1-(1-a)*(1-np.clip(b, 0, 1))
    l = a.mean(-1, keepdims=True); a = a+.10*np.sin(2*np.pi*(a-.5))*.5                                     # gentle contrast curve
    a = a*(1+(l*np.array([.045, .012, -.045], np.float32)))+(1-l)*np.array([-.006, .000, .008], np.float32)  # warm lights, cool shadows
    a = np.clip(a*1.03, 0, 1)*VIG; r = np.random.default_rng(f); a = a+r.normal(0, .009, (H, W)).astype(np.float32)[..., None]
    for (m, sh), t0, t1 in TITLES:
        k = float(sm(t0, t0+.25, t)*(1-sm(t1-.3, t1, t)))
        if k > 0: a = a*(1-.55*sh*k); a = a*(1-m*k)+m*k*.97
    if t > DUR-.6: a = a*(1-float(sm(DUR-.6, DUR-.05, t)))
    return (np.clip(a, 0, 1)*255+.5).astype(np.uint8).tobytes()

# ------------------------------------------------------------------ sound
def sound(path):
    rng = np.random.default_rng(4); n = SR*DUR; t = np.arange(n)/SR; L = np.zeros((n, 2)); wet = np.zeros((n, 2))
    def filt(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
    nz = lambda k=n: rng.normal(0, 1, k); K = lambda d: np.arange(int(SR*d))/SR
    def put(s, at, g=1., pan=0., rv=.25):
        i = int(at*SR)
        if i < 0: s = s[-i:]; i = 0
        s = s[:max(0, n-i)]; lr = np.stack([s*(1-max(0, pan)), s*(1+min(0, pan))], 1)*g; L[i:i+len(s)] += lr; wet[i:i+len(s)] += lr*rv
    gate = lambda a, b, fa=.03, fb=.05: sm(a-fa, a+fa, t)*(1-sm(b-fb, b+fb, t))
    norm = lambda x: x/np.abs(x).max()
    chaos = gate(STAMP, FREEZE, .3, .02)
    # --- beds
    for c in range(2): L[:, c] += norm(filt(nz(), 90, 900))*.05*(1-.75*gate(FREEZE, MILK, .02, .4))+norm(filt(nz(), 250, 700))*.10*(.6+.4*np.sin(t*1.3+c))*(gate(CRANE, DUR, .8)+.35*gate(FREEZE, BACK, .3))
    def bird(at, g, pan):
        for j in range(int(rng.integers(2, 6))): k = K(.09); fq = rng.uniform(2900, 4600); put(np.sin(2*np.pi*(fq*k+rng.uniform(-9000, 9000)*k*k))*np.sin(np.pi*k/.09)**2, at+j*.13, g, pan, .5)
    for at in (.3, 1.1, 1.9, 3.3, 4.4, 35.6, 39.1, 43.2, 53.6, 55.0, 56.7, 58.2): bird(at, .035, rng.uniform(-.8, .8))
    # --- engines: firing pulses through body resonances, rpm(t) in Hz
    def engine(at, d, rpm, vol, pan=0., rough=.5):
        k = K(d); f = rpm(k); ph = np.cumsum(f)/SR; x = np.zeros(len(k))
        for h, a in ((1, 1), (2, .8), (3, .45), (4, .4), (6, .22), (8, .12)): x += a*np.sin(2*np.pi*h*ph+h*h)
        x = np.tanh(x*(1+rough))+.35*rough*filt(nz(len(k)), 200, 2600)*(.5+.5*np.sin(2*np.pi*ph)); p = pan(k) if callable(pan) else pan
        x = x*vol(k)*np.minimum(1, np.minimum(k, d-k)/.03); i = int(at*SR); x = x[:n-i]; p = np.broadcast_to(p, k.shape)[:len(x)]
        lr = np.stack([x*(1-np.maximum(0, p)), x*(1+np.minimum(0, p))], 1); L[i:i+len(x)] += lr; wet[i:i+len(x)] += .2*lr
    idle = lambda k: 27+.8*np.sin(k*9)
    engine(REV, 2.5, idle, lambda k: .10+0*k); engine(HEADS, 2, idle, lambda k: .04+0*k)
    for i in range(8):                                    # the stampede: each car roars past
        at = .35+.33*i; v = 340/(340-18*np.array([1, -1])); base = rng.uniform(75, 105)
        engine(STAMP, 3.3, lambda k, a=at, b=base, v=v: b*(1+.12*k)*(v[0]+(v[1]-v[0])*sm(a-.25, a+.25, k)), lambda k, a=at: .13/(1+((k-a)/.32)**2), lambda k, a=at: np.clip((k-a)*1.6, -.8, .8), .9)
    def screech(at, d, g, pan=0):
        k = K(d); f = 1050+120*np.sin(k*31)-250*k/d; ph = np.cumsum(f)/SR; put((np.sin(2*np.pi*ph)+.6*np.sin(2*np.pi*2.02*ph)+.9*norm(filt(nz(len(k)), 800, 3000)))*np.sin(np.pi*np.clip(k/d, 0, 1))**.5*g, at, 1, pan)
    for at, d, pan in ((STAMP+.2, .7, -.5), (STAMP+1.5, .6, .4), (STAMP+2.4, .5, .6), (FAMILY+1.0, 1.0, -.6), (WORKER+.6, .8, .6), (WORKER+1.9, .5, 0)): screech(at, d, .055, pan)
    for at, pan in ((STAMP+.7, -.4), (STAMP+1.3, .3), (STAMP+1.42, .3), (FAMILY+1.8, -.6), (TRAIN+1.2, .5), (WORKER+2.6, -.6), (WORKER+4.9, .6), (DUEL+1.1, -.7), (DUEL+2.5, .7)):   # horns
        k = K(rng.uniform(.25, .7)); fq = rng.uniform(380, 440); put(np.tanh(2*(np.sin(2*np.pi*fq*k)+np.sin(2*np.pi*fq*1.26*k)))*np.minimum(1, np.minimum(k, k[-1]-k)/.015), at, .055, pan)
    # --- hits
    def thud(at, g, f=52, pan=0): k = K(1.); put(np.sin(2*np.pi*(f*k+f*.12*(1-np.exp(-k*22))))*np.exp(-k*7)+.5*filt(nz(len(k)), 60, 500)*np.exp(-k*14), at, g, pan)
    def crash(at, g, pan=0):
        thud(at, g*.9, 58, pan); k = K(1.1); put(norm(filt(nz(len(k)), 600, 5200))*np.exp(-k*9), at, g*.5, pan)
        for fq in rng.uniform(280, 2600, 14): put(np.sin(2*np.pi*fq*k)*np.exp(-k*rng.uniform(5, 14)), at+rng.uniform(0, .05), g*.05, pan)
        for _ in range(26): k2 = K(.05); put(np.sin(2*np.pi*rng.uniform(3500, 9000)*k2)*np.exp(-k2*90), at+.05+rng.exponential(.22), g*.06, pan+rng.uniform(-.2, .2))   # glass
    def boom(at, g, pan=0):
        k = K(3.2); put(np.tanh(2.2*(np.sin(2*np.pi*(34*k+9*(1-np.exp(-k*6))))*np.exp(-k*2.2)))+.9*norm(np.cumsum(nz(len(k)))-np.linspace(0, 1, len(k)))*0, at, g, pan, .5); put(norm(filt(nz(len(k)), 40, 900))*np.exp(-k*2.4), at, g*1.1, pan, .6); k = K(.3); put(filt(nz(len(k)), 300, 6000)*np.exp(-k*22), at, g*.45, pan)
    k = K(2.6); put(norm(filt(nz(len(k)), 900, 7000))*np.exp(-((k-.55)/.35)**2), HEDGE, .20); put(norm(filt(nz(len(k)), 60, 260))*np.exp(-k*1.5), HEDGE+.2, .34)       # slow-motion hedge
    engine(HEDGE, 2.5, lambda k: 38-7*k, lambda k: .17*np.exp(-((k-.9)/.9)**2), 0, .9)
    for _ in range(70): k = K(.03); put(nz(len(k))*np.exp(-k*200), HEDGE+.35+rng.exponential(.5), rng.uniform(.01, .045), rng.uniform(-.7, .7))
    land = HELI+1.15+math.sqrt(2*(9.6-4.55)/9.81); crash(land, .62, .1); thud(land+.4, .3)
    ch = (np.maximum(0, np.sin(2*np.pi*11.5*t))**5); env = gate(HELI, FAMILY, .15, .25)*(1-.55*sm(HELI+1.8, FAMILY, t))+.12*gate(HEADS+1.6, HELI, .8)+.10*gate(FAMILY, FAMILY+2, .2, .6)
    L += ((norm(filt(nz(), 50, 480))*(.25+.9*ch)*.42+norm(filt(nz(), 900, 3500))*ch*.07+.05*np.sign(np.sin(2*np.pi*92*t))*.6)*env)[:, None]
    # --- feet
    def step(at, g, pan=0): k = K(.11); put(filt(nz(len(k)), 110, 1100)*np.exp(-k*50)+.4*filt(nz(len(k)), 1500, 5000)*np.exp(-k*90), at, g, pan, .1)
    for i in range(6): step(.2+i*.55, .05, .3)
    for i in range(170): at = rng.uniform(STAMP+.3, FREEZE-.1); step(at, rng.uniform(.03, .11), rng.uniform(-.8, .8))
    for i in range(12): step(WORKER+.25+i*.5625, .20, 0)                                          # his calm steps
    thud(FAMILY+1.55, .34, 80, .2)
    # --- crowd voices: glottal buzz through vowel formants
    def voice(at, d, f0, f1, g, pan=0, vow=(800, 1250, 2700), jit=.03, atk=.05):
        k = K(d); f = f0+(f1-f0)*k/d; f = f*(1+jit*np.sin(2*np.pi*rng.uniform(5, 7)*k+rng.uniform(0, 6))+.012*np.interp(k, np.linspace(0, d, 40), rng.normal(0, 1, 40))); ph = (np.cumsum(f)/SR) % 1
        src = np.where(ph < .6, np.sin(np.pi*ph/.6)**2, 0); src = np.diff(src, prepend=0)*SR/2000+.10*nz(len(k)); y = 0
        for c, a in zip(vow, (1, .7, .35)): y = y+a*filt(src, c*.90, c*1.11, 1)
        put(norm(y)*np.minimum(1, np.minimum(k/atk, (d-k)/(d*.45))), at, g, pan, .6)
    AH, EH, OH, UH = (850, 1300, 2800), (600, 1900, 2700), (520, 950, 2500), (450, 1100, 2400)
    for _ in range(9): voice(HEADS+.55+rng.uniform(0, .15), .5, *(lambda q: (q, q*1.12))(rng.uniform(130, 260)), .035, rng.uniform(-.6, .6), OH)     # "ooh?"
    for at, k_, g in ((STAMP+.4, 7, .045), (HEDGE+.3, 4, .035), (HELI+.8, 8, .06), (HELI+2.2, 5, .05), (FAMILY+.2, 5, .04), (TRAIN+.4, 10, .055), (TRAIN+2.6, 9, .055), (WORKER, 14, .035), (WORKER+3.2, 10, .055), (DUEL, 8, .035)):
        for _ in range(k_): fem = rng.random() < .5; q = rng.uniform(380, 620) if fem else rng.uniform(190, 320); voice(at+rng.uniform(0, 1.6), rng.uniform(.4, 1.2), q*1.05, q*rng.uniform(.7, 1.15), g*rng.uniform(.5, 1), rng.uniform(-.8, .8), AH if rng.random() < .6 else EH, .05)
    k_ = 0
    voice(TRAIN+.5, 4.3, 330, 250, .15, 0, AH, .06, .3)                                             # the man on the trolleys
    # --- runaway trolleys
    env = gate(TRAIN, WORKER, .1, .2)*(.35+.65*np.exp(-((t-TRAIN-2.4)/1.3)**2)); rat = np.zeros(n)
    for _ in range(1500): i = int(rng.uniform(TRAIN, WORKER)*SR); k = K(.045); s = np.sin(2*np.pi*rng.uniform(1400, 6500)*k)*np.exp(-k*rng.uniform(70, 160)); m = min(len(s), n-i); rat[i:i+m] += s[:m]*rng.uniform(.2, 1)
    pan = np.clip((t-TRAIN-2.4)*.5, -.7, .7); x = (norm(rat)*.55+norm(filt(nz(), 80, 420))*.40*(.7+.3*np.sin(2*np.pi*21*t)))*env; L[:, 0] += x*(1-np.maximum(0, pan)); L[:, 1] += x*(1+np.minimum(0, pan)); wet[:] += .15*x[:, None]
    x = norm(filt(nz(), 90, 380))*.05*gate(WORKER, FREEZE, .1, .02); L += x[:, None]
    # --- melons (same random numbers as the picture)
    import random
    def splat(at, g, pan): k = K(.35); put(np.sin(2*np.pi*(70*k+14*(1-np.exp(-k*30))))*np.exp(-k*20)+1.2*filt(nz(len(k)), 250, 1700)*np.exp(-k*22)*(1+.8*np.sin(2*np.pi*38*k)), at, g, pan)
    for n_, x0, x1, y0, y1, seed, T0, T1, base in ((24, -5, 7, -5.4, -2.9, 100, -.8, 6.3, WORKER), (9, -5, 5, -3.9, -2.9, 300, -.6, 3.1, DUEL)):
        for i in range(n_):
            r = random.Random(seed+i); ti = T0+(T1-T0)*(i+r.random())/n_; fl = r.uniform(.75, 1.1); lx = r.uniform(x0, x1); at = base+ti+fl
            if base < at < base+T1+.2: splat(at, .24, float(np.clip(lx*.12, -.7, .7)))
    crash(WORKER+1.1, .22, .6); boom(WORKER+2.3, .75, .15)
    for j in range(4): crash(WORKER+3.0+.55*j, .22, .1-.2*j)
    for j in range(6):                                    # baguettes
        at = DUEL+(j+.5)/1.85; k = K(.22); put(np.sin(2*np.pi*(190*k+7*(1-np.exp(-k*40))))*np.exp(-k*32)+1.3*filt(nz(len(k)), 500, 3200)*np.exp(-k*48), at, .50, 0); k = K(.3); put(norm(filt(nz(len(k)), 500, 2200))*np.exp(-((k-.15)/.05)**2), at-.24, .06); voice(at-.05, .22, 170+30*(j % 2), 140, .07, .3*(-1)**j, UH)
    # --- low pulse under the chaos: a hit every half second, faster at the end
    b = STAMP
    while b < FREEZE-.05: u = (b-STAMP)/(FREEZE-STAMP); k = K(.4); put(np.sin(2*np.pi*(46*k+5*(1-np.exp(-k*30))))*np.exp(-k*9), b, .12+.12*u, 0, 0); k = K(.07); put(filt(nz(len(k)), 3000, 9000)*np.exp(-k*70), b+.25, .03+.03*u, 0, 0); b += .5
    ris = gate(DUEL, FREEZE, .3, .01)*np.clip((t-DUEL)/3.5, 0, 1)**2; L += (norm(filt(nz(), 700, 4200))*.20*ris)[:, None]
    # --- everything stops
    L *= (1-.93*gate(FREEZE, FREEZE+.45, .012, .25))[:, None]; wet *= (1-.6*gate(FREEZE+.3, FREEZE+.8, .1, .4))[:, None]
    k = K(3.3); put(norm(filt(nz(len(k)), 160, 700))*(.4+.6*np.sin(2*np.pi*1.9*k*np.exp(-k*.35))**2)*np.exp(-k*.9), FREEZE+.2, .09, -.1)                                # one melon rolls
    x = norm(filt(nz(), 60, 300))*.03*gate(FREEZE, DUR, .3); L += x[:, None]
    # --- the indicator, first close, then faint
    for i in range(9):
        a = i/1.5; g = .30 if TICK+a < METRE else .05
        for off, fq in ((0, 1900), (1/3, 1350)): k = K(.05); put(np.sin(2*np.pi*fq*k)*np.exp(-k*130)+.7*filt(nz(len(k)), 1500, 7000)*np.exp(-k*260), TICK+a+off, g, .1, .35)
    # --- reversing beep and the old engine
    for a, b, g in ((REV+.45, HEADS, .075), (HEADS, STAMP, .035), (FREEZE+.8, TICK, .03), (TICK, METRE, .012), (METRE, MILK+.5, .055)):
        s = a
        while s < b-.1: k = K(.28); put(np.sin(2*np.pi*1180*k)*np.minimum(1, np.minimum(k, .28-k)/.008), s, g, 0, .3); s += .62
    engine(FREEZE+.3, MILK-FREEZE-.3, idle, lambda k: .025+.05*sm(5.5, 6.3, k)); engine(MILK, BACK-MILK, idle, lambda k: .055+0*k)
    k = K(3.6); put(np.sin(2*np.pi*np.cumsum(620+60*np.sin(k*3)+30*np.sin(k*47))/SR)*np.maximum(0, np.sin(k*4.1))**4, METRE+.2, .012)                                      # squeaky brake
    crowd_g = .02
    v = wavfile.read(os.path.join(HERE, "granny.wav"))[1].astype(np.float64); put(norm(v), VOICE, .62, 0, .12)
    # --- she drives back in, parks, switches off
    engine(BACK, 4.15, lambda k: 27+9*sm(.3, 1.4, k)*(1-sm(3., 3.9, k)), lambda k: .11*(1-sm(3.95, 4.12, k))); k = K(.5); put(filt(nz(len(k)), 60, 700)*np.exp(-k*18)*np.sin(2*np.pi*13*k)**2, BACK+4.1, .18)
    k = K(.18); put(np.sin(2*np.pi*(310*k+20*k*k))*np.exp(-k*20)+filt(nz(len(k)), 900, 4000)*np.exp(-k*40), BACK+4.0, .09)                                                       # handbrake
    for i, (p_, pan) in enumerate(((0, -.5), (.1, .3), (.2, -.1))): step(BACK+4.4+.45+p_, .30, pan); thud(BACK+4.4+.45+p_, .12, 95, pan)                                    # shopping dropped
    for i in range(10): q = rng.uniform(105, 230); voice(BACK+4.35+.06*i, 1.5, q*1.15, q*.72, .05, rng.uniform(-.7, .7), OH if i % 3 else UH, .02, .25)                                   # everyone groans
    # --- the reveal: wind, a distant car alarm, one soft low note
    for i in range(14): k = K(.22); put(np.sin(2*np.pi*(900 if i % 2 else 680)*k)*np.sin(np.pi*k/.22)**.5, CRANE+.6+i*.24, .014*(1-i/20), .5, .9)
    for f_ in (98, 146.8, 196, 246.9): L += (np.sin(2*np.pi*f_*t)*.022*sm(CRANE+2.4, CRANE+4.6, t))[:, None]
    ir = np.exp(-K(1.3)*5.5)[:, None]*rng.normal(0, 1, (int(SR*1.3), 2)); ir[:int(.012*SR)] = 0; ir /= np.sqrt((ir**2).sum(0)); L += .35*np.stack([fftconvolve(wet[:, c], ir[:, c])[:n] for c in range(2)], 1)
    L *= (1-sm(DUR-.7, DUR-.02, t))[:, None]; g = 1-.0*chaos; L = np.tanh(L*1.35*g[:, None]); wavfile.write(path, SR, (L/np.abs(L).max()*.89*32767).astype(np.int16))

if __name__ == "__main__":
    if A.sound_only: sound(A.sound_only); sys.exit()
    wav = os.path.join(tempfile.mkdtemp(), "a.wav"); sound(wav)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-ss", str(A.start/FPS), "-i", wav,
        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", A.out], stdin=subprocess.PIPE)
    with Pool(A.jobs) as pool:
        for b in pool.imap(frame, range(A.start, A.end+1), 2): p.stdin.write(b)
    p.stdin.close(); sys.exit(p.wait())
