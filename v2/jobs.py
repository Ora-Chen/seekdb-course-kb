"""One leased job per service. Model lifetime is limited to a single subprocess."""
from core import *
import psutil,subprocess
active=None
def cmd():return [sys.executable,str(HERE/'worker.py')]
def room(mb=1000):return psutil.virtual_memory().available>=mb*1048576
def budget(value):
    if value['track']=='visual-query':
        from common import lean_lookup
        if lean_lookup():return 1090
    if value['track'].startswith('visual'):return 1470
    if value['track']=='query' and len(value['texts'])==1 and len(value['texts'][0])<=128:return 890
    return 1000
def worker(value):
    need(not OFFLINE and room(budget(value)),'模型或内存暂不可用，已保留原文查找。',503)
    try:proc=subprocess.run(cmd(),input=dump(value).encode(),capture_output=True,timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired:raise Problem('处理时间过长，稍后可重试。',503)
    need(proc.returncode==0,'未能读取本机模型。',503)
    res=json.loads(proc.stdout)
    need('error' not in res,res.get('error','处理失败。'),503)
    return res['result']
def claim(c,documents=False):
    tracks=['parse','extra']
    if not OFFLINE and room():tracks+=['text']
    if not documents:
        tracks.append('media')
        if not OFFLINE and room(1100):tracks+=['sound']
        if not OFFLINE and room(1470):tracks+=['visual','ocr']
        if not OFFLINE and room(1720):tracks+=['speech']
    sql="""SELECT w.*,m.kind,r.content_hash FROM index_work w JOIN material m ON m.id=w.material_id
        AND m.current_version=w.version_no AND m.deleted=0 JOIN material_revision r ON r.material_id=m.id AND r.version_no=w.version_no
        WHERE (w.state='queued' OR (w.state='running' AND w.lease_until<%s)) AND w.track IN ("""+','.join(['%s']*len(tracks))+""")
        ORDER BY (w.track IN ('parse','extra')) DESC,w.id LIMIT 1 FOR UPDATE"""
    x=one(c,sql,now(),*tracks)
    if not x:return
    x['lease_id']=uid();x['lease_until']=now()+180000;x['attempts']+=1
    run(c,"UPDATE index_work SET state='running',lease_id=%s,lease_until=%s,attempts=attempts+1 WHERE id=%s",x['lease_id'],x['lease_until'],x['id'])
    if x['track']=='text':
        batch=rows(c,"""SELECT e.id,e.content FROM evidence e LEFT JOIN bge_zh b ON b.evidence_id=e.id
            WHERE e.material_id=%s AND e.version_no=%s AND b.evidence_id IS NULL AND e.track IN ('text','page','speech','ocr','sound')
            ORDER BY e.id LIMIT 96""",x['material_id'],x['version_no'])
        x['texts']=[y['content'] for y in batch];x['keys']=[y['id'] for y in batch]
    return x
def publish(c,x,res):
    i=x['material_id'];v=x['version_no']
    doc=one(c,'SELECT current_version,deleted FROM material WHERE id=%s FOR UPDATE',i)
    lease=one(c,"SELECT * FROM index_work WHERE id=%s AND state='running' FOR UPDATE",x['id'])
    if doc['deleted'] or doc['current_version']!=v or not lease or lease['lease_id']!=x['lease_id'] or lease['lease_until']<now():return False
    state='ready';detail=res.get('error','')
    if detail:state='failed'
    elif x['track'] in ('parse','extra'):
        evidence(c,i,v,res['result'])
        if not res['result']:state='partial';detail='没有可提取的文字。'
        elif res['result'][0]['track']=='catalog':detail='索引了目录条目，未打开包内文件。'
        else:queue(c,i,v,'text',BGE)
    elif x['track']=='text':
        need(len(res['result'])==len(x['keys']),'向量批次不完整。')
        if x['keys']:c.executemany('INSERT INTO bge_zh VALUES(%s,%s,%s)',[(k,BGE,dump(vv)) for k,vv in zip(x['keys'],res['result'])])
        if len(x['keys'])==96:state='queued'
    else:
        import media
        detail=media.store(c,x,res['result'])
    run(c,'UPDATE index_work SET state=%s,detail=%s,lease_id=NULL,lease_until=NULL WHERE id=%s',state,detail[:190],x['id'])
    return True
def tick():
    global active
    if active:
        proc,x,f=active
        if proc.poll() is None:
            if not room(680) or now()>x['lease_until']-1500:proc.terminate()
            return True
        try:
            f.seek(0)
            data=json.load(f) if proc.returncode==0 else {'error':'处理暂停，原件仍在。请重试。'}
            with transaction() as c:publish(c,x,data)
        finally:f.close();active=None
    if not room(700):return False
    with transaction() as c:x=claim(c)
    if not x:return False
    import tempfile
    f=tempfile.TemporaryFile(dir=DATA/'work')
    proc=subprocess.Popen(cmd(),stdin=subprocess.PIPE,stdout=f,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    active=proc,x,f
    proc.stdin.write(dump(x).encode());proc.stdin.close()
    return True
def stop():
    if active:
        p,x,f=active
        if p.poll() is None:p.terminate();p.wait()
        f.close()
        with transaction() as c:run(c,"UPDATE index_work SET state='queued' WHERE id=%s AND lease_id=%s",x['id'],x['lease_id'])
