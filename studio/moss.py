"""MOSS-Transcribe-Diarize 0.9B Q8, local file input, no network server."""
from common import WEIGHTS,need
from gpu import room
import re,wave,subprocess,time,psutil
from pressure import counters

directory=WEIGHTS/'moss'
binfile=directory/'cuda'/'llama-mtmd-cli.exe'
weights=directory/'MOSS-Transcribe-Diarize-Q8_0.gguf'
projection=directory/('mmproj-'+weights.name)
instruction='转写这段音频。按每段的开始秒数、说话人编号、说话原文、结束秒数输出，格式为 [0.00][S01]内容[1.50]。'
def command(path,seconds):
    need(room(2700,2600),'MOSS 需要更多可用内存或独立显存。')
    return [str(binfile),'--offline','--no-warmup','--no-host','--fit','off','--load-mode','none','--device','CUDA0','--mmproj-device','CUDA0',
            '-ngl','99','-m',str(weights),'--mmproj',str(projection),'-c',str(2048 if seconds<=45 else 4096),'-t','2',
            '-b','256','-ub','128','--temp','0','-n',str(min(1800,160+int(seconds*9))),'--audio',str(path),'-p',instruction]
def available(seconds):
    return seconds<=90 and room(2700,2600) and all(p.is_file() for p in (binfile,weights,projection))

def transcribe(folder,pcm):
    seconds=len(pcm)/32000
    path=folder/'input.wav'
    try:
        with wave.open(str(path),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','not compressed'))
            f.writeframes(pcm)
        proc=subprocess.Popen(command(path,seconds),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              creationflags=subprocess.CREATE_NO_WINDOW)
        start=time.monotonic();prev=None
        try:
            while True:
                try:
                    out=proc.communicate(timeout=.15)[0]
                    break
                except subprocess.TimeoutExpired:
                    free=psutil.virtual_memory().available//1048576
                    h=counters().get(proc.pid,(0,prev))[1]
                    need(free>1536 and (free>=1800 or prev is None or h-prev<70),'内存保护已停止转写，可稍后重试。')
                    need(time.monotonic()-start<120,'MOSS 转写超时。')
                    prev=h
        finally:
            if proc.poll() is None:proc.terminate();proc.wait()
        need(proc.returncode==0,'MOSS 未能完成转写，请核对 CUDA 运行环境。')
        parts=segments(out.decode('utf-8','replace'))
        need(parts and all(0<=a<b<=seconds+.5 for a,b,_ in parts),'没有取得有效语音时间段。')
        return [(a,min(seconds,b),text) for a,b,text in parts if a<seconds]
    finally:path.unlink(missing_ok=True)

def segments(s):
    return [(float(a),float(b),txt.strip()) for a,who,txt,b in re.findall(r'\[(\d+(?:\.\d+)?)\]\[S(\d+)\]([^\[\n]+?)\[(\d+(?:\.\d+)?)\]',s) if txt.strip()!='内容']
