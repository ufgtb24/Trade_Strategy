"""票 01：把用户说过派发的 8 处画成图，连同各处原话、其余几处说法，生成一页 HTML（只读）。

K 线经 path2_web.app_run.load_bars 读训练段副本，再截到训练段末日；标注经 read_annotations 读。
输出写到命令行给的目录（默认 scratchpad），不进 git：图页 base64 内嵌，容易超过 1 MB。
用法：uv run python .scratch/feedback-atom-concept/scripts/01-dist_places_page.py <输出目录>
"""
from __future__ import annotations

import base64
import html
import io
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

from path2_web.app_run import load_bars
from path2_web.config import load_config
from path2_web.data import TRAIN_END
from path2_web.annotation.store import read_annotations

plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Noto Sans CJK TC", "Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

UP = (26 / 255, 128 / 255, 186 / 255)     # 中蓝：收涨（空心）
DOWN = (230 / 255, 120 / 255, 30 / 255)   # 橘：收跌（实心）

# 每处：反馈编号、会话对「这句派发指哪一段」的读法（会话读出，不是用户说的）、用户原话里给的日期段
PLACES = [
    ("f-pc-90", "阶跃前：7 月那次冲到 49.8 又跌回去（这次被买的阶跃是 08-22 起）", [("2025-07-14", "2025-08-06", "会话读的那次冲高")]),
    ("f-pc-93", "阶跃之后：12-19 阶跃后到当天", []),
    ("f-pc-94", "阶跃之后：07-18～07-21 阶跃后，07-23、07-24 冲到 49.8；当天是 07-25", []),
    ("f-pc-95", "阶跃之后，另半句「前期已经连续放量太久」指阶跃本身或更早", []),
    ("f-pc-101", "阶跃之后：当天 04-16，次日 04-17 一天大跌（在当天之后）", []),
    ("f-pc-104", "阶跃之后：12-03 阶跃后到当天（这处后来你按暂时利空定了，见材料 E）", []),
    ("f-pc-107", "第 2 条指阶跃本身（你写 07-25 到 08-01），第 3 条指 08-01 之后", [("2022-07-25", "2022-08-01", "你写的阶跃 07-25 到 08-01")]),
    ("f-pc-108", "第 2 条指阶跃本身（你写 01-05→01-13），第 3 条指 01-13 之后", [("2023-01-05", "2023-01-13", "你写的阶跃 01-05→01-13")]),
]


def find_feedback(state, fid):
    for ch in state["charts"]:
        for fb in ch.get("feedback", []):
            if fb["id"] == fid:
                return ch["symbol"], fb
    raise KeyError(fid)


