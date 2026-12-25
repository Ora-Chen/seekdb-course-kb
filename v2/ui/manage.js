'use strict'
actions.add=(_,el)=>flyout(el,btn('newNote','写笔记','PenLine')+btn('upload','导入文件','FileUp')+btn('folder','导入文件夹副本','FolderOpen')+(teacher()&&S.course?'<hr>'+btn('publish','发布课件','GraduationCap'):'')+(personal()?btn('dirs','管理同步目录','RefreshCw'):''))
function editor(d){
  const courses=S.courses.filter(enrolled)
  const choose=!d&&courses.length?`<label>关联课程<select name="course"><option value="">不关联课程</option>${courses.map(c=>`<option value="${c.id}" ${S.course===c.id?'selected':''}>${esc(c.title)}</option>`).join('')}</select></label>`:''
  popup(d?'编辑笔记':'新建笔记',`<form id="note">${field('title','标题',d?.title)}${area('body','正文',d?.body,500000,9)}${choose}<footer><small>仅自己可见</small>${submit(d?'保存新版本':'保存笔记')}</footer></form>`,true)
  $('#note').dataset.key=rid()
}
actions.newNote=()=>editor()
actions.editNote=()=>editor(S.doc)
forms.note=async(d,f)=>{
  const existing=S.doc
  if(existing)Object.assign(d,pointer(existing),{course:existing.course_id})
  const r=await api('save',{...d,request_id:f.dataset.key})
  await refresh();modal.close();await openDoc(docById(r.id));toast('已保存 · 第 '+r.rev+' 版')
}
function uploadDialog(mode){
  const replace=mode==='replace',publish=mode==='publish'||(replace&&S.doc.visibility==='course')
  const desc=publish?'向「'+currentCourse().title+'」的所有在读学生发布。单份课件上限 96 MiB。':mode==='folder'?'只接收本次副本并保留相对路径，不持续读取源目录。':'仅自己可见。每个文件上限 1 GiB。'
  popup(replace?'上传新版本':publish?'发布课件':mode==='folder'?'导入文件夹副本':'导入资料',`<p>${esc(desc)}</p>
    <form id="import" data-mode="${mode}"><input type="file" aria-label="选择文件" required ${replace?'':'multiple'} ${mode==='folder'?'webkitdirectory':''}>
    <footer>${submit(publish?'确认发布':replace?'确认换版':'保存副本')}</footer></form>`)
}
for(const mode of ['replace','publish','upload','folder'])actions[mode]=()=>uploadDialog(mode)
forms.import=(_,f)=>receive([...f.querySelector('input').files],f.dataset.mode)
async function receive(files,mode){
  const prev=mode==='replace'?S.doc:null
  const course=prev?prev.course_id:S.course, visibility=prev?prev.visibility:mode==='publish'?'course':'personal'
  modal.close()
  popup('收件回执','<div id="receipts" aria-live="polite"></div>')
  const box=$('#receipts')
  const queue=files.map(file=>({file,key:rid()}))
  let count=0
  async function send(items){
    const failed=[]
    for(const item of items){
      const {file,key}=item
      const row=document.createElement('p')
      const name=file.webkitRelativePath||file.name
      box.appendChild(row);row.textContent=name+'　正在保存…'
      const f=new FormData()
      f.append('file',file);f.append('request_id',key);f.append('visibility',visibility)
      if(file.webkitRelativePath)f.append('relative',name)
      if(course)f.append('course',course)
      if(prev){f.append('id',prev.id);f.append('rev',prev.rev)}
      try{
        const r=await api('upload',f);count++
        row.textContent=name+'　已保存 · 第 '+r.rev+' 版　'+(r.note||'')
      }catch(e){failed.push(item);row.textContent=name+'　未确认保存 · '+e.message}
    }
    if(count){
      await refresh()
      if(prev)await reread()
      else navigate(S.view==='catalog'?'home':S.view,S.course)
    }
    if(failed.length){actions.retryUpload=()=>send(failed);box.insertAdjacentHTML('beforeend',btn('retryUpload','重试未完成的文件','RefreshCw'))}
    if(box.isConnected)box.insertAdjacentHTML('beforeend',`<footer>${btn('progress','查看处理进度')}${btn('dismiss','完成','Check','','primary')}</footer>`)
  }
  await send(queue)
}
const acceptsFiles=e=>S.me&&S.view!=='live'&&!S.doc&&!modal.open&&!loading&&e.dataTransfer.types.includes('Files')
document.ondragover=e=>{if(acceptsFiles(e)){e.preventDefault();$('#drop').hidden=false}}
document.ondragleave=e=>{if(!e.relatedTarget)$('#drop').hidden=true}
document.ondrop=e=>{
  $('#drop').hidden=true
  if(!e.dataTransfer.files.length)return
  e.preventDefault()
  if(acceptsFiles(e))task(()=>receive([...e.dataTransfer.files],'upload'))
}
document.onpaste=e=>{
  if(S.me&&S.view!=='live'&&!S.doc&&!modal.open&&e.clipboardData.files.length&&!e.target.closest('textarea,input'))task(()=>receive([...e.clipboardData.files],'upload'))
}
actions.progress=async()=>{
  const r=await api('progress')
  popup('处理进度',`<p>已保存的文件可以先打开。索引完成后，才能用相应内容查找。</p>
  ${r.items.map(x=>`<div class="record"><h3>${esc(x.title)}</h3><small>${tracks[x.track]} · ${states[x.state]}　${esc(x.detail)}</small>
  ${x.state==='failed'?btn('retry','重试','RotateCw',x.id):''}</div>`).join('')||empty('没有等待或未完成的任务。')}
  <footer>${personal()?btn('coverage','检查未读取的资料'):''}${btn('progress','刷新','RefreshCw')}</footer>`)
}
actions.retry=async i=>{
  const d=docById(i)
  const n=await api('retry',pointer(d))
  if(S.doc)await actions.checkJob()
  else await actions.progress()
  if(!n)$('dialog .error').textContent='暂时没有可以重试的任务。'
}
actions.coverage=async()=>{
  const r=await api('coverage')
  popup('没有可检索正文的资料',`<form id="supplement"><div class="checks">
  ${r.missing.map(m=>`<label>${m.can?`<input type="checkbox" name="items" value="${m.id}">`:''}<span>${esc(m.filename)}<small>${esc(m.reason)}</small></span></label>`).join('')||empty('所有资料均有可检索内容。')}</div>
  ${r.missing.some(m=>m.can)?`<footer>${submit('补充读取选中资料')}</footer>`:''}</form>`)
}
forms.supplement=async(_,f)=>{await api('supplement',{files:new FormData(f).getAll('items').map(i=>pointer(docById(i)))});await actions.progress()}
async function directories(action='list',id){
  const r=await api('directories',{action,id})
  if(r.changed){await refresh();if(!S.doc&&!S.open)render()}
  popup('关联目录',`<p class="quiet">只读同步。新增目录请先停止预览，再用项目里的「关联目录.cmd」登记。打开个人书桌时，每分钟检查一次变动。</p>
    ${r.items.map(x=>`<section class="record"><h3>${esc(x.name)}</h3>
    <p>${x.offline?'目录离线，副本已保留':x.paused?'已暂停':'已关联'} · ${x.last?new Date(x.last).toLocaleString('zh-CN'):'尚未扫描'}</p>
    <small>发现 ${x.counts.discovered||0}　保存 ${x.counts.saved||0}　移动 ${x.counts.moved||0}　未变化 ${x.counts.unchanged||0}</small>
    ${x.missing.map(m=>`<p>源文件缺失 · ${esc(m)}</p>`).join('')}
    ${x.issues.map(m=>`<p>${esc(m.path)} · ${esc(m.reason)}</p>`).join('')}
    <div class="quick">${x.paused?btn('resume','恢复','RefreshCw',x.id):btn('scan','扫描','RefreshCw',x.id)+btn('pause','暂停','',x.id)}${btn('detach','解绑','',x.id)}</div></section>`).join('')||empty('还没有登记目录。')}`)
}
actions.dirs=()=>directories()
for(const a of ['scan','pause','resume'])actions[a]=id=>directories(a,id)
actions.detach=id=>confirmAction('停止跟踪这个目录？','只解除关联，本机原件和已经接收的副本都会保留。','确认解绑',()=>directories('detach',id))
setInterval(async()=>{
  if(!S.me||!personal()||loading||modal.open||document.hidden)return
  try{
    const r=await api('directories',{action:'poll'})
    if(r.changed&&!loading){await refresh();if(!S.doc&&!S.open&&!S.results&&!$('#query')?.value)render();toast('目录有更新，已保存新副本。')}
  }catch(e){toast(e.message)}
},60000)
actions.profile=()=>popup('个人信息',`<form id="profile">${field('name','显示名称',S.me.display_name,40)}
<label>简介<textarea name="bio" maxlength="200">${esc(S.me.bio)}</textarea></label><footer>${submit('保存')}</footer></form>`)
forms.profile=async d=>{S.me=await api('profile',d);modal.close();render()}
actions.settings=async()=>{
  const c=currentCourse(),course=enrolled(c)?c.id:null
  S.prefs=await api('preferences',{course})
  popup('设置与偏好',`<p>${S.models?'按需使用本机索引':'当前已关闭模型'} · ${S.ready?'可查找原文':'内存不足，优先查找原文'}</p>
  <label class="choice"><input id="prefSwitch" type="checkbox" ${S.usePrefs===false?'':'checked'}>本次会话的本机生成使用已存偏好</label>
  ${S.prefs.map((x,i)=>`<div class="record">${esc(x.body)}<br><small>${x.course_id?esc(c.title):'通用'} · ${esc(x.origin)}</small>
  <div class="quick">${btn('prefEdit','编辑','Pencil',i)}${btn('forget','忘记','Trash2',i)}</div></div>`).join('')}
  <footer>${btn('prefEdit','添加偏好','Plus')}</footer>`)
  $('#prefSwitch').onchange=e=>{S.usePrefs=e.target.checked}
}
actions.prefEdit=i=>{
  const p=S.prefs[i],c=currentCourse()
  popup('保存偏好',`<form id="prefEdit">${area('body','写作偏好',p?.body,600)}
    ${p?`<input type="hidden" name="key" value="${esc(p.id)}"><input type="hidden" name="course" value="${p.course_id||''}">`:enrolled(c)?`<label>范围<select name="course"><option value="${c.id}">仅本课</option><option value="">通用</option></select></label>`:'<p>用于全部资料。</p>'}<footer>${submit('保存')}</footer></form>`)
}
forms.prefEdit=async d=>{await api('remember',{...d,course:+d.course||null});await actions.settings()}
actions.forget=i=>confirmAction('忘记这条偏好？',S.prefs[i].body,'确认忘记',async()=>{
  const p=S.prefs[i];await api('forget',{key:p.id,course:p.course_id});await actions.settings()
})
actions.grants=async()=>{
  const grants=await api('grants')
  const s=scope()
  popup('工具连接',`<p>允许本机 MCP 客户端在限定范围内读取资料。连接一小时有效，随时可以撤销。</p>
  ${grants.map(g=>`<p>${esc(g.id.slice(0,8))} · ${new Date(g.expires).toLocaleTimeString('zh-CN')} 到期 ${btn('revoke','撤销','X',g.id)}</p>`).join('')}
  ${['selection','course','document'].includes(s.mode)?`<form id="grant"><p>授权范围　${esc(scopeName(s))}</p>
  <label class="choice"><input type="checkbox" name="write">同时允许收件、提交待批阅提案</label><footer>${submit('确认授权一小时')}</footer></form>`:empty('打开一份资料或选择具体范围后，可以新建连接。')}`)
}
forms.grant=async d=>{
  const r=await api('grant',{scope:scopeCheck(scope()),write:!!d.write})
  popup('本机 MCP 配置',`<pre>${esc(JSON.stringify(r.config,null,2))}</pre><footer>${btn('revoke','撤销','X',r.id)}</footer>`)
}
actions.revoke=id=>confirmAction('撤销这个连接？','连接提交的待批阅提案也将取消。','确认撤销',async()=>{await api('revoke',{id});await actions.grants()})
actions.sample=()=>{
  popup('用样本查找',`<p>在${esc(scopeName())}中查找相似画面或声音。本机临时处理，最多 48 MiB。</p>
  <form id="similar"><input required type="file" name="file" aria-label="选择查找样本" accept="image/png,image/jpeg,video/mp4,audio/*">
  <figure id="sampleFigure" hidden><img alt="拖动可仅用选区查找"><span class="rect" hidden></span></figure>
  <p id="sampleHint" hidden>在图上拖动，限定用来查找的区域。</p><footer>${submit('查找相似内容')}</footer></form>`)
  const f=$('#similar')
  f.elements.file.onchange=()=>{
    const file=f.elements.file.files[0],fig=$('#sampleFigure')
    delete f.dataset.box
    fig.querySelector('.rect').hidden=true;fig.hidden=$('#sampleHint').hidden=!file?.type.startsWith('image/')
    if(fig.hidden)return
    const url=URL.createObjectURL(file),img=fig.querySelector('img')
    img.onload=img.onerror=()=>URL.revokeObjectURL(url)
    img.src=url;drawBox(fig,rect=>f.dataset.box=JSON.stringify(rect))
  }
}
forms.similar=async(_,f)=>{
  const d=new FormData(f);d.append('scope',JSON.stringify(scopeCheck(scope())))
  if(f.dataset.box)d.append('box',f.dataset.box)
  const r=await api('related',d)
  modal.close();S.query='';S.results={...r,route:'样本比对 · 相似度为估计值'};render()
}
