"""Independent evidence tracks. No network or user-supplied command."""
from core import *
import math,subprocess,tempfile
SIG='siglip2-base-224/dedd1e3/int8'
YAM='yamnet/4d8b4a53/window12'
def fmt(t):return '%02d:%02d'%(int(t)//60,int(t)%60)
def probe(src):
    r=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-show_entries','format=duration:stream=codec_type','-of','json',str(src)],
                     capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
    need(r.returncode==0,'无法识别音视频。')
    d=json.loads(r.stdout);duration=float(d['format'].get('duration',0))
    need(0<duration<=900,'已保存，自动处理支持 15 分钟以内的媒体。')
    return duration,any(x['codec_type']=='audio' for x in d['streams'])
def encode(values,images):
    from vision import clip
    from gpu import room
    return clip(values,images,sig=True,small_cpu=not room(2250,1500))
def visual(src,kind,box=None):
    from PIL import Image,ImageOps,ImageChops,ImageStat
    if kind=='image':
        with Image.open(src) as im:
            need(im.width*im.height<=24000000,'原图过大。')
            im=ImageOps.exif_transpose(im)
            if box:
                x,y,r,b=box
                need(0<=x<r<=1 and 0<=y<b<=1,'区域无效。')
                im=im.crop((int(x*im.width),int(y*im.height),math.ceil(r*im.width),math.ceil(b*im.height)))
            v=encode([im],True)[0]
        return [dict(track='visual',loc='原图',body='图像像素',sig=v)]
    duration,_=probe(src)
    frames=[]
    stride=max(1,math.ceil(duration/120))
    with tempfile.TemporaryDirectory(dir=DATA/'work') as tmp:
        import extract
        extract.decode(src,['-an','-t','900','-vf',f'fps=1/{stride}:round=up,scale=512:320:force_original_aspect_ratio=decrease',
            '-threads','1','-frames:v','120',str(Path(tmp)/'f-%04d.jpg')])
        prev=None
        for n,p in enumerate(sorted(Path(tmp).glob('f-*.jpg'))):
            at=n*stride
            if at>=duration:break
            with Image.open(p) as im:
                thumb=im.convert('RGB').resize((32,24))
                changed=prev is not None and sum(ImageStat.Stat(ImageChops.difference(thumb,prev)).mean)/3>18
                if not frames or at-frames[-1][0]>=max(4,math.ceil(duration/36)) or (changed and at-frames[-1][0]>=max(2,stride)):
                    frames.append((at,im.convert('RGB').resize((224,224))))
                prev=thumb
    need(frames,'未解码出画面。')
    vecs=encode([f for _,f in frames],True)
    return [dict(track='visual',loc=fmt(t)+' · 画面',body='视频画面',t0=t,t1=frames[i+1][0] if i+1<len(frames) else duration,sig=v)
        for i,((t,_),v) in enumerate(zip(frames,vecs))]
def speech(src):
    duration,yes=probe(src)
    if not yes:return []
    import extract,moss
    raw=extract.decode(src,['-vn','-t','900','-ar','16000','-ac','1','-f','s16le','pipe:1'])
    if moss.available(duration):
        with tempfile.TemporaryDirectory(dir=DATA/'work') as tmp:parts=list(moss.transcribe(Path(tmp),raw))
        label='MOSS'
    else:
        from faster_whisper import WhisperModel
        import numpy as np
        engine=WhisperModel(str(ROOT/'.models/whisper'),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
        result,_=engine.transcribe(np.frombuffer(raw,dtype='<i2').astype('float32')/32768,beam_size=2,condition_on_previous_text=False,vad_filter=True,word_timestamps=True)
        parts=[(s.start,min(s.end,duration),s.text) for s in result if s.text.strip() and s.no_speech_prob<.72]
        label='Whisper'
    return [dict(track='speech',loc=fmt(a)+' – '+fmt(b)+' · '+label,body=t,t0=a,t1=b) for a,b,t in parts if b>a]
def process(x):
    k=x['track']
    if k=='visual-query':return encode(x['texts'],False)
    src=path(x['content_hash']) if 'content_hash' in x else DATA/'work'/x['temp']
    if k=='media':
        if x['kind']=='image':return {'audio':False}
        dt,yes=probe(src);return {'audio':yes,'length':dt}
    if k=='visual':return visual(src,x['kind'],x.get('box'))
    if k=='speech':return speech(src)
    import extract
    if k=='sound':
        duration,yes=probe(src)
        if not yes:return []
        with tempfile.TemporaryDirectory(dir=DATA/'work') as tmp:
            extract.folder=Path(tmp)
            extract.rows.clear()
            extract.analyze_sound(src,duration,events_only=True)
            return [dict(track='sound',body=y['body'],loc=y['loc'],t0=y['t0'],t1=y['t1'],yam=y['sound']) for y in extract.rows]
    if k=='ocr':
        from PIL import Image
        with Image.open(src) as im:
            im.thumbnail((1400,1400))
            words=extract.recognize(im)
        return [dict(track='ocr',loc='原图 · 文字识别',body=words)] if words else []
    raise Problem('未知通道。')
def store(c,x,output):
    i=x['material_id'];v=x['version_no'];k=x['track']
    if k=='media':
        if x['kind'] in ('video','image'):queue(c,i,v,'visual',SIG)
        if x['kind']=='image':queue(c,i,v,'ocr','rapidocr-v1')
        if output['audio']:
            queue(c,i,v,'sound',YAM);queue(c,i,v,'speech','speech-local-v1')
        if x['kind']=='video' and not output['audio']:return '无音轨，不能据画面判断现场声音。'
        return ''
    evidence(c,i,v,output)
    if k in ('visual','sound') and output:
        table,field,version=('siglip2_base','sig',SIG) if k=='visual' else ('yamnet_events','yam',YAM)
        ids=rows(c,'SELECT id FROM evidence WHERE material_id=%s AND version_no=%s AND track=%s ORDER BY seq_no',i,v,k)
        c.executemany('INSERT INTO '+table+' VALUES(%s,%s,%s)',[(r['id'],version,dump(part[field])) for r,part in zip(ids,output)])
    if k in ('ocr','speech','sound') and output:
        run(c,"""INSERT INTO index_work(material_id,version_no,track,pipeline,state) VALUES(%s,%s,'text',%s,'queued')
             ON DUPLICATE KEY UPDATE state='queued',lease_id=NULL""",i,v,BGE)
    return '' if output else '未检测到可用内容。'
