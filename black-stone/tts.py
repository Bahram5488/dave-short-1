import json,base64,urllib.request,sys
L=["They robbed the holiest site in Islam. And they kept what they stole for more than twenty years.",
"The year is 930. Pilgrims fill Mecca for the Hajj.",
"Then, an army rides in. The Qarmatians. A radical breakaway sect, led by Abu Tahir.",
"They massacre the pilgrims. Then they turn to the Kaaba... and tear out the Black Stone.",
"They carry it across the desert, to eastern Arabia. Their leader hoped the pilgrims would follow it.",
"They didn't.",
"Muslims kept going to Mecca. And where the stone had been, they honored the empty space.",
"There was talk of a huge ransom. But year after year, the corner stayed empty.",
"Then, around 951, it suddenly came back. One account says it was thrown into a mosque in Kufa, wrapped in a sack, with a note.",
"By command we took it. And by command, we have brought it back.",
"Today, the Black Stone is in pieces, held together by a silver frame.",
"But Muslims don't worship it. The caliph Umar once said to it: I know that you are a stone. You can neither benefit, nor harm anyone.",
"They stole the stone. They could not steal the faith."]
if __name__=='__main__':
    say=" \n\n".join(L).replace("Qarmatians","Karmatians")
    r=urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/nPczCjzI2devNBz1zQrb/with-timestamps?output_format=mp3_44100_128",json.dumps({"text":say,"model_id":"eleven_multilingual_v2","voice_settings":{"stability":.45,"similarity_boost":.8,"style":.25,"speed":1.0}}).encode(),{"xi-api-key":"x","Content-Type":"application/json"})
    try:d=json.load(urllib.request.urlopen(r,timeout=110))
    except urllib.error.HTTPError as e: sys.exit(e.read().decode()[:500])
    open('voice.mp3','wb').write(base64.b64decode(d['audio_base64']));a=d['alignment'];json.dump(a,open('align.json','w'))
    p=0
    for i,l in enumerate(L):
        l=l.replace("Qarmatians","Karmatians");k=say.index(l,p);p=k+len(l)
        print(i,round(a['character_start_times_seconds'][k],2),round(a['character_end_times_seconds'][p-1],2),l[:40])
