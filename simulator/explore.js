'use strict'
// All part and route coordinates originate in the local hardware project.
function heading(id,title,sub,controls=''){
  $('#'+id).innerHTML='<div class="bar"><div><h2>'+icon(tabs.find(a=>a[0]===id)[1])+title+'</h2><p>'+sub+'</p></div><div class="toolbar">'+controls+'</div></div>'
}
function sourceLink(p){
  return p?.url?.startsWith('https:')?'<a target="_blank" rel="noopener" href="'+p.url+'">Part source ↗</a>':''
}
function drawing(el){
  const art=el.querySelector('.art')
  let z=1,x=0,y=0,drag
  function place(){art.style.transform='translate('+x+'px,'+y+'px) scale('+z+')'}
  function zoom(s,dx=0,dy=0){
    const next=Math.min(12,Math.max(.6,z*s))
    x=dx+(x-dx)*next/z;y=dy+(y-dy)*next/z;z=next;place()
  }
  el.onwheel=e=>{
    e.preventDefault()
    const r=el.getBoundingClientRect()
    zoom(e.deltaY<0?1.17:1/1.17,e.clientX-r.x-r.width/2,e.clientY-r.y-r.height/2)
  }
  el.onpointerdown=e=>{
    if(e.target.closest('button'))return
    drag=[e.clientX-x,e.clientY-y]
    e.target.setPointerCapture(e.pointerId)
  }
  el.onpointermove=e=>{if(drag){x=e.clientX-drag[0];y=e.clientY-drag[1];place()}}
  el.onpointerup=el.onpointercancel=()=>drag=null
  const btns=document.createElement('div')
  btns.className='zoom'
  for(const [label,f] of [['−',()=>zoom(.8)],['Fit',()=>{z=1;x=y=0;place()}],['+',()=>zoom(1.25)]]){
    const b=document.createElement('button');b.textContent=label;b.onclick=f;btns.append(b)
  }
  el.append(btns)
}
heading('schematic','Circuit schematic','Native KiCad export · drag to pan, scroll to zoom',
  '<a class="button" href="../hardware/previews/NOVA.pdf" target="_blank">Open PDF ↗</a><a class="button" href="../hardware/previews/NOVA.svg" target="_blank">SVG ↗</a>')
$('#schematic').insertAdjacentHTML('beforeend','<div class="drawing"><img draggable="false" class="art" src="../hardware/previews/NOVA.svg" alt="NOVA KiCad schematic"></div>')
drawing($('#schematic .drawing'))

heading('bom','Bill of materials',PARTS.length+' design references · includes tooling and test features',
  '<input type="search" id="find" placeholder="Search parts" aria-label="Search parts"><a class="button" download href="../hardware/bom/NOVA.csv">Export CSV ↓</a>')
$('#bom').insertAdjacentHTML('beforeend','<div class="scroll"><table><thead><tr><th>Ref</th><th>Value</th><th>Part number</th><th>Footprint</th><th>Function</th><th>Source</th></tr></thead><tbody></tbody></table></div>')
function renderTable(){
  const q=$('#find').value.toLowerCase()
  $('#bom tbody').innerHTML=PARTS.filter(p=>Object.values(p).join(' ').toLowerCase().includes(q)).map(p=>
    '<tr><td><button class="link" data-ref="'+p.ref+'">'+p.ref+'</button></td><td>'+p.value+'</td><td>'+(p.mpn||'—')+'</td><td>'+p.footprint.split(':').pop()+'</td><td>'+p.description+'</td><td>'+sourceLink(p)+'</td></tr>').join('')||'<tr><td colspan="6">No matching components</td></tr>'
  $$('#bom td button').forEach(b=>b.onclick=()=>{show('pcb');choose(b.dataset.ref,true)})
}
$('#find').oninput=renderTable;renderTable()

heading('sensors','Sensor dashboard','Behavioral model · recent samples in simulation time · USB input power estimated',
 '<button id="fault2">Disconnect sensors</button><button id="motion2">Shake</button><button id="bump">Bump</button><button id="backSim" class="accent">Simulator '+icon('arrow')+'</button>')
