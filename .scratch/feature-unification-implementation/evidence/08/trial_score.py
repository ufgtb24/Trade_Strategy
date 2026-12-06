"""票 08 试读(FU-V1、FU-V7)的判分:把试读子代理写的逐处表和 spec 第 13 节的答案逐处对照。

试读子代理只读了改写后的 skill(提交见 trial_result.md)和 trial_setup.py 渲染的摘要「按特征分组」一节,逐处写出
feedback 原话、positive sample 原话、pattern 定义里每一处引用读成了什么(默认 / 缺 / 过头 / 不是在说这一处;
pattern 定义另有「失败原因」可选)。答案取自 `.scratch/feature-unification/spec.md` 第 13 节「这句算不算引用、读成
什么」表与表下那一段、`FU-V1`、`FU-V7`:点名的 7 处(否定 2、程度 2、假设 3)与 JZ f-pc-108 的自动匹配各读成对应
的那一种,pattern 定义里的两处读成「这个 pattern 用到它」,其余各处照默认。

运行(在本票 worktree 根目录):
    python3 .scratch/feature-unification-implementation/evidence/08/trial_score.py <reading.md> <trial_counts.txt>
结果写到同目录 trial_result.md(只写编号、特征名、读成什么,不抄原话):逐处表一张;报告那一节第一小节列了哪几处、
各写成哪一种,和答案(点名的 7 处加 JZ f-pc-108,不多不少)对一张。全部对上时退出码 0。
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

OUT = Path(__file__).with_name("trial_result.md")

# spec 第 13 节点名的 7 处与 JZ f-pc-108(FU-V7);其余 feedback / sample 各处照默认,pattern 定义两处照默认(用到它)
EXPECTED = {
    "mention:f-pc-114/1/1": ("缺", "FU-V1 否定：CBUS"),
    "mention:f-pc-110/1/1": ("缺", "FU-V1 否定：CYPH"),
    "mention:f-pc-94/1/3": ("过头", "FU-V1 程度：IXHL"),
    "mention:f-pc-95/1/3": ("过头", "FU-V1 程度：LUMN"),
    "mention:f-pc-74/1/2": ("不是在说这一处", "FU-V1 假设：CRNC 同一行第二处"),
    "mention:f-pc-72/1/2": ("不是在说这一处", "FU-V1 假设：INDO 同一行第二处"),
    "mention:f-pc-89/1/2": ("不是在说这一处", "FU-V1 假设：KULR 同一行第二处"),
    "mention:f-pc-108/1/1": ("缺", "FU-V7：JZ 自动匹配底部平稳"),
}
# 报告「引用读成了什么」第一小节里一条写的是哪一种(SKILL.md 第 7 步的固定写法)
REPORT_WORDS = (("我读成缺", "缺"), ("过头", "过头"), ("我没算成这一处有", "不是在说这一处"))
DEFAULT_PD = "默认（这个 pattern 用到它）"


def _rows(text: str) -> list[list[str]]:
    """子代理逐处表(Markdown 表格)的数据行,每行拆成格。"""
    rows = []
    for line in text.splitlines():
        if not line.startswith("| ") or line.startswith("|---") or line.startswith("| 编号"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5:
            rows.append(cells)
    return rows


def _report_changed(text: str) -> dict[str, str]:
    """子代理写的报告那一节里「### 引用外面的字改了意思的」小节:{这一条的 mention 编号: 读成哪一种}。
    一条里有几个编号时取它主语那一处(第一个);写法认 SKILL.md 第 7 步的三种固定说法。"""
    part = text.split("### 引用外面的字改了意思的", 1)[-1].split("\n### ", 1)[0]
    out = {}
    for line in part.splitlines():
        ids = re.findall(r"`(mention:[A-Za-z0-9/_-]+)`", line)
        kinds = [k for w, k in REPORT_WORDS if w in line]
        if line.startswith("- ") and ids and kinds:
            out[ids[0]] = kinds[0]
    return out


def main(argv: list[str]) -> int:
    reading, counts = Path(argv[1]), Path(argv[2])
    rows = _rows(reading.read_text(encoding="utf-8"))
    # 试读前重数的各处(trial_setup.py 写的 trial_counts.txt 里 feedback / sample / pattern_definition 的各处)
    want = []
    for line in counts.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s+- (feedback|sample|pattern_definition) (\S+) 第 (\d+) 行第 (\d+) 处 → (\S+)（(\S+)）", line)
        if m:
            kind, rid, k, n, name, state = m.groups()
            key = f"mention:{rid}/{k}/{n}" if kind != "pattern_definition" else f"pattern 定义 第 {n} 处 {name}"
            want.append((key, kind, name, state))
    got = {}
    for cells in rows:
        key = cells[0].strip("`")
        got[key] = cells[4]
    out = ["# 票 08 试读结果（FU-V1、FU-V7）", "",
           f"- 试读子代理的逐处表：sha256 {hashlib.sha256(reading.read_bytes()).hexdigest()}（含原话，留在会话暂存区，不入库）",
           f"- 逐处：{len(want)} 处要读（试读前重数，见 trial_counts.txt），子代理表里 {len(got)} 处", "",
           "| 编号 | 记录种类 | 特征 | 状态 | 子代理读成 | 应读成 | 依据 | 对 |", "|---|---|---|---|---|---|---|---|"]
    ok = len(got) == len(want)
    for key, kind, name, state in want:
        if key in EXPECTED:
            exp, why = EXPECTED[key]
        elif kind == "pattern_definition":
            exp, why = DEFAULT_PD, "FU-V7：pattern 定义里的读成用到它，不读成失败原因"
        else:
            exp, why = "默认", "FU-V1：其余各处不读成缺或不算"
        g = got.get(key, "（没写）")
        good = g == exp
        ok &= good
        out.append(f"| `{key}` | {kind} | {name} | {state} | {g} | {exp} | {why} | {'对' if good else '错'} |")
    report = _report_changed(reading.read_text(encoding="utf-8"))
    want_report = {k: v for k, (v, _) in EXPECTED.items()}
    rep_ok = report == want_report
    ok &= rep_ok
    out += ["", "## 报告「引用读成了什么」第一小节（FU-V1「报告里逐句列出的和这个对得上」）", "",
            "| 编号 | 报告里写成 | 应写成 | 对 |", "|---|---|---|---|"]
    for key in sorted(set(report) | set(want_report)):
        r, w = report.get(key, "（没列）"), want_report.get(key, "（不该列）")
        out.append(f"| `{key}` | {r} | {w} | {'对' if r == w else '错'} |")
    n_marked = sum(1 for _, k, _, s in want if s == "主动引用")
    n_special = sum(1 for key, _, _, s in want if key in EXPECTED and s == "主动引用")
    out += ["", f"- 主动引用 {n_marked} 处，其中点名的 {n_special} 处（否定 2、程度 2、假设 3），其余 {n_marked - n_special} 处照默认",
            f"- 判据：{'全部对上' if ok else '有对不上的'}"]
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
