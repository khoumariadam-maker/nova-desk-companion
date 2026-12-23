'use strict';
// Offline unit and integration checks. These modules are the shipped browser sources.
const test=require('node:test');
const assert=require('node:assert/strict');
const {Brain,Memory,validMemory,power,poses,watts}=require('../studio/brain.js');
const {Motion,moves}=require('../studio/motion.js');

class Storage {
  constructor(){ this.map=new Map(); this.writes=0; }
  getItem(k){ return this.map.get(k)??null; }
  setItem(k,v){ if(this.full) throw Error('Quota'); this.map.set(k,v); this.writes++; }
  removeItem(k){ this.map.delete(k); }
}
const start=(seed=42,hour=9)=>new Brain(new Memory(new Storage()),seed,hour);
const advance=(b,seconds)=>{ for(let i=0;i<Math.round(seconds*20);i++) b.tick(); };
const approx=(a,b,tol=1e-8)=>assert.ok(Math.abs(a-b)<=tol, a+' vs '+b);

test('same seed and timed inputs replay the same decisions, history and energy',()=>{
  function trace(seed){
    const b=start(seed);
    const actions=new Map([[40,'Arrive'],[130,'Pet'],[350,'Tap'],[520,'Pick up'],[630,'Place'],
      [860,'Leave'],[1500,'Sleep'],[2090,'Wake'],[2160,'Shake'],[2680,'Pet']]);
    const ticks=[];
    for(let i=0;i<4200;i++){
      if(actions.has(i)) b.input(actions.get(i));
      b.tick();
      assert.ok(poses.includes(b.face));
      for(const x of Object.values(b.m)) assert.ok(x>=0 && x<=100);
      if(i%20===0) ticks.push([b.face,b.why,b.s.battery]);
    }
    assert.equal(b.t,210);
    assert.equal(b.history.length,120);
    assert.equal(Object.keys(b.m).length,10);
    assert.ok(validMemory(b.mem.data));
    return {ticks,events:b.events,history:b.history,memory:b.mem.data};
  }
  const a=trace(42);
  assert.deepEqual(a,trace(42));
  assert.notDeepEqual(a.ticks,trace(400).ticks);
});

test('memory round-trip, retention, backup recovery and rejection of bad structures',()=>{
  const store=new Storage(),m=new Memory(store);
  m.data.retention=8;
  for(let i=0;i<20;i++)m.note('Tap',i);
  m.save();
  const n=store.writes;
  m.save();
  assert.equal(store.writes,n);
  assert.deepEqual(new Memory(store).data,m.data);
  assert.equal(m.data.recent.length,8);
  assert.deepEqual(m.data.recent[0],['Tap',12]);
  m.note('Pet',15);m.save();
  store.setItem('nova.v2','{invalid');
  const backup=new Memory(store);
  assert.ok(validMemory(backup.data));
  assert.equal(backup.data.count,20);
  assert.match(backup.status,/Recovered/);
  store.setItem('nova.previous','{"version":99}');
  assert.equal(new Memory(store).data.count,0);
  for(const patch of [{version:1},{count:-1},{count:22},{affinity:Infinity},{affinity:-3},
    {retention:123},{recent:[['Tap',24]]},{recent:[['Unknown',4]]},{recent:[['Tap',0,'extra']]},
    {recent:[null]},{wakes:[]},{counts:[1]},{hours:Array(24).fill(-1)}])
    assert.equal(validMemory({...m.data,...patch}),false,JSON.stringify(patch));
  assert.equal(validMemory(null),false);
});

test('quota denial, inaccessible storage, privacy, no retained events, factory reset',()=>{
  const store=new Storage(),m=new Memory(store);
  m.data.retention=0;m.note('Pet',23);store.full=true;
  m.save();assert.ok(m.dirty);assert.equal(store.writes,0);
  assert.deepEqual(m.data.recent,[]);
  store.full=false;m.save();
  assert.equal(new Memory(store).data.count,1);
  m.clear(false);
  m.note('Tap',0);m.save();
  assert.equal(store.getItem('nova.v2'),null);
  assert.equal(store.getItem('nova.previous'),null);
  const privateStartup=new Memory(store);
  assert.equal(privateStartup.enabled,false);assert.equal(privateStartup.data.count,0);
  privateStartup.clear(true);
  assert.equal(new Memory(store).enabled,true);
  const blocked=new Memory({getItem(){throw Error('Blocked')}});
  blocked.note('Pet',0);blocked.save();assert.equal(blocked.data.count,1);
});

