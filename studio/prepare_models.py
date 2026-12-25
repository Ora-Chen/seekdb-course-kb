from pathlib import Path
import subprocess,json,hashlib,sys
root=Path(__file__).resolve().parent
for file in json.loads((root/'weights.json').read_text('utf-8-sig')):
    name=file['path']
    if '--v2-text' in sys.argv and name not in ('bge-zh/tokenizer.json','bge-zh/model_int8.onnx'):continue
    if '--v2-media' in sys.argv and not name.startswith(('siglip2/','whisper/','yamnet.')):continue
    target=root.parent/'.models'/name
    def verified(p):
        if not p.is_file():return False
        with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()==file['sha256']
    if verified(target):
        print('OK',name);continue
    target.parent.mkdir(exist_ok=True,parents=True)
    if name.startswith('bge-zh/'):
        url='https://huggingface.co/Xenova/bge-small-zh-v1.5/resolve/75c43b069aac4d136ba6bc1122f995fedcfd2781/'+('onnx/' if name.endswith('.onnx') else '')+target.name
    elif name.startswith('clip/'):
        url='https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/'+('onnx/' if name.endswith('.onnx') else '')+target.name
    elif name.startswith('siglip2/'):
        url='https://huggingface.co/onnx-community/siglip2-base-patch16-224-ONNX/resolve/dedd1e35000301332db9d8d769b3c0f9d5af72ad/'+('onnx/' if name.endswith('.onnx') else '')+target.name
    elif name.startswith('whisper/'):
        url='https://huggingface.co/Systran/faster-whisper-tiny/resolve/main/'+target.name
    else:
        url='https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite'
    tmp=target.with_suffix('.partial')
    subprocess.run(['curl.exe','-fL','--retry','2','--max-time','300','-o',str(tmp),url],check=True)
    if not verified(tmp):raise SystemExit('Model checksum differs. Check source before use: '+name)
    tmp.replace(target)
