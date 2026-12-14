"""票 02：从会话记录 jsonl 里抽出用户自己打的字（只读）。

用法：python3 02-extract-user-msgs.py <输出文件> [会话记录目录 …]（不给目录就读本项目主目录那份）
规则：
- 只取 type=user、非 isMeta、非 isSidechain 的记录；
- content 为字符串，或列表里 type=text 的项；tool_result 只留两种：AskUserQuestion 的作答（标 [答题]）、
  用户拒绝工具调用时打的话（标 [拒绝时说]）；
- 斜杠命令只留「[命令 /名字] 参数」（参数是用户打的字；没参数的丢掉）；skill 展开正文（Base directory…）丢掉；
- 丢掉 harness 注入的：<command-name>/<local-command-*>/<task-notification>/
  <system-reminder>/Caveat/[Request interrupted 开头的整条；
- 也丢掉别的会话 / teammate 发来的消息与压缩续跑摘要；同一条按 (时间, 正文) 去重；
- 与标注无关的会话（见 SKIP_SID）整份不抽；
- 每条记下上一条记录的编号前 8 位（p=…）：用户回退改写一条消息再发时，新旧两条挂在同一个上一条下面，
  据此认「改了再发」；
- 每条记下 时间（UTC 换成本机时区：美东 EST，与提交记录、轮次文件名的时区相同）、会话 id 前 8 位、会话标题、正文。
"""
import json, sys, glob, os, datetime, re

SRC = "/home/yu/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy"
# 与标注无关的会话不抽（远程桌面、代理、订阅用量、模型设置、Playwright 可用性、/loop）
SKIP_SID = {"1bede489", "fe42ad3e", "fbd40eac", "dbab2b9d", "d69c7a37", "fe2cb014"}
CMD_RE = re.compile(r"<command-name>(.*?)</command-name>.*?<command-args>(.*?)</command-args>", re.S)
SKIP_PREFIX = ("Base directory for this skill","<command-name>", "<local-command", "<task-notification>",
               "<system-reminder>", "Caveat:", "[Request interrupted",
               "<command-message>", "<bash-input>", "<bash-stdout>", "<bash-stderr>",
               "<user-memory-input>", "Another Claude session sent a message",
               "This session is being continued", "<teammate-message")

def texts(content):
    if isinstance(content, str):
        return [content]
    out = []
    if isinstance(content, list):
        for it in content:
            if isinstance(it, dict) and it.get("type") == "text":
                out.append(it.get("text", ""))
    return out

def tool_result_texts(content, ask_ids):
    """AskUserQuestion 的作答、被用户拒绝时他打的话（tool_result 里），各加标记返回。"""
    out = []
    if not isinstance(content, list):
        return out
    for it in content:
        if not (isinstance(it, dict) and it.get("type") == "tool_result"):
            continue
        cc = it.get("content")
        s = cc if isinstance(cc, str) else " ".join(
            x.get("text", "") for x in cc if isinstance(x, dict)) if isinstance(cc, list) else ""
        if it.get("tool_use_id") in ask_ids:
            out.append("[答题] " + s)
        elif "the user said:" in s:
            out.append("[拒绝时说] " + s.split("the user said:", 1)[1])
    return out

def main():
    out_path = sys.argv[1]
    rows = []
    srcs = sys.argv[2:] or [SRC]
    files = sorted(f for d in srcs for f in glob.glob(os.path.join(d, "*.jsonl")))
    for f in files:
        sid = os.path.basename(f)[:8]
        if sid in SKIP_SID:
            continue
        title = ""
        recs = []
        ask_ids = set()
        for line in open(f, encoding="utf-8"):
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("type") in ("custom-title", "ai-title"):
                title = d.get("customTitle") or d.get("aiTitle") or title
            msg = d.get("message") if isinstance(d.get("message"), dict) else {}
            if d.get("type") == "assistant" and not d.get("isSidechain"):
                for it in msg.get("content") or []:
                    if isinstance(it, dict) and it.get("type") == "tool_use" and it.get("name") == "AskUserQuestion":
                        ask_ids.add(it.get("id"))
            if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
                continue
            for t in texts(msg.get("content")) + tool_result_texts(msg.get("content"), ask_ids):
                s = t.strip()
                m = CMD_RE.search(s)
                if m and m.group(2).strip():
                    s = f"[命令 {m.group(1).strip()}] " + m.group(2).strip()
                if not s or s.startswith(SKIP_PREFIX):
                    continue
                ts = d.get("timestamp", "")
                try:
                    bj = (datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                          .astimezone()).strftime("%Y-%m-%d %H:%M")
                except Exception:
                    bj = ts
                recs.append((bj, s, (d.get("parentUuid") or "-")[:8]))
        for bj, s, par in recs:
            rows.append((bj, sid, title, s, par))
    # 同一条消息在续跑 / 分叉出来的会话里会重复出现：按 (时间, 正文) 去重
    seen = set(); uniq = []
    for r in sorted(rows):
        k = (r[0], r[3])
        if k in seen:
            continue
        seen.add(k); uniq.append(r)
    rows = uniq
    with open(out_path, "w", encoding="utf-8") as o:
        for bj, sid, title, s, par in rows:
            o.write(f"===== {bj} [{sid}] p={par} {title}\n{s}\n")
    print(len(rows), "条")

if __name__ == "__main__":
    main()
