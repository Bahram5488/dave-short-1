import sys,os,time
exec(open('shots.py').read())
build((540,960),6)
N=821;fast_=[(10.08,11.0),(18.6,19.6),(21.45,22.4),(23.6,24.5),(2.6,3.3),(17.0,17.3),(27.9,28.1)]
fr=list(range(0,N,2))+[i for i in range(1,N,2) if any(a<=i/24<=b for a,b in fast_)]
D='/tmp/claude-0/s/229111434566/scratchpad/raw/'
if len(sys.argv)>1: fr=[int(sys.argv[1])]+fr
for i in fr:
    p=f'{D}{i:04d}.png'
    if os.path.exists(p): continue
    try: os.close(os.open(p+'.lock',os.O_CREAT|os.O_EXCL))
    except FileExistsError: continue
    t=time.time();frame(i/24);shoot(D+f'tmp{i:04d}.png');os.rename(D+f'tmp{i:04d}.png',p);print(i,round(time.time()-t,1),flush=True)
