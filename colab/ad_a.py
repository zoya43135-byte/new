import subprocess,os,time,gc,traceback,functools
print=functools.partial(print,flush=True)
subprocess.run('pip install -q -U diffusers transformers accelerate bitsandbytes ftfy imageio imageio-ffmpeg 2>&1 | tail -1',shell=True)
os.environ['PYTORCH_CUDA_ALLOC_CONF']='expandable_segments:True'
import torch
from PIL import Image
O='/content/o';os.makedirs(O,exist_ok=True)
def z():subprocess.run(f'cd {O} && rm -f ../out.zip && zip -q ../out.zip *',shell=True)
def job():
    from diffusers import StableDiffusionXLPipeline,DPMSolverSDEScheduler,DPMSolverMultistepScheduler
    t=time.time()
    p=StableDiffusionXLPipeline.from_pretrained('SG161222/RealVisXL_V5.0_Lightning',torch_dtype=torch.float16,variant='fp16').to('cuda')
    p.scheduler=DPMSolverMultistepScheduler.from_config(p.scheduler.config,use_karras_sigmas=True,algorithm_type='sde-dpmsolver++')
    p.enable_vae_slicing();print('load',time.time()-t)
    man='handsome 26 year old Pakistani man, short trimmed beard, black hair, olive green hoodie'
    S={'a_desk':f'commercial advertising film still, {man}, sitting at a home desk at night, worried expression, hand on forehead, looking down at an open laptop seen from behind, warm desk lamp, bookshelf in background, shallow depth of field, 35mm, natural skin texture',
    'b_dark':f'commercial advertising film still, {man}, in a pitch dark room during a power cut, face lit only by cold blue light of a phone held in his hand, shocked frustrated expression, black background, high contrast, 50mm, natural skin texture',
    'c_cafe':'commercial advertising film still, 24 year old Pakistani woman, light yellow dupatta scarf loosely over hair, sitting in a sunny modern cafe, smiling warmly, looking at the phone in her hand, phone seen from behind, coffee cup on table, bright daylight, bokeh, 50mm, natural skin texture',
    'd_village':f'commercial advertising film still, {man}, sitting outdoors on a wooden charpai in a green Punjab village field at golden hour, smiling, looking at the phone in his hand, phone seen from behind, sun flare, 35mm, natural skin texture',
    'e_happy':f'commercial advertising film still, {man}, leaning back in a chair with hands behind head, big relieved smile, closed laptop on the desk in front of him, bright modern room, morning sunlight, 35mm, natural skin texture',
    'f_type':'commercial advertising film still, close up over the shoulder of hands typing on a laptop keyboard, wooden desk, warm evening light, blurred dark screen, coffee mug, shallow depth of field, macro, 50mm'}
    N='text, watermark, logo, extra fingers, deformed hands, extra limbs, cartoon, painting, plastic skin, lowres, two phones'
    for n,q in S.items():
        for s in range(4):
            im=p(q,negative_prompt=N,width=768,height=1344,num_inference_steps=7,guidance_scale=1.8,generator=torch.Generator('cuda').manual_seed(100+s)).images[0];im.save(f'{O}/{n}_{s}.jpg',quality=93)
        print(n,round(time.time()-t))
    z();del p;gc.collect();torch.cuda.empty_cache()
def wan():
    from diffusers import WanImageToVideoPipeline,AutoencoderKLWan,WanTransformer3DModel,UniPCMultistepScheduler
    from diffusers.utils import export_to_video
    from transformers import UMT5EncoderModel,BitsAndBytesConfig
    M='Wan-AI/Wan2.2-TI2V-5B-Diffusers';t=time.time()
    te=UMT5EncoderModel.from_pretrained(M,subfolder='text_encoder',quantization_config=BitsAndBytesConfig(load_in_8bit=True),torch_dtype=torch.float16,device_map={'':0})
    p=WanImageToVideoPipeline.from_pretrained(M,text_encoder=te,transformer=None,vae=None)
    with torch.no_grad():pe,ne=p.encode_prompt('He sighs and rubs his forehead while looking at the laptop, subtle natural movement, slow camera push in, cinematic','blurry, distorted face, morphing, extra fingers, static, text',True,1,device='cuda')
    pe,ne=pe.half().cpu(),ne.half().cpu();del te,p;gc.collect();torch.cuda.empty_cache();print('text',round(time.time()-t))
    tr=WanTransformer3DModel.from_pretrained(M,subfolder='transformer',torch_dtype=torch.float16,device_map={'':0});print('transformer',round(time.time()-t),torch.cuda.memory_allocated()/1e9)
    v=AutoencoderKLWan.from_pretrained(M,subfolder='vae',torch_dtype=torch.float16);v.enable_tiling()
    p=WanImageToVideoPipeline.from_pretrained(M,text_encoder=None,transformer=tr,vae=v);p.vae.to('cuda')
    im=Image.open(f'{O}/a_desk_0.jpg');w=int(1344*704/1280);im=im.crop(((768-w)//2,0,(768+w)//2,1344)).resize((704,1280),Image.LANCZOS)
    x=p(image=im,prompt_embeds=pe.cuda(),negative_prompt_embeds=ne.cuda(),height=1280,width=704,num_frames=49,num_inference_steps=20,guidance_scale=5.0,generator=torch.Generator('cuda').manual_seed(1),output_type='np').frames[0]
    print('video',round(time.time()-t),x.min(),x.max(),torch.cuda.max_memory_allocated()/1e9);export_to_video(x,f'{O}/wan_a.mp4',fps=24,quality=9)
for f in(job,wan):
    try:f()
    except Exception:traceback.print_exc()
    gc.collect();torch.cuda.empty_cache();z()
