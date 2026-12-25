'use strict'
function login(){
  document.title='知页 · 登录'
  page.className='welcome'
  page.innerHTML=`<header class="head">${brand}${showLab()?btn("live","现场验收","ArrowUpRight","","entryLab"):'<span class="quiet">课程空间</span>'}</header>
  <div class="entry"><div class="print">${river}</div>
  <form id="login">
    <div class="smallcap"><span></span> 课堂</div>
    <h1>翻开知页</h1>
    <label>演示身份<select name="name" autocomplete="username" aria-label="演示身份">
    <option value="student-a">学生甲</option><option value="student-b">学生乙</option>
    <option value="teacher-a">教师甲</option><option value="teacher-b">教师乙</option></select></label>
    ${field('password','演示密码','',100,'type="password" autocomplete="current-password"')}
    ${submit('进入书桌')}
    <button type="button" data-act="manualLogin">使用账号和密码</button>
  </form></div>`
  drawRiver()
}
actions.manualLogin=()=>popup('课程登录',`<form id="loginOther">${field('name','账号','',50,'autocomplete="username"')}${field('password','密码','',100,'type="password" autocomplete="current-password"')}<footer>${submit('登录')}</footer></form>`)
forms.loginOther=forms.login=async d=>{await api('login',d);reset();await refresh();navigate()}
const piMark=`<span class="letter">Pi</span>`
function topBar(back=''){
  return `<header class="head">${back?navBack(back):`<button class="wordmark" data-act="home" aria-label="知页首页">${brand}</button>`}
  ${back?'':`<nav>${[['home','书桌'],[personal()?'inbox':'catalog',personal()?'收件':'课程'],['notes','笔记']].map(([k,n])=>`<button data-act="go" data-v="${k}" ${(S.view==='course'?'catalog':S.view)===k?'aria-current="page"':''}>${n}</button>`).join('')}</nav>`}
  <div class="tools">
  ${S.doc?ib('searchFocus','查找 · Ctrl K','Search'):''}
  <button class="piKey" data-act="piToggle" aria-label="打开 Pi" title="打开 Pi · Alt I">${piMark}</button>
  ${S.doc?ib('docMenu','资料操作','MoreHorizontal'):`<button data-act="account" aria-label="账户与设置" class="user">${icon('UserRound',17)}<span>${esc(S.me.display_name)}</span>${icon('ChevronDown',13)}</button>`}
  </div></header>`
}
actions.go=async view=>{await refresh();navigate(view)}
actions.account=(_,el)=>flyout(el,`<b>${esc(S.me.display_name)} · ${personal()?'个人':teacher()?'教师':'学生'}</b>
 ${showLab()?btn("live","现场验收","GraduationCap"):""}${btn('profile','个人信息','UserRoundPen')}${btn('settings','设置与偏好','Settings')}${btn('pending','待批阅'+(S.pending.length?' · '+S.pending.length:''),'FilePenLine')}
 ${!personal()?btn('go','收件与处理','PackageOpen','inbox'):btn('dirs','关联目录','FolderOpen')}
 ${btn('web','公开搜索','Globe')}${btn('grants','工具连接','Link2')}<hr>${btn('logout','退出登录','LogOut')}`)
