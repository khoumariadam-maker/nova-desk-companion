// Read-only until a versioned device beacon. No startup I/O, automatic re-open or arbitrary writes.
(() => {
  'use strict';
  const faces = 'IDLE HAPPY SAD ANGRY SLEEPY SLEEPING SURPRISED DIZZY CURIOUS EXCITED'.split(' ');
  const gestures = 'unknown stationary picked_up shaken tilted tapped placed_down carried'.split(' ');
  const bound = (x,lo,hi) => Number.isFinite(x) && x>=lo && x<=hi;
  const uint = x => Number.isInteger(x) && bound(x,0,0xffffffff);

  function decode(line) {
    if (line.length>255) throw Error('Oversized packet');
    const p = JSON.parse(line);
    if (p?.v!==2) throw Error('Version');
    if (p.type==='hello' && p.fw==='awakening-2.0') return {type:'hello',v:2,fw:p.fw};
    if (p.type==='ack' && ['FACE','RATE','MUTE','LEARN'].includes(p.cmd)) return {type:'ack',v:2,cmd:p.cmd};
    if (p.type==='error' && p.error==='command') return {type:'error',v:2,error:'Command rejected'};
    if (p.type!=='sample' || !uint(p.ms) || !uint(p.flags) || p.flags>15 ||
        !Array.isArray(p.a) || p.a.length!==4 || p.a.some((x,i)=>!bound(x,i<3?-4:-251,i<3?4:251)) ||
        !bound(p.t,-40,85) || !bound(p.rh,0,100) || !faces.includes(p.face) ||
        !gestures.includes(p.gesture) || !uint(p.us) || !uint(p.touches) || p.touches>65535)
      throw Error('Invalid sample');
    const imu = !!(p.flags&1), env=!!(p.flags&2);
    const [x,y,z,gz] = imu ? p.a : [null,null,null,null];
    return {type:'sample',v:2,ms:p.ms,imu,x,y,z,gz,env,t:env?p.t:null,rh:env?p.rh:null,
      touch:!!(p.flags&4),oled:!!(p.flags&8),face:p.face,gesture:imu?p.gesture:'unknown',
      us:imu?p.us:null,touches:p.touches};
  }

  class NovaLink {
    constructor(listener) {
      this.listener = listener;
      this.active = null;
      this.lastPort = null;
    }
    static decode(line) { return decode(line); }
    emit(s,event) {
      if (this.active===s) this.listener({...event,mock:s.mock});
    }
    fail(s,error) { this.emit(s,{type:'error',error}); }
    begin(mock) {
      const s = {mock,ready:false,hz:2,face:'IDLE',last:Date.now(),buffer:'',skip:false};
      this.active = s;
      this.emit(s,{type:'status',status:'connecting'});
      return s;
    }
    async connect() { return this.open(false); }
    async reconnect() { return this.open(true); }
    async open(reuse) {
      if (this.active) { this.fail(this.active,'Disconnect the current session first'); return false; }
      const s = this.begin(false);
      try {
        if (!globalThis.navigator?.serial) throw Error('Web Serial unavailable. Use Chromium on localhost.');
        // Restrict selection to native Espressif USB Serial/JTAG bridges.
        const port = reuse ? this.lastPort : await navigator.serial.requestPort({
          filters:[{usbVendorId:0x303a,usbProductId:0x1001}]});
        if (!port) throw Error('No previously identified device');
        if (s!==this.active) return false;
        await port.open({baudRate:115200});
        if (s!==this.active) { await port.close(); return false; }
        s.port = port;
        s.reader = port.readable.getReader();
        s.writer = port.writable.getWriter();
        s.last = Date.now();
        s.timer = setInterval(()=>{
          if (s===this.active && Date.now()-s.last>4000) {
            this.fail(s,s.ready?'Telemetry timed out':'NOVA identity timeout');
            this.close();
          }
        },500);
        this.read(s);
        return true;
      } catch (e) {
        this.fail(s,e.name==='NotFoundError'?'Selection cancelled':e.message);
        if (this.active===s) await this.close();
        return false;
      }
    }
    async read(s) {
      const decoder = new TextDecoder();
      try {
        while (s===this.active) {
          const {value,done} = await s.reader.read();
          if (done || s!==this.active) break;
          for (const c of decoder.decode(value,{stream:true})) {
            if (c!=='\n') {
              if (s.buffer.length>=255) s.skip=true;
              if (!s.skip) s.buffer+=c;
              continue;
            }
            const line = s.buffer;
            const skip = s.skip;
            s.buffer=''; s.skip=false;
            let p;
            try {
              if (skip) throw Error('Length');
              p=decode(line);
            } catch {
              if (s.ready) this.fail(s,'Malformed frame discarded');
              continue;
            }
            this.accept(s,p);
          }
        }
      } catch { /* A port removal ends this session. */ }
      if (s===this.active) {
        this.fail(s,'Serial stream ended');
        await this.close();
      }
    }
    accept(s,p) {
      if (!s.ready) {
        if (p.type!=='hello') return;
        s.ready=true;
        if (!s.mock) this.lastPort=s.port;
        this.emit(s,{type:'status',status:'connected'});
      } else if (p.type==='hello') return;
      if (p.type==='sample') s.last=Date.now();
      this.emit(s,p);
    }
    async close() {
      const s = this.active;
      if (!s) return;
      this.active=null;
      clearInterval(s.timer);
      this.listener({type:'status',status:'disconnected',mock:s.mock});
      let failed = false;
      for (const release of [
        ()=>s.reader?.cancel(), ()=>s.reader?.releaseLock(), ()=>s.writer?.abort(),
        ()=>s.writer?.releaseLock(), ()=>s.port?.close()
      ]) {
        try { await release(); } catch { failed=true; }
      }
      if (failed && !this.active) this.listener({type:'error',mock:s.mock,error:'Port closed unexpectedly'});
    }
    mock() {
      if (this.active) { this.fail(this.active,'Disconnect the current session first'); return false; }
      const s=this.begin(true);
      s.ms=0;
      this.accept(s,decode('{"type":"hello","v":2,"fw":"awakening-2.0"}'));
      this.mockStream(s);
      return true;
    }
    mockStream(s) {
      clearInterval(s.timer);
      s.timer=setInterval(()=>{
        s.ms=(s.ms+1000/s.hz)>>>0;
        const t=s.ms/1000;
        const x=.3*Math.sin(t*2);
        const p={type:'sample',v:2,ms:s.ms,flags:11,a:[x,0,Math.sqrt(1-x*x),6*Math.sin(t)],
          t:23+Math.sin(t/13),rh:45+Math.sin(t/7),face:s.ms<s.until?s.face:'IDLE',
          gesture:'unknown',us:0,touches:0};
        this.accept(s,decode(JSON.stringify(p)));
      },1000/s.hz);
    }
    async command(cmd,val) {
      const s=this.active;
      if (!s) return false;
      if (!s.ready) { this.fail(s,'Awaiting NOVA identification'); return false; }
      if (!({FACE:faces, RATE:[2,10,50], MUTE:[true,false], LEARN:[true,false]})[cmd]?.includes?.(val)) {
        this.fail(s,'Invalid command'); return false;
      }
      if (s.mock) {
        if (cmd==='FACE') { s.face=val; s.until=s.ms+3000; }
        if (cmd==='RATE') { s.hz=val; this.mockStream(s); }
        this.emit(s,{type:'ack',v:2,cmd});
        return true;
      }
      try {
        const arg = typeof val==='boolean' ? Number(val) : val;
        await s.writer.write(new TextEncoder().encode('N2 '+cmd+' '+arg+'\n'));
        return true;
      } catch {
        this.fail(s,'Write failed');
        if (s===this.active) await this.close();
        return false;
      }
    }
    face(name) { return this.command('FACE',name); }
    rate(hz) { return this.command('RATE',hz); }
    mute(muted) { return this.command('MUTE',muted); }
    learn(enable) { return this.command('LEARN',enable); }
  }
  globalThis.NovaLink=NovaLink;
})();
