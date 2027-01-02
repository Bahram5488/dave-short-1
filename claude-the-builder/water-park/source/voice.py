import json,base64,subprocess
L=["You lay a plastic sheet down your roof, and jump on.",
"But dry plastic grabs your skin. You stop halfway, and your legs are burning.",
"So run a garden hose down it. Water slips between you and the plastic, and you fly!",
"So make it longer, and add a turn. But you keep going straight... and the slide doesn't.",
"So tilt the turn like a race track. Now the wall pushes you around the corner.",
"But you land in a kiddie pool, and hit the bottom.",
"So dig a deep one. Deep water slows you down softly.",
"But the hose never stops, so the pool floods your whole yard.",
"So swap the hose for a pump. It pulls water out of the pool, and pushes it back to the top. The same water, again and again.",
"But after a week, it turns green.",
"So send it through a tank of sand that catches the dirt, and add chlorine to kill the germs.",
"Now the whole street is lined up. Even the neighbor who laughed at you.",
"He asks how you built it. Well..."]
txt=" ".join(L)
json.dump(dict(text=txt,model_id="eleven_multilingual_v2",seed=7,voice_settings=dict(stability=.42,similarity_boost=.8,style=.25,speed=1.12)),open('v.json','w'))
print(subprocess.run(['bash','../tts.sh','c6SfcYrb2t09NHXiT80T','v.json','v.out'],capture_output=True,text=True).stdout)
d=json.load(open('v.out')); open('voice.mp3','wb').write(base64.b64decode(d['audio_base64']))
a=d['alignment']; C,S,E=a['characters'],a['character_start_times_seconds'],a['character_end_times_seconds']
assert ''.join(C)==txt, ''.join(C)[:80]
i=0;out=[];words=[]
for l in L:
    out.append((S[i],E[i+len(l)-1],l)); j=i
    for w in l.split(' '):
        words.append((w,S[j],E[j+len(w)-1])); j+=len(w)+1
    i+=len(l)+1
json.dump(dict(lines=out,words=words),open('timing.json','w'))
for o in out: print('%.2f %.2f %s'%o)
