import json,re,sys,subprocess,numpy as np
old=json.load(open('words_scene.json'))
def words(n):
    t,a=json.load(open(n+'.json')); s,e=a['character_start_times_seconds'],a['character_end_times_seconds']
    return [(m[0],s[m.start()],e[m.end()-1]) for m in re.finditer(r'\[[^\]]*\]|\S+',t) if m[0][0]!='[']
def f0(p,n=48000):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,'f4'); o=[]
    for i in range(0,len(x)-800,320):
        w=x[i:i+800]; 
        if (w*w).mean()**.5<.03: continue
        w=w-w.mean(); c=np.fft.irfft(abs(np.fft.rfft(w,2048))**2)[:400]; k=40+c[40:220].argmax()
        if c[k]>.5*c[0]: o.append(16000/k)
    o=np.array(o); return np.median(o),(12*np.log2(np.percentile(o,90)/np.percentile(o,10)))
if __name__=='__main__':
    print('old',old['dur'],f0('vo.wav'))
    for n in sys.argv[1:]:
        try: w=words(n)
        except FileNotFoundError: continue
        k=len(old['words']); print(n,'words',len(w),k,[a[0] for a,b in zip(w,old['words']) if re.sub(r'\W','',a[0])!=re.sub(r'\W','',b[0])],'dur',round(w[k][1]-w[0][1],2),'f0/range st',f0(n+'.mp3'))
