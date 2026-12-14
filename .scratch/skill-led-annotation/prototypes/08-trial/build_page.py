"""PROTOTYPE（票 08 试走用，一次性）：把开轮题、逐天题、新旧句题拼成一张本地答题网页。

替身：新流程里「贴着图答」的页面块还没做，这张网页只代它摆题——图和题并排、一点就答、可附一句话；
答完点按钮复制一段文字贴回会话。不存任何东西，不碰标注。

用法：python3 build_page.py <材料目录> <输出 html>
开轮题与它的图在本目录（opening.json、charts/A*.png，由扮演 skill 的子代理挑、画）；逐天题与它的图在 <材料目录>
（由 ../../scripts/08-build-days.py 生成 days.json 与 charts/B*.png）；新旧句题面读 ../../scripts/08-classify-input.md
（只给旧句与新句，不含任何判断）。重生成：
    uv run python .scratch/skill-led-annotation/scripts/08-build-days.py <材料目录>
    python3 .scratch/skill-led-annotation/prototypes/08-trial/build_page.py <材料目录> <输出 html>
"""
import base64, html, json, sys
from pathlib import Path

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
CLASSIFY = Path(__file__).resolve().parents[2] / "scripts" / "08-classify-input.md"

# 新旧句题：只给用户点的那几组（组 2、组 5 的标准答案已由他的原话定，不再问）
ASK_GROUPS = [1, 3, 4, 6, 7]
C_OPTIONS = ["新的盖掉旧的", "两句都留：新的是补充", "两句都留：新的只管那几天、那一处", "意思一样，不用另记", "说不清"]
B_OPTIONS = ["带着这个毛病", "不带", "说不清"]


def img(p):
    return "data:image/png;base64," + base64.b64encode(Path(p).read_bytes()).decode()


def esc(s):
    return html.escape(s or "").replace("\n", "<br>")


def groups():
    text = CLASSIFY.read_text(encoding="utf-8").split("\n## 组 ")[1:]
    out = {}
    for block in text:
        n, body = block.split("\n", 1)
        lines = [l[2:] for l in body.strip().splitlines() if l.startswith("- ")]
        out[int(n)] = lines
    return out


def radios(qid, options):
    return "".join(
        f'<label class="opt"><input type="radio" name="{qid}" value="{html.escape(o)}"> {esc(o)}</label>'
        for o in options)


def extras(qid):
    return (f'<div class="extra"><input class="note" data-q="{qid}" placeholder="想说的一句（可空）">'
            f'<label class="flag"><input type="checkbox" data-flag="{qid}"> <code>need_explain</code></label></div>')


def card(qid, head, body_html, options, chart=None):
    pic = f'<img src="{img(chart)}" alt="{qid}">' if chart else ""
    return (f'<section class="card" id="{qid}"><div class="qid"><code>{qid}</code> {head}</div>'
            f'{pic}<div class="body">{body_html}</div><div class="opts">{radios(qid, options)}</div>{extras(qid)}</section>')


HERE = Path(__file__).resolve().parent
opening = json.loads((HERE / "opening.json").read_text(encoding="utf-8"))
for q in opening:
    q["chart"] = str(HERE / q["chart"])
days = json.loads((SRC / "days.json").read_text(encoding="utf-8"))
gs = groups()

parts = []
parts.append('<h2><code>part A</code> 开轮题</h2>')
for q in opening:
    head = f'<code>{q["symbol"]}</code> <code>{q["day"]}</code>'
    body = f'<p>{esc(q["context"])}</p><p class="q">{esc(q["question"])}</p>'
    parts.append(card(q["id"], head, body, q["options"], q.get("chart")))

parts.append('<h2><code>part B</code> 逐天：这天还带不带你说的毛病</h2>')
for d in days:
    head = f'<code>{d["symbol"]}</code> <code>{d["day"]}</code>'
    where = "图上标了" if d["place_on_chart"] else "在这天之后，图上没画"
    body = (f'<table><tr><th><code>your_note</code></th><td><span class="user">{esc(d["note"])}</span></td></tr>'
            f'<tr><th><code>marked_at</code></th><td><code>{d["place"]}</code>（{where}）</td></tr>'
            f'<tr><th><code>step</code></th><td><code>{d["step"]}</code></td></tr></table>'
            f'<p class="q">app 在同一次阶跃后、<code>{d["day"]}</code> 也买了（图截到这天）。这天还带不带你上面说的毛病？</p>')
    parts.append(card(d["id"], head, body, B_OPTIONS, d["chart"]))

