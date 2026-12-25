// Pi runs a bounded, local tool policy. The host owns SQL scope, approvals and model calls.
import {Agent} from '../studio/node_modules/@earendil-works/pi-agent-core/dist/index.js'
import {Type} from '../studio/node_modules/typebox/build/index.mjs'
import {createInterface} from 'node:readline'
const lines=createInterface({input:process.stdin,crlfDelay:Infinity})[Symbol.asyncIterator]()
const read=async()=>JSON.parse((await lines.next()).value)
const send=x=>process.stdout.write(JSON.stringify(x)+'\n')
const request=await read()
const timer=setTimeout(()=>process.exit(2),52000)
let actions=0,queue=[],events=[],retry=false
const tools=['search','read_evidence','list_documents'].map(name=>({
 name,label:name,description:name,parameters:Type.Object({index:Type.Number()}),
 async execute(id,args){
   if(++actions>4)throw Error('tool limit')
   send({op:name,index:args.index})
   const r=await read()
   if(name==='search'){
     retry=!!(request.retry&&(request.combine||!r.count)&&actions===1)
     queue=Array.from({length:Math.min(r.count,4-actions)},(_,i)=>i)
   }
   events.push({name,count:r.count,status:r.count?'matched':retry?'empty':'missing'})
   return {content:[{type:'text',text:JSON.stringify(r)}],details:{}}
 }
}))
const model={provider:'local',api:'policy',id:'zhiye',name:'Zhiye',contextWindow:4096,maxTokens:512,input:['text'],reasoning:false}
async function streamFn(){
 const name=!actions?request.first:retry?'search':queue.length?'read_evidence':null
 const index=retry?1:actions?queue.shift():request.index
 const content=name?{type:'toolCall',id:'a'+actions,name,arguments:{index:index??0}}:{type:'text',text:'已核对可用来源'}
 const msg={role:'assistant',content:[content],model:model.id,api:model.api,provider:model.provider,timestamp:Date.now(),
   stopReason:name?'toolUse':'stop',usage:{input:0,output:0,cacheRead:0,cacheWrite:0,totalTokens:0,cost:{input:0,output:0,cacheRead:0,cacheWrite:0,total:0}}}
 return {async *[Symbol.asyncIterator](){yield {type:'done',reason:msg.stopReason,message:msg}},result:async()=>msg}
}
const agent=new Agent({initialState:{systemPrompt:'只在当前用户的选区和范围内核对资料。',model,tools},streamFn,toolExecution:'sequential'})
await agent.prompt(request.intent)
if(agent.state.errorMessage||!events.length)process.exit(1)
send({done:true,events})
clearTimeout(timer)
process.exit(0)
