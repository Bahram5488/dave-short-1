"""Joins the two renders with a light-blade wipe, adds bloom / grade / grain, synthesises sound, encodes.
  python finish.py FRAMES_DIR out.mp4        Needs: numpy pillow scipy, ffmpeg"""
import math, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
src, out = sys.argv[1], sys.argv[2]
FPS, N, W, H = 24, 240, 1080, 1920
rng = np.random.default_rng(1)
T0, T1 = .7, 2.5                                     # wipe start / end (s)
def sm(a, b, t): t = np.clip((t-a)/(b-a), 0, 1); return t*t*(3-2*t)
def load(kind, f):
    im = Image.open(f"{src}/{kind}/{f:04d}.png").convert("RGB").resize((W, H), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .30*np.clip((((xx/W-.5)*1.1)**2 + ((yy/H-.5)*.95)**2)*2, 0, 1)
def grade(a):
    q = a[::4, ::4]; hot = np.clip(q-.62, 0, 1)*1.6; b = np.zeros_like(q)
    for s, k in ((3, .35), (12, .30), (36, .28)): b += k*np.stack([gaussian_filter(hot[..., c], s) for c in range(3)], -1)
    b = np.stack([np.asarray(Image.fromarray(b[..., c]).resize((W, H), Image.BILINEAR)) for c in range(3)], -1)
    a = 1-(1-a)*(1-np.clip(b, 0, 1))
    return np.clip(a*1.06, 0, 1)*vig[..., None]
def frame(f):
    t = f/FPS; x = W*(-.35+1.7*sm(T0, T1, t)); slope = -.22
    d = xx-(x+(yy-H/2)*slope); real, toy = t > T0-.1, t < T1
    if real and toy:
        m = np.clip(.5-d/3, 0, 1)[..., None]; a = grade(load("real", f))*m+load("toy", f)*(1-m)
        g = np.exp(-np.abs(d)/5)*1.0+np.exp(-np.abs(d)/38)*.40
        a = 1-(1-a)*(1-np.clip(g[..., None]*np.array([1, .86, .58], np.float32), 0, 1))
    else: a = load("toy", f) if toy else grade(load("real", f))
    a = a+rng.normal(0, .010, (H//2, W//2)).repeat(2, 0).repeat(2, 1)[..., None].astype(np.float32)
    if t > 9.5: a = a*(1-.9*sm(9.5, 10, t))
    return (np.clip(a, 0, 1)*255+.5).astype(np.uint8)

def sound(path):
    sr = 48000; n = sr*10; t = np.arange(n)/sr; L = np.zeros((n, 2))
    filt = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], "band", fs=sr, output="sos"), x)
    nz = lambda k=n: rng.normal(0, 1, k)
    night = sm(1.0, 2.6, t)
    for c in range(2):                               # wind
        L[:, c] += filt(nz(), 120, 520)*(.10+.05*np.sin(t*.9+c))*night+filt(nz(), 500, 1100)*.02*(1+np.sin(t*1.7+c*2))*night
    def put(s, at, g=1, pan=0):
        i = int(at*sr); s = s[:max(0, n-i)]; L[i:i+len(s), 0] += s*g*(1-max(0, pan)); L[i:i+len(s), 1] += s*g*(1+min(0, pan))
    for i, f in enumerate((523, 659, 784)):           # toy-box notes
        k = np.arange(sr)/sr; put(np.sin(2*np.pi*f*2*k)*np.exp(-k*6)+.3*np.sin(2*np.pi*f*5.4*k)*np.exp(-k*14), .05+.2*i, .10)
    k = np.arange(int(sr*2))/sr                       # wipe whoosh, then a low hit
    put(filt(nz(len(k)), 700, 5000)*np.exp(-((k-1)/.42)**2), .6, .16); put(np.sin(2*np.pi*(48*k+14*(1-np.exp(-k*7))/7*3))*np.exp(-k*2.6), 1.6, .42)
    ph = lambda s: (-22.5+2.05*s+(.15*(s-7)**2 if s > 7 else 0))/.72    # boots, locked to the animation
    for i in range(10*200):
        a, b = ph(i/200), ph((i+1)/200)
        if math.floor(a) != math.floor(b):
            k = np.arange(int(sr*.16))/sr; put(filt(nz(len(k)), 90, 900)*np.exp(-k*38)+.25*filt(nz(len(k)), 1500, 4000)*np.exp(-k*70), i/200, .30 if i/200 > 1.2 else .1, -.2)
    for at, pan in ((3.45, -.5), (3.9, .5)):          # torches catch
        k = np.arange(int(sr*.7))/sr; put(filt(nz(len(k)), 150, 1600)*np.sin(np.pi*np.clip(k/.7, 0, 1))**.6*np.exp(-k*4), at, .55, pan)
    fire = sm(3.6, 4.2, t); L += (filt(nz(), 80, 350)*.05*fire)[:, None]
    for at in rng.uniform(3.8, 9.9, 90): k = np.arange(int(sr*.012))/sr; put(nz(len(k))*np.exp(-k*500), at, rng.uniform(.03, .13), rng.uniform(-.7, .7))
    env = sm(5.6, 6.2, t)*(1-sm(8.0, 8.7, t)); L += ((filt(nz(), 35, 130)*.42+filt(np.sign(np.sin(2*np.pi*(61*t+3*np.sin(t*5))))*nz(), 200, 700)*.07)*env)[:, None]
    for i, f in enumerate((110, 164.8, 220, 277.2, 329.6)):             # warm chord as the hall opens
        L += (np.sin(2*np.pi*f*t+i)+.5*np.sin(2*np.pi*f*1.004*t))[:, None]*.028*(sm(5.8, 8.6, t))[:, None]
    for b in range(4):                                # wing beats
        k = np.arange(int(sr*.5))/sr; put(filt(nz(len(k)), 60, 420)*np.sin(np.pi*k/.5)**2, 6.8+b*2*np.pi/4.6*.55, .22, .5-.3*b)
    L *= (1-sm(9.4, 10, t))[:, None]; L = np.tanh(L*1.3); wavfile.write(path, sr, (L/np.abs(L).max()*.85*32767).astype(np.int16))

if __name__ == "__main__":
    wav = os.path.join(tempfile.mkdtemp(), "a.wav"); sound(wav)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for f in range(N): p.stdin.write(frame(f).tobytes())
    p.stdin.close(); sys.exit(p.wait())
