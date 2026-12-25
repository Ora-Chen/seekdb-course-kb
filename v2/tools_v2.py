"""Scoped capabilities. Selection is frozen by the service, never supplied by a model."""
from core import *
import review
def check_scope(c,u,s):
    docs=available(c,u,s)
    if s['mode'] in ('selection','document'):
        need(len(docs)==len(set(s['ids'])) and docs,'所选资料已变动。',403)
    return docs
def version_set(docs):
    return {str(r['id']):[r['rev'],r['stamp']] for r in docs}
def grant(c,u,d):
    s=d['scope']
    need(s['mode'] in ('document','selection','course'),'先选定资料或进入课程。')
    docs=check_scope(c,u,s)
    need(0<len(docs)<=120,'请选择 1 至 120 份资料。')
    key=uid();secret=secrets.token_urlsafe(40)
    config={'items':version_set(docs),'write':d.get('write') is True}
    run(c,'INSERT INTO connector_grant VALUES(%s,%s,%s,%s,1,%s)',key,u,sha(secret.encode()),dump(config),now()+3600000)
    (DATA/'clients').mkdir(exist_ok=True)
    (DATA/'clients'/key).write_text(secret,'ascii')
    audit(c,u,'grant',key,{'count':len(docs)})
    return {'id':key,'config':{'mcpServers':{'zhiye':{'command':sys.executable,'args':[str(HERE/'mcp_stdio.py'),key]+(['--test'] if TEST else [])}}}}
def revoke(c,u,key):
    run(c,'UPDATE connector_grant SET active=0 WHERE owner_id=%s AND id=%s AND active=1',u,key)
    need(c.rowcount==1,'连接已关闭。',403)
    run(c,"UPDATE edit_proposal SET state='cancelled',instruction='',replacement='',anchor_json='{}' WHERE author_id=%s AND request_id LIKE %s AND state='pending'",u,'mcp.'+key+'.%')
    (DATA/'clients'/key).unlink(missing_ok=True)
    audit(c,u,'revoke',key)
def resolve(c,token):
    g=one(c,'SELECT * FROM connector_grant WHERE secret_hash=%s AND active=1 AND expires>%s',sha(token.encode()),now())
    need(g,'连接已过期或撤销。',403)
    meta=json.loads(g['scope_json']);u=g['owner_id']
    s=dict(mode='selection',ids=[int(i) for i in meta['items']])
    need(version_set(check_scope(c,u,s))==meta['items'],'来源版本或选课已变化，请重新连接。',403)
    return u,g['id'],s,meta['write']
def read(c,u,s,eid,stamp):
    r=review.ref(c,u,int(eid),stamp)
    need(r['id'] in {m['id'] for m in check_scope(c,u,s)},'不在选择范围。',403)
    return r
def inspect(c,u,s,d):
    need(d['id'] in s['ids'],'不在选择范围。',403)
    m=get(c,u,d['id'],d['rev'],d['stamp'])
    if m['kind'] in ('note','text'):
        value=raw(m).decode('utf-8-sig')
        need(0<=d['start']<d['end']<=len(value) and d['end']-d['start']<=3000,'选区无效。')
        return {'quote':value[d['start']:d['end']]}
    need(0<=d['start']<d['end'],'时间或页码无效。')
    return rows(c,"""SELECT id eid,locator,content,t0,t1,page_no FROM evidence WHERE material_id=%s AND version_no=%s
             AND ((t0<%s AND t1>%s) OR (page_no>=%s AND page_no<%s)) LIMIT 24""",
             m['id'],m['rev'],d['end']/1000,d['start']/1000,d['start'],d['end'])
def call(token,op,a):
    with transaction() as c:
        u,key,s,write=resolve(c,token)
        if op=='list_documents':return check_scope(c,u,s)
        if op=='read_evidence':return read(c,u,s,a['eid'],a['stamp'])
        if op=='inspect_region':return inspect(c,u,s,a)
        if op=='task_status':
            need(a['id'] in s['ids'],'不在选择范围。',403)
            return rows(c,"SELECT track,state,detail FROM index_work WHERE material_id=%s AND version_no=(SELECT current_version FROM material WHERE id=%s)",a['id'],a['id'])
        if op!='search':
            need(write,'连接仅可读取。',403)
            prefix='mcp.'+key+'.'
            if op=='cancel':
                run(c,"UPDATE edit_proposal SET state='cancelled',replacement='',instruction='',anchor_json='{}' WHERE id=%s AND author_id=%s AND request_id LIKE %s AND state='pending'",a['proposal'],u,prefix+'%')
                need(c.rowcount==1,'不能撤回此提案。',403)
                return {'withdrawn':True}
            request_id=prefix+text(a['request_id'],34)
            if op=='collect':
                return put(c,u,dict(filename='收件.md',title=a['title'],request_id=request_id),ingest(io.BytesIO(text(a['body'],50000).encode())))
            need(op=='propose_edit','工具不可用。',403)
            need(a['anchor']['id'] in s['ids'],'目标不在选择范围。',403)
            refs=[read(c,u,s,r['eid'],r['stamp']) for r in a['refs']]
            p=review.propose(c,u,dict(anchor=a['anchor'],intent='来自已授权的 MCP 连接',request_id=request_id),refs,a['replacement'])
            return {'proposal':p,'review':'需在网页逐项确认'}
    result=review.find(u,s,a['query'],a.get('track',''))
    with transaction() as c:resolve(c,token)
    return result
