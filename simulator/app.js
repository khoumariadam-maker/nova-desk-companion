'use strict'
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)]
const cap=s=>s[0]+s.slice(1).toLowerCase()
const paths={
 bot:'M5 6h14q3 0 3 4v7q0 3-3 3H5q-3 0-3-3v-7q0-4 3-4 M12 6V2H9 M8 11v4m8-4v4',
 chip:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
 sch:'M3 3h6v6H3z M15 15h6v6h-6z M9 6h9v9 M6 9v9h9',
 pulse:'M2 12h5l3-9 4 18 3-9h5',flow:'M8 2h8v6H8z M2 16h7v6H2z M15 16h7v6h-7z M12 8v4H5.5v4 M12 12h6.5v4',
 bom:'M4 4h16v16H4zM4 9h16M9 9v11M4 14h16',
 reset:'M3 11a9 9 0 1 1 2 7 M3 4v7h7', muted:'M3 9h4l5-5v16l-5-5H3z M17 9l5 6m0-6-5 6',
 sound:'M3 9h4l5-5v16l-5-5H3z M16 8q4 4 0 8 M19 5q7 7 0 14',
 grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
 finger:'M8 13V5a2 2 0 0 1 4 0v7-4q4-2 4 2 4-1 4 3v3q0 5-5 6h-3q-3 0-5-3l-4-6q-1-4 3-2l2 2 M5 6q0-4 4-5',
 hold:'M12 3a9 9 0 1 1-.01 0 M12 7v5l3 2',shake:'M8 4l9 2-3 15-9-2z M2 8l-1 6m21-4-1 6M3 5l-1 1m19 13-1 1',
 left:'M7 9l9-4 6 13-9 4z M3 8q1-5 7-6M2 4l1 4 4-1',
 right:'M17 9 8 5 2 18l9 4z M21 8q-1-5-7-6m8 2-1 4-4-1',
 arrow:'M5 12h14m-6-6 6 6-6 6',sliders:'M3 7h4m4 0h10M3 17h10m4 0h4 M9 5a2 2 0 1 1-.01 0 M15 15a2 2 0 1 1-.01 0',
 thermo:'M9 13V5a3 3 0 0 1 6 0v8a5 5 0 1 1-6 0 M12 10v7',drop:'M12 2C8 8 5 11 5 15a7 7 0 0 0 14 0c0-4-4-8-7-13z',
 failure:'M3 3l18 18M6 9q-4 4 0 8 M3 6q-6 7 0 14M18 8q3 3 2 6M21 5q3 4 2 8M12 12v9',
 terminal:'M4 6l6 6-6 6m9 0h7',history:'M3 10a9 9 0 1 1 1 7M3 4v6h6M12 7v5l4 2',
 trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15 M10 10v7m4-7v7'
}
function icon(key){return '<svg aria-hidden="true" viewBox="0 0 24 24" class="ico" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.75"><path d="'+paths[key]+'"/></svg>'}
$$('[data-i]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.i)))
const tabs=[['home','bot','Simulator'],['pcb','chip','PCB explorer'],['schematic','sch','Schematic'],['sensors','pulse','Sensors'],['states','flow','State machine'],['bom','bom','BOM']]
function show(id){
  $$('.view').forEach(v=>v.hidden=v.id!==id)
  $$('nav button').forEach(b=>b.classList.toggle('on',b.dataset.page===id))
  location.hash=id
}
for(const [id,k,text] of tabs){
  const b=document.createElement('button')
  b.innerHTML=icon(k)+text;b.dataset.page=id;b.onclick=()=>show(id)
  $('nav').append(b)
}
function route(){show(tabs.some(a=>a[0]===location.hash.slice(1))?location.hash.slice(1):'home')}
window.onhashchange=route;route()
$('#more').onclick=()=>show('sensors')
const robot=new Companion(CONFIG,(name,reason)=>{
  record(reason+' · '+cap(name),'FSM '+name+' ['+reason+']',CONFIG.emotions[name].rgb)
  chirp(CONFIG.emotions[name].hz)
})
const now=()=>performance.now()
let audio, audible=false, serial=false, start=now(), previous=start, frames=0, lastFps=start, lastSample=-100, lastPrint=0
const logs=[[],[]],samples=[]
function timecode(){
  return new Date(now()-start).toISOString().slice(11,19)
}
function record(msg,raw,color){
  for(let i=0;i<2;i++){
    if(!i&&!msg)continue
    logs[i].unshift({time:timecode(),msg:i?raw:msg,color})
    if(logs[i].length>150)logs[i].pop()
  }
  if(msg||serial)printLog()
}
function printLog(){
  const panel=$('.lines')
  panel.classList.toggle('serial',serial)
  panel.innerHTML=logs[+serial].map(({time,msg,color})=>'<div style="--dot:'+(color?'rgb('+color+')':'#98a3af')+'"><time>'+time+'</time><span>'+msg+'</span></div>').join('')||'No events'
  $('#serial').classList.toggle('on',serial);$('#events').classList.toggle('on',!serial)
}
$('#events').onclick=()=>{serial=false;printLog()}
$('#serial').onclick=()=>{serial=true;printLog()}
$('#clear').onclick=()=>{logs[+serial]=[];printLog()}
function chirp(freq){
  if(!audible||!freq)return
  const o=audio.createOscillator(),g=audio.createGain(),t=audio.currentTime
  o.type='sine';o.frequency.value=freq;o.frequency.setValueAtTime(freq*1.25,t+.075)
  g.gain.value=.045;g.gain.exponentialRampToValueAtTime(.0001,t+.19)
  o.connect(g);g.connect(audio.destination);o.start();o.stop(t+.2)
}
$('#sound').onclick=function(){
  audio??=new AudioContext();audio.resume();audible=!audible
  this.innerHTML=icon(audible?'sound':'muted')
  this.title=(audible?'Disable':'Enable')+' sound';this.setAttribute('aria-label',this.title);this.setAttribute('aria-pressed',audible)
  chirp(880)
}
let shakeAt=-5000,tiltAt=-5000,sign=0,releaseAt=Infinity,look=0,lookY=0,simTime=0,tilt=0,swing=0
function environment(){
  for(const [id,field,unit] of [['temp','temp',' °C'],['rh','rh',' %']]){
    const el=$('#'+id)
    robot[field]=+el.value
    $('#'+id+'Out').textContent=robot.fault?'—':el.value+unit
    el.style.setProperty('--val',(el.value-el.min)/(el.max-el.min)*100+'%')
    el.disabled=robot.fault
  }
}
function reset(){
  start=simTime=now();robot.reset(start);samples.length=0;releaseAt=Infinity;shakeAt=tiltAt=-5000
  $('#temp').value=24;$('#rh').value=48;$('#auto').checked=true;$('#fault').checked=false
  environment()
  record('Device initialized','BOOT NOVA / ESP32-S3 [sim]')
  record('Sensors online','I2C 0x3C 0x68 0x76 ACK')
  record('State · Idle','FSM IDLE',CONFIG.emotions.IDLE.rgb)
}
$('#reset').onclick=$('#rst').onclick=reset
$('#boot').onclick=()=>{
  if(robot.boot)return reset()
  robot.boot=true;robot.input(false,now());robot.pressed=false
  record('Bootloader · reset to exit','ROM download mode (simulated)')
}
$('#auto').onchange=e=>{
  robot.auto=e.target.checked
  robot.last=now()
  if(robot.auto)robot.go('IDLE',now(),'Auto')
  record('Auto behavior '+(robot.auto?'on':'off'),'AUTO '+Number(robot.auto))
}
$('#fault').onchange=e=>{
  robot.fault=e.target.checked;environment()
  record(robot.fault?'Motion and climate offline':'Sensors recovered',robot.fault?'I2C 0x68 0x76 NACK':'I2C recovered',robot.fault?[255,170,74]:[180,240,110])
}
for(const e of [$('#temp'),$('#rh')]){
  e.oninput=()=>{environment();robot.manual=false;robot.last=now()}
  e.onchange=()=>record('Environment · '+robot.temp+' °C / '+robot.rh+'%','BME T='+robot.temp+' RH='+robot.rh)
}
function touch(el){
  const press=()=>{if(!robot.boot){advance(now());releaseAt=Infinity;robot.input(true,now())}}
  const lift=()=>{if(robot.raw)releaseAt=Math.max(now(),robot.rawAt+75)}
  el.onpointerdown=e=>{
    if(e.button!==0||e.target.closest('.physical'))return
    el.setPointerCapture(e.pointerId);press()
  }
  el.onpointerup=el.onpointercancel=lift
  el.onkeydown=e=>{if(['Enter',' '].includes(e.key)&&!e.repeat&&!e.target.closest('.physical'))press()}
  el.onkeyup=lift
  el.addEventListener('click',e=>{
    if(e.detail||e.target.closest('.physical'))return
    advance(now())
    if(!robot.raw){press();lift()}
  })
}
touch($('.device'));touch($('#tap'))
$('#hold').onclick=()=>{robot.input(true,now());releaseAt=now()+CONFIG.thresholds.longPressMs+135}
$('#shake').onclick=()=>{shakeAt=now();if(robot.fault)record('Shake ignored · IMU offline','IMU unavailable')}
function startTilt(s){tiltAt=now();sign=s;if(robot.fault)record('Tilt ignored · IMU offline','IMU unavailable')}
$('#tiltL').onclick=()=>startTilt(-1);$('#tiltR').onclick=()=>startTilt(1)
$('#grid').onclick=function(){this.setAttribute('aria-pressed',$('#stage').classList.toggle('grid'))}
$('#expand').onclick=()=>$('#stage').classList.toggle('enlarged')
window.addEventListener('keydown',e=>{if(e.key==='Escape')$('#stage').classList.remove('enlarged')})
$('.scene').onpointermove=e=>{
  const r=$('.scene').getBoundingClientRect()
  look=((e.clientX-r.left)/r.width-.5)*10;lookY=((e.clientY-r.top)/r.height-.5)*7
}
$('.scene').onpointerleave=()=>{look=lookY=0}

// Paint the two eyes to a single 128 x 64 monochrome plane, then light individual OLED dots.
const plane=document.createElement('canvas');plane.width=128;plane.height=64
const pen=plane.getContext('2d',{willReadFrequently:true})
function eyes(k,t=0,dx=0,dy=0,blink=1){
  pen.clearRect(0,0,128,64)
  for(const s of [-1,1]){
    pen.save()
    pen.translate(64+s*26+dx*(s>0?.93:1),32+dy+(k==='CURIOUS'&&s===1?4:0))
    pen.scale(1,Math.max(.08,blink))
    pen.lineWidth=8;pen.lineCap='round'
    function rect(w,h,r){pen.beginPath();pen.roundRect(-w/2,-h/2,w,h,r);pen.fill()}
    switch(k){
      case 'HAPPY':
        pen.beginPath();pen.moveTo(-14,5);pen.quadraticCurveTo(0,-22,14,5);pen.stroke();break
      case 'SAD':pen.rotate(s*.4);rect(28,14,5);break
      case 'ANGRY':
        pen.scale(s,1);pen.beginPath();pen.moveTo(-15,2);pen.lineTo(16,-13);pen.quadraticCurveTo(16,17,-10,10);pen.closePath();pen.fill();break
      case 'SLEEPY':pen.beginPath();pen.ellipse(0,2,16,10,0,0,Math.PI);pen.fill();break
      case 'SLEEPING':rect(30,4,1);break
      case 'SURPRISED':rect(24,39,10);pen.clearRect(-5+dx*.2,-10,10,20);break
      case 'DIZZY':
        pen.rotate(t*.006*s);pen.beginPath();pen.lineWidth=4
        for(let i=0;i<145;i++)pen.lineTo(Math.sin(i*.1)*i*.109,Math.cos(i*.1)*i*.109)
        pen.stroke();break
      case 'CURIOUS':if(s===1){rect(23,11,5);break}rect(21,36,7);break
      case 'EXCITED':
        if(s===1){pen.fillRect(17,-24,11,3);pen.fillRect(21,-28,3,11)}
        pen.rotate(s*.22);rect(21,34,6);break
      default:rect(20,33,8)
    }
    pen.restore()
  }
}
for(const k of Object.keys(CONFIG.emotions)){
  const b=document.createElement('button')
  b.dataset.mood=k;b.innerHTML='<canvas width="128" height="64"></canvas>'+cap(k)
  eyes(k)
  const c=b.firstChild.getContext('2d');c.drawImage(plane,0,0)
  c.globalCompositeOperation='source-in';c.fillStyle='#e5ebf3';c.fillRect(0,0,128,64)
  b.onclick=()=>robot.go(k,now(),'Selected',true)
  $('#choices').append(b)
}
const face=$('#face').getContext('2d')
let gaze=0,gazeY=0,visible='IDLE',transition=0,oldState='',nextBlink=3200
function paint(t,dt){
  const k=robot.state
  if(k!==oldState){
    oldState=k;transition=t
    for(const b of $$('#choices button')){
      const on=b.dataset.mood===k;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)
    }
  }
  face.clearRect(0,0,768,384)
  if(robot.boot)return
  let phase=t-transition
  if(phase>85)visible=k
  if(t>nextBlink+180)nextBlink=t+2400+Math.random()*3000
  const blinking=k!=='SLEEPING'&&t>nextBlink?Math.abs(t-nextBlink-90)/90:1
  const moving=k!=='SLEEPING',m=1-Math.exp(-dt/100)
  gaze+=((moving?look+robot.x*11+Math.sin(t*.0012)*2:0)-gaze)*m
  gazeY+=((moving?lookY+Math.sin(t*.002)*1.3:0)-gazeY)*m
  eyes(visible,t,gaze,gazeY,Math.min(1,blinking,Math.abs(phase-85)/85))
  const pixels=pen.getImageData(0,0,128,64).data
  face.fillStyle='#aff9ff'
  for(let j=0;j<8192;j++)if(pixels[j*4+3]>115)face.fillRect(j%128*6,Math.floor(j/128)*6,5.55,5.55)
}
function plot(canvas,keys,colors,range){
  const ctx=canvas.getContext('2d'),{width:w,height:h}=canvas
  ctx.clearRect(0,0,w,h)
  keys.forEach((key,i)=>{
    ctx.strokeStyle=colors[i];ctx.lineWidth=2.5;ctx.beginPath()
    samples.forEach((a,j)=>{
      if(a[key]===null){ctx.stroke();ctx.beginPath();return}
      ctx.lineTo(w*(1-(samples.length-j-1)/99),h*(1-(a[key]-range[0])/(range[1]-range[0])))
    });ctx.stroke()
  })
}
function sample(t){
  const r=robot,failed=r.fault||r.boot, rgb=r.boot?[0,0,0]:CONFIG.emotions[r.state].rgb
  const noise=()=>Math.random()-.5
  const a={x:r.x+noise()*.035,y:r.y+noise()*.032,z:r.z+noise()*.04,temp:r.temp,rh:r.rh,
    power:r.boot?130:Math.round(5*(58+noise()*3+(r.state==='SLEEPING'?3:17)+rgb.reduce((a,b)=>a+b,0)*.062))}
  if(failed)for(const k of ['x','y','z','temp','rh'])a[k]=null
  samples.push(a);if(samples.length>100)samples.shift()
  for(const k of ['x','y','z'])$('#a'+k).textContent=failed?'—':a[k].toFixed(2).replace('-0.00','0.00')
  $('#touchReading').textContent=r.pressed?'Pressed':'Released'
  $('#touchBar').classList.toggle('on',r.pressed)
  $('#emotion').textContent=r.boot?'Bootloader':cap(r.state)
  if($('#rgb').textContent!==rgb.join(' ')){
    $('#rgb').textContent=rgb.join(' ')
    document.documentElement.style.setProperty('--rgb',rgb.join(','))
  }
  $('#power').innerHTML=a.power+' <small>mW</small>'
  $('.device').classList.toggle('loader',r.boot)
  plot($('#motion'),['x','y','z'],['#fc878f','#82dbfa','#c0fa6a'],[-.5,1.44])
  plot($('#watts'),['power'],['#c0fa6a'],[340,600])
  if(t-lastPrint>1000){
    lastPrint=t;record(null,r.boot?'ROM waiting':r.state+' '+(failed?'NACK':[a.x,a.y,a.z].map(x=>x.toFixed(2)).join(',')+'g '+a.temp+'C '+a.rh+'%')+' touch='+Number(r.pressed))
  }
  if(!$('#sensors').hidden)window.updateSensors?.(a)
  if(!$('#states').hidden)window.updateStates?.()
}
function advance(t){
  if(t<=simTime)return
  const dt=t-simTime
  simTime=t
  // Resolve motion peaks even when the UI skips a frame.
  const count=Math.max(1,Math.min(120,Math.ceil(dt/18)))
  for(let i=count-1;i>=0;--i){
    const at=t-i*Math.min(18,dt/count),s=at-shakeAt
    if(at>releaseAt){robot.input(false,at);releaseAt=Infinity}
    tilt=sign*Math.sin(Math.PI*Math.min(1,Math.max(0,at-tiltAt)/1700))
    swing=s>=0&&s<720?Math.sin(s*Math.PI/90):0
    robot.tick(at,tilt*.67+swing*2.2,swing*.36,Math.sqrt(1-(tilt*.67)**2))
  }
}
function frame(t){
  const dt=t-previous;previous=t;frames++
  if(t-lastFps>=750){$('#fps').textContent=Math.round(frames*1000/(t-lastFps))+' FPS';frames=0;lastFps=t}
  advance(t)
  if(!$('#home').hidden){
    $('.device').style.transform='translateX('+swing*5+'%) rotate('+(tilt*14+swing*5)+'deg)'
    $('.device').classList.toggle('pressed',robot.raw)
    paint(t,dt)
  }
  if(t-lastSample>85){lastSample=t;sample(t)}
  requestAnimationFrame(frame)
}
reset()
setInterval(()=>advance(now()),16)
requestAnimationFrame(frame)
