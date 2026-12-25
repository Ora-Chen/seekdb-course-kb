"""Disjoint image/text spaces for CLIP B/32 and SigLIP2 Base."""
from common import WEIGHTS,guard,lean_lookup
import numpy as np
def clip(data,images=False,*,sig=False,small_cpu=False):
    import sys,os,json
    from gpu import room,vram
    gpu_path=WEIGHTS.parent/'.gpu'
    compact=small_cpu and sig and not images and lean_lookup()
    guard(1000 if compact else 1300 if small_cpu else 1900)
    use_gpu=not small_cpu and gpu_path.is_dir() and room(1900,1200)
    if use_gpu:sys.path.insert(0,str(gpu_path))
    import onnxruntime as ort
    guard(955 if compact else 1170 if small_cpu else 1750)
    path=WEIGHTS/('siglip2' if sig else 'clip')
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=2
    opt.inter_op_num_threads=1
    opt.enable_cpu_mem_arena=False
    if compact:opt.add_session_config_entry("session.disable_prepacking","1")
    name='vision' if images else 'text'
    if small_cpu:opt.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    providers=['CPUExecutionProvider']
    if use_gpu and 'DmlExecutionProvider' in ort.get_available_providers():
        if images or sig:
            opt.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
            opt.add_free_dimension_override_by_name('batch_size',1)
        opt.enable_mem_pattern=False
        opt.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
        providers.insert(0,('DmlExecutionProvider',{'device_id':os.getenv('ZHIYE_DML','1')}))
    profile=os.getenv('ZHIYE_PROFILE')=='1'
    if profile:
        opt.enable_profiling=True
        opt.profile_file_prefix=str(WEIGHTS.parent/'.studio-test'/name)
    filename=name+('_model_int8.onnx' if sig else '_model_quantized.onnx')
    lookup=sig and not images and lean_lookup()
    if lookup:filename='text_lookup.onnx'
    session=ort.InferenceSession(str(path/filename),opt,providers=providers)
    if profile and sig:print('outputs',[(v.name,v.shape) for v in session.get_outputs()],file=sys.stderr)
    if sig and not images:
        import sentencepiece
        tokenizer=sentencepiece.SentencePieceProcessor(model_file=str(path/'tokenizer.model'))
    elif not images:
        from tokenizers import Tokenizer
        tokenizer=Tokenizer.from_file(str(path/'tokenizer.json'))
        tokenizer.enable_truncation(max_length=77)
    results=[]
    for value in data:
        if small_cpu:guard(820)
        if images:
            from PIL import ImageOps
            if sig:
                x=np.asarray(value.convert('RGB').resize((224,224),2),np.float32)/127.5-1
            else:
                x=np.array(ImageOps.fit(value.convert('RGB'),(224,224),method=3),np.float32)/255
                x=(x-[.48145466,.4578275,.40821073])/[.26862954,.26130258,.27577711]
            arg={'pixel_values':x.transpose(2,0,1)[None].astype('float32')}
        elif sig:
            ids=tokenizer.encode(value.lower().strip())[:63]+[tokenizer.eos_id()]
            arg={'input_ids':np.array([ids+[0]*(64-len(ids))],dtype='int64')}
            if lookup:
                name_lookup=next(i.name for i in session.get_inputs() if i.type=='tensor(uint8)')
                with (path/'vocab.u8').open('rb') as table:
                    rows={}
                    for key in set(ids+[0]):
                        table.seek(key*768)
                        rows[key]=table.read(768)
                    data_bytes=b''.join(rows[k] for k in arg['input_ids'][0])
                arg[name_lookup]=np.frombuffer(data_bytes,np.uint8).reshape(1,64,768)
            if any(i.name=='attention_mask' for i in session.get_inputs()):
                arg['attention_mask']=np.ones((1,64),dtype='int64')
        else:
            arg={'input_ids':np.array([tokenizer.encode(value).ids],dtype='int64')}
        v=session.run(['pooler_output'] if sig else None,arg)[0][0]
        if v.shape!=((768,) if sig else (512,)) or not np.linalg.norm(v)>0:raise ValueError(f'向量维数异常 {v.shape}, norm={np.linalg.norm(v)}')
        results.append((v/np.linalg.norm(v)).tolist())
    if profile:
        from pathlib import Path
        from collections import Counter
        p=Path(session.end_profiling())
        events=json.loads(p.read_text('utf8'))
        print(name,dict(Counter(e['args']['provider'] for e in events if e.get('args',{}).get('provider'))),'GPU MiB',vram()[1],file=sys.stderr)
        p.unlink()
    return results
if __name__=='__main__':
    import sys,json
    sig='--siglip2' in sys.argv
    value=json.loads(sys.stdin.buffer.read())
    if '--batch' in sys.argv:print(json.dumps(clip(value,sig=sig)))
    else:
        vec=clip([value],sig=sig)[0]
        print(json.dumps(vec+[0]*256 if sig else vec))
