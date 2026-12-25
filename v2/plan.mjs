// Each decision is supplied by the approved model. Pi validates the chosen tool
// and executes it through the host, which independently checks versions and scope.
import {Agent} from '../studio/node_modules/@earendil-works/pi-agent-core/dist/index.js'
import {Type} from '../studio/node_modules/typebox/build/index.mjs'
import {createInterface} from 'node:readline'
const input=createInterface({input:process.stdin,crlfDelay:Infinity})[Symbol.asyncIterator]()
const send=data=>process.stdout.write(JSON.stringify(data)+'\n')
const read=async()=>JSON.parse((await input.next()).value)
const timer=setTimeout(()=>process.exit(3),105000)
let step=0,answer=''
const params={
  list_documents:{}, search:{query:Type.String({maxLength:160})},
  inspect_region:{page:Type.Integer({minimum:1,maximum:9999})},
  read_evidence:{index:Type.Integer({minimum:1,maximum:8})}
}
const tools=Object.entries(params).map(([name,fields])=>({
  name,label:name,description:name,parameters:Type.Object(fields,{additionalProperties:false}),
  async execute(id,args){
    send({op:name,args})
    const observation=await read()
    return {content:[{type:'text',text:JSON.stringify(observation)}],details:{}}
  }
}))
const model={provider:'host',api:'json',id:'approved',name:'Pi',contextWindow:8192,maxTokens:520,input:['text'],reasoning:false}
async function streamFn(){
  if(++step>5)throw Error('step limit')
  send({op:'decide',step})
  const action=await read()
  const done=action.tool==='finish'
  if(done)answer=action.answer
  const part=done?{type:'text',text:answer}:{type:'toolCall',id:'step'+step,name:action.tool,arguments:action.args}
  const msg={role:'assistant',content:[part],model:model.id,api:model.api,provider:model.provider,timestamp:Date.now(),
    stopReason:done?'stop':'toolUse',usage:{input:0,output:0,cacheRead:0,cacheWrite:0,totalTokens:0,cost:{input:0,output:0,cacheRead:0,cacheWrite:0,total:0}}}
  return {async *[Symbol.asyncIterator](){yield {type:'done',reason:msg.stopReason,message:msg}},result:async()=>msg}
}
const agent=new Agent({initialState:{systemPrompt:'Only use scoped evidence.',model,tools},streamFn,toolExecution:'sequential'})
await agent.prompt((await read()).task)
if(agent.state.errorMessage||!answer)process.exit(2)
send({op:'finish',answer})
clearTimeout(timer)
process.exit(0)
