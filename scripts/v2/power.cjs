// Compare Studio against a separate rail budget and a full-charge energy calculation.
const assert = require('node:assert/strict');
const {Brain, power, watts} = require('../../studio/brain.js');
const path = require('node:path');
const fs = require('node:fs');
const lines=['Assumed current (mA). 5 V source, 3.3 V LDO. No hardware measurements.'];
const scenarios = {
    'Active': [80,25,5,6,2,18,30,0,0,0],
    'Interactive': [80,25,5,6,2,18,30,100,100,300],
    'Stress': [355,40,6,9,3,124,30,100,100,2000]
};
lines.push('Name | LDO mA | carrier mA | external mA | 5 V equiv mW | LDO heat mW');
for(const [name,[cpu,oled,imu,misc,iq,led,aux,cam,amp,motor]] of Object.entries(scenarios)){
    const ldo=cpu+oled+imu+misc+aux+cam;
    const local=ldo+iq+led;
    const mw=5*(local+amp+motor);
    if(name!=='Stress') assert.equal(mw,watts[name]);
    lines.push([name,ldo,local,amp+motor,mw,Math.round(ldo*1.7)].join(' | '));
}
lines.push('Mode | load mW | net battery mW (negative = charge) | hypothetical hours at 2 Ah, 3.7 V, 80% usable, 85% conversion, zero activity increment');
for(const [mode,mw] of Object.entries(watts)){
    const s={capacity:2000,activity:0,battery:100,charge:mode==='Charging',mode};
    const result=power({s});
    const net=mw/0.85-(s.charge?1800:0);
    assert.equal(result.mode,mode);
    assert.equal(result.mw,mw);
    assert.ok(Math.abs(result.net-net)<1e-6);
    if(net>0)assert.ok(Math.abs(result.hours-5920/net)<1e-6);
    lines.push([mode,mw,net.toFixed(2),net>0?result.hours.toFixed(2):'charging'].join(' | '));
}
assert.equal(power({s:{capacity:2000,battery:100,mode:'Active',activity:8}}).mw,1030);
lines.push('Checked 8 mode calculations and the default active increment.');
console.log(lines.join('\n'));
fs.writeFileSync(path.join(__dirname,'../../hardware/v2/power.txt'),lines.join('\n')+'\n');
