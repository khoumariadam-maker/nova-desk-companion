'use strict'
Object.assign(paths,{
 brain:'M12 5C10 0 4 2 5 7C0 8 1 15 4 16C3 22 10 23 12 19C14 23 21 22 20 16C23 15 24 8 19 7C20 2 14 0 12 5V19M5 7q4 0 4 3m10-3q-4 0-4 3M4 16q4 1 4-2m12 2q-4 1-4-2',
 face:'M4 5Q12 3 20 5Q23 12 20 19Q12 21 4 19Q1 12 4 5M8 10v4m8-4v4',
 motor:'M5 18a9 9 0 1 1 14 0M12 12l5-5M3 12h2m14 0h2M12 5V3M9 20h6',
 wave:'M3 10v4m4-8v12m5-16v20m5-16v12m4-8v4',
 cube:'M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10',
 power:'M6 5h12q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2h2m16 5v4m-10-6-4 5h5l-3 4',
 link:'M8 12h8M9 7H6a5 5 0 0 0 0 10h3m6-10h3a5 5 0 0 1 0 10h-3',
 pet:'M12 20C8 16 2 13 2 8a5 5 0 0 1 10 0a5 5 0 0 1 10 0c0 5-6 8-10 12Z',
 pick:'M12 17V3M6 9l6-6 6 6M4 17v4h16v-4',
 dance:'M9 17V5l11-2v12M9 17a3 3 0 1 1-3-3h3m11 1a3 3 0 1 1-3-3h3',
 moon:'M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12',
 plus:'M4 12h16M12 4v16',minus:'M4 12h16',target:'M12 2v4m0 12v4M2 12h4m12 0h4M12 5a7 7 0 1 1-.01 0'
})
const pages=[
 ['play','bot','Playground'],['brain','brain','Brain'],['face','face','Face Lab'],['motion','motor','Motion Lab'],['audio','wave','Sound Lab'],
 ['sensors','pulse','Sensor Lab'],['ai','flow','AI Lab'],['pcb','chip','PCB Explorer'],['schematic','sch','Schematic'],
 ['power','power','Power Lab'],['mech','cube','Mechanical'],['bom','bom','BOM & cost'],['debug','terminal','Debug console'],['device','link','Device link']]
