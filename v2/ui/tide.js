// A small landscape drawn once, like a woodcut. Only the paper boat and swallows move.
const river = `<div class="river" aria-hidden="true"><canvas width="1800" height="780"></canvas>
<svg class="birds" viewBox="0 0 900 390" fill="currentColor">
<path d="M436 95q9-3 15 7 7-14 21-13-13 3-21 18-5-8-15-12M483 78q7-1 10 5 6-11 15-10-9 3-15 13-4-6-10-8M392 91q7 1 10 6 4-7 11-6-7 2-11 9z"/>
</svg>
<svg class="skiff" viewBox="0 0 156 90">
<path d="M3 28 85 48 153 21 112 66 46 66Z" fill="#b77728"/>
<path d="M3 28 72 55 46 66Z" fill="#efb951"/>
<path d="M71 3 39 42 75 55 119 36Z" fill="#ffe1a0"/>
<path d="M71 3 75 55 119 36Z" fill="#d99835"/>
<path d="M46 66 153 21 112 66Z" fill="#f1bb58"/>
<path d="M48 66 153 21 75 57Z" fill="#ffda86"/>
<path d="M51 68H116L104 70 75 69 45 71ZM33 73 114 72 87 75ZM73 78H99L88 80H70" fill="#a57f43" opacity=".45"/>
</svg></div>`
let printCanvas
function drawRiver() {
  const canvas = document.querySelector('.river canvas')
  if (!canvas) return
  const c = canvas.getContext('2d')
  if (printCanvas) return c.drawImage(printCanvas,0,0)
  printCanvas=canvas
  c.scale(2,2)
  let seed=26
  const rnd=()=> (seed=seed*16807%2147483647)/2147483647
  const horizon=267
  const gradient=(a,b,ink,alpha)=>{
    const g=c.createLinearGradient(0,a,0,b)
    g.addColorStop(0,ink);g.addColorStop(1,ink+alpha)
    return g
  }
  function pine(x,y,h,ink) {
    c.fillStyle=ink
    const lean=(rnd()-.5)*h*.18
    c.beginPath()
    c.moveTo(x-h*.016,y);c.lineTo(x+lean,y-h);c.lineTo(x+h*.013,y)
    for(let j=0;j<h*.73;j++){
      const t=rnd()*.74+.11, u=x+lean*(1-t), v=y-h+t*h
      c.moveTo(u,v)
      c.lineTo(u+(j%2?1:-1)*h*t*(.07+rnd()*.21), v+h*(.02+rnd()*.1))
      c.lineTo(u,v+h*.075)
    }
    c.fill()
  }
  function ridge(knots,base,color,amp,trees,opacity) {
    const phases=Array.from({length:9},()=>6*rnd())
    const height=[]
    c.beginPath()
    let i=0
    for(let j=0;j<=1800;j++){
      const x=j/2
      if(x>knots[i+1][0])i++
      const [a,u]=knots[i], [b,v]=knots[i+1],t=(x-a)/(b-a)
      let y=u+(v-u)*(t*.68+(.5-.5*Math.cos(t*Math.PI))*.32)
      for(let k=0;k<9;k++)y+=amp*Math.sin(x*.047*2**k+phases[k])*.59**k
      y=Math.min(base,y)
      height.push(y)
      c.lineTo(x,y)
    }
    c.lineTo(900,base);c.lineTo(0,base);c.closePath()
    c.fillStyle=gradient(Math.min(...height),base,color,opacity);c.fill()
    if(trees)for(let j=0;j<1800;j+=1+Math.floor(5*rnd())){
      const y=height[j]
      if(base-y>3)pine(j/2,y+3,Math.min(1,(base-y)/38)*trees*(.22+rnd()**3),color)
    }
    c.fillStyle=color+'24'
    for(let a=0;a<4900;a++){
      const j=Math.floor(rnd()*1800),y=height[j],depth=(base-y)*rnd()**2
      if(base-y>3)c.fillRect(j/2,y+depth,.3+rnd()*.9,rnd()*Math.min(7,base-y-depth))
    }
  }
  ridge([[0,242],[125,204],[204,165],[244,179],[339,120],[373,145],[395,137],[511,208],[735,241],[900,250]],261,'#c8d5c6',6,0,'12')
  ridge([[0,258],[270,250],[430,220],[626,91],[659,119],[700,88],[780,141],[900,102]],263,'#a9c1b3',7,0,'0a')
  ridge([[0,224],[156,183],[256,218],[295,204],[375,249],[522,268],[630,221],[754,148],[900,230]],264,'#81a799',5,6,'10')
  ridge([[0,172],[74,150],[165,203],[221,214],[302,260],[490,278],[652,233],[736,216],[850,156],[900,160]],267,'#568578',4,14,'22')
  c.fillStyle=gradient(horizon,390,'#dce4d8','00');c.fillRect(0,horizon,900,125)
  ridge([[0,193],[110,221],[163,244],[280,266],[354,280],[474,301],[665,282],[740,259],[874,207],[900,210]],276,'#32675c',2,22,'96')
  ridge([[0,242],[90,253],[193,285],[372,308],[570,315],[676,290],[851,247],[900,226]],289,'#164d44',1.8,47,'f0')
  for(let i=0;i<3400;i++){
    const x=rnd()*900,y=horizon+rnd()**1.35*116, edge=Math.abs(x-450)/450
    c.fillStyle=rnd()<.4?'#fffdf8':'#35675e'
    c.globalAlpha=(.02+rnd()*.23)*(1-(y-horizon)/120)*(.25+edge)
    if (y>=290 || edge<.4)c.fillRect(x,y,3+rnd()**3*55,rnd()*1.1+.15)
  }
  c.globalAlpha=1
  const image=c.getImageData(0,0,1800,780)
  for(let i=0;i<image.data.length;i+=4){
    if(image.data[i+3]){
      const v=(rnd()+rnd()-1)*32
      for(let j=0;j<3;j++)image.data[i+j]+=v
    }
  }
  c.putImageData(image,0,0)
}
