'use strict'
const $ = q => document.querySelector(q)
const $$ = q => [...document.querySelectorAll(q)]
const esc = s => String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const icon = (n,size=19) => `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">${icons[n]||''}</svg>`
const btn = (act,label,pic='',v='',cls='') => `<button type="button" class="${cls}" data-act="${act}" data-v="${esc(v)}">${pic?icon(pic):''}${esc(label)}</button>`
const ib = (act,label,pic,v='',cls='')=>`<button type="button" class="ib ${cls}" aria-label="${esc(label)}" title="${esc(label)}" data-act="${act}" data-v="${esc(v)}">${icon(pic)}</button>`
const submit = (label,cls='primary')=>`<button class="${cls}" type="submit">${esc(label)}${icon('ArrowRight',17)}</button>`
const field = (name,title,value='',max=200,extra='')=>`<label>${esc(title)}<input name="${name}" value="${esc(value)}" maxlength="${max}" required ${extra}></label>`
const area = (name,title,value='',max=1500,rows=4)=>`<label>${esc(title)}<textarea rows="${rows}" maxlength="${max}" name="${name}" required>${esc(value)}</textarea></label>`
const brand = '<span class="brand"><img width="35" height="30" src="/ui/mark.svg" alt="">知页</span>'
const actions={}, forms={}
const page=$('#page'), modal=$('#modal'), menu=$('#menu'), side=$('#pi'), tool=$('#selection')
const mobile=()=>matchMedia('(max-width: 820px)').matches
const role=()=>S.me.user_role
const teacher=()=>role()==='teacher', personal=()=>role()==='personal'
const mine=d=>d.owner_id===S.me.id
const docById=i=>S.docs.find(d=>d.id===+i)
const courseById=i=>S.courses.find(c=>c.id===+i)
const enrolled=c=>!!(c?.joined || c?.teacher_id===S.me.id)
const currentCourse=()=>courseById(S.doc?.course_id||S.course)
const pointer=d=>({id:d.id,rev:d.rev,stamp:d.stamp})
const rid=()=>crypto.randomUUID()
const empty=t=>`<p class="empty">${esc(t)}</p>`
const navBack=label=>btn('back',label,'ArrowLeft','','back')
const today=(ms,year=false)=>new Intl.DateTimeFormat('zh-CN',{...(year?{year:'numeric'}:{}),month:'long',day:'numeric'}).format(ms)
const S={}
let icons, loading=false, toastTimer, focusMenu, lastFocus
function reset(){
  Object.keys(S).forEach(k=>delete S[k])
  Object.assign(S,{view:'home',course:null,filter:'',doc:null,query:'',results:null,scope:null,picker:[],pending:[],selection:null,pi:null,open:false,undo:null})
  side.hidden=true; side.innerHTML=''; page.inert=false; tool.hidden=true
  $('#shell').className=''; $('#notice').hidden=true
  modal.close(); modal.innerHTML=''; menu.hidePopover(); menu.innerHTML=''
}
function toast(text){
  const n=$('#notice')
  clearTimeout(toastTimer)
  n.hidden=false;n.textContent=text
  toastTimer=setTimeout(()=>n.hidden=true,4400)
}
async function api(op,data={}){
  const file=data instanceof FormData
  const res=await fetch(file?'/'+op:'/api/'+op,{method:'POST',headers:{'X-Zhiye':'2',...(!file?{'Content-Type':'application/json'}:{})},body:file?data:JSON.stringify(data)})
  const result=await res.json()
  if(!res.ok){
    if(res.status===401 && S.me){reset();login()}
    throw Object.assign(new Error(result.error||'未能完成，请重试。'),{status:res.status})
  }
  return result.data
}
async function task(fn,msg='正在处理…'){
  if(loading)return
  loading=true;document.body.setAttribute('aria-busy','true')
  const bar=$('#wait'),timer=setTimeout(()=>{bar.textContent=msg;bar.hidden=false},350)
  const form=modal.open?modal.querySelector('form'):null
  if(form){form.setAttribute('aria-busy','true');$('dialog .error').textContent=''}
  try{await fn()}catch(e){
    const reason=e.status?e.message:'连接中断，请确认知页已启动后重试。'
    if(!e.status)console.error(e)
    if(modal.open && $('dialog .error'))$('dialog .error').textContent=reason
    else toast(reason)
  }finally{
    clearTimeout(timer);bar.hidden=true;loading=false;document.body.removeAttribute('aria-busy')
    if(form)form.removeAttribute('aria-busy')
  }
}
async function refresh(){
  const h=await api('home')
  if(S.me && S.me.id!==h.me.id){reset();Object.assign(S,h);render();throw Object.assign(new Error('账号已切换。'),{status:409})}
  Object.assign(S,h)
}
function popup(title,content,wide=false){
  menu.hidePopover()
  modal.className=wide?'wide':''
  modal.innerHTML=`<header><h2 id="dialogTitle">${esc(title)}</h2>${ib('dismiss','关闭','X')}</header>${content}<p class="error" role="alert"></p>`
  modal.showModal(); modal.scrollTop=0
  const el=modal.querySelector('[autofocus],input:not([type=hidden]):not([type=checkbox]),textarea')
  if(el && !el.readOnly)el.focus()
}
let applyDialog
function confirmAction(title,detail,label,fn,extra=''){
  applyDialog=fn
  popup(title,`<p>${esc(detail)}</p>${extra}<footer>${btn('dismiss','取消')}${btn('confirm',label,'','','primary')}</footer>`)
}
actions.confirm=()=>applyDialog()
actions.dismiss=()=>modal.close()
modal.addEventListener('click',e=>{
  if(e.target===modal){const a=modal.getBoundingClientRect();if(e.clientX<a.left||e.clientX>a.right||e.clientY<a.top||e.clientY>a.bottom)modal.close()}
})
modal.addEventListener('cancel',e=>{if(loading)e.preventDefault()})
function flyout(el,html){
  focusMenu=el
  menu.innerHTML=html
  const r=el.getBoundingClientRect()
  menu.showPopover()
  menu.style.left=Math.max(10,Math.min(innerWidth-menu.offsetWidth-10,r.right-menu.offsetWidth))+'px'
  menu.style.top=Math.max(8,Math.min(innerHeight-menu.offsetHeight-8,r.bottom+6))+'px'
  menu.querySelector('button')?.focus({preventScroll:true})
}
menu.onkeydown=e=>{
  if(e.key==='Escape'){menu.hidePopover();focusMenu?.focus();e.preventDefault();return}
  const b=$$('#menu button'),idx=b.indexOf(document.activeElement)
  if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();b[(idx+(e.key==='ArrowDown'?1:-1)+b.length)%b.length]?.focus()}
}
document.addEventListener('click',e=>{
  const el=e.target.closest('[data-act]')
  if(!el)return
  const {act,v}=el.dataset
  if(menu.contains(el))menu.hidePopover()
  if(act==='piClose'||act==='stopPlan'){actions[act]();return}
  if(actions[act])task(()=>actions[act](v,el),el.dataset.busy)
})
document.addEventListener('submit',e=>{
  e.preventDefault()
  const f=e.target
  const d=Object.fromEntries(new FormData(f))
  if(forms[f.id])task(()=>forms[f.id](d,f,e.submitter),f.dataset.busy)
})
document.addEventListener('keydown',e=>{
  if(e.isComposing||modal.open||menu.matches(':popover-open')||e.defaultPrevented)return
  if(e.key==='Escape'){
    if(!tool.hidden){clearSelection();return}
    if(S.open){closePi();return}
    if(loading)return
    if(S.doc||S.results||S.view!=='home')task(actions.back)
    else document.activeElement.blur()
  }
  if(!S.me||loading)return
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();actions.searchFocus()}
  if(e.altKey&&e.key.toLowerCase()==='i'){e.preventDefault();actions.piToggle()}
})
function contextReset(){
  clearSelection()
  S.pi=null;S.open=false;S.scope=null
  side.hidden=true;side.innerHTML='';page.inert=false
  $('#shell').className=''
}
function navigate(view='home',course=null){
  contextReset()
  Object.assign(S,{view,course,filter:'',results:null,query:'',doc:null,sourceBack:null})
  render()
}
function render(){
  menu.hidePopover();tool.hidden=true
  document.title=(S.doc?.title||({live:'现场验收',home:'书桌',course:courseById(S.course)?.title,catalog:'课程',inbox:'收件',notes:'笔记'}[S.view]))+' · 知页'
  page.innerHTML=S.doc?reader():desk()
  page.className=S.doc?'reading':S.view
  window.scrollTo(0,0);drawRiver()
  if(S.doc)bindReader()
  else if(S.view==='live')$('.chapters [aria-current]')?.scrollIntoView({block:'nearest',inline:'center'})
  else bindDesk()
  const title=page.querySelector('h1')
  if(title){title.tabIndex=-1;title.focus({preventScroll:true})}
  syncPi()
}
actions.back=async()=>{
  if(S.sourceBack){const back=S.sourceBack;S.sourceBack=null;await restoreSource(back);return}
  if(S.doc){
    if(S.view==='live'){if(S.lab.n===6)await chapter(6);else{contextReset();S.doc=null;render()}return}
    const y=S.returnY;S.doc=null;S.scope=S.outerScope;S.pi=null;S.open=false
    clearSelection()
    render();window.scrollTo(0,y||0)
    if(S.fromRow)document.getElementById(S.fromRow)?.focus({preventScroll:true})
  }else if(S.results){
    S.results=null;S.query='';render()
  }else if(S.view==='course')navigate('catalog')
  else navigate()
}
actions.home=async()=>{await refresh();navigate()}
actions.logout=async()=>{await api('logout');reset();login()}
