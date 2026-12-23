'use strict'
let link,cameraStream,detector,mediaTimer,previousFrame,videoEpoch=0,soundStream,micContext,activeModel='stationary',motionText='',deviceStatus='',throttle=0
const labs={}
function initInstruments(){
 link=new NovaLink(packet)
 const block=document.createElement('div');block.id='estimate'
 $('#bom .bar').after(block)
 block.innerHTML='<details open><summary id="total"></summary><div class="row">'+select('tier',['Lite','Core','Pro'],'Core')+'<span class="note">Module basket · exclude delivery, duties and custom PCB</span></div><div style="max-height:190px;overflow:auto" id="basket"></div></details>'
 $('#tier').onchange=()=>{
  const tier=$('#tier').selectedIndex,items=COST.items.filter(a=>['Lite','Core','Pro'].indexOf(a.tier)<=tier)
  const total=items.reduce((s,a)=>s+a.dzd*a.qty,0)
  content('total','NOVA '+$('#tier').value+' · '+total.toLocaleString('en')+' DZD / $'+(total/COST.rate).toFixed(2)+' estimated')
  $('#basket').innerHTML='<table><tr><th>Module</th><th>Qty</th><th>DZD each</th><th>Alternative</th></tr>'+items.map(a=>'<tr><td>'+(a.url?'<a target="_blank" rel="noopener" href="'+a.url+'">'+a.name+' ↗</a>':a.name)+'</td><td>'+a.qty+'</td><td>'+a.dzd+(a.estimate?' est.':'')+'</td><td>'+a.alternative+'</td></tr>').join('')+'</table>'
 }
 $('#tier').onchange()
 const panel=document.createElement('div');panel.className='toolbar'
 panel.innerHTML=select('inspect',PARTS.map(a=>a.ref),'U1')+btn('locate','Locate on PCB')+'<span id="partNotes"></span>'
 $('#schematic .bar').append(panel)
 $('#inspect').onchange=()=>{const p=PARTS.find(x=>x.ref===$('#inspect').value);content('partNotes',p.description+' · '+[...new Set(Object.values(p.pins).filter(Boolean))].join(' / '))}
 $('#inspect').onchange()
 bind('locate',()=>{go('pcb');choose($('#inspect').value,true)})
}
const sensorSpec={
 light:['Room light',0,100,'%'],range:['Distance',5,240,' cm'],temp:['Temperature',0,45,' °C'],rh:['Humidity',0,100,'%'],
 target:['Horizontal target',-1,1,'',.05],height:['Vertical target',-1,1,'',.05],battery:['Battery',0,100,'%'],activity:['Interaction duty',0,100,'%'],capacity:['Cell capacity',500,5000,' mAh',100]
}
function sensors(keys){
 return keys.split(' ').map(k=>{
  const [n,a,b,u,s]=sensorSpec[k]
  return range('s-'+k,n,a,b,Math.round(brain.s[k]*100)/100,u,s)
 }).join('')
}
function hookSensors(){
 $$('[id^="s-"]').forEach(e=>e.oninput=()=>{brain.s[e.id.slice(2)]=+e.value})
 if($('#charge'))$('#charge').onchange=e=>brain.s.charge=e.target.checked
}
function pads(list){
 return '<div class="pads">'+list.map(([k,i])=>btn('pad'+k.replaceAll(' ',''),k,i)).join('')+'</div>'
}
function wirePads(){
 $$('[id^=pad]').forEach(el=>el.onclick=()=>{interact(el.textContent);if(['Place','Pick up'].includes(el.textContent))build()})
}
labs.play=()=>{
 panel.innerHTML=group('Interact',pads([['Arrive','target'],['Leave','arrow'],held?['Place','pick']:['Pick up','pick'],['Sound','wave'],['Sleep','moon'],['Wake','power']]))+
 group('Environment',sensors('light range temp battery')+toggle('charge','Charger connected',brain.s.charge))+
 group('Study companion',btn('study','Study with me · 25 min','hold')+'<p>Quiet focus ends with a two-step dance.</p>')+
 group('On the desk','<p>Tap his face, stroke the head or hold it to sleep. Drag the base to lift and move. Drag the desk to orbit, Shift-drag to pan and scroll to zoom. After arriving, move the pointer to guide his gaze.</p>')
 hookSensors();wirePads();bind('study',()=>interact('Focus'))
}
labs.brain=()=>{
 const m=mem.data
 panel.innerHTML=group('Decision','<div class="note" id="reason"></div>'+row(btn('poke','Tap','finger')+btn('stroke','Pet','pet')+btn('nap','Sleep','moon')))+
 group('Internal state',Object.keys(brain.m).map(k=>'<label>'+k+'<meter id="m'+k+'" min="0" max="100"></meter><output id="n'+k+'"></output></label>').join('')+graph('emotionChart')+'<p>60 seconds · happiness, attention, irritation</p>')+
 group('Memory','<div id="memory" class="note"></div>'+toggle('store','Remember on this browser',mem.enabled)+'<label>Recent events'+select('keep',[0,8,32,64],m.retention)+'</label><details><summary>Inspect stored patterns</summary><pre id="inspectMem"></pre></details>'+btn('forget','Factory reset memory','trash'))+
 group('Replay conditions','<label>Random seed<input type="number" id="seed" min="0" max="4294967295" value="'+seed+'"></label>'+btn('reboot','Restart with this seed')+'<p>Repeat with the same memory, start hour and input times. Adaptation uses rules.</p>')
 bind('poke',()=>interact('Tap'));bind('stroke',()=>interact('Pet'));bind('nap',()=>interact('Sleep'))
 $('#keep').onchange=e=>{m.retention=+e.target.value;m.recent=m.retention?m.recent.slice(-m.retention):[];mem.dirty=true;mem.save()}
 $('#store').onchange=e=>{
  if(e.target.checked||confirm('Clear both local copies and use temporary memory?')){mem.clear(e.target.checked);restart()}
  build()
 }
 bind('forget',()=>{if(confirm('Erase NOVA’s learned preferences and history on this browser?')){mem.clear();restart();build()}})
 bind('reboot',()=>{seed=+$('#seed').value>>>0;restart();build()})
}
labs.face=()=>{
 panel.innerHTML=group('OLED · 128 × 64','<canvas id="screen" class="oled" width="128" height="64"></canvas>'+
 row(btn('savePose','Add frame')+btn('exportFace','Export .h','','accent'))+
 row(btn('clip','Play sequence ('+timeline.length+')')+btn('clearClip','Clear'))+'<p id="frames"></p>')+
 group('Expression library','<div class="faces">'+poses.map((p,i)=>'<button data-pose="'+i+'" class="'+(custom===p?'on':'')+'"><canvas width="128" height="64"></canvas>'+p+'</button>').join('')+'</div>')+
 group('Geometry',Object.keys(neutral).map((k,i)=>range('f'+k,['Width','Height','Separation','Radius','Rotation','Left lid','Right lid','Intensity','Offset X','Offset Y'][i],[8,8,28,0,-35,0,0,0,-12,-10][i],[34,44,70,16,35,100,100,100,12,10][i],pose[k])).join('')+btn('defaultPose','Reset geometry'))
 $$('[data-pose]').forEach((b,i)=>{
  paintFace(b.querySelector('canvas'),poses[i],1,neutral,[0,0],1,false)
  b.onclick=()=>{custom=poses[i];clip=0;$$('[data-pose]').forEach(x=>x.classList.toggle('on',x===b))}
 })
 for(const k in pose)$('#f'+k).oninput=e=>{clip=0;pose[k]=+e.target.value}
 bind('defaultPose',()=>{pose={...neutral};build()})
 bind('savePose',()=>{if(timeline.length<24)timeline.push({face:custom,opt:{...pose}});clip=0;build()})
 bind('clip',()=>{clip=clip?0:performance.now();content('clip',clip?'Stop preview':'Play sequence')}).disabled=!timeline.length
 bind('clearClip',()=>{timeline=[];clip=0;build()})
 content('frames',timeline.length?timeline.map(f=>f.face).join(' → ')+' · 850 ms per frame':'Export the selected pose, or add up to 24 frames.')
 bind('exportFace',()=>{
  const c=document.createElement('canvas');c.width=128;c.height=64
  header('nova_oled',(timeline.length?timeline:[{face:custom,opt:pose}]).map(a=>[...paintFace(c,a.face,1,a.opt,[0,0],1,false)]),'uint8_t')
 })
}
function editRows(rows,spec){
 return rows.map((r,i)=>row(r.map((v,j)=>'<input aria-label="'+spec[j][0]+' '+(i+1)+'" type="number" data-row="'+i+'" data-col="'+j+'" min="'+spec[j][1]+'" max="'+spec[j][2]+'" value="'+v+'">').join('')+btn('cut'+i,'×'))).join('')
}
function hookRows(rows){
 $$('[data-row]').forEach(e=>e.onchange=()=>{rows[e.dataset.row][e.dataset.col]=Math.round(clamp(+e.value,+e.min,+e.max));e.value=rows[e.dataset.row][e.dataset.col];if(tab==='audio')waveform()})
 rows.forEach((_,i)=>bind('cut'+i,()=>{if(rows.length>1)rows.splice(i,1);build()}))
}
const copyRows=rows=>rows.map(r=>r.slice())
labs.motion=()=>{
 if(!edited.length)edited=copyRows(moves[sequence])
 const c=joint.config
 panel.innerHTML=group('Virtual joints','<div id="angle" class="note"></div><p>Simulation only. Physical PWM is disabled. Stop latches until manually resumed.</p>')+
 group('Sequence',select('seq',Object.keys(moves),sequence)+'<p>Pan ° · tilt ° · requested ms</p>'+editRows(edited,[['Pan',-40,40],['Tilt',-20,20],['Time',100,5000]])+row(btn('addKey','+ Key')+btn('move','Preview','','accent')+btn('exportMove','.h ↓')))+
 group('Calibration',range('pan','Pan limit',1,40,c.pan,'°')+range('tilt','Tilt limit',1,20,c.tilt,'°')+range('velocity','Speed',5,120,c.speed,'°/s')+range('accel','Acceleration',20,400,c.accel,'°/s²')+btn('cal','Apply virtual limits')+'<p id="calReport"></p>')
 hookRows(edited);content('calReport',motionText)
 $('#seq').onchange=e=>{sequence=e.target.value;edited=copyRows(moves[sequence]);build()}
 bind('addKey',()=>{if(edited.length<16)edited.push([0,0,600]);build()})
 bind('move',()=>{brain.set(sequence,'Motion preview',edited.reduce((s,r)=>s+r[2]/1000,0));joint.play(edited)})
 bind('cal',()=>{motionText=joint.calibrate({pan:+$('#pan').value,tilt:+$('#tilt').value,speed:+$('#velocity').value,accel:+$('#accel').value})?'Virtual limits applied':'Wait for rest and keep the current pose inside limits';content('calReport',motionText)})
 bind('exportMove',()=>header('nova_motion',edited.map(([p,q,t])=>[clamp(p,-c.pan,c.pan),clamp(q,-c.tilt,c.tilt),t])))
}
function waveform(){
 const hz=notes.map(([f,n])=>[f*2**(pitch/12),n])
 const trace=hz.flatMap(([f,n])=>Array.from({length:n},(_,j)=>[Math.sin(2*Math.PI*j*f/30000)*Math.exp(-j*4/n)]))
 line($('#wave'),trace,[0],palette,-1,1)
}
labs.audio=()=>{
 if(!notes.length)notes=copyRows(scores[song])
 panel.innerHTML=group('Synthesizer',select('song',Object.keys(scores),song)+graph('wave')+'<p>Illustrative pitch contour · triangle oscillator with a short glide and fading envelope.</p>'+range('pitch','Pitch',-12,12,pitch,' st')+row(btn('listen','Play','wave','accent')+btn('exportSound','Export .h')))+
 group('Score','<p>Frequency Hz (0 = rest) · duration ms</p>'+editRows(notes,[['Hz',0,4000],['ms',25,1000]])+btn('addNote','Add note','plus'))
 waveform();hookRows(notes)
 $('#pitch').oninput=e=>{pitch=+e.target.value;waveform()}
 $('#song').onchange=e=>{song=e.target.value;notes=copyRows(scores[song]);build()}
 bind('listen',()=>playScore(notes,pitch))
 bind('addNote',()=>{if(notes.length<20)notes.push([880,130]);build()})
 bind('exportSound',()=>header('nova_score',notes.map(([f,n])=>[Math.round(f*2**(pitch/12)),n])))
}
labs.power=()=>{
 panel.innerHTML=group('Energy estimate','<div id="budget" class="note"></div>'+sensors('battery capacity activity')+toggle('charge','Charger connected',brain.s.charge)+select('powerMode',['Auto',...Object.keys(watts).filter(k=>k!=='Charging')],brain.s.mode))+
 group('5 V equivalent load',Object.entries(watts).map(([k,v])=>'<label>'+k+'<output>'+v+' mW</output></label>').join('')+'<p>Active and charging add 25 mW per duty point. Interactive includes both moving axes, camera and playback. Charge scenario credits 1.8 W at the cell.</p>')+
 group('Bench limits','<p>3.7 V nominal × 80% usable × 85% conversion. Two assumed 1 A stalls add 10 W at 5 V. Keep the motor rail separate. Estimates only.</p>')
 hookSensors();$('#powerMode').onchange=e=>brain.s.mode=e.target.value
}
labs.mech=()=>{
 const p=BOARD.parts.find(x=>x.ref===twin.selected)
 panel.innerHTML=group('Assembly',range('explode','Explode',0,100,twin.explode*100,'%')+toggle('xray','Transparent covers',twin.xray)+toggle('actual','Nominal OLED aperture',twin.real)+row(btn('front','Front')+btn('back','Rear')+btn('homeView','Reset')))+
 group(twin.selected||'Pick a component','<p>'+(p?p.value+' · '+p.description:'Click geometry to inspect. Internal parts use simplified envelopes. The cell spacer is optional.')+'</p>'+select('part',['Head','Glass','Camera','Touch','Pan joint','Yoke','Base','PCB','Display','Cell envelope','Tilt servo','Pan servo',...PARTS.map(p=>p.ref)],twin.selected||'Head')+(p?btn('cross','Locate on PCB'):''))+
 group('Nominal dimensions','<pre>Head       86 × 64 × 50 mm\nBase       90 × 34 × 100 mm\nPivot      86 mm above desk\nPCB        60 × 60 × 1.6 mm\nPan / tilt ±40° / ±20°</pre><a href="../mechanical/v2/awakening.step" download>Assembly STEP ↓</a><a href="../mechanical/v2/exploded.svg" target="_blank">Assembly drawing ↗</a><p>Decorative details and clearances are illustrative. Use CAD for dimensions.</p>')
 $('#explode').oninput=e=>twin.explode=+e.target.value/100
 $('#xray').onchange=e=>twin.xray=e.target.checked
 $('#actual').onchange=e=>twin.real=e.target.checked
 $('#part').onchange=e=>{twin.selected=e.target.value;if(e.target.selectedIndex>=7)twin.xray=true;build()}
 bind('cross',()=>{go('pcb');choose(p.ref,true)})
 bind('front',()=>{twin.yaw=0;twin.pitch=0});bind('back',()=>{twin.yaw=180;twin.pitch=5})
 bind('homeView',()=>{twin.reset();twin.xray=twin.real=false;twin.explode=0;twin.selected='';build()})
}

