"""Build the cherry-cozy static site (GitHub Pages) from the stories, YouTube links and coloring pages.

Usage: python build.py
Reads:  stories.md (copy of cherry-bedtime/stories.md), site.json (keys, YouTube links, picked pages),
        coloring/*.pdf + coloring/*.png (from cherry-coloring/publish.py),
        readalong/<key>.json (word timings from cherry-bedtime/readalong.py: the read-along on video stories)
Writes: index.html, coloring.html, stories/<key>.html
Locked stories (site.json "unlocked": false) show a locked card: no link, no page, coloring pages hidden.
The locks are for fun (the text is in stories.md in this repo). Plain Python, no dependencies. Night mode follows the device setting; the moon/sun button overrides it.
"""
import html, json, re
from pathlib import Path

ROOT = Path(__file__).parent
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))


def parse_stories():
    text = (ROOT / "stories.md").read_text(encoding="utf-8")
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    out = []
    for part in parts:
        head, _, body = part.partition("\n")
        m = re.match(r"(.*?)\s*\((\d+/\d+/\d+)\)\s*$", head.strip())
        title, date = (m.group(1), m.group(2)) if m else (head.strip(), "")
        paras = [p.strip() for p in body.strip().split("\n\n") if p.strip()]
        out.append({"title": title, "date": date, "paras": paras})
    return out