const metrics=[['x','Acceleration X','g',-2.5,2.5,'#fe848f'],['y','Acceleration Y','g',-1.5,1.5,'#77deff'],['z','Acceleration Z','g',-1,2,'#c0fa6a'],['temp','Temperature','°C',-5,45,'#ffc881'],['rh','Relative humidity','%',0,100,'#83beff'],['power','Estimated power','mW',0,700,'#c0fa6a']]
$('#sensors').insertAdjacentHTML('beforeend','<div class="metrics">'+metrics.map(([k,name])=>'<article><h3>'+name+'</h3><strong id="v'+k+'"></strong><canvas id="c'+k+'" width="800" height="320"></canvas></article>').join('')+'</div>')
$('#fault2').onclick=()=>$('#fault').click();$('#motion2').onclick=()=>$('#shake').click()
$('#bump').onclick=()=>{if(!robot.fault)robot.tick(now(),0,0,1.6)}
$('#backSim').onclick=()=>show('home')
window.updateSensors=a=>{
  $('#fault2').textContent=robot.fault?'Reconnect sensors':'Disconnect sensors'
  for(const [k,,u,min,max,col] of metrics){
    $('#v'+k).textContent=a[k]===null?'Offline':(k.length===1?a[k].toFixed(3):a[k])+' '+u
    plot($('#c'+k),[k],[col],[min,max])
  }
}
const thresholds=CONFIG.thresholds
const rules={
 IDLE:'Reset or reaction expires', HAPPY:'Single touch', EXCITED:'Second touch', ANGRY:thresholds.angerCount+' touches in '+thresholds.repeatMs+' ms',
 CURIOUS:'Tilt past '+thresholds.tiltG+' g',SURPRISED:'Motion above '+thresholds.shockG+' g',
 DIZZY:'3 peaks over '+thresholds.shakeG+' g',SAD:'Outside '+thresholds.coldC+'–'+thresholds.hotC+' °C or '+thresholds.dryRH+'–'+thresholds.wetRH+'% RH',
 SLEEPY:'Inactive for '+thresholds.sleepyMs/1000+' s', SLEEPING:'Hold '+thresholds.longPressMs/1000+' s or idle '+thresholds.sleepMs/1000+' s'
}
heading('states','Firmware state machine','Interactive transition table · select a destination to preview it',
  '<span id="current" class="pill"></span><button id="returnHome">View face '+icon('arrow')+'</button>')
$('#returnHome').onclick=()=>show('home')
$('#states').insertAdjacentHTML('beforeend','<div class="scroll"><table><thead><tr><th>Input</th><th>Destination</th><th>Exit</th><th>Cheeks</th><th>Sound</th></tr></thead><tbody>'+
 Object.entries(rules).map(([k,reason])=>{
   const {durationMs:d,rgb,hz}=CONFIG.emotions[k]
   return '<tr data-state="'+k+'"><td>'+reason+'</td><td><button>'+k+'</button></td><td>'+(d?d+' ms → reassess':k==='SLEEPING'?'Wake on input':k==='SAD'?'Comfort restored':k==='SLEEPY'?'Activity or sleep':'New stimulus')+'</td><td><i style="background:rgb('+rgb+')"></i> '+rgb.join(' / ')+'</td><td>'+(hz?hz+' Hz':'Silent')+'</td></tr>'
 }).join('')+'</tbody></table></div>')
$$('[data-state] button').forEach(b=>b.onclick=()=>robot.go(b.textContent,now(),'Selected',true))
window.updateStates=()=>{
  $('#current').textContent=robot.boot?'Bootloader':robot.state
  $$('[data-state]').forEach(row=>row.classList.toggle('active',!robot.boot&&row.dataset.state===robot.state))
}