def chart_png(sym, fb, user_spans) -> str:
    df = load_bars(load_config(), sym)
    df = df[df.index <= pd.Timestamp(TRAIN_END)]
    spans = fb["reference"]["spans"]
    first = min([fb.get("family_start") or fb["start"], fb["start"]] + [s[0] for s in spans] + [u[0] for u in user_spans])
    i0 = max(0, df.index.searchsorted(pd.Timestamp(first)) - 45)
    i_end = df.index.searchsorted(pd.Timestamp(fb["end"]), side="right") - 1
    i1 = min(len(df) - 1, i_end + 15)
    w = df.iloc[i0:i1 + 1]
    x = list(range(len(w)))
    pos = {d.strftime("%Y-%m-%d"): k for k, d in enumerate(w.index)}

    def xi(day):
        return w.index.searchsorted(pd.Timestamp(day))

    fig, (ax, axv) = plt.subplots(2, 1, figsize=(13, 6.2), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    for k, (_, r) in enumerate(w.iterrows()):
        up = r.close >= r.open
        c = UP if up else DOWN
        ax.vlines(k, r.low, r.high, color=c, lw=1, zorder=3)
        lo, hi = sorted([r.open, r.close])
        ax.bar(k, max(hi - lo, r.close * 0.002), bottom=lo, width=0.7, facecolor="white" if up else c, edgecolor=c, lw=1, zorder=3)
        axv.bar(k, r.volume, width=0.7, facecolor="white" if up else c, edgecolor=c, lw=0.8)
    ax.set_yscale("log")
    # app 当时切的阶跃（写反馈时页面算的）：灰底
    for a, b in {tuple(s) for s in spans}:
        for axx in (ax, axv):
            axx.axvspan(xi(a) - 0.5, xi(b) + 0.5, color="0.55", alpha=0.35, lw=0, zorder=0)
    ax.text(xi(spans[0][0]), 1.01, "step (app)", transform=ax.get_xaxis_transform(), fontsize=9, family="monospace")
    # 用户原话里的日期段 / 会话读的那一段：黑色斜线
    for a, b, lab in user_spans:
        ax.axvspan(xi(a) - 0.5, xi(b) + 0.5, facecolor="none", edgecolor="0.35", hatch="//", lw=0.6, zorder=1)
        ax.text(xi(a), 0.93, lab, transform=ax.get_xaxis_transform(), fontsize=9, bbox=dict(facecolor="white", edgecolor="none", pad=1))
    # 被反馈的买点日：底部黑粗线；整族起点：细线
    ax.plot([xi(fb["start"]) - 0.4, xi(fb["end"]) + 0.4], [0.015, 0.015], color="black", lw=5, transform=ax.get_xaxis_transform(), solid_capstyle="butt")
    ax.text(xi(fb["start"]), 0.04, f"feedback {fb['id']} ({fb['target']})", transform=ax.get_xaxis_transform(), fontsize=9, family="monospace", va="bottom")
    if fb.get("family_start"):
        ax.axvline(xi(fb["family_start"]), color="black", lw=0.8, ls=":")
        ax.text(xi(fb["family_start"]), 0.10, "family_start", transform=ax.get_xaxis_transform(), fontsize=8, family="monospace")
    # 当天之后：浅灰底 + 竖线
    if i_end < i1:
        for axx in (ax, axv):
            axx.axvspan(i_end - i0 + 0.5, len(w) - 0.5, color="0.85", alpha=0.6, lw=0)
            axx.axvline(i_end - i0 + 0.5, color="black", lw=1, ls="--")
        ax.text(i_end - i0 + 0.7, 0.97, "after", transform=ax.get_xaxis_transform(), fontsize=9, family="monospace", va="top")
    ticks = list(range(0, len(w), max(1, len(w) // 14)))
    axv.set_xticks(ticks)
    axv.set_xticklabels([w.index[t].strftime("%y-%m-%d") for t in ticks], rotation=30, fontsize=8)
    ax.set_title(f"{sym}  {fb['start']} ~ {fb['end']}", fontsize=11, loc="left", family="monospace")
    axv.set_ylabel("volume", fontsize=8, family="monospace")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=90)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


# 第 3 步：会话照清单逐处认的结果（会话读出；尺子按价格直线算，几天之内 = 10 个交易日、大半 / 回吐得多 = 过半、
# 持续 = 峰值后 15 个交易日以上，都待验证；数字见 01-recognize.py 的输出）
RECOG = {
    "f-pc-90": "认成第 1 种：07-24 收 48.9，9 天后 08-06 收 10.35，吃掉七月那次拉升涨幅的 91%（发生在当天 08-29 之前）。",
    "f-pc-93": "认成第 1 种：12-20 收 61，5 天后 12-27 收 34，吃掉 66%（按 app 现在切的 12-12 起算；按你写反馈时看到的 12-19 起算，跌穿了起点）。",
    "f-pc-94": "当天一种都没找到：到 07-25 只吃掉 41%。第 1 种在当天之后才出现（07-28～08-06 吃掉 91%），属后见之明。「前期已经连续放量太久」是待定的分歧 4。",
    "f-pc-95": "一种都没找到：阶跃后最多吃掉 31%，之后还创了新高。「前期已经连续放量太久」是待定的分歧 4。",
    "f-pc-101": "当天一种都没找到：当天就是最高收盘。次日 04-17 一天跌穿拉升起点，是第 1 种，但在当天之后，属后见之明。",
    "f-pc-104": "一种都没找到：阶跃后最多吃掉 19%，一直站在高位。12-03 那根放量长上影是待定的单根那种（分歧 1）。",
    "f-pc-107": "第 3 条：按你的切法（07-25～08-01）认成第 2 种，峰值 08-01 后 28 天，到当天吐回 69%。按 app 把 07-28～08-01 单算一次阶跃的切法，认成第 1 种（10 天内吃掉 66%）。第 2 条（阶跃本身拉得久）是待定的分歧 4。",
    "f-pc-108": "第 2 条的阶跃本身是待定的分歧 4。「拉升完就会套现离场」指之后：认成第 2 种，但紧贴门槛，峰值 01-13 后 24 天，到当天吐回 52%（两种切法只差 1 个百分点）。",
}

MATERIALS = [
    ("A", "用户一手", "new_step 账本 `plateau.no_dump` 行（2026-11-16 两轮之间）",
     "我觉得与其判断波动小，不如加一个 invalidation 的「高位派发」退出机制。（用户明说这样就算这次失败）"),
    ("B", "用户二手（会话事后整理的转述）", "2026-11-16 会话经过第 6 条",
     "既然已经打磨了『阶跃』，是不是应该同样定义一下『派发』的逻辑……就是阶跃的涨幅被后续的下跌快速而猛烈的吃掉，那么就是派发。"),
    ("C", "用户一手", "pattern 定义（2026-11-17 加的那句）",
     "如果这次阶跃(机构大举买入)不是近期最强势的走势，本次阶跃的最高点依旧被前高压制，说明这次的行情不会太好，因为前期才跌下来，机构可能才从这只股票上赚过钱离场，而且底部吸筹肯定不足。"),
    ("D", "用户一手", "2026-11-19 对话原话",
     "人的大脑中，会对\"放量上涨 + 放量下跌\"或者\"放量上涨 + 长期阴跌没有支撑\"等场景创建一个派发的预判……比如我说\"遇到 XXX 也算「派发」\"，然后工具或者会话记下并完善「派发」。"),
    ("E", "用户一手（在题里选的）+ 会话转述的理由", "账本 `plateau.big_wait`；会话经过第 2 条",
     "CAPR 冲高后还在高位（只是买得太早）→ 暂时利空；IXHL 冲高后大跌、跌破阶跃起点（形态被破坏）→ 作废。"),
]

SESSION_TEXTS = [
    ("词表 `path2/GLOSSARY.md:33`（11-16 会话执笔、记为用户确认的意思）",
     "机构或主力在高位把手里的筹码卖给追进来的人、获利了结。K 线上留下的痕迹不止一种：可以是单根高位放量、收阴、带长上影的 K 线，也可以是冲高之后连续几天放量急跌（如 IXHL 2025-07-24～08-01）。"),
    ("上一轮定稿文件 `next-round-step-definition.md`（会话写的落地细节）",
     "· 几天内猛跌回去算派发（作废）；一两个月慢慢磨回去算阴跌，按第 9 题照样能买（暂时利空）。\n"
     "· 一根长上影、但没吃掉多少阶跃涨幅的不算。判的是结果，不是 K 线形状。\n"
     "· 成交量先不加：传统说法里派发要放量，这次没量。等实际出现误判再考虑加。"),
    ("`path2_apps/new_step/mapping.yaml` 里 `plateau.no_dump` 的说明（会话写的，在役）",
     "机构已经派发获利（冲高后几天之内把阶跃涨幅吃掉大半，这一次之后不再买）——实际认法：最近 10 天的下跌吃掉阶跃涨幅 ≥ 七成，不看量。"),
]

CSS = """
:root{--bg:#fff;--fg:#111;--chip:#ececec;--line:#bbb}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#fff;--fg:#111}}
body{background:var(--bg);color:var(--fg);font-family:"Noto Sans CJK SC",sans-serif;max-width:1240px;margin:0 auto;padding:16px;line-height:1.6}
h1{font-size:20px} h2{font-size:17px;margin-top:28px;border-top:1px solid var(--line);padding-top:14px}
.k{font-family:ui-monospace,monospace;font-size:13px}
.q{background:var(--chip);padding:6px 10px;white-space:pre-wrap;border-radius:3px}
.who{font-family:ui-monospace,monospace;font-size:12px;border:1px solid #111;padding:0 5px;margin-right:6px}
img{max-width:100%;border:1px solid var(--line)}
table{border-collapse:collapse} td{vertical-align:top;padding:4px 8px;border-bottom:1px solid var(--line)}
"""


def main(out_dir: str) -> None:
    state = read_annotations(load_config())["state"]
    parts = [f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
             f"<title>派发出现过的地方</title><style>{CSS}</style></head><body>",
             "<h1>派发出现过的地方（票：派发的读法与清单）</h1>",
             "<p class='k'>图例：灰底 = 写反馈时 app 切的阶跃（step）；黑斜线 = 你原话里写的日期段，或会话读的那一段（标签里写明是谁的）；"
             "底部黑粗线 = 被反馈的买点日；虚线右侧浅灰 = 当天之后；K 线空心蓝 = 收涨、实心橘 = 收跌；价格是对数刻度。"
             "<br>「指哪一段」那一行是会话读的，不是你说的。只读，K 线截到训练段末日。</p>"]
    parts.append("<h2>〇、现在的读法与清单</h2><div class='q'>读法：机构把股价拉上去赚了钱，在高位卖出离场。（会话执笔、你选定）\n有一种就算：\n"
                 "1. 拉升后几天之内快速、猛烈地跌回，吃掉拉升涨幅的大半。\n2. 拉升后持续阴跌、回吐得多，没有支撑。\n"
                 "待定（分歧先不处理）：单根放量长上影；量写在哪；阶跃本身拉得久。</div>"
                 "<p class='k'>会话认法的尺子：吃掉 / 回吐的比例按价格直线算 =（峰值收盘 − 当日收盘）÷（峰值收盘 − 拉升起点前一天收盘）；"
                 "几天之内 = 峰值后 10 个交易日；大半、回吐得多 = 过半；持续 = 峰值后 15 个交易日以上；都待验证。只用当天及以前的 K 线，当天之后才出现的标后见之明。</p>")
    parts.append("<h2>一、你在反馈 note 里说派发的 8 处（按写下先后）</h2>")
    for n, (fid, seg, user_spans) in enumerate(PLACES, 1):
        sym, fb = find_feedback(state, fid)
        issue = f"（共用 issue {fb['issue']}）" if fb.get("issue") else ""
        nodes = ", ".join(fb.get("nodes") or [])
        parts.append(f"<h3>{n}. {sym} {fb['start']}～{fb['end']} <span class='k'>{fid} · {fb['target']} · nodes: {nodes}</span>{issue}</h3>")
        parts.append(f"<p><span class='who'>用户一手</span></p><div class='q'>{html.escape(fb['note'])}</div>")
        parts.append(f"<p><span class='who'>会话读的</span>指哪一段：{html.escape(seg)}</p>")
        parts.append(f"<img src='data:image/png;base64,{chart_png(sym, fb, user_spans)}'>")
        parts.append(f"<p><span class='who'>会话照清单认的</span>{html.escape(RECOG[fid])}</p>")
    parts.append("<h2>二、你在别处说过的（对话、账本、pattern 定义）</h2><table>")
    for tag, who, src, txt in MATERIALS:
        parts.append(f"<tr><td class='k'>{tag}</td><td><span class='who'>{html.escape(who)}</span><br><span class='k'>{html.escape(src)}</span></td><td><div class='q'>{html.escape(txt)}</div></td></tr>")
    parts.append("</table><h2>三、现在三处各写各的（都是会话写的）</h2><table>")
    for src, txt in SESSION_TEXTS:
        parts.append(f"<tr><td><span class='who'>会话</span><br><span class='k'>{html.escape(src)}</span></td><td><div class='q'>{html.escape(txt)}</div></td></tr>")
    parts.append("</table></body></html>")
    out = Path(out_dir) / "01-dist-places.html"
    out.write_text("\n".join(parts), encoding="utf-8")
    print(out, out.stat().st_size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
