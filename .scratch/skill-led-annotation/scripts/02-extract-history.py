"""票 02：从 ~/.claude/history.jsonl（本机输入历史：用户在输入框里打的每一条，含斜杠命令）抽出本项目
（project 路径含 Trade_Strategy）某段日期的条目（只读）。11-22 以前的会话记录本机已不在，这是那段时间用户原话的一手来源。
不含 AskUserQuestion 的作答（那不经输入框）。代理、订阅额度等与标注无关的个人环境话题整条不抽（见 SKIP）。时间换成本机时区（EST）。
用法：python3 02-extract-history.py <起 YYYY-MM-DD> <止 YYYY-MM-DD（含）> > 输出文件"""
import json, sys, datetime, re
# 与标注无关、涉及个人环境的话题（代理、机器配置、订阅额度）整条不抽
# 只按整个话题词排，别用「代理」「节点」这类会误中「子代理」「根节点」的短词
SKIP = re.compile(r"链式代理|换节点|节点选择|额度|点数|订阅|\bisp\b|clash|ToDesk|换了一台电脑", re.I)
t0, t1 = sys.argv[1], sys.argv[2]
seen = set()
for line in open("/home/yu/.claude/history.jsonl", encoding="utf-8"):
    try:
        d = json.loads(line)
    except Exception:
        continue
    if "Trade_Strategy" not in (d.get("project") or ""):
        continue
    ts = d.get("timestamp")
    if not isinstance(ts, (int, float)):
        continue
    t = datetime.datetime.fromtimestamp(ts / 1000)
    day = t.strftime("%Y-%m-%d")
    if not (t0 <= day <= t1):
        continue
    text = (d.get("display") or "").strip()
    key = (t.strftime("%Y-%m-%d %H:%M"), text)
    if not text or key in seen or SKIP.search(text):      # 同一条在同一分钟重复记了两次的只留一条
        continue
    seen.add(key)
    pasted = d.get("pastedContents") or {}
    extra = f"  〔另有粘贴 {len(pasted)} 段〕" if pasted else ""
    proj = (d.get("project") or "").split("/")[-1]
    print(f"===== {t:%Y-%m-%d %H:%M} [{proj}]{extra}\n{text}")
