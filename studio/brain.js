'use strict'
const clamp=(x,l=0,h=100)=>Math.max(l,Math.min(h,x))
const poses=['Idle','Happy','Sad','Angry','Sleepy','Sleeping','Surprised','Dizzy','Curious','Excited','Confused','Suspicious','Embarrassed','Scared','Disappointed','Thinking','Listening','Looking left','Looking right','Looking up','Looking down','Winking','Laughing','Low battery','Booting','Dreaming']
const kinds=['Tap','Pet','Pick up','Shake','Arrive','Sound','Dance','Wake','Sleep','Focus','Place']
const hours=()=>Array(24).fill(0)
const defaults=()=>({version:2,count:0,affinity:0,hours:hours(),counts:kinds.map(()=>0),wakes:hours(),sleeps:hours(),recent:[],retention:32})
function validMemory(m){
 const ints=(v,n)=>Array.isArray(v)&&v.length===n&&v.every(a=>Number.isSafeInteger(a)&&a>=0)
 return m?.version===2&&ints([m.count],1)&&Number.isFinite(m.affinity)&&m.affinity>=0&&m.affinity<=100&&
  ints(m.hours,24)&&ints(m.wakes,24)&&ints(m.sleeps,24)&&ints(m.counts,kinds.length)&&
  [0,8,32,64].includes(m.retention)&&Array.isArray(m.recent)&&m.recent.length<=m.retention&&
  m.recent.length<=m.count&&m.recent.every(e=>Array.isArray(e)&&e.length===2&&kinds.includes(e[0])&&ints([e[1]],1)&&e[1]<24)&&
  m.counts.reduce((s,a)=>s+a,0)===m.count&&m.hours.reduce((s,a)=>s+a,0)===m.count
}
class Memory{
 constructor(storage){
  this.store=storage;this.enabled=true;this.status='Session only';this.data=defaults()
  try{
   this.enabled=storage.getItem('nova.private')!=='1'
   if(!this.enabled){this.status='Private';return}
   this.status='New memory'
   for(const key of ['nova.v2','nova.previous']){
    const raw=storage.getItem(key)
    if(!raw)continue
    try{
     const m=JSON.parse(raw)
     if(validMemory(m)){this.data=m;this.status=key==='nova.v2'?'Restored':'Recovered backup';break}
    }catch{}
    this.status='Rejected invalid data'
   }
  }catch{this.enabled=false}
 }
 save(){
  if(!this.enabled||!this.dirty||!validMemory(this.data))return
  try{
   const s=JSON.stringify(this.data)
   let backup=s
   try{
    const old=this.store.getItem('nova.v2'),v=JSON.parse(old)
    if(validMemory(v)&&v.retention===this.data.retention)backup=old
   }catch{}
   this.store.setItem('nova.previous',backup);this.store.setItem('nova.v2',s)
   this.status='Saved locally';this.dirty=false
  }catch{this.status='Storage unavailable'}
 }
 clear(enabled=this.enabled){
  this.enabled=enabled;this.data=defaults();this.dirty=false
  try{
   this.store.removeItem('nova.v2');this.store.removeItem('nova.previous')
   this.store.setItem('nova.private',enabled?'0':'1');this.status=enabled?'Cleared':'Private'
  }catch{this.status='Storage unavailable'}
 }
 note(type,h){
  const m=this.data,i=kinds.indexOf(type)
  if(i===-1)return
  m.count++;m.hours[h]++;m.counts[i]++
  m.affinity=clamp(m.affinity+(type==='Shake'?-.5:1.3)*(1-m.affinity/110))
  m.recent.push([type,h]);while(m.recent.length>m.retention)m.recent.shift()
  this.dirty=true
 }
}
const watts={Active:830,Interactive:3330,Standby:240,'Light sleep':65,'Deep sleep':5,Charging:830,'Low battery':380,'Critical battery':20}
function power(b){
 const mode=b.s.battery<=3&&!b.s.charge?'Critical battery':b.s.charge?'Charging':b.s.battery<15?'Low battery':b.s.mode!=='Auto'?b.s.mode:b.sleep?b.t-b.bed>300?'Deep sleep':'Light sleep':b.face==='Sleepy'?'Standby':b.t-b.last<4?'Interactive':'Active'
 const mw=watts[mode]+((mode==='Active'||mode==='Charging')?25*b.s.activity:0)
 const net=mw/.85-(mode==='Charging'?1800:0),wh=b.s.capacity*3.7*.8/1000
 return {mode,mw,net,wh,hours:net>0?wh*10*b.s.battery/net:Infinity}
}
class Brain{
 constructor(mem,seed=42,hour=9){
  this.mem=mem;this.seed=seed>>>0;this.hour=hour;this.t=0;this.steps=0
  this.m={Happiness:68,Energy:86,Curiosity:64,Boredom:5,Attention:72,Familiarity:mem.data.affinity,Irritation:0,Excitement:17,Sleepiness:4,Social:42}
  this.s={temp:24,rh:48,light:72,range:90,battery:86,charge:false,activity:8,capacity:2000,mode:'Auto',target:0,height:0}
  this.face='Booting';this.why='Power on';this.start=0;this.until=1.1;this.last=0;this.next=10
  this.faults=new Set();this.events=[];this.history=[];this.taps=[];this.sleep=false;this.focus=0
  this.gaze=[0,0];this.present=false;this.lost=0;this.bed=0;this.dream=0
 }
 random(){this.seed=(Math.imul(this.seed,1664525)+1013904223)>>>0;return this.seed/4294967296}
 get hourNow(){return Math.floor(this.hour+this.t/3600)%24}
 log(reason){this.events.unshift({t:this.t,face:this.face,reason});this.events.length=Math.min(90,this.events.length)}
 set(face,reason,d=2){
  if(this.face!==face||reason!==this.why){
   this.start=this.t;this.face=face;this.why=reason;this.log(reason);this.onChange?.(face)
  }
  this.until=this.t+d
 }
 fault(k,yes){
  if(yes)this.faults.add(k);else this.faults.delete(k)
  this.log(k+(yes?' · injected':' · recovered'))
 }
 input(k){
  const m=this.m,s=this.s,t=this.t,h=this.hourNow,mem=this.mem.data,quiet=t-this.last
  if(k==='Leave'){s.range=210;this.log('Visitor left');return}
  if(k==='Arrive'){s.range=40;this.present=true}
  if(k==='Sleep'){this.mem.note(k,h);this.rest('Asked to sleep');return}
  if(s.battery<=3&&!s.charge){this.set('Low battery','Critical reserve',1);return}
  if(k==='Sound'&&this.faults.has('Microphone'))return
  if(['Pick up','Shake','Place'].includes(k)&&this.blind)return
  if(k==='Dance'&&this.lastDance!=null&&t-this.lastDance<6){this.log('Dance cooldown');return}
  const favorite=mem.count>4&&mem.counts[kinds.indexOf(k)]===Math.max(...mem.counts)
  this.mem.note(k,h);m.Familiarity=mem.affinity
  this.last=t;this.next=t+9+this.random()*6
  m.Attention=clamp(m.Attention+24);m.Excitement=clamp(m.Excitement+12);m.Boredom=0
  if(this.sleep){
   this.sleep=false;mem.wakes[h]++;this.mem.dirty=true
   this.set('Sleepy','Slow wake · '+k,1.8);this.waking=true;return
  }
  if(k==='Focus'){this.focus=t+1500;this.set('Thinking','Study interval started');return}
  if(k==='Dance'){this.lastDance=t;this.set('Laughing','Two-step',4);return}
  if(k==='Tap'||k==='Pet'){
   this.taps=this.taps.filter(v=>v>t-2)
   if(k==='Tap')this.taps.push(t)
   m.Irritation=clamp(m.Irritation+(k==='Pet'?-12:this.taps.length>=3?48:5))
   m.Happiness=clamp(m.Happiness+(m.Irritation>50?-15:favorite?14:7))
   if(m.Irritation>=85)this.set('Looking left','Needs space')
   else if(m.Irritation>50)this.set('Angry','Too many taps')
   else if(m.Energy<25||s.battery<15)this.set('Sleepy','Saving energy')
   else if(quiet>30)this.set('Laughing','Missed you')
   else if(favorite&&this.random()<.6)this.set('Winking','Recognized favorite')
   else if(k==='Pet')this.set(this.random()<.5?'Embarrassed':'Laughing','Head stroke')
   else this.set(m.Happiness>83||this.taps.length===2?'Excited':'Happy','Touch',2.6)
  }else if(k==='Arrive'){
   this.set(m.Familiarity>25||mem.hours[h]>6?'Happy':'Curious',mem.hours[h]>6?'Familiar hour':'Visitor in range',3)
  }else this.set(({Sound:s.light<15?'Scared':'Listening',Shake:'Dizzy','Pick up':'Surprised',Place:'Confused',Wake:'Winking'})[k]||'Idle',k,2.4)
 }
 rest(reason){
  this.waking=false
  if(!this.sleep){this.mem.data.sleeps[this.hourNow]++;this.mem.dirty=true;this.bed=this.t;this.dream=this.t+16}
  this.sleep=true;this.set('Sleeping',reason,0)
 }
 get blind(){return ['Sensors','I2C','Frozen'].some(k=>this.faults.has(k))}
 tick(){
  const dt=.05,t=this.t=++this.steps/20,m=this.m,s=this.s,quiet=t-this.last
  const p=power(this)
  s.battery=clamp(s.battery-p.net*dt/(36000*p.wh))
  const noVision=this.faults.has('Camera')||this.faults.has('CPU overload')
  const seen=!this.blind&&s.range<(this.present?85:65)
  if(seen){
   this.lost=0
   if(!this.present){this.present=true;if(quiet>.2){const r=s.range;this.input('Arrive');s.range=r}}
  }else if((this.lost+=dt)>1.25)this.present=false
  for(let i=0;i<2;i++){
   const x=seen&&!noVision?[s.target,s.height][i]:this.present&&!noVision?this.gaze[i]:0
   if(Math.abs(this.gaze[i]-x)>.035)this.gaze[i]+=(x-this.gaze[i])*.16
  }
  const bad=!this.blind&&(s.temp<16||s.temp>30||s.rh<25||s.rh>75)
  const drift=(key,target,tau)=>m[key]=clamp(m[key]+(target-m[key])*dt/tau)
  drift('Irritation',0,9);drift('Excitement',0,7);drift('Happiness',bad?18:this.present?75:54,35)
  drift('Attention',this.sleep?0:this.present?90:16,8);drift('Social',this.present?95:12,25)
  drift('Energy',this.sleep?100:Math.min(s.battery,10),this.sleep?65:360)
  drift('Boredom',this.sleep||this.present||quiet<6?0:100,22)
  drift('Curiosity',this.present?82:22+m.Boredom*.5,14)
  drift('Sleepiness',this.sleep?100:quiet*.93+(100-m.Energy)*.2+(s.light<15?45:0)-(this.present?42:0),8)
  if(this.steps%10===0){this.history.push({...m});if(this.history.length>120)this.history.shift()}
  if(this.focus&&t>=this.focus){this.focus=0;this.input('Dance')}
  if((s.battery<=3&&!s.charge)||this.faults.has('Supply dip')){this.set('Low battery','Output inhibited',.2);return}
  if(t<this.until)return
  if(this.waking){this.waking=false;this.set('Happy','Awake');return}
  if(this.sleep){
   if(t>=this.dream){this.dream=t+18+this.random()*20;this.set('Dreaming','Memory constellation',4)}
   else if(this.face!=='Sleeping')this.set('Sleeping','Resting',0)
   return
  }
  if(s.battery<15&&!s.charge){this.set('Low battery','Reserve below 15%',.2);return}
  if(m.Sleepiness>88&&!this.focus){this.rest('Inactivity');return}
  if(m.Sleepiness>63&&!this.focus){this.set('Sleepy','Attention fading',1);return}
  if(bad){this.set('Sad','Outside comfort band',1);return}
  if(t>=this.next&&!this.focus){
   const u=[['Thinking',m.Boredom],['Curious',m.Curiosity],['Winking',m.Social*.6],['Suspicious',m.Irritation],['Looking up',26],['Looking right',23]]
   let r=this.random()*u.reduce((n,a)=>n+a[1],0)
   const [name,w]=u.find(a=>(r-=a[1])<=0)
   this.set(name,'Idle choice · weight '+Math.round(w),2.2);this.next=t+8+this.random()*10
  }else this.set('Idle',this.focus?'Studying quietly':this.present?'Following visitor':'At ease',0)
 }
}
if(typeof module!=='undefined')module.exports={Brain,Memory,power,validMemory,poses,kinds,watts,clamp}
