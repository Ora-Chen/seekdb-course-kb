// Run with Node from the isolated checkout. The only target is the seeded CS301 preview.
const {chromium}=require('../studio/node_modules/playwright-core')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const password=process.env.ZHIYE_DEMO_PASSWORD
const out='artifacts'
const capture=process.argv.includes('--screens')
if(capture)fs.mkdirSync(out,{recursive:true})
const url='http://127.0.0.1:17891/'
const small=process.argv.includes('mobile')
const width=small?390:1440
const prefix=small?'m-':''
const issues=[]
async function main(){
 assert(password?.length>=12,'请为独立测试库设置 ZHIYE_DEMO_PASSWORD')
 const health=await (await fetch(url+'health',{redirect:'error'})).json()
 assert(health.service==='zhiye-v2'&&health.test===true&&health.offline===true,'只允许独立无模型测试实例')
 delete process.env.ZHIYE_DEMO_PASSWORD
 const b=await chromium.launch({channel:'chrome',args:['--disable-background-networking','--disable-gpu','--renderer-process-limit=1']})
 const p=await b.newPage({locale:'zh-CN',viewport:{width,height:small?844:900},hasTouch:small})
 p.setDefaultTimeout(10000)
 p.on('pageerror',e=>issues.push(e.message))
 p.on('response',r=>{if(r.url().includes('/api/')) console.log(new URL(r.url()).pathname.split('/').pop(),r.status())})
 p.on('request',r=>{if(!r.url().startsWith(url)&&!r.url().startsWith('blob:'))issues.push('Unexpected origin')})
 const $=s=>p.locator(s)
 const ready=()=>p.locator('body:not([aria-busy])').waitFor({timeout:45000})
 const act=async(k,v)=>{await ready();await $('[data-act="'+k+'"]'+(v!==undefined?'[data-v="'+v+'"]':'')).first().click();await ready()}
 const shot=async(name,delay=480)=>{
   await p.mouse.move(2,2);await p.waitForTimeout(delay)
   const stats=await p.evaluate(()=>{
     const interactive=[...document.querySelectorAll('button,input,textarea,select,a,summary')].filter(el=>{
       const r=el.getBoundingClientRect()
       return !el.closest('[inert]')&&r.width&&r.height&&r.top<innerHeight&&r.bottom>0&&getComputedStyle(el).visibility==='visible'
     })
     return {width:innerWidth,extra:document.documentElement.scrollWidth-innerWidth,controls:interactive.length,fields:interactive.filter(el=>el.matches('input,textarea,select')).length}
   })
   console.log(name,stats)
   assert(stats.extra<2,'horizontal overflow')
   if(capture)await p.screenshot({path:out+'/'+prefix+name+'.png'})
 }
 const wait=async s=>$(s).first().waitFor({state:'visible',timeout:10000})
 const step=async n=>{await act('chapter',n);await wait('.chapters [aria-current][data-v="'+n+'"]')}
 const title=()=>$('.chapter h1').innerText()
 const select=async()=>{
   const rect=await $('#text').evaluate(el=>{
     const node=el.firstChild,start=node.textContent.indexOf('满足第三范式一定满足 BCNF。')
     if(start<0)throw Error('需要恢复课堂示例选句')
     const r=document.createRange()
     r.setStart(node,start);r.setEnd(node,start+'满足第三范式一定满足 BCNF。'.length)
     return r.getBoundingClientRect().toJSON()
   })
   await p.mouse.move(rect.x+1,rect.y+rect.height/2)
   await p.mouse.down();await p.mouse.move(rect.right-1,rect.y+rect.height/2,{steps:18});await p.mouse.up()
   await wait('#selection')
   assert.equal(await p.evaluate(()=>getSelection().toString()),'满足第三范式一定满足 BCNF。')
 }
 const evalSQL=async body=>p.request.post(url+'api/exhibit',{data:body,headers:{'X-Zhiye':'2'}})
 try{
   await p.goto(url);await wait('#login')
   assert.equal((await evalSQL({query:'counts'})).status(),401)
   await shot('01-entry',1500)
   if(small)await $('#login select').selectOption('student-b')
   const labLogin=async()=>{await $('#labLogin input[type=password]').fill(password);await $('#labLogin .primary').click();await ready()}
   await $('#login input[type=password]').fill(password)
   await $('#login .primary').click();await wait('.row')
   await shot('02-desk',1550)
   const blocked=await p.request.post(url+'api/web_prepare',{data:{query:'BCNF'},headers:{'X-Zhiye':'2'}})
   assert.equal(blocked.status(),503,'测试实例必须禁用云端')
   assert.equal((await evalSQL({query:'versions',student:3})).status(),400)
   assert.equal((await evalSQL({query:'other'})).status(),400)
   if(small){await act('account');await act('live')}
   else {await act('account');await act('logout');await act('live');await labLogin()}
   await wait('.chapter')
   console.log(await title())
   if(await $('[data-v="join"]').count()){await act('changeSeat');await act('confirm');await wait('[data-v="leave"]')}
   const change=async op=>{await act('changeSeat',op);await act('confirm');await wait('[data-v="'+(op==='leave'?'join':'leave')+'"]')}
   if(!small&&!process.argv.includes('review')){
     await change('leave')
     assert.equal(await $('.db').last().locator('td').nth(2).innerText(),'0')
     await change('join')
     assert.equal(await $('.db').last().locator('td').nth(2).innerText(),'1')
     await shot('03-enroll')
     await step(1)
     for(const name of ['enrollment','versions','counts']){
       if(name!=='enrollment')await act('sqlTab',name)
       await wait('.sqlTabs .active[data-v="'+name+'"]')
       assert((await $('.chapter pre').innerText()).startsWith('SELECT'))
       if(name==='counts')await shot('04-sql')
     }
     await step(2);await wait('.diagram img')
     await $('.diagram img').evaluate(i=>i.decode())
     assert(await $('.diagram img').evaluate(i=>i.naturalWidth>100))
     await shot('05-er')
     await step(3)
     for(const who of ['student-b','teacher-a']){
       await act('switchLab',who);await labLogin();await wait('[data-act="tryPrivate"]')
       if(who==='teacher-a'){await act('roster');await wait('dialog[open]');assert(await $('dialog').innerText().then(s=>s.includes('学生甲')));await act('dismiss')}
       await act('tryPrivate');await wait('.runLabel')
       assert.match(await $('.runLabel').innerText(),/403/)
       if(who==='teacher-a')await shot('06-teacher')
     }
     await act('switchLab','student-a');await labLogin();await wait('[data-v="student-b"]')
     await step(4);await act('repeatSeat');await wait('.runLabel')
     const txt=await $('.runLabel').innerText()
     assert.match(txt,/409.*相同/);console.log(txt);await shot('07-conflict')
   }
   await step(5)
   await $('#lectureSearch .primary').click();await wait('.runLabel')
   console.log('find',await $('.runLabel').innerText())
   if(!await $('[data-act="labHit"]').count()){
     await $('#lectureSearch input').fill('BCNF');await $('#lectureSearch .primary').click()
   }
   await wait('[data-act="labHit"]')
   await shot('08-hits')
   await $('.ref').filter({hasText:'第 2 页'}).first().click()
   await wait('#original');assert.match(await $('#original').getAttribute('src'),/\/2$/)
   await shot('09-page')
   await act('back');await step(6)
   await act('labNote');await wait('#text')
   const initial=await $('#text').textContent()
   const rev=()=>$('.paper .kicker').innerText().then(s=>parseInt(s.match(/第 (\d+) 版/)[1]))
   const old=await rev()
   if(!small){
     await act('docMenu');await act('chooseLine')
     await $('#chooseLine textarea').press('Control+Home')
     await $('#chooseLine textarea').press('Shift+End')
     assert(await $('#chooseLine textarea').evaluate(el=>el.selectionEnd>el.selectionStart),'keyboard selection')
     await $('#chooseLine [type=submit]').click();await ready();await wait('#selection')
     await p.keyboard.press('Escape')
   }
   await select();await shot('10-selection')
   await act('selectedEdit');await wait('#prompt')
   assert.match(await $('#prompt').inputValue(),/讲义/)
   await $('#ask [type=submit]').click()
   await wait('#pi .ref')
   await shot('11-pi')
   assert.equal(await $('[data-act=generate]').count(),0)
   const extract=async()=>{
     await act('extract');await wait('dialog .annotation')
     await $('dialog .annotation').filter({hasText:'反过来不一定成立'}).click()
     await wait('.compare')
   }
   await extract()
   if(!small){
     await act('reject');await $('#pi').waitFor({state:'hidden'})
     assert.equal(await rev(),old);assert.equal(await $('#text').textContent(),initial)
     await select();await act('selectedEdit');await $('#ask [type=submit]').click()
     await wait('#pi .ref');await extract()
   }
   await shot('12-compare')
   const replacement=await $('.compare p').last().innerText()
   await act('citation',0);await wait('#original')
   assert.match(await $('#original').getAttribute('src'),/\/2$/)
   await act('back');await wait('.compare')
   assert.equal(await rev(),old)
   await act('approve');await wait('.saved')
   assert.equal(await rev(),old+1)
   assert.equal(await $('#text').textContent(),initial.replace('满足第三范式一定满足 BCNF。',replacement))
   await shot('13-saved')
   await act('undo');await $('.saved').waitFor({state:'hidden'})
   assert.equal(await rev(),old+2)
   assert.equal(await $('#text').textContent(),initial)
   await act('back');await wait('.chapter table')
   const versions=await $('table tbody tr').evaluateAll(trs=>trs.map(x=>[...x.cells].map(c=>c.textContent)).filter(x=>x[2]==='personal'))
   assert.equal(versions[0][5],versions[2][5]);assert.notEqual(versions[0][5],versions[1][5])
   await shot('14-versions')
   await act('home');await wait('#query')
   if(small){
     await p.setViewportSize({width:360,height:800});await p.emulateMedia({reducedMotion:'reduce'})
     await p.waitForTimeout(4300);await shot('15-desk360')
     await act('piToggle');await shot('16-pi360')
     await p.keyboard.press('Escape');await wait('#query')
     assert.equal(await p.evaluate(()=>document.getAnimations().length),0)
   }
   assert.deepEqual(issues,[])
   console.log('PASS',width)
 }finally{await b.close()}
}
main().catch(e=>{console.error(e.name,e.stack?.split('\n').find(l=>l.includes('verify.cjs'))?.match(/verify\.cjs:\d+/)?.[0]||'检查测试端口、环境变量和 Chrome');process.exitCode=1})
