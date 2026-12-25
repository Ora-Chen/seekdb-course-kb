"""Loopback workspace and direct business API. Model tools are deliberately outside /api."""
from core import *
import jobs,review,tools_v2,assistant,annotations,logging,traceback,urllib.request,webbrowser
from contextlib import closing
from flask import Flask,session,request,send_file,jsonify
from werkzeug.security import check_password_hash
from werkzeug.serving import make_server
from werkzeug.exceptions import HTTPException
import pylibseekdb
app=Flask(__name__,static_folder='ui',static_url_path='/ui')
app.config.update(SECRET_KEY=secrets.token_hex(32),MAX_CONTENT_LENGTH=1024**3+65536,
    SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Strict',SESSION_COOKIE_NAME='zhiye_v2_'+str(PORT))
@app.before_request
def before():
    need(request.host==BASE[7:],'仅本机访问。',403)
    if request.method=='POST':
        need(request.headers.get('Origin',BASE)==BASE and request.headers.get('X-Zhiye')=='2','请从工作台提交。',403)
@app.after_request
def headers(r):
    r.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY',
      'Content-Security-Policy':"default-src 'self'; img-src 'self' blob:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"})
    return r
@app.errorhandler(Exception)
def err(e):
    if isinstance(e,Problem):return jsonify(error=str(e)),e.status
    if isinstance(e,pymysql.MySQLError) and e.args[0]==1062:return jsonify(error='名称或请求重复。'),409
    if isinstance(e,HTTPException):return jsonify(error='请求未完成。'),e.code
    if isinstance(e,(ValueError,TypeError,KeyError)):return jsonify(error='请检查必填项和输入格式。'),400
    print('request failed',type(e).__name__,getattr(e,'errno',''),flush=True)
    if TEST:traceback.print_exc()
    return jsonify(error='操作未完成，已回滚。'),500
def current():
    need(session.get('uid'),'请重新登录。',401)
    return session['uid']
@app.get('/')
def home():return send_file(HERE/'ui/index.html')
@app.get('/icons')
def icons():return send_file(ROOT/'studio/ui/icons.json')
@app.get('/health')
def health():return jsonify(service='zhiye-v2',offline=OFFLINE,test=TEST)
@app.get('/file/<int:i>/<int:v>/<int:stamp>')
def download(i,v,stamp):
    with transaction() as c:r=get(c,current(),i,v,stamp)
    name=Path(r['filename']).name
    return send_file(path(r['content_hash']),download_name=name,conditional=True,
        as_attachment=r['kind'] not in ('pdf','image','video','audio') or 'download' in request.args,
        mimetype={'pdf':'application/pdf','image':'image/png' if name.lower().endswith('.png') else 'image/jpeg',
        'audio':'audio/wav' if name.lower().endswith('.wav') else 'audio/mpeg','video':'video/mp4'}.get(r['kind'],'application/octet-stream'))
@app.post('/bridge')
def bridge():
    d=request.get_json()
    return jsonify(data=tools_v2.call(request.headers.get('Authorization','').removeprefix('Bearer '),d['op'],d['args']))
@app.post('/related')
def related():
    return jsonify(data=review.related(current(),json.loads(request.form['scope']),request.files['file'],json.loads(request.form.get('box','null'))))
@app.post('/upload')
def upload():
    u=current();d=request.form.to_dict();f=request.files['file']
    d['filename']=Path(f.filename.replace('\\','/')).name
    if d.get('relative'):
        rel=text(d.pop('relative'),600)
        need(not d.get('id') and not any(x in ('','.','..') for x in rel.split('/')) and ':' not in rel and '\\' not in rel and rel.split('/')[-1]==d['filename'],'目录层级无效。')
        d['filename']=rel
    asset=ingest(f.stream)
    with transaction() as c:return jsonify(data=put(c,u,d,asset))
