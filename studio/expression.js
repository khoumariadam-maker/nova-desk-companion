'use strict'
const neutral={width:22,height:36,spacing:52,radius:8,turn:0,left:0,right:0,intensity:100,x:0,y:0}
const cheeks={Idle:'#ff567a',Happy:'#ff71b3',Sad:'#508cff',Angry:'#ff3827',Sleepy:'#a78aff',Sleeping:'#444785',Curious:'#30dcd3',Excited:'#ff9734',Surprised:'#ffca50',Dizzy:'#ba73ff','Low battery':'#ff4337',Dreaming:'#9078ff'}
const pixel=document.createElement('canvas');pixel.width=128;pixel.height=64
function paintFace(canvas,name,t,options=neutral,gaze=[0,0],transition=1,animated=true,stars=3){
 const c=canvas.getContext('2d',{willReadFrequently:true}),i=poses.indexOf(name),o=options
 c.fillStyle='#000';c.fillRect(0,0,128,64);c.fillStyle=c.strokeStyle='#fff'
 c.lineCap='round';c.lineJoin='round'
 function line(p,w){c.lineWidth=w;c.beginPath();p.forEach(([x,y])=>c.lineTo(x,y));c.stroke()}
 function box(x,y,w,h,r,open=false){c.beginPath();c.roundRect(x-w/2,y-h/2,w,h,r);if(open){c.lineWidth=5;c.stroke()}else c.fill()}
 function star(x,y,r){c.fillRect(x-1,y-r,2,r*2);c.fillRect(x-r,y-1,r*2,2)}
 const period=t%11,beat=animated?Math.sin(t*2.8):0,k=o.intensity/100
 const move=animated?Math.round(1.3*Math.sin(t*2)+.7*Math.sin(t*4)):0
 for(const side of [-1,1]){
  const L=side===-1
  const blink=animated&&![5,25,24].includes(i)?clamp(Math.min(...[3.1,7.2,7.49,10.3].map(a=>Math.abs(period-a+side*.013)))*10,0,1):1
  const open=(1-(L?o.left:o.right)/100)*blink*(.12+.88*transition)
  let x=64+side*o.spacing/2+o.x+move+9*gaze[0]+(i===17?-13:i===18?13:i===15?-7:0)
  let y=32+o.y+beat-6*gaze[1]+(i===19?-12:i===20?12:i===15?-7:0)
  const w=o.width*(.8+.2*k),h=o.height*(.6+.4*k)
  c.save();c.translate(Math.round(x),Math.round(y))
  c.rotate((o.turn+side*k*({2:23,9:11,10:18,11:-13,13:-7}[i]||0))*Math.PI/180)
  if(open<.1)box(0,0,w,3,1)
  else{
   c.scale(1,open)
   switch(i){
    case 1:case 22:
     line(Array.from({length:25},(_,n)=>[(n-12)*w/16,8-(1-((n-12)/12)**2)*h*(i===22?.57:.41)]),i===22?10:8);break
    case 2:box(0,4,w*1.45,h*.43,5);break
    case 3:case 4:case 11:case 14:
     c.beginPath();c.moveTo(-w,-6+(i===3?-side*10:0));c.lineTo(w,-6+(i===3?side*10:0));c.lineTo(w,h);c.lineTo(-w,h);c.clip()
     box(0,-5,w*1.48,i===14?h*.48:h,o.radius+7);break
    case 5:case 25:box(0,5+beat*2,w*1.43,4,2);break
    case 6:case 13:box(i===13?Math.sin(34*t)*2:0,0,w,i===13?h*.7:h*1.12,o.radius,true);break
    case 7:line(Array.from({length:56},(_,n)=>[Math.sin(t*4+n*.22)*n*w/73,Math.cos(t*4+n*.22)*n*h/123]),4);break
    case 8:case 10:case 21:
     box(0,L?-3:5,L?w:w*1.2,L?h:i===21?4:h*.32,o.radius);break
    case 12:box(0,4,w*.8,h*.6,o.radius);break
    case 16:box(0,0,w*.82,h*(.82+.15*Math.sin(t*9+side)),o.radius);break
    case 23:box(0,7,w,h*.3,4,true);break
    case 24:box(0,0,w,4+h*(.5+.5*Math.sin(5*t+side)),o.radius);break
    default:box(0,0,w,h,o.radius)
   }
  }
  c.restore()
 }
 if([9,21,22].includes(i))star(112,11,5+beat*2)
 if(i===10){c.font='bold 17px monospace';c.fillText('?',106,20)}
 if(i===12)for(const x of [14,103])for(let j=0;j<3;j++)line([[x+j*5,51],[x+3+j*5,44]],2)
 if(i===14||i===15)for(let j=0;j<(i===15?1+Math.floor(t*3)%3:3);j++)box(56+j*8,51,4,4,1)
 if(i===16)for(const x of [9,119])box(x,32,4,13+8*beat,2)
 if(i===23){box(64,12,20,10,2,true);box(77,12,4,5,1);box(58,12,3,5,1)}
 if(i===25)for(let j=0;j<Math.min(stars+1,9);j++)star(9+j*13,12+Math.sin(t+j)*6,3+Math.cos(t+j))
 const bits=c.getImageData(0,0,128,64),bytes=new Uint8Array(1024)
 for(let n=0;n<8192;n++){
  const on=bits.data[n*4]>=120
  if(on)bytes[(n%128)+(n>>10)*128]|=1<<((n>>7)%8)
  bits.data[n*4]=bits.data[n*4+1]=bits.data[n*4+2]=on?255:0
 }
 canvas.raster=bits.data
 c.putImageData(bits,0,0);return bytes
}
const scores={
 Booting:[[330,70],[660,90],[990,140]],Happy:[[784,80],[988,90],[1318,160]],Curious:[[523,90],[0,50],[880,170]],
 Confused:[[660,90],[415,180],[0,60],[494,110]],Sad:[[523,150],[392,130],[294,220]],Angry:[[165,80],[0,30],[147,140]],
 Sleeping:[[440,120],[330,160],[220,300]],Wake:[[392,80],[587,90],[784,190]],'Low battery':[[220,160],[0,90],[196,160]],
 Notification:[[1175,100],[880,160]],Tap:[[740,55],[988,65]],Laughing:[[784,60],[1047,80],[0,60],[988,90],[1318,140]]
}
let audioContext
function playScore(notes,pitch=0){
 const ac=audioContext??=new AudioContext()
 ac.resume()
 let t=ac.currentTime
 for(const [hz,ms] of notes){
  const end=t+ms/1000
  if(hz){
   const osc=ac.createOscillator(),g=ac.createGain(),f=hz*2**(pitch/12)
   osc.type='triangle';osc.frequency.setValueAtTime(f,t);osc.frequency.exponentialRampToValueAtTime(f*1.065,end)
   g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.095,t+.009);g.gain.exponentialRampToValueAtTime(.0001,end)
   osc.connect(g).connect(ac.destination);osc.start(t);osc.stop(end)
  }
  t=end
 }
}
