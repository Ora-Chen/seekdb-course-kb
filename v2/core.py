"""One local V2 instance. All document paths are content addressed under this instance."""
import os,sys,time,secrets,hashlib,json,re,io,shutil
from pathlib import Path
from contextlib import contextmanager
import pymysql
from werkzeug.security import generate_password_hash
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'studio'))
from dotenv import dotenv_values
TEST=os.environ.get('V2_TEST')=='1'
_config={} if TEST else dotenv_values(ROOT/'.env',encoding='utf-8-sig',interpolate=False)
def setting(name,default=''):
    return os.environ.get(name,_config.get(name) or default)
DATA=ROOT/('.preview-test' if TEST else '.preview')
PORT=17891 if TEST else 17890
BASE='http://127.0.0.1:'+str(PORT)
OFFLINE=setting('V2_NO_MODELS','1')!='0'
BGE='bge-small-zh-v1.5/75c43b0/int8/cls254'
HANDOUT=ROOT/'docs/演示资料/关系规范化与函数依赖.pdf'
PDF_SHA='6f8d43fa6bba23e35a3d3b59f8bcc95e96418d3a434001e8f76e0ad4120059d2'
SENTENCE='满足第三范式一定满足 BCNF。'
SAMPLE='关系模式复习\n\n'+SENTENCE+'\n\n下一步，练习找候选键。'
def now():return int(time.time()*1000)
def uid():return secrets.token_hex(16)
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(v):return json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':'))
class Problem(Exception):
    def __init__(self,msg,status=400):
        self.status=status
        super().__init__(msg)
def need(ok,msg='输入有误',status=400):
    if not ok:raise Problem(msg,status)
def text(v,n):
    need(isinstance(v,str) and 0<len(v.strip())<=n and '\x00' not in v,'请输入 1 至 %d 个字符。'%n)
    return v.strip()
def run(c,sql,*args):
    c.execute(sql,args or None)
    return c.lastrowid
def rows(c,sql,*args):
    run(c,sql,*args)
    return list(c.fetchall())
def one(c,sql,*args):
    run(c,sql,*args)
    return c.fetchone()
def audit(c,u,act,subject,info=None):
    run(c,'INSERT INTO activity(user_id,action,subject,detail,created) VALUES(%s,%s,%s,%s,%s)',u,act,str(subject),dump(info or {}),now())
@contextmanager
def transaction():
    with pymysql.connect(**DB.connection_options(),database='test',charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,autocommit=False) as cn:
        with cn.cursor() as c:
            try:yield c;cn.commit()
            except BaseException:cn.rollback();raise
def initialize(engine):
    global DB
    DB=engine
    for f in ['objects','work']: (DATA/f).mkdir(parents=True,exist_ok=True)
    with transaction() as c:
        for stmt in (HERE/'schema.sql').read_text('utf8').split(';'):
            if stmt.strip():run(c,stmt)
        if not one(c,'SELECT id FROM course_user LIMIT 1'):
            demo=setting('ZHIYE_DEMO_PASSWORD')
            need(12<=len(demo)<=100,'请先设置 12 至 100 位的 ZHIYE_DEMO_PASSWORD，再初始化演示库。')
            for i,name,nick,role in [(1,'teacher-a','教师甲','teacher'),(2,'student-a','学生甲','student'),(3,'student-b','学生乙','student'),(4,'teacher-b','教师乙','teacher'),(5,'personal-space','我的空间','personal')]:
                password=secrets.token_urlsafe(36) if i==5 else demo
                run(c,'INSERT INTO course_user VALUES(%s,%s,%s,%s,%s,%s)',i,name,generate_password_hash(password,method='pbkdf2:sha256:600000'),nick,role,'')
            run(c,"INSERT INTO course(code,title,teacher_id,capacity,description) VALUES('CS301','数据库系统',1,36,'关系设计、函数依赖与规范化')")
def user(c,u):
    r=one(c,'SELECT id,login_name,display_name,user_role,bio FROM course_user WHERE id=%s',u)
    need(r,'请先登录。',401)
    return r
def catalog(c,u):
    return rows(c,"""SELECT k.*,t.display_name teacher,
        (SELECT COUNT(*) FROM enrollment e WHERE e.course_id=k.id AND e.active=1) taken,
        (SELECT COUNT(*) FROM material m WHERE m.course_id=k.id AND m.deleted=0 AND m.visibility='course' AND m.owner_id=k.teacher_id) files,
        IFNULL(mine.active,0) joined FROM course k JOIN course_user t ON t.id=k.teacher_id
        LEFT JOIN enrollment mine ON mine.course_id=k.id AND mine.student_id=%s WHERE k.active=1 ORDER BY k.id""",u)