def youtube_id(url):
    m = re.search(r"(?:youtu\.be/|v=|/shorts/|/embed/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else ""


CHERRY_SVG = ('<svg class="mark" viewBox="0 0 64 64" aria-hidden="true"><path d="M33 6c-2 10-8 20-17 28M33 6c3 11 '
              '9 20 15 25" fill="none" stroke="#5b7a3a" stroke-width="3" stroke-linecap="round"/><path d="M33 6c6-3 '
              '14-2 18 3-6 2-12 1-18-3z" fill="#7da453"/><circle cx="17" cy="44" r="12" fill="#c8324b"/><circle '
              'cx="47" cy="41" r="12" fill="#c8324b"/><circle cx="13" cy="40" r="3" fill="#fff" opacity=".6"/><circle '
              'cx="43" cy="37" r="3" fill="#fff" opacity=".6"/></svg>')
FAVICON = CHERRY_SVG.replace(' class="mark"', " xmlns='http://www.w3.org/2000/svg'").replace('"', "'").replace("#", "%23")

NIGHT = ("--paper:#171428;--card:#211d36;--ink:#ece6f6;--soft:#a99fbf;--cherry:#f07a8e;--rose:#4a2f4b;"
         "--lav:#3a3260;--sun:#e9c46a;--line:#342e50;--sheet:#f3efe6;--sheet-dim:brightness(.82);"
         "--chip-pg:#4a4026;--shadow:rgba(0,0,0,.35);--on-ink:#171428;color-scheme:dark")

CSS = """
:root{--paper:#fff8f1;--card:#fffdfa;--ink:#3a2a36;--soft:#7a6672;--cherry:#c8324b;--rose:#f6d3d9;
--lav:#e6ddf5;--sun:#f4c95d;--line:#ecdcd3;--r:18px;--sheet:#fff;--sheet-dim:none;--chip-pg:#fbedc6;
--shadow:rgba(120,60,70,.10);--on-ink:#fff;color-scheme:light}
:root[data-theme=night]{{NIGHT}}
@media (prefers-color-scheme:dark){:root:not([data-theme=day]){{NIGHT}}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.6 ui-rounded,"SF Pro Rounded","Nunito",
"Segoe UI",system-ui,sans-serif;transition:background .3s,color .3s}
a{color:var(--cherry)}img{max-width:100%;display:block}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
header.top{padding:28px 0 8px}header.top .wrap{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;color:var(--ink);font-weight:800;
font-size:22px;letter-spacing:-.01em}.mark{width:34px;height:34px}
nav.links{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap;align-items:center}
nav.links a{text-decoration:none;color:var(--ink);padding:7px 14px;border-radius:999px;font-weight:700;font-size:15px}
nav.links a:hover,nav.links a[aria-current]{background:var(--rose)}
.theme{font:inherit;font-size:17px;line-height:1;border:1px solid var(--line);background:var(--card);
color:var(--ink);border-radius:999px;width:38px;height:36px;cursor:pointer}
.hero{padding:36px 0 18px}.hero h1{font-size:clamp(32px,5vw,50px);line-height:1.1;margin:0 0 10px;letter-spacing:-.02em}
.hero p{margin:0;color:var(--soft);max-width:560px;font-size:18px}
h2.sec{font-size:24px;margin:36px 0 14px}
.stories{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:18px;padding-bottom:20px}
.story{position:relative;background:var(--card);border:1px solid var(--line);border-radius:var(--r);overflow:hidden;
display:flex;flex-direction:column;transition:transform .15s,box-shadow .15s}
.story:hover{transform:translateY(-2px);box-shadow:0 8px 24px var(--shadow)}
.story .thumb{aspect-ratio:16/9;background:var(--sheet);border-bottom:1px solid var(--line);overflow:hidden}
.story .thumb img{width:100%;height:100%;object-fit:cover;object-position:center 30%;filter:var(--sheet-dim)}
.story .thumb.art img{filter:none;object-position:center}
.story .thumb.empty{display:grid;place-items:center;background:var(--lav)}.story .thumb.empty .mark{width:56px;height:56px;opacity:.8}
.video.art{background:var(--card)}.video.art img{width:100%;height:100%;object-fit:cover}
.story .body{padding:14px 16px 16px;display:flex;flex-direction:column;gap:8px;flex:1}
.num{font-size:13px;font-weight:800;color:var(--cherry);letter-spacing:.06em;text-transform:uppercase}
.story h3{margin:0;font-size:19px;line-height:1.25}.story h3 a{color:var(--ink);text-decoration:none}
.story h3 a::after{content:"";position:absolute;inset:0}
.story.locked:hover{transform:none;box-shadow:none}.story.locked .thumb{position:relative}
.story.locked .thumb img{filter:blur(9px) saturate(.55) brightness(.9);transform:scale(1.15)}
.story.locked h3{color:var(--soft)}
.lock{position:absolute;top:0;left:0;right:0;aspect-ratio:16/9;display:grid;place-items:center;font-size:40px;
text-shadow:0 2px 12px rgba(0,0,0,.4);pointer-events:none}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto;padding-top:4px}
.chip{font-size:13px;font-weight:700;padding:3px 10px;border-radius:999px;background:var(--lav);color:var(--ink)}
.chip.vid{background:var(--rose)}.chip.pages{background:var(--chip-pg)}
.btn{display:inline-flex;align-items:center;gap:6px;padding:10px 18px;border-radius:999px;font-weight:800;
font-size:15px;text-decoration:none;border:0;cursor:pointer;background:var(--cherry);color:var(--on-ink);font-family:inherit}
.btn.ghost{background:var(--card);color:var(--ink);border:1px solid var(--line)}
.btn:hover{filter:brightness(1.05)}
.cta{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}
/* story page */
.story-head{padding:28px 0 6px;text-align:center}.story-head h1{font-size:clamp(28px,4.4vw,42px);line-height:1.15;
margin:6px 0}.story-head .date{color:var(--soft);font-size:15px}
.video{max-width:820px;margin:22px auto;aspect-ratio:16/9;border-radius:var(--r);overflow:hidden;background:#000}
.video iframe{width:100%;height:100%;border:0}
.novideo{max-width:820px;margin:18px auto;text-align:center;color:var(--soft);font-size:15px}
.text{max-width:640px;margin:0 auto;font:19px/1.75 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif}
.text p{margin:0 0 1em}.text p.good{font-style:italic;color:var(--soft);margin:0 0 .3em}
.read-hint{max-width:640px;margin:-6px auto 16px;text-align:center;color:var(--soft);font-size:15px}
body.reading .read-hint{display:none}
.text .w{border-radius:6px;padding:0 .08em;margin:0 -.08em;transition:color .35s,background-color .35s,opacity .35s;cursor:pointer}
.text.lyrics{position:relative;height:var(--lyr-h,44vh);overflow-y:auto;scrollbar-width:none;padding:0 4px;
-webkit-mask-image:linear-gradient(transparent,#000 22%,#000 78%,transparent);mask-image:linear-gradient(transparent,#000 22%,#000 78%,transparent)}
.text.lyrics::-webkit-scrollbar{display:none}
.text.lyrics::before,.text.lyrics::after{content:"";display:block;height:calc(var(--lyr-h,44vh) / 2)}
.text.lyrics p{transition:opacity .6s}.text.lyrics p.past{opacity:.4}
.text.lyrics .w.past{color:var(--soft)}
.text.lyrics .w.on{color:var(--ink);background:var(--rose)}
.video{position:relative}
.video.loading::after{content:"";position:absolute;left:50%;top:50%;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;border:4px solid rgba(255,255,255,.3);border-top-color:#fff;animation:spin .8s linear infinite;pointer-events:none}
@keyframes spin{to{transform:rotate(360deg)}}
.text .w.pending{background:var(--rose);animation:pend 1s ease-in-out infinite}
@keyframes pend{50%{opacity:.45}}
@media (prefers-reduced-motion:reduce){.text .w,.text.lyrics p{transition:none}.text .w.pending{animation:none}.video.loading::after{animation-duration:2s}}
.pages{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px}
.page{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;position:relative}
.page button.open{all:unset;cursor:zoom-in;display:block}
.page img{aspect-ratio:17/22;object-fit:contain;width:100%;background:var(--sheet);filter:var(--sheet-dim)}
.page .bar{display:flex;align-items:center;justify-content:space-between;gap:6px;padding:8px 10px;
border-top:1px solid var(--line);font-size:14px}
.page .bar a{font-weight:800;text-decoration:none}
.page .story-name{color:var(--soft);font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.heart{all:unset;cursor:pointer;font-size:20px;line-height:1;padding:2px 4px;color:var(--soft)}
.heart[aria-pressed=true]{color:var(--cherry)}
.pager{display:flex;justify-content:space-between;gap:12px;max-width:820px;margin:40px auto 10px;flex-wrap:wrap}
.pager a{text-decoration:none;font-weight:800}
/* grid page */
.filters{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 18px}
.filters button{font:inherit;font-size:14px;font-weight:700;padding:6px 13px;border-radius:999px;cursor:pointer;
border:1px solid var(--line);background:var(--card);color:var(--ink)}
.filters button[aria-pressed=true]{background:var(--ink);color:var(--on-ink);border-color:var(--ink)}
.pick-open:not(.btn){all:unset;cursor:pointer;color:var(--soft)}
.story.locked{cursor:pointer}.story.locked .pick-open::after{content:"";position:absolute;inset:0}
.picked-chip{display:none;background:var(--chip-pg)}.story.picked .picked-chip{display:inline-block}
.story.picked{border-color:var(--sun)}
.picker{padding:22px 22px 0;width:min(92vw,560px)}.picker h2{margin:0;font-size:24px}
.picker-sub{margin:4px 0 14px;color:var(--soft)}
.picks{list-style:none;margin:0;padding:0;display:grid;gap:8px;max-height:58vh;overflow:auto}
.pick{all:unset;box-sizing:border-box;width:100%;cursor:pointer;display:grid;gap:2px;padding:12px 14px;
border:1px solid var(--line);border-radius:14px;background:var(--paper)}
.pick:hover{border-color:var(--cherry)}.pick:focus-visible{outline:2px solid var(--cherry);outline-offset:2px}
.pick[aria-pressed=true]{border-color:var(--cherry);background:var(--rose)}
.pick-title{font-weight:800}.pick-teaser{color:var(--soft);font-size:15px;line-height:1.4}
.pick[aria-pressed=true] .pick-title::before{content:"⭐  "}
.picker-bar{display:flex;gap:10px;justify-content:space-between;align-items:center;flex-wrap:wrap;
padding:14px 0 18px;margin-top:6px}.picker-msg{font-weight:700;font-size:15px}
dialog{border:0;padding:0;border-radius:var(--r);max-width:min(92vw,720px);background:var(--card);color:var(--ink);
box-shadow:0 20px 60px rgba(0,0,0,.25)}dialog::backdrop{background:rgba(23,20,40,.6)}
dialog img{max-height:78vh;width:auto;margin:0 auto;background:var(--sheet);filter:var(--sheet-dim)}
dialog .bar{display:flex;gap:10px;justify-content:space-between;align-items:center;padding:12px 14px;
border-top:1px solid var(--line);flex-wrap:wrap}
footer{color:var(--soft);font-size:14px;text-align:center;padding:50px 0 40px}
@media (max-width:560px){body{font-size:16px}.text{font-size:18px}nav.links{margin-left:0}}
""".replace("{NIGHT}", NIGHT)

# Set before first paint so night mode never flashes white.
HEAD_JS = ('try{const t=localStorage.getItem("cherry-cozy-theme");'
           'if(t)document.documentElement.dataset.theme=t}catch(e){}')

JS = r"""
const KEY='cherry-cozy-favs';const favs=new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));
function syncHearts(){document.querySelectorAll('.heart').forEach(h=>{const on=favs.has(h.dataset.id);
h.setAttribute('aria-pressed',on);h.textContent=on?'♥':'♡';});
const n=document.getElementById('favcount');if(n)n.textContent=favs.size?`(${favs.size})`:'';}
document.addEventListener('click',e=>{const h=e.target.closest('.heart');if(h){favs.has(h.dataset.id)?
favs.delete(h.dataset.id):favs.add(h.dataset.id);localStorage.setItem(KEY,JSON.stringify([...favs]));syncHearts();return;}
const o=e.target.closest('button.open');if(o){const d=document.getElementById('viewer');
d.querySelector('img').src=o.dataset.full;d.querySelector('img').alt=o.dataset.alt;
d.querySelector('.dl').href=o.dataset.pdf;d.querySelector('.cap').textContent=o.dataset.alt;
d.querySelector('.heart').dataset.id=o.dataset.id;syncHearts();d.showModal();}
if(e.target.matches('dialog'))e.target.close();});
document.querySelectorAll('.filters button').forEach(b=>b.addEventListener('click',()=>{
document.querySelectorAll('.filters button').forEach(x=>x.setAttribute('aria-pressed',x===b));
const f=b.dataset.f;document.querySelectorAll('.pages .page').forEach(p=>{p.hidden=!(f==='all'||
(f==='fav'?favs.has(p.dataset.id):p.dataset.story===f));});}));
syncHearts();
const PK='cherry-cozy-pick',picker=document.getElementById('picker');
function syncPick(){const k=localStorage.getItem(PK);
document.querySelectorAll('.story.locked').forEach(c=>c.classList.toggle('picked',c.dataset.key===k));
if(!picker)return;let t='';picker.querySelectorAll('.pick').forEach(b=>{const on=b.dataset.key===k;
b.setAttribute('aria-pressed',on);if(on)t=b.dataset.title;});
picker.querySelector('.picker-msg').textContent=t?`Next up: ${t}`:'';picker.querySelector('.tell').hidden=!t;}
document.addEventListener('click',e=>{const o=e.target.closest('.pick-open');if(o&&picker){
if(o.dataset.key)localStorage.setItem(PK,o.dataset.key);syncPick();picker.showModal();return;}
const b=e.target.closest('.pick');if(b){const k=localStorage.getItem(PK)===b.dataset.key?null:b.dataset.key;
k?localStorage.setItem(PK,k):localStorage.removeItem(PK);syncPick();return;}
if(e.target.closest('.tell')){const t=picker.querySelector('.pick[aria-pressed=true]')?.dataset.title;if(!t)return;
const msg=`Can you read me "${t}" tonight? \u{1F319}`;const m=picker.querySelector('.picker-msg');
if(navigator.share)navigator.share({text:msg}).catch(()=>{});
else navigator.clipboard.writeText(msg).then(()=>{m.textContent='Copied! Paste it to Braden.';});}});
syncPick();
const root=document.documentElement,tb=document.getElementById('theme');
const isNight=()=>root.dataset.theme?root.dataset.theme==='night':matchMedia('(prefers-color-scheme: dark)').matches;
const syncTheme=()=>{const n=isNight();tb.textContent=n?'☀️':'\u{1F319}';tb.title=n?'Day mode':'Night mode';};
tb.addEventListener('click',()=>{root.dataset.theme=isNight()?'day':'night';
localStorage.setItem('cherry-cozy-theme',root.dataset.theme);syncTheme();});
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',syncTheme);syncTheme();
"""

READ_JS = r"""
(()=>{
const art=document.querySelector('.text[data-read]'),ifr=document.querySelector('.video iframe');
if(!art||!ifr)return;
const ws=[...art.querySelectorAll('.w')],ts=ws.map(w=>+w.dataset.t),paras=[...art.querySelectorAll('p')];
const lastOf=paras.map(p=>ws.indexOf(p.querySelector('.w:last-child')));
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
let player=null,ready=false,playing=false,reading=false,base=0,baseAt=0,cur=-1,lineTop=null,raf=0,want=null;
const box=ifr.parentElement;
function busy(w){box.classList.add('loading');art.querySelectorAll('.w.pending').forEach(x=>x.classList.remove('pending'));if(w)w.classList.add('pending')}
function idle(){box.classList.remove('loading');art.querySelectorAll('.w.pending').forEach(x=>x.classList.remove('pending'))}
function go(t){player.seekTo(Math.max(0,t-0.3),true);player.playVideo()}
const find=t=>{let lo=0,hi=ts.length-1,r=-1;while(lo<=hi){const m=(lo+hi)>>1;if(ts[m]<=t){r=m;lo=m+1}else hi=m-1}return r};
function mark(i){
  if(i===cur)return;
  const a=Math.max(Math.min(i,cur),0),b=Math.max(i,cur);
  for(let k=a;k<=b&&k<ws.length;k++){ws[k].classList.toggle('past',k<i);ws[k].classList.toggle('on',k===i)}
  paras.forEach((p,j)=>p.classList.toggle('past',lastOf[j]<i));
  cur=i;
  const w=ws[Math.max(i,0)];
  if(w.offsetTop!==lineTop){lineTop=w.offsetTop;
    art.scrollTo({top:w.offsetTop-art.clientHeight/2+w.offsetHeight/2,behavior:reduce?'auto':'smooth'})}
}
const now=()=>playing?base+(performance.now()-baseAt)/1000:base;
function tick(){mark(find(now()+0.08));if(playing)raf=requestAnimationFrame(tick)}
function sync(){if(!player||!player.getCurrentTime)return;base=player.getCurrentTime();baseAt=performance.now()}
function size(){const v=ifr.parentElement.getBoundingClientRect();
  art.style.setProperty('--lyr-h',Math.max(220,innerHeight-v.height-60)+'px')}
function enter(){if(reading)return;reading=true;document.body.classList.add('reading');art.classList.add('lyrics');
  size();cur=-1;lineTop=null;
  const y=ifr.parentElement.getBoundingClientRect().top+scrollY-12;scrollTo({top:y,behavior:reduce?'auto':'smooth'})}
function leave(){reading=false;playing=false;cancelAnimationFrame(raf);document.body.classList.remove('reading');
  art.classList.remove('lyrics');ws.forEach(w=>w.classList.remove('on','past'));paras.forEach(p=>p.classList.remove('past'));
  cur=-1;lineTop=null;art.scrollTop=0}
function state(s){
  if(s===1){idle();enter();sync();playing=true;cancelAnimationFrame(raf);tick()}
  else if(s===3&&want===null){box.classList.add('loading')}
  else if(s===0){leave()}
  else{sync();playing=false;cancelAnimationFrame(raf);tick()}
}
setInterval(()=>{if(reading)sync();if(reading&&!playing)tick()},500);
addEventListener('resize',()=>{if(reading){size();lineTop=null}});
art.addEventListener('click',e=>{const w=e.target.closest('.w');if(!w)return;
  busy(w);if(ready)go(+w.dataset.t);else want=+w.dataset.t});
const tag=document.createElement('script');tag.src='https://www.youtube.com/iframe_api';document.head.append(tag);
window.onYouTubeIframeAPIReady=()=>{player=new YT.Player(ifr,{events:{onStateChange:e=>state(e.data),
  onReady:()=>{ready=true;if(want!==null){const t=want;want=null;go(t)}}}})};
})();
"""

VIEWER = """<dialog id="viewer"><img alt=""><div class="bar"><span class="cap"></span>
<span style="display:flex;gap:8px;align-items:center"><button class="heart" data-id="" aria-label="Favorite">&#9825;</button>
<a class="btn dl" href="#" download>Download PDF</a>
<button class="btn ghost" onclick="this.closest('dialog').close()">Close</button></span></div></dialog>"""


def page(title, body, rel="", current=""):
    def nav(href, label, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a href="{rel}{href}"{cur}>{label}</a>'
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="robots" content="noindex">
<meta name="theme-color" content="#fff8f1" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#171428" media="(prefers-color-scheme: dark)">
<script>{HEAD_JS}</script>
<link rel="icon" href="data:image/svg+xml,{FAVICON}">
<link rel="icon" type="image/png" sizes="32x32" href="{rel}favicon-32.png"><link rel="apple-touch-icon" href="{rel}apple-touch-icon.png">
<style>{CSS}</style></head><body>
<header class="top"><div class="wrap"><a class="brand" href="{rel}index.html">{CHERRY_SVG}Cherry&rsquo;s Cozy Corner</a>
<nav class="links">{nav("index.html", "Stories", "stories")}{nav("coloring.html", "Coloring pages", "coloring")}
<button class="theme" id="theme" aria-label="Switch between day and night">&#127769;</button></nav></div></header>
{body}
<footer>Made with love, for Cherry. Goodnight, Biscuit. &#127826;</footer>
<script>{JS}</script></body></html>"""


def page_card(p, story_title=None):
    alt = f"{p['story_title']}, coloring page {p['n']}"
    name = f'<span class="story-name">{html.escape(story_title)}</span>' if story_title else ""
    return f"""<figure class="page" data-id="{p['id']}" data-story="{p['key']}" style="margin:0">
<button class="open" data-full="{p['rel']}{p['png']}" data-pdf="{p['rel']}{p['pdf']}" data-id="{p['id']}"
 data-alt="{html.escape(alt)}" aria-label="Open {html.escape(alt)}"><img loading="lazy" src="{p['rel']}{p['thumb']}" alt="{html.escape(alt)}"></button>
<div class="bar">{name}<span style="display:flex;gap:8px;align-items:center;margin-left:auto">
<button class="heart" data-id="{p['id']}" aria-label="Favorite">&#9825;</button>
<a href="{p['rel']}{p['pdf']}" download>PDF</a></span></div></figure>"""


def main():
    stories = parse_stories()
    meta = SITE["stories"]
    assert len(meta) == len(stories), f"site.json has {len(meta)} stories, stories.md has {len(stories)}"
    all_pages = []
    for s, m in zip(stories, meta):
        s.update(m)
        s["pages"] = []
        s["open"] = bool(m.get("unlocked"))
        for n, stem in enumerate(m.get("pages", []), 1):
            s["pages"].append({"id": stem, "key": m["key"], "n": n, "story_title": s["title"],
                               "png": f"coloring/{stem}.png", "pdf": f"coloring/{stem}.pdf",
                               "thumb": f"coloring/thumbs/{stem}.jpg"})
        if not s["open"]:
            s["pages"] = []                  # locked: its coloring pages wait too
        all_pages += s["pages"]
    extras = SITE.get("extras", [])
    for n, stem in enumerate(extras, 1):
        all_pages.append({"id": stem, "key": "extra", "n": n, "story_title": "Bonus page",
                          "png": f"coloring/{stem}.png", "pdf": f"coloring/{stem}.pdf",
                          "thumb": f"coloring/thumbs/{stem}.jpg"})

    (ROOT / "stories").mkdir(exist_ok=True)
    for old in (ROOT / "stories").glob("*.html"):
        old.unlink()
    opened = [s for s in stories if s["open"]]
    for s in opened:
        i = stories.index(s)
        j = opened.index(s)
        vid = youtube_id(s.get("youtube"))
        video = (f'<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{vid}?rel=0&enablejsapi=1&playsinline=1" '
                 f'title="{html.escape(s["title"])}" allow="encrypted-media; picture-in-picture" allowfullscreen>'
                 f'</iframe></div>') if vid else (
            (f'<div class="video art"><img src="../art/{s["key"]}.jpg" alt="Illustration for '
             f'{html.escape(s["title"])}"></div>' if (ROOT / "art" / f'{s["key"]}.jpg').exists() else "")
            + '<p class="novideo">The read-aloud video for this one is coming soon.</p>')
        read = ROOT / "readalong" / f'{s["key"]}.json'
        times = json.loads(read.read_text(encoding="utf-8"))["paras"] if (vid and read.exists()) else None
        if times and [len(p.split()) for p in s["paras"]] != [len(t) for t in times]:
            print(f'  {s["key"]}: read-along timings no longer match the text, skipping them (rerun readalong.py)')
            times = None
        def para_html(n, p):
            inner = (" ".join(f'<span class="w" data-t="{t}">{html.escape(w)}</span>' for w, t in zip(p.split(), times[n]))
                     if times else html.escape(p))
            return f'<p class="good">{inner}</p>' if p.startswith("Goodnight") else f"<p>{inner}</p>"
        paras = "".join(para_html(n, p) for n, p in enumerate(s["paras"]))
        hint = '<p class="read-hint">Press play and the words will follow along.</p>' if times else ""
        for p in s["pages"]:
            p["rel"] = "../"
        pages = (f'<h2 class="sec" style="text-align:center">Color this story</h2><div class="pages">'
                 + "".join(page_card(p) for p in s["pages"]) + "</div>") if s["pages"] else ""
        prev = (f'<a href="{opened[j-1]["key"]}.html">&larr; {html.escape(opened[j-1]["title"])}</a>'
                if j else "<span></span>")
        nxt = (f'<a href="{opened[j+1]["key"]}.html">{html.escape(opened[j+1]["title"])} &rarr;</a>'
               if j + 1 < len(opened) else "<span></span>")
        body = f"""<main class="wrap"><div class="story-head"><div class="num">Story {i+1}</div>
<h1>{html.escape(s["title"])}</h1>{f'<div class="date">{s["date"]}</div>' if s["date"] else ""}</div>
{video}{hint}<article class="text"{" data-read" if times else ""}>{paras}</article>
<div style="max-width:880px;margin:30px auto 0">{pages}</div>
<nav class="pager">{prev}{nxt}</nav></main>{VIEWER}{f"<script>{READ_JS}</script>" if times else ""}"""
        (ROOT / "stories" / f"{s['key']}.html").write_text(page(s["title"], body, "../", "stories"), encoding="utf-8")

    cards = []
    for i, s in enumerate(stories):
        if (ROOT / "art" / f'{s["key"]}.jpg').exists():       # the story's illustration
            thumb = f'<div class="thumb art"><img loading="lazy" src="art/{s["key"]}.jpg" alt=""></div>'
        elif s["pages"]:                                         # else its first coloring page
            thumb = f'<div class="thumb"><img loading="lazy" src="{s["pages"][0]["thumb"]}" alt=""></div>'
        else:
            thumb = f'<div class="thumb empty">{CHERRY_SVG}</div>'
        if not s["open"]:
            cards.append(f"""<div class="story locked" data-key="{s["key"]}">{thumb}<span class="lock" aria-hidden="true">&#128274;</span>
<div class="body"><span class="num">Story {i+1}</span><h3><button class="pick-open" data-key="{s["key"]}">{html.escape(s["title"])}</button></h3>
<div class="chips"><span class="chip">&#128274; Unlocks at bedtime</span><span class="chip picked-chip">&#11088; Picked for next time</span></div></div></div>""")
            continue
        chips = ""
        if youtube_id(s.get("youtube")):
            chips += '<span class="chip vid">&#9654; Video</span>'
        if s["pages"]:
            chips += f'<span class="chip pages">&#9998; {len(s["pages"])} coloring page{"s" if len(s["pages"]) > 1 else ""}</span>'
        cards.append(f"""<div class="story">{thumb}<div class="body"><span class="num">Story {i+1}</span>
<h3><a href="stories/{s["key"]}.html">{html.escape(s["title"])}</a></h3><div class="chips">{chips}</div></div></div>""")
    book = '<a class="btn ghost" href="coloring/cherry-coloring-book.pdf" download>Download the whole coloring book</a>' \
        if (ROOT / "coloring" / "cherry-coloring-book.pdf").exists() else ""
    locked = [s for s in stories if not s["open"]]
    pick_btn = '<button class="btn pick-open">&#10024; Choose a new story</button>' if locked else ""
    picker = ""
    if locked:
        items = "".join(f"""<li><button class="pick" data-key="{s["key"]}" data-title="{html.escape(s["title"])}" aria-pressed="false">
<span class="pick-title">{html.escape(s["title"])}</span><span class="pick-teaser">{html.escape(s.get("teaser", ""))}</span>
</button></li>""" for s in locked)
        picker = f"""<dialog id="picker" aria-labelledby="picker-h"><div class="picker">
<h2 id="picker-h">Choose a new story</h2><p class="picker-sub">Pick the one you want Braden to read next.</p>
<ul class="picks">{items}</ul><div class="picker-bar"><span class="picker-msg" aria-live="polite"></span>
<span style="display:flex;gap:8px"><button class="btn tell" hidden>Tell Braden</button>
<button class="btn ghost" onclick="this.closest('dialog').close()">Close</button></span></div></div></dialog>"""
    body = f"""<main class="wrap"><section class="hero"><h1>Bedtime stories for Cherry</h1>
<p>Cozy stories about a rose-gold knight and her very small lavender dragon, Biscuit. Read them, watch them,
and color them in.</p><div class="cta">{pick_btn}{book}</div></section>
<h2 class="sec">The stories</h2><div class="stories">{"".join(cards)}</div></main>{picker}"""
    (ROOT / "index.html").write_text(page("Cherry's Cozy Corner", body, "", "stories"), encoding="utf-8")

    for p in all_pages:
        p["rel"] = ""
    keys_with_pages = [s for s in stories if s["pages"]]
    filters = ('<button data-f="all" aria-pressed="true">All</button>'
               '<button data-f="fav" aria-pressed="false">&#9829; Favorites <span id="favcount"></span></button>'
               + "".join(f'<button data-f="{s["key"]}" aria-pressed="false">{html.escape(s["title"])}</button>'
                         for s in keys_with_pages)
               + ('<button data-f="extra" aria-pressed="false">Bonus</button>' if extras else ""))
    grid = "".join(page_card(p, p["story_title"]) for p in all_pages)
    body = f"""<main class="wrap"><section class="hero"><h1>Coloring pages</h1>
<p>Tap a page to see it big. Heart the ones you like, and download any of them as a printable 8.5&times;11 PDF.</p>
<div class="cta">{book}</div></section>
<div class="filters">{filters}</div><div class="pages">{grid}</div></main>{VIEWER}"""
    (ROOT / "coloring.html").write_text(page("Coloring pages · Cherry's Cozy Corner", body, "", "coloring"),
                                         encoding="utf-8")
    print(f"built {len(stories)} stories, {len(all_pages)} coloring pages")


if __name__ == "__main__":
    main()
