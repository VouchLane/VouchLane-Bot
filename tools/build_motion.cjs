// Original VouchLane illustrations. Run with Node and svgpath 2.6.0 from the repository root.
const fs = require('node:fs');
const {gzipSync} = require('node:zlib');
const svgpath = require('svgpath');
const val = k => ({a:0,k});
const round = n => Math.round(n*100)/100;
function contours(d) {
  const out = [];
  let path;
  svgpath(d).abs().unshort().unarc().iterate(([op,...args],index,x,y)=>{
    if (op==='Z') { path.c=true; return; }
    if (op==='M') {
      path={i:[],o:[],v:[],c:false};
      out.push({ty:'sh',ks:val(path)});
    }
    let [u,v] = args.slice(-2);
    if (op==='H') [u,v]=[args[0],y];
    if (op==='V') [u,v]=[x,args[0]];
    let a=[0,0], b=[0,0];
    if (op==='C') {
      a=[args[0]-x,args[1]-y];
      b=[args[2]-u,args[3]-v];
    } else if (op==='Q') {
      a=[(args[0]-x)*2/3,(args[1]-y)*2/3];
      b=[(args[0]-u)*2/3,(args[1]-v)*2/3];
    } else if (!'MLHV'.includes(op)) throw Error(op);
    if (op!=='M') path.o[path.o.length-1]=a.map(round);
    path.v.push([round(u),round(v)]);
    path.i.push(b.map(round));
    path.o.push([0,0]);
  });
  return out;
}
// Coordinates in a 100-unit artboard. All paths and motion are native vector data.
const end = 150;
const rgb = h => h.match(/../g).map(c=>+(parseInt(c,16)/255).toFixed(4));
const grad = (colors, x=20,y=10,u=80,v=90) => ({colors:colors.split(' '),start:[x,y],end:[u,v]});
const white='FFFFFF', ice='E3FCFF', ink='122447';
const ocean=grad('B5FEFF 47D3FF 277BED 3848B9');
const iris=grad('DBC9FF A893FF 7262EE 4C36AC');
const sea=grad('BBFFF1 49EECB 0FB799 06737A');
const pearl=grad('FFFFFF E0F4FF B4D1FA 7086BF');
const amber=grad('FFF2AA FFCA56 FA8936 C14C25');
const rose=grad('FFB2BB FF6579 EA3766 A72358');
const violet=grad('FFBFFC CA79FD 8443E0 5128A6');
const night=grad('5572AF 263B71 142450');
const gem=grad('A7FFF6 32DBF4 468AFF 7644E7');
const lime=grad('E8FFD3 92F4A2 18CA9F 04876B');
const sky=grad('FFFFFF BFE4FE 62ACF7');
const coral=grad('FFEEA6 FFAF5B FA5850 CD2860');
const circle=(x,y,r)=>ellipse(x,y,r,r);
const ellipse=(x,y,w,h)=>`M${x-w} ${y}a${w} ${h} 0 1 0 ${w*2} 0a${w} ${h} 0 1 0 -${w*2} 0Z`;
const rect=(x,y,w,h,r)=>`M${x+r} ${y}h${w-2*r}q${r} 0 ${r} ${r}v${h-2*r}q0 ${r} -${r} ${r}h-${w-2*r}q-${r} 0 -${r} -${r}v-${h-2*r}q0 -${r} ${r} -${r}Z`;
function paint(d,c,width=0,opacity=100){
  let p={ty:width?'st':'fl',o:val(opacity),r:1};
  if(width)Object.assign(p,{w:val(width),lj:2,lc:2});
  if(typeof c==='string')p.c=val([...rgb(c),1]);
  else Object.assign(p,{ty:width?'gs':'gf',t:1,s:val(c.start),e:val(c.end),
    g:{p:c.colors.length,k:val(c.colors.flatMap((h,i)=>[i/(c.colors.length-1),...rgb(h)]))}});
  return {ty:'gr',it:[...contours(d),p,{ty:'tr',a:val([0,0]),p:val([0,0]),s:val([100,100]),r:val(0),o:val(100)}]};
}
const fill=(d,c,o)=>paint(d,c,0,o);
const stroke=(d,c,w,o)=>paint(d,c,w,o);
const dot=(x,y,r,c,o)=>fill(circle(x,y,r),c,o);
const box=(x,y,w,h,r,c,o)=>fill(rect(x,y,w,h,r),c,o);
const rim=(d,c,edge=ice,w=1.6)=>[fill(d,c),stroke(d,edge,w,74)];