def course(c,u,op,d):
    role=user(c,u)['user_role']
    if op=='open':
        need(role=='teacher','需要教师身份。',403)
        code=text(d['code'],24)
        return run(c,'INSERT INTO course(code,title,teacher_id,capacity,description) VALUES(%s,%s,%s,%s,%s)',code,text(d['title'],100),u,int(d['capacity']),d.get('description','')[:400])
    k=int(d['course'])
    row=one(c,'SELECT * FROM course WHERE id=%s AND active=1 FOR UPDATE',k)
    need(row,'课程已关闭。',404)
    members=rows(c,'SELECT student_id FROM enrollment WHERE course_id=%s AND active=1 FOR UPDATE',k)
    if op in ('join','leave'):
        need(role=='student','仅学生可选课。',403)
        old=one(c,'SELECT active FROM enrollment WHERE course_id=%s AND student_id=%s FOR UPDATE',k,u)
        join=op=='join'
        need(bool(old and old['active'])!=join,'已选这门课。' if join else '未选这门课。',409)
        need(not join or len(members)<row['capacity'],'课程已满。',409)
        if old:run(c,'UPDATE enrollment SET active=%s,generation=generation+1 WHERE course_id=%s AND student_id=%s',int(join),k,u)
        else:run(c,'INSERT INTO enrollment VALUES(%s,%s,1,1)',k,u)
    else:
        need(row['teacher_id']==u,'只能管理自己的课程。',403)
        if op=='roster':
            return rows(c,'SELECT u.display_name,u.login_name FROM course_user u JOIN enrollment e ON e.student_id=u.id WHERE e.course_id=%s AND e.active=1',k)
        if op=='close':
            need(not members,'还有学生在读，无法关闭。',409)
            run(c,'UPDATE course SET active=0 WHERE id=%s',k)
        else:
            capacity=int(d['capacity'])
            need(len(members)<=capacity<=999 and capacity>=1,'容量不能小于选课人数。',409)
            run(c,'UPDATE course SET capacity=%s,title=%s,description=%s WHERE id=%s',capacity,text(d.get('title',row['title']),100),d.get('description',row['description'])[:400],k)
    audit(c,u,op,k)
    return k

# Each query embeds the intersection before any ranking, including snippet and file requests.
FROM=""" FROM material m JOIN material_revision r ON m.id=r.material_id AND m.current_version=r.version_no
 LEFT JOIN course k ON k.id=m.course_id
 LEFT JOIN enrollment a ON a.course_id=m.course_id AND a.student_id=%s """
FIELDS="""m.id,m.title,m.owner_id,m.course_id,m.current_version rev,m.visibility,m.kind,m.updated,
 k.title course_name,r.filename,r.size_bytes,r.note,
 CASE WHEN m.visibility='personal' OR k.teacher_id=m.owner_id AND a.student_id IS NULL THEN 0 ELSE a.generation END stamp"""
def allowed(u,scope):
    need(isinstance(scope,dict) and scope.get('mode') in ('home','course','document','selection','lecture'),'请明确选择资料范围。')
    sql="""m.deleted=0 AND ((m.visibility='personal' AND m.owner_id=%s) OR
         (m.visibility='course' AND k.active=1 AND m.owner_id=k.teacher_id AND (k.teacher_id=%s OR a.active=1)))"""
    args=[u,u,u]
    mode=scope['mode']
    if mode in ('course','lecture'):
        sql+=' AND m.course_id=%s AND k.active=1 AND (k.teacher_id=%s OR a.active=1)'
        args+=[int(scope['course']),u]
        if mode=='lecture':sql+=" AND m.visibility='course'"
    if mode in ('document','selection') or 'ids' in scope:
        ids=scope.get('ids')
        need(isinstance(ids,list) and len(ids)<=120 and all(type(x)==int and x>0 for x in ids),'资料选择无效。')
        if mode=='document':need(len(ids)==1,'请选择单份资料。')
        if not ids:sql+=' AND 1=0'
        else:sql+=' AND m.id IN ('+','.join(['%s']*len(ids))+')';args+=ids
    return sql,args
