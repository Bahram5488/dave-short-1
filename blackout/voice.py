"""Generate the narration with word timings, cutting silences. Usage: python voice.py  -> voice/N.wav, voice/words.json"""
import json, subprocess as sp, base64, os, numpy as np, wave
L=["It's nine forty-seven, you're at home, and then the power dies. Not just your house. The entire city.",
"Traffic lights go dark, street lamps shut off, and every crossing becomes a guess in the fog.",
"Your fridge stays cold for about four hours. Then the ice melts, the food turns, and the mould moves in.",
"With no pumps running, the water pressure drops, until your tap gives you one last drop.",
"Three percent left on your phone. No signal, no calls, no way to say you're okay. And then it's gone.",
"The heating is off, so the cold creeps in, until you can see your own breath by candlelight.",
"But look up. With every light gone, the whole city can finally see the stars.","Follow for more."]
R=48000; os.makedirs('voice',exist_ok=True); W=[]
for i,x in enumerate(L):
    b=json.dumps({'text':x,'model_id':'eleven_multilingual_v2','previous_text':L[i-1] if i else None,'voice_settings':{'stability':.45,'similarity_boost':.8,'style':.25,'speed':1.08}})
    d=json.loads(sp.run(['curl','-sS','-m','60','-X','POST','https://api.elevenlabs.io/v1/text-to-speech/JBFqnCBsd6RMkjVDRZzb/with-timestamps?output_format=mp3_44100_128','-H','Content-Type: application/json','-d',b],capture_output=True,check=True).stdout)
    if 'audio_base64' not in d: raise SystemExit(str(d)[:400])
    a=np.frombuffer(sp.run(['ffmpeg','-v','error','-i','-','-ac','1','-ar',str(R),'-f','f32le','-'],input=base64.b64decode(d['audio_base64']),capture_output=True,check=True).stdout,np.float32)
    h=480; n=len(a)//h; e=np.sqrt((a[:n*h].reshape(n,h)**2).mean(1)); q=e<.02*e.max()*1.5; keep=np.ones(n,bool); k=0
    while k<n:                                       # shorten every silence to 0.10 s, ends to 0.03 s
        if not q[k]: k+=1; continue
        j=k
        while j<n and q[j]: j+=1
        m=3 if k==0 or j==n else 10
        if j-k>m:
            if k==0: keep[:j-m]=False
            else: keep[k+m//2:j-(m-m//2 if j<n else 0)]=False
        k=j
    out=np.concatenate([a[z*h:(z+1)*h] for z in range(n) if keep[z]]); cum=np.concatenate([[0],np.cumsum(keep)])*h/R; mp=lambda t: float(np.interp(t,np.arange(n+1)*h/R,cum))
    al=d['alignment']; ws=[]; cur='';s0=0
    for c,s,t in zip(al['characters']+[' '],al['character_start_times_seconds']+[0],al['character_end_times_seconds']+[0]):
        if c==' ':
            if cur: ws.append([mp(s0),mp(e0),cur]); cur=''
        else:
            if not cur: s0=s
            cur+=c; e0=t
    w=wave.open(f'voice/{i}.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((out/np.abs(out).max()*.9*32767).astype('<i2').tobytes()); w.close()
    W.append({'dur':len(out)/R,'words':ws}); print(i,round(len(a)/R,2),'->',round(len(out)/R,2),[(w,round(s,2)) for s,_,w in ws][::3])
json.dump(W,open('voice/words.json','w'))
