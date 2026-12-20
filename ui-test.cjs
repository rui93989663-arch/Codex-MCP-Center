const vm=require('node:vm'),assert=require('node:assert')
const page=require('fs').readFileSync('index.html','utf8')
const code=page.split('<script>')[1].split('</script>')[0]
const els={}
function el(tag='div'){
 const node={
  tagName:String(tag||'div').toUpperCase(),
  value:'',children:[],style:{setProperty(k,v){this[k]=v}},dataset:{},attributes:{},open:false,focused:false,
  setAttribute(k,v){
   this.attributes[k]=String(v)
   if(k.startsWith('data-'))this.dataset[k.slice(5).replace(/-([a-z])/g,(_,c)=>c.toUpperCase())]=String(v)
  },
  getAttribute(k){return Object.hasOwn(this.attributes,k)?this.attributes[k]:null},
  removeAttribute(k){
   delete this[k];delete this.attributes[k]
   if(k.startsWith('data-'))delete this.dataset[k.slice(5).replace(/-([a-z])/g,(_,c)=>c.toUpperCase())]
  },
  focus(){this.focused=true;doc.activeElement=this},
  select(){},
  remove(){if(this._parent){const i=this._parent.children.indexOf(this);if(i>=0)this._parent.children.splice(i,1);this._parent=null}},
  scrollIntoView(){},
  append(x){if(x&&typeof x==='object')x._parent=this;this.children.push(x)},
  get childElementCount(){return this.children.length},
  replaceChildren(){for(const c of this.children)if(c&&typeof c==='object')c._parent=null;this.children=[]},
  showModal(){this.open=true},
  close(){this.open=false}
 }
 return node
}
const listeners=new Map()
function addEventListener(name,fn){
 if(!listeners.has(name))listeners.set(name,[])
 listeners.get(name).push(fn)
}
function dispatch(name,ev){for(const fn of listeners.get(name)||[])fn(ev)}
const store=new Map()
const localStorage={
 getItem:k=>store.has(k)?store.get(k):null,
 setItem:(k,v)=>store.set(k,String(v)),
 removeItem:k=>store.delete(k)
}
const matchMedia=q=>({matches:false,media:q,addEventListener(){},removeEventListener(){}})
const doc={
 documentElement:el('html'),
 activeElement:null,
 getElementById:k=>{
  if(k==='ecoSkillQ')return els.skillsBody?.children[1]?.children[0]?.children[0]
  return els[k]??=el()
 },
 createElement:el,
 createElementNS:(ns,tag)=>el(tag),
 querySelectorAll(sel){
  if(sel.startsWith('#')){const e=els[sel.slice(1)];return e?[e]:[]}
  if(sel==='dialog[open]')return Object.values(els).filter(e=>e.open)
  return []
 },
 querySelector(sel){return doc.querySelectorAll(sel)[0]||null}
}
const state={rows:[{title:'PlatformIO',id:'platformio',installed:true,editable:true,test:true,active:true,desc:'编译',cat:'嵌入式'},{title:'Memory',id:'memory',package:'example',cat:'开发工具'}],rev:'demo'}
let called
const calls=[],reports=[],ecoMigrates=[]
const xssProbe='<img src=x onerror=alert(1)>'
const ecoMock={
 schema:'mcp-center-ecosystem/v1',generated_at:1700000000,active_harness:'codex',
 agents:[
  {id:'codex',label:'Codex',detected:true,root_exists:true,logical_root:'~/.codex',active_harness:true,mcp_count:2,mcp_enabled:1,skills_count:1,rules_count:1,rules_tokens:120,hooks_events:0,privacy_skipped:false},
  {id:'antigravity',label:'Antigravity',detected:true,root_exists:true,logical_root:'~/.gemini/config',active_harness:false,mcp_count:1,mcp_enabled:1,skills_count:1,rules_count:1,rules_tokens:80,hooks_events:1,privacy_skipped:false},
  {id:'claude',label:'Claude Code',detected:true,root_exists:true,logical_root:'~/.claude',active_harness:false,mcp_count:2,mcp_enabled:2,skills_count:1,rules_count:1,rules_tokens:90,hooks_events:2,privacy_skipped:true},
  {id:'dsh',label:'DeepSeek Harness',detected:true,root_exists:true,logical_root:'~/.dsh',active_harness:false,mcp_count:1,mcp_enabled:1,skills_count:0,rules_count:1,rules_tokens:45,hooks_events:0,privacy_skipped:false,profile_count:2},
  {id:'agents',label:'共享 ~/.agents',detected:true,root_exists:true,logical_root:'~/.agents',active_harness:false,mcp_count:0,mcp_enabled:0,skills_count:0,rules_count:0,rules_tokens:0,hooks_events:0,privacy_skipped:false}
 ],
 skills:[
  {name:'pcb-check',display_name:'PCB Check',description:'Safe '+xssProbe,agents:['codex','claude'],count:2,drift:true,hashes:{codex:'1111aaaa',claude:'2222bbbb'},sources:{codex:{origin:'user',logical_path:'~/.codex/skills/pcb-check/SKILL.md',sha256:'1111aaaa',bytes:200,tokens:50},claude:{origin:'user',logical_path:'~/.claude/skills/pcb-check/SKILL.md',sha256:'2222bbbb',bytes:240,tokens:60}}}
 ],
 rules:[
  {agent:'codex',kind:'AGENTS.md',path:'~/.codex/AGENTS.md',bytes:480,tokens:120},
  {agent:'claude',kind:'CLAUDE.md',path:'~/.claude/CLAUDE.md',bytes:360,tokens:90}
 ],
 hooks:[
  {agent:'claude',path:'~/.claude/settings.json',status:'skipped_privacy',events:{},total:0,reason:'隐私红线：不读取 ~/.claude/settings.json'},
  {agent:'claude',path:'~/.claude/hooks.json',status:'ok',events:{PreToolUse:2},total:2}
 ],
 mcp:[
  {id:'claude_safe',agent:'claude',source:'~/.claude.json',transport:'本地',command_name:'npx',env_keys:['CLAUDE_TOKEN'],enabled:true,has_placeholders:false,secret_like_args:false,valid_id:true,importable:true,already_in_target:false},
  {id:'claude_secret',agent:'claude',source:'~/.claude.json',transport:'本地',command_name:'node',env_keys:[],enabled:true,has_placeholders:false,secret_like_args:true,valid_id:true,importable:false,already_in_target:false},
  {id:'dsh_tool',agent:'dsh',source:'~/.dsh/settings.yaml',transport:'本地',command_name:'python',env_keys:['DSH_KEY'],enabled:true,has_placeholders:false,secret_like_args:false,valid_id:true,importable:true,already_in_target:false}
 ],
 ledger:[
  {agent:'codex',label:'Codex',detected:true,rules_bytes:480,rules_tokens:120,skills_count:1,skills_index_tokens:12,skills_full_tokens:50,mcp_count:2,mcp_enabled:1,mcp_tokens:200,mcp_status:'measured',partial_total_tokens:332,is_partial:false},
  {agent:'antigravity',label:'Antigravity',detected:true,rules_bytes:320,rules_tokens:80,skills_count:1,skills_index_tokens:10,skills_full_tokens:40,mcp_count:1,mcp_enabled:1,mcp_tokens:null,mcp_status:'not_active_harness',partial_total_tokens:90,is_partial:true},
  {agent:'claude',label:'Claude Code',detected:true,rules_bytes:360,rules_tokens:90,skills_count:1,skills_index_tokens:12,skills_full_tokens:60,mcp_count:2,mcp_enabled:2,mcp_tokens:null,mcp_status:'not_active_harness',partial_total_tokens:102,is_partial:true},
  {agent:'dsh',label:'DeepSeek Harness',detected:true,rules_bytes:180,rules_tokens:45,skills_count:0,skills_index_tokens:0,skills_full_tokens:0,mcp_count:1,mcp_enabled:1,mcp_tokens:null,mcp_status:'not_active_harness',partial_total_tokens:45,is_partial:true},
  {agent:'agents',label:'共享 ~/.agents',detected:true,rules_bytes:0,rules_tokens:0,skills_count:0,skills_index_tokens:0,skills_full_tokens:0,mcp_count:0,mcp_enabled:0,mcp_tokens:null,mcp_status:'none',partial_total_tokens:0,is_partial:false}
 ],
 summary:{detected_agents:5,total_agents:5,total_mcp:6,total_skills:3,unique_skills:1,drift_skills:1,total_rules:4,total_rules_tokens:335,total_hooks_events:3,privacy_skipped:1},
 warnings:['测试提示 '+xssProbe]
}
const parent={postMessage(m){
 if(!m.id)return
 called=m.params.name
 calls.push(called)
 if(called==='center_report')reports.push(m.params.arguments)
 let result=state
 if(called==='center_report')result={markdown:'体检明细',path:m.params.arguments.save?'reports/audit-demo.md':''}
 else if(called==='center_doctor')result=m.params.arguments.key==='ecosystem'?ecoMock:{scene:'STM32 调试',toolchains:{'arm-none-eabi-gcc':true,openocd:false},serial_ports:['COM3'],solidworks_years:['2024'],warnings:[],bridges:{'rosbridge (127.0.0.1:9090)':false}}
 else if(called==='center_manifest')result=m.params.arguments.key==='export'?{manifest:{schema:'codex-mcp-manifest/v1',scene:'STM32 调试',required:['platformio'],recommended:[],env_vars:[]}}:{diff:{scene:'STM32 调试',active:['platformio'],inactive:[],missing_install:[],unknown:[],missing_env:[]}}
 else if(called==='center_migrate'){
  const k=m.params.arguments.key
  if(k==='scan')result={sources:['antigravity'],items:[{id:'ag_demo',source:'antigravity',transport:'本地',command_name:'node',env_keys:['KEY'],has_placeholders:false,valid_id:true,already_in_codex:false}]}
  else if(k==='export')result={template:'{"mcpServers":{}}'}
  else{
   let parsed=null;try{parsed=JSON.parse(k)}catch{}
   if(parsed&&parsed.action){
    ecoMigrates.push(parsed)
    if(parsed.action==='skill-meta')result={ok:true,meta:{...ecoMock.skills.find(s=>s.name===parsed.name).meta,...parsed.patch}}
    else if(parsed.action==='skill-sync-batch')result={ok:true,synced:parsed.items,skipped:[],failed:[]}
    else if(parsed.action==='skill-sync')result={ok:true,status:'synced',name:parsed.name,from:parsed.from,to:parsed.to,target:'~/.agents/skills/'+parsed.name+'/SKILL.md',bytes:200,sha256:'1111aaaa'}
    else if(parsed.action==='export-external')result={template:'{"mcpServers":{"demo":{"env":{"KEY":"<SET_VALUE>"},"note":"'+xssProbe+'"}}}',env_keys:['KEY'],target:parsed.source==='claude'?'~/.claude.json':'~/.dsh/mcp_connector.json'}
    else if(parsed.action==='import-external')result={...state,imported:parsed.ids,skipped:{},env_keys:['CLAUDE_TOKEN'],source:parsed.source}
   }else result={...state,imported:['ag_demo']}
  }
 }
 else if(called==='center_upgrade')result={message:'尚未检查',auto:false,previous:'1.9.1'}
 else if(called==='center_test')result={result:'ok'}
 queueMicrotask(()=>dispatch('message',{source:parent,data:{jsonrpc:'2.0',id:m.id,result:{structuredContent:result}}}))
}}
const ctx={parent,__SCENES__:require("./scenes.json"),__STATE__:state,setTimeout,clearTimeout,addEventListener,localStorage,matchMedia,document:doc}
vm.runInNewContext(code,ctx)
setImmediate(async()=>{
 assert.deepEqual(calls.slice(-2),['center_list','center_upgrade'])
 assert(!calls.includes('center_doctor'),'startup must not trigger ecosystem scan')
 assert(page.includes('<title>MCP & Skills 集成管理工作台 · MCP 管理中心</title>'))
 assert(page.includes('id="workspaceSwitch" class="ws-switch" role="tablist"'))
 assert.deepEqual([...page.matchAll(/<dialog id="([^"]+)"/g)].map(m=>m[1]),['modal','info','palette','skillMetaDlg'])
 assert(!page.includes('ecoClose'))
 assert(!els.mcpWorkspace.hidden&&els.skillsWorkspace.hidden&&els.eco.hidden)
 assert.equal(els.wsMcp.tabIndex,0)
 assert.equal(els.wsSkills.tabIndex,-1)
 assert(treeText(els.signalRail.children[0]).includes('Skills 尚未扫描'))
 assert(treeText(els.signalRail.children[1]).includes('总账含 Rules + Skills 粗估'))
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
 const themes=Array.from(css.matchAll(/:root(?::not\(\[data-theme="dark"\]\)|\[data-theme="light"\])?\s*\{([^}]+)\}/g),m=>Object.fromEntries(
   Array.from(m[1].matchAll(/--([\w-]+):([^;]+);/g),v=>[v[1],v[2]])))
 assert.equal(themes.length,3)
 assert.deepEqual(Object.keys(themes[0]).sort(),Object.keys(themes[1]).sort())
 assert.deepEqual(Object.keys(themes[1]).sort(),Object.keys(themes[2]).sort())
 assert.deepEqual(themes[1],themes[2])
 function luminance(rgb){
   const [r,g,b]=rgb.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
   return .2126*r+.7152*g+.0722*b
 }
 for(const theme of themes){
   const rgb=key=>{
     const hex=theme[key].slice(1)
     return (hex.length===3?hex.replace(/./g,'$&$&'):hex).match(/../g).map(x=>parseInt(x,16))
   }
   const surfaces=['bg','surface','surface-2','surface-3','accent-soft','accent-2-soft','danger-soft']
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
   check('accent-2',[...surfaces,'accent-2-soft'])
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
 ctx.renderUpdateProgress(upBox,{pending:true,step:2,total:4,elapsed:3,percent:68,status:'正在下载 v2.2.1 发行包…',detail:'84 KB / 123 KB'})
 assert.equal(upBox.children[0].dataset.state,'running')
 assert.equal(upBox.children[0].children[1].id,'upBar')
 assert.equal(upBox.children[0].children[1].value,68)
 assert(upBox.children[0].children[2].children[0].textContent.includes('84 KB / 123 KB'))

 // v2.2.0 Probe Station UI tests: P0-1 Palette, P0-2 Signal Rail, P0-3 Theme/Density, P1-4 Drawer/Danger/Toast, P1-5 Statline/Counts/Shortcuts
 els.info.close();els.modal.close();els.palette?.close()
 // P0-3 Theme & Density + storage fallback
 assert.equal(els.themeSwitch.children.length,3)
 assert.equal(els.densitySwitch.children.length,2)
 els.themeSwitch.children[1].onclick()
 assert.equal(doc.documentElement.getAttribute('data-theme'),'light')
 assert.equal(els.themeSwitch.children[1].ariaPressed,'true')
 assert.equal(store.get('mcp-center:v1:theme'),'light')
 els.themeSwitch.children[2].onclick()
 assert.equal(doc.documentElement.getAttribute('data-theme'),'dark')
 els.themeSwitch.children[0].onclick()
 assert.equal(doc.documentElement.getAttribute('data-theme'),null)
 const gridBefore=els.grid.children.length
 els.densitySwitch.children[1].onclick()
 assert.equal(doc.documentElement.dataset.density,'compact')
 assert.equal(els.densitySwitch.children[1].ariaPressed,'true')
 assert.equal(store.get('mcp-center:v1:density'),'compact')
 assert.equal(els.grid.children.length,gridBefore)
 els.densitySwitch.children[0].onclick()
 assert.equal(doc.documentElement.dataset.density,'')
 // Storage throw fallback (both read/write throw AND write-only throw with getItem returning null)
 const origSet=localStorage.setItem,origGet=localStorage.getItem
 localStorage.setItem=()=>{throw Error('blocked')};localStorage.getItem=()=>{throw Error('blocked')}
 ctx.applyTheme('dark',false)
 assert.equal(doc.documentElement.getAttribute('data-theme'),'dark')
 localStorage.getItem=()=>null
 ctx.applyDensity('compact',false)
 assert.equal(doc.documentElement.dataset.density,'compact')
 assert.equal(ctx.storageGet('mcp-center:v1:density'),'compact')
 ctx.applyDensity('standard',false)
 localStorage.setItem=origSet;localStorage.getItem=origGet

 // P1-4 Toast cap at 3, infoClose, modal danger tone
 els.toasts.replaceChildren()
 for(let i=0;i<5;i++)ctx.toast('msg-'+i)
 assert.equal(els.toasts.children.length,3)
 assert.equal(els.toasts.children[0].textContent,'msg-2')
 els.info.showModal()
 els.infoClose.onclick()
 assert.equal(els.info.open,false)
 assert.equal(els.body.children.length,0)
 ctx.ask('remove',{id:'test0',title:'服务0'},'卸载')
 assert.equal(els.modal.dataset.tone,'danger')
 els.modal.close()
 ctx.ask('on',{id:'test1',title:'服务1'},'启用')
 assert.equal(els.modal.dataset.tone,'default')
 els.modal.close()

 // P0-2 Signal Rail (4 budget states + local check + spike + buttons)
 state.rows=[
  {id:'platformio',title:'PlatformIO',installed:true,editable:true,test:true,active:true,cat:'嵌入式',desc:'编译',origin:'用户配置'},
  {id:'heavy-srv',title:'Heavy Server',installed:true,editable:true,test:true,active:true,cat:'开发工具',desc:'重载服务',origin:'用户配置'}
 ]
 state.orphans={count:0,bytes:0};state.interrupted=[];state.warn=''
 state.checks={platformio:{tools:4,tokens:200,ms:55,top3_pct:40},'heavy-srv':{tools:35,tokens:4500,ms:3200,top3_pct:70}}
 vm.runInNewContext('measured.clear()',ctx)
 ctx.syncChecks(state)
 // State 1: unset (budget_limit = 0)
 state.budget={tokens:4700,tools:39,measured:2,unmeasured:0};state.budget_limit=0;state.trend=[{tokens:4700}]
 ctx.render()
 assert.equal(els.signalRail.children.length,3)
 const railText=c=>JSON.stringify(c,(k,v)=>k==='_parent'?undefined:v)
 assert(railText(els.signalRail.children[0]).includes('已启用 2 / 已安装 2'))
 assert(railText(els.signalRail.children[1]).includes('未设上限'))
 assert(railText(els.signalRail.children[1]).includes('粗估，非实际对话用量'))
 assert(railText(els.signalRail.children[2]).includes('配置检查正常'))
 assert(railText(els.signalRail.children[2]).includes('不代表服务连接成功'))
 // State 2: ok (<= 0.7L)
 state.budget_limit=10000;ctx.render()
 const trackOk=els.signalRail.children[1].children[2]
 assert.equal(trackOk.dataset.level,'ok')
 assert.equal(trackOk.getAttribute('role'),'progressbar')
 assert.equal(trackOk.getAttribute('aria-valuemax'),'10000')
 assert.equal(trackOk.getAttribute('aria-valuenow'),'4700')
 // State 3: warn (0.7L - L)
 state.budget_limit=6000;ctx.render()
 assert.equal(els.signalRail.children[1].children[2].dataset.level,'warn')
 assert(railText(els.signalRail.children[1]).includes('偏高'))
 // State 4: danger (> L) + trend spike
 state.budget_limit=4000;state.trend=[{tokens:2000},{tokens:4700}];ctx.render()
 assert.equal(els.signalRail.children[1].children[2].dataset.level,'danger')
 assert(railText(els.signalRail.children[1]).includes('超出 700'))
 assert(railText(els.signalRail.children[2]).includes('Δ +135%'))
 assert(railText(els.signalRail.children[2]).includes('趋势激增'))
 assert(!railText(els.signalRail.children[2]).includes('配置检查正常'))
 // Signal Rail direct action buttons
 const railBudgetBtn=els.signalRail.children[1].children[0].children[1].children.find(x=>x.textContent==='设置预算')
 railBudgetBtn.onclick()
 assert.equal(els.body.children[0].textContent,'上下文预算护栏')
 els.info.close()
 const railReportBtn=els.signalRail.children[2].children[0].children[1].children.find(x=>x.textContent==='查看报告')
 railReportBtn.onclick()
 assert.equal(els.body.children[0].textContent,'变更与报告')
 els.info.close()

 // P1-5 Card statline (normal vs heavy warn vs unmeasured) & category chip counts & '/' + Esc search
 state.rows.push({id:'unmeasured-srv',title:'Unmeasured',installed:true,editable:true,test:true,active:false,cat:'开发工具',desc:'未测项',origin:'用户配置',market:true})
 els.tabs.children[0].onclick()
 const normalCard=els.grid.children[0],heavyCard=els.grid.children[1],unmCard=els.grid.children[2]
 const normalStat=normalCard.children.find(x=>x.className?.includes('statline'))
 const heavyStat=heavyCard.children.find(x=>x.className?.includes('statline'))
 const unmStat=unmCard.children.find(x=>x.className?.includes('statline'))
 assert(normalStat&&!normalStat.className.includes('warn'))
 assert(normalStat.children.some(x=>x.textContent==='4 工具'))
 assert(normalStat.children.some(x=>x.textContent==='~200 tok'))
 assert(normalStat.children.some(x=>x.textContent==='55 ms'))
 assert(heavyStat&&heavyStat.className.includes('warn'))
 assert.equal(unmStat,undefined)
 assert.equal(els.cats.children[0].textContent,'全部 3')
 assert.equal(els.cats.children[1].textContent,'嵌入式 1')
 assert.equal(els.cats.children[2].textContent,'开发工具 2')
 els.tabs.children[1].onclick()
 assert(els.cats.children[0].textContent.startsWith('全部 '))
 assert.equal(els.cats.children.at(-1).tagName,'SELECT')
 els.tabs.children[0].onclick()
 els.q.focused=false
 dispatch('keydown',{key:'/',target:{tagName:'BODY'},preventDefault(){}})
 assert.equal(els.q.focused,true)
 els.q.focused=false
 dispatch('keydown',{key:'/',target:{tagName:'INPUT'},preventDefault(){}})
 assert.equal(els.q.focused,false)
 els.q.value='heavy';els.q.oninput()
 assert.equal(els.grid.children.length,1)
 els.q.onkeydown({key:'Escape',preventDefault(){}})
 assert.equal(els.q.value,'')
 assert.equal(els.grid.children.length,3)

 // P0-1 Command Palette: Ctrl+K open, zero RPC, fuzzy filter, arrow nav, Enter opens details, no dialog stacking
 const rpcBeforePal=calls.length
 dispatch('keydown',{key:'k',ctrlKey:true,preventDefault(){}})
 assert.equal(els.palette.open,true)
 assert.equal(calls.length,rpcBeforePal)
 els.paletteQ.value='plat';els.paletteQ.oninput()
 assert.equal(calls.length,rpcBeforePal)
 assert.equal(els.paletteQ.getAttribute('aria-activedescendant'),'pal-opt-0')
 els.paletteQ.onkeydown({key:'ArrowDown',preventDefault(){}})
 els.paletteQ.onkeydown({key:'ArrowUp',preventDefault(){}})
 assert.equal(els.paletteQ.getAttribute('aria-activedescendant'),'pal-opt-0')
 els.paletteQ.onkeydown({key:'Enter',preventDefault(){}})
 assert.equal(els.palette.open,false)
 assert.equal(els.info.open,true)
 assert.equal(calls.length,rpcBeforePal)
 // Must NOT stack palette over open #info dialog
 dispatch('keydown',{key:'k',ctrlKey:true,preventDefault(){}})
 assert.equal(els.palette.open,false)
 els.info.close()
 // Esc closes palette
 dispatch('keydown',{key:'k',metaKey:true,preventDefault(){}})
 assert.equal(els.palette.open,true)
 dispatch('keydown',{key:'Escape',preventDefault(){}})
 assert.equal(els.palette.open,false)
 // Maintenance guard when !undo + IME composition guard + Ctrl+Alt+K ignore + pal-group role + fuzzy short-word precision
 state.undo=false;ctx.render()
 dispatch('keydown',{key:'k',ctrlKey:true,altKey:true,preventDefault(){}})
 assert.equal(els.palette.open,false)
 dispatch('keydown',{key:'k',ctrlKey:true,preventDefault(){}})
 els.paletteQ.value='撤销';els.paletteQ.oninput()
 const palGroup=els.paletteList.children.find(x=>x.className==='pal-group')
 assert.equal(palGroup.getAttribute('role'),'presentation')
 const undoOpt=els.paletteList.children.find(x=>x.className==='pal-item')
 assert.equal(undoOpt.getAttribute('aria-disabled'),'true')
 // IME isComposing / keyCode 229 must not execute or close palette, nor clear #q
 els.paletteQ.onkeydown({key:'Enter',isComposing:true,preventDefault(){}})
 els.paletteQ.onkeydown({key:'Escape',keyCode:229,preventDefault(){}})
 assert.equal(els.palette.open,true)
 // Short-word exact title/ID beats enabled desc subsequence
 state.rows=[
  {id:'enabled-a',title:'Alpha Service',installed:true,editable:true,test:true,active:true,cat:'系统',desc:'generates item tracking',origin:'用户配置'},
  {id:'git',title:'Git MCP',installed:false,editable:true,test:true,active:false,cat:'开发工具',desc:'Git 操作',origin:'目录'}
 ]
 els.paletteQ.value='git';els.paletteQ.oninput()
 const firstHit=els.paletteList.children.find(x=>x.className==='pal-item')
 assert(firstHit.children[0].children[0].textContent==='Git MCP')
 els.palette.close()
 els.q.value='测试';els.q.onkeydown({key:'Escape',isComposing:true,preventDefault(){}})
 assert.equal(els.q.value,'测试')
 els.q.onkeydown({key:'Escape',preventDefault(){}})
 assert.equal(els.q.value,'')

 // Workspace navigation, cache, XSS text safety and single-layer dialogs
 // 1. Command Palette has 生态中枢 group strictly between 面板 and 偏好, zero RPC on open/filter
 const rpcBeforeEcoPal=calls.length
 dispatch('keydown',{key:'k',ctrlKey:true,preventDefault(){}})
 assert.equal(els.palette.open,true)
 assert.equal(calls.length,rpcBeforeEcoPal)
 const palGroups=els.paletteList.children.filter(x=>x.className==='pal-group').map(x=>x.textContent)
 assert(palGroups.includes('生态中枢'))
 assert(palGroups.indexOf('面板')<palGroups.indexOf('生态中枢'))
 assert(palGroups.indexOf('生态中枢')<palGroups.indexOf('偏好'))
 els.palette.close()

 // 2. Open #eco via #ecoBtn -> calls center_doctor(ecosystem), renders 4 views with pure textContent (zero innerHTML)
 function walk(node,fn){fn(node);for(const c of node.children||[])walk(c,fn)}
 function treeText(node){let out='';walk(node,n=>{if(n.textContent)out+=' '+n.textContent});return out}
 const keyTab=key=>els.workspaceSwitch.onkeydown({key})
 const scans=()=>calls.filter(x=>x==='center_doctor').length
 const beforeScan=scans()
 for(const label of ['MCP 服务','Skills 技能','多 Agent 生态']){
  assert(ctx.buildPaletteItems('').some(([,items])=>items.some(item=>item.title==='切换到「'+label+'」')))
 }
 vm.runInNewContext('busy=true',ctx)
 keyTab('ArrowRight')
 assert(!els.skillsWorkspace.hidden&&els.mcpWorkspace.hidden&&els.eco.hidden)
 assert.equal(els.wsSkills.tabIndex,0)
 assert.equal(doc.activeElement,els.wsSkills)
 assert.equal(scans(),beforeScan)
 keyTab('End')
 assert(!els.eco.hidden&&els.skillsWorkspace.hidden)
 assert(vm.runInNewContext('ecoWanted',ctx))
 vm.runInNewContext('busy=false;render()',ctx)
 keyTab('ArrowLeft');keyTab('Home')
 assert(!els.mcpWorkspace.hidden)
 els.ecoBtn.onclick()
 await new Promise(setImmediate)
 assert.equal(scans(),beforeScan+1)
 assert(!els.eco.hidden&&els.mcpWorkspace.hidden)
 assert(els.summary.textContent.includes('Skills 唯一 1（漂移 1）'))
 assert(treeText(els.signalRail.children[0]).includes('Skills 唯一 1 · 漂移 1'))
 assert(treeText(els.signalRail.children[2]).includes('技能漂移 1'))
 assert.equal(els.signalRail.children.length,3)
 assert.equal(called,'center_doctor')
 assert.equal(els.ecoTabs.children.length,4)
 assert.deepEqual(els.ecoTabs.children.map(b=>b.textContent),['概览','规则与 Hooks','上下文总账','MCP 互通'])
 assert.equal(els.ecoBody.children[0].children.length,4)
 assert.equal(els.ecoBody.children[1].children.length,5)
 assert.equal(els.ecoTabs.children[0].ariaSelected,'true')
 // View 1: Overview (5 agents + privacy note + XSS probe kept as plain textContent)
 const ovText=treeText(els.ecoBody)
 assert(ovText.includes('Claude Code')&&ovText.includes('DeepSeek Harness')&&ovText.includes('~/.claude/settings.json'))
 assert(ovText.includes(xssProbe))
 walk(els.ecoBody,n=>assert.equal(n.innerHTML,undefined,'ecoBody must never use innerHTML'))
 // Inline ecosystem supports the palette and does not focus hidden MCP search.
 const cached=calls.length
 dispatch('keydown',{key:'k',ctrlKey:true})
 assert(els.palette.open)
 dispatch('keydown',{key:'k',ctrlKey:true})
 assert(els.palette.open)
 els.q.focused=false
 dispatch('keydown',{key:'/'})
 assert(!els.q.focused)
 els.paletteQ.value='pcb-check';els.paletteQ.oninput()
 assert(treeText(els.paletteList).includes('Skills 技能'))
 els.paletteQ.onkeydown({key:'Enter',preventDefault(){}})
 assert(!els.skillsWorkspace.hidden&&els.info.open&&!els.palette.open)
 assert(treeText(els.body).includes('pcb-check'))
 els.info.close()
 const railGo=i=>els.signalRail.children[i].children.at(-1).children[1].onclick()
 railGo(1);assert(!els.eco.hidden&&els.ecoTabs.children[2].ariaSelected==='true')
 dispatch('keydown',{key:'/'})
 assert(!els.q.focused)
 railGo(2);assert.equal(vm.runInNewContext('skillView.filters.status',ctx),'drift')
 vm.runInNewContext('skillView.filters={}',ctx)
 els.wsMcp.onclick();railGo(0)
 assert.equal(calls.length,cached)
 assert.equal(els.wsSkills.getAttribute('aria-selected'),'true')
 assert.equal(els.skillsBody.children[0].children.length,5)
 const skillGrid=els.skillsBody.children[2].children[1]
 assert.equal(skillGrid.className,'skill-grid')
 assert.equal(skillGrid.children[0].children.find(n=>n.className==='skill-matrix').children.length,5)
 assert.equal(skillGrid.children[0].children[0].children[0].children[0].tagName,'SVG')
 assert(page.includes('minmax(min(100%,340px),1fr)')&&page.includes('minmax(min(100%,300px),1fr)'))
 assert(page.includes('content-visibility:auto')&&page.includes('.skill-tools{position:sticky'))
 dispatch('keydown',{key:'/'})
 assert.equal(doc.activeElement,doc.getElementById('ecoSkillQ'))
 await els.skillsRefresh.onclick();await els.ecoRefresh.onclick()
 assert.equal(scans(),beforeScan+3)
 // Skills confirmation and sync
 const skText=treeText(els.skillsBody)
 assert(skText.includes('PCB Check')&&skText.includes('存在漂移')&&skText.includes('1111aaaa'))
 assert(skText.includes(xssProbe))
 walk(els.skillsBody,n=>assert.equal(n.innerHTML,undefined))
 let syncBtn=null
 walk(els.skillsBody,n=>{if(n.textContent==='同步 SKILL.md')syncBtn=n})
 assert(syncBtn)
 const migratesBeforeCancel=ecoMigrates.length
 syncBtn.onclick()
 assert.equal(els.modal.open,true)
 const focusBeforeModal=doc.activeElement
 dispatch('keydown',{key:'k',ctrlKey:true})
 dispatch('keydown',{key:'/'})
 assert(!els.palette.open&&doc.activeElement===focusBeforeModal)
 assert(els.detail.textContent.includes('~/.codex/skills/pcb-check/SKILL.md'))
 // Escape while #modal is open on top of Skills must preserve the workspace
 dispatch('keydown',{key:'Escape',preventDefault(){}})
 assert.equal(!els.skillsWorkspace.hidden,true)
 els.cancel.onclick()
 assert.equal(els.modal.open,false)
 assert.equal(ecoMigrates.length,migratesBeforeCancel)
 // Now confirm skill-sync & verify #ecoStatus preserved after refreshEco(true)
 syncBtn.onclick()
 els.yes.onclick()
 await new Promise(setImmediate)
 await new Promise(setImmediate)
 assert.equal(ecoMigrates.at(-1).action,'skill-sync')
 assert.equal(ecoMigrates.at(-1).overwrite,false)
 assert(els.ecoStatus.textContent.includes('已同步 pcb-check'))

 // Workbench uses legacy rows and enriched plugin rows together.
 {
  const tick=()=>new Promise(setImmediate)
  const nodes=pred=>{const out=[];walk(els.skillsBody,n=>{if(pred(n))out.push(n)});return out}
  const find=pred=>{const n=nodes(pred)[0];assert(n,String(pred));return n}
  const click=text=>find(n=>n.textContent===text&&n.tagName==='BUTTON').onclick()
  const byId=id=>find(n=>n.id===id)
  const cards=()=>nodes(n=>n.className?.includes('eco-skill'))
  const plugin={name:'a-data',display_name:'Alpha',agents:['codex'],sources:{codex:{origin:'plugin:charts',bytes:16384,sha256:'feedbeef',logical_path:xssProbe}},
   auto_category:'data',auto_category_label:'数据与分析',effective_category:'data',effective_category_label:'数据与分析',category_basis:['tags +16'],
   effective_tags:['abc'],auto_tags:['abc'],meta:{note:xssProbe}}
  ecoMock.skills.push(plugin)
  ecoMock.skill_categories={data:'数据与分析',other:'其他'}
  ctx.renderEco()
  assert.equal(cards().length,2)
  const group=find(n=>n.getAttribute('aria-expanded')==='true')
  group.onclick();assert.equal(group.getAttribute('aria-expanded'),'false');assert.equal(cards().length,1)
  group.onclick()
  const q=byId('ecoSkillQ')
  q.value='charts alpha';q.oninput({isComposing:true});assert.equal(cards().length,2)
  q.oncompositionend();assert.equal(cards().length,1)
  q.onkeydown({key:'Escape',keyCode:229});assert(q.value)
  q.onkeydown({key:'Escape'});assert.equal(q.value,'');assert(!els.skillsWorkspace.hidden)
  click('插件附带 1');click('重载 1')
  assert(treeText(byId('ecoSkillSummary')).includes('1 / 2'))
  click('Claude Code 0');assert.equal(cards().length,0)
  click('重置筛选');click('按宿主');assert.equal(cards().length,3)
  click('按性质');assert.equal(cards().length,2)
  click('平铺')
  const sort=find(n=>n.ariaLabel==='排序')
  for(const [key,first] of [['count','PCB Check'],['drift','PCB Check'],['size','Alpha'],['name','Alpha'],['favorite','Alpha']]){
   sort.value=key;sort.onchange();assert(treeText(cards()[0]).includes(first))
  }
  const tag=find(n=>n.ariaLabel==='标签')
  tag.value='abc';tag.onchange();assert.equal(cards().length,1)
  const prior=calls.length
  click('详情');assert(els.info.open&&treeText(els.body).includes('tags +16')&&treeText(els.body).includes(xssProbe))
  dispatch('keydown',{key:'Escape'});assert(!els.skillsWorkspace.hidden);els.info.close()
  click('分类与标签')
  for(const key of ['Escape','/','k'])dispatch('keydown',{key,ctrlKey:key==='k'})
  assert(!els.skillsWorkspace.hidden&&!els.palette.open&&!els.q.focused)
  for(const bad of ['x/y','x\\y','x:y','x<y','x>y','a\tb','a'.repeat(21),Array(9).fill('a').join(',')]){
   els.skillTags.value=bad;els.skillSave.onclick();assert(els.skillError.textContent)
  }
  els.skillCancel.onclick();assert.equal(calls.length,prior)
  click('分类与标签');els.skillCustom.value='本地';els.skillCategory.value='other';els.skillSave.onclick()
  assert.equal(calls.length,prior)
  els.skillAuto.onclick();els.skillCustom.value='常用';els.skillTags.value='one,two'
  els.skillSave.onclick();els.skillSave.onclick();await tick()
  assert.equal(calls.length,prior+1);assert(!els.skillMetaDlg.open)
  assert(treeText(els.skillsBody).includes('常用'))
  click('☆ 收藏');await tick();assert(treeText(els.skillsBody).includes('★ 已收藏'))
  click('重置筛选');click('按功能')
  const batch=()=>click('批量补齐当前筛选结果')
  batch();assert(!els.modal.open&&els.ecoStatus.textContent.includes('没有缺失'))
  const target=find(n=>n.ariaLabel==='补齐目标')
  target.value='agents';target.onchange()
  ctx.batchSkills(Array(51).fill(ctx.normalizeSkill(plugin)),'agents')
  assert(!els.modal.open&&els.ecoStatus.textContent.includes('50'))
  find(n=>n.getAttribute('aria-expanded')==='true').onclick()
  batch();assert(els.modal.open&&els.detail.textContent.includes('a-data')&&els.detail.textContent.includes('pcb-check'))
  const before=calls.length
  els.cancel.onclick();assert.equal(calls.length,before)
  batch();els.yes.onclick();els.yes.onclick();await tick()
  assert.equal(calls.length,before+2)
  assert.equal(ecoMigrates.at(-1).action,'skill-sync-batch')
  assert.equal(ecoMigrates.at(-1).overwrite,false)
  assert.equal(ecoMigrates.at(-1).items.length,2)
  assert(els.ecoStatus.textContent.includes('已补齐 2'))
  for(const root of Object.values(els))walk(root,n=>assert.strictEqual(n.innerHTML,undefined))
  ecoMock.skills.pop()
  console.log('Skills: IME, facets, groups, sorting, details, metadata, batch, XSS OK')
 }

 els.wsEco.onclick()
 // View 3: Rules & Hooks
 els.ecoTabs.children[1].onclick()
 const ruText=treeText(els.ecoBody)
 assert(ruText.includes('AGENTS.md')&&ruText.includes('CLAUDE.md')&&ruText.includes('隐私跳过')&&ruText.includes('PreToolUse: 2'))

 // View 4: Context Ledger
 els.ecoTabs.children[2].onclick()
 const leText=treeText(els.ecoBody)
 assert(leText.includes('部分合计')&&leText.includes('MCP 未测')&&leText.includes('MCP 实测 ~200 tok'))

 // View 5: MCP Interop (import-external confirm modal + export-external template)
 els.ecoTabs.children[3].onclick()
 const mcpText=treeText(els.ecoBody)
 assert(mcpText.includes('claude_safe')&&mcpText.includes('参数疑似含密钥不可导入'))
 const checkboxes=[]
 walk(els.ecoBody,n=>{if(n.type==='checkbox')checkboxes.push(n)})
 assert.equal(checkboxes[0].disabled,false)
 assert.equal(checkboxes[1].disabled,true)
 checkboxes[0].checked=true
 let impBtn=null,expClaudeBtn=null
 walk(els.ecoBody,n=>{
  if(n.textContent==='导入选中项到当前宿主')impBtn=n
  if(n.textContent?.includes('导出 Claude Code 模板'))expClaudeBtn=n
 })
 assert(impBtn&&expClaudeBtn)
 // Cancel import -> zero RPC
 const beforeImp=ecoMigrates.length
 impBtn.onclick()
 assert.equal(els.modal.open,true)
 assert(els.detail.textContent.includes('env_vars'))
 els.cancel.onclick()
 assert.equal(ecoMigrates.length,beforeImp)
 // Confirm import & verify #ecoStatus preserved after refreshEco(true)
 impBtn.onclick()
 els.yes.onclick()
 await new Promise(setImmediate)
 await new Promise(setImmediate)
 assert.equal(ecoMigrates.at(-1).action,'import-external')
 assert.deepEqual(ecoMigrates.at(-1).ids,['claude_safe'])
 assert(els.ecoStatus.textContent.includes('已导入 1 项'))
 // Export Claude template -> pure textContent (no innerHTML), contains <SET_VALUE>
 expClaudeBtn.onclick()
 await new Promise(setImmediate)
 assert.equal(ecoMigrates.at(-1).action,'export-external')
 assert(treeText(els.ecoBody).includes('<SET_VALUE>'))
 walk(els.ecoBody,n=>assert.equal(n.innerHTML,undefined))

 // Escape leaves the active workspace unchanged
 dispatch('keydown',{key:'Escape',preventDefault(){}})
 assert(!els.eco.hidden&&els.skillsWorkspace.hidden&&els.mcpWorkspace.hidden)

 // Static CSS vh fallback check before dvh
 assert(page.includes('max-height:min(88vh,900px);max-height:min(88dvh,900px)'))
 assert(page.includes('height:100vh;height:100dvh'))

 console.log('UI mock: tabs, search, confirmation, bridge, ranking, details, manual, npm, palette, rail, theme/density, drawer/toast, statline, ecosystem OK')
})