def docscope(i):return {'mode':'document','ids':[int(i)]}
def available(c,u,scope):
    where,args=allowed(u,scope)
    return rows(c,'SELECT '+FIELDS+""", (SELECT COUNT(*) FROM evidence e WHERE e.material_id=m.id AND e.version_no=m.current_version) chunks,
          (SELECT GROUP_CONCAT(CONCAT(w.track,'=',w.state)) FROM index_work w WHERE w.material_id=m.id AND w.version_no=m.current_version) tracks"""+FROM+' WHERE '+where+' ORDER BY m.updated DESC,m.id DESC',*args)
def get(c,u,i,rev=None,stamp=None):
    where,args=allowed(u,docscope(i))
    row=one(c,'SELECT '+FIELDS+',r.content_hash'+FROM+' WHERE '+where,*args)
    need(row,'资料不可访问。',403)
    if rev is not None:need(row['rev']==int(rev),'资料已换版，请重新核对。',409)
    if stamp is not None:need(int(stamp)==row['stamp'],'授权已更换，请重新打开。',403)
    return row
def path(h):return DATA/'objects'/h
def raw(row):
    b=path(row['content_hash']).read_bytes()
    need(sha(b)==row['content_hash'],'原件校验失败。',409)
    return b
def ingest(stream):
    tmp=DATA/'work'/uid()
    size=0;digest=hashlib.sha256()
    try:
        with tmp.open('xb') as f:
            while block:=stream.read(512*1024):
                size+=len(block)
                need(size<=1024**3,'单个文件上限 1 GiB。',413)
                need(shutil.disk_usage(DATA).free>256*1024**2+len(block),'空间不足，未登记原件。',507)
                digest.update(block);f.write(block)
            f.flush();os.fsync(f.fileno())
        h=digest.hexdigest()
        if not path(h).exists():tmp.replace(path(h))
        else:
            with path(h).open('rb') as src:need(hashlib.file_digest(src,'sha256').hexdigest()==h,'原件校验失败。',409)
        return h,size
    finally:tmp.unlink(missing_ok=True)
def classify(filename,h,size):
    ext=Path(filename).suffix.lower()
    if not size:return 'empty','文件为空，已保留。'
    with path(h).open('rb') as s:head=s.read(32)
    if head.startswith(b'%PDF-'):return 'pdf',''
    if ext in ('.txt','.md','.csv','.log','.sql','.canvas') and size<=2**21:
        try:
            val=path(h).read_text('utf-8-sig')
            if '\0' not in val:return ('note' if ext in ('.txt','.md') else 'text'),''
        except UnicodeError:pass
    if head.startswith(b'PK') and ext in ('.pptx','.docx','.xlsx'):return ext[1:],''
    if head.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')):return 'image',''
    if head[4:8]==b'ftyp' or head.startswith(b'\x1aE\xdf\xa3'):return 'video',''
    if head.startswith((b'ID3',b'fLaC',b'OggS',b'RIFF',b'\xff\xfb',b'\xff\xf3')):return 'audio',''
    return 'file','仅保存原件，可按文件名查找。'


def parts(value):
    offset=0;line=1
    for para in re.finditer(r'\S[^\n]*',value):
        line+=value.count('\n',offset,para.start());offset=para.end()
        for j in range(0,len(para[0]),460):
            yield dict(track='text',loc='第 %d 行'%line,body=para[0][j:j+460])
def evidence(c,i,v,fragments):
    args=[(i,v,seq,x['track'],x['loc'],x.get('page'),x.get('t0'),x.get('t1'),x['body']) for seq,x in enumerate(fragments,1)]
    if args:c.executemany('INSERT INTO evidence(material_id,version_no,seq_no,track,locator,page_no,t0,t1,content) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)',args)
def queue(c,i,v,track,pipeline):
    run(c,"INSERT INTO index_work(material_id,version_no,track,pipeline,state) VALUES(%s,%s,%s,%s,'queued')",i,v,track,pipeline)
def register(c,u,i,v,name,kind,h,size,note):
    run(c,'INSERT INTO material_revision VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',i,v,name,h,size,now(),u,note)
    if kind in ('text','note'):
        body=path(h).read_bytes().decode('utf-8-sig')
        evidence(c,i,v,parts(body))
        if body.strip():queue(c,i,v,'text',BGE)
    elif kind in ('pdf','pptx','docx','xlsx'):queue(c,i,v,'parse','page-v1')
    elif kind in ('image','video','audio'):queue(c,i,v,'media','media-v1')