parts.append('<h2><code>part C</code> 新话碰到旧话，该怎样</h2>')
for n in ASK_GROUPS:
    lines = gs[n]
    body = "".join(f'<p class="pair">{esc(l)}</p>' for l in lines)
    body += '<p class="q">按你的意思，这两句该怎样处理？</p>'
    parts.append(card(f"C{n}", "", body, C_OPTIONS))

PAGE = """<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>new_step 试走答题</title>
<style>
:root{--bg:#f4f4f2;--card:#fff;--line:#c9c9c4;--chip:#e6e6e2;--ink:#111}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#1b1b1b;--card:#262626;--line:#444;--chip:#3a3a3a;--ink:#f0f0f0}}
body{background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,sans-serif;margin:0;padding:0 16px 80px}
header{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:8px 0;z-index:2}
code,.qid,.opt,.flag,th{font-family:ui-monospace,monospace}
.steps span{padding:2px 8px;margin-right:4px;border:1px solid var(--line)}
.steps .now{border:2px solid var(--ink);font-weight:700}
.card{background:var(--card);border:1px solid var(--line);margin:16px 0;padding:12px;max-width:1400px}
.card img{width:100%;max-width:1400px;display:block;margin:8px 0}
.user,.pair{background:var(--chip);padding:2px 6px;font-family:system-ui,sans-serif}
.pair{display:block;margin:6px 0}
.q{font-weight:600}
.opts{display:flex;flex-wrap:wrap;gap:6px 18px;margin:8px 0}
.extra{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.note{flex:1;min-width:240px;padding:4px;font:inherit}
th{text-align:left;padding-right:12px;font-weight:400;vertical-align:top}
#out{width:100%;height:160px;font-family:ui-monospace,monospace}
button{font-family:ui-monospace,monospace;padding:6px 14px}
</style></head><body>
<header><div class="steps" title="一轮四步：看图（你看新版，随手标可选）→ 出题中（skill）→ 答题（你，在这页上）→ 改版中（skill）。这次是试走：答案不写进真标注，带原话存进票里，新流程上线时照搬。">
<span>1 看图</span><span>2 出题中</span><span class="now">3 答题 · 你</span><span>4 改版中</span>
<code id="count"></code></div>
<div title="答完点这个按钮，把下面那段文字整段贴回会话，就进第 4 步。">
<button id="copy">copy answers</button> <code>→ 贴回会话</code></div></header>
__BODY__
<h2><code>answers</code></h2><textarea id="out" readonly></textarea>
<script>
const t0=Date.now(), first={};
const ids=[...document.querySelectorAll('.card')].map(c=>c.id);
function upd(){const done=ids.filter(id=>document.querySelector(`input[name="${id}"]:checked`)).length;
 document.getElementById('count').textContent=` ${done}/${ids.length}`;}
document.addEventListener('change',e=>{const n=e.target.name||e.target.dataset.q||e.target.dataset.flag;
 if(n&&!(n in first))first[n]=Math.round((Date.now()-t0)/1000);upd();});
function dump(){return ids.map(id=>{const r=document.querySelector(`input[name="${id}"]:checked`);
 const note=document.querySelector(`.note[data-q="${id}"]`).value.trim();
 const flag=document.querySelector(`input[data-flag="${id}"]`).checked;
 return `${id} | ${r?r.value:'-'} | ${note||'-'}${flag?' | need_explain':''} | t=${first[id]??'-'}s`;}).join('\\n');}
document.getElementById('copy').onclick=()=>{const s=dump();document.getElementById('out').value=s;
 try{navigator.clipboard.writeText(s);}catch(e){}};
upd();
</script></body></html>"""

OUT.write_text(PAGE.replace("__BODY__", "\n".join(parts)), encoding="utf-8")
print(f"写好 {OUT}（开轮 {len(opening)} 题、逐天 {len(days)} 题、新旧句 {len(ASK_GROUPS)} 题）")
