"""Chinese BGE encoder. The same model and pooling are used for queries and passages."""
import os,sys,json
from common import WEIGHTS,ROOT,guard,need,psutil,Problem
from gpu import vram

MODEL_DIR=WEIGHTS/'bge-zh'
VERSION='bge-small-zh-v1.5/75c43b0/fp16/cls-254-v1'
def encode(texts,profile=False,*,cpu_small=False,query=False):
    if not texts:return []
    short=query and cpu_small and len(texts)==1 and len(texts[0])<=128
    guard(858 if short else 930 if cpu_small else 1350)
    import numpy as np
    from tokenizers import Tokenizer
    path=ROOT.parent/'.gpu'
    use_gpu=not cpu_small and path.is_dir() and vram()[0]>1050 and psutil.virtual_memory().available>=1700*1048576
    if use_gpu:sys.path.insert(0,str(path))
    import onnxruntime as ort
    options=ort.SessionOptions()
    options.intra_op_num_threads=2
    options.inter_op_num_threads=1
    options.enable_cpu_mem_arena=False
    providers=['CPUExecutionProvider']
    if use_gpu and 'DmlExecutionProvider' in ort.get_available_providers():
        options.enable_mem_pattern=False
        options.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
        options.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
        options.add_free_dimension_override_by_name('batch_size',1)
        options.add_free_dimension_override_by_name('sequence_length',256)
        providers.insert(0,('DmlExecutionProvider',{'device_id':os.getenv('ZHIYE_DML','1')}))
    if profile:
        options.enable_profiling=True
        options.profile_file_prefix=str(ROOT.parent/'.studio-test'/'bge')
    tok=Tokenizer.from_file(str(MODEL_DIR/'tokenizer.json'))
    tok.no_truncation()
    tok.no_padding()
    before=vram()[1] if profile else 0
    model=ort.InferenceSession(str(MODEL_DIR/('model_int8.onnx' if cpu_small else 'model_fp16.onnx')),options,providers=providers)
    output=[]
    low=10**6
    for text in texts:
        low=min(low,psutil.virtual_memory().available//1048576)
        guard(750 if cpu_small else 1150)
        tokens=tok.encode(text,add_special_tokens=False).ids
        need(tokens,'没有可编码的文字。')
        value=np.zeros(512,np.float32)
        for start in range(0,len(tokens),254):
            part=tokens[start:start+254]
            width=256 if use_gpu else len(part)+2
            ids=np.zeros((1,width),np.int64)
            ids[0,:len(part)+2]=[101,*part,102]
            mask=np.zeros_like(ids)
            mask[0,:len(part)+2]=1
            arg={'input_ids':ids,'attention_mask':mask,'token_type_ids':np.zeros_like(ids)}
            vec=model.run(None,arg)[0][0,0].astype(np.float32)
            value+=vec*len(part)
        norm=np.linalg.norm(value)
        need(np.isfinite(norm) and norm>0,'语义向量无效。')
        output.append((value/norm).tolist())
    if profile:
        from collections import Counter
        from pathlib import Path
        p=Path(model.end_profiling())
        events=json.loads(p.read_text('utf8'))
        print('nodes',dict(Counter(e['args']['provider'] for e in events if e.get('args',{}).get('provider'))),
              'VRAM MiB before / running',before,vram()[1],'min free MiB',low,'peak RSS',psutil.Process().memory_info().peak_wset//1048576,file=sys.stderr)
        p.unlink()
    return output

if __name__=='__main__':
    try:
        data=json.loads(sys.stdin.buffer.read())
        sys.stdout.buffer.write(json.dumps(encode(data,'--profile' in sys.argv),allow_nan=False).encode())
    except Problem as e:
        print(str(e),file=sys.stderr);sys.exit(2)
