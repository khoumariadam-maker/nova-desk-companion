// Deterministic virtual inputs and state policy. All times in monotonic milliseconds.
class Companion {
  constructor(config, report=()=>{}) {
    this.config=config
    this.t=config.thresholds
    this.report=report
    this.reset(0)
  }
  reset(now) {
    Object.assign(this,{temp:24,rh:48,auto:true,fault:false,boot:false,taps:[],peaks:[],raw:false,
      pressed:false,held:false,above:false,shock:false,last:now,changed:now,manual:false,
      state:'IDLE',x:0,y:0,z:1,lean:0,direction:0})
  }
  go(name,now,reason,manual=false) {
    if(this.boot) return
    this.manual=manual
    if(name!==this.state || manual) {
      this.state=name
      this.report(name,reason)
    }
    this.changed=now
    if(manual) this.last=now
  }
  input(down,now) {
    if(down!==this.raw) {this.raw=down;this.rawAt=now}
  }
  tick(now,x=0,y=0,z=1) {
    if(this.boot)return
    const t=this.t
    if(this.raw!==this.pressed&&now-this.rawAt>=t.debounceMs) {
      this.pressed=this.raw
      if(this.pressed) {
        this.last=this.down=now
        this.held=false
        this.taps=this.taps.filter(a=>now-a<=t.repeatMs)
        this.taps.push(now)
        this.go(this.taps.length>=t.angerCount?'ANGRY':this.taps.length>1?'EXCITED':'HAPPY',now,'Touch')
      }
    }
    if(this.pressed&&!this.held&&now-this.down>=t.longPressMs) {
      this.held=true; this.taps=[]
      this.go('SLEEPING',now,'Long touch')
    }
    if(this.fault) {this.peaks=[]; x=0;y=0;z=1}
    Object.assign(this,{x,y,z})
    this.lean+=.24*(x-this.lean)
    const dir=this.lean>t.tiltG?1:this.lean < -t.tiltG?-1:Math.abs(this.lean)<.7*t.tiltG?0:this.direction
    const g=Math.hypot(x,y,z)
    if(!this.fault&&!this.pressed) {
      if(g>=t.shakeG&&!this.above) {
        this.peaks=this.peaks.filter(a=>now-a<=1000)
        this.peaks.push(now)
        if(this.peaks.length>=3){this.last=now;this.go('DIZZY',now,'Shake')}
      }
      if(g>=t.shockG&&!this.shock&&this.state!=='DIZZY') {
        this.last=now
        this.go('SURPRISED',now,'Sudden motion')
      } else if(dir&&dir!==this.direction&&!['DIZZY','SURPRISED','SLEEPING'].includes(this.state)) {
        this.last=now
        this.go('CURIOUS',now,'Tilt')
      }
    }
    this.shock=g>=t.shockG
    this.above=g>=t.shakeG
    this.direction=dir
    if(this.state==='SLEEPING'||(this.manual&&!this.auto))return
    const duration=this.config.emotions[this.state].durationMs
    if(now-this.changed<(duration||(this.manual?4000:0)))return
    const quiet=now-this.last
    if(this.auto&&quiet>=t.sleepMs)this.go('SLEEPING',now,'Inactivity')
    else if(this.auto&&quiet>=t.sleepyMs) {
      if(this.state!=='SLEEPY')this.go('SLEEPY',now,'Inactivity')
    } else if(!this.fault&&(this.temp<t.coldC||this.temp>t.hotC||this.rh<t.dryRH||this.rh>t.wetRH)) {
      if(this.state!=='SAD')this.go('SAD',now,'Environment')
    } else if(this.state!=='IDLE'||this.manual)this.go('IDLE',now,'Settled')
  }
}
if(typeof module!=='undefined')module.exports=Companion
