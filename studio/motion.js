'use strict'
// Pan, pitch (positive up), requested time in ms. Each keyframe comes to rest.
const moves={Happy:[[0,-8,320],[0,6,310],[0,-7,300],[0,4,320],[0,0,280]],
 Curious:[[12,9,650],[6,5,560]],Confused:[[-14,9,500],[9,2,640]],Sad:[[0,-13,1500]],
 Sleeping:[[0,-17,2100]],Sleepy:[[0,-10,1400]],Surprised:[[0,12,420],[0,1,650]],
 Laughing:[[-16,6,550],[15,-3,710],[-13,6,690],[14,-4,720],[0,0,560]],
 Excited:[[0,8,380],[0,-6,400],[0,8,400],[0,0,420]],'Looking left':[[-22,0,900]],
 'Looking right':[[22,0,900]],'Looking up':[[0,12,750]],'Looking down':[[0,-12,750]]}
class Motion{
 constructor(){this.pos=[0,0];this.config={speed:80,accel:280,pan:40,tilt:20};this.stop=false;this.queue=[]}
 valid(c){
  return !!c&&[['pan',1,40],['tilt',1,20],['speed',1,120],['accel',1,400]].every(([k,a,b])=>Number.isFinite(c[k])&&c[k]>=a&&c[k]<=b)
 }
 calibrate(c){
  if(!this.valid(c)||Math.abs(this.pos[0])>c.pan||Math.abs(this.pos[1])>c.tilt||this.active)return false
  this.config={...c};return true
 }
 halt(){this.stop=true;this.active=null;this.queue=[]}
 play(seq){
  if(this.stop||!Array.isArray(seq)||!seq.every(r=>Array.isArray(r)&&r.length===3&&r.every(Number.isFinite)&&r[2]>0))return false
  this.queue=seq.map(row=>[...row])
  return true
 }
 step(dt,gaze=[0,0]){
  if(this.stop||!Number.isFinite(dt)||dt<=0||!Array.isArray(gaze)||gaze.length!==2||!gaze.every(Number.isFinite))return
  const clamp=(v,a,b)=>Math.max(a,Math.min(v,b))
  const c=this.config
  if(!this.active){
   const [p,q,ms]=this.queue.shift()||[...gaze,300]
   const end=[clamp(p,-c.pan,c.pan),clamp(q,-c.tilt,c.tilt)]
   const d=Math.max(...end.map((v,i)=>Math.abs(v-this.pos[i])))
   if(d<.25)return
   this.active={from:this.pos.slice(),end,t:0,duration:Math.max(ms/1000,1.875*d/c.speed,Math.sqrt(5.78*d/c.accel))}
  }
  const a=this.active,x=Math.min(1,(a.t+=dt)/a.duration),f=x*x*x*(10+x*(-15+6*x))
  this.pos=a.from.map((v,i)=>v+f*(a.end[i]-v))
  if(x>=1)this.active=null
 }
}
if(typeof module!=='undefined')module.exports={Motion,moves}
