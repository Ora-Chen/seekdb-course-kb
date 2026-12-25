'use strict'
const fileURL=d=>`/file/${d.id}/${d.rev}/${d.stamp}`
const pageURL=(d,n)=>`/page/${d.id}/${d.rev}/${d.stamp}/${n}`
const timed=d=>['audio','video'].includes(d.kind)
const canEdit=d=>mine(d)&&d.kind==='note'&&d.visibility==='personal'
const clock=t=>[Math.floor(t/60),Math.floor(t%60)].map(x=>String(x).padStart(2,'0')).join(':')
const pos=r=>r?.seek??r?.t0
const tracks={text:'文字索引',parse:'正文提取',extra:'补充读取',media:'音视频检查',speech:'语音转写',sound:'声音事件',visual:'画面',ocr:'图中文字'}
const states={ready:'就绪',queued:'等待中',failed:'未完成',running:'处理中',partial:'部分完成'}
function reference(h,i,act){
  const via=h.via?.join(' · ')||''
  const meta=[h.course_name,sourceName(h),'第 '+h.rev+' 版',h.loc,via].filter(Boolean).join(' · ')
  return `<button class="ref" data-act="${act}" data-v="${i}" id="${act}-${i}">
  <span class="refNo">${String(i+1).padStart(2,'0')}</span>
  <span><strong>${esc(h.title)}</strong><small>${esc(meta)}</small>
  ${h.body?`<span class="snippet">${esc(h.body.slice(0,480))}</span>`:''}</span>${icon('ArrowUpRight',16)}</button>`
}
actions.read=(i,el)=>openDoc(docById(i),null,el)
async function openDoc(item,at=null,el=null,source=false){
  const doc=await api('read',pointer(item))
  if(!source){
    if(!S.doc){S.returnY=scrollY;S.outerScope=S.scope;S.fromRow=el?.id}
    S.sourceBack=null
    contextReset()
  }else{
    if(!S.sourceBack)S.sourceBack={doc:S.doc&&pointer(S.doc),at:S.at,scroll:scrollY,scope:S.scope,selection:S.selection}
    S.open=false
  }
  S.doc=doc;S.at=at;S.selection=null
  render()
}
async function restoreSource(back){
  S.doc=back.doc?await api('read',back.doc):null
  S.selection=back.selection;S.at=back.at;S.scope=back.scope;S.open=!!S.pi
  render();window.scrollTo(0,back.scroll)
}
async function reread(at=null){
  await refresh()
  const current=docById(S.doc.id)
  if(!current){navigate();return}
  S.doc=await api('read',pointer(current));S.at=at;S.selection=null
  render()
}
function reader(){
  const d=S.doc
  const back=S.sourceBack?(S.pi?'返回批阅':'返回笔记'):S.view==='live'?'返回验收':S.results?'查找结果':S.course?courseById(S.course)?.title:'返回列表'
  const pending=S.pending.find(x=>x.target_id===d.id)
  return topBar(back)+`<article class="paper ${timed(d)||['image','pdf'].includes(d.kind)?'visual':''}">
    <div class="kicker">${esc([d.course_name,sourceName(d),'第 '+d.rev+' 版'].filter(Boolean).join('　 /　 '))}</div>
    <h1>${esc(d.title)}</h1>
    <div class="byline"><time>${today(d.updated,true)}</time>${canEdit(d)?btn('editNote','编辑','Pencil'):''}
    ${d.annotations.length?btn('annotations',d.annotations.length+' 条批注','MessageSquare'):''}
    ${pending&&!S.sourceBack?btn('preview','查看建议','FilePenLine',pending.id):''}</div>
    ${S.undo?.target===d.id&&S.undo.rev===d.rev?`<div class="saved">已采用修改 · 第 ${d.rev} 版 ${btn('undo','撤销','RotateCw')}</div>`:''}
    ${original(d)}
    ${d.origins?.length?`<h3>引用原件</h3>${d.origins.map((h,i)=>reference(h,i,'origin')).join('')}`:d.origins?empty('来源已变化，无法直接定位。'):''}
    ${d.annotations.length?`<section id="notes"><h3>批注</h3>${d.annotations.map((n,i)=>`<button class="annotation" data-act="locateNote" data-v="${i}"><small>${esc(selectorName(n.selector))}</small>${esc(n.body)}</button>`).join('')}</section>`:''}
    <div class="endnote">${d.body?'<span>选中文字，可提问、批注或修改自己的笔记。</span>':''}${btn('docInfo','原件与处理状态','Info')}</div>
  </article>`
}
actions.origin=i=>openDoc(S.doc.origins[i],S.doc.origins[i],null,true)
function original(d){
  if(d.body!=null)return '<div id="text" tabindex="0" aria-label="正文"></div>'
  if(d.kind==='pdf'||d.kind==='image'){
    const pdf=d.kind==='pdf',n=S.at?.page||1
    const pages=pdf?Math.max(...d.chunks.map(c=>c.page||1),n):1
    return `<div class="paperTools">${pdf?`<div>${ib('turnPage','上一页','ChevronLeft',-1)}${btn('pageNum','第 '+n+' 页') }${ib('turnPage','下一页','ChevronRight',1)}</div>`:''}
    ${btn('region','框选批注','ScanSearch')}</div>
    <figure id="figure"><img id="original" alt="${esc(d.title)} · 第 ${n} 页" src="${pdf?pageURL(d,n):fileURL(d)}"><span class="rect" hidden></span></figure>
    ${S.at?.body?`<blockquote>${esc(S.at.body)}</blockquote>`:''}
    ${d.chunks.length?`<details><summary>${pdf?'已提取 '+pages+' 页内的文字':'图中线索'}</summary>${locations(d)}</details>`:''}`
  }
  if(timed(d)){
    return `<${d.kind} id="player" controls preload="metadata" src="${fileURL(d)}"></${d.kind}>
    <div class="paperTools"><span id="elapsed">00:00</span>${btn('timeNote','标记时间段','Clock3')}</div>
    <div class="timeline">${locations(d)}</div>`
  }
  return locations(d)||empty(d.note||'尚无可读内容。可从资料操作中下载原件。')
}
function locations(d){
  return d.chunks.map((x,i)=>[x,i]).sort(([a],[b])=>(a.t0||0)-(b.t0||0)).map(([x,i])=>`<button class="locator" data-act="locate" data-v="${i}" ${S.at?.eid===x.id?'aria-current="true"':''}><small>${esc(x.loc)}</small>${esc(x.body)}</button>`).join('')
}
function bindReader(){
  const d=S.doc,a=S.at
  if($('#text')){
    $('#text').textContent=d.body
    if(a?.start!=null)paintText(a)
    else if(a?.loc&&a.eid){
      const line=+a.loc.match(/\d+/)?.[0],prefix=d.body.split('\n').slice(0,line-1).join('\n')
      const idx=d.body.indexOf(a.body,prefix.length)
      if(idx>=0)paintText({start:[...d.body.slice(0,idx)].length,end:[...d.body.slice(0,idx+a.body.length)].length})
    }
    if(S.selection?.kind==='text')paintText(S.selection,false)
  }
  if($('#original')){
    $('#original').onerror=()=>toast('无法打开这一页，请检查页码或授权。')
    if(a?.rect)showRect($('#figure'),a.rect)
  }
  const media=$('#player')
  if(media){
    media.onloadedmetadata=()=>{media.currentTime=a?.kind==='time'?a.start/1000:pos(a)??0}
    media.ontimeupdate=()=>{
      $('#elapsed').textContent=clock(media.currentTime)+' / '+clock(media.duration||0)
      for(const el of $$('.timeline .locator')){
        const x=d.chunks[+el.dataset.v]
        if(x.t0!=null&&media.currentTime>=x.t0&&media.currentTime<x.t1)el.setAttribute('aria-current','true')
        else el.removeAttribute('aria-current')
      }
    }
    media.onerror=()=>toast('当前浏览器无法播放，请下载原件核对。')
  }
}
function paintText(a,scroll=true){
  const t=$('#text'),body=S.doc.body
  const start=[...body].slice(0,a.start).join(''),quote=[...body].slice(a.start,a.end).join('')
  const m=document.createElement('mark')
  m.textContent=quote
  t.replaceChildren(start,m,body.slice(start.length+quote.length))
  if(scroll)m.scrollIntoView({block:'center'})
}
function clearSelection(){
  tool.hidden=true;S.selection=null
  if($('#text mark'))$('#text').textContent=S.doc.body
  window.getSelection().removeAllRanges()
}
function detectSelection(){
  const body=$('#text'),sel=window.getSelection()
  if(!body||modal.open||!sel.rangeCount||sel.isCollapsed||!body.contains(sel.anchorNode)||!body.contains(sel.focusNode)){
    tool.hidden=true;return
  }
  const range=sel.getRangeAt(0),pre=range.cloneRange()
  pre.selectNodeContents(body);pre.setEnd(range.startContainer,range.startOffset)
  const str=range.toString(),quote=str.trim()
  if(!quote||[...quote].length>3000){tool.hidden=true;return}
  const start=[...pre.toString()].length+[...str.slice(0,str.indexOf(quote))].length
  S.selection={kind:'text',start,end:start+[...quote].length,quote}
  placeSelection(range.getBoundingClientRect())
}
function placeSelection(b){
  tool.innerHTML=btn('selectedAsk','问 Pi')+(canEdit(S.doc)?btn('selectedEdit','修改这里'): '')+btn('comment','批注')
  tool.hidden=false
  tool.style.left=Math.max(6,Math.min(innerWidth-tool.offsetWidth-6,b.left+(b.width-tool.offsetWidth)/2))+'px'
  tool.style.top=(b.top>78?b.top-tool.offsetHeight-10:b.bottom+8)+'px'
}
document.onselectionchange=()=>{if(!tool.contains(document.activeElement))detectSelection()}
tool.onpointerdown=e=>e.preventDefault()
document.addEventListener('keydown',e=>{
  if(tool.hidden||e.key!=='Tab'||e.shiftKey||tool.contains(document.activeElement))return
  e.preventDefault();tool.querySelector('button').focus()
})
window.addEventListener('scroll',()=>{if(!tool.hidden&&!tool.contains(document.activeElement))detectSelection()},{passive:true})
function selectForPi(edit){
  const sel=S.selection
  tool.hidden=true
  paintText(sel,false)
  openPi({selection:sel,edit})
}
actions.selectedAsk=()=>selectForPi(false)
actions.selectedEdit=()=>selectForPi(true)
actions.comment=()=>{
  tool.hidden=true
  popup('留下批注',`<blockquote>${esc(selectorName(S.selection))}</blockquote><form id="annotation">${area('body','仅自己可见')}<footer>${submit('保存批注')}</footer></form>`)
}
function selectorName(sel){
  if(sel.kind==='text')return sel.quote
  if(sel.kind==='region')return '第 '+sel.page+' 页 · 圈选区域'
  return clock(sel.start/1000)+' – '+clock(sel.end/1000)
}
forms.annotation=async d=>{
  const selector=S.selection
  if(selector.kind==='time')Object.assign(selector,{start:Math.round(d.start*1000),end:Math.round(d.end*1000)})
  await api('annotate',{...pointer(S.doc),selector,body:d.body})
  modal.close();await reread(selector);toast('批注已保存。')
}
actions.annotations=()=>$('#notes').scrollIntoView()
actions.locateNote=i=>{
  S.at=S.doc.annotations[i].selector
  render()
}
actions.locate=i=>{
  const ch=S.doc.chunks[i]
  if($('#player')){$('#player').currentTime=+ch.t0;$('#player').scrollIntoView({block:'center'});return}
  S.at={...ch,eid:ch.id};render()
}
actions.timeNote=()=>{
  const p=$('#player');p.pause()
  const dur=p.duration,start=Math.max(0,Math.min(p.currentTime,dur-1))
  if(!Number.isFinite(dur))return toast('请等待媒体加载。')
  S.selection={kind:'time'}
  popup('时间批注',`<form id="annotation">${field('start','从第几秒开始',start.toFixed(3),12,'type="number" min="0" step=".001"')}${field('end','到第几秒结束',Math.min(dur,start+5).toFixed(3),12,'type="number" min="0" step=".001"')}${area('body','批注')}<footer>${submit('保存')}</footer></form>`)
}
actions.turnPage=n=>turnPage((S.at?.page||1)+Number(n))
actions.pageNum=()=>popup('跳到指定页',`<form id="jump">${field('page','页码',S.at?.page||1,6,'type="number" min="1"')}<footer>${submit('前往')}</footer></form>`)
forms.jump=d=>turnPage(+d.page)
async function turnPage(n){
  if(n<1)return toast('已经是第一页。')
  const img=new Image();img.src=pageURL(S.doc,n)
  try{await img.decode()}catch{throw Object.assign(new Error('未找到这一页，请检查页码或授权。'),{status:400})}
  modal.close();S.at={page:n};render()
}
function showRect(figure,[l,t,r,b]){
  const box=figure.querySelector('.rect')
  box.hidden=false
  Object.assign(box.style,{left:l*100+'%',top:t*100+'%',width:(r-l)*100+'%',height:(b-t)*100+'%'})
}
function drawBox(figure,done){
  figure.classList.add('draw')
  const clamp=v=>Math.max(0,Math.min(1,v))
  figure.onpointerdown=e=>{
    e.preventDefault();figure.setPointerCapture(e.pointerId)
    const b=figure.getBoundingClientRect()
    const x=clamp((e.clientX-b.left)/b.width),y=clamp((e.clientY-b.top)/b.height)
    let rect
    figure.onpointermove=ev=>{
      const u=clamp((ev.clientX-b.left)/b.width),v=clamp((ev.clientY-b.top)/b.height)
      rect=[Math.min(x,u),Math.min(y,v),Math.max(x,u),Math.max(y,v)]
      showRect(figure,rect)
    }
    figure.onpointerup=()=>{
      figure.onpointermove=null
      if(rect&&rect[2]-rect[0]>.005&&rect[3]-rect[1]>.005)done(rect)
    }
  }
}
actions.region=()=>{
  const f=$('#figure')
  if(f.classList.contains('draw'))return render()
  toast('在原图上拖动，圈出要批注的地方。')
  drawBox(f,rect=>{
    f.classList.remove('draw');f.onpointerdown=null
    S.selection={kind:'region',rect,page:S.at?.page||1};actions.comment()
  })
}
actions.docMenu=(_,el)=>{
  const d=S.doc
  flyout(el,(d.body?btn('chooseLine','选择文字','Quote'):'')+btn('docInfo','原件与处理状态','Info')+`<a href="${fileURL(d)}?download">${icon('Download')}下载原件</a>`+
    btn('refreshDoc','重新读取','RefreshCw')+btn('grants','工具连接','Link2')+
    (mine(d)&&!S.sourceBack?'<hr>'+btn('replace','上传新版本','FileUp')+btn('remove','撤下资料','Trash2'):''))
}
actions.refreshDoc=()=>reread()
actions.docInfo=()=>{
  const d=S.doc
  popup('原件与处理状态',`<p>${esc(d.filename)} · ${(d.size_bytes/1024).toFixed(1)} KB</p><p>已保存第 ${d.rev} 版　${esc(d.note)}</p>
  ${!S.models?'<p>模型已关闭，仍可查原文和文件名。</p>':''}
  ${d.jobs.map(j=>`<p>${tracks[j.track]||j.track}　${states[j.state]}　${esc(j.detail)}</p>`).join('')}
  <footer>${mine(d)&&d.jobs.some(j=>j.state==='failed')?btn('retry','重试','RotateCw',d.id):''}${btn('checkJob','刷新','RefreshCw')}</footer>`)
}
actions.checkJob=async()=>{await reread(S.at);actions.docInfo()}
actions.remove=()=>{
  const d=S.doc
  confirmAction('撤下'+d.title+'？',d.visibility==='course'?'全课成员会失去这份资料和引用。':'资料将从列表消失，关联目录中的原文件仍会保留。','确认撤下',async()=>{
    await api('remove',pointer(d));modal.close();await refresh();navigate(S.view,S.course)
  })
}

