# exact frames for the slower opening, so nothing has to be interpolated
from run import *
TM=json.load(open('timing.json')) if 'json' in globals() else __import__('json').load(open('timing.json'))
N=round(dict(map(tuple,TM['pts']))[2.6]*24);N0=62
sc=dave.cycles(540,960,8);sc.cycles.max_bounces=3;sc.render.use_persistent_data=True;sc.cycles.adaptive_threshold=.08
u=s01();os.makedirs('out/s01b',exist_ok=True)
for f in range(N+1):
    p=os.path.abspath(f'out/s01b/{f:04d}.png')
    if os.path.exists(p):continue
    u(f*N0/N/24,f/N);sc.render.filepath=p;bpy.ops.render.render(write_still=True)
print('ALLDONE',N)