test('touch response reflects rapid repetition, contact type, energy and absence',()=>{
  const b=start();
  for (const face of ['Happy','Excited','Angry']) {
    b.input('Tap');assert.equal(b.face,face);advance(b,.2);
  }
  const angry=b.m.Irritation;
  b.input('Pet');assert.ok(b.m.Irritation<angry);
  const over=start();
  for(let i=0;i<4;i++)over.input('Tap');
  assert.equal(over.face,'Looking left');
  const tired=start();tired.m.Energy=20;tired.input('Tap');assert.equal(tired.face,'Sleepy');
  const lonely=start();advance(lonely,31);lonely.input('Tap');assert.equal(lonely.face,'Laughing');
  const familiar=start();for(let i=0;i<6;i++)familiar.mem.note('Pet',9);
  familiar.input('Arrive');assert.equal(familiar.face,'Happy');
  const newVisitor=start();newVisitor.input('Arrive');assert.equal(newVisitor.face,'Curious');
});

test('sleep, dream, wake transition, inactivity and focus interval',()=>{
  const b=start(8,23);
  b.input('Sleep');assert.equal(b.face,'Sleeping');
  advance(b,16.1);assert.equal(b.face,'Dreaming');
  advance(b,4);assert.equal(b.face,'Sleeping');
  b.input('Tap');assert.equal(b.face,'Sleepy');
  advance(b,1.9);assert.equal(b.face,'Happy');
  assert.equal(b.mem.data.sleeps[23],1);assert.equal(b.mem.data.wakes[23],1);
  advance(b,150);assert.ok(b.sleep);
  const c=start();c.input('Focus');advance(c,1499);
  assert.equal(c.sleep,false);assert.ok(c.focus);
  advance(c,1);assert.equal(c.face,'Laughing');assert.equal(c.focus,0);
  const count=c.mem.data.count;c.input('Dance');assert.equal(c.mem.data.count,count);
  advance(c,6);c.input('Dance');assert.equal(c.mem.data.count,count+1);
});

test('distance hysteresis, target decay, camera loss and recovery',()=>{
  const b=start();advance(b,2);
  b.s.range=70;b.tick();assert.equal(b.present,false);
  b.s.range=55;b.s.target=1;b.s.height=-.6;advance(b,2);
  assert.ok(b.present && b.gaze[0]>.95 && b.gaze[1]<-.55);
  b.s.range=70;advance(b,2);assert.ok(b.present);
  b.s.range=95;advance(b,1);assert.ok(b.present);
  advance(b,2);assert.ok(!b.present && b.gaze.every(x=>Math.abs(x)<.04));
  b.s.range=40;b.fault('Camera',true);advance(b,2);
  assert.ok(b.present && Math.abs(b.gaze[0])<.04);
  b.fault('Camera',false);advance(b,2);assert.ok(b.gaze[0]>.95);
  b.fault('CPU overload',true);advance(b,2);assert.ok(Math.abs(b.gaze[0])<.04);
});

test('failure isolation, environment and supply recovery',()=>{
  for(const fault of ['Sensors','Frozen','I2C']){
    const b=start();b.s.temp=35;advance(b,2);assert.equal(b.face,'Sad');
    b.fault(fault,true);advance(b,2);assert.equal(b.face,'Idle');
    b.input('Shake');assert.equal(b.face,'Idle');
    b.input('Tap');assert.equal(b.face,'Happy');
    b.fault(fault,false);b.input('Shake');assert.equal(b.face,'Dizzy');
  }
  const b=start();b.fault('Microphone',true);b.input('Sound');assert.equal(b.face,'Booting');
  b.fault('Microphone',false);b.input('Sound');assert.equal(b.face,'Listening');
  b.s.light=5;b.input('Sound');assert.equal(b.face,'Scared');
  b.fault('Supply dip',true);b.tick();assert.equal(b.face,'Low battery');
  b.fault('Supply dip',false);advance(b,1);assert.notEqual(b.face,'Low battery');
  b.s.battery=2;b.input('Tap');assert.equal(b.face,'Low battery');
  b.s.charge=true;advance(b,2);assert.notEqual(b.face,'Low battery');
});

test('eight power estimates, elapsed energy, capacity scaling, charge and reserve',()=>{
  const b=start();
  assert.equal(Object.keys(watts).length,8);
  b.s.battery=100;b.s.activity=0;
  for(const [mode,mw] of Object.entries(watts)){
    b.s.mode=mode;b.s.charge=mode==='Charging';
    const r=power(b);assert.equal(r.mode,mode);approx(r.mw,mw);approx(r.wh,5.92);
    if(mode==='Charging') assert.ok(r.net<0);
    else approx(r.hours,5.92*.85*1000/mw);
  }
  b.s.mode='Active';b.s.charge=false;b.s.activity=8;
  const r=power(b);approx(r.mw,1030);
  advance(b,60);approx(b.s.battery,100-100/(60*r.hours));
  b.s.capacity=4000;b.s.battery=100;approx(power(b).hours,2*r.hours);
  b.s.mode='Auto';b.s.battery=14;assert.equal(power(b).mode,'Low battery');
  b.s.battery=3;assert.equal(power(b).mode,'Critical battery');
  b.s.charge=true;advance(b,60);assert.ok(b.s.battery>3);
  b.s.battery=100;advance(b,5);assert.equal(b.s.battery,100);
  b.s.charge=false;b.input('Sleep');assert.equal(power(b).mode,'Light sleep');
  advance(b,301);assert.equal(power(b).mode,'Deep sleep');
});

