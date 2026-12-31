// Offline build only. npm install --no-save simple-icons@13.21.0 si11@npm:simple-icons@11.15.0 @resvg/resvg-js@2.6.2
// Simple Icons artwork (CC0), see licenses/Simple-Icons.md.
const fs = require('node:fs');
const { Resvg } = require('@resvg/resvg-js');
const icons = [...Object.values(require('simple-icons')), ...Object.values(require('si11'))];
const source = fs.readFileSync('web/assets/brands.svg','utf8');
const slugs = [...new Set([...source.matchAll(/<symbol [^>]*id="([^"]+)"/g)].map(x=>x[1])
  .concat('edx jetbrains elevenlabs scribd primevideo unity microsoft microsoftoutlook windows protonvpn deezer xbox adobeacrobatreader'.split(' ')))].sort();
const cells = [], info = {};
for (const slug of slugs) {
  const icon = icons.find(i=>i.slug===slug);
  const shape = source.match(new RegExp('<symbol [^>]*id="'+slug+'"[^>]*>(.*?)</symbol>'))?.[1] || icon?.svg;
  if (!shape) continue;
  const i=cells.length;
  info[slug]=[i,icon?.hex || '10584F',icon?.title || slug];
  cells.push('<g transform="translate('+(i%8*144)+' '+(Math.floor(i/8)*144)+') scale(6)" fill="white">'+(icon?'<path d="'+icon.path+'"/>':shape)+'</g>');
}
const svg='<svg xmlns="http://www.w3.org/2000/svg" width="1152" height="'+Math.ceil(cells.length/8)*144+'">'+cells.join('')+'</svg>';
fs.writeFileSync('banners/marks.png', new Resvg(svg).render().asPng());
fs.writeFileSync('banners/marks.json', JSON.stringify(info,null,2)+'\n');
