"""Read-only external sources. A path can only be registered from a local command."""
from core import *
from contextlib import closing
import pylibseekdb,collections

REGISTRY=DATA/'directories.json'
def config():
    return json.loads(REGISTRY.read_text('utf8')) if REGISTRY.exists() else {}
def save(file,data):
    temp=file.with_suffix('.tmp')
    temp.write_text(dump(data),'utf8')
    temp.replace(file)
def directory(root):
    root=root.absolute()
    need(not str(root).startswith('\\\\') and all(not x.is_symlink() and not x.is_junction() for x in [root,*root.parents]),'仅可连接本机普通目录。')
    real=root.resolve(strict=True)
    need(real.is_dir() and not (real.is_relative_to(DATA) or DATA.is_relative_to(real)),'目录不可用或包含资料库自身。')
    return real
def provider(root):return 'dir-'+sha(str(root).casefold().encode())[:20]
def signature(f):
    st=f.stat()
    return [st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_ino]
def inventory(root):
    def failed(e):raise e
    entries={}
    for folder,dirs,names in root.walk(on_error=failed):
        dirs[:]=[n for n in dirs if not (folder/n).is_symlink() and not (folder/n).is_junction()]
        for n in names:
            f=folder/n;rel=f.relative_to(root).as_posix()
            if not f.is_symlink() and f.is_file() and f.resolve().is_relative_to(root):
                entries[sha(rel.casefold().encode())]=(f,rel,signature(f))
    return entries

def scan(root,cache,force=False):
    root=directory(root);p=provider(root)
    files=inventory(root)
    with transaction() as c:
        prev={x['source_key']:x for x in rows(c,"""SELECT b.*,m.deleted,m.current_version rev,m.title,r.content_hash
         FROM source_binding b JOIN material m ON m.id=b.material_id
         JOIN material_revision r ON r.material_id=m.id AND r.version_no=m.current_version
         WHERE b.owner_id=5 AND m.owner_id=5 AND b.provider=%s""",p)}
    missing=set(prev)-set(files)
    lost=collections.defaultdict(list)
    for k in missing:
        b=prev[k]
        if not b['deleted'] and b['status']!='unbound' and b['content_hash']==b['synced_hash']:
            lost[b['synced_hash']].append(k)
    report=[];counts=collections.Counter();latest={}
    for k,(f,rel,sig) in files.items():
        rec={'path':rel};report.append(rec)
        binding=prev.get(k)
        if binding and (binding['deleted'] or binding['status']=='unbound'):
            counts['skipped']+=1;rec['state']='已撤下或解绑';continue
        try:
            if binding and not force and cache.get(k)==sig:h=binding['synced_hash']
            else:
                need(sig[0]<=1024**3,'文件超限。')
                with f.open('rb') as stream:h=hashlib.file_digest(stream,'sha256').hexdigest()
                need(signature(f)==sig,'文件在读取时变化，稍后再试。')
                counts['hashed']+=1
            previous=k
            if not binding and len(lost[h])==1:
                source=lost[h][0]
                if source in missing and Path(prev[source]['relative_path']).suffix.lower()==f.suffix.lower():
                    binding=prev[source];previous=source
            name=root.name+'/'+rel
            if binding and binding['synced_hash']==h:
                ident=binding['material_id'];rev=binding['rev']
                moved=binding['relative_path']!=rel
                if moved or binding['status']!='active':
                    need(len(name)<=600,'文件名过长。')
                    with transaction() as c:
                        run(c,"UPDATE source_binding SET source_key=%s,relative_path=%s,status='active',last_sync=%s WHERE owner_id=5 AND provider=%s AND source_key=%s",k,rel,now(),p,previous)
                        if moved:
                            run(c,'UPDATE material_revision SET filename=%s WHERE material_id=%s AND version_no=%s',name,ident,rev)
                            if binding['title']==Path(binding['relative_path']).stem[:190]:
                                run(c,'UPDATE material SET title=%s WHERE id=%s AND owner_id=5',f.stem[:190],ident)
                            audit(c,5,'dir_move',ident)
                    missing.discard(previous)
                rec.update(state='unchanged',id=ident,rev=rev,hash=h)
                counts['moved' if moved else 'unchanged']+=1
            else:
                if binding:need(binding['content_hash']==binding['synced_hash'],'资料库与源文件都已修改，请手动核对。',409)
                with f.open('rb') as stream:asset=ingest(stream)
                need(asset[0]==h and signature(f)==sig,'文件读取时有变化。')
                with transaction() as c:
                    d=dict(filename=name,title=f.stem[:190],request_id=uid())
                    if binding:d.update(id=binding['material_id'],rev=binding['rev'])
                    result=put(c,5,d,asset)
                    if binding:
                        run(c,"UPDATE source_binding SET synced_hash=%s,last_sync=%s,status='active' WHERE provider=%s AND owner_id=5 AND source_key=%s",h,now(),p,k)
                    else:
                        run(c,"INSERT INTO source_binding VALUES(5,%s,%s,%s,%s,%s,'active',%s)",p,k,rel,result['id'],h,now())
                    if result['kind']=='file':
                        import supplement
                        m=get(c,5,result['id'])
                        if supplement.reason(m)[1]:supplement.enqueue(c,5,dict(files=[result]))
                rec.update(state='saved',id=result['id'],rev=result['rev'],hash=h)
                counts['saved']+=1
            latest[k]=sig
        except Exception as e:
            rec.update(state='failed',reason=str(e) if isinstance(e,Problem) else type(e).__name__)
            counts['failed']+=1
    if missing:
        need(root.is_dir(),'目录已离线。')
        with transaction() as c:
            for k in missing:
                if prev[k]['status']=='active':run(c,"UPDATE source_binding SET status='missing' WHERE owner_id=5 AND provider=%s AND source_key=%s",p,k)
                if prev[k]['status']!='unbound':counts['missing']+=1
    counts['discovered']=len(files)
    issues=[r for r in report if r['state']=='failed']
    save(DATA/(p+'.json'),report)
    cache.clear();cache.update(latest)
    return counts,issues
