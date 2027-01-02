// generates voiceover (with per-character timings) and sound effects through ElevenLabs
import fs from 'fs'
const L=[
 ['h1','When I die... burn me.'],
 ['h2','Crush what is left. And scatter me in the wind.'],
 ['b','Those were a dying man\'s last words to his sons.'],
 ['c','The Prophet, peace be upon him, told us about him.'],
 ['d','A man who had sinned all his life. Who had never done a single good deed.'],
 ['e','And now, he was terrified. If Allah takes hold of me, He will punish me like He has never punished anyone.'],
 ['f','So he made his sons promise. And when he died... they did it.'],
 ['g','Half of his ashes, they scattered over the land. The other half, into the sea.'],
 ['h','He thought there would be nothing left to find.'],
 ['i','But Allah commanded the land. And He commanded the sea. And every grain... came back.'],
 ['j','And there he was. Standing.'],
 ['k','Allah asked him: What made you do this?'],
 ['l','He said: My Lord... I was afraid of You.'],
 ['m','And Allah... forgave him.'],
 ['n','He ran from the punishment of his Lord... and found His mercy.'],
 ['o','So when you feel too far gone, remember the man who said:'],
]
const V=process.env.VOICE||'JBFqnCBsd6RMkjVDRZzb', out=process.env.OUT||'audio'
fs.mkdirSync(out,{recursive:true})
const post=(u,b)=>fetch('https://api.elevenlabs.io'+u,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(b)})
const only=process.argv[2]
if(!only||only=='vo') for(let i=0;i<L.length;i++){const [id,text]=L[i]
 const r=await post(`/v1/text-to-speech/${V}/with-timestamps?output_format=mp3_44100_128`,{text,model_id:'eleven_multilingual_v2',seed:7,previous_text:L[i-1]?.[1],next_text:L[i+1]?.[1],voice_settings:{stability:.42,similarity_boost:.8,style:.35,speed:1.0}})
 if(!r.ok){console.log(id,r.status,await r.text());process.exit(1)}
 const j=await r.json(); fs.writeFileSync(`${out}/${id}.mp3`,Buffer.from(j.audio_base64,'base64'))
 const a=j.alignment,w=[];let cur=null
 a.characters.forEach((c,k)=>{if(/\s/.test(c)){cur=null;return} if(!cur){cur={w:'',s:a.character_start_times_seconds[k]};w.push(cur)} cur.w+=c;cur.e=a.character_end_times_seconds[k]})
 fs.writeFileSync(`${out}/${id}.json`,JSON.stringify({text,words:w})); console.log(id,w.at(-1).e.toFixed(2))
}
if(!only||only=='sfx') await Promise.all(Object.entries({
 wind:['desolate desert wind blowing at night, low howling, seamless ambience, no music',20],
 fire:['campfire crackling and burning strongly, close up, no music',12],
 sea:['calm dark ocean waves at night, ambience, no music',14],
 gather:['millions of sand grains rushing together, swirling whoosh building in intensity, magical, no music',6],
 boom:['single deep cinematic low impact boom with long reverb tail, no music',4],
 heart:['slow deep heartbeat, tense, close, no music',8],
 gust:['strong sudden gust of wind carrying dust away, no music',4],
 birds:['soft peaceful dawn ambience, gentle breeze, distant birds, no music',12],
}).map(async([k,[text,d]])=>{const r=await post('/v1/sound-generation?output_format=mp3_44100_128',{text,duration_seconds:d,prompt_influence:.5});if(!r.ok)return console.log(k,r.status,(await r.text()).slice(0,200));fs.writeFileSync(`${out}/sfx-${k}.mp3`,Buffer.from(await r.arrayBuffer()));console.log('sfx',k)}))