@app.get('/page/<int:i>/<int:v>/<int:stamp>/<int:page>')
def page_image(i,v,stamp,page):
    with transaction() as c:r=get(c,current(),i,v,stamp)
    need(r['kind']=='pdf','不是 PDF 文件。')
    import pymupdf
    with pymupdf.open(str(path(r['content_hash'])),filetype='pdf') as pdf:
        need(1<=page<=len(pdf),'页码无效。')
        p=pdf[page-1];scale=min(2,1400/max(p.rect.width,p.rect.height))
        png=p.get_pixmap(matrix=pymupdf.Matrix(scale,scale)).tobytes()
    return send_file(io.BytesIO(png),mimetype='image/png')
def dispatch(u,op,d):
    if op=='find':return review.find(u,d['scope'],d['query'],d.get('track',''),d.get('literal',False))
    if op=='ask' and 'excerpt' in d:
        import citation
        with transaction() as c:return citation.from_turn(c,u,d)
    if op=='ask':return assistant.ask(u,d)
    if op=='directories':
        import sync
        return sync.controls(u,d)
    if op in ('plan','advance'):
        import planner
        return planner.plan(u,d) if op=='plan' else planner.advance(u,d)
    if op in ('web_prepare','web_submit'):
        import webfind
        return webfind.prepare(u,d) if op=='web_prepare' else webfind.submit(u,d)
    if op=='refine':
        import personal
        return personal.refine(u,d)
    if op=='resource':return review.generate(u,d['id'],d['allow'] is True)
    if op=='save':
        need(len(d['body'])<=500000 and d['body'].strip() and '\0' not in d['body'],'笔记为空或过长。')
        d['filename']='笔记.md'
        asset=ingest(io.BytesIO(d['body'].encode()))
    with transaction() as c:
        if op=='exhibit':
            import exhibit
            return exhibit.inspect(c,u,d)
        if op=='home':
            me=user(c,u)
            return dict(me=me,courses=catalog(c,u) if u!=5 else [],docs=available(c,u,{'mode':'home'}),
                pending=rows(c,"SELECT p.id,p.target_id FROM edit_proposal p JOIN material m ON p.target_id=m.id AND p.expected_version=m.current_version AND m.deleted=0 WHERE p.author_id=%s AND p.state='pending' AND p.expires_at>%s ORDER BY p.expires_at DESC",u,now()),
                models=not OFFLINE,ready=jobs.room(),working=bool(jobs.active))
        if op in ('coverage','supplement'):
            import supplement
            return supplement.coverage(c,u) if op=='coverage' else supplement.enqueue(c,u,d)
        if op=='progress':
            from discovery import receipt
            return receipt(c,u)
        if op in ('prepare_refine','save_draft'):
            import personal
            return personal.prepare(c,u,d) if op=='prepare_refine' else personal.store(c,u,d)
        if op=='history':return assistant.history(c,u,d['scope'])
        if op=='grant':return tools_v2.grant(c,u,d)
        if op=='revoke':return tools_v2.revoke(c,u,d['id'])
        if op=='grants':return rows(c,'SELECT id,expires FROM connector_grant WHERE owner_id=%s AND active=1 AND expires>%s',u,now())
        if op=='profile':
            run(c,'UPDATE course_user SET display_name=%s,bio=%s WHERE id=%s',text(d['name'],40),d.get('bio','')[:200],u)
            return user(c,u)
        if op in ('open','join','leave','roster','update','close'):return course(c,u,op,d)
        if op=='read':
            m=source(c,u,d);m['annotations']=annotations.notes(c,u,m)
            if u==5 and m['kind']=='note':
                created=one(c,'SELECT created_key FROM material WHERE id=%s',m['id'])['created_key']
                if created.startswith('draft-'):
                    import personal
                    try:m['origins']=personal.load(c,u,created[6:])[2]
                    except Problem:m['origins']=[]
            return m
        if op=='annotate':return annotations.annotate(c,u,d)
        if op in ('preferences','remember','forget'):return annotations.prefs(c,u,op,d)
        if op=='save':return put(c,u,d,asset)
        if op=='remove':return remove(c,u,d)
        if op=='preview':return review.preview(c,u,d['id'])
        if op in ('approve','reject','undo'):return review.decide(c,u,d,op)
        if op=='retry':
            m=get(c,u,d['id'],d['rev'])
            need(m['owner_id']==u,'仅限本人。',403)
            run(c,"UPDATE index_work SET state='queued',detail='',lease_id=NULL,lease_until=NULL WHERE material_id=%s AND version_no=%s AND (state='failed' OR (state='running' AND lease_until<%s))",m['id'],m['rev'],now())
            return c.rowcount
        if op=='stats':
            me=user(c,u)
            need(me['user_role']=='teacher','教师可查看自己课程的统计。',403)
            return rows(c,"""SELECT k.code,k.title,k.capacity,COUNT(DISTINCT e.student_id) students,COUNT(DISTINCT m.id) files
                FROM course k LEFT JOIN enrollment e ON k.id=e.course_id AND e.active=1
                LEFT JOIN material m ON k.id=m.course_id AND m.deleted=0 AND m.visibility='course' AND m.owner_id=k.teacher_id
                WHERE k.teacher_id=%s AND k.active=1 GROUP BY k.id,k.code,k.title,k.capacity ORDER BY k.id""",u)
    raise Problem('无此操作。',404)