let selected='U1',side='F'
function choose(ref,clear=false){
  const part=BOARD.parts.find(p=>p.ref===ref)
  if(!part)return
  selected=ref;side=part.side
  if(clear)$('#net').value=''
  $('#ref').value=selected
  renderBoard()
}
function explorer(){
  const nets=[...new Set(BOARD.parts.flatMap(p=>p.pads.map(q=>q.net)).filter(n=>n&&!n.startsWith('unconnected-')))].sort()
  heading('pcb','PCB explorer','KiCad placement, pads, tracks and vias · simplified outlines · pours omitted',
    '<input type="search" id="ref" list="refs" value="U1" aria-label="Component reference" placeholder="Ref">'+
    '<datalist id="refs">'+BOARD.parts.map(p=>'<option value="'+p.ref+'">'+p.value+'</option>').join('')+'</datalist>'+
    '<select id="net" aria-label="Highlight net"><option value="">All nets</option>'+nets.map(n=>'<option>'+n+'</option>').join('')+'</select>'+
    '<button id="flip">Front</button>')
  $('#pcb').insertAdjacentHTML('beforeend','<div class="boardbody"><div class="drawing"><svg class="art" viewBox="-9 -4 76 68"></svg></div><section class="detail"><div id="inspector"></div><h3>Layers</h3>'+['Components','Pads','Tracks','Vias','References'].map((s,i)=>'<label class="switch">'+s+'<input role="switch" id="layer'+i+'" type="checkbox" checked></label>').join('')+'</section></div>')
  drawing($('#pcb .drawing'))
  $('.detail').insertAdjacentHTML('beforeend','<button class="openCAD" id="cad">KiCad &amp; case views '+icon('expand')+'</button>')
  const gallery=document.createElement('dialog')
  const views={
    '3D · Front':'hardware/previews/pcb-A-top.png',
    '3D · Rear':'hardware/previews/pcb-A-bottom.png',
    'Copper · Front':'hardware/previews/pcb-front-copper.svg',
    'Copper · Rear':'hardware/previews/pcb-back-copper.svg',
    'Assembly · Front':'hardware/previews/pcb-front-assembly.svg',
    'Assembly · Rear':'hardware/previews/pcb-back-assembly.svg',
    'Case · Exploded':'mechanical/exploded.svg'
  }
  gallery.innerHTML='<div class="bar"><select aria-label="Engineering drawing">'+
    Object.keys(views).map(k=>'<option>'+k+'</option>').join('')+'</select><button>Close ×</button></div><div class="drawing"><img class="art" alt="Selected engineering view" draggable="false"></div>'
  document.body.append(gallery)
  drawing(gallery.querySelector('.drawing'))
  const mode=gallery.querySelector('select')
  mode.onchange=()=>{
    gallery.querySelector('img').src='../'+views[mode.value]
    gallery.querySelector('.drawing').style.backgroundColor=mode.selectedIndex>=2&&mode.selectedIndex<6?'#fff':'#101317'
    gallery.querySelector('.zoom button:nth-child(2)').click()
  }
  $('#cad').onclick=()=>{
    mode.selectedIndex=side==='F'?0:1
    gallery.showModal();mode.onchange()
  }
  gallery.querySelector('.bar button').onclick=()=>gallery.close()
  $('#ref').oninput=e=>{const p=BOARD.parts.find(p=>p.ref===e.target.value.toUpperCase());if(p){selected=p.ref;side=p.side;renderBoard()}}
  $('#ref').onfocus=e=>e.target.select()
  $('#net').onchange=renderBoard
  $('#flip').onclick=()=>{side=side==='F'?'B':'F';selected='';$('#ref').value='';renderBoard()}
  $$('.detail input').forEach(e=>e.onchange=renderBoard)
  renderBoard()
}
function renderBoard(){
  const a=$('#pcb .art'),net=$('#net').value,on=i=>$('#layer'+i).checked
  $('#flip').textContent=side==='F'?'Front ⇄':'Back ⇄'
  const X=x=>side==='F'?x:BOARD.width-x
  const color=(n,def)=>!net?def:net===n?'#d1ff63':'#343940'
  function rect(o,fill,stroke='none',w=o.w,h=o.h){
    return '<rect x="'+(X(o.x)-w/2)+'" y="'+(o.y-h/2)+'" width="'+w+'" height="'+h+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width=".14" rx=".14"/>'
  }
  let svg='<rect width="'+BOARD.width+'" height="'+BOARD.height+'" rx="4" fill="#12181d" stroke="#6a747e" stroke-width=".2"/>'
  if(on(2))for(const tr of BOARD.tracks)if(tr.side===side)
    svg+='<path d="M'+X(tr.x1)+' '+tr.y1+' L'+X(tr.x2)+' '+tr.y2+'" stroke="'+color(tr.net,side==='F'?'#a05d45':'#427694')+'" stroke-width="'+tr.width+'" stroke-linecap="round"/>'
  if(on(3))for(const v of BOARD.vias)svg+='<circle cx="'+X(v.x)+'" cy="'+v.y+'" r="'+v.d/2+'" stroke="'+color(v.net,'#b99e6b')+'" stroke-width=".15" fill="#08090b"/>'
  for(const p of BOARD.parts){
    const same=p.side===side,hot=p.ref===selected
    svg+='<g data-part="'+p.ref+'"><title>'+p.ref+' · '+p.value+'</title>'
    if(same&&on(0))svg+=rect(p,hot?'#42622b':'#22272dde',hot?'#bcfa6e':'#777f87')
    if(on(1))for(const q of p.pads)if(same||q.both||q.drill){
      svg+=rect(q,color(q.net,hot?'#ccff7a':'#c8a66d'))
      if(q.drill)svg+='<circle cx="'+X(q.x)+'" cy="'+q.y+'" r="'+q.drill/2+'" fill="#06090d"/>'
    }
    if(same&&on(4))svg+='<text x="'+X(p.x)+'" y="'+(p.y+.32)+'" font-size="1.08" font-weight="bold" text-anchor="middle" fill="'+(hot?'#cbff86':'#f7faff')+'" stroke="#14161a" stroke-width=".32" paint-order="stroke">'+p.ref+'</text>'
    svg+='</g>'
  }
  a.innerHTML=svg
  a.querySelectorAll('g').forEach(g=>g.onclick=()=>choose(g.dataset.part))
  const p=PARTS.find(p=>p.ref===selected)
  const nets=p?[...new Set(Object.values(p.pins).filter(Boolean))]:[]
  $('#inspector').innerHTML=p?'<h2>'+p.ref+' · '+p.value+'</h2><p>'+p.description+'</p><p class="mono">'+(p.mpn||p.footprint)+'</p>'+sourceLink(p)+'<div class="tags">'+nets.map(n=>'<button class="'+(net===n?'accent':'')+'">'+n+'</button>').join('')+'</div>':'<h2>Select a part</h2><p>Choose a footprint or search its reference.</p>'
  $$('.tags button').forEach(b=>b.onclick=()=>{$('#net').value=net===b.textContent?'':b.textContent;renderBoard()})
}
if(window.BOARD)explorer()
else heading('pcb','PCB explorer','Board export unavailable. Generate board.js using the PCB scripts.')