actions.chooseLine=()=>{
  popup('选择文字',`<p class="quiet">用 Shift 和方向键或触屏选中一段，再点「选用这段」。</p>
    <form id="chooseLine"><textarea rows="10" aria-label="原文" aria-readonly="true"></textarea>
    <footer>${submit('选用这段')}</footer></form>`,true)
  const t=$('#chooseLine textarea')
  t.value=S.doc.body
  t.onbeforeinput=e=>e.preventDefault()
  t.focus();t.setSelectionRange(0,0)
}
forms.chooseLine=(_,form)=>{
  const field=form.querySelector('textarea')
  if(field.value!==S.doc.body.replace(/\r\n?/g,'\n'))throw Object.assign(new Error('原文已变化，请重新选择。'),{status:409})
  const raw=field.value.slice(field.selectionStart,field.selectionEnd)
  const quote=raw.trim()
  if(!quote||[...quote].length>3000){$('dialog .error').textContent='请选中 1 至 3000 个字符。';return}
  // textarea normalizes CRLF, but the API anchors the original Unicode code points.
  const offset=field.selectionStart+raw.indexOf(quote)
  const body=S.doc.body
  let i=0,pos=0
  for(let j=0;j<offset+quote.length;j++){
    if(j===offset)pos=i
    if(body[i]==='\r'&&body[i+1]==='\n')i++
    i++
  }
  const actual=body.slice(pos,i),start=[...body.slice(0,pos)].length
  S.selection={kind:'text',quote:actual,start,end:start+[...actual].length}
  modal.close();paintText(S.selection)
  placeSelection($('#text mark').getBoundingClientRect())
  tool.querySelector('button').focus({preventScroll:true})
}
