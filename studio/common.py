"""Local services only. No user-controlled model hosts or process arguments."""
from pathlib import Path
import hashlib
import json
import os
import secrets
import time
import urllib.request
import psutil

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / ('.studio-test' if os.getenv('ZHIYE_TEST')=='1' else '.local')
PORT = 5081 if DATA.name=='.studio-test' else 5080
HOST = f'http://127.0.0.1:{PORT}'
WEIGHTS = ROOT.parent / '.models'
OLLAMA = 'http://127.0.0.1:11434/api/'
MODEL = 'qwen3.5:4b'
PI_MODELS = ('extract','qwen3:0.6b',MODEL)
PI_SECONDS = 100
PI_STEPS = 4
ENCODER = 'qwen3-embedding:0.6b'
MAX_BYTES = 96*1024*1024
def uid(): return secrets.token_hex(10)
def now(): return time.time_ns()//1000000
def digest(value): return hashlib.sha256(value).hexdigest()
def dump(obj): return json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def put(path,value):
    temp=path.with_suffix('.tmp')
    temp.write_text(dump(value),'utf8')
    temp.replace(path)
def load(path): return json.loads(path.read_text('utf8'))
class Problem(Exception):
    def __init__(self,msg,status=400):
        self.status=status
        super().__init__(msg)
def need(ok,msg,status=400):
    if not ok: raise Problem(msg,status)
def short(s,limit):
    need(isinstance(s,str) and 0<len(s.strip())<=limit and '\x00' not in s, f'请输入 1 至 {limit} 个字符。')
    return s.strip()
def guard(mb=380):
    need(psutil.virtual_memory().available>mb*1048576,'可用内存不足，已暂停。请释放内存后重试。',503)
def local(endpoint,body,timeout=95):
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req=urllib.request.Request(OLLAMA+endpoint,data=dump(body).encode(),headers={'Content-Type':'application/json'})
    try:
        with op.open(req,timeout=timeout) as r:return json.load(r)
    except (OSError,ValueError) as e: raise Problem('本机 Ollama 模型未就绪，请检查服务与模型后重试。',503) from e
def lean_lookup():
    path=WEIGHTS/'siglip2'
    return (path/'text_lookup.onnx').is_file() and (path/'vocab.u8').is_file() and (path/'vocab.u8').stat().st_size==256000*768

def sig_available():
    return all((WEIGHTS/'siglip2'/f).is_file() for f in ('text_model_int8.onnx','vision_model_int8.onnx','tokenizer.model'))

def model_guard(tag):
    if tag=='extract':return guard(630)
    from gpu import vram
    free=vram()[0]
    minimum={MODEL:5400,'qwen3:0.6b':3200,ENCODER:2850}[tag]
    need(free>=(4800 if tag==MODEL else 1600),'独立显存余量不足，暂不加载本机模型。',503)
    if psutil.virtual_memory().available>=minimum*1048576:return
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(OLLAMA+'ps',timeout=2) as r:
            if any(m['name']==tag for m in json.load(r)['models']):
                guard(1800);return
    except (OSError,ValueError,KeyError):pass
    raise Problem(f'载入 {tag} 需至少 {minimum} MiB 可用内存，请稍后重试。',503)
def encode(texts,timeout=95):
    model_guard(ENCODER)
    vectors=[]
    for i in range(0,len(texts),10):
        guard(1750)
        data=local('embed',{'model':ENCODER,'input':texts[i:i+10],'keep_alive':'5s','options':{'num_ctx':1024,'num_thread':2,'num_gpu':99}},timeout)
        vectors.extend(data.get('embeddings',[]))
    need(len(vectors)==len(texts) and all(len(v)==1024 for v in vectors),'向量长度异常。')
    return vectors
def model(prompt,image=None,limit=150,timeout=95):
    model_guard(MODEL)
    m={'role':'user','content':prompt}
    if image: m['images']=[image]
    return local('chat',{'model':MODEL,'messages':[m],'stream':False,'think':False,'keep_alive':'3s',
                       'options':{'num_ctx':3072,'num_thread':2,'temperature':0,'num_gpu':99,'num_predict':limit}},timeout)['message']['content'].strip()
