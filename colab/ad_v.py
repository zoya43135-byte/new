import subprocess,os,time,gc,traceback,functools
print=functools.partial(print,flush=True);T0=time.time()
subprocess.run('pip install -q -U diffusers transformers accelerate bitsandbytes ftfy imageio imageio-ffmpeg 2>&1 | tail -1',shell=True)
os.environ['PYTORCH_CUDA_ALLOC_CONF']='expandable_segments:True'
import torch
from PIL import Image
from diffusers import WanImageToVideoPipeline,AutoencoderKLWan,WanTransformer3DModel
from diffusers.utils import export_to_video
from transformers import UMT5EncoderModel,BitsAndBytesConfig
O='/content/o';os.makedirs(O,exist_ok=True)
def z():subprocess.run(f'cd {O} && rm -f ../out.zip && zip -q ../out.zip *',shell=True)
Q={'a':('A young man at a desk works on his laptop, he sighs worried and slowly rubs his forehead with one hand, natural subtle movement, slow camera push in, cinematic commercial',61),
'b':('In a dark room a young man looks up and around, frustrated and surprised, he shakes his head slightly and breathes out, light flickers on his face, handheld camera, cinematic commercial',49),
'd':('A smiling young man sitting outdoors at sunset looks down at the phone in his hands, taps the screen with his thumb and smiles wider, gentle wind, slow camera move, cinematic commercial',41),
'e':('A happy young man leans back with his hands behind his head, laughs with relief and breathes in, slow camera push in, cinematic commercial',41)}
NEG='blurry, distorted face, morphing, extra fingers, extra limbs, deformed hands, static, frozen, text, subtitles, overexposed, cartoon'
M='Wan-AI/Wan2.2-TI2V-5B-Diffusers'
te=UMT5EncoderModel.from_pretrained(M,subfolder='text_encoder',quantization_config=BitsAndBytesConfig(load_in_8bit=True),dtype=torch.float16,device_map={'':0})
p=WanImageToVideoPipeline.from_pretrained(M,text_encoder=te,transformer=None,vae=None);E={}
with torch.no_grad():
    for k,(q,_) in Q.items():
        a,b=p.encode_prompt(q,NEG,True,1,device='cuda');E[k]=(a.half().cpu(),b.half().cpu())
del te,p;gc.collect();torch.cuda.empty_cache();print('text',round(time.time()-T0))
tr=WanTransformer3DModel.from_pretrained(M,subfolder='transformer',torch_dtype=torch.float16,device_map={'':0});print('transformer',round(time.time()-T0))
v=AutoencoderKLWan.from_pretrained(M,subfolder='vae',torch_dtype=torch.float16);v.enable_tiling()
p=WanImageToVideoPipeline.from_pretrained(M,text_encoder=None,transformer=tr,vae=v);p.vae.to('cuda');p.set_progress_bar_config(mininterval=30)
last=600
for k,(q,n) in Q.items():
    if time.time()-T0+last*1.15>5000:print('no time for',k);break
    t=time.time()
    try:
        a,b=E[k]
        x=p(image=Image.open(f'/content/{k}.jpg').convert('RGB'),prompt_embeds=a.cuda(),negative_prompt_embeds=b.cuda(),height=1280,width=704,num_frames=n,num_inference_steps=22,guidance_scale=5.0,generator=torch.Generator('cuda').manual_seed(3),output_type='np').frames[0]
        last=time.time()-t;print('clip',k,round(last),float(x.min()),float(x.max()),round(torch.cuda.max_memory_allocated()/1e9,1));export_to_video(x,f'{O}/{k}.mp4',fps=24,quality=10)
    except Exception:traceback.print_exc()
    gc.collect();torch.cuda.empty_cache();z()