const scene=$('#scene'),twin=new Twin(scene),joint=new Motion(),panel=$('#panel')
let storage
try{storage=localStorage}catch{}
const mem=new Memory(storage)
let brain,tab='',speed=1,voice=false,seed=42,custom='Idle',pose={...neutral},timeline=[],clip=0,edited=[],sequence='Happy',song='Happy',notes=[],pitch=0
let mode='Simulation',stream=null,linkState='disconnected',firmware='',wireLog=[],sensorHistory=[],recorded=[],recording=false,replay=0,replayStart=0
let chart=[],shaking=0,held=false,drag,preview=0,bucket=0,lastTime=0,renderAt=0,refreshAt=0,sourceTime=0,packetAt=0
const live=()=>mode==='Simulation'
const clock=s=>[Math.floor(s/3600),Math.floor(s/60)%60,Math.floor(s)%60].map(n=>String(n).padStart(2,'0')).join(':')
const fmt=x=>x==null?'—':(+x).toFixed(1)
function bind(id,fn){const e=document.getElementById(id);if(e)e.onclick=fn;return e}
function content(id,v){const n=document.getElementById(id);if(n&&n.textContent!==String(v))n.textContent=v}
const btn=(id,text,key='',cls='')=>'<button id="'+id+'" class="'+cls+'">'+(key?icon(key):'')+text+'</button>'
const group=(name,html)=>'<div class="group">'+(name?'<h3>'+name+'</h3>':'')+html+'</div>'
const row=html=>'<div class="row">'+html+'</div>'
const select=(id,items,val,label=id)=>'<select aria-label="'+label+'" id="'+id+'">'+items.map(k=>'<option '+(k===val?'selected':'')+'>'+k+'</option>').join('')+'</select>'
const toggle=(id,name,v)=>'<label>'+name+'<input type="checkbox" id="'+id+'" '+(v?'checked':'')+'></label>'
const range=(id,name,min,max,v,unit='',step=1)=>'<label class="control">'+name+'<output id="o'+id+'">'+v+unit+'</output><input type="range" min="'+min+'" max="'+max+'" step="'+step+'" data-unit="'+unit+'" id="'+id+'" value="'+v+'"></label>'
const graph=id=>'<canvas class="graph" id="'+id+'" width="580" height="180"></canvas>'
function line(c,data,keys,colors,min,max){
 if(!c)return
 const g=c.getContext('2d'),w=c.width,h=c.height
 g.clearRect(0,0,w,h);g.lineWidth=3;g.lineJoin='round'
 keys.forEach((key,j)=>{
  g.strokeStyle=colors[j];g.beginPath();let gap=true
  data.forEach((p,i)=>{
   if(p[key]==null){gap=true;return}
   const x=i*w/Math.max(1,data.length-1),y=3+(h-6)*clamp((max-p[key])/(max-min),0,1)
   gap?g.moveTo(x,y):g.lineTo(x,y);gap=false
  })
  g.stroke()
 })
}
const palette=['#c0fa6a','#83eaf5','#ff819e','#ffce7b']
function download(name,data){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type:'text/plain'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
function header(name,rows,type='int16_t'){
 download(name+'.h','#pragma once\n#include <stdint.h>\nstatic const '+type+' '+name+'[]['+rows[0].length+'] = {\n'+rows.map(r=>'  {'+r.join(', ')+'}').join(',\n')+'\n};\n')
}
function restart(){
 brain=new Brain(mem,seed,new Date().getHours())
 brain.onChange=f=>{
  if(tab!=='motion'&&live())joint.play(moves[f]||[])
  if(voice&&!brain.focus&&speed===1&&live()&&f!=='Idle')playScore(scores[f]||scores.Tap)
 }
 brain.log('Simulation started · seed '+seed)
 held=false;bucket=0;shaking=0;chart=[];sensorHistory=[]
}
restart()
function interact(k){
 if(!live())return
 if(k==='Shake')shaking=brain.t+1.4
 if(k==='Pick up'||k==='Place')held=k==='Pick up'
 if(k==='Focus'&&brain.focus){brain.focus=0;brain.log('Study interval cancelled')}
 else brain.input(k)
 syncControls()
}
function syncControls(){
 for(const key of ['range','light','battery','temp','rh','target','height']){
  const el=document.getElementById('s-'+key)
  if(!el||el===document.activeElement)continue
  el.value=brain.s[key];content('os-'+key,el.value+el.dataset.unit)
 }
 if($('#charge'))$('#charge').checked=brain.s.charge
 content('study',brain.focus?'End study · '+clock(brain.focus-brain.t):'Study with me · 25 min')
}
for(const [i,[id,k,label]] of pages.entries()){
 if([0,2,7,12].includes(i))$('nav').insertAdjacentHTML('beforeend','<small>'+({0:'Companion',2:'Experiments',7:'Hardware',12:'System'})[i]+'</small>')
 const b=document.createElement('button');b.innerHTML=icon(k)+label;b.id='nav-'+id;b.title=label;b.onclick=()=>go(id);$('nav').append(b)
}
$('nav').insertAdjacentHTML('beforeend','<a href="../simulator/index.html" target="_blank">V1 lab ↗</a>')
function go(id){
 if(!pages.some(a=>a[0]===id))id='play'
 if(tab==='sensors'&&id!==tab)stopMedia()
 tab=id;location.hash=id;clip=0
 const cad=['pcb','schematic','bom'].includes(id)
 $('#center').hidden=$('aside').hidden=cad
 for(const key of ['pcb','schematic','bom'])$('#'+key).hidden=id!==key
 const i=pages.findIndex(a=>a[0]===id)
 $$('nav button').forEach((b,j)=>b.classList.toggle('on',i===j))
 if(innerWidth<=800)$('#nav-'+id).scrollIntoView({block:'nearest',inline:'center'})
 if(cad)return
 $('#title').innerHTML=icon(pages[i][1])+pages[i][2];content('index',String(i+1).padStart(2,'0')+' / 14')
 build();panel.scrollTop=0
}
window.onhashchange=()=>{if(location.hash.slice(1)!==tab)go(location.hash.slice(1))}
function build(){
 const part=panel.scrollTop
 panel.innerHTML=''
 if(!live()&&!['device','sensors','ai','debug','mech'].includes(tab)){
  panel.innerHTML=group(mode+' stream','<p>The behavior simulator is paused. Return to simulation to edit virtual inputs.</p>'+btn('backSim','Return to simulation'))
  bind('backSim',disconnect)
 }else labs[tab]?.()
 panel.scrollTop=part
 panel.querySelectorAll('input[type=range]').forEach(e=>e.addEventListener('input',()=>content('o'+e.id,e.value+e.dataset.unit)))
 const actions=live()?[['Tap','finger'],['Pet','pet'],['Shake','shake'],['Dance','dance']]:[]
 $('#actions').innerHTML=actions.map(([k,ic],i)=>btn('act'+i,k,ic,i?'':'accent')).join('')
 actions.forEach(([k],i)=>bind('act'+i,()=>interact(k)))
 syncControls()
}
const tools=[['minus','Zoom out',()=>zoom(.88)],['plus','Zoom in',()=>zoom(1.14)],['target','Reset view',()=>twin.reset()],['cube','Assembly',()=>go('mech')],['expand','Companion mode',async()=>{
 if(document.fullscreenElement)await document.exitFullscreen()
 else if(document.body.classList.contains('focus'))document.body.classList.remove('focus')
 else try{await $('#stage').requestFullscreen()}catch{document.body.classList.add('focus')}
}]]
tools.forEach(([k,title,click])=>{
 $('#view').insertAdjacentHTML('beforeend',btn('tool-'+k,'',k))
 const b=bind('tool-'+k,click);b.title=title;b.setAttribute('aria-label',title)
})
function zoom(f){twin.zoom=clamp(twin.zoom*f,.45,3)}
scene.onwheel=e=>{e.preventDefault();zoom(e.deltaY<0?1.1:.91)}
scene.oncontextmenu=e=>e.preventDefault()
scene.onpointerdown=e=>{
 const x=e.offsetX,y=e.offsetY,part=twin.hit(x,y)
 const type=e.shiftKey||e.button===2?'pan':tab==='mech'||!live()||!part?'orbit':['Base','Feet','Lid','Light guide'].includes(part)?'lift':'pet'
 drag={x,y,part,type,moved:0,dx:0,t:brain.t,pet:0};scene.setPointerCapture(e.pointerId)
}
scene.onpointermove=e=>{
 if(!drag){
  if(brain.present&&live()&&!cameraStream&&tab==='play'){
   brain.s.target=clamp(2*e.offsetX/scene.clientWidth-1,-1,1);brain.s.height=clamp(1-2*e.offsetY/scene.clientHeight,-1,1)
  }
  return
 }
 const x=e.offsetX,y=e.offsetY,dx=x-drag.x,dy=y-drag.y
 drag.moved+=Math.hypot(dx,dy)
 if(drag.type==='pan'){twin.x+=dx;twin.y-=dy}
 if(drag.type==='orbit'){twin.yaw+=dx*.45;twin.pitch=clamp(twin.pitch+dy*.4,-75,85)}
 if(drag.type==='lift'&&drag.moved>6){
  if(!held)interact('Pick up')
  twin.desk=clamp(twin.desk+dx/twin.scale,-48,48);twin.roll=clamp(-dx,-14,14)
  if(Math.abs(dx)>14&&dx*drag.dx<0&&shaking<brain.t)interact('Shake')
 }else if(drag.type==='pet'&&drag.moved>25&&brain.t>=drag.pet){
  interact('Pet');drag.pet=brain.t+1;drag.moved=0
 }
 Object.assign(drag,{x,y,dx})
}
scene.onpointerup=()=>{
 if(!drag)return
 if(drag.type==='lift'&&held)interact('Place')
 else if(drag.moved<7&&!drag.pet&&drag.type==='pet')interact(brain.t-drag.t>=1.2?'Sleep':'Tap')
 else if(tab==='mech'&&drag.moved<7){twin.selected=drag.part;build()}
 drag=null
}
scene.onpointercancel=()=>{drag=null;held=false}
function emergency(){
 joint.halt();brain.log('Virtual joint stop');$('#stop').classList.add('on');content('stop','Resume')
}
bind('stop',()=>{
 if(!joint.stop)return emergency()
 if(['Servo blocked','Supply dip','Bad configuration'].some(k=>brain.faults.has(k))||brain.s.battery<=3)return brain.log('Clear fault or recharge first')
 joint.stop=false;$('#stop').classList.remove('on');content('stop','Stop')
})
window.addEventListener('keydown',e=>{if(e.key==='Escape')document.body.classList.remove('focus')})
bind('source',()=>go('device'))
bind('history',()=>go('debug'))
function sound(){ $('#sound').innerHTML=icon(voice?'sound':'muted');$('#sound').classList.toggle('on',voice)}
bind('sound',()=>{voice=!voice;sound();if(voice)playScore(scores.Booting)})
sound()
$('#speed').onchange=e=>speed=+e.target.value
function advance(){
 brain.tick()
 if(brain.s.battery<=3&&!joint.stop)emergency()
 const rest=brain.sleep||brain.face==='Sleepy'||brain.face==='Sad'
 joint.step(.05,tab==='motion'?[0,0]:rest?[0,brain.sleep?-17:-9]:brain.gaze.map((v,i)=>v*(i?12:30)))
 if(brain.steps%4===0){
  const s=brain.s,t=brain.t,shake=t<shaking
  const a={ms:t*1000,x:Math.sin(t*20)*(shake?2:.022),y:.013*Math.cos(t*16),z:held?.64:1+.017*Math.cos(t*9),gz:shake?120:0,t:s.temp,rh:s.rh,face:brain.face,range:s.range}
  if(brain.faults.has('Frozen')&&sensorHistory.length)Object.assign(a,sensorHistory.at(-1),{ms:t*1000,face:brain.face})
  else if(brain.blind)for(const k of ['x','y','z','gz','t','rh','range'])a[k]=null
  if(!brain.faults.has('Communication loss'))sample(a)
  if(brain.steps%10===0)chart.push({...brain.m,Power:power(brain).mw/1000})
  if(chart.length>60)chart.shift()
 }
}
function sample(a){
 sensorHistory.push(a);if(sensorHistory.length>180)sensorHistory.shift()
 if(recording){recorded.push({...a});if(recorded.length>=3000)recording=false}
 if(!live()){stream=a;packetAt=performance.now()}
}
function updateReadings(){
 const keys=live()?['Happiness','Energy','Attention','Power']:['x','y','z','t']
 const data=live()?chart:sensorHistory
 if($('#readings').dataset.mode!==mode){
  $('#readings').dataset.mode=mode
  $('#readings').innerHTML=keys.map((k,i)=>'<div><span>'+(['X · g','Y · g','Z · g','Temp · °C'][i]&&live()?k==='Power'?'Est. load':k:['X · g','Y · g','Z · g','Temp · °C'][i])+'</span><b id="val'+i+'"></b><canvas width="240" height="48" id="plot'+i+'"></canvas></div>').join('')
 }
 keys.forEach((k,i)=>{
  const val=live()?i===3?(power(brain).mw/1000).toFixed(2)+' W':Math.round(brain.m[k])+'%':fmt(stream?.[k])
  content('val'+i,val)
  line($('#plot'+i),data,[k],[palette[i]],live()?0:i===3?-10:-3,live()?i===3?4:100:i===3?50:3)
 })
}
function frame(now){
 requestAnimationFrame(frame)
 const dt=Math.min(.5,(now-lastTime)/1000);lastTime=now
 if(live()){
  bucket+=dt*speed
  while(bucket>=.05){advance();bucket-=.05}
 }else if(mode==='Recorded')replayTick(now)
 if(now-renderAt<(brain.faults.has('CPU overload')?110:25))return
 renderAt=now
 let face=live()?brain.face:poses.find(k=>k.toUpperCase()===stream?.face?.toUpperCase())||'Idle'
 let opt=neutral
 if(tab==='face'&&live()){
  if(clip&&timeline.length){
   const item=timeline[Math.floor((now-clip)/850)%timeline.length];face=item.face;opt=item.opt
  }else{face=custom;opt=pose}
 }
 const t=live()?brain.t:now/1000
 const transition=tab==='face'||!live()?1:clamp((t-brain.start)/.18,0,1)
 paintFace(pixel,face,t,opt,tab==='face'||!live()?[0,0]:brain.gaze,transition,true,mem.data.recent.length)
 twin.lift+=((held?16:0)-twin.lift)*.2
 twin.roll*=.88
 twin.draw(live()?joint.pos:[0,0],face,live()?brain.s.light:72,t<shaking?2*Math.sin(31*t):0)
 $('#halo').style.opacity=live()?.18+brain.s.light*.011:1
 $('#shadow').style.cssText='top:'+(scene.clientHeight/2+twin.scale*(68+twin.explode*73)-twin.y-29)+'px;left:'+(scene.clientWidth/2+twin.x+twin.scale*twin.desk)+'px;width:'+twin.scale*165+'px;opacity:'+(twin.lift>6?.48:1)
 for(const c of $$('#screen,#fallback:not([hidden]) canvas'))c.getContext('2d').drawImage(pixel,0,0)
 if(now-refreshAt<140)return
 refreshAt=now
 content('state',!live()&&!stream?'Waiting':face)
 content('clock',clock(live()?t:(stream?.ms||0)/1000))
 content('caption',joint.stop?'Motion stopped':!live()?mode+' · face visualization only':tab==='mech'?'Select a part · Drag to orbit · Shift + drag to pan':held?'Release to set down':tab==='face'?'Expression preview · 128 × 64':brain.why+'  ·  '+Math.round(brain.s.battery)+'% battery')
 content('traceTitle',live()?'Live behavior':mode+' · telemetry')
 updateReadings();refreshLab();syncControls()
}
$('#fallback').hidden=!!twin.gl
window.addEventListener('pagehide',()=>{mem.save();stopMedia();link.close()})
setInterval(()=>mem.save(),15000)
initInstruments();go(location.hash.slice(1));requestAnimationFrame(frame)
