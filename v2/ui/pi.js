'use strict'
const actionNames={search:'查找',read_evidence:'核对出处',list_documents:'列出资料',inspect_region:'核对原文'}
const transcript=events=>events?.length?`<details class="events"><summary>核对过程 · ${events.length} 步</summary>${events.map(e=>`<p>${actionNames[e.name]||esc(e.name)}　${e.count} 项</p>`).join('')}</details>`:''
function newPi(options={}){
  const p={scope:scope(),intent:'',result:null,review:null,...options}
  if(p.selection){
    p.scope=defaultScope()
    p.intent=p.edit&&enrolled(currentCourse())?'对照本课讲义，帮我改准确':p.edit?'改为 ':''
    p.lecture=p.edit&&enrolled(currentCourse())
  }
  return p
}
function openPi(options){
  $('#notice').hidden=true
  lastFocus=document.activeElement
  if(options||!S.pi)S.pi=newPi(options)
  S.open=true;syncPi()
  if(!S.pi.review&&!S.pi.result)$('#prompt')?.focus()
}
function closePi(){
  S.open=false;syncPi()
  if(lastFocus?.isConnected)lastFocus.focus({preventScroll:true})
  else $('.piKey')?.focus({preventScroll:true})
}
actions.piClose=closePi
actions.piToggle=()=>S.open?closePi():openPi()
actions.piNew=()=>{clearSelection();openPi({})}
function syncPi(){
  const p=S.pi,open=!!(p&&S.open)
  page.inert=open&&mobile()
  side.hidden=!open
  $('#shell').classList.toggle('split',open)
  if(!open)return
  const r=p.result,review=p.review
  side.innerHTML=`<header><span class="letter">Pi</span>
    ${p.selection?`<span class="scopeLabel">${p.edit?'修改选句':'问这句话'}</span>`:btn('scope',scopeName(p.scope),'ChevronDown','','piScope')}
    ${ib('piMore','Pi 选项','MoreHorizontal')}${ib('piClose','收起 Pi','X')}</header>
    <div id="conversation">
    ${review?comparison(review):`
    ${p.selection?`<blockquote>${esc(p.selection.quote)}</blockquote>`:''}
    ${p.question?`<p class="question">${esc(p.question)}</p>`:''}
    ${p.thinking?`<p role="status" class="thinking">${esc(p.thinking)}</p>${p.plan?btn('stopPlan','停止后续步骤','X'):''}`:r?response(r):piIntro(p)}
    ${p.error?`<p class="error">${esc(p.error)}</p>`:''}`}
    </div>
    ${review?`<footer>${btn('reject','退回')}${btn('approve','采用修改','Check','','primary')}</footer>`:`<form id="ask" data-busy="Pi 正在核对…">
    <textarea id="prompt" name="intent" rows="2" maxlength="900" required placeholder="${p.edit?'告诉 Pi 如何修改…':r?'继续追问…':'想了解什么？'}" aria-label="告诉 Pi">${esc(p.intent)}</textarea>
    <div>${btn('piOptions',p.local?'本机生成':'查证原文','ChevronDown','','piMode')}<button type="submit" class="ib" aria-label="发送给 Pi" ${p.thinking?'disabled':''}>${icon('ArrowUp')}</button></div></form>`}`
  const q=$('#prompt')
  if(q){
    q.oninput=()=>{p.intent=q.value}
    q.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();q.form.requestSubmit()}}
  }
  $$('#conversation .checkline input').forEach(box=>box.onchange=()=>{
    const lines=r.answer.split('\n')
    lines[+box.dataset.line]=lines[+box.dataset.line].replace(/^- \[[ x]\]/,box.checked?'- [x]':'- [ ]')
    r.answer=lines.join('\n')
  })
}
matchMedia('(max-width: 820px)').addEventListener('change',()=>{page.inert=!!S.open&&mobile()})
function piIntro(p){
  if(p.selection)return `<p>${p.edit?(p.lecture?'将用本课讲义核对这句话。':'只修改选中的内容。')+' 先看建议，再决定是否采用。':'提问会限定在当前资料内。'}</p>
  ${p.edit?btn('directEdit','自己指定改法','Pencil','','footlink'):''}`
  return `<h2>从哪里读起？</h2><p class="quiet">我会在上方范围里核对原文，附上可以打开的出处。</p>
  ${personal()?btn('sampleAsk','整理成复习清单','ListChecks','','example'):btn('sampleAsk','有哪些资料？','Library','','example')}
  ${btn('history','最近的对话','Clock3','','example')}`
}
actions.sampleAsk=()=>{const q=$('#prompt');q.value=personal()?'把「」整理成复习清单':'有哪些资料？';S.pi.intent=q.value;q.focus();if(personal())q.setSelectionRange(2,2)}
actions.directEdit=()=>{S.pi.intent='改为 ';S.pi.local=false;syncPi();$('#prompt').focus()}
actions.piMore=(_,el)=>flyout(el,btn('piNew','新对话','Plus')+btn('history','本范围记录','Clock3')+btn('pending','待批阅','FilePenLine')+btn('web','公开搜索','Globe')+btn('settings','设置与偏好','Settings'))
actions.piOptions=(_,el)=>flyout(el,btn('mode','查证原文','Quote','evidence')+btn('mode','本机生成','Laptop','local')+(S.pi.selection?'':btn('plan','多步核对','ListChecks'))+btn('web','公开搜索','Globe'))
actions.mode=v=>{S.pi.local=v==='local';syncPi();$('#prompt').focus()}
function response(r){
  const refs=r.sources||[]
  const body=r.answer||r.notice||'未找到可核对的原文。'
  const rendered=r.product?body.split('\n').map((line,i)=>/^- \[[ x]\]/.test(line)?`<label class="checkline"><input type="checkbox" data-line="${i}" ${line.startsWith('- [x]')?'checked':''}>${esc(line.slice(6))}</label>`:esc(line)).join('\n'):esc(body)
  return `<p class="quiet">${esc(r.engine)}${r.semantic?' · 语义检索':''}</p>
    ${r.product?`<h3>${esc(r.product)}</h3>`:''}
    ${r.engine==='原文摘录'&&refs.length?'':`<div class="answer">${rendered}</div>`}
    ${r.notice&&r.notice!==body?`<p class="quiet">${esc(r.notice)}</p>`:''}
    ${S.pi.edit&&refs.some(h=>h.visibility==='course')?btn('extract','从讲义摘一句替换','Quote','','primary'):''}
    ${S.pi.edit?`<details class="options"><summary>其他改法</summary>${r.request?btn('generate','核对发送内容并生成建议','ArrowUpRight'):''}${btn('localRetry','用本机生成建议','Laptop')}${btn('directEdit','自己指定改法','Pencil')}</details>`:r.request?btn('generate','核对发送内容后生成','ArrowUpRight'):''}
    ${r.product?`<div class="quick">${btn('draft','存为笔记','NotebookPen')}${btn('refine','整理片段','ListChecks')}</div>`:''}
    ${refs.map((h,i)=>reference(h,i,'citation')).join('')}
    ${transcript(r.events)}`
}
forms.ask=d=>ask(d.intent)
actions.localRetry=()=>{S.pi.local=true;return ask(S.pi.question)}
async function ask(intent){
  intent=intent.trim()
  if(!intent)return
  if(!S.open)openPi({})
  const p=S.pi
  const data={intent,scope:scopeCheck(p.scope),request_id:rid(),local:!!p.local,usePrefs:S.usePrefs!==false}
  if(p.edit)data.anchor={...pointer(S.doc),...p.selection}
  else if(p.selection)data.intent='「'+p.selection.quote+'」 '+intent
  else if(p.result?.turn)data.previous=p.result.turn
  p.thinking='正在核对原文…';p.question=intent;p.intent='';p.error='';syncPi()
  try{
    const result=await api('ask',data)
    p.result=result
    if(result.proposal){
      p.review=await api('preview',{id:result.proposal})
      await refresh()
    }
  }catch(e){
    p.intent=intent;p.error=e.status?e.message:'暂时无法连接，请重试。'
    if(!e.status)throw e
    if(e.status===409||e.status===403)p.result=null
    if(!p.result&&p.local)p.local=false
  }finally{p.thinking='';syncPi()}
}
function comparison(r){
  return `<div class="kicker">${esc(docById(r.target)?.title)}　/　第 ${r.rev} 版</div>
  <h2>只改这一句</h2>
  <section class="compare"><small>原句</small><p>${esc(r.before)}</p>
  <small>${r.intent==='引用讲义原句'?'Pi 查证 · 原句摘用':r.sources.length?'建议':'指定替换'}</small><p>${esc(r.after)}</p></section>
  <p class="quiet">${r.sources.length?'核对引用后再采用，原文尚未改变。':'按你的文字替换，未附引用。原文尚未改变。'}</p>
  ${r.sources.map((h,i)=>reference(h,i,'citation')).join('')}`
}
actions.citation=async i=>{
  const ref=(S.pi.review||S.pi.result).sources[+i]
  try{await openDoc(ref,ref,null,true)}
  catch(e){if(e.status===403||e.status===409){await refresh();navigate()}throw e}
}
actions.preview=async id=>{
  const review=await api('preview',{id})
  modal.close()
  if(S.doc?.id!==review.target)await openDoc(docById(review.target))
  openPi({review})
}
actions.pending=async()=>{
  await refresh()
  popup('待批阅',S.pending.map(x=>btn('preview',docById(x.target_id)?.title||'查看提案','FilePenLine',x.id,'example')).join('')||empty('没有待批阅的建议。'))
}
async function decide(op){
  const p=S.pi.review
  try{
    const res=await api(op,{id:p.id,ticket:p.ticket})
    S.undo=op==='approve'?{id:p.id,ticket:p.ticket,target:p.target,rev:res.rev}:null
    contextReset();await reread()
    toast(op==='approve'?'已更新为第 '+res.rev+' 版。':'已退回，原文保持不变。')
  }catch(e){
    if(e.status===403||e.status===409){contextReset();await refresh();navigate()}
    throw e
  }
}
actions.approve=()=>decide('approve')
actions.reject=()=>decide('reject')
actions.undo=async()=>{
  const {id,ticket}=S.undo
  const res=await api('undo',{id,ticket})
  S.undo=null;contextReset();await reread();toast('已恢复原句 · 第 '+res.rev+' 版。')
}
actions.history=async()=>{
  const s=scopeCheck(S.pi.scope)
  S.turns=await api('history',{scope:s})
  popup('本范围的记录',S.turns.map((t,i)=>btn('turn',t.question,'MessageSquare',i,'example')).join('')||empty('本范围没有可用的历史记录。'))
}
actions.turn=i=>{
  modal.close()
  const t=S.turns[i]
  openPi({scope:S.pi.scope,question:t.question,result:t.result})
}
function consent(request,op,done){
  const {id,to,budget,ttl,content,purpose}=request
  applyDialog=async allow=>{
    if(op==='advance'&&allow){modal.close();return runPlan(id)}
    const result=await api(op,{id,allow})
    modal.close()
    if(allow)await done(result)
    else {if(op==='resource')delete S.pi.result.request;syncPi();toast('已取消，没有发送。')}
  }
  popup('确认本次请求',`<h3>${esc(to)}</h3><p>${esc(purpose)}</p><p class="quiet">${esc(budget)} ${esc(ttl)}</p>
  <pre>${esc(content)}</pre><p class="quiet">请核对全部内容。不要向外部服务发送个人信息或私人笔记。</p>
  <footer>${btn('deny','不允许')}${btn('allow','仅允许本次','Check','','primary')}</footer>`,true)
}
actions.allow=()=>applyDialog(true)
actions.deny=()=>applyDialog(false)
actions.generate=()=>consent(S.pi.result.request,'resource',async r=>{
  const p=S.pi
  p.result={...r,turn:p.result.turn}
  if(r.proposal){p.review=await api('preview',{id:r.proposal});await refresh()}
  syncPi()
})
actions.draft=()=>{
  const r=S.pi.result
  popup('保存成果',`<form id="draft">${field('title','标题',r.product,180)}${area('body','正文 · 保留引用编号',r.answer,12000,10)}
  <footer>${submit('保存到私人笔记')}</footer></form>`,true)
}
forms.draft=async d=>{
  const r=await api('save_draft',{...d,turn:S.pi.result.turn});modal.close();await refresh()
  await openDoc(docById(r.id))
}
actions.refine=()=>{
  const r=S.pi.result
  popup('选择要整理的原文',`<form id="refine"><div class="checks">${r.sources.map((s,i)=>`<label><input type="checkbox" name="indices" value="${i}">${esc(s.body)}</label>`).join('')}</div>
    <label>整理为<select name="form"><option>待办</option><option>摘录</option><option>自测卡片</option></select></label>
    <p class="quiet">私人资料只在本机整理。</p><footer>${submit('核对本次内容')}</footer></form>`)
}
forms.refine=async(d,f)=>{
  const req=await api('prepare_refine',{turn:S.pi.result.turn,indices:new FormData(f).getAll('indices').map(Number),form:d.form,engine:'local'})
  consent(req,'refine',r=>{S.pi.result=r;syncPi()})
}
actions.plan=async()=>{
  const p=S.pi
  if(!p.intent.trim())return toast('先在输入栏写下要核对的问题。')
  const req=await api('plan',{scope:p.scope,intent:p.intent,local:!!p.local||personal()})
  consent(req,'advance')
}
actions.stopPlan=()=>{if(S.pi)S.pi.stop=true}
async function runPlan(id){
  const p=S.pi
  p.plan=true;p.stop=false;p.thinking='准备核对…';syncPi()
  try{
    for(let step=0;step<=4;step++){
      const r=await api('advance',{id,allow:!p.stop,step})
      if(r.cancelled)break
      if(r.done){p.question=p.intent;p.intent='';p.result=r.result;break}
      p.thinking='第 '+r.step+' 步 · '+actionNames[r.event.name]+'　'+r.event.count+' 项'
      syncPi()
    }
  }finally{p.thinking='';p.plan=false;syncPi()}
}
actions.web=()=>popup('公开搜索',`<p>只使用下方另行输入的公开关键词。确认前不会发送。</p><form id="web">${field('query','公开关键词','',160,'autocomplete="off"')}<footer>${submit('查看发送内容')}</footer></form>`)
forms.web=async d=>consent(await api('web_prepare',d),'web_submit',r=>{
  popup('公开搜索',`<p>${esc(r.notice)}</p>${r.links.map(x=>`<p><a target="_blank" rel="noopener noreferrer" href="${esc(x.url)}">${esc(x.title)}</a><br>${esc(x.snippet)}</p>`).join('')}`)
})


actions.extract=()=>{
  const p=S.pi,r=p.result
  p.sentences=[]
  for(const h of r.sources.filter(h=>h.visibility==='course')){
    const clean=h.body.replace(/\s+/g,' ').trim()
    for(const m of clean.matchAll(/[^。！？]+[。！？]/g)){
      const sentence=m[0].trim()
      p.sentences.push({turn:r.turn,eid:h.eid,sentence,loc:h.loc})
    }
  }
  popup('摘用一句讲义原文',`<p class="quiet">由你挑选替换句，保留出处。确认采用前不会改动笔记。</p>${p.sentences.map((s,i)=>`<button class="annotation" data-act="excerpt" data-v="${i}"><small>${esc(s.loc)}</small>${esc(s.sentence)}</button>`).join('')||empty('没有找到完整的句子。')}`,true)
}
actions.excerpt=async i=>{
  const p=S.pi,excerpt=p.sentences[i]
  const r=await api('ask',{request_id:rid(),anchor:{...pointer(S.doc),...p.selection},excerpt})
  p.review=await api('preview',{id:r.proposal})
  await refresh();modal.close();syncPi()
}
