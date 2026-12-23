'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {setTimeout: wait}=require('node:timers/promises');
require('./model.js');
require('./infer.js');
require('../firmware/studio.js');

const rows=fs.readFileSync(__dirname+'/synthetic.jsonl','utf8').trim().split('\n').map(line=>JSON.parse(line));
const expected=JSON.parse(fs.readFileSync(0,'utf8'));
assert.equal(rows.length,420);
for (let i=0;i<rows.length;i++) {
  const r=rows[i], [label,rules,features]=expected[i];
  assert.deepEqual(JSON.parse(NovaML.record(r.label,r.rows,r.session,r.source)),JSON.parse(JSON.stringify(r))); // JSON maps -0 to 0
  assert.ok(NovaML.features(r.rows).every((f,j)=>Math.abs(f-features[j])<1e-8));
  const result=NovaML.classify(r.rows);
  assert.equal(result.label,label);
  assert.equal(result.rules,rules);
  assert.ok(Math.abs(result.scores.reduce((v,x)=>v+x)-1)<1e-8);
}
assert.throws(()=>NovaML.record('unknown',rows[0].rows,'A'));
assert.throws(()=>NovaML.classify([]));
console.log('PASS all 420 JS feature vectors, rules, learned labels, scores and JSONL round trips');

async function testLink() {
  const hello = '{"v":2,"type":"hello","fw":"awakening-2.0"}\n';
  const frame={v:2,type:'sample',flags:15,a:[.01,-.05,.99,85.2],ms:80,t:21,rh:39,
               face:'SAD',gesture:'unknown',us:0,touches:6};
  const decode = p=>NovaLink.decode(JSON.stringify({...frame,...p}));
  assert.equal(decode().gz,85.2);
  assert.equal(decode({flags:0}).x,null);
  assert.equal(decode({flags:0}).t,null);
  for (const invalid of [{v:1},{us:-1},{flags:16},{ms:1.1},{a:[1,2,3,999]},
                         {a:[null,0,0,0]},{face:'?ACC'},{gesture:'<img>'},{t:86}])
    assert.throws(()=>decode(invalid));
  const burst = Array.from({length:32},(_,i)=>({...decode({ms:(0xffffff00+i*20)>>>0}),mock:true}));
  assert.equal(JSON.parse(NovaML.capture('stationary',burst,'A')).source,'mock');
  for (const bad of [{ms:0},{imu:false},{mock:false},{v:1},{x:null}]) {
    const rejected=burst.slice();
    rejected[4]={...burst[4],...bad};
    assert.throws(()=>NovaML.capture('stationary',rejected,'A'));
  }
  const events=[], writes=[];
  let controller,closed=0,chosen=0;
  const port={
    async open({baudRate}) {
      assert.equal(baudRate,115200);
      this.readable=new ReadableStream({start(c){controller=c;}});
      this.writable=new WritableStream({write(buf){writes.push(new TextDecoder().decode(buf));}});
    },
    async close(){
      assert(!this.readable.locked && !this.writable.locked);
      closed++;
    }
  };
  Object.defineProperty(globalThis,'navigator',{value:{serial:{
    async requestPort(opts){ chosen++; assert.equal(opts.filters[0].usbVendorId,0x303a); return port; }
  }}});
  const send=str=>controller.enqueue(new TextEncoder().encode(str));
  const link=new NovaLink(e=>events.push(e));
  assert(link.mock());
  assert(await link.rate(50));
  assert(await link.face('DIZZY'));
  await wait(70);
  assert(events.some(e=>e.mock && e.type==='sample' && e.face==='DIZZY'));
  await link.close();
  assert.equal(chosen,0);
  assert(await link.connect());
  send('boot\n'+JSON.stringify(frame)+'\n'+hello.slice(0,5));
  await wait(10);
  assert.equal(await link.rate(50),false);
  assert(!events.some(e=>!e.mock&&e.type==='sample'));
  send(hello.slice(5)+'x'.repeat(500)+'\n'+JSON.stringify(frame)+'\n');
  await wait(10);
  assert(events.some(e=>!e.mock && e.type==='sample' && e.face==='SAD'));
  assert.equal(await link.face('DIZZY\nN2 RATE 50'),false);
  assert(await link.face('DIZZY'));
  assert(await link.rate(50));
  assert(await link.mute(true));
  assert(await link.learn(false));
  assert.deepEqual(writes,['N2 FACE DIZZY\n','N2 RATE 50\n','N2 MUTE 1\n','N2 LEARN 0\n']);
  await link.close();
  assert.equal(closed,1);
  assert(await link.reconnect());
  send(hello);
  await wait(10);
  controller.close();
  await wait(10);
  assert.equal(events.at(-1).status,'disconnected');
  assert.equal(closed,2);
  assert.equal(chosen,1);
  console.log('PASS mock, schema validation, identity gating, partial and oversized frames, TX, reconnect and loss');
}
testLink().catch(e=>{ console.error(e); process.exitCode=1; });