function packet(e){
 if(e.type==='sample'){sample(e);return}
 if(e.type==='hello')firmware=e.fw
 if(e.type==='status'){
  linkState=e.status;changeMode(linkState==='disconnected'?'Simulation':e.mock?'Mock':'Device')
 }
 deviceStatus=e.error||e.status||e.cmd||e.fw
 wireLog.unshift(deviceStatus);wireLog.length=Math.min(60,wireLog.length)
}
function changeMode(next){
 if(mode!==next){
  stopMedia();mode=next;recording=false;stream=null;sensorHistory=[];held=false;drag=null
  $('#source').innerHTML='<i></i>'+next
  $('#speed').disabled=!live()
  if(tab&&!['pcb','schematic','bom'].includes(tab))build()
 }
}
async function disconnect(){
 await link.close();changeMode('Simulation')
}
labs.device=()=>{
 panel.innerHTML=group('Local USB · protocol 2','<p id="linkState"></p><pre id="linkInfo"></pre>'+row(btn('mock','Start mock','cube')+btn('unlink','Disconnect'))+
 '<p>Only select an isolated, qualified NOVA board. Opening USB may reset it. No motor commands or uploads.</p>'+row(btn('connect','Choose port')+btn('reconnect','Reconnect')))+
 group('Stream controls',row(select('remoteFace',poses.slice(0,10),'Happy')+btn('sendFace','Send face'))+row(select('hz',[2,10,50],2)+btn('sendRate','Set Hz'))+
 toggle('silent','Mute device',true)+toggle('learn','Session learning',false))+
 group('Monitor','<pre id="wire"></pre><p>Use Sensor Lab for recording and replay. Mock packets are synthetic.</p>')
 bind('mock',()=>link.mock());bind('unlink',disconnect)
 bind('connect',()=>link.connect());bind('reconnect',()=>link.reconnect())
 bind('sendFace',()=>link.face($('#remoteFace').value.toUpperCase()))
 bind('sendRate',()=>link.rate(+$('#hz').value))
 $('#silent').onchange=e=>link.mute(e.target.checked);$('#learn').onchange=e=>link.learn(e.target.checked)
}
let origin='Simulation',captureStatus=''
function replayTick(now){
 const elapsed=now-replayStart
 while(replay<recorded.length&&recorded[replay].ms-recorded[0].ms<=elapsed)sample(recorded[replay++])
 if(replay===recorded.length&&elapsed>recorded.at(-1).ms-recorded[0].ms+500){replay=0;replayStart=now}
}
function stopMedia(){
 videoEpoch++;clearInterval(mediaTimer);previousFrame=null;detector=null
 for(const s of [cameraStream,soundStream])s?.getTracks().forEach(t=>t.stop())
 micContext?.close();micContext=null;soundStream=cameraStream=null
 if($('#video'))$('#video').srcObject=null
 if(brain&&brain.s&&brain.mediaTarget){brain.s.range=200;brain.mediaTarget=false}
 content('mediaState','Off')
}
function deltaMotion(a,b,w,h){
 let x=0,y=0,n=0
 if(b)for(let i=0;i<w*h;i++)if(Math.abs(a[4*i+1]-b[4*i+1])>30){x+=i%w;y+=Math.floor(i/w);n++}
 return n>w*h*.022?[1-2*x/n/w,1-2*y/n/h]:null
}
async function media(camera){
 stopMedia()
 const epoch=videoEpoch
 try{
  const stream=await navigator.mediaDevices.getUserMedia({video:camera,audio:!camera})
  if(epoch!==videoEpoch){stream.getTracks().forEach(t=>t.stop());return}
  if(camera){
   const v=$('#video');cameraStream=v.srcObject=stream;v.hidden=false
   await v.play()
   if(epoch!==videoEpoch)return
   const c=document.createElement('canvas');c.width=96;c.height=72
   const g=c.getContext('2d',{willReadFrequently:true})
   if(window.FaceDetector)try{detector=new FaceDetector({fastMode:true,maxDetectedFaces:1})}catch{}
   let busy=false
   mediaTimer=setInterval(async()=>{
    if(busy||epoch!==videoEpoch)return
    busy=true
    try{
     let target
     if(detector){
      const a=(await detector.detect(v))[0]?.boundingBox
      if(a)target=[1-2*(a.x+a.width/2)/v.videoWidth,1-2*(a.y+a.height/2)/v.videoHeight]
     }else{
      g.drawImage(v,0,0,96,72);const data=g.getImageData(0,0,96,72).data
      target=deltaMotion(data,previousFrame,96,72);previousFrame=data
     }
     if(epoch!==videoEpoch)return
     brain.mediaTarget=true;brain.s.range=target?45:190
     if(target)[brain.s.target,brain.s.height]=target
     content('mediaState',(detector?'Face detection':'Motion only')+(target?' · tracking':' · searching')+' · virtual range')
    }catch{detector=null}finally{busy=false}
   },140)
  }else{
   soundStream=stream;const ac=micContext=new AudioContext(),an=ac.createAnalyser()
   ac.createMediaStreamSource(stream).connect(an);const wave=new Float32Array(an.fftSize)
   mediaTimer=setInterval(()=>{
    an.getFloatTimeDomainData(wave)
    const rms=Math.sqrt(wave.reduce((s,x)=>s+x*x,0)/wave.length)
    content('mediaState','Microphone RMS · '+rms.toFixed(3))
    if(rms>.1&&brain.t>throttle){interact('Sound');throttle=brain.t+3}
   },120)
  }
 }catch(e){if(epoch===videoEpoch){stopMedia();content('mediaState',e.name+' · unavailable')}}
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopMedia()})
labs.sensors=()=>{
 panel.innerHTML=group('Acceleration · g',graph('imu')+'<p id="axes"></p><p id="climate"></p>')+
 group('In-memory capture','<p id="captureState"></p>'+row(btn('record',recording?'End capture':'Record')+btn('replay',mode==='Recorded'?'Exit replay':'Replay')+btn('exportData','JSON ↓')))+
 (live()?group('Inject signals',sensors('range target height temp rh')+row(btn('shake','Shake')+btn('loud','Loud sound')))+
 group('Optional local inputs','<p>Camera uses face detection if supported, otherwise frame differences. Microphone measures level only. No media saved or sent. Selecting one stops the other.</p>'+row(btn('cam','Camera')+btn('mic','Mic')+btn('off','Stop'))+'<video hidden muted playsinline id="video" style="width:100%;transform:scaleX(-1)"></video><p id="mediaState">Off</p>'):'')
 hookSensors()
 bind('record',()=>{
  if(!recording){recorded=[];origin=mode}
  recording=!recording;content('record',recording?'End capture':'Record')
 }).disabled=mode==='Recorded'
 bind('replay',async()=>{
  if(mode==='Recorded')return disconnect()
  if(!recorded.length)return
  await disconnect();replay=0;replayStart=performance.now();changeMode('Recorded')
 })
 bind('exportData',()=>download('nova-stream.json',JSON.stringify({v:2,origin,samples:recorded})))
 bind('cam',()=>media(true));bind('mic',()=>media(false));bind('off',stopMedia)
 bind('shake',()=>interact('Shake'));bind('loud',()=>interact('Sound'))
}
labs.ai=()=>{
 const ml=NovaML,m=ml.metrics
 panel.innerHTML=group('IMU · 32 samples at 50 Hz',select('gesture',ml.labels,activeModel)+graph('mlGraph')+'<div id="prediction"></div>')+
 group('Label a window','<label>Session <input id="session" size="9" value="A01" maxlength="48"></label>'+select('label',ml.labels,activeModel)+btn('dataset','Export labeled JSONL')+'<p id="captureResult">Select a synthetic example or use the last 32 samples of a 50 Hz device stream.</p>')+
 group('Synthetic holdout · '+m.test+' windows','<p>Prototype classifier '+(100*m.model.accuracy).toFixed(1)+'% · rules '+(100*m.rules.accuracy).toFixed(1)+'%. No physical accuracy claim.</p><details><summary>Confusion matrix · true rows</summary><pre>'+m.model.confusion.map(r=>r.map(n=>String(n).padStart(3)).join('')).join('\n')+'</pre><p>'+ml.labels.join(' · ')+'</p></details><p>12 scaled features · two prototypes per class. Weights are relative, not calibrated probabilities.</p>')
 $('#gesture').onchange=e=>{activeModel=e.target.value;$('#label').value=activeModel;infer()}
 $('#gesture').disabled=!live()
 bind('dataset',()=>{
  try{
   const l=$('#label').value,s=$('#session').value
   const line=live()?ml.record(l,ml.examples[activeModel],s,'synthetic'):ml.capture(l,sensorHistory.slice(-32),s)
   download('nova-window.jsonl',line);content('captureResult','Exported · '+JSON.parse(line).source)
  }catch(e){content('captureResult',e.message)}
 })
 infer()
}
function infer(){
 const ml=NovaML
 try{
  const rows=live()?ml.examples[activeModel]:JSON.parse(ml.capture(activeModel,sensorHistory.slice(-32),'preview')).rows
  const a=ml.classify(rows)
  line($('#mlGraph'),rows,[0,1,2],palette,-3,3)
  $('#prediction').innerHTML='<p>'+(live()?'Synthetic':mode)+' · rules '+a.rules+'</p><strong>Model · '+a.label+'</strong>'+ml.labels.map((l,i)=>'<label>'+l+'<meter min="0" max="1" value="'+a.scores[i]+'"></meter>'+Math.round(a.scores[i]*100)+'%</label>').join('')
 }catch(e){content('prediction','Awaiting a continuous 50 Hz stream · '+e.message)}
}
const faults=['Sensors','Frozen','I2C','Supply dip','Servo blocked','Camera','Microphone','Communication loss','CPU overload','Bad configuration']
function fault(k,v){
 brain.fault(k,v)
 if(v&&['Supply dip','Servo blocked','Bad configuration'].includes(k))emergency()
 if(v&&k==='Bad configuration')brain.log(joint.calibrate({pan:400})?'Unexpected acceptance':'Rejected invalid limits')
}
labs.debug=()=>{
 panel.innerHTML=(live()?group('Inject a fault',faults.map((k,i)=>toggle('fault'+i,k,brain.faults.has(k))).join('')+
 row(btn('low','Low cell')+btn('corrupt','Bad memory')+btn('restart','Restart'))+btn('restore','Clear faults')):'')+
 group(live()?'Decision history':'Stream log','<pre style="max-height:420px" id="events"></pre>')
 if(!live())return
 faults.forEach((k,i)=>$('#fault'+i).onchange=e=>fault(k,e.target.checked))
 bind('low',()=>{brain.s.charge=false;brain.s.battery=9;brain.log('9% reserve')})
 bind('corrupt',()=>{
  const mock=new Memory({getItem:k=>k==='nova.v2'?'{' :k==='nova.previous'?JSON.stringify(mem.data):null})
  brain.log('Isolated memory test · '+mock.status)
 })
 bind('restart',()=>{restart();build()})
 bind('restore',()=>{for(const k of brain.faults)fault(k,false);brain.s.battery=86;build()})
}
function refreshLab(){
 const a=sensorHistory.at(-1)
 if(tab==='brain'&&live()){
  content('reason',brain.face+' · '+brain.why)
  for(const k in brain.m){$('#m'+k).value=brain.m[k];content('n'+k,Math.round(brain.m[k]))}
  line($('#emotionChart'),brain.history,['Happiness','Attention','Irritation'],palette,0,100)
  const m=mem.data
  content('memory',m.count+' interactions · '+mem.status+' · favorite '+(m.count?kinds[m.counts.indexOf(Math.max(...m.counts))]:'—'))
  content('inspectMem',JSON.stringify(m,null,1))
 }
 if(tab==='motion')content('angle',joint.pos.map(v=>v.toFixed(1)+'°').join(' / ')+' · '+(joint.stop?'Stopped':joint.active?'Moving':'Rest'))
 if(tab==='power'){
  const p=power(brain)
  content('budget',p.mode+' · '+Math.round(p.mw)+' mW · '+p.wh.toFixed(2)+' Wh usable · '+(isFinite(p.hours)?p.hours.toFixed(2)+' h remaining at fixed load':'Net charging'))
 }
 if(tab==='debug')content('events',live()?brain.events.map(e=>clock(e.t)+'  '+e.face+' · '+e.reason).join('\n'):wireLog.join('\n')+'\n'+JSON.stringify(stream,null,1))
 if(tab==='sensors'){
  line($('#imu'),sensorHistory,['x','y','z'],palette,-3,3)
  content('axes','XYZ · '+[a?.x,a?.y,a?.z].map(fmt).join(' / '))
  content('climate',fmt(a?.t)+' °C · '+fmt(a?.rh)+'% RH')
  content('captureState',origin+' · '+recorded.length+' / 3000 samples'+(recording?' · recording':''))
  content('record',recording?'End capture':'Record')
 }
 if(tab==='ai'&&!live())infer()
 if(tab==='device'){
  content('linkState',linkState+' · '+(link.active?firmware:'USB idle')+' · '+deviceStatus)
  content('linkInfo',stream?JSON.stringify(stream,null,1):'Waiting for data')
  content('wire',wireLog.slice(0,9).join('\n'))
  for(const id of ['sendRate','sendFace','silent','learn'])$('#'+id).disabled=linkState!=='connected'
  for(const id of ['mock','reconnect','connect'])$('#'+id).disabled=!!link.active
 }
}
