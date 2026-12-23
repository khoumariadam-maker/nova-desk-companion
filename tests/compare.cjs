// Same monotonic trace through real firmware C++ and the portable browser model.
const assert=require('node:assert/strict'),fs=require('node:fs'),cp=require('node:child_process')
const Engine=require('../simulator/engine.js')
global.window={}
require('../simulator/data.js')
require('../simulator/board.js')
const cfg=require('../firmware/behavior.json')
assert.deepEqual(window.CONFIG,cfg)
assert.deepEqual(window.PARTS,require('../hardware/bom/parts.json'))
for(const p of window.PARTS){
 const b=window.BOARD.parts.find(it=>it.ref===p.ref)
 assert.ok(b,p.ref)
 assert.equal(b.footprint,p.footprint)
 for(const q of b.pads)if(q.number){
   const expected=p.pins[q.number]
   // KiCad assigns private names to pads flagged no-connect in the schematic.
   if(expected===null && q.net.startsWith('unconnected-('+p.ref+'-')){
     assert(q.net.endsWith('-Pad'+q.number+')'),q.net)
     assert(!window.BOARD.tracks.some(tr=>tr.net===q.net),q.net)
   }else assert.equal(q.net,expected===null?'':expected,p.ref+' pad '+q.number)
 }
}
console.log('Browser data, physical footprints and exported pads match manifest:',window.PARTS.length)
process.chdir(__dirname+'/../firmware')
if(fs.existsSync('D:/msys64/ucrt64/bin/g++.exe'))process.env.PATH='D:/msys64/ucrt64/bin;'+process.env.PATH
const bin='.pio/replay'+(process.platform==='win32'?'.exe':'')
fs.mkdirSync('.pio',{recursive:true})
cp.execFileSync('g++',['-std=c++11','-Iinclude','../tests/replay.cpp','-o',bin])
const r=new Engine(cfg),rows=[],states=[]
let t=0
function send(dt=20,pressed=0,x=0,z=1,temp=23,rh=45,good=1) {
  t+=dt
  rows.push([t,pressed,good,good,x,0,z,temp,rh].join(' '))
  r.temp=temp;r.rh=rh;r.fault=!good
  r.input(!!pressed,t);r.tick(t,x,0,z)
  states.push(r.state)
}
send();send(20,1);send();send(50)
for(let i=0;i<3;i++){send(100,1);send(40,1);send(80);send(40)}
send(5000)
for(let i=0;i<12;i++)send(20,0,-.7,.714)
send(2600);send(30,0,0,1.56);send(2000)
for(let i=0;i<3;i++){send(100,0,0,2.3);send(100)}
send(5000);send(200,0,0,1,32);send(150,0,0,2.2,34,90,0)
send(200,0,0,1,25,87);send()
send(46000);send(47000);send(100,1);send(40,1);send(1300,1);send(5);send(50)
const result=cp.execFileSync(bin,[],{input:rows.join('\n')+'\n',encoding:'utf8'}).trim().split(/\r?\n/)
assert.deepEqual(result,states)
assert.equal(new Set(states).size,10)
console.log('C++ and JS agree at all',states.length,'samples, covering all ten moods')
console.log(states.filter((v,i)=>v!==states[i-1]).join(' -> '))