test('all supplied keyframes respect travel, velocity and acceleration at 1 ms resolution',()=>{
  const dt=.001;
  for(const [name,seq] of Object.entries({...moves,limits:[[100,-90,1],[-60,40,1],[0,0,1]]})){
    const m=new Motion();m.play(seq);
    const {speed,accel,pan,tilt}=m.config;
    let v0=[0,0],time=0;
    while(m.queue.length||m.active){
      const p0=m.pos.slice();m.step(dt);
      assert.ok((time+=dt)<60,name);
      const v=m.pos.map((x,i)=>(x-p0[i])/dt);
      for(let i=0;i<2;i++){
        assert.ok(Math.abs(m.pos[i])<=[pan,tilt][i]+1e-7,name);
        assert.ok(Math.abs(v[i])<=speed+1e-5,name);
        assert.ok(Math.abs(v[i]-v0[i])/dt<=accel+1e-4,name);
      }
      v0=v;
    }
    approx(m.pos[0],seq.at(-1)[0]);approx(m.pos[1],seq.at(-1)[1]);
  }
});

test('calibration rejects invalid/in-flight settings, supports travel limits and latches halt',()=>{
  const m=new Motion(),c={pan:12,tilt:8,speed:40,accel:100};
  for(const patch of [{pan:0},{pan:41},{tilt:21},{speed:Infinity},{speed:0},{accel:NaN},{accel:-2}])
    assert.equal(m.calibrate({...c,...patch}),false);
  assert.ok(m.calibrate(c));m.play([[90,-90,1]]);m.step(.05);
  assert.equal(m.calibrate(c),false);
  for(let i=0;i<30;i++)m.step(.05,[12,-8]);
  approx(m.pos[0],12);approx(m.pos[1],-8);
  assert.equal(m.calibrate({...c,pan:11}),false);
  m.play([[0,0,500]]);m.step(.1);m.halt();
  const hold=m.pos.slice();
  m.play(moves.Happy);for(let i=0;i<25;i++)m.step(.05,[-10,0]);
  assert.deepEqual(m.pos,hold);assert.equal(m.queue.length,0);
});

test('malformed trajectories cannot propagate NaN',()=>{
  const m=new Motion();
  assert.equal(m.calibrate(null),false);
  for (const seq of [null,[[NaN,0,10]],[[1,2,NaN]],[[1,0,-10]],[[0,0]],[[1,0,1],null]])
    assert.equal(m.play(seq),false);
  for (const dt of [-1,0,NaN,Infinity])m.step(dt,[2,1]);
  m.step(.05,[NaN,0]);m.step(.05,null);
  assert.deepEqual(m.pos,[0,0]);
});


test('hour buckets roll over, history stays bounded and preference changes the response',()=>{
  const b=start(42,23);
  b.steps=71998;
  b.tick();b.input('Pet');
  b.tick();b.input('Tap');
  assert.equal(b.mem.data.hours[23],1);
  assert.equal(b.mem.data.hours[0],1);
  const c=start(42);
  for(let i=0;i<150;i++){ c.log('e'+i);c.mem.note('Pet',c.hourNow); }
  assert.equal(c.events.length,90);assert.equal(c.events[0].reason,'e149');
  assert.ok(validMemory(c.mem.data));
  c.input('Pet');assert.equal(c.face,'Winking');
  assert.ok(c.m.Familiarity>90);
  const d=start(42);d.input('Pet');assert.notEqual(d.face,'Winking');
});

test('queued motion is independent of editor mutations, tiny gaze inputs stay at rest',()=>{
  const m=new Motion(), seq=[[20,0,300]];
  m.step(.01,[.2,.1]);
  assert.deepEqual(m.pos,[0,0]);
  m.play(seq);seq[0][0]=-20;
  m.step(.01);
  assert.ok(m.pos[0]>0);
  approx(m.active.duration,Math.sqrt(5.78*20/280));
  for(let i=0;i<64;i++)m.step(.01,[20,0]);
  approx(m.pos[0],20);
});
