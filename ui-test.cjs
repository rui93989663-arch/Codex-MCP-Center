const vm=require('node:vm'),assert=require('node:assert')
const page=require('fs').readFileSync('index.html','utf8')
const code=page.split('<script>')[1].split('</script>')[0]
const els={}
function el(){return {value:'',children:[],style:{},dataset:{},removeAttribute(k){delete this[k]},scrollIntoView(){},append(x){this.children.push(x)},get childElementCount(){return this.children.length},replaceChildren(){this.children=[]},showModal(){},close(){}}}
const state={rows:[{title:'PlatformIO',id:'platformio',installed:true,editable:true,test:true,active:true,desc:'编译',cat:'嵌入式'},{title:'Memory',id:'memory',package:'example',cat:'开发工具'}],rev:'demo'}
let receive,called
const calls=[],reports=[]
const parent={postMessage(m){
 if(!m.id)return
 called=m.params.name
 calls.push(called)
 if(called==='center_report')reports.push(m.params.arguments)
 const result=called==='center_report'?{markdown:'体检明细',path:m.params.arguments.save?'reports/audit-demo.md':''}:called==='center_upgrade'?{message:'尚未检查',auto:false}:called==='center_test'?{result:'ok'}:state
 queueMicrotask(()=>receive({source:parent,data:{jsonrpc:'2.0',id:m.id,result:{structuredContent:result}}}))
}}
const ctx={parent,__SCENES__:require("./scenes.json"),__STATE__:state,setTimeout,clearTimeout,addEventListener:(n,f)=>receive=f,document:{getElementById:k=>els[k]??=el(),createElement:el}}
vm.runInNewContext(code,ctx)
setImmediate(async()=>{
 assert.deepEqual(calls.slice(-2),['center_list','center_upgrade'])
 const demo={title:'ROS MCP'}
 ctx.showInstall(demo,{pending:true,step:2,total:4,elapsed:12,detail:'当前文件下载',percent:43})
 assert.equal(els.installBar.value,1)
 assert.equal(els.installDetail.textContent,'当前文件下载 43%')
 assert(els.installTime.textContent.includes('12 秒'))
 ctx.showInstall(demo,{pending:false,step:2,total:4})
 assert.equal(els.installBox.dataset.state,'failed')
 ctx.showInstall(demo,{pending:false,success:true,step:4,total:4})
 assert.equal(els.installBar.value,4)
 els.dismiss.onclick()
 assert(els.installBox.hidden)
 await els.updates.onclick()
 assert(els.body.children.some(e=>e.textContent==='尚未检查'))
 els.info.close()
 assert(!els.reload.disabled)
 assert.equal(els.grid.childElementCount,1)
 els.q.value='missing';els.q.oninput()
 assert(els.grid.children[0].textContent.includes('没有匹配'))
 els.q.value='';els.q.oninput()
 els.tabs.children[1].onclick()
 assert.equal(els.grid.children[0].children[0].children[1].children[0].textContent,'Memory')
 els.tabs.children[0].onclick()
 els.grid.children[0].children.at(-1).children[1].children[0].onclick()
 els.yes.onclick()
 await new Promise(setImmediate)
 assert.equal(called,'center_test')
 assert(els.note.textContent.includes('ok'))
 const catalog=require('./catalog.json')
 for(const [id,item] of Object.entries(catalog)){
   if(item.title)state.rows.push({...item,id,market:true,package:item.pkg||'',origin:'精选目录'})
 }
 els.tabs.children[1].onclick()
 const cards=()=>els.grid.children
 const actions=card=>card.children.at(-1).children[1].children
 assert.equal(cards().length,20)
 assert.deepEqual(actions(cards()[0]).map(x=>x.textContent),['详情'])
 actions(cards()[0])[0].onclick()
 assert.equal(els.body.children.find(x=>x.href).href,'https://github.com/Adancurusul/embedded-debugger-mcp')
 const sort=els.cats.children.at(-1)
 sort.value='星数从高到低';sort.onchange()
 assert.equal(cards()[0].children[0].children[1].children[0].textContent,'MarkItDown')
 els.q.value='sw';els.q.oninput()
 assert(cards().length>=3)
 els.q.value='easyeda-copilot';els.q.oninput()
 assert.equal(cards().length,1)
 actions(cards()[0]).at(-1).onclick()
 els.body.children.at(-1).children.at(-1).onclick()
 assert(els.detail.textContent.includes('easyeda-copilot-mcp@1.3.3'))
 for(const [id,item] of Object.entries(require('./market.json')))state.rows.push({...item,id,market:true,package:item.pkg||'',origin:'精选目录'})
 els.q.value='';els.q.oninput()
 assert.equal(cards().length,113)
 els.repo.onclick()
 els.body.children[2].value='https://github.com/jgraph/drawio-mcp'
 els.body.children.at(-1).children.at(-1).onclick()
 assert(els.body.children.some(el=>el.textContent.includes('@drawio/mcp@')))
 els.profiles.onclick()
 assert.equal(els.body.children[0].textContent,'项目组合')
 const plans=require('./recipes.json')
 for(const row of state.rows)row.plan=plans[row.id]
 els.q.value='jlcmcp';els.q.oninput()
 actions(cards()[0])[0].onclick()
 assert(els.detail.textContent.includes(plans.jlcmcp[1]))
 els.community.onclick()
 assert.equal(els.body.children[0].textContent,'社区目录与投稿')
 state.environment={'Python':true,venv:true,ensurepip:true,Git:false,'Node.js':true,npm:true}
 state.interrupted=['fetch']
 const before=calls.length
 assert.deepEqual(Array.from(ctx.recognize(['board.IOC','app.uvprojx','part.SLDASM','package.xml','demo.epro','app.py']),m=>m[1]),[2,1,1,1,1])
 assert.equal(ctx.recognize(['random.txt']).length,0)
 vm.runInNewContext("measured.set('platformio',{tools:2,tokens:90})",ctx)
 assert(ctx.footprint(state.rows).includes('90 tokens'))
 els.tabs.children.at(-1).onclick()
 assert.equal(els.bench.hidden,false)
 assert.equal(els.q.value,'')
 for(let i=0;i<5;i++){
   els.bench.children[2].children[i].onclick()
   assert(cards().some(c=>c.children.length>1))
 }
 els.bench.children[2].children[1].onclick()
 assert(cards().some(c=>c.children.some(x=>x.textContent==='未找到：Git')))
 els.bench.children.at(-1).children[1].onclick()
 assert(els.body.children.some(c=>c.textContent==='安装前预检'))
 assert.equal(before,calls.length)
 els.tabs.children[0].onclick()
 assert(els.bench.hidden)
 assert.deepEqual(ctx.conflictFor(['embedded-debugger','probe-debug','serial-mcp']),[['探针调试',['embedded-debugger','probe-debug']]])
 state.checks={platformio:{tools:3,tokens:150,ms:42}}
 state.orphans={count:2,bytes:2097152}
 state.rows[0].missing_env=['API_KEY']
 ctx.syncChecks(state)
 ctx.render()
 assert(els.grid.children[0].children.some(x=>x.textContent==='缺少环境变量：API_KEY'))
 els.tabs.children.at(-1).onclick()
 assert(els.bench.children[3].children[0].children.some(x=>x.textContent.includes('全量体检')))
 assert(els.bench.children[3].children[0].children.some(x=>x.textContent.includes('清理闲置环境 (2 · 2.0 MB)')))
 const cleanBtn=els.bench.children[3].children[0].children.find(x=>x.textContent.includes('清理闲置环境'))
 cleanBtn.onclick()
 els.yes.onclick()
 await new Promise(setImmediate)
 assert.equal(called,'center_clean')
 const auditBtn=els.bench.children[3].children[0].children.find(x=>x.textContent==='全量体检')
 await auditBtn.onclick()
 assert(els.note.textContent.includes('全量体检完成'))
 state.rows.push({id:'embedded-debugger',title:'嵌入式调试',installed:true,editable:true,active:true,cat:'嵌入式',desc:'debug'},{id:'probe-debug',title:'Probe Debug',installed:true,editable:true,active:true,cat:'嵌入式',desc:'probe'})
 els.tabs.children.at(-1).onclick()
 assert(els.bench.children[3].children.some(x=>x.textContent.includes('互斥冲突提醒：探针调试')))
 ctx.switchScene(new Map([['embedded-debugger','探针调试'],['probe-debug','探针调试']]))
 const resolveBtn=els.body.children.at(-1).children[1]
 assert.equal(resolveBtn.textContent,'同组只留首项')
 assert(!resolveBtn.disabled)
 resolveBtn.onclick()
 assert(resolveBtn.disabled)
 state.budget={tokens:150,tools:3,measured:1,unmeasured:0}
 state.history=[{ts:123,source:'external',op:'external',keys:['platformio'],changes:[]}]
 state.trend=[100,150].map(tokens=>({...state.budget,tokens,ts:123}))
 ctx.syncChecks(state);ctx.render()
 assert(els.summary.textContent.includes('工具声明约 150 tokens（1 项已测，0 项未测）'))
 ctx.switchScene(new Map([['embedded-debugger','探针调试']]))
 assert(els.body.children.some(x=>x.textContent.includes('当前约 150 tokens（1 项已测，0 项未测） → 切换后约 0 tokens')))
 const tools=els.bench.children[3]
 assert(tools.children.some(x=>x.textContent.includes('增加 50%')))
 tools.children[0].children.find(x=>x.textContent==='变更与报告').onclick()
 const body=els.body.children
 for(const label of ['external · external · platformio','100 tokens','增加 50%'])assert(body.some(x=>x.textContent.includes(label)))
 const bar=body.at(-3)
 await bar.children[0].onclick()
 assert.equal(body.at(-1).textContent,'体检明细')
 await bar.children[1].onclick()
 assert(body.at(-2).textContent.includes('reports/audit-demo.md'))
 assert.deepEqual(reports,[{},{save:'1'}])
 state.trend=[100,149].map(tokens=>({tokens}))
 ctx.reports()
 assert(!els.body.children.some(x=>x.textContent.includes('增加')))
 console.log('UI mock: tabs, search, confirmation, bridge, ranking, details, manual and npm actions OK')
})