function prop(v,fn){
  if(!Array.isArray(v[0])) return val(fn(...v));
  return {a:1,k:v.map(([t,...args],i)=>{
    const s=[fn(...args)].flat();
    if(i===v.length-1) return {t,s};
    return {t,s,e:[fn(...v[i+1].slice(1))].flat(),i:{x:[.66],y:[1]},o:{x:[.34],y:[0]}};
  })};
}
let layers=[];
function part(shapes,{at=[50,50],move=[0,0],size=[100],turn=[0],alpha=[100]}={}){
  // Keep a transparent margin for Telegram's rasterizer, including rotated layers.
  const [x,y]=at, unit=4.88;
  const pos=n=>round(256+(n-50)*unit);
  const ks={a:val([x,y,0]),p:prop(move,(u,v)=>[pos(x+u),pos(y+v),0]),
    s:prop(size,(u,v=u)=>[round(u*unit),round(v*unit),100]),
    r:val(0),o:prop(alpha,t=>t)};
  layers.unshift({ind:layers.length+1,ty:4,ip:0,op:end,st:0,sr:1,ks,shapes:[{ty:'gr',it:[
    ...shapes.flat().reverse(),{ty:'tr',a:val(at),p:val(at),r:prop(turn,t=>t),s:val([100,100]),o:val(100)}
  ]}]});
}
const pulse=(t=0,peak=109)=>[[t,100],[t+19,peak],[t+32,98],[t+46,100],[end,100]];
const lift=(t=0,h=5)=>[[t,0,0],[t+26,0,-h],[t+59,0,1],[t+79,0,0],[end,0,0]];
const wave=(a=10)=>[[0,0],[19,-a],[41,a*.65],[61,-a*.28],[83,0],[end,0]];
const starPath='M0 -10 C1.4 -3 3 -1.4 9 0 C3 1.4 1.4 3 0 10 C-1.4 3 -3 1.4 -9 0 C-3 -1.4 -1.4 -3 0 -10Z';
function glint(x,y,t=10,r=100,c=white){
  const d=svgpath(starPath).translate(x,y).toString();
  part([stroke(d,'5896F9',1,35),fill(d,c)],{at:[x,y],
    size:[[0,0],[t,0],[t+13,r],[t+33,0],[end,0]],turn:[[0,0],[t+33,90],[end,90]]});
}
function halo(x,y,r,t,c){
  part([stroke(circle(x,y,r),c,3)],{at:[x,y],size:[[0,60],[t,60],[t+37,117],[end,117]],
    alpha:[[0,0],[t,0],[t+8,85],[t+37,0],[end,0]]});
}
function coin(x,y,r,c=amber){
  return [dot(x,y,r,'A35928'),dot(x,y-1,r,c),stroke(circle(x,y-1,r*.83),'FFF4AB',r*.105),
    fill(`M${x} ${y-r*.62} l${r*.37} ${r*.57} l-${r*.37} ${r*.57} l-${r*.37} -${r*.57}Z`,'B65B18'),
    fill(`M${x} ${y-r*.62} l${r*.37} ${r*.57} h-${r*.74}Z`,'FFF3B0')];
}
function checkMark(x=0,y=0,c=white,w=9){
  // Trace the short downstroke first. Hold the completed check for most of the loop.
  const move=d=>svgpath(d).translate(x,y).toString();
  const line=move('M28 51 L43 66 L73 34');
  const check=stroke(line,c,w);
  check.it.splice(2,0,{ty:'tm',s:val(0),e:prop([[0,100],[14,100],[27,0],[32,0],[65,100],[end,100]],n=>n),o:val(0),m:1});
  part([check],{size:pulse(46,106)});
}
function illustrate(key){
switch(key){
case 'diamond': {
  const d='M6 38L24 14H76L94 38L50 91Z';
  part([rim(d,gem),fill('M6 38L24 14L35 38Z','73D7FF'),fill('M24 14L50 14L35 38Z','CCFFFB'),
    fill('M35 38L50 14L65 38Z','73F5FF'),fill('M50 14L76 14L65 38Z','35C7F4'),
    fill('M65 38L76 14L94 38Z','899DFF'),fill('M6 38H35L50 91Z',grad('36E2FF 2071F1',20,38,40,80)),
    fill('M65 38H94L50 91Z','5146D7'),fill('M35 38H65L50 91Z',grad('ACFFFF 5CC1FF 8063FF',50,38,50,90)),
    stroke('M6 38H94 M24 14L35 38L50 14L65 38L76 14 M35 38L50 91L65 38',ice,1.6,80)]);
  for(const [i,f] of ['M6 38L24 14L35 38Z','M35 38L50 14L65 38Z','M35 38H65L50 91Z','M65 38H94L50 91Z'].entries()){
    part([fill(f,white)],{alpha:[[0,0],[9+i*11,0],[24+i*11,75],[42+i*11,0],[end,0]]});
  }
  glint(26,18,6,145);glint(77,39,54,104);break;
}
case 'shop':{
  part([stroke('M30 40V29A20 20 0 0 1 70 29V40','086B80',9),
        stroke('M30 38V29A20 20 0 0 1 70 29V38',ice,5.5)],
       {at:[50,35],size:[[0,100],[24,100,69],[48,100,111],[73,100],[end,100]]});
  part([rim('M17 34Q17 29 23 29H77Q83 29 83 34L89 80Q90 91 78 91H22Q10 91 11 80Z',sea),
    fill('M17 34L21 75Q21 84 34 84H83L89 80Q90 91 78 91H22Q10 91 11 80Z','035264',33),
    fill('M15 48L17 32H80Q54 37 15 60Z',white,18),dot(30,37,3,'087F83'),dot(70,37,3,'087F83')]);
  part([fill('M30 47H42L51 65L60 47H72L55 78H46Z',white),fill('M51 65L55 78L46 78Z','B5FFE5')],
    {at:[50,61],size:pulse(27,114),move:lift(22,3)});
  glint(76,29,67,90);break;
}
case 'wallet':{
  part([rim('M8 39Q8 30 18 27L67 12Q78 9 79 20L83 49H8Z',night,'739CDF')]);
  part([rim('M15 31L68 19Q73 18 75 23L81 48L20 57Z',lime,'B5FFE5'),
        stroke('M25 35L68 25','158D7C',3),dot(50,37,8,'128667')],
    {move:[[0,0,0],[12,0,0],[39,3,-10],[55,3,-10],[81,0,0],[end,0,0]]});
  part([rim(rect(8,34,80,54,11),iris),fill('M10 43Q11 36 20 36H79L10 68Z',white,16),
    fill('M9 68Q10 82 23 82H87Q85 88 77 88H19Q8 88 9 68Z','36268C',61),
    stroke('M20 43H45',ice,3.2,90)]);
  part([rim(rect(55,49,39,24,10),night,'A9DFFF'),dot(67,61,5,'66FADC'),dot(66,60,2,white)],
    {move:[[0,0,0],[17,4,0],[59,4,0],[78,-2,0],[92,0,0],[end,0,0]]});
  glint(67,61,75,85);break;
}
case 'success':case 'check':{
  const ok=key==='success';
  halo(50,50,39,47,ok?'59F1CA':'9BD9FF');
  const d=ok?circle(50,50,40):'M50 7Q69 18 87 20V45Q86 78 50 94Q14 78 13 45V20Q31 18 50 7Z';
  part([rim(d,ok?sea:ocean),fill(ok?'M13 44Q25 6 59 13Q76 17 82 29Q41 24 13 60Z':'M17 24L49 12V85Q18 72 17 43Z',white,15),
    stroke(ok?'M20 36Q28 16 50 15':'M21 27L49 17',white,2.4,56)],{size:pulse(48,104)});
  checkMark(0,ok?0:-2);break;
}
case 'warning':{
  const triangle='M40 16Q50 0 60 16L93 75Q99 89 83 89H17Q1 89 7 75Z';
  part([rim(triangle,amber,'FFE9AA',2),fill('M9 74Q10 82 18 82H82Q90 82 91 74Q97 87 82 88H17Q3 87 9 74Z','C74922',57),
    stroke('M19 64L45 19','FFF4C3',3,83)],{at:[50,84],size:pulse(12,102)});
  part([box(44,31,12,32,6,ink),dot(50,73,6,ink)],
    {at:[50,60],move:[[0,0,0],[18,0,0],[29,0,-6],[41,0,1],[50,0,0],[end,0,0]],turn:wave(8)});break;
}
case 'money':{
  part([rim('M12 36L75 13L88 52L25 75Z','0A7864','9DFFD9')],{at:[24,60],turn:wave(6)});
  part([rim(rect(5,29,90,55,8),lime),stroke('M15 46Q21 46 21 39H34 M66 39H79Q79 46 86 46 M15 67Q21 67 21 74H34 M66 74H79Q79 67 86 67','04735B',3.5,84)]);
  part(coin(50,57,22,grad('FFF8C8 FFD45C EF832F',35,36,63,77)),
    {at:[50,57],size:[[0,100],[20,100],[36,15,101],[52,100],[68,15,101],[84,100],[end,100]]});
  glint(64,43,75,100);break;
}
case 'gift':{
  part([rim(rect(14,43,72,48,8),violet),box(43,44,14,47,1,'B7FAFF'),box(15,46,70,8,2,'5222AD',43)]);
  for(const [x,t] of [[25,19],[50,27],[74,34]])glint(x,39,t,82,'FFF1A2');
  part([stroke('M50 34C8 33 19 1 39 18L50 34C93 33 81 1 61 18L50 34',gem,8),
        rim(rect(8,30,84,19,5),grad('F3C5FF B785FF 9052E7',15,30,38,52)),
        box(43,30,14,19,1,'BAFAFF'),dot(50,30,8,'52E3F3')],
    {at:[50,40],turn:[[0,0],[12,0],[29,-6],[51,-5],[71,1],[82,0],[end,0]],
     move:[[0,0,0],[12,0,1],[29,-2,-6],[51,-1,-6],[71,0,1],[82,0,0],[end,0,0]]});break;
}
case 'orders':{
  const lid='M9 31L50 10L91 31L50 53Z';
  part([rim('M9 31L50 50L91 31V72L50 94L9 72Z',amber,'FFE4A5'),
    fill('M50 51L90 31V72L50 93Z','C55428',68),stroke('M19 62L32 69',white,4)]);
  part([rim(lid,grad('FFF6C8 FFCE74',40,10,50,53)),fill('M27 22L40 15L81 36V56L69 62V43Z',pearl)],
    {move:lift(6,6)});
  glint(66,25,42,128);break;
}
case 'refer':{
  part([rim(rect(6,25,82,59,10),iris),stroke('M10 75L45 48L79 76','4938B4',3,65)]);
  part([rim('M8 29Q10 23 17 23H77Q85 23 87 29L54 56Q47 62 40 56Z',grad('EADFFF 9681FF',50,22,50,58))],
    {at:[47,24],size:[[0,100],[28,100,42],[62,100],[end,100]]});
  part([rim(circle(73,68,21),sea),stroke('M62 68H84M73 57V79',white,6)],
    {at:[73,68],size:pulse(29,116),turn:wave(-16)});break;
}
case 'support':{
  part([rim('M37 51Q44 34 68 34Q94 34 94 59Q94 72 84 79L88 92L69 85Q38 86 37 51Z',violet)],{move:lift(44,5)});
  part([rim('M6 40Q6 10 42 10Q77 10 77 40Q77 69 39 69L13 81L18 63Q6 56 6 40Z',ocean)]);
  for(const [i,x] of [23,41,59].entries())part([dot(x,42,6,white)],{move:lift(i*14,10)});
  break;
}
case 'back':case 'prev':case 'next':{
  const s=key==='next'?1:-1;
  const d=key==='back'?'M7 39L44 8V26Q90 26 92 85Q71 53 44 54V72Z':'M14 37H52V13Q52 8 57 13L93 48Q95 50 93 52L57 87Q52 92 52 87V63H14Q9 63 9 58V42Q9 37 14 37Z';
  part([rim(key==='prev'?svgpath(d).matrix([-1,0,0,1,100,0]).toString():d,key==='back'?iris:ocean)],
    {size:[[0,100],[23,84,100],[44,100],[78,90,100],[end,100]],move:[[0,0,0],[23,-s*4,0],[44,s*3,0],[78,0,0],[end,0,0]]});
  break;
}
case 'home':{
  part([rim('M18 40L50 13L82 40V82Q82 90 74 90H26Q18 90 18 82Z',pearl),box(38,52,24,38,4,ink)]);
  part([box(38,52,24,38,3,ocean),dot(55,72,2.7,ice)],{at:[38,71],size:[[0,100],[18,100],[53,28,100],[74,28,100],[110,100],[end,100]]});
  part([rim('M7 43L44 10Q50 4 56 10L93 43Q98 49 88 55L50 23L12 55Q2 49 7 43Z',grad('91FAFF 2AAAFB 4759E7',10,10,78,50))],{move:lift(0,4)});break;
}
case 'loading':case 'refresh':{
  const loading=key==='loading';
  for(const i of [0,180]){
    const d=loading?'M14 50A36 36 0 0 1 76 25':'M14 53A36 36 0 0 1 73 22';
    const shapes=[stroke(d,i?sea:ocean,11)];
    if(!loading)shapes.push(fill('M53 30L80 12L82 37Z',i?'36E4C1':'41BDFF'));
    part(shapes,{turn:[[0,i],[loading?75:85,i+180],[loading?end:120,i+360],...(loading?[]:[[end,i+360]])]});
  }
  part([dot(50,50,loading?12:7,loading?iris:pearl)],{size:pulse(52,128)});break;
}
case 'cancel':{
  part([rim(circle(50,50,41),rose),stroke('M16 43Q21 20 43 16',white,3,63)]);
  part([stroke('M34 34L66 66M34 66L66 34',white,10)],{turn:wave(23),size:pulse(25,110)});break;
}
case 'search':{
  part([stroke('M62 62L84 84',iris,17),stroke('M65 61L86 82','D6CBFF',3),
    dot(41,41,30,ocean),stroke(circle(41,41,30),ink,11,64),stroke(circle(41,41,30),pearl,8),
    stroke('M24 41Q26 26 40 24',white,5)],{move:[[0,0,0],[24,-5,6],[54,5,3],[83,4,-4],[116,0,0],[end,0,0]]});
  glint(65,25,73,120);break;
}
case 'grid':case 'category':{
  for(const [i,c] of [sea,ocean,iris,gem].entries()){
    const x=28+44*(i%2), y=28+44*(i>>1);
    const special=key==='category'&&i===1;
    part([rim(special?circle(x,y,19):rect(x-18,y-18,36,36,9),special?amber:c)],
      {at:[x,y],size:pulse(i*15,112),turn:special?[0]:[[i*15,0],[i*15+20,15],[i*15+49,0],[end,0]]});
  }
  break;
}
case 'list':{
  for(const [i,c] of [sea,ocean,iris].entries()){
    const y=21+29*i,t=16*i;
    part([dot(18,y,10,c),box(35,y-8,56,16,7,pearl)],{at:[18,y],size:[[t,100],[t+21,62,100],[t+47,100],[end,100]]});
  }
  break;
}
case 'pay':{
  part([rim(rect(6,17,88,66,12),grad('B4F5FF 6099FF 6754E5 34276D')),
    fill('M8 58V29Q8 19 18 19H76Z',white,16),box(17,31,23,17,4,amber),
    stroke('M17 40H40M28 32V48','AE5825',1.8,65),stroke('M19 66H44',white,5)]);
  for(const [i,x] of [65,77].entries())part([dot(x,64,10,i?'FFE1A4':'FF778F',93)],
    {move:[[0,0,0],[13,0,0],[48,i?-12:12,0],[88,0,0],[end,0,0]]});
  glint(26,34,41,123);break;
}
case 'admin':{
  part([rim('M50 7Q68 19 87 19V45Q86 78 50 94Q14 78 13 45V19Q32 19 50 7Z',night,'C4C6FF',3),
    fill('M50 11V90Q16 75 16 44V22Z','A599FB',24)]);
  part([rim('M25 36L41 45L50 28L59 45L75 36L68 64H32Z',amber,'FFF2B4'),stroke('M34 64H66','FFF3C9',3)],{move:lift(8,8)});
  glint(50,26,22,105);break;
}
case 'share':{
  part([rim('M9 42L87 10Q94 7 92 16L78 86Q77 92 70 88L45 69L32 82L29 54L9 48Q3 45 9 42Z',ocean),
    fill('M29 54L76 24L40 61L32 82Z',ice),fill('M32 82L40 61L49 68Z','6196DC')],
    {move:[[0,0,0],[23,-4,5],[56,4,-5],[112,0,0],[end,0,0]]});break;
}
case 'copy':{
  part([rim(rect(10,10,60,66,9),iris)]);
  part([rim(rect(31,28,58,62,9),pearl),stroke('M44 47H75M44 61H65','4558C0',6)],
    {move:[[0,0,0],[30,-18,-15],[62,2,2],[76,0,0],[end,0,0]]});break;
}
case 'bell':case 'stop':{
  const mute=key==='stop';
  part([dot(50,82,11,mute?'768EC6':'F98A35')],{at:[50,44],turn:wave(mute?4:-21)});
  part([dot(50,16,9,mute?'AAC3F4':'FFAD41'),
    rim('M14 69Q23 60 23 44Q23 18 50 15Q77 18 77 44Q77 60 86 69Q92 79 82 79H18Q8 79 14 69Z',mute?pearl:amber),
    stroke('M34 45Q34 31 46 27',white,4,77),stroke('M18 73H82',mute?'526997':'BA4B18',4,65)],
    {at:[50,23],turn:mute?[0]:wave(12)});
  if(mute)part([stroke('M15 16L85 86',ink,13),stroke('M15 16L85 86',rose,9)],{size:pulse(8,108)});
  break;
}
case 'tag':{
  part([rim('M9 47L46 10H80Q90 10 90 20V54L53 91Q48 97 42 91L9 58Q4 52 9 47Z',sea),
    dot(73,27,8,ink),stroke(circle(73,27,9),ice,2),
    stroke('M28 51L49 72M42 43L57 58',white,6)],{at:[73,27],turn:wave(9)});
  glint(70,28,42,93);break;
}
case 'upi':{
  for(const [i,c] of [amber,sea].entries()){
    const x=39-23*i;
    part([rim('M'+x+' 92L'+(x+23)+' 8L'+(x+45)+' 50Z',c)],{move:[[0,0,0],[12+i*16,-6,0],[38+i*16,8,0],[72+i*16,0,0],[end,0,0]]});
  }
  break;
}
case 'crypto':{
  part([rim('M50 7L83 54L50 70L17 54Z',iris),fill('M17 54L50 7V39Z','ACECFF'),
    fill('M17 54L50 39V70Z','5482EC'),fill('M50 39L83 54L50 70Z','3F3699')],{move:lift(0,4)});
  part([rim('M17 61L50 77L83 61L50 93Z',iris),fill('M17 61L50 77V93Z','77BDFF')],{move:lift(0,-4)});
  glint(57,20,56,108);break;
}
case 'party':{
  part([rim('M7 88L26 34L66 74L12 93Q5 95 7 88Z',amber),
    fill('M14 68L18 56L44 82L32 86Z',rose),
    fill('M26 34C39 21 80 61 66 74C52 87 13 47 26 34Z',night)],{at:[10,90],turn:wave(5)});
  for(const [i,[x,y,c]] of [[22,21,'FF9A69'],[46,20,'52F7D1'],[69,31,'FF7BC4'],[86,53,'69DAFF'],[81,75,'A892FF']].entries()){
    const t=8*i;
    part([stroke('M'+x+' '+y+'l5 5',c,7)],{at:[x,y],turn:[[t,0],[t+65,360],[end,360]],
      move:[[t,0,0],[t+12,0,6],[t+38,2,-6],[t+65,0,0],[end,0,0]]});
  }
  glint(86,13,16,116,'FFDD78');glint(52,42,48,85);break;
}
case 'fire':{
  part([rim('M42 6C44 28 17 33 16 59C13 103 85 107 85 58Q85 39 70 27Q71 40 64 45Q65 20 42 6Z',grad('FFEE83 FFA343 FF5436 D42C4F',30,6,55,91),'FFCAA3')],
    {at:[50,82],turn:[[0,0],[23,7],[48,-4],[75,5],[99,-3],[123,3],[end,0]]});
  part([fill('M49 42C46 57 31 61 33 76C36 99 69 96 68 73Q68 62 60 58Q61 66 55 68Q57 49 49 42Z',grad('FFF8B1 FFC13D FFF6C5',50,40,50,92))],
    {at:[50,88],size:[[0,100],[19,92,67],[34,104,118],[59,100,85],[85,85,112],[116,103,66],[end,100]]});break;
}
case 'bolt':{
  const bolt='M54 7H82L60 40H85L29 94L41 58H15Z';
  part([rim(bolt,amber,'FFF9BC',2),fill('M54 7H82L15 58Z','FFF3A5',65)],{move:lift(11,3)});
  part([fill(bolt,white)],{alpha:[[0,0],[19,0],[26,78],[36,0],[45,65],[58,0],[end,0]]});
  glint(79,16,55,113);break;
}
case 'rocket':{
  part([fill('M11 89Q12 67 31 62L39 70Q33 87 11 89Z',coral),fill('M17 83L30 66L34 71Z','FFF9B5')],
    {at:[34,66],size:[[0,100],[12,75],[26,132],[42,98],[60,121],[84,74],[110,100],[end,100]]});
  part([rim('M18 37L48 33L67 51L63 82L45 91L45 67L33 55H9Z',iris),
    rim('M23 52Q47 8 91 9Q91 52 48 77Z',pearl),
    fill('M62 14Q74 9 91 9Q91 26 86 38Z',rose),dot(60,40,13,ink),dot(60,40,9,ocean),dot(57,37,3,white)],
    {move:[[0,0,0],[15,-2,2],[43,5,-5],[83,0,0],[end,0,0]]});break;
}
case 'lock':{
  part([stroke('M29 47V31A21 21 0 0 1 71 31V47',pearl,10)],{move:[[0,0,0],[24,0,0],[42,0,7],[78,0,7],[98,0,0],[end,0,0]]});
  part([rim(rect(15,38,70,53,10),amber,'FFF4D1'),dot(50,59,9,ink),box(46,58,8,19,3,ink)],{at:[50,65],size:pulse(35,105)});
  glint(24,42,48,118);break;
}
case 'star':{
  const d='M50 6L64 34L94 39L72 60L77 91L50 77L23 91L28 60L6 39L36 34Z';
  part([rim(d,amber,'FFF1C1',2),fill('M6 39L36 34L50 6V51L23 91L28 60Z',white,30),
    fill('M50 51L94 39L72 60L77 91Z','FFA640',68),
    fill('M50 77L23 91L50 51L77 91Z','CE441F',42)],{turn:wave(9),size:pulse(14,103)});
  glint(64,31,45,155);break;
}
case 'siren':{
  part([rim('M19 76V54Q19 22 50 22Q81 22 81 54V76Z',rose),stroke('M31 57Q31 38 46 35',white,6,84),
    rim(rect(10,73,80,16,7),night)]);
  part([stroke('M50 6V12M12 19L18 25M88 19L82 25','FF9A70',7),box(51,32,15,37,7,'FFDED3',65)],
    {alpha:[[0,100],[23,5],[45,100],[74,5],[98,100],[129,5],[end,100]]});break;
}
case 'group':{
  for(const [i,[x,c]] of [[23,iris],[77,sea],[50,ocean]].entries()){
    const mid=i===2,y=mid?39:34,r=mid?18:14;
    part([rim(circle(x,y,r),c),rim(mid?'M23 88Q23 61 50 61Q77 61 77 88Z':rect(x-18,52,36,27,12),c)],
      {move:lift(i*14,mid?10:6)});
  }
  break;
}
case 'globe':{
  part([rim(circle(50,50,42),ocean),
    fill('M11 44Q18 16 44 11L47 23L36 31L29 31L31 41L42 46L50 56L39 73L35 85L27 75L26 59Z',lime),
    fill('M60 13L75 21L84 34L72 33L64 43L81 40L89 52L78 59L67 78L59 75L60 62L53 55L54 37L63 28Z',lime),
    stroke('M15 43Q20 22 41 15',white,3,65)],{turn:wave(17)});
  glint(78,29,48,130);break;
}
case 'website':case 'api':{
  const api=key==='api';
  part([rim(rect(6,13,88,73,11),api?night:iris),box(9,16,82,16,6,api?'6585BC':'C6C3FF'),
        dot(18,24,3.4,white),dot(29,24,3.4,white),dot(40,24,3.4,white)]);
  if(api){
    for(const s of [-1,1])part([stroke(s===-1?'M33 47L20 59L33 71':'M67 47L80 59L67 71','6BFFE5',6)],
      {move:[[0,0,0],[28,-s*8,0],[67,0,0],[end,0,0]]});
    part([stroke('M55 43L45 75',white,6)],{alpha:[[0,100],[22,100],[30,0],[41,0],[54,100],[end,100]]});
  }else{
    part([box(16,42,24,31,4,'CABDFF'),stroke('M51 46H80M51 58H70',ice,4)]);
    halo(57,55,18,27,'C2F9FF');
    part([rim('M53 50L91 65L78 71L90 84L82 92L69 79L63 91Z',pearl,ink,3)],
      {at:[53,50],move:lift(0,7),size:[[0,100],[29,85],[51,100],[end,100]]});
  }
  break;
}
case 'language':{
  part([rim(rect(7,9,58,61,11),ocean),stroke('M18 56L32 23L46 56M23 46H40',white,6)],{move:lift(1,5)});
  part([rim(rect(43,39,51,52,10),violet),stroke('M54 55H83M69 48V54M76 56Q73 71 56 79M59 62Q65 74 82 79',white,4.5)],
    {move:lift(32,7)});break;
}
case 'product':{
  const d='M6 29Q6 19 16 19H84Q94 19 94 29V40C81 40 81 60 94 60V71Q94 81 84 81H16Q6 81 6 71V60C19 60 19 40 6 40Z';
  part([rim(d,grad('B3FFFF 55ADF8 7163F1 6039AD')),stroke('M67 22V30M67 39V46M67 55V62M67 71V78',ice,3,82)]);
  part([fill('M21 35H32L40 52L48 35H59L44 65H36Z',white)],{at:[40,50],size:pulse(10,120)});
  glint(55,36,46,120);break;
}
case 'binance':{
  const square=(x,y)=>fill('M'+x+' '+(y-7)+'l7 7l-7 7l-7 -7Z','FFCC35');
  part([rim(circle(50,50,42),amber,'FFF4B6'),dot(50,50,37,'191D2B'),square(23,50),square(50,50),square(77,50),
    stroke('M36 37L50 23L64 37M36 63L50 77L64 63','FFCC35',10)],
    {size:[[0,100],[37,81,100],[68,100],[end,100]]});
  glint(76,18,50,124);break;
}
case 'gemini':{
  const d='M50 5Q55 45 95 50Q55 55 50 95Q45 55 5 50Q45 45 50 5Z';
  part([rim(d,grad('EF898E 6DA8FF 3B7CF5 8664F0',36,9,63,86)),fill('M50 5Q55 45 95 50H50Z',white,20)],
    {size:[[0,100],[32,72],[67,100],[end,100]],turn:wave(24)});
  glint(78,23,24,111,'99EFFF');break;
}
case 'cryptobot':{
  for(const s of [-1,1]){
    const side=d=>s===1?d:svgpath(d).matrix([-1,0,0,1,100,0]).toString();
    part([rim(side('M50 43L94 14L82 69L61 88L50 66Z'),ocean),
      fill(side('M50 43L94 14L68 52Z'),'93F4FF'),fill(side('M50 43L68 52L61 88L50 66Z'),'475EE2'),
      fill(side('M68 52L94 14L82 69Z'),'56BFFF')],
      {size:[[0,100],[21,51,100],[40,100],[57,62,100],[78,100],[end,100]]});
  }
  break;
}
case 'clock':{
  part([rim(circle(50,50,43),ocean),dot(50,50,35,pearl),stroke('M50 50L34 43',ink,7)]);
  part([stroke('M50 50V23','4743A3',6)],{turn:[[0,0],[88,360],[end,360]]});
  part([dot(50,50,6,iris)],{size:pulse(80,130)});break;
}
case 'chart':{
  for(const [i,c] of [iris,ocean,sea].entries()){
    const h=38+i*19,t=i*13;
    part([rim(rect(9+i*29,89-h,23,h,6),c)],{at:[50,89],size:[[t,100],[t+21,100,43],[t+56,100,105],[t+74,100],[end,100]]});
  }
  break;
}
default:throw Error(key);
}
}
const files={};
for(const key of require('../banners/navigation.json').concat(['binance','gemini','cryptobot','clock','chart','refresh'])){
  layers=[];
  illustrate(key);
  const data={tgs:1,v:'5.5.2',fr:60,ip:0,op:end,w:512,h:512,ddd:0,assets:[],layers};
  files[key]=gzipSync(JSON.stringify(data),{level:9}).toString('base64');
}
fs.writeFileSync('banners/motion.json',JSON.stringify(files,null,2)+'\n');
