"""Narration via ElevenLabs (auth is injected by the proxy). Writes vo.wav and words.json."""
import json,base64,subprocess,urllib.request,sys
BEATS=["You tie a rope from your bedroom window to your school, grab on, and jump. But rubbing makes heat, and now your hands are on fire.",
"So swap the rope for steel cable, and hang from a trolley. Its wheels roll instead of rub, so you glide.",
"But your weight pulls the cable down into a dip. You roll to the bottom, and stop. Right above the road.",
"So pull the cable tighter. But a tight cable pulls back with tons of force, and your bedroom wall comes too.",
"So build a tower instead. Then run a second cable from the top, down to a concrete block buried deep underground.",
"Now make the tower taller, so you won't get stuck. But too steep, and you reach school at highway speed.",
"So use a gentle slope, and add a brake. The trolley hits a block, which squeezes a long spring, and slows you down softly.",
"Add a harness and a helmet, and you're at school in thirty seconds.",
"Now all your friends want one too. So you show them. And this is how"]
TAIL=" you tie a rope from your bedroom window to your school."
text=" ".join(BEATS)+TAIL
req=urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/nPczCjzI2devNBz1zQrb/with-timestamps?output_format=mp3_44100_128",
 data=json.dumps({"text":text,"model_id":"eleven_multilingual_v2","seed":7,"voice_settings":{"stability":.45,"similarity_boost":.8,"style":.15,"speed":1.1}}).encode(),headers={"Content-Type":"application/json"})
r=json.load(urllib.request.urlopen(req,timeout=180))
open("vo_raw.mp3","wb").write(base64.b64decode(r["audio_base64"]))
a=r["alignment"];cs,ss,es=a["characters"],a["character_start_times_seconds"],a["character_end_times_seconds"]
assert "".join(cs)==text
words=[];i=0
for w in text.split(" "):
    words.append([w,ss[i],es[i+len(w)-1]]);i+=len(w)+1
n=len(" ".join(BEATS).split());cut=words[n][1]
t0=words[0][1]
bi=0;out=[];beats=[]
for b in BEATS:
    k=len(b.split());beats.append(round(words[bi][1]-t0,3));out+= [[w,round(s-t0,3),round(e-t0,3)] for w,s,e in words[bi:bi+k]];bi+=k
dur=cut-t0
subprocess.run(["ffmpeg","-v","error","-y","-i","vo_raw.mp3","-af",f"atrim={t0}:{cut},asetpts=PTS-STARTPTS,loudnorm=I=-15:TP=-1.5","-ar","48000","vo.wav"],check=True)
json.dump({"dur":round(dur,3),"beats":beats,"words":out},open("words.json","w"))
print(dur,beats);print(" ".join(f"{w}@{s}" for w,s,e in out))