const typeName=k=>({image:'图片',video:'视频',audio:'音频',note:'笔记',text:'文本',file:'原件',empty:'空文件'}[k]||k.toUpperCase())
const sourceName=d=>d.visibility==='course'?'课程资料':d.kind==='note'?'私人笔记':'个人资料'
function inView(){
  return S.docs.filter(d=>S.view==='course'?d.course_id===S.course:S.view==='notes'?mine(d)&&d.kind==='note':S.view==='inbox'?mine(d):true)
}
const category=d=>d.visibility==='course'?'course':['audio','image','video'].includes(d.kind)?'media':d.kind==='note'?'note':'file'
const filtered=()=>inView().filter(d=>!S.filter||category(d)===S.filter)
function defaultScope(){
  if(S.doc)return {mode:'document',ids:[S.doc.id]}
  if(S.filter||['notes','inbox'].includes(S.view))return {mode:'selection',ids:filtered().map(d=>d.id)}
  if(S.view==='course')return {mode:'course',course:S.course}
  return {mode:'home'}
}
const scope=()=>S.scope||defaultScope()
function scopeName(s=scope()){
  if(s.mode==='lecture')return '本课讲义'
  if(s.mode==='course')return courseById(s.course)?.title||'本课'
  if(s.mode==='selection')return '已选 '+s.ids.length+' 份'
  if(s.mode==='document')return docById(s.ids[0])?.title||'当前资料'
  return '全部资料'
}
function scopeCheck(s){
  if(s.ids && (!s.ids.length||s.ids.length>120))throw Object.assign(new Error('请在查找范围中选 1 至 120 份资料。'),{status:400})
  return s
}
function finder(){
  return `<form id="find" role="search" data-busy="正在资料里查找…">
  <div class="line">${icon('Search',22)}
  <input id="query" name="query" aria-label="查找或问 Pi" autocomplete="off" value="${esc(S.query)}" placeholder="查找资料，或问 Pi…" maxlength="900" required>
  ${S.query?ib('clearResults','清空搜索','X'):'<kbd>Ctrl K</kbd>'}
  <button type="submit" aria-label="提交" class="ib send">${icon('ArrowRight',22)}</button></div>
  <div class="findTools">${btn('scope','范围 · '+scopeName(),'ListFilter')}${ib('sample','用图片、声音或短片查找','ScanSearch')}
  ${btn('askQuery','问 Pi','ArrowUpRight')}${ib('findMore','更多查找方式','MoreHorizontal')}</div></form>`
}
function desk(){
  if(S.view==='live')return livePage()
  if(S.view==='catalog')return topBar()+catalog()
  const course=courseById(S.course)
  const home=S.view==='home'
  const title=home?'我的书桌':course?.title||(S.view==='notes'?'我的笔记':'收件')
  const subtitle=home?today(Date.now(),true)+'　'+new Intl.DateTimeFormat('zh-CN',{weekday:'long'}).format(Date.now()):course?course.code+'　'+course.teacher:'个人资料'
  const brief=home&&!S.results
  return topBar()+`<div class="spread ${brief?'front':''}">
  ${brief?river:''}
  <section class="lead">
  ${!S.results?`<div class="kicker">${course?navBack('课程')+' / ':''}${esc(subtitle)}</div>
  <h1>${esc(title)}${course?ib('courseMenu','课程管理','MoreHorizontal',course.id):''}</h1>
  ${course?.description?`<p>${esc(course.description)}</p>`:''}`:navBack('返回'+title)}
  ${finder()}</section>
  <section class="shelf">
  ${S.results?results():listing()}
  </section></div>`
}
function listing(){
  const docs=filtered(), pending=S.pending.filter(x=>docs.some(d=>d.id===x.target_id))
  const labels={course:'课程资料',note:'私人笔记',media:'图片与影音',file:'其他文档'}
  const heading=S.filter?labels[S.filter]:({home:'最近资料',notes:'全部笔记',inbox:'我的收件',course:'本课资料'})[S.view]
  const inbox=S.view==='inbox'
  return `${pending.length?btn('pending','有 '+pending.length+' 处修改待批阅','FilePenLine','','attention'):''}
  <div class="shelfTop"><h2>${S.view==='notes'?heading:btn('filters',heading,'ChevronDown','','filterName')}<sup>${docs.length}</sup></h2>
  <div class="tools">
  ${inbox?ib('progress','收件进度','Clock3')+(personal()?ib('dirs','关联目录','FolderOpen'):''):''}
  ${S.view==='notes'?btn('newNote','写笔记','Plus'):btn('add','添加','Plus','','add')}</div></div>
  <div class="rows">${docs.slice(0,S.limit||40).map(docRow).join('')||empty(inbox?'拖入文件，或用「添加」收下第一份资料。':'这里还没有内容。')}</div>
  ${docs.length>(S.limit||40)?btn('more','继续浏览','ChevronDown','','more'):''}
  ${inbox?btn('progress','查看各份资料的处理状态','ArrowRight','','footlink'):''}`
}
actions.more=()=>{const y=scrollY;S.limit=(S.limit||40)+40;render();window.scrollTo(0,y)}
actions.filters=(_,el)=>{
  const cats=[...new Set(inView().map(category))]
  flyout(el,btn('filter','全部','Layers')+Object.entries({course:'课程资料',note:'私人笔记',media:'图片与影音',file:'其他文档'}).filter(([id])=>cats.includes(id)).map(([id,label])=>btn('filter',label,'',id)).join('')+'<hr>'+btn('scope','选择多份资料','ListChecks'))
}
actions.filter=v=>{contextReset();S.filter=v;S.limit=40;render()}
function docRow(d,i){
  const kind=typeName(d.kind),status=d.tracks?.includes('failed')?' · 处理未完成':''
  return `<button data-act="read" class="row" id="doc-${d.id}" data-v="${d.id}">
  <span class="number">${String(i+1).padStart(2,'0')}</span>
  <span class="rowTitle">${esc(d.title)}<small>${esc([d.course_name,d.visibility==='course'?'课程资料':d.kind==='note'?'私人笔记':d.filename].filter(Boolean).join('　·　'))}${status}</small></span>
  <span class="format">${esc(kind)}</span><time>${today(d.updated)}</time>${icon('ArrowUpRight',18)}</button>`
}
function results(){
  const r=S.results
  return `<div class="shelfTop"><h2>${esc(scopeName())}<sup>${r.hits.length}</sup></h2>${btn('scope','调整范围','ListFilter')}</div>
  <p class="quiet">${esc(r.notice||r.route||(r.semantic?'原文与语义检索':'按原文查找'))}</p>
  ${r.hits.map((h,i)=>reference(h,i,'hit')).join('')||empty('没有找到匹配的内容。试试原文中的词，或调整查找范围。')}`
}
function bindDesk(){
  const q=$('#query')
  if(!q)return
  q.addEventListener('keydown',e=>{
    if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)&&!e.isComposing){e.preventDefault();task(actions.askQuery)}
  })
  $('#find').addEventListener('focusin',()=>$('#find').classList.add('active'))
  $('#find').addEventListener('focusout',()=>setTimeout(()=>{if(!$('#find')?.contains(document.activeElement)&&!modal.open&&!menu.matches(':popover-open'))$('#find')?.classList.remove('active')},100))
}
actions.findMore=(_,el)=>flyout(el,btn('literal','精确查找原文','Quote')+btn('sample','用样本查找','ScanSearch')+btn('web','公开搜索','Globe'))
actions.searchFocus=()=>{
  if(S.open)closePi()
  if(['catalog','live'].includes(S.view)&&!S.doc)navigate()
  if(S.doc)popup('在这份资料里查找',`<form id="inside">${field('query','关键词、页码或时间','',450)}<footer>${submit('查找')}</footer></form><div id="within"></div>`)
  else $('#query')?.focus()
}
forms.inside=async d=>{
  const r=await api('find',{query:d.query,scope:defaultScope()})
  S.inside=r.hits
  $('#within').innerHTML=r.hits.map((h,i)=>reference(h,i,'insideHit')).join('')||empty(r.notice||'没有找到匹配的内容。')
}
actions.insideHit=i=>{modal.close();return openDoc(S.inside[i],S.inside[i])}
actions.clearResults=()=>{S.results=null;S.query='';render();$('#query').focus()}
actions.literal=()=>runFind($('#query').value,true)
actions.askQuery=()=>{
  const val=$('#query').value.trim()
  if(!val)return actions.piToggle()
  return ask(val)
}
forms.find=d=>/^(请|帮我|列出|有哪些|告诉我|整理|把|为什么|怎么|如何|解释|总结|继续|展开|根据|对照)|[吗么？?]$|清单|做笔记|摘录|待办/.test(d.query.trim())?ask(d.query.trim()):runFind(d.query)
async function runFind(query,literal=false){
  if(!query.trim())return $('#query').focus()
  const result=await api('find',{query:query.trim(),scope:scopeCheck(scope()),literal})
  if(S.open)closePi()
  S.query=query;S.results=result;render()
}
actions.hit=(i,el)=>openDoc(S.results.hits[i],S.results.hits[i],el)
actions.scope=()=>{
  const cur=scope(),list=S.docs,course=currentCourse()
  if($('#query'))S.query=$('#query').value
  popup('查找与提问的范围',`<form id="scopeChoice"><div class="quick">
  ${btn('useScope','全部资料','Library','home')}
  ${course&&enrolled(course)?btn('useScope','本课','GraduationCap','course')+btn('useScope','仅讲义','BookOpen','lecture'):''}
  ${S.doc?btn('useScope','当前资料','FileText','document'):''}</div>
  <input type="search" aria-label="筛选资料" placeholder="按名称筛选" id="pickFilter">
  <div class="checks">${list.map(d=>`<label><input type="checkbox" name="items" value="${d.id}" ${cur.ids?.includes(d.id)?'checked':''}><span>${esc(d.title)}<small>${esc(d.filename)} · ${sourceName(d)}</small></span></label>`).join('')}</div>
  <footer>${submit('只用勾选的资料')}</footer></form>`)
  $('#pickFilter').oninput=e=>$$('.checks label').forEach(l=>l.hidden=!l.textContent.toLowerCase().includes(e.target.value.toLowerCase()))
}
forms.scopeChoice=(_,f)=>setScope(scopeCheck({mode:'selection',ids:new FormData(f).getAll('items').map(Number)}))
actions.useScope=mode=>setScope(mode==='home'?{mode}:mode==='document'?defaultScope():{mode,course:currentCourse().id})
function setScope(s){
  modal.close();S.scope=s;S.pi=null;S.results=null
  if(S.open)openPi()
  else {render();$('#query')?.focus()}
}
function catalog(){
  const courses=S.courses.filter(c=>!teacher()||enrolled(c))
  return `<div class="spread"><section class="lead"><div class="kicker">${teacher()?'教学':'学习'}</div><h1>${teacher()?'我的课程':'课程'}</h1></section>
  <section class="shelf"><div class="shelfTop"><h2>${teacher()?'正在授课':'选课与学习'}<sup>${courses.length}</sup></h2>
  ${teacher()?`<div class="tools">${ib('stats','教学统计','BarChart3')}${btn('courseEdit','开课','Plus')}</div>`:''}</div>
  ${courses.map(c=>`<button class="row courseRow" data-act="course" data-v="${c.id}">
  <span class="number">${esc(c.code)}</span><span class="rowTitle">${esc(c.title)}<small>${esc(c.teacher)}　·　${c.files} 份课件</small></span>
  <span class="format">${c.taken} / ${c.capacity} 人</span><span>${teacher()?'管理':c.joined?'已选':c.taken>=c.capacity?'已满':'选课'}</span>${icon('ArrowRight')}</button>`).join('')||empty('开设第一门课程后，就可以发布讲义了。')}</section></div>`
}
actions.course=i=>{
  const c=courseById(i)
  if(enrolled(c))return navigate('course',c.id)
  confirmAction('加入'+c.title+'？',c.teacher+'　·　'+c.taken+' / '+c.capacity+' 人。'+c.description,'确认选课',()=>courseChange('join',c.id))
}
async function courseChange(op,course){
  await api(op,{course});modal.close();await refresh()
  if(op==='join')navigate('course',course)
  else navigate('catalog')
  toast(({leave:'已退课，个人笔记仍在书桌上。',join:'已选课，可以阅读讲义了。',close:'课程已关闭。'})[op])
}
actions.courseMenu=(i,el)=>flyout(el,teacher()?btn('publish','发布课件','Upload')+btn('roster','选课名单','UsersRound',i)+btn('courseEdit','编辑课程','Pencil',i)+btn('closeCourse','关闭课程','X',i):btn('leave','退出课程','LogOut',i))
actions.leave=i=>confirmAction('退出'+courseById(i).title+'？','退课后将失去讲义和相关引用的访问权限。自己写的笔记会保留。','确认退课',()=>courseChange('leave',+i))
actions.closeCourse=i=>confirmAction('关闭'+courseById(i).title+'？','该课程将离开选课目录。还有学生在读时不能关闭。','确认关闭',()=>courseChange('close',+i))
actions.courseEdit=i=>{
  const c=courseById(i)||{}
  popup(i?'编辑课程':'开设课程',`<form id="courseEdit">${i?`<input type="hidden" name="course" value="${i}">`:field('code','课程号','',24)}
  ${field('title','课程名',c.title,100)}${field('capacity','人数上限',c.capacity||36,3,'type="number" min="1" max="999"')}
  <label>简介<textarea name="description" maxlength="400">${esc(c.description)}</textarea></label><footer>${submit(i?'保存':'开课')}</footer></form>`)
}
forms.courseEdit=async d=>{
  const id=await api(d.course?'update':'open',d);await refresh();modal.close();navigate('course',id)
}
actions.roster=async i=>{
  const students=await api('roster',{course:+i})
  popup('选课名单 · '+students.length,students.map(s=>`<p>${esc(s.display_name)}　${esc(s.login_name)}</p>`).join('')||empty('还没有学生选课。'))
}
actions.stats=async()=>popup('教学统计',(await api('stats')).map(c=>`<p>${esc(c.code+'　'+c.title)}<br>${c.students} / ${c.capacity} 人　·　${c.files} 份课件</p>`).join('')||empty('暂无课程。'))
async function boot(){
  const ticket=new URLSearchParams(location.hash.slice(1)).get('personal')
  if(ticket)history.replaceState(null,'','/')
  reset()
  icons=await (await fetch('/icons')).json()
  if(ticket){try{await api('login',{ticket})}catch(e){login();toast(e.message);return}}
  try{await refresh();navigate()}catch(e){login();if(e.status!==401)throw e}
}
task(boot,'正在打开书桌…')
