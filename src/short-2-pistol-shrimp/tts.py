import json,urllib.request,base64,sys
T="This shrimp carries a gun. It's about the size of your finger... but one claw is a monster. When it hunts, it cocks that claw open, like the hammer on a pistol. And then... SNAP! It fires a jet of water at ninety kilometers an hour. But the water isn't the scary part. The jet rips open a bubble. And when that bubble collapses, it hits thousands of degrees... and cracks like a gunshot. The prey is stunned before it knows what hit it. And a whole colony is so loud, that in World War Two, American submarines hid behind the noise. So before you pick a fight in the ocean, remember..."
b=json.dumps(dict(text=T,model_id="eleven_multilingual_v2",voice_settings=dict(stability=.4,similarity_boost=.8,style=.35,speed=1.1))).encode()
r=urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/nPczCjzI2devNBz1zQrb/with-timestamps?output_format=mp3_44100_128",b,{"Content-Type":"application/json"})
d=json.load(urllib.request.urlopen(r,timeout=120))
open("vo.mp3","wb").write(base64.b64decode(d["audio_base64"]))
a=d["alignment"];w=[];c=""
for ch,s,e in zip(a["characters"],a["character_start_times_seconds"],a["character_end_times_seconds"]):
    if ch==" ":
        if c:w.append([c,st,en]);c=""
    else:
        if not c: st=s
        c+=ch;en=e
if c:w.append([c,st,en])
json.dump(w,open("words.json","w"));print(" ".join(f"{x[0]}@{x[1]:.2f}" for x in w),w[-1][2])
