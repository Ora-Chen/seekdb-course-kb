"""One bounded CPU batch. Reads immutable objects, has no effective user or SQL credentials."""
from core import *
import zipfile,xml.etree.ElementTree as ET
import psutil
def pages(file,kind):
    if kind=='pdf':
        import pymupdf
        with pymupdf.open(str(file),filetype='pdf') as doc:
            need(not doc.needs_pass,'PDF 加密。')
            for page in doc:
                yield page.number+1,page.get_text()
        return
    with zipfile.ZipFile(file) as z:
        names=[]
        if kind=='docx':names=['word/document.xml']
        if kind=='pptx':names=sorted((n for n in z.namelist() if re.fullmatch('ppt/slides/slide[0-9]+.xml',n)),key=lambda n:int(n[16:-4]))
        if kind=='xlsx':names=['xl/sharedStrings.xml'] if 'xl/sharedStrings.xml' in z.namelist() else []
        need(sum(z.getinfo(n).file_size for n in names)<64000000,'文稿内容过大。')
        for i,name in enumerate(names,1):
            xml=z.read(name)
            need(b'<!DOCTYPE' not in xml,'不处理活动文档。')
            yield i,' '.join(e.text for e in ET.fromstring(xml).iter() if e.tag.endswith('}t') and e.text)
def parse(file,kind):
    out=[]
    for i,value in pages(file,kind):
        rawtext=re.sub(r'(?<=[一-龥])\s+(?=[一-龥])','',value.strip())
        for j in range(0,len(rawtext),460):
            body=rawtext[j:j+460].strip()
            if body:
                loc=('文档' if kind=='docx' else '共享字符串' if kind=='xlsx' else f'第 {i} 页')
                out.append(dict(track='page' if kind not in ('docx','xlsx') else 'text',page=i,loc=loc+' · 段 '+str(j//460+1),body=body))
        need(len(out)<25000,'文本过长，保留原件。')
    return out
def work(x):
    if x['track']=='extra':
        from supplement import extract
        return extract(x)
    if x['track']=='parse':return parse(path(x['content_hash']),x['kind'])
    if x['track'] in ('text','query'):
        from embedding import encode
        return encode(x['texts'],cpu_small=True,query=x['track']=='query')
    import media
    return media.process(x)
if __name__=='__main__':
    try:
        result=work(json.loads(sys.stdin.buffer.read()))
        out={'result':result,'peak':psutil.Process().memory_info().peak_wset//1048576}
    except Exception as e:
        out={'error':str(e) if isinstance(e,Problem) else '未完成处理。'+type(e).__name__}
    sys.stdout.buffer.write(dump(out).encode())
