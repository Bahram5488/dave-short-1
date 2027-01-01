import json,base64,urllib.request,sys,re
name,vid,model=sys.argv[1:4]
B=["[excited] You tie a rope from your bedroom window to your school, grab on, and jump! But rubbing makes heat, and now... your hands are on fire.",
"So swap the rope for steel cable, and hang from a trolley. Its wheels roll instead of rub, so you glide!",
"[curious] But your weight pulls the cable down into a dip. You roll to the bottom, and stop. [deadpan] Right above the road.",
"[excited] So pull the cable tighter! But a tight cable pulls back with tons of force, and your bedroom wall comes too.",
"So build a tower instead. Then run a second cable from the top, down to a concrete block buried deep underground.",
"[excited] Now make the tower taller, so you won't get stuck. But too steep, and you reach school at highway speed!",
"[calm] So use a gentle slope, and add a brake. The trolley hits a block, which squeezes a long spring, and slows you down softly.",
"[excited] Add a harness and a helmet, and you're at school in thirty seconds!",
"[mischievously] Now all your friends want one too. So you show them. And this is how"]
t=" ".join(B)+" you tie a rope from your bedroom window to your school."
if model!='eleven_v3': t=re.sub(r'\[\w+\] ','',t)
vs={"stability":.5} if model=='eleven_v3' else {"stability":.3,"similarity_boost":.8,"style":.5,"speed":1.12}
r=urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128",data=json.dumps({"text":t,"model_id":model,"seed":11,"voice_settings":vs}).encode(),headers={"Content-Type":"application/json"})
try: r=json.load(urllib.request.urlopen(r,timeout=240))
except urllib.error.HTTPError as e: print(name,e.code,e.read()[:300]); sys.exit()
open(name+'.mp3','wb').write(base64.b64decode(r['audio_base64'])); a=r['alignment']; json.dump([t,a],open(name+'.json','w'))
print(name,model,len(t),'same text:',''.join(a['characters'])==t,'end',a['character_end_times_seconds'][-1])
