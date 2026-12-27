import fs from 'node:fs/promises'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {createRequire} from 'node:module'
const {chromium}=createRequire(new URL('../../web/package.json',import.meta.url))('@playwright/test')
const dir=path.dirname(fileURLToPath(import.meta.url))
const cases=JSON.parse(await fs.readFile(path.join(dir,'cases.json')))
const name=process.argv[2]
if(!cases[name]||process.argv.length!==3)throw Error('One frozen pair per invocation')
const base='http://127.0.0.1:8011'
const b=await chromium.launch({channel:'chrome',headless:true})
try{
 const pg=await b.newPage({viewport:{width:1440,height:1000}})
 await pg.goto(base)
 await pg.getByText('Télécharger l’ICS').waitFor()
 await pg.getByRole('button',{name:'Démo hors ligne',exact:true}).click()
 await pg.getByRole('button',{name:/En direct/}).click()
 await pg.getByRole('textbox').fill(cases[name].prompt)
 await pg.getByRole('button',{name:'Agentique',exact:true}).click()
 for(const mode of ['agentic','standard']){
  const cfg=await (await pg.request.get(base+'/api/config')).json()
  const cap=mode==='standard'||name==='A'?1:name==='D'?2:3
  if(!cfg.services.nebius.ready||cfg.services.nebius.remaining.calls<cap){console.log('Insufficient headroom');break}
  const folder=path.join(dir,name+'-'+mode)
  try{await fs.access(folder);throw Error('Existing trial')}catch(e){if(e.code!=='ENOENT')throw e}
  const created=pg.waitForResponse(r=>r.request().method()==='POST'&&r.url()===base+'/api/missions')
  if(mode==='agentic')await pg.getByRole('button',{name:'Générer le programme'}).click()
  else{
   await pg.getByRole('button',{name:'Comparer',exact:true}).click()
   await pg.getByRole('button',{name:'Lancer en mode Standard'}).click()
   await pg.getByRole('button',{name:'Continuer'}).click()
  }
  const {id}=await (await created).json()
  let r
  for(let i=0;i<1200;i++){
   r=await (await pg.request.get(base+'/api/missions/'+id)).json()
   if(r.status!=='running')break
   await pg.waitForTimeout(250)
  }
  if(r.status==='running')throw Error('poll timeout')
  console.log(name,mode,r.status,r.trigger,r.usage,r.activated)
  await pg.waitForTimeout(600)
  if(mode==='agentic'){
   await pg.screenshot({path:folder+'/planner.png'})
   await pg.getByRole('button',{name:'Observabilité',exact:true}).click()
   const dec=pg.locator('.trace').filter({hasText:'Décision de l’agent'}).first()
   if(await dec.count())await dec.locator('summary').click()
   await pg.screenshot({path:folder+'/timeline.png'})
   await fs.writeFile(folder+'/panel.txt',await pg.locator('main').innerText())
  }else{
   await pg.screenshot({path:folder+'/comparison.png'})
   await fs.writeFile(folder+'/comparison.txt',await pg.locator('main').innerText())
  }
 }
}finally{await b.close()}
