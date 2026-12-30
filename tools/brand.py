"""Render original vector artwork using Chromium and the storefront's bundled font."""
from base64 import b64encode
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'web/assets'
titles = {'home':'Premium Access. Delivered Instantly.', 'shop':'Digital collection',
          'wallet':'Your wallet', 'orders':'Order history', 'refer':'Referral rewards',
          'admin':'Store management'}

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'))
    page = browser.new_page(viewport={'width':1200,'height':360})
    def render(markup):
        for asset, mime in [('mark.svg','image/svg+xml'), ('jakarta.woff2','font/woff2')]:
            uri = f'data:{mime};base64,' + b64encode((ASSETS/asset).read_bytes()).decode()
            markup = markup.replace('assets/' + asset, uri)
        page.set_content(markup)
    render("""<style>
    @font-face{font-family:Jakarta;src:url(assets/jakarta.woff2);font-weight:200 800}
    *{box-sizing:border-box}body{margin:0;background:#100f0e}
    main{position:relative;width:1200px;height:360px;overflow:hidden;
      background:radial-gradient(ellipse 440px 320px at 81% 50%,#644322,#1b1814 60%,transparent),linear-gradient(118deg,#191815,#090908 60%)}
    .type{position:absolute;left:84px;top:84px;font:800 96px/1.25 Jakarta;letter-spacing:-5px;
      background:linear-gradient(105deg,#fff6d8,#ffc76c 36%,#fff3c7 67%,#cf8c38);background-clip:text;color:transparent}
    #label{position:absolute;top:224px;left:90px;color:#f2e0c4;font:500 31px/1.4 Jakarta;letter-spacing:.35px}
    img{position:absolute;left:831px;top:68px;width:224px;transform:rotate(-11deg);filter:drop-shadow(6px 15px 15px #000b)}
    </style><main><svg width="1200" height="360" fill="none" stroke="#f6c57a">
    <defs><linearGradient id="wave"><stop stop-color="#a36f2e" stop-opacity="0"/>
    <stop offset=".7" stop-color="#ffe6a0"/><stop offset="1" stop-color="#f99c3b"/></linearGradient></defs>"""
    + ''.join(f'<path stroke="url(#wave)" stroke-width="1.2" opacity="{.7-i*.016}" d="M320 {355+i*5} Q600 {340+i*5} 815 {175+i*6} T1280 {25+i*9}"/>' for i in range(34))
    + ''.join(f'<circle cx="944" cy="180" r="{r}" opacity=".23"/>' for r in [146,153,204,259])
    + """<path d="M90 65h78" stroke-width="3"/><path fill="#fff3c7" stroke="none" d="M766 66l4 12 12 4-12 4-4 12-4-12-12-4 12-4zm329 175 4 14 14 4-14 4-4 14-4-14-14-4 14-4z"/>
    </svg><img src="assets/mark.svg"><div class="type">VouchLane</div><div id="label"></div></main>""")
    for name,title in titles.items():
        page.locator('#label').evaluate('(el,t)=>el.textContent=t',title)
        page.evaluate('document.fonts.ready')
        page.screenshot(path=ROOT/'banners'/f'{name}.jpg',quality=94)
    page.set_viewport_size({'width':512,'height':512})
    render('<body style="margin:0"><img width="512" src="assets/mark.svg"></body>')
    page.screenshot(path=ROOT/'banners/avatar.png', omit_background=True)
    page.locator('img').evaluate('el=>el.width=64')
    page.locator('img').screenshot(path=ASSETS/'favicon.png',omit_background=True)
    browser.close()
for path in [*ROOT.glob("banners/*"), ASSETS/"favicon.png"]:
    path.chmod(0o644)