def put(c,u,d,asset):
    name=text(d['filename'],600)
    h,size=asset
    kind,note=classify(name,h,size)
    title=text(d.get('title') or Path(name).stem,200)
    k=int(d['course']) if d.get('course') else None
    vis=d.get('visibility','personal')
    need(vis in ('personal','course') and (k or vis=='personal'),'请选择有效的课程。')
    if k:
        course_row=one(c,'SELECT * FROM course WHERE id=%s AND active=1 FOR UPDATE',k)
        need(course_row and (course_row['teacher_id']==u or vis=='personal' and one(c,'SELECT 1 FROM enrollment WHERE active=1 AND course_id=%s AND student_id=%s',k,u)),'需要本课权限。',403)
    if vis=='course':
        need(kind not in ('empty','file') and size<=96*1024**2,'该格式或大小不可用于课程发布。')
    if d.get('id'):
        i=int(d['id'])
        one(c,'SELECT id FROM material WHERE id=%s FOR UPDATE',i)
        old=get(c,u,i,d['rev'])
        need(old['owner_id']==u and old['course_id']==k and old['visibility']==vis,'无权替换这份资料。',403)
        v=old['rev']+1
        run(c,'UPDATE material SET current_version=%s,title=%s,kind=%s,updated=%s WHERE id=%s AND current_version=%s AND deleted=0',v,title,kind,now(),i,v-1)
        need(c.rowcount==1,'版本冲突。',409)
        run(c,"UPDATE index_work SET state='obsolete' WHERE material_id=%s AND state IN ('queued','running','failed')",i)
    else:
        key=text(d['request_id'],80)
        old=one(c,'SELECT id FROM material WHERE owner_id=%s AND created_key=%s',u,key)
        if old:
            prev=get(c,u,old['id'])
            need(prev['content_hash']==h and prev['title']==title and prev['course_id']==k and prev['visibility']==vis,'请求编号已被占用。',409)
            return {'id':old['id'],'rev':prev['rev'],'duplicate':True}
        i=run(c,'INSERT INTO material(owner_id,course_id,title,visibility,kind,current_version,created_key,updated) VALUES(%s,%s,%s,%s,%s,1,%s,%s)',u,k,title,vis,kind,key,now())
        v=1
    register(c,u,i,v,name,kind,h,size,note)
    audit(c,u,'save',i,{'version':v})
    return {'id':i,'rev':v,'kind':kind,'note':note}
def remove(c,u,d):
    doc=get(c,u,d['id'],d['rev'])
    need(doc['owner_id']==u,'只能撤下自己的资料。',403)
    run(c,'UPDATE material SET deleted=1 WHERE id=%s AND current_version=%s AND deleted=0',doc['id'],doc['rev'])
    need(c.rowcount==1,'资料已变化。',409)
    run(c,"UPDATE index_work SET state='obsolete' WHERE material_id=%s",doc['id'])
    audit(c,u,'remove',doc['id'])
def source(c,u,d):
    i,v=d['id'],d['rev']
    row=get(c,u,i,v,d['stamp'])
    row['chunks']=rows(c,'SELECT id,seq_no seq,track,locator loc,page_no page,t0,t1,content body FROM evidence WHERE material_id=%s AND version_no=%s ORDER BY id',i,v)
    row['jobs']=rows(c,'SELECT id,state,detail,track FROM index_work WHERE material_id=%s AND version_no=%s',i,v)
    if row['kind'] in ('note','text'):row['body']=raw(row).decode('utf-8-sig')
    return row
def seed():
    with transaction() as c:
        if one(c,"SELECT id FROM activity WHERE action='seed'"):return
        with HANDOUT.open('rb') as f:asset=ingest(f)
        need(asset[0]==PDF_SHA,'演示讲义校验失败。')
        put(c,1,dict(course=1,filename=HANDOUT.name,visibility='course',request_id='demo-book'),asset)
        for i in (2,3):
            course(c,i,'join',dict(course=1))
            body=SAMPLE if i==2 else '同学独有的松鼠暗号\n\n满足第三范式一定满足 BCNF。'
            put(c,i,dict(title='关系模式复习',course=1,filename='复习.md',request_id='demo-note'),ingest(io.BytesIO(body.encode())))
        audit(c,1,'seed',1)
