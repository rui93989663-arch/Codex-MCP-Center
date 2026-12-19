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
 const result=called==='center_report'?{markdown:'体检明细',path:m.params.arguments.save?'reports/audit-demo.md':''}:
  called==='center_doctor'?{scene:'STM32 调试',toolchains:{'arm-none-eabi-gcc':true,openocd:false},serial_ports:['COM3'],solidworks_years:['2024'],warnings:[],bridges:{'rosbridge (127.0.0.1:9090)':false}}:
  called==='center_manifest'?(m.params.arguments.key==='export'?{manifest:{schema:'codex-mcp-manifest/v1',scene:'STM32 调试',required:['platformio'],recommended:[],env_vars:[]}}:{diff:{scene:'STM32 调试',active:['platformio'],inactive:[],missing_install:[],unknown:[],missing_env:[]}}):
  called==='center_migrate'?(m.params.arguments.key==='scan'?{sources:['antigravity'],items:[{id:'ag_demo',source:'antigravity',transport:'本地',command_name:'node',env_keys:['KEY'],has_placeholders:false,valid_id:true,already_in_codex:false}]}:m.params.arguments.key==='export'?{template:'{"mcpServers":{}}'}:{...state,imported:['ag_demo']}):
  called==='center_upgrade'?{message:'尚未检查',auto:false,previous:'1.9.1'}:
  called==='center_test'?{result:'ok'}:state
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
 // Offline resource and theme contracts
 for(const tag of ['style','script']){
   assert.equal(page.match(new RegExp('<'+tag+'\\b','gi')).length,1)
   assert(page.includes('<'+tag+'>'))
 }
 assert.doesNotMatch(page,/@import|<link\b|url\(\s*['"]?(?:https?:)?\/\/|@font-face|transition\s*:\s*all\b|outline\s*:\s*none\b/i)
 for(const token of [':focus-visible','@media (prefers-color-scheme:light)','@media (prefers-reduced-motion: reduce)',
   '.skip','href="#grid"','aria-labelledby="heading"','aria-label="搜索 MCP"'])assert(page.includes(token),token)
 const css=page.split('<style>')[1].split('</style>')[0]
 const themes=Array.from(css.matchAll(/:root\s*\{([^}]+)\}/g),m=>Object.fromEntries(
   Array.from(m[1].matchAll(/--([\w-]+):([^;]+);/g),v=>[v[1],v[2]])))
 assert.equal(themes.length,2)
 assert.deepEqual(Object.keys(themes[0]).sort(),Object.keys(themes[1]).sort())
 function luminance(rgb){
   const [r,g,b]=rgb.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
   return .2126*r+.7152*g+.0722*b
 }
 for(const theme of themes){
   const rgb=key=>{
     const hex=theme[key].slice(1)
     return (hex.length===3?hex.replace(/./g,'$&$&'):hex).match(/../g).map(x=>parseInt(x,16))
   }
   const surfaces=['bg','surface','surface-2','surface-3','accent-soft','danger-soft']
   const ratios={}
   function check(key,backgrounds,min=4.5){
     const a=luminance(rgb(key))
     const ratio=Math.min(...backgrounds.map(bg=>{
       const b=luminance(typeof bg==='string'?rgb(bg):bg)
       return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)
     }))
     ratios[key]=ratio.toFixed(2)
     assert(ratio>=min,key+' on '+theme.bg+' contrast '+ratio)
   }
   for(const key of ['ink','ink-2','ink-3','star'])check(key,surfaces)
   for(const key of ['ok','warn','danger'])check(key,[...surfaces,key+'-soft'])
   check('on-accent',['accent-fill','accent-fill-hover'])
   for(const key of ['line-strong','focus'])check(key,surfaces,3)
   for(const key of ['accent-fill','accent-fill-hover'])check(key,['bg','surface','surface-2'],3)
   for(const key of ['cat-mech','cat-eda','cat-emb','cat-sys','accent']){
     const tint=rgb('surface').map((v,i)=>v*.86+rgb(key)[i]*.14)
     check(key,[...(key==='accent'?surfaces:['surface']),tint])
   }
   console.log(theme.bg,JSON.stringify(ratios))
 }

 function empty(pattern){
   assert.equal(cards().length,1)
   assert.equal(cards()[0].className,'empty')
   assert.match(cards()[0].textContent,pattern)
 }
 els.tabs.children[0].onclick()
 els.q.value='missing';els.q.oninput()
 empty(/没有匹配/)
 els.q.value='';els.q.oninput()
 els.tabs.children[3].onclick()
 empty(/收藏.*☆/)
 els.kind.value='npm';els.kind.onchange()
 empty(/没有匹配/)
 els.kind.value='';els.kind.onchange()
 state.rows=[]
 els.tabs.children[0].onclick()
 empty(/精选市场/)
 els.tabs.children[1].onclick()
 empty(/社区目录与投稿/)

 // Check the action row without counting the read-only <small> as a button.
 const cases=[
   [{installed:true,editable:true,test:true,active:true,favorite:true},['检测','停用','详情'],'● 已启用'],
   [{installed:true,editable:true},['启用','详情'],'○ 已停用'],
   [{package:'demo'},['添加','详情'],'npm'],
   [{plan:['py','demo']},['部署','详情'],'Python'],
   [{installed:true,active:true},['详情'],'● 已启用']
 ]
 state.rows=cases.map(([flags],i)=>({id:'test'+i,title:'服务'+i,cat:'开发工具',repo:'owner/demo',...flags}))
 els.tabs.children[2].onclick()
 assert.equal(els.tabs.children[2].ariaPressed,'true')
 assert.equal(els.cats.children[0].ariaPressed,'true')
 assert.equal(cards().length,cases.length)
 for(const [i,card] of cards().entries()){
   const [flags,labels,status]=cases[i],head=card.children[0].children
   assert.equal(head[0].children[0].ariaHidden,'true')
   assert.equal(head[2].textContent,status)
   assert.equal(head[3].ariaLabel,'服务'+i+(flags.favorite?'：取消收藏':'：收藏'))
   const buttons=actions(card).filter(x=>x.onclick)
   assert.deepEqual(buttons.map(x=>x.textContent),labels)
   assert.equal(buttons.at(-1).className,'ghost')
   assert.equal(buttons[0].className==='primary',['启用','添加','部署'].includes(labels[0]))
 }
 // v2.0.0 UI checks: rollback button, profile actions, budget guardrail, time-machine, doctor, manifest, Antigravity migrate
 state.profiles={work:{platformio:true}}
 state.budget_limit=100
 state.history=[{ts:123,source:'center',op:'off',keys:['platformio'],changes:[],config_rev:'a'.repeat(64),restorable:true}]
 els.profiles.onclick()
 const profileRow=els.body.children.at(-1)
 assert(profileRow.children.some(x=>x.textContent==='覆盖更新'))
 assert(profileRow.children.some(x=>x.textContent==='删除'))
 await els.updates.onclick()
 assert(els.body.children.at(-2).children.some(x=>x.textContent==='回退至 v1.9.1'))
 ctx.reports()
 assert(els.body.children.some(x=>x.children.some(c=>c.textContent==='恢复此版本')))
 ctx.doctorPanel()
 await new Promise(setImmediate)
 assert(els.body.children.some(x=>x.children?.some(c=>c.textContent?.includes('COM3'))))
 ctx.manifestPanel()
 await els.body.children.at(-1).children.at(-1).onclick()
 assert(els.body.children.at(-2).textContent.includes('codex-mcp-manifest/v1'))
 els.migrateBtn.onclick()
 await new Promise(setImmediate)
 assert(els.body.children.some(x=>x.children?.some(lbl=>lbl.children?.some(c=>c.textContent?.includes('ag_demo')))))
 assert(els.body.children.some(x=>x.children?.some(c=>c.textContent?.includes('导入时自动启用'))))
 assert.equal(els.harnessBar.children.length,2)
 assert.deepEqual(els.harnessBar.children.map(x=>x.textContent),['Antigravity','Codex'])
 ctx.envPanel({id:'platformio',title:'PlatformIO',missing_env:['API_KEY']})
 assert(els.body.children.some(x=>x.textContent?.includes('SetEnvironmentVariable("API_KEY"')))
 ctx.switchScene(new Map([['embedded-debugger','探针调试']]))
 assert(els.body.children.at(-1).children.some(x=>x.textContent==='智能最小启用方案'))
 const upBox=el()
 ctx.renderUpdateProgress(upBox,{pending:true,step:2,total:4,elapsed:3,percent:68,status:'正在下载 v2.1.3 发行包…',detail:'84 KB / 123 KB'})
 assert.equal(upBox.children[0].dataset.state,'running')
 assert.equal(upBox.children[0].children[1].id,'upBar')
 assert.equal(upBox.children[0].children[1].value,68)
 assert(upBox.children[0].children[2].children[0].textContent.includes('84 KB / 123 KB'))
 console.log('UI mock: tabs, search, confirmation, bridge, ranking, details, manual and npm actions OK')
})
