// Run from repo root with @phosphor-icons/core@2.1.1, svgpath@2.6.0 and @resvg/resvg-js installed.
const fs = require('node:fs');
const {gzipSync} = require('node:zlib');
const {Resvg} = require('@resvg/resvg-js');
const svgpath = require('svgpath');
const keys = require('../banners/navigation.json');
const names = [
  'storefront','wallet','receipt','handshake','headset','arrow-left','house-line','seal-check',
  'warning','coins','hourglass','gift','x-circle','magnifying-glass','caret-right','caret-left',
  'squares-four','list-bullets','credit-card','check-circle','shield-check','stack','paper-plane-tilt','copy',
  'bell','tag','currency-inr','currency-btc','confetti','fire','lightning','rocket-launch',
  'diamond','lock-key','star','siren','bell-slash','users-three','globe','browser','code','translate','ticket',
];
if (names.length !== keys.length) throw Error('Update the navigation manifest');
const nav = Object.fromEntries(keys.map((k,i)=>[k,names[i]]));
function paths(name) {
  const file = require.resolve('@phosphor-icons/core/assets/duotone/'+name+'-duotone.svg');
  const svg = fs.readFileSync(file,'utf8');
  return Array.from(svg.matchAll(/<path d="([^"]+)"([^>]*)>/g),m=>({d:m[1],shade:m[2].includes('opacity')}));
}

// Transparent outside the pictogram. The graphite keyline keeps the pearl face readable in light mode.
const cells = names.map((name,i)=>{
  const shapes = paths(name);
  const shadow = shapes.map(p=>'<path d="'+p.d+'"/>').join('');
  const face = shapes.map(p=>'<path fill="'+(p.shade?'#8e969d':'url(#pearl)')+'" d="'+p.d+'"/>').join('');
  return '<g transform="translate('+(i%8*100+2)+' '+(Math.floor(i/8)*100+2)+') scale(.375)">'+
    '<g fill="#252b32" stroke="#252b32" stroke-width="14" stroke-linejoin="round">'+shadow+'</g>'+face+'</g>';
});
const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="'+Math.ceil(keys.length/8)*100+'">'+
  '<defs><linearGradient id="pearl" x2="0" y2="1"><stop stop-color="#fffdf7"/><stop offset="1" stop-color="#e2e6e9"/></linearGradient></defs>'+
  cells.join('')+'</svg>';
fs.writeFileSync('banners/navigation.png',new Resvg(svg).render().asPng());

// Convert SVG subpaths into Telegram-compatible Lottie cubic paths with relative tangents.
const val = k=>({a:0,k});
const round = n=>Math.round(n*100)/100;
function contours(d) {
  const out = [];
  let path;
  svgpath(d).abs().unshort().unarc().iterate(([op,...args],index,x,y)=>{
    if (op==='Z') return;
    if (op==='M') {
      path={i:[],o:[],v:[],c:true};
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
function animate(points) {
  return {a:1,k:points.map(([t,s],i)=>i===points.length-1 ? {t,s} :
    {t,s,e:points[i+1][1],i:{x:[.66],y:[1]},o:{x:[.34],y:[0]}})};
}
const scale = points=>animate(points.map(([t,s])=>[t,[s,s,100]]));
const spin = points=>animate(points.map(([t,r])=>[t,[r]]));
function shape(d,color,width=0) {
  const paint = {ty:width?'st':'fl',c:val([...color,1]),o:val(100),r:1};
  if (width) Object.assign(paint,{w:val(width),lj:2,lc:2});
  return {ty:'gr',it:[...contours(d),paint,{ty:'tr',a:val([0,0]),p:val([0,0]),s:val([100,100]),r:val(0),o:val(100)}]};
}
function layer(ind,shapes,p,s,r,anchor=[128,128,0]) {
  return {ind,ty:4,ip:0,op:120,st:0,sr:1,ks:{p,s,r,a:val(anchor),o:val(100)},shapes};
}
const motion = {...nav,shop:'shopping-bag',orders:'package',support:'chats-circle',refer:'users',
  money:'currency-circle-dollar',loading:'hourglass-medium',check:'check-fat',pay:'cardholder',
  star:'sparkle',home:'house',group:'users-four',search:'magnifying-glass-plus',product:'ticket',
  binance:'coins',gemini:'shooting-star',cryptobot:'paper-plane',clock:'clock',chart:'chart-bar',refresh:'arrows-clockwise'};
const glint = 'M0 -36 Q4 -4 32 0 Q4 4 0 36 Q-4 4 -32 0 Q-4 -4 0 -36Z';
const gold = [.97,.69,.26], light = [1,.91,.68], ink = [.34,.19,.08];
function sticker(key,name) {
  const parts = paths(name);
  const shapes = [...parts.slice().reverse().map(p=>shape(p.d,p.shade?light:gold)),...parts.map(p=>shape(p.d,ink,12))];
  const rotation = ['loading','refresh'].includes(key) ? [[0,0],[60,180],[120,360]] :
    ['bell','siren','stop','warning'].includes(key) ? [[0,0],[13,15],[28,-15],[40,9],[54,-6],[68,0],[120,0]] :
    [[0,0],[26,-8],[54,5],[82,0],[120,0]];
  const pos = animate([[0,[244,272,0]],[30,[244,236,0]],[64,[244,272,0]],[120,[244,272,0]]]);
  const size = scale([[0,151],[26,167],[54,148],[69,151],[120,151]]);
  const layers = [
    layer(1,[shape(glint,light),shape(glint,ink,4)],val([434,74,0]),
      scale([[0,0],[18,0],[38,139],[64,0],[120,0]]),spin([[0,0],[64,90],[120,90]]),[0,0,0]),
    layer(2,[shape(glint,gold),shape(glint,ink,4)],val([65,398,0]),
      scale([[0,0],[48,0],[68,95],[96,0],[120,0]]),spin([[0,0],[96,90],[120,90]]),[0,0,0]),
    layer(3,shapes,pos,size,spin(rotation))
  ];
  const data = {tgs:1,v:'5.5.2',fr:60,ip:0,op:120,w:512,h:512,ddd:0,assets:[],layers};
  return gzipSync(JSON.stringify(data),{level:9}).toString('base64');
}
const files = Object.fromEntries(Object.entries(motion).map(([k,name])=>[k,sticker(k,name)]));
fs.writeFileSync('banners/motion.json',JSON.stringify(files,null,2)+'\n');
