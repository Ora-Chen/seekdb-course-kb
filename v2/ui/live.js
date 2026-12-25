'use strict'
// The walkthrough is only linked by the isolated preview. SQL never comes from the client.
const showLab=()=>['17890','17891'].includes(location.port)&&(!S.me||[1,2,3].includes(S.me.id))
const chapters=['选退课','三类 SQL','表关系','角色隔离','事务异常','智能检索','笔记批阅']
const captions=[
  ['选课改变了什么？','从数据库系统退课，再重新选课。对比选课行和讲义可见性。','v2/core.py · course 79–109，allowed 118–134，transaction 49–53'],
  ['用三条查询核对','读选课状态，联查当前资料和历史版本，再统计有效人数与讲义数。','v2/exhibit.py · QUERIES 第 4 行，inspect 第 36 行起。参数来自当前会话。'],
  ['从学生到一条引用','一名学生能选多门课，一门课也有多名学生。选课表把两个一对多关系连成多对多。','v2/schema.sql · course_user 1，course 6，enrollment 11，material 16，material_revision 24，evidence 30'],
  ['同题笔记，谁能看？','先用学生甲打开本步，再切换到学生乙或教师甲。用当前身份请求刚才那份笔记，看服务端如何回答。','v2/app.py · api 154 登录与分发。v2/core.py · allowed 118，get 140，source 246'],
  ['重复选课会多出一行吗？','已经选课的学生再提交一次选课。对比请求前后的选课行和课程人数。','v2/core.py · course 79，行锁 86–91，重复检查 93，transaction 49–53 异常回滚'],
  ['回到真正的讲义','检索限于本课讲义。命中后点开出处，对照原页。当前执行方式以本次结果为准。','v2/core.py · allowed 118。v2/review.py · find 50，search 7，COSINE_DISTANCE 20。v2/jobs.py · publish 44'],
  ['让一句修改留下证据','打开私人笔记，选中错误判断后点「修改这里」。发给 Pi，摘用核对过的讲义原句。采用后可撤销，返回这里看版本。','v2/assistant.py · ask 71。v2/citation.py · from_turn 5。v2/review.py · anchor 106，propose 121，preview 154，decide 162。v2/core.py · put 205']
]
const queryNames={enrollment:'普通查询',versions:'JOIN 联查',counts:'聚合统计'}
const sqlRead=query=>api('exhibit',{query})
const labStudent=()=>[2,3].includes(S.me.id)
const cls301=()=>S.courses.find(c=>c.id===1&&c.code==='CS301')
const labVisible=()=>S.docs.filter(d=>d.course_id===1&&d.visibility==='course')
function liveTable(r,caption='实时查询',expanded=false){
  if(!r)return ''
  const head=Object.keys(r.records[0]||{}).sort((a,b)=>r.sql.indexOf(a)-r.sql.indexOf(b))
  return `<section class="db"><div class="dbTime">${esc(caption)}　·　${new Date(r.time).toLocaleTimeString('zh-CN',{hour12:false})}　·　${r.records.length} 行</div>
    ${head.length?`<div class="tableBox" tabindex="0"><table><thead><tr>${head.map(k=>`<th>${esc(k)}</th>`).join('')}</tr></thead>
    <tbody>${r.records.map(row=>`<tr>${head.map(k=>`<td>${esc(row[k])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`:'<p>当前身份下没有符合条件的记录。</p>'}
    <details ${expanded?'open':''}><summary>本次执行的 SQL</summary><pre>${esc(r.sql)}</pre></details></section>`
}
actions.live=async()=>{
  if(!S.me)return actions.switchLab('student-a')
  if(!showLab())return toast('仅限课堂演示账号。')
  S.lab={}
  await chapter(0)
}
async function chapter(n,q){
  const l=S.lab
  contextReset()
  S.view='live';S.doc=null;S.course=null;S.sourceBack=null;S.results=null;S.query=''
  l.n=n;l.before=null;l.oldCount=null;l.status='';l.hits=null;l.query=q||([3,6].includes(n)?'versions':'enrollment')
  await refresh()
  if(!cls301())return navigate()
  l.read=[0,1,3,4,6].includes(n)?await sqlRead(l.query):null
  if(n===3&&S.me.id===2){
    const owned=l.read.records.find(r=>r.owner_id===2)
    l.firstStudent=owned?{id:owned.id,rev:owned.current_version,stamp:0}:null
  }
  if(n===4)l.counts=await sqlRead('counts')
  if(n===6)l.note=l.read.records.find(r=>r.owner_id===S.me.id&&r.visibility==='personal')
  render()
}
actions.chapter=v=>chapter(+v)
actions.switchLab=v=>popup('登录演示身份',`<form id="labLogin">
  <input type="hidden" name="name" value="${esc(v)}"><p>${esc({'student-a':'学生甲','student-b':'学生乙','teacher-a':'教师甲'}[v])}</p>
  ${field('password','演示密码','',100,'type="password" autocomplete="current-password" autofocus')}
  <footer>${submit('登录')}</footer></form>`)
forms.labLogin=async d=>{
  const {firstStudent,n=0}=S.lab||{}
  await api('login',d)
  reset();S.lab={firstStudent};await chapter(n)
}
const switchTo=(account,label)=>btn('switchLab',label,'UserRound',account)
function livePage(){
  const l=S.lab,n=l.n,c=cls301(),[title,explain,code]=captions[n]
  const gate=!labStudent()?switchTo('student-a','切换成学生甲'):!c.joined?btn('chapter','先到第一步选课','ArrowLeft',0):''
  let body=''
  if(n===0){
    body=labStudent()?`<div class="liveAction"><span>${c.joined?'已选':'未选'}　·　${c.taken} / ${c.capacity} 人　·　可见讲义 ${labVisible().length} 份</span>
    ${btn('changeSeat',c.joined?'退课':'选课',c.joined?'LogOut':'Plus',c.joined?'leave':'join','primary')}</div>
    ${liveTable(l.before,'操作前')}${liveTable(l.read,l.before?'操作后':'当前选课行')}`:switchTo('student-a','切换成学生甲')
  }else if(n===1){
    body=`<div class="quick sqlTabs">${Object.keys(queryNames).map(k=>btn('sqlTab',queryNames[k],'',k,k===l.query?'active':'')).join('')}${ib('sqlTab','重新执行','RefreshCw',l.query)}</div>
    ${liveTable(l.read,queryNames[l.query],true)}`
  }else if(n===2){
    body=`<details open><summary>课堂核心 ER 图 · 九张表</summary><div class="diagram"><img src="/ui/er.png" alt="用户与课程通过选课表关联，资料的一版对应多条证据与索引任务，提案通过引用表关联证据。"></div></details>
    <details><summary>主键、外键与索引</summary>
    <p>enrollment 的主键是 (course_id, student_id)，两个外键分别指向 course.id 和 course_user.id。my_classes(student_id, active) 支持按学生查在读课程。</p>
    <p>material 的 owner_id 指向用户，course_id 可空。by_class(course_id, visibility, deleted) 对应课程资料筛选。once_only(owner_id, created_key) 防止重复创建。</p>
    <p>material_revision 以资料号和版本号为联合主键，evidence 用联合外键指向具体版本。bge_zh.evidence_id 指向片段，embedding 为 512 维。本例用余弦距离排序，没有声明近似向量索引。</p>
    <p>edit_proposal 的目标指向具体版本，proposal_source 以提案号和证据号为联合主键。by_request 限制同一作者的重复提案，inbox 用于按人查状态。</p></details>`
  }else if(n===3){
    body=`<div class="quick">${S.me.id!==2?switchTo('student-a','学生甲'):''}${S.me.id!==3?switchTo('student-b','学生乙'):''}${S.me.id!==1?switchTo('teacher-a','教师甲'):''}
    ${teacher()?btn('roster','查看真实名单','UsersRound',1):''}</div>
    ${S.me.id!==2&&l.firstStudent?btn('tryPrivate','验证学生甲笔记访问权','Lock','','primary'):''}
    ${liveTable(l.read,'当前账号可见的演示资料及版本')}`
  }else if(n===4){
    body=gate||`<div class="liveAction">${btn('repeatSeat','再次提交选课','RotateCw','','primary')}<span>有效学生　${l.oldCount!=null?l.oldCount+' → ':''}${l.counts.records[0]?.students??'—'}</span></div>
    ${liveTable(l.before,'提交前')}${liveTable(l.read,l.before?'提交后':'当前选课行')}`
  }else if(n===5){
    body=gate||`<form id="lectureSearch" class="line">${icon('Search')}<input aria-label="在本课讲义中查找" name="query" required maxlength="450" value="${esc(l.term||'决定因素必须是超键的是哪种范式？')}">${submit('检索')}</form>
    ${l.hits?`<p class="runLabel">${l.hits.semantic?'本次使用语义向量 · SeekDB':esc(l.hits.notice||'本次只查原文或位置')}</p>
    ${l.hits.hits.map((r,j)=>reference(r,j,'labHit')).join('')||empty('当前没有命中。')}`:''}`
  }else{
    body=gate||`<div class="liveAction">${l.note?btn('labNote','打开我的笔记','BookOpen','','primary'):empty('当前演示笔记不可用。')}
    ${S.undo&&S.undo.target===l.note?.id?btn('labUndo','撤销本次修改','RotateCw'):''}</div>
    ${liveTable(l.read,'当前版本与历史摘要')}`
  }
  return `<header class="head">${btn('home','退出验收','ArrowLeft')}<strong>现场验收</strong><small>${esc(S.me.display_name)} · ${teacher()?'教师':'学生'}</small></header>
  <div class="walk"><div class="chapters">${chapters.map((label,i)=>`<button data-act="chapter" data-v="${i}" ${n===i?'aria-current="step"':''}><i>0${i+1}</i>${label}</button>`).join('')}</div>
  <section class="chapter"><div class="kicker">数据库系统　/　CS301　·　隔离演示库</div>
  <h1>${title}</h1><p>${explain}</p>
  ${l.status?`<p role="status" class="runLabel">${esc(l.status)}</p>`:''}
  ${body}
  ${cueCard(n)}<details class="code"><summary>核心代码与数据操作</summary><p>${esc(code)}</p>${n===6?'<p>把目标版本、原句与来源重新核对。写入新版本、更新当前指针、登记索引任务和改变提案状态在同一事务里。撤销会添加恢复版。</p>':''}</details>
  <footer>${n<6?btn('chapter','下一步 · '+chapters[n+1],'ArrowRight',n+1,'next'):btn('home','回到书桌','ArrowRight','','next')}</footer></section></div>`
}
actions.sqlTab=v=>chapter(1,v)
actions.changeSeat=op=>{
  const leave=op==='leave'
  confirmAction(leave?'确定退出数据库系统？':'确定选修数据库系统？',leave?'课件权限会立即失效，个人笔记保留。':'选课成功后即可查看课程讲义。',leave?'确认退课':'确认选课',async()=>{
    const l=S.lab
    l.before=await sqlRead('enrollment')
    await api(op,{course:1});modal.close()
    await refresh();l.read=await sqlRead('enrollment')
    l.status=leave?'已退课。注意 active 和 generation 的变化。':'选课成功。讲义重新可见，旧授权代次仍失效。'
    render()
  })
}
actions.tryPrivate=async()=>{
  const l=S.lab
  try{await api('read',l.firstStudent);l.status='请求成功。请检查是否处于学生甲身份。'}
  catch(e){if(e.status!==403)throw e;l.status='HTTP 403　'+e.message+'　当前账号无法读取学生甲的私人笔记。'}
  render()
}
actions.repeatSeat=async()=>{
  const l=S.lab
  l.before=await sqlRead('enrollment');l.oldCount=(await sqlRead('counts')).records[0]?.students
  try{await api('join',{course:1});l.status='请求成功，请核对最新选课状态。'}
  catch(e){if(e.status!==409)throw e;l.status='HTTP 409　'+e.message}
  l.read=await sqlRead('enrollment');l.counts=await sqlRead('counts')
  if(JSON.stringify(l.read.records)===JSON.stringify(l.before.records)&&l.oldCount===l.counts.records[0]?.students)l.status+='　前后选课行和人数相同。'
  render()
}
forms.lectureSearch=async d=>{
  const l=S.lab
  l.term=d.query
  l.hits=await api('find',{scope:{mode:'lecture',course:1},query:d.query})
  render()
}
actions.labHit=(i,el)=>openDoc(S.lab.hits.hits[i],S.lab.hits.hits[i],el)
actions.labNote=()=>openDoc(docById(S.lab.note.id))
actions.labUndo=async()=>{await api('undo',{id:S.undo.id,ticket:S.undo.ticket});S.undo=null;await chapter(6)}


const prompts=[
  ['0:00–0:25','0:00–0:55','我退出数据库系统课，讲义马上消失。重新选课后，还是同一条选课记录，授权代次增加。','选课表用课号和学号共同标识一条记录。退课把有效位改为 0，再选课改回 1。前后对比可以看到代次递增，旧链接不会因重新选课而自动恢复。'],
  ['0:25–0:45','0:55–1:50','第一条查我的选课记录，第二条把资料连到版本，第三条分别统计在读人数和课件数。','这里出现的 SQL 是此刻执行的预置语句。学生与讲义同时关联到课程时，行会重复，所以两个数量分别按不同编号去重。联查只返回我的演示笔记历史和授权范围内的讲义当前版。'],
  ['0:45–1:00','1:50–2:35','用户与课程通过选课表形成多对多。每个证据片段都能定位到某份资料的具体版本。','看图中间一排。资料号和版本号是版本表的联合主键，片段用这两个字段作外键。索引 my_classes 适配按学生和有效位筛选，by_class 适配按课程与可见范围筛选。'],
  ['1:00–1:25','2:35–3:30','我换到教师甲。教师可以看自己课程的名单，但请求学生甲的私人笔记会被服务端拒绝。','切换账号使用正常登录。学生乙有一篇同名笔记，看 owner_id 就能区分。教师甲能看名单。分别点击验证，看读取接口的真实响应，之后切回学生甲。'],
  ['1:25–1:45','3:30–4:15','我重复提交选课。请看响应、操作前后的选课行与人数。','服务端先锁定课程行，再检查选课状态和容量。重复选课在写入前被拒绝，事务异常退出。这里证明的是拒绝后的状态一致，不能用它证明两台机器真的同时抢座。'],
  ['1:45–2:10','4:15–5:15','我用问题查教师讲义。看本次检索方式和命中页，点击结果核对原件。','先按身份、选课资格、资料可见性和当前版本限定候选。向量可用时，SeekDB 按余弦距离排序。资源不足则查原文，此时输入 BCNF，仍能从结果回到原页。'],
  ['2:10–3:00','5:15–7:00','我只选择错误的一句。Pi 查到出处，我选用讲义原句，人工批准才写入。撤销后回到这里核对摘要。','先读改前与改后，点出处核对原页。批准会写入一个新版本，同时更新当前版本、提案状态和索引任务。撤销保留历史并再加一版。恢复版和修改前的摘要前缀应当相同，而正文可回到笔记核对。']
]
function cueCard(n){
  const [short,long,a,b]=prompts[n]
  return `<details class="cue"><summary>讲稿 · 3 分钟 / 7 分钟</summary><small>3 分钟　${short}</small><p>${a}</p><small>7 分钟　${long}</small><p>${b}</p></details>`
}