def sync(root):
    counts,_=scan(root,{},True)
    print('sync',dict(counts),flush=True)
    return counts

def watch(root):
    root=directory(root);p=provider(root);items=config()
    need(all(k==p or not (root.is_relative_to(v['root']) or Path(v['root']).is_relative_to(root)) for k,v in items.items()),'已关联重叠目录。')
    with transaction() as c:
        run(c,"UPDATE source_binding SET status='missing' WHERE owner_id=5 AND provider=%s AND status='unbound'",p)
    item=items[p]=dict(root=str(root),paused=False,cache={},last=0)
    save(REGISTRY,items)
    return controls(5,dict(action='scan',id=p))
def controls(u,d):
    need(u==5,'仅私人空间可管理来源。',403)
    action=d.get('action','list')
    need(action in ('list','poll','scan','pause','resume','detach') and not set(d)-{'action','id'},'请选择已经授权的来源。')
    items=config();changed=False;p=d.get('id')
    if action not in ('list','poll'):
        need(p in items,'目录已解绑。',409)
        if action=='detach':
            with transaction() as c:
                run(c,"UPDATE source_binding SET status='unbound' WHERE owner_id=5 AND provider=%s",p)
                audit(c,u,'dir_detach',p)
            del items[p];save(REGISTRY,items)
        elif action in ('pause','resume'):
            items[p]['paused']=action=='pause';save(REGISTRY,items)
        else:need(not items[p]['paused'],'请先恢复同步。')
    for key,item in items.items():
        if item['paused'] or not ((action=='poll' and now()-item['last']>=60000) or (action in ('scan','resume') and p==key)):continue
        try:
            root=directory(Path(item['root']))
            need(provider(root)==key,'来源路径已变化。')
            counts,issues=scan(root,item['cache'],action=='scan')
            item.update(counts=counts,issues=issues[:24],offline=False)
            if counts['saved'] or counts['moved']:changed=True
        except (OSError,Problem):item.update(offline=True)
        item['last']=now()
        save(REGISTRY,items)
    result=[]
    with transaction() as c:
        for key,item in items.items():
            missing=rows(c,"SELECT relative_path FROM source_binding WHERE owner_id=5 AND provider=%s AND status='missing' ORDER BY relative_path LIMIT 24",key)
            result.append(dict(id=key,name=Path(item['root']).name,last=item['last'],paused=item['paused'],
                offline=item.get('offline',False),counts=item.get('counts',{}),issues=item.get('issues',[]),missing=[x['relative_path'] for x in missing]))
    return dict(items=result,changed=changed)
def stats():
    with transaction() as c:
        print('current files',rows(c,"SELECT kind,COUNT(*) n FROM material WHERE owner_id=5 AND deleted=0 GROUP BY kind"))
        print('progress',rows(c,"""SELECT w.track,w.state,COUNT(*) n FROM index_work w JOIN material m
          ON m.id=w.material_id AND m.current_version=w.version_no WHERE m.deleted=0 AND m.owner_id=5 GROUP BY w.track,w.state"""))
        print('coverage',one(c,"""SELECT COUNT(DISTINCT e.material_id) parsed,COUNT(*) fragments,COUNT(DISTINCT IF(b.evidence_id IS NOT NULL,e.material_id,NULL)) vector_docs,
          COUNT(b.evidence_id) vectors FROM evidence e JOIN material m ON m.id=e.material_id AND e.version_no=m.current_version
          LEFT JOIN bge_zh b ON b.evidence_id=e.id WHERE m.owner_id=5 AND m.deleted=0"""))
        print('course visible personal',one(c,"SELECT COUNT(*) n FROM material WHERE owner_id=5 AND visibility='course'")['n'])
if __name__=='__main__':
    DATA.mkdir(exist_ok=True)
    with closing(pylibseekdb.open(str(DATA/'db'))) as db:
        initialize(db);seed()
        if '--watch' in sys.argv:
            for arg in sys.argv[2:]:
                result=watch(Path(arg))
                print('linked',len(result['items']),[x['counts'] for x in result['items']])
        else:
            for arg in sys.argv[1:]:sync(Path(arg))
        stats()
