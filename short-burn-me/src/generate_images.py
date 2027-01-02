import torch,time,sys,json,os
from diffusers import StableDiffusionXLPipeline,DPMSolverMultistepScheduler,AutoencoderKL
torch.set_num_threads(4)
m='/root/gen/m';dt=torch.bfloat16
p=StableDiffusionXLPipeline.from_pretrained(m,torch_dtype=dt,variant=None,use_safetensors=True,
  unet=__import__('diffusers').UNet2DConditionModel.from_pretrained(m,subfolder='unet',variant='fp16',torch_dtype=dt),
  vae=AutoencoderKL.from_pretrained(m,subfolder='vae',torch_dtype=dt),
  text_encoder=__import__('transformers').CLIPTextModel.from_pretrained(m,subfolder='text_encoder',variant='fp16',torch_dtype=dt),
  text_encoder_2=__import__('transformers').CLIPTextModelWithProjection.from_pretrained(m,subfolder='text_encoder_2',variant='fp16',torch_dtype=dt))
p.scheduler=DPMSolverMultistepScheduler.from_config(p.scheduler.config,algorithm_type='dpmsolver++',use_karras_sigmas=True,timestep_spacing='trailing')
p.unet.to(memory_format=torch.channels_last); p.set_progress_bar_config(disable=True)
NEG='cartoon, drawing, painting, 3d render, text, watermark, letters, deformed hands, extra fingers, fused fingers, blurry, oversaturated, modern clothing'
STY=', cinematic film still, photorealistic, 35mm film, natural skin texture, moody low key lighting, fine grain, highly detailed'
jobs=json.load(open(sys.argv[1])); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
for r in (0,1):
 for j in jobs:
  for s in j.get('seeds',[11,12])[r:r+1]:
    f=f"{out}/{j['id']}-{s}.png"
    if os.path.exists(f): continue
    t=time.time(); im=p(prompt=j['p']+STY,negative_prompt=NEG+', '+j.get('n',''),width=768,height=1344,num_inference_steps=j.get('steps',6),guidance_scale=j.get('cfg',1.5),generator=torch.Generator().manual_seed(s)).images[0]; im.save(f); print(f,f'{time.time()-t:.0f}s',flush=True)
