"""Pi never sees a credential or an executable hook. Tools are executed by this host."""
from core import *
import review,tools_v2,jobs,subprocess,tempfile,personal
def turn(c,u,key,s):
    r=one(c,'SELECT * FROM work_turn WHERE id=%s AND owner_id=%s',key,u)
    need(r,'会话不可用。',403)
    bound=json.loads(r['scope_json'])
    need(bound['scope']==s,'资料范围已变，请开始新对话。',409)
    need(bound['versions']==tools_v2.version_set(available(c,u,s)),'原件或授权已更新，请重新核对。',409)
    out=json.loads(r['result_json'])
    review.check_refs(c,u,out.get('sources',[]))
    return {'id':key,'room':r['room'],'question':r['question'],'result':out}
def history(c,u,s):
    versions=tools_v2.version_set(available(c,u,s))
    results=[]
    for x in rows(c,'SELECT id,scope_json FROM work_turn WHERE owner_id=%s ORDER BY created DESC LIMIT 50',u):
        if json.loads(x['scope_json'])!={'scope':s,'versions':versions}:continue
        try:results.append(turn(c,u,x['id'],s))
        except Problem:continue
        if len(results)==16:break
    return results
def operate(u,s,question,q,previous,target,first,index,literal=False,assignment=None):
    need(jobs.room(660),'可用内存不足，仍可直接查原文。',503)
    found=dict(hits=[],semantic=False)
    verified=[];names=[]
    with tempfile.TemporaryDirectory(dir=DATA/'work') as tmp:
        env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP')}
        env.update(HOME=tmp,USERPROFILE=tmp,PI_CODING_AGENT_DIR=tmp)
        proc=subprocess.Popen(['node','--max-old-space-size=128',str(HERE/'pi.mjs')],cwd=tmp,env=env,
             stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        def send(data):
            proc.stdin.write(dump(data).encode()+b'\n');proc.stdin.flush()
        try:
            send(dict(first=first,intent=question,index=index,retry=bool(assignment and len(assignment['queries'])>1),combine=bool(assignment and assignment.get('combine'))))
            for _ in range(5):
                msg=proc.stdout.readline()
                need(msg,'Pi 暂不可用，仍可在首页直接查找。',503)
                x=json.loads(msg)
                if x.get('done'):
                    found['hits']=verified;found['events']=x['events'];found['names']=names
                    return found
                op=x['op']
                if op=='search':
                    if assignment:
                        step=x['index']
                        need(0<=step<len(assignment['queries']),'没有可用的查询。')
                        first_hit=found['hits'][:1]
                        found=personal.select_evidence(u,s,assignment['queries'][step],assignment['exact'])
                        if step and assignment.get('combine') and first_hit:
                            found['hits']=first_hit+[m for m in found['hits'] if m['eid']!=first_hit[0]['eid']][:1]
                        elif step and found['hits']:assignment['title']=assignment['queries'][step]
                    else:found=review.find(u,s,q,literal=literal,selected=target)
                    candidates=[r for r in found['hits'] if r.get('eid')]
                    send(dict(count=len(candidates)))
                elif op=='read_evidence':
                    candidates=previous if first=='read_evidence' else candidates
                    need(0<=x['index']<len(candidates),'未找到这一条来源。')
                    h=candidates[x['index']]
                    with transaction() as c:r=tools_v2.read(c,u,s,h['eid'],h['stamp'])
                    verified.append(r)
                    send(dict(count=1))
                elif op=='list_documents':
                    with transaction() as c:docs=available(c,u,s)
                    names=[r['title'] for r in docs]
                    send(dict(count=len(names)))
                else:raise Problem('不可用的工具。',403)
            raise Problem('已达本轮工具上限。')
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=5);proc.stdout.close();proc.stdin.close()
def ask(u,d):
    s=d.get('scope') or (docscope(d['anchor']['id']) if d.get('anchor') else {})
    question=text(d['intent'],900)
    with transaction() as c:
        versions=tools_v2.version_set(available(c,u,s))
        if d.get('anchor'):need(str(d['anchor']['id']) in versions,'选区超出当前范围。',403)
        earlier=turn(c,u,d['previous'],s) if d.get('previous') else None
    prev=earlier['result'].get('sources',[]) if earlier else []
    index=re.search(r'第\s*(\d+)\s*(?:条|个|处)',question)
    events=[]
    def finder(u,scope,query,selected=None,literal=False):
        found=operate(u,scope,question,query,[],selected,'search',0,literal)
        events.extend(found['events'])
        return found
    task=personal.assignment(question) if u==5 and not d.get('anchor') else None
    if task:
        if prev and re.search('上述|这些|上面|刚才|上次|刚刚|刚找到',question):
            with transaction() as c:refs=review.check_refs(c,u,prev)
            events=[dict(name='read_evidence',count=len(refs))]
        else:
            found=operate(u,s,question,'',[],None,'search',0,assignment=task)
            events=found['events'];refs=found['hits']
        r=personal.render(task,refs,d.get('local') is True)
    elif not d.get('anchor') and re.match('列出|有哪些资料',question):
        found=operate(u,s,question,'',[],None,'list_documents',0)
        events=found['events']
        r={'engine':'资料清单','answer':'\n'.join(found['names']) or '当前没有资料。','sources':[]}
    elif prev and not d.get('anchor') and (index or re.match('继续|展开|看原文|读原文',question)):
        # An earlier turn may reference a teacher document outside the current note.
        with transaction() as c:review.check_refs(c,u,prev)
        specific={'mode':'selection','ids':list({r['id'] for r in prev})}
        found=operate(u,specific,question,'',prev,None,'read_evidence',int(index[1])-1 if index else 0)
        events=found['events'];h=found['hits'][0]
        r={'engine':'核对上轮引用','answer':h['body'],'sources':[h]}
    else:r=review.prepare(u,d,finder)
    key=uid();room=earlier['room'] if earlier else uid()
    r.update(events=events,turn=key)
    state={k:v for k,v in r.items() if k not in ('request','proposal')}
    with transaction() as c:
        need(versions==tools_v2.version_set(available(c,u,s)),'范围已变动，请重试。',409)
        review.check_refs(c,u,r.get('sources',[]))
        run(c,'INSERT INTO work_turn VALUES(%s,%s,%s,%s,%s,%s,%s)',key,u,room,dump({'scope':s,'versions':versions}),question,dump(state),now())
        audit(c,u,'pi',key,{'context':[z['id'] for z in r.get('sources',[])]})
    if r.get('request'):review.pending[r['request']['id']][2]['turn']=key
    return r
