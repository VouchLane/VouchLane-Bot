// Run from repo root with @phosphor-icons/core@2.1.1 and @resvg/resvg-js installed.
const fs = require('node:fs');
const {Resvg} = require('@resvg/resvg-js');
const keys = require('../banners/navigation.json');
const names = [
  'storefront','wallet','receipt','handshake','headset','arrow-left','house-line','seal-check',
  'warning','coins','hourglass','gift','x-circle','magnifying-glass','caret-right','caret-left',
  'squares-four','list-bullets','credit-card','check-circle','shield-check','stack','paper-plane-tilt','copy',
  'bell','tag','currency-inr','currency-btc','confetti','fire','lightning','rocket-launch',
  'diamond','lock-key','star','siren','bell-slash','users-three','globe','browser','code','translate','ticket',
];
if (names.length !== keys.length) throw Error('Update the navigation manifest');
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
