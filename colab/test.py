import subprocess,os,functools
print=functools.partial(print,flush=True)
r=lambda c:subprocess.run(c,shell=True,capture_output=True,text=True).stdout.strip()
print('GPU:',r('nvidia-smi --query-gpu=name,memory.total --format=csv,noheader')); print('CPU:',os.cpu_count(),'| RAM:',r("free -g | awk '/Mem/{print $2}'"),'GB | Disk khali:',r("df -h / | awk 'NR==2{print $4}'"))
r('ffmpeg -y -f lavfi -i testsrc2=s=1080x1920:r=30 -t 20 -c:v libx264 -preset ultrafast -crf 14 /tmp/a.mp4')
import time
for n,c in (('CPU x264','-c:v libx264 -preset medium -crf 20'),('GPU nvenc','-c:v h264_nvenc -preset p5 -cq 21')):
    t=time.time(); p=subprocess.run(f'ffmpeg -y -i /tmp/a.mp4 -vf eq=contrast=1.05 {c} /tmp/b.mp4',shell=True,capture_output=True,text=True); print(n,'20s reel:',round(time.time()-t,1),'s','ok' if p.returncode==0 else p.stderr[-200:])
r('mkdir -p /content/o && cp /tmp/b.mp4 /content/o/reel.mp4 && cp /content/in.txt /content/o/ && cd /content/o && zip -q ../out.zip *'); print('out.zip',os.path.exists('/content/out.zip'))
