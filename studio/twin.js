'use strict'
// Right-handed millimetres. Positive Z points toward the glass.
const rad=Math.PI/180
const translate=(x=0,y=0,z=0)=>[1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1]
function rot(a,axis=1){
 const r=translate(),i=(axis+1)%3,j=(axis+2)%3
 r[i*5]=r[j*5]=Math.cos(a*rad);r[i*4+j]=Math.sin(a*rad);r[j*4+i]=-r[i*4+j]
 return r
}
const matrix=(...list)=>list.reduce((a,b)=>b.map((_,i)=>{
 const r=i%4,j=i-r
 return a[r]*b[j]+a[4+r]*b[j+1]+a[8+r]*b[j+2]+a[12+r]*b[j+3]
}))
// Loft rounded rectangular rings through circular front and back fillets.
function shellMesh(w,h,d,r,b){
 const verts=[],index=[]
 b=Math.min(b,r-.001,d*.499)
 const rings=[]
 for(const s of [-1,1])for(let j=0;j<=5;j++){
  const a=(s<0?j-5:j)*Math.PI/10
  rings.push([s*(d/2-b)+b*Math.sin(a),r-b+b*Math.cos(a),a])
 }
 const steps=9,n=4*(steps+1)
 for(const [z,rr,a] of rings)for(let k=0;k<4;k++)for(let i=0;i<=steps;i++){
  const t=(k+i/steps)*Math.PI/2,x=Math.cos(t),y=Math.sin(t)
  const X=(w/2-r)*(k===0||k===3?1:-1)+rr*x,Y=(h/2-r)*(k<2?1:-1)+rr*y
  verts.push(X,Y,z,x*Math.cos(a),y*Math.cos(a),Math.sin(a),X/w+.5,.5-Y/h)
 }
 for(let j=0;j<rings.length-1;j++)for(let i=0;i<n;i++){
  const u=j*n+i,v=j*n+(i+1)%n
  index.push(u,v,v+n,u,v+n,u+n)
 }
 const f=(rings.length-1)*n
 for(let i=1;i<n-1;i++)index.push(0,i+1,i,f,f+i,f+i+1)
 return [new Float32Array(verts),new Uint16Array(index)]
}
const vs=`#version 300 es
layout(location=0)in vec3 position;
layout(location=1)in vec3 normal;
layout(location=2)in vec2 tex;
uniform mat4 m;
uniform vec2 scale;
out vec3 N;out vec3 P;out vec2 uv;
void main(){
 vec4 p=m*vec4(position,1.);
 P=p.xyz;N=mat3(m)*normal;uv=tex;
 gl_Position=vec4(p.xy*scale,-p.z/360.,1.-p.z/610.);
}`
const fs=`#version 300 es
precision highp float;
in vec3 N;in vec3 P;in vec2 uv;
uniform vec4 color;
uniform float light;uniform int mat;
uniform sampler2D oled;
out vec4 outColor;
void main(){
 vec3 n=normalize(N),eye=normalize(vec3(0.,0.,610.)-P);
 float lam=max(dot(n,normalize(vec3(-.5,.9,.65))),0.);
 float rim=pow(1.-abs(dot(n,eye)),3.);
 vec3 refl=reflect(-eye,n);
 float hi=pow(max(0.,dot(refl,normalize(vec3(-.6,.7,.7)))),16.);
 float fill=smoothstep(-1.,1.,n.y);
 vec3 c=color.rgb*(.38+.38*fill+.36*lam)+vec3(.86,.91,1.)*(.22*rim+.12*hi);
 c*=mix(vec3(.15,.2,.32),vec3(1.),light);
 if(mat==1||mat==2){
   float window=smoothstep(.48,.51,refl.y-refl.x*.33);
   c=vec3(.024,.038,.055)+light*(vec3(.7,.85,1.)*(.24*rim+.06*window+.17*hi+.042*fill+.12*smoothstep(25.,75.,P.y-P.x*.34)));
   if(mat==2){
    vec2 cell=fract(uv*vec2(128,64));
    float dotMask=smoothstep(.0,.17,min(min(cell.x,cell.y),min(1.-cell.x,1.-cell.y)));
    float v=texture(oled,uv).r;
    float glow=0.;
    for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++)glow+=texture(oled,uv+vec2(i,j)*vec2(.012,.024)).r;
    c+=vec3(.22,.85,1.)*glow*.011+vec3(.74,1.,1.)*v*(.76+.24*dotMask);
   }
 }
 if(mat==3)c=color.rgb*(1.+.4*lam);
 if(mat==4)c+=light*(.32*hi+.15*rim);
 if(mat==5)c=vec3(.17,.21,.28);
 if(mat==6)c=color.rgb;
 outColor=vec4(c,color.a);
}`
function rgb(hex){return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255)}
class Twin{
 constructor(canvas){
  this.canvas=canvas;this.reset()
  this.explode=0;this.xray=false;this.lift=0;this.roll=0;this.desk=0;this.real=false
  const gl=this.gl=canvas.getContext('webgl2',{alpha:true,antialias:true,preserveDrawingBuffer:true})
  if(!gl)return
  const prog=gl.createProgram()
  for(const [type,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
   const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s)
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s))
   gl.attachShader(prog,s)
  }
  gl.linkProgram(prog);gl.useProgram(prog)
  this.u=Object.fromEntries(['m','scale','light','color','mat'].map(k=>[k,gl.getUniformLocation(prog,k)]))
  this.meshes=new Map()
  gl.bindTexture(gl.TEXTURE_2D,gl.createTexture())
  for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST)
  gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.enable(gl.BLEND)
  gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)
 }
 reset(){this.yaw=-18;this.pitch=13;this.zoom=1;this.x=this.y=this.desk=0}
 geometry(w,h,d,r,b){
  const key=[w,h,d,r,b].join()
  if(this.meshes.has(key))return this.meshes.get(key)
  const gl=this.gl,vao=gl.createVertexArray()
  gl.bindVertexArray(vao)
  const [v,i]=shellMesh(w,h,d,r,b)
  for(const [target,data] of [[gl.ARRAY_BUFFER,v],[gl.ELEMENT_ARRAY_BUFFER,i]]){
   gl.bindBuffer(target,gl.createBuffer());gl.bufferData(target,data,gl.STATIC_DRAW)
  }
  for(const j of [0,1,2]){
   gl.enableVertexAttribArray(j);gl.vertexAttribPointer(j,j===2?2:3,gl.FLOAT,false,32,j*12)
  }
  const g={vao,count:i.length};this.meshes.set(key,g);return g
 }
 draw(pos,face,light,shiver=0){
  const {canvas,gl,u}=this
  if(!gl)return
  const w=canvas.clientWidth,h=canvas.clientHeight
  if(!w||!h)return
  const dpi=Math.min(1.7,devicePixelRatio)
  if(canvas.width!==Math.round(w*dpi)||canvas.height!==Math.round(h*dpi)){
   canvas.width=Math.round(w*dpi);canvas.height=Math.round(h*dpi);gl.viewport(0,0,canvas.width,canvas.height)
  }
  gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,128,64,0,gl.RGBA,gl.UNSIGNED_BYTE,pixel.raster)
  const e=this.explode,scale=this.scale=this.zoom*Math.min(w/164,(h-105)/162)/(1+e*1.25)
  gl.uniform2f(u.scale,scale*2/w,scale*2/h);gl.uniform1f(u.light,.1+light*.011)
  const view=matrix(translate(this.x/scale,(this.y+29)/scale),rot(this.pitch,0),rot(this.yaw),translate(this.desk,-60-e*34,-10))
  const root=matrix(view,translate(shiver,this.lift),rot(this.roll,2))
  const pivot=matrix(root,translate(0,e*76,22),rot(pos[0]))
  const head=matrix(pivot,translate(0,86+e*25),rot(-pos[1],0))
  const white='#ebedef',dark='#2e3139',metal='#9ca5b2',led=cheeks[face]||'#ff7489'
  const transparent=[],parts=this.parts=[]
  const solid=(g,m,color,mat,alpha)=>{
   gl.bindVertexArray(g.vao);gl.uniformMatrix4fv(u.m,false,m)
   gl.uniform4f(u.color,...rgb(color),alpha);gl.uniform1i(u.mat,mat)
   gl.drawElements(gl.TRIANGLES,g.count,gl.UNSIGNED_SHORT,0)
  }
  const box=(parent,x,y,z,w,h,d,r,b,color,mat=0,axis='',name='',cover=false)=>{
   const g=this.geometry(w,h,d,r,b)
   let m=matrix(parent,translate(x,y,z))
   if(axis)m=matrix(m,axis==='x'?rot(90):rot(-90,0))
   if(name){
    const f=scale/(1-m[14]/610)
    parts.push({name,x:canvas.clientWidth/2+m[12]*f,y:canvas.clientHeight/2-m[13]*f,z:m[14],r:Math.max(w,h)*f/2})
   }
   const col=name&&this.selected===name?'#c1ff67':color
   if(cover&&this.xray)transparent.push([g,m,col,mat,.16])
   else solid(g,m,col,mat,1)
  }
  // Rear-facing service connector, horizontal PCB and base stack.
  box(root,0,1.8,0,86,96,3.6,14,1,dark,0,'y','Feet')
  box(root,0,15,0,90,100,25,15,4,white,0,'y','Base',true)
  box(root,0,27.9+e*54,0,88.5,98.5,1.5,14,.6,led,3,'y','Light guide',true)
  box(root,0,31+e*54,0,90,100,6,15,2.9,white,0,'y','Lid',true)
  box(root,0,36.5+e*64,22,30,30,5,15,1,dark,4,'y','Pan joint')
  box(root,0,14.5,-50.3,15,7,1.3,3,.4,metal,4)
  box(root,0,14.5,-51,12,5,.7,2,.2,'#12151c')
  box(root,0,14.5,-51.6,8,1,.6,.4,.2,metal)
  for(const s of [-1,1])for(let i=-2;i<=2;i++)
   box(root,s*45.05,16,15+i*4,1.9,10-Math.abs(i),.45,.9,.15,dark,0,'x')
  for(const s of [-1,1])box(root,s*28,13,50.1,3,3,.8,1.5,.25,dark)
  // Draw a small inset wordmark from physical strokes.
  const logo=[[-8,0,0],[-6,0,0],[-7,0,33],[1.8,0,20],[3,0,-20],[6,0,-20],[7.3,0,20]]
  for(const [x,y,a] of logo)box(matrix(root,translate(x,14+y,50.12),rot(a,2)),0,0,0,.5,3.2,.24,.22,.08,'#555d6a')
  box(root,-2.2,14,50.12,3.3,3.3,.3,1,.1,'#555d6a');box(root,-2.2,14,50.36,2.1,2.2,.26,.6,.08,white)
  box(root,6.7,13.6,50.13,1.6,.5,.2,.2,.08,'#555d6a')
  if(this.xray||e){
   const pcb=matrix(root,translate(0,11.8+e*30,-17))
   box(pcb,0,0,0,60,60,1.6,4,.3,'#14846b',0,'y','PCB')
   for(const p of window.BOARD?.parts||[]){
    if(p.w<.4||p.h<.4)continue
    const big=p.ref==='U1'
    box(pcb,30-p.x,p.side==='F'?big?2.5:1.4:-1.4,30-p.y,p.w,p.h,big?3.3:1.2,.18,.1,big?metal:dark,0,'y',p.ref)
   }
   box(root,0,-7-e*29,0,90,100,14,15,3,white,0,'y','Plinth',true)
   box(root,0,-7-e*14,0,40,32,8,3,2,'#91a3b8',4,'y','Cell envelope')
   box(root,5.5,19+e*20,22,23,23,12,1,.5,'#2468d7',0,'','Pan servo')
   box(head,29,0,-5.5,29,12.2,23,1,.5,'#2468d7',0,'','Tilt servo')
   box(head,0,0,19+e*15,28,28,2,2,.3,'#256b8c',0,'','Display')
  }
  box(pivot,0,41.5,0,100,5,20,2.5,2,white,0,'','Yoke')
  for(const s of [-1,1]){
   box(pivot,s*47.5,65,0,22,57,5,10,2,white,0,'x','Arm')
   box(pivot,s*46,86,0,22,22,9,11,1,metal,4,'x','Bearing')
   box(pivot,s*50,86,0,19,19,3,9.5,1,white,0,'x','Pivot')
   box(pivot,s*51.6,86,0,11,11,1,5.5,.45,dark,4,'x')
   box(pivot,s*52,86,0,7,7,1.4,3.5,.6,metal,4,'x')
  }
  box(head,0,0,-10-e*24,85.6,63.6,30,13,9,'#ced2dc',0,'','Rear shell',true)
  box(head,0,0,5,85.4,63.4,1.5,13,.6,metal,4,'','Seal',true)
  box(head,0,0,15+e*18,86,64,20,13,7,white,0,'','Head',true)
  box(head,0,32.1,13+e*18,20,11,.75,5,.33,metal,4,'y','Touch')
  box(head,0,32.4,13+e*18,18.5,10,.55,4.9,.24,white,0,'y','Touch')
  const glass=matrix(head,translate(0,0,25+e*42))
  box(glass,0,-1,0,77,52,3,12,1.46,dark,4,'','Bezel',true)
  box(glass,0,-1,1,75.6,50.8,2.8,11,1.3,dark,1,'','Glass',true)
  box(glass,0,0,2.44,this.real?25:62,this.real?14:31,.3,2,.12,dark,2,'','OLED',true)
  for(const s of [-1,1]){
   box(glass,s*25,this.real?-9:-15,2.65,10.2,4.5,1,2,.48,'#4a2231',0,'','',true)
   box(glass,s*25,this.real?-9:-15,3,9,3.4,1.2,1.7,.5,led,3,'','Cheek',true)
  }
  for(const [i,col] of [metal,'#17191e','#354a69','#090c17'].entries())
   box(glass,0,22,2.3+i*.37,9-i*1.9,9-i*1.9,1.4,(9-i*1.9)/2,.55,col,4,'','Camera')
  box(glass,-.7,22.7,4.2,1,1,.45,.5,.2,'#96cdff',3)
  gl.depthMask(false);transparent.forEach(a=>solid(...a));gl.depthMask(true)
 }
 hit(x,y){
  const hit=this.parts?.filter(p=>Math.hypot(x-p.x,y-p.y)<p.r+3)
  return hit?.sort((a,b)=>this.xray?a.r-b.r:b.z-a.z)[0]?.name
 }
}
