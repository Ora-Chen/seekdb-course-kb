"""On-demand local evidence for retained items. Never execute, unpack or render attachments."""
from core import *
import struct,subprocess,zipfile
from xml.etree import ElementTree as ET

def reason(m):
    if m['kind']=='empty':return '空文件，添加内容并换版后可查。',''
    if m['kind'] in ('note','text'):return '只含空白，没有可索引的正文。',''
    name=Path(m['filename'])
    if '.obsidian' in [p.lower() for p in name.parts]:return 'Obsidian 配置或插件，保留原件，不读内容。',''
    ext=name.suffix[1:].lower()
    if m['kind']=='file' and ext in ('ppt','zip','7z','svg'):
        return {'ppt':'旧讲义 · 当前幻灯片文字','zip':'ZIP · 目录条目','7z':'7z · 目录条目','svg':'SVG · 可见文字和描述'}[ext],ext
    if m['kind']=='file':return '未支持的格式，仅可按文件名查找。',''
    return '请查看下方处理状态。',''
def coverage(c,u):
    need(u==5,'仅私人空间可查看。',403)
    docs=available(c,u,dict(mode='home'))
    missing=[]
    for m in docs:
        if m['chunks']:continue
        why,ext=reason(m)
        state=one(c,"SELECT state,detail FROM index_work WHERE material_id=%s AND version_no=%s AND track='extra'",m['id'],m['rev'])
        if state:why=state['detail'] or ('等待处理' if state['state']=='queued' else '正在处理')
        missing.append(dict(id=m['id'],rev=m['rev'],filename=m['filename'],reason=why,can=bool(ext and not state)))
    return dict(total=len(docs),missing=missing)
def enqueue(c,u,d):
    need(u==5,'仅私人空间可使用。',403)
    batch=d['files']
    need(isinstance(batch,list) and 0<len(batch)<=60,'一次最多处理 60 份。')
    count=0
    for row in batch:
        m=get(c,u,row['id'],row['rev'])
        i,v=m['id'],m['rev']
        _,ext=reason(m)
        need(ext and m['owner_id']==u,'这份资料没有适用的补充方式。')
        if one(c,"SELECT id FROM index_work WHERE material_id=%s AND version_no=%s AND track='extra'",i,v):continue
        queue(c,i,v,'extra',ext+'-v1');count+=1
        audit(c,u,'supplement',i,dict(rev=v,kind=ext))
    return count

def slides(file):
    # MS-PPT: newest persistence map first. Read only the active slide list and its slide objects.
    import pythoncom
    need(file.stat().st_size<=32*1024**2,'旧讲义过大，请用新版格式。')
    storage=pythoncom.StgOpenStorage(str(file),None,0x20)
    def stream(name):
        return storage.OpenStream(name,None,0x10,0).Read(file.stat().st_size)
    data=stream('PowerPoint Document')
    def number(buf,off):return struct.unpack_from('<I',buf,off)[0]
    def header(buf,start):
        flags,t,n=struct.unpack_from('<HHI',buf,start)
        need(n<=len(buf)-start-8,'讲义记录不完整。')
        return flags,t,buf[start+8:start+8+n]
    def records(buf):
        pos=0
        while pos<len(buf):
            flags,t,body=header(buf,pos)
            yield flags,t,body
            pos+=8+len(body)
    def text_records(buf,depth=0):
        need(depth<18,'文稿嵌套过深。')
        for fl,t,b in records(buf):
            if t in (4000,4008):yield b.decode('utf-16-le' if t==4000 else 'latin1',errors='replace')
            elif fl&15==15 or t==0xf00d:yield from text_records(b,depth+1)
    current=stream('Current User')
    need(number(current,12)==0xE391C05F,'讲义加密或未受支持。')
    edit=number(current,16);indices={};doc=None;seen=set()
    while edit:
        need(edit not in seen and len(seen)<1000,'讲义保存记录无效。')
        seen.add(edit)
        _,t,b=header(data,edit);need(t==4085,'讲义修订不可读。')
        if doc is None:doc=number(b,16)
        edit=number(b,8)
        _,t,b=header(data,number(b,12));need(t==6002,'未找到当前文稿目录。')
        pos=0
        while pos<len(b):
            head=number(b,pos);pos+=4
            for i in range(head>>20):
                indices.setdefault((head&0xfffff)+i,number(b,pos));pos+=4
    _,t,b=header(data,indices[doc]);need(t==1000,'未找到文稿。')
    pages=[]
    for fl,typ,body in records(b):
        if typ!=4080 or fl>>4:continue
        for _,t,rec in records(body):
            if t==1011:
                _,ty,slide=header(data,indices[number(rec,0)])
                need(ty==1006,'讲义页缺失。')
                pages.append(list(text_records(slide)))
            if t in (4000,4008) and pages:
                pages[-1].append(rec.decode('utf-16-le' if t==4000 else 'latin1',errors='replace'))
    for n,vals in enumerate(pages,1):
        yield '幻灯片 %s · 文字'%n,'\n'.join(dict.fromkeys(vals)),n

def entries(file,kind):
    if kind=='ppt':yield from slides(file);return
    if kind=='svg':
        need(file.stat().st_size<=2048**2,'图形过大。')
        raw=file.read_bytes()
        need(b'<!ENTITY' not in raw.upper(),'含外部定义，已跳过。')
        for elem in ET.fromstring(raw).iter():
            key=elem.tag.split('}')[-1]
            if key in ('title','desc','text','foreignObject'):
                values=[e.text for e in elem.iter() if e.tag.split('}')[-1] in ('title','desc','text','tspan','span','p','div','b','strong') and e.text]
                yield 'SVG · 图内标签',' '.join(values),None
        return
    if kind=='zip':
        with zipfile.ZipFile(file) as z:names=[e.filename for e in z.infolist() if not e.is_dir()]
    else:
        exe=Path(os.environ['SystemRoot'])/'System32/tar.exe'
        result=subprocess.run([str(exe),'-tf',str(file)],stdin=subprocess.DEVNULL,capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
        need(not result.returncode,'压缩包目录读取失败，已保留。')
        names=result.stdout.decode('utf8','replace').splitlines()
    need(len(names)<=30000,'目录过大，已保留原件。')
    for n in range(0,len(names),10):
        yield '压缩包目录 · %s–%s'%(n+1,min(n+10,len(names))),'　'.join(names[n:n+10]),None
def extract(x):
    result=[]
    kind=x['pipeline'].split('-')[0]
    catalog=kind in ('zip','7z')
    for loc,val,num in entries(path(x['content_hash']),kind):
        s=re.sub(r'\s+',' ',val.replace('\0','')).strip()
        step=2000 if catalog else 420
        for i in range(0,len(s),step):
            result.append(dict(track='catalog' if catalog else 'text',body=s[i:i+step],loc=loc+' · 段 '+str(i//step+1),page=num))
        need(len(result)<=2500,'内容过多，保留原件。')
    return result
