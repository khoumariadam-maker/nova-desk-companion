// Browser and Node inference from the generated model.js. Scores are relative weights.
(() => {
  'use strict';
  const {labels, fields, metrics, scales, centers, examples} = globalThis.NovaWeights;
  const mean = a => a.reduce((x,y)=>x+y, 0)/a.length;
  function validate(rows) {
    const bounds = [4,4,4,251];
    if (!Array.isArray(rows) || rows.length !== 32) throw Error('Expected 32 IMU samples');
    for (const r of rows) {
      if (!Array.isArray(r) || r.length !== 4) throw Error('Expected x,y,z,gz');
      for (let j=0;j<4;j++) if (!Number.isFinite(r[j]) || Math.abs(r[j])>bounds[j]) throw Error('IMU range');
    }
  }
  function features(rows) {
    validate(rows);
    const norm = rows.map(([x,y,z])=>Math.hypot(x,y,z));
    const jerk = rows.slice(1).map(([x,y,z],i)=>Math.hypot(x-rows[i][0],y-rows[i][1],z-rows[i][2]));
    const z = rows.map(r=>r[2]), g = rows.map(r=>Math.abs(r[3]));
    return [Math.min(...norm), Math.max(...norm), Math.sqrt(mean(norm.map(n=>(n-1)**2))),
      mean(rows.map(([x,y])=>Math.hypot(x,y))), mean(g), Math.max(...g), mean(jerk), Math.max(...jerk),
      mean(z.slice(0,8)), mean(z.slice(-8)), mean(g.slice(0,8)), mean(g.slice(-8))];
  }
  function rules(f) {
    if (f[6]>.51) return 2;
    if (f[7]>.55) return f[10]>9 ? 5 : 4;
    if (f[3]>.29) return 3;
    if (f[11]-f[10]>6) return 1;
    return f[2]>.07 || f[4]>7 ? 6 : 0;
  }
  function classify(rows) {
    const f = features(rows);
    const d = centers.map(c=>c.reduce((v,x,j)=>v+(x-f[j]*scales[j])**2,0));
    const a = labels.map((_,i)=>Math.min(d[i*2],d[i*2+1]));
    const best = Math.min(...a);
    const weights = a.map(x=>Math.exp((best-x)/2));
    const sum = weights.reduce((x,y)=>x+y);
    return {label:labels[a.indexOf(best)], rules:labels[rules(f)], scores:weights.map(x=>x/sum)};
  }
  function record(label,rows,session,source='simulation') {
    validate(rows);
    if (!labels.includes(label) || typeof session!=='string' || !/^[\w-]{1,48}$/.test(session)
       || !['simulation','mock','device','synthetic'].includes(source)) throw Error('Dataset metadata');
    return JSON.stringify({v:1,hz:50,label,rows,session,source})+'\n';
  }
  // Record only complete bursts. Preserve the source attached by the link adapter.
  function capture(label,samples,session) {
    if (!Array.isArray(samples) || samples.length!==32) throw Error('Expected 32 link samples');
    const mock = samples[0]?.mock;
    const rows=[];
    for (let i=0;i<32;i++) {
      const s=samples[i];
      if (s?.type!=='sample' || s.v!==2 || s.imu!==true || typeof mock!=='boolean' || s.mock!==mock ||
          !Number.isInteger(s.ms) || s.ms<0 || s.ms>0xffffffff) throw Error('Invalid link sample');
      if (i) {
        const dt=(s.ms-samples[i-1].ms)>>>0;
        if (dt<18 || dt>30) throw Error('Need contiguous 50 Hz data');
      }
      rows.push([s.x,s.y,s.z,s.gz]);
    }
    return record(label,rows,session,mock?'mock':'device');
  }
  globalThis.NovaML = {labels,fields,metrics,examples,features,classify,record,capture};
})();