@app.post('/api/<op>')
def api(op):
    d=request.get_json()
    if op=='logout':session.clear();return jsonify(data=True)
    if op=='login':
        if d.get('ticket'):
            p=DATA/'ticket'
            need(p.is_file() and time.time()-p.stat().st_mtime<90 and secrets.compare_digest(sha(d['ticket'].encode()),p.read_text('ascii')),'私人入口已过期。',403)
            p.unlink();u=5
        else:
            with transaction() as c:m=one(c,"SELECT id,password_hash FROM course_user WHERE login_name=%s AND user_role<>'personal'",d['name'])
            need(m and check_password_hash(m['password_hash'],d['password']),'账号或密码有误。',403)
            u=m['id']
        session.clear();session['uid']=u
        return jsonify(data=u)
    return jsonify(data=dispatch(current(),op,d))
def launch():
    url=BASE
    if '--personal' in sys.argv:
        key=uid()
        (DATA/'ticket').write_text(sha(key.encode()),'ascii')
        url+='/#personal='+key
    if '--no-browser' not in sys.argv:
        import subprocess
        chrome=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Google/Chrome/Application/chrome.exe'
        if chrome.is_file():
            profile=DATA/('browser-personal' if '--personal' in sys.argv else 'browser-course')
            subprocess.Popen([str(chrome),'--user-data-dir='+str(profile),'--no-first-run','--no-default-browser-check',
                    '--disable-background-networking','--disable-sync','--app='+url],
                    stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        else:webbrowser.open(url)
    print('知页 V2',BASE,'无模型模式' if OFFLINE else '按需索引',flush=True)
if __name__=='__main__':
    DATA.mkdir(exist_ok=True)
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(BASE+'/health',timeout=1) as r:
            need(json.load(r)['service']=='zhiye-v2')
        launch();sys.exit()
    except OSError:pass
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with closing(pylibseekdb.open(str(DATA/'db'))) as engine:
        initialize(engine);seed()
        server=make_server('127.0.0.1',PORT,app)
        last=0
        def work():
            global last
            if not jobs.active and now()-last<2300:return
            last=now()
            try:
                if 'planner' in sys.modules:sys.modules['planner'].sweep()
                jobs.tick()
            except Exception as e:
                print('queue',type(e).__name__,flush=True)
                if TEST:traceback.print_exc()
        server.service_actions=work
        try:launch();server.serve_forever(poll_interval=.33)
        finally:
            if 'planner' in sys.modules:sys.modules['planner'].sweep(stop=True)
            jobs.stop();server.server_close()
