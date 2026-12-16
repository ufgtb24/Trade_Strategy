"""重放:在标注副本上拿两份代码各跑一遍定格、各项脚本和检查,逐项比结果。

    python3 .claude/skills/annotation-round/scripts/replay.py <P> --a <代码> --b <代码> [--round <R>]... [选项]

例:
    # 同一份代码当两份跑(工具自检:应当处处一样)
    python3 .claude/skills/annotation-round/scripts/replay.py new_step --a HEAD --b HEAD
    # 修之前 / 修之后:分叉点的提交 对 修的 worktree 现在的样子(含没提交的改动)
    python3 .claude/skills/annotation-round/scripts/replay.py new_step --a <分叉点> --b /path/to/fix-worktree
    # round 文件里记了 code_version 的轮次:定格时的代码 对 现在的代码
    python3 .claude/skills/annotation-round/scripts/replay.py new_step --a round --b HEAD --round 2026-12-20-1

给谁用
------
- 修的模块自验:修之前的代码当 A、修之后的当 B,全部轮次都跑;每处「不一样」都要能由这条毛病的改动解释
  (解释不解释由修的模块判,本工具只摆事实)。
- 改格式核对(改了账本、round 文件或标注记录的存法或读法):改之前的代码当 A、改之后的当 B,不同之处逐项由格式
  变化解释。
- 上线前兜底:旧代码当 A、新代码当 B 重放旧 4 轮,旧代码在哪一轮哪一步拦下过什么,从 A 一侧的输出逐条读出来,
  新代码在同一份材料上接没接住从 B 一侧(含交还前的检查)读(--save 存下各步原始输出)。
- 不管靠模型的部分(读用户的话、挑题、判逐天、找毛病):重放只跑脚本和检查。

代码版本(--a / --b 各给一个)
----------------------------
- 一个目录:那个 git 工作目录现在的样子——它的 HEAD,加上没提交的改动(含暂存的、删掉的)和没跟踪、没被忽略的
  新文件(没跟踪的软链不带过去,报告里列出)。
- `round`:每一轮自己的 round 文件里 code_version 记的提交(定格时 skill 与会话侧代码所在的提交,两份不同就拒);
  round 文件没有 code_version 的轮次(旧 4 轮)拒。当时工作目录里有没提交的工具代码(skill 目录、path2_web/、
  path2/、path2_apps/ 下除 mapping.yaml 外)时照提交号取、报告里列出那几个文件:取回的代码和当时不完全一样。
- 其余:git 修订(提交号、分支、HEAD 等),在运行本命令的当前目录所在的仓库里解析——在修的 worktree 里写 HEAD
  就是那个 worktree 的 HEAD;当前目录不在 git 仓库里时在源仓库里解析。报告开头写出每边实际用的提交号。
两份解析成同一个提交也各用各的临时 checkout。定格脚本没有 `--annotation-dir` 的代码,拒:重放一律让定格读副本。

每一轮怎么做副本(在临时 checkout 里,不碰源仓库)
-----------------------------------------------
- 临时 checkout:源仓库的 `git clone --shared` 放在临时目录(默认 ~/.cache/annotation-replay/,要和 uv 的缓存在
  同一块盘上,建运行环境才是硬链接、不占地方),各自 `uv sync` 出自己的 .venv;`datasets` 软链到源仓库那份
  (只读行情);不进 `git worktree list`。开跑前核对:path2_web、path2、path2_apps 都从这份 checkout 导入。
- 标注副本:checkout 里的 `annotations/` 是一个真目录(不是软链),只放这一轮定格时读到的批次——round 文件里新快照
  的 seen 给每台机器到第几个批次,序号不超过它的才拷;seen 里没有的机器整台不拷。拷完用这份代码的
  read_annotations 核对:副本读出的状态和真标注按 as_of=seen 读出的一模一样,不一样这一轮不跑。
- 轮次目录:checkout 里的 `outputs/annotation_rounds/<P>/` 重建,只放这一轮之前各轮的全部文件,以及 pool/、
  standardize/ 等子目录里文件名日期不晚于这一轮的;这一轮及以后的不放。
- 账本:这一轮的 `<R>.mapping-before.yaml` 逐字拷成 checkout 里这个 app 的 mapping.yaml。旧格式原样给,两份代码
  各按自己的读法读,重放不转换。
- 走完那几步要一轮走完之后的账本:取下一轮的 mapping-before.yaml(下一轮开头时的账本 = 这一轮记完账、加上两轮
  之间记的);最后一轮没有下一轮,取源仓库里这个 app 现在的 mapping.yaml,报告里写明取的是哪份。
- 会话写的东西(处理清单 .plan.md、事实核对等这一轮的其余文件、报告)取原来那一轮存下的:重放不替会话写。这一轮的
  交还记录 .handback.md、记号 .steps.yaml 与交还时存的改了几处 .changed.yaml 等到交还前的检查跑完才放进去(放早了,
  定格后的状态与检查都把这一轮当成已交还);前几轮的这几份随「这一轮之前各轮的全部文件」一起放。

跑哪几步(每轮每边依次,一步的输出给下一步用)
---------------------------------------------
  open            round_state.py --pattern <P>(定格之前的开头判断)
  pool            pool_sample.py <P>(只在带 --pool 时跑:这一版 app 还没抽过时全池跑一遍,一轮约五分钟)
  freeze          freeze.py <P> <R> --annotation-dir annotations;比:输出、round 文件(逐键)、写完快照的 mapping、
                  mapping-before
  state.frozen    round_state.py <R>
  digest          round_digest(<P>, <R>)(第 2 步的摘要)
  legacy          check.py legacy <R>
  escalation      check.py escalation <R>
  ── 放进原来那一轮的 .plan.md 等会话文件 ──
  outbound        check.py outbound <R>
  plan.before     check.py plan <R> --before-answers
  plan            check.py plan <R>
  state.planned   round_state.py <R>
  selfcheck       check.py selfcheck <R>(app 的测试、look.py 跑一只)
  features        标注里有定义的每个特征各跑一次 feature_check.py exam <特征> --pattern <P>
  report          revision_report(<P>, <R>)(对照这一边重新定格的 round 文件)
  report.original revision_report(<P>, 原来那一轮的 round 文件)(对照当时那一版 app 的买点)
  diff            version_diff.py <R>(这一版变了什么,改版报告里留下来的几样;对照这一边重新定格的 round 文件)
  diff.original   version_diff.py 原来那一轮的 round 文件
  ── 换上一轮走完之后的账本,原来的报告当草稿 ──
  finish          check.py finish <R>;比:输出、存下的报告
  handback        check.py handback <R>(交还前的检查;不给交还那几句,不存 .handback.md)
  ── 没封存的,放进原来封存的报告 ──
  amend           check.py amend <R>
  state.closed    round_state.py --pattern <P>
原来那一轮没走完(交还记录 .handback.md 与旧流程的 .report.md 都没有)时,finish 及以后跳过。旧 4 轮的交还前检查(handback)只有新代码那一边跑得了,
旧代码那一边是用法错,算「不一样」;它在旧材料上报出的就是新代码在这几轮会拦下的,上线前兜底从 B 一侧逐条读。后续 skill 改了这些命令(删掉某步、换子命令),在下面
STEPS 与 _run_round 里同步改;一边有、一边没有的步骤照常跑,没有的那边报错,算「不一样」。处理清单与改版报告
那几步(legacy、escalation、outbound、plan.before、plan、report、report.original、finish、amend)的命令已删,
留着是为了一边是旧代码时照跑、和新代码的 diff 那两步对着看。

不跑的:ledger.py 的各个写命令与两个写定义脚本(要会话当场给的内容,重放给不出;它们的读法由上面各步覆盖)、
look.py / giveback.py / cutoff_chart.py 的测量(参数由会话当场定;selfcheck 里跑一次 look.py)。

怎么比
------
- 每步比「退出码 + 输出(stdout 与 stderr)+ 这一步产出的文件」。比之前只做几样替换,报告开头逐条列出:两边
  checkout 的根目录写成 <checkout>,临时目录写成 <tmp>,源仓库写成 <source>,今天的日期写成 <today>(今天的时刻,
  本地或 UTC 的,写成 <today>T<time>:round 文件的 backlog.at 这类两边各记跑的那一秒),
  pytest 的耗时写成 <t>s;round 文件去掉 code_version(两边本来就不同,列在报告开头)、snapshot.at 同样换成
  <today>。两边都带 PYTHONHASHSEED=0。
- 三种结果:「一样」;「一样(两边都没走到实质内容)」——两边都报错、都拒(读不出、定格没做成、用法错、异常栈),
  这一步对这一轮没有检验力,列出来免得把它当成核过;「不一样」——列出哪一轮、哪一步、哪一项,round 文件按键
  路径列前后两个值,其余按行给差异。
- 每轮开头另记副本核对:副本读出的标注是否和真标注 as_of 一致、重放定格读到的快照(seen、样本)是否和原来那一轮
  一样。

护栏
----
- 开跑前、跑完后各记一次源仓库的真标注目录、这个 pattern 的轮次目录(文件名、大小、修改时刻)和
  `git status --porcelain`。真标注里已有的文件变了或没了,以 2 退出并写明:标注只追加批次、从不改已有的,这种
  变化不会是别人正常写出来的。多出来的批次、轮次目录的变化、工作区状态的变化在报告开头逐个列出、不改退出码:
  重放不写这几处,用户同时在页面上标、或同时开着一轮(§5.6 允许修的运行没跑完他就开新一轮)都会写它们,
  要不要因此作废这次结果由调用方看着列表判。datasets 是软链到源仓库的只读行情,不另记。
- 每次跑步骤前确认 checkout 里的 annotations 是真目录、不在源仓库里。脚本按自己所在的 checkout 解析标注目录、
  轮次目录与 mapping,碰不到源仓库。
- 临时目录跑完删掉(--keep 留下,报告末尾写位置)。

数空档(spec §5.8)
-----------------
旧轮次里从没出现过的那种记录,代码怎么改重放都报「一样」:处理它的代码每轮照跑,只是读到的是空的。所以每轮每边
摆好副本之后、跑定格之前,在 checkout 里用那份代码的 path2_web/annotation/record_kinds.py 数一遍这一轮重放实际
读到的材料:标注副本,和这一轮用到的账本(这一轮的 mapping-before;原来那一轮走完了的,再加走完那几步用的那份)。
种类与取值照那份代码的格式定义取、各轮照它自己存的格式数(record_kinds 的模块说明)。各轮相加,一条都没有的
列为空档,报告末尾「空档」一节列出;node 改名在新格式里数不出来,那一节固定列一条「重放核不了」。
- 两边各数各的:两边都数得了,空档取并集(一边是 0 的就列),两边条数对不上的种类另列一行——格式定义或读法改了,
  这本身就是要解释的不同;一边的代码没有 record_kinds(本节之前的旧代码)就只用另一边,写明;两边都没有写明数不了。
- 名字提示(只作提示,不当判据):空档里每种记录配上代码处理它时多半会用到的字(取值本身,如 upheld;没有取值的用
  种类名),B 相对 A 改了的工具代码行里出现这些字的,在那一条后面标「改动的行里出现了 …」。碰没碰到由审查的人拿着
  空档清单自己核。
- 不改各步的结果、不改退出码;--brief 照样列(空档只有种类与条数,没有他的原话)。

输出与退出码
------------
报告(Markdown)打到标准输出:开头是两份代码、替换规则、护栏结果、耗时,接着逐轮一张表(每步一样 / 不一样 /
跳过),再逐处列「不一样」,最后是「空档」一节(各种记录的条数只写进 --out 的全文)。每处差异在标准输出最多列 --max-lines 行,--out 写一份不截断的。差异内容里有用户的
原话(反馈、账本里记的话):要提交进 git 的证据用 --brief(只列哪一轮、哪一步、哪一项和行数),全文留在临时目录。
处处一样以 0 退出;有不一样以 1 退出;拒绝、准备失败、副本核对不过或真标注已有的文件变了以 2 退出。

耗时:new_step 旧 4 轮两边并行约两分半钟(每边四轮合计约 150 秒,一轮 17～67 秒,随股票数和标注量涨;建
checkout 与运行环境几秒);带 --pool 时,这一版 app 还没抽过的轮次每轮多约五分钟(两边同时跑全池)。

只用标准库,不导入任何一份被比的代码:被比的代码都在各自的 checkout 里、用各自的 .venv 跑。
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

SKILL_REL = ".claude/skills/annotation-round"
SCRIPTS_REL = f"{SKILL_REL}/scripts"
ROUNDS_REL = "outputs/annotation_rounds"
ORIGINAL_REL = "outputs/replay-original"
TOOL_DIRS = (SKILL_REL + "/", "path2_web/", "path2/", "path2_apps/")
BATCH_RE = re.compile(r"^(?P<machine>[A-Za-z0-9_]+)-(?P<ts>\d{8}T\d{6}\.\d{3}Z)-(?P<seq>\d+)\.json$")
DATED_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")
DURATION_RE = re.compile(r"\bin \d+(?:\.\d+)?s\b")
TODAY_TIME_RE = re.compile(r"<today>T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?")   # 今天的时刻(两边跑的那一秒不同,如 backlog.at)
HOLLOW_HEADS = ("读不出", "定格没做成", "usage:", "app 跑崩了", "算不出")
STEP_TIMEOUT = 1800

# (键, 说明):报告里的步骤顺序;各步怎么跑在 _run_round
STEPS = [
    ("copy", "副本核对"),
    ("open", "开头判断(定格前)"),
    ("pool", "抽看没标过的股票"),
    ("freeze", "定格"),
    ("state.frozen", "这一轮的状态(定格后)"),
    ("digest", "摘要"),
    ("legacy", "遗留题"),
    ("escalation", "升级"),
    ("outbound", "出局清单核对"),
    ("plan.before", "处理清单漏项(出题前)"),
    ("plan", "处理清单漏项"),
    ("state.planned", "这一轮的状态(清单后)"),
    ("selfcheck", "自查"),
    ("features", "例图考题"),
    ("report", "改版报告(对重新定格的)"),
    ("report.original", "改版报告(对原来的 round 文件)"),
    ("diff", "这一版变了什么(对重新定格的)"),
    ("diff.original", "这一版变了什么(对原来的 round 文件)"),
    ("finish", "走完"),
    ("handback", "交还前的检查"),
    ("amend", "更正后的核对"),
    ("state.closed", "开头判断(走完后)"),
]
TITLES = dict(STEPS)


class Refused(Exception):
    """拒绝或准备失败:消息是原因(以 2 退出)。"""


# ───────────────────────── 小工具 ─────────────────────────
def _git(cwd, *args, check=True, input_bytes=None) -> str:
    p = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, input=input_bytes, check=False)
    if check and p.returncode != 0:
        raise Refused(f"git {' '.join(args)}(在 {cwd})失败:{p.stderr.decode(errors='replace').strip()}")
    return p.stdout.decode(errors="replace")


def _clean_env() -> dict:
    """跑另一份 checkout 的命令时用的环境:去掉 VIRTUAL_ENV、PYTHONPATH,免得借到调用方的运行环境或代码。"""
    return {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH")}


def round_key(name: str):
    """轮次名(去掉 .json 的文件名)按「日期、当天第几轮」排。"""
    date, _, n = name.rpartition("-")
    return (date, int(n)) if n.isdigit() else (name, 0)


def asof_batches(names, seen: dict) -> list[str]:
    """标注目录里这一轮定格时读到的批次文件:机器在 seen 里、序号不超过 seen 给的数。别的文件(非批次)不取。"""
    out = []
    for n in names:
        m = BATCH_RE.match(n)
        if m and m["machine"] in seen and int(m["seq"]) <= int(seen[m["machine"]]):
            out.append(n)
    return sorted(out)


def round_files(names, stem: str) -> list[str]:
    """轮次目录里属于某一轮的文件(<stem>.xxx)。"""
    return sorted(n for n in names if n.startswith(stem + "."))


def dated_until(name: str, day: str) -> bool:
    """子目录里的文件名以日期打头、且不晚于 day。"""
    m = DATED_RE.match(name)
    return bool(m) and m.group(1) <= day


def normalize(text: str, subs: list[tuple[str, str]], today: str) -> str:
    """比之前的替换:路径(长的先换)、今天的日期与今天的时刻、pytest 耗时。"""
    for old, new in sorted(subs, key=lambda x: -len(x[0])):
        if old:
            text = text.replace(old, new)
    text = text.replace(today, "<today>")
    utc_today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    text = TODAY_TIME_RE.sub("<today>T<time>", text.replace(f"{utc_today}T", "<today>T"))
    return DURATION_RE.sub("in <t>s", text)


def is_hollow(rc: Optional[int], text: str) -> bool:
    """这一步没走到实质内容:异常栈、用法错、拒绝(读不出 / 定格没做成 / app 跑崩了 / 算不出),或退出码不是 0、1。"""
    if rc is None:
        return True
    if rc not in (0, 1) or "Traceback (most recent call last)" in text:
        return True
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    return first.startswith(HOLLOW_HEADS)


def json_diff(a, b, path: str = "") -> list[tuple[str, object, object]]:
    """两个 JSON 值逐键比:[(键路径, A 的值, B 的值)];缺的一边写 <没有>。"""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b), key=str):
            p = f"{path}.{k}" if path else str(k)
            if k not in a:
                out.append((p, "<没有>", b[k]))
            elif k not in b:
                out.append((p, a[k], "<没有>"))
            else:
                out += json_diff(a[k], b[k], p)
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += json_diff(x, y, f"{path}[{i}]")
        return out
    return [] if a == b else [(path or "<整个>", a, b)]


def _short(v, n: int = 160) -> str:
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= n else s[:n] + "…"


def listing(root: Path) -> dict:
    """目录下全部文件 {相对路径: (大小, 修改时刻 ns)};不跟软链进目录。"""
    out = {}
    if not root.is_dir():
        return out
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            p = Path(dirpath) / f
            try:
                st = p.lstat()
            except FileNotFoundError:
                continue
            out[str(p.relative_to(root))] = (st.st_size, st.st_mtime_ns)
    return out


def listing_change(before: dict, after: dict) -> tuple[list[str], list[str]]:
    """(变了或没了的, 多出来的)。"""
    changed = sorted(k for k in before if after.get(k) != before[k])
    added = sorted(k for k in after if k not in before)
    return changed, added


# ───────────────────────── 代码版本与临时 checkout ─────────────────────────
@dataclass
class CodeSpec:
    """解析好的一份代码:提交号,外加(工作目录版本时)那个目录的没提交改动与新文件。"""
    label: str                    # 报告里怎么称呼它(用户给的写法)
    commit: str
    overlay_dir: Optional[Path] = None
    notes: list = field(default_factory=list)
    repo: Optional[Path] = None   # 从哪个仓库 clone(目录版本取那个目录所在的仓库;缺省是源仓库)

    @property
    def key(self) -> str:
        return self.commit[:12] + ("+wt" if self.overlay_dir else "")


def resolve_spec(spec: str, source: Path, rnd: Optional[dict], here: Optional[Path] = None) -> CodeSpec:
    """--a / --b 的写法 → CodeSpec(写法见模块说明「代码版本」)。rnd 是这一轮的 round 文件内容(spec 为 round 时用);
    here 是解析 git 修订的目录(运行本命令的当前目录;不在 git 仓库里或不给时用源仓库)。"""
    if spec == "round":
        cv = (rnd or {}).get("code_version")
        if not cv:
            raise Refused("这一轮的 round 文件没有 code_version,不能按「当时的代码」重放")
        commits = {(cv.get(k) or {}).get("commit") for k in ("skill", "session")}
        if None in commits or len(commits) != 1:
            raise Refused(f"这一轮记的提交号取不到或两份不一致:{commits}")
        commit = commits.pop()
        if not _git(source, "cat-file", "-t", commit, check=False).strip():
            raise Refused(f"源仓库里没有这一轮记的提交 {commit}(在另一台机器上定格、还没同步过来?)")
        dirty = sorted({f for k in ("skill", "session") for f in (cv.get(k) or {}).get("dirty") or []
                        if f.startswith(TOOL_DIRS) and not f.endswith("mapping.yaml")})
        notes = ([f"当时工作目录里有没提交的工具代码,按提交号取回的和当时不完全一样:{', '.join(dirty)}"]
                 if dirty else [])
        return CodeSpec("round", commit, None, notes)
    p = Path(spec).expanduser()
    if p.is_dir():
        top = Path(_git(p, "rev-parse", "--show-toplevel").strip())
        return CodeSpec(spec, _git(top, "rev-parse", "HEAD").strip(), top, repo=top)
    top = _git(here, "rev-parse", "--show-toplevel", check=False).strip() if here is not None else ""
    repo = Path(top) if top else source
    out = _git(repo, "rev-parse", "--verify", "--quiet", spec + "^{commit}", check=False).strip()
    if not out:
        raise Refused(f"认不出代码版本 {spec!r}:既不是目录、不是 round,{repo} 里也没有这个修订")
    return CodeSpec(spec, out, repo=repo)


class Checkout:
    """一份临时 checkout:shared clone + 自己的 .venv + 指向源仓库行情的 datasets 软链。"""

    def __init__(self, root: Path, spec: CodeSpec, source: Path):
        self.root, self.spec, self.source = root, spec, source
        self.python = root / ".venv" / "bin" / "python"
        self.notes = list(spec.notes)

    def build(self) -> None:
        """clone、检出、(目录版本)带上没提交的改动、链 datasets、uv sync、开跑前核对;任何一步不成就拒。"""
        common = _git(self.spec.repo or self.source, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
        r = subprocess.run(["git", "clone", "--quiet", "--shared", "--no-checkout", common, str(self.root)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise Refused(f"建临时 checkout 失败:{r.stderr.strip()}")
        _git(self.root, "checkout", "--quiet", "--detach", self.spec.commit)
        if self.spec.overlay_dir is not None:
            self._overlay(self.spec.overlay_dir)
        (self.root / "datasets").symlink_to(self.source / "datasets")
        r = subprocess.run(["uv", "sync", "--quiet"], cwd=self.root, env=_clean_env(), capture_output=True, text=True)
        if r.returncode != 0:
            raise Refused(f"{self.root} 里 uv sync 失败:{r.stderr.strip()[-2000:]}")
        self._preflight()

    def _overlay(self, wt: Path) -> None:
        """把工作目录 wt 没提交的改动(git diff HEAD)打到这份 checkout 上,再拷它没跟踪、没被忽略的新文件(软链不拷)。"""
        diff = subprocess.run(["git", "-C", str(wt), "diff", "--binary", "HEAD"], capture_output=True).stdout
        if diff.strip():
            _git(self.root, "apply", "--binary", "--whitespace=nowarn", "-", input_bytes=diff)
            self.notes.append(f"带上了 {wt} 没提交的改动")
        new = [x for x in _git(wt, "ls-files", "--others", "--exclude-standard", "-z").split("\0") if x]
        links = []
        for rel in new:
            src = wt / rel
            if src.is_symlink():
                links.append(rel)
                continue
            dst = self.root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        if new:
            self.notes.append(f"带上了 {wt} 没跟踪的新文件 {len(new) - len(links)} 个")
        if links:
            self.notes.append(f"没带过去的软链:{', '.join(links)}")

    def _preflight(self) -> None:
        """开跑前核对:path2_web、path2、path2_apps 都从这份 checkout 导入;定格脚本有 --annotation-dir。"""
        code = ("import json, path2_web, path2, path2_apps; "
                "print(json.dumps([list(m.__path__)[0] for m in (path2_web, path2, path2_apps)]))")
        exit_code, out = self.run(["-c", code])
        if exit_code != 0:
            raise Refused(f"{self.root} 里导入不了 path2_web / path2 / path2_apps:{out.strip()[-1500:]}")
        try:
            paths = json.loads(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            raise Refused(f"{self.root} 的导入核对读不出:{out.strip()[-500:]}")
        outside = [p for p in paths if not Path(p).resolve().is_relative_to(self.root.resolve())]
        if outside:
            raise Refused(f"{self.root} 里 {outside} 不是从这份 checkout 导入的,两份代码会悄悄变成一份")
        _code, out = self.run([f"{SCRIPTS_REL}/freeze.py", "--help"])
        if "--annotation-dir" not in out:
            raise Refused(f"代码 {self.spec.label}({self.spec.commit[:12]})的定格脚本没有 --annotation-dir:"
                          "重放要让定格只读标注副本,这份代码不重放")

    def run(self, args: list[str], timeout: int = STEP_TIMEOUT) -> tuple[Optional[int], str]:
        """在这份 checkout 里用它自己的 .venv 跑;返回 (退出码, stdout 加 stderr);超时退出码为 None。"""
        env = {**_clean_env(), "PYTHONHASHSEED": "0"}
        try:
            p = subprocess.run([str(self.python), *args], cwd=self.root, env=env, capture_output=True, text=True,
                               timeout=timeout)
        except subprocess.TimeoutExpired as e:
            return None, f"超时({timeout} 秒):{(e.stdout or '')}"
        out = p.stdout + (f"\n--- stderr ---\n{p.stderr}" if p.stderr.strip() else "")
        return p.returncode, out

    def guard(self) -> None:
        """这份 checkout 的标注目录必须是真目录、不在源仓库里;不是就拒(Refused)。"""
        ann = self.root / "annotations"
        if ann.is_symlink() or not ann.is_dir():
            raise Refused(f"{ann} 不是真目录(可能是指向真标注的软链),不跑")
        if ann.resolve().is_relative_to(self.source.resolve()):
            raise Refused(f"{ann} 落在源仓库里,不跑")

    def remove(self) -> None:
        """删掉这份 checkout:先解开 datasets 软链(不跟进源仓库的行情),再删目录。"""
        ds = self.root / "datasets"
        if ds.is_symlink():
            ds.unlink()
        shutil.rmtree(self.root, ignore_errors=True)


# ───────────────────────── 一轮 ─────────────────────────
@dataclass
class RoundCase:
    """源仓库里的一轮:名字、round 文件内容、前面各轮、下一轮。"""
    pattern: str
    stem: str
    data: dict
    earlier: list
    later: Optional[str]
    closed: bool             # 原来那一轮走完了:有交还记录 .handback.md,或旧流程的 .report.md

    @property
    def day(self) -> str:
        return self.stem.rpartition("-")[0]

    @property
    def seen(self) -> dict:
        return self.data["snapshot"]["seen"]


@dataclass
class StepResult:
    key: str
    rc: Optional[int] = None
    out: str = ""
    files: dict = field(default_factory=dict)      # {名字: 文本};round 文件另放在 round_json
    round_json: Optional[dict] = None
    skipped: Optional[str] = None                  # 跳过的原因
    hollow: bool = False
    seconds: float = 0.0


@dataclass
class SideRound:
    """一边一轮的全部结果。"""
    steps: dict = field(default_factory=dict)      # {键: StepResult}
    notes: list = field(default_factory=list)
    error: Optional[str] = None
    seconds: float = 0.0
    subs: list = field(default_factory=list)
    kinds: Optional[dict] = None                   # 这一轮材料里各种记录的条数(_COUNT 的输出;数空档)


def discover_rounds(source: Path, pattern: str) -> list[RoundCase]:
    """源仓库里这个 pattern 的各轮,按「日期、当天第几轮」排;每轮带上前面各轮的名字、下一轮的名字、走完了没有
    (交还记录或旧流程的报告在不在)。"""
    folder = source / ROUNDS_REL / pattern
    if not folder.is_dir():
        raise Refused(f"源仓库里没有 {pattern} 的轮次目录 {folder}")
    names = [p.name for p in folder.iterdir() if p.is_file()]
    stems = sorted((n[:-5] for n in names if n.endswith(".json")), key=round_key)
    out = []
    for i, s in enumerate(stems):
        data = json.loads((folder / f"{s}.json").read_text(encoding="utf-8"))
        out.append(RoundCase(pattern, s, data, stems[:i], stems[i + 1] if i + 1 < len(stems) else None,
                             (folder / f"{s}.handback.md").exists() or (folder / f"{s}.report.md").exists()))
    return out


def _prepare_round(co: Checkout, case: RoundCase) -> list[str]:
    """把 checkout 摆成这一轮定格之前的样子:标注副本、轮次目录、账本。返回要写进报告的说明。"""
    src_rounds = co.source / ROUNDS_REL / case.pattern
    notes = []
    ann = co.root / "annotations"
    if ann.is_symlink():
        ann.unlink()
    elif ann.exists():
        shutil.rmtree(ann)
    ann.mkdir()
    src_ann = co.source / "annotations"
    for n in asof_batches(os.listdir(src_ann), case.seen):
        shutil.copy2(src_ann / n, ann / n)
    co.guard()

    rounds = co.root / ROUNDS_REL
    shutil.rmtree(rounds, ignore_errors=True)
    shutil.rmtree(co.root / ORIGINAL_REL, ignore_errors=True)
    dst = rounds / case.pattern
    dst.mkdir(parents=True)
    top = [p.name for p in src_rounds.iterdir() if p.is_file()]
    for s in case.earlier:
        _copy_names(src_rounds, dst, round_files(top, s))
    for sub in sorted(p for p in src_rounds.iterdir() if p.is_dir()):
        for f in sorted(sub.iterdir()):
            if f.is_file() and dated_until(f.name, case.day):
                (dst / sub.name).mkdir(exist_ok=True)
                shutil.copy2(f, dst / sub.name / f.name)

    app = case.data.get("app_id")
    if app is not None:
        target = co.root / "path2_apps" / app / "mapping.yaml"
        before = src_rounds / f"{case.stem}.mapping-before.yaml"
        if not target.parent.is_dir():
            notes.append(f"这份代码里没有 app {app} 的目录")
        elif before.exists():
            shutil.copy2(before, target)
        else:
            notes.append(f"这一轮没有 {before.name},账本用这份代码自带的 mapping.yaml")
    return notes


def _copy_names(src: Path, dst: Path, names: list[str], rename: Optional[dict] = None) -> None:
    """把 src 下这几个文件拷到 dst(rename 给了的换名);src 里没有的跳过。"""
    for n in names:
        if (src / n).exists():
            shutil.copy2(src / n, dst / (rename or {}).get(n, n))


def _post_ledger(co: Checkout, case: RoundCase) -> tuple[Optional[Path], str]:
    """走完那几步用的账本:下一轮的 mapping-before,最后一轮取源仓库里这个 app 现在的 mapping.yaml。"""
    app = case.data.get("app_id")
    if app is None:
        return None, "这一轮定格时还没有 app,不换账本"
    if case.later is not None:
        p = co.source / ROUNDS_REL / case.pattern / f"{case.later}.mapping-before.yaml"
        if p.exists():
            return p, f"走完那几步的账本取 {p.name}"
    p = co.source / "path2_apps" / app / "mapping.yaml"
    return p, f"走完那几步的账本取源仓库里 {app} 现在的 mapping.yaml(这一轮之后没有下一轮的 mapping-before)"


def _run_round(co: Checkout, case: RoundCase, with_pool: bool) -> SideRound:
    """一边一轮:摆好副本,依次跑各步(步骤与次序见模块说明「跑哪几步」)。每步跑之前再核一次标注副本是真目录。"""
    res = SideRound()
    t0 = time.time()
    P, stem = case.pattern, case.stem
    R = f"{ROUNDS_REL}/{P}/{stem}.json"
    src_dir, rdir = co.source / ROUNDS_REL / P, co.root / ROUNDS_REL / P
    S = SCRIPTS_REL
    app = case.data.get("app_id")

    def step(key, args, files=()):
        co.guard()
        t = time.time()
        code, out = co.run(args)
        r = StepResult(key, code, out, seconds=time.time() - t)
        for f in files:
            p = co.root / f
            r.files[f] = p.read_text(encoding="utf-8") if p.exists() else "<没有这个文件>"
        r.hollow = is_hollow(code, out)
        res.steps[key] = r
        return r

    def skip(key, why):
        res.steps[key] = StepResult(key, skipped=why)

    try:
        res.notes += _prepare_round(co, case)
        copy = step("copy", ["-c", _COPY_CHECK, str(co.source / "annotations"), json.dumps(case.seen)])
        if copy.rc != 0 or '"same_state": true' not in copy.out:
            res.error = f"副本核对没过:{copy.out.strip()[-1500:]}"
            return res
        res.kinds = _count_kinds(co, case)
        step("open", [f"{S}/round_state.py", "--pattern", P])
        if with_pool:
            step("pool", [f"{S}/pool_sample.py", P])
        else:
            skip("pool", "没带 --pool")
        mapping_rel = f"path2_apps/{app}/mapping.yaml" if app else None
        fz = step("freeze", [f"{S}/freeze.py", P, R, "--annotation-dir", "annotations"]
                  + ([] if app else ["--no-app"]),
                  files=[f for f in (mapping_rel, f"{ROUNDS_REL}/{P}/{stem}.mapping-before.yaml") if f])
        rpath = rdir / f"{stem}.json"
        if rpath.exists():
            fz.round_json = json.loads(rpath.read_text(encoding="utf-8"))
            snap, orig = fz.round_json.get("snapshot") or {}, case.data["snapshot"]
            same = (snap.get("seen"), snap.get("samples")) == (orig.get("seen"), orig.get("samples"))
            res.notes.append("重放定格读到的快照(seen、样本)和原来那一轮" + ("一样" if same else "不一样"))
        step("state.frozen", [f"{S}/round_state.py", R])
        step("digest", ["-c", "import sys; from path2_web.annotation.revision import round_digest; "
                              "print(round_digest(sys.argv[1], sys.argv[2]))", P, R])
        step("legacy", [f"{S}/check.py", "legacy", R])
        step("escalation", [f"{S}/check.py", "escalation", R])

        mine = round_files([p.name for p in src_dir.iterdir() if p.is_file()], stem)
        later = {f"{stem}.json", f"{stem}.mapping-before.yaml", f"{stem}.report.md", f"{stem}.report.draft.md",
                 f"{stem}.after.md", f"{stem}.handback.md", f"{stem}.steps.yaml", f"{stem}.changed.yaml"}
        _copy_names(src_dir, rdir, [n for n in mine if n not in later])
        step("outbound", [f"{S}/check.py", "outbound", R])
        step("plan.before", [f"{S}/check.py", "plan", R, "--before-answers"])
        step("plan", [f"{S}/check.py", "plan", R])
        step("state.planned", [f"{S}/round_state.py", R])
        step("selfcheck", [f"{S}/check.py", "selfcheck", R])
        _features(co, case, res)
        step("report", ["-c", _REPORT, P, R])
        orig_dir = co.root / ORIGINAL_REL / P
        orig_dir.mkdir(parents=True, exist_ok=True)
        _copy_names(src_dir, orig_dir, [f"{stem}.json", f"{stem}.plan.md"])
        step("report.original", ["-c", _REPORT, P, f"{ORIGINAL_REL}/{P}/{stem}.json"])
        step("diff", [f"{S}/version_diff.py", R])
        step("diff.original", [f"{S}/version_diff.py", f"{ORIGINAL_REL}/{P}/{stem}.json"])

        if not case.closed:
            for k in ("finish", "handback", "amend", "state.closed"):
                skip(k, "原来那一轮没走完(没有交还记录,也没有旧流程的报告)")
        else:
            ledger, why = _post_ledger(co, case)
            res.notes.append(why)
            if ledger is not None and mapping_rel and (co.root / mapping_rel).parent.is_dir():
                if ledger.exists():
                    shutil.copy2(ledger, co.root / mapping_rel)
                else:
                    res.notes.append(f"{ledger} 不存在,账本不换")
            report = f"{stem}.report.md"
            _copy_names(src_dir, rdir, [report], rename={report: f"{stem}.report.draft.md"})
            fin = step("finish", [f"{S}/check.py", "finish", R], files=[f"{ROUNDS_REL}/{P}/{report}"])
            if not (rdir / report).exists():
                (rdir / f"{stem}.report.draft.md").unlink(missing_ok=True)
                _copy_names(src_dir, rdir, [report])
                fin.files["说明"] = "走完没把草稿存成报告;后面几步用原来封存的报告"
            step("handback", [f"{S}/check.py", "handback", R])
            _copy_names(src_dir, rdir, [f"{stem}.after.md", f"{stem}.handback.md", f"{stem}.steps.yaml",
                                        f"{stem}.changed.yaml"])
            step("amend", [f"{S}/check.py", "amend", R])
            step("state.closed", [f"{S}/round_state.py", "--pattern", P])
    except Refused as e:
        res.error = str(e)
    finally:
        res.seconds = time.time() - t0
    return res


def _features(co: Checkout, case: RoundCase, res: SideRound) -> None:
    """例图考题:标注里有定义的每个特征各跑一次 exam,合成一步。"""
    co.guard()
    t = time.time()
    code, out = co.run(["-c", _FEATURES])
    parts, codes, hollow = [f"特征清单(退出码 {code}):\n{out}"], [code], [is_hollow(code, out)]
    ids = []
    if code == 0:
        try:
            ids = json.loads(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            ids = []
    for fid in ids:
        c, o = co.run([f"{SCRIPTS_REL}/feature_check.py", "exam", fid, "--pattern", case.pattern])
        parts.append(f"### {fid}(退出码 {c})\n{o}")
        codes.append(c)
        hollow.append(is_hollow(c, o))
    r = StepResult("features", max((c for c in codes if c is not None), default=None), "\n".join(parts))
    r.hollow = all(hollow[1:]) if ids else True
    r.seconds = time.time() - t
    res.steps["features"] = r


_COPY_CHECK = """
import json, sys
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations
cfg = load_config()
real = dict(cfg); real["annotation_dir"] = sys.argv[1]
seen = json.loads(sys.argv[2])
a = read_annotations(cfg)
b = read_annotations(real, as_of=seen)
print(json.dumps({"same_state": a["state"] == b["state"],
                  "copy": {k: v["through"] for k, v in a["machines"].items()}}))
"""

_COUNT = """
import json, sys
try:
    from path2_web.annotation import record_kinds
except ImportError as e:
    print(json.dumps({"missing": str(e)}, ensure_ascii=False))
    raise SystemExit(0)
from path2_web.config import load_config
c = record_kinds.count_dir(load_config(), sys.argv[1:])
print(json.dumps({**c.to_json(), "names": record_kinds.names(), "uncheckable": list(record_kinds.UNCHECKABLE)},
                 ensure_ascii=False))
"""


def _count_kinds(co: "Checkout", case: RoundCase) -> dict:
    """这一轮重放读到的材料里各种记录的条数(模块说明「数空档」):标注副本,这一轮的账本(已摆成 checkout 里的
    mapping),原来那一轮走完了的再加走完那几步用的那份。返回 _COUNT 打印的那份;数不了的返回 {"missing": 原因}。"""
    app = case.data.get("app_id")
    ledgers = []
    if app is not None:
        mapping = co.root / "path2_apps" / app / "mapping.yaml"
        if mapping.exists():
            ledgers.append(str(mapping))
        if case.closed:
            post, _why = _post_ledger(co, case)
            if post is not None and post.exists():
                ledgers.append(str(post))
    co.guard()
    code, out = co.run(["-c", _COUNT, *ledgers])
    try:
        got = json.loads(out.strip().splitlines()[-1]) if code == 0 else None
    except (ValueError, IndexError):
        got = None
    return got if isinstance(got, dict) else {"missing": f"数的那一步没跑成(退出码 {code}):{out.strip()[-300:]}"}


_FEATURES = """
import json
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations
st = read_annotations(load_config())["state"]
print(json.dumps([f["id"] for f in st["features"] if (f.get("definition") or "").strip()]))
"""

_REPORT = ("import sys; from path2_web.annotation.revision import revision_report; "
           "print(revision_report(sys.argv[1], sys.argv[2]))")


# ───────────────────────── 比 ─────────────────────────
@dataclass
class Finding:
    stem: str
    key: str
    item: str
    lines: list


def _norm_round_json(d: Optional[dict], subs, today) -> Optional[dict]:
    if d is None:
        return None
    d = json.loads(normalize(json.dumps(d, ensure_ascii=False), subs, today))
    d.pop("code_version", None)
    return d


def compare_step(stem: str, key: str, a: StepResult, b: StepResult, subs_a, subs_b, today) -> tuple[str, list[Finding]]:
    """一步两边比:返回(结果, 差异)。结果是 一样 / 一样(没走到实质内容)/ 不一样 / 跳过。subs_a、subs_b 是两边
    各自的替换表(normalize 用)。"""
    if a.skipped and b.skipped:
        return "跳过", []
    found = []
    if bool(a.skipped) != bool(b.skipped):
        return "不一样", [Finding(stem, key, "跑没跑", [f"A:{a.skipped or '跑了'}", f"B:{b.skipped or '跑了'}"])]
    if a.rc != b.rc:
        found.append(Finding(stem, key, "退出码", [f"A:{a.rc}", f"B:{b.rc}"]))
    oa, ob = normalize(a.out, subs_a, today), normalize(b.out, subs_b, today)
    if oa != ob:
        found.append(Finding(stem, key, "输出", _udiff(oa, ob)))
    for name in sorted(set(a.files) | set(b.files)):
        fa = normalize(a.files.get(name, "<没有>"), subs_a, today)
        fb = normalize(b.files.get(name, "<没有>"), subs_b, today)
        if fa != fb:
            found.append(Finding(stem, key, name, _udiff(fa, fb)))
    ja, jb = _norm_round_json(a.round_json, subs_a, today), _norm_round_json(b.round_json, subs_b, today)
    if ja != jb:
        diffs = json_diff(ja, jb) if ja is not None and jb is not None else [("<整个>", ja is not None, jb is not None)]
        found.append(Finding(stem, key, "round 文件", [f"{p}: A {_short(x)} → B {_short(y)}" for p, x, y in diffs]))
    if found:
        return "不一样", found
    return ("一样(两边都没走到实质内容)" if a.hollow and b.hollow else "一样"), []


def _udiff(a: str, b: str) -> list[str]:
    return [ln.rstrip("\n") for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), "A", "B", n=1,
                                                             lineterm="")][2:]


# ───────────────────────── 主流程 ─────────────────────────
def main_worktree(start: Path) -> Path:
    """start 所在仓库的主目录(git worktree list 的第一行)。"""
    out = _git(start, "worktree", "list", "--porcelain")
    first = next((ln.split(" ", 1)[1] for ln in out.splitlines() if ln.startswith("worktree ")), None)
    if first is None:
        raise Refused(f"找不到 {start} 所在仓库的主目录")
    return Path(first)


def _guard_snapshot(source: Path, pattern: str) -> dict:
    """护栏的一次记录:源仓库真标注目录、这个 pattern 的轮次目录的文件清单,和 git status。"""
    return {"annotations": listing(source / "annotations"), "rounds": listing(source / ROUNDS_REL / pattern),
            "status": _git(source, "status", "--porcelain")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="重放:在标注副本上拿两份代码各跑一遍定格、脚本和检查,逐项比结果")
    ap.add_argument("pattern", help="标注里的 pattern 名")
    ap.add_argument("--a", required=True, help="代码 A:目录(工作目录现在的样子)/ round(这一轮记的提交号)/ git 修订")
    ap.add_argument("--b", required=True, help="代码 B,写法同 --a")
    ap.add_argument("--round", action="append", default=[], metavar="R",
                    help="只跑这一轮(轮次名或 round 文件路径,可给几次);不给就跑全部")
    ap.add_argument("--source", help="源仓库(真标注、轮次目录、行情所在);缺省是本脚本所在仓库的主目录")
    ap.add_argument("--tmp", help="临时目录放在哪(缺省 ~/.cache/annotation-replay;要和 uv 缓存同一块盘)")
    ap.add_argument("--pool", action="store_true", help="另跑抽看没标过的股票(全池跑 app,一轮约五分钟)")
    ap.add_argument("--keep", action="store_true", help="跑完不删临时目录")
    ap.add_argument("--max-lines", type=int, default=60, help="标准输出里每处差异最多列几行(缺省 60)")
    ap.add_argument("--out", help="另写一份不截断的报告到这个文件")
    ap.add_argument("--brief", action="store_true",
                    help="差异只列哪一轮、哪一步、哪一项和行数,不列内容,路径写成占位符(要进 git 的证据用它)")
    ap.add_argument("--save", help="把两边每轮每步的原始输出(替换之后)存到这个目录:<边>/<轮>/<序号>-<步>.txt")
    a = ap.parse_args(argv)
    try:
        return _replay(a)
    except Refused as e:
        print(f"重放没做成:{e}")
        return 2


@dataclass
class Outcome:
    """一次重放跑完的全部材料,交给 _report 出报告。"""
    source: Path
    rounds: list
    specs: dict                 # {(边, 轮): CodeSpec}
    results: dict               # {(边, 轮): SideRound}
    guard0: dict
    guard1: dict
    today: str
    work: Path
    seconds: float
    changed: list = field(default_factory=list)    # B 相对 A 改了的工具代码行(名字提示用,changed_tool_lines)


def _replay(a) -> int:
    """解析两份代码、逐轮在两边的临时 checkout 里跑(两边并行)、跑完删临时目录,出报告;返回退出码。"""
    t_start = time.time()
    source = Path(a.source).resolve() if a.source else main_worktree(Path(__file__).resolve().parent)
    rounds = discover_rounds(source, a.pattern)
    if a.round:
        want = {Path(r).name.removesuffix(".json") for r in a.round}
        missing = want - {r.stem for r in rounds}
        if missing:
            raise Refused(f"源仓库里没有这几轮:{', '.join(sorted(missing))}")
        rounds = [r for r in rounds if r.stem in want]
    if not rounds:
        raise Refused(f"{a.pattern} 一轮都没有")

    base = Path(a.tmp).expanduser() if a.tmp else Path.home() / ".cache" / "annotation-replay"
    base.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=dt.datetime.now().strftime("%Y%m%dT%H%M%S-"), dir=base))
    today = dt.date.today().isoformat()
    guard0 = _guard_snapshot(source, a.pattern)
    checkouts: dict = {}
    results: dict = {}
    specs: dict = {}
    try:
        for side, spec in (("A", a.a), ("B", a.b)):
            for case in rounds:
                try:
                    specs[(side, case.stem)] = resolve_spec(spec, source, case.data, here=Path.cwd())
                except Refused as e:
                    if spec != "round":
                        raise
                    results[(side, case.stem)] = SideRound(error=str(e))

        def checkout_for(side: str, cs: CodeSpec) -> Checkout:
            k = (side, cs.key)
            if k not in checkouts:
                co = Checkout(work / f"{side}-{cs.key}", cs, source)
                co.build()
                checkouts[k] = co
            return checkouts[k]

        def run_side(side: str):
            for case in rounds:
                cs = specs.get((side, case.stem))
                if cs is None:
                    continue
                try:
                    co = checkout_for(side, cs)
                except Refused as e:
                    results[(side, case.stem)] = SideRound(error=str(e))
                    continue
                r = _run_round(co, case, a.pool)
                r.subs = [(str(co.root), "<checkout>"), (str(work), "<tmp>"), (str(source), "<source>")]
                r.notes = co.notes + r.notes
                results[(side, case.stem)] = r

        with cf.ThreadPoolExecutor(max_workers=2) as ex:
            for f in [ex.submit(run_side, s) for s in ("A", "B")]:
                f.result()
    finally:
        guard1 = _guard_snapshot(source, a.pattern)
        first = {side: co for (side, _k), co in reversed(list(checkouts.items()))}
        changed = changed_tool_lines(first["A"].root, first["B"].root) if {"A", "B"} <= set(first) else []
        for co in checkouts.values():
            if not a.keep:
                co.remove()
        if not a.keep:
            shutil.rmtree(work, ignore_errors=True)

    return _report(a, Outcome(source, rounds, specs, results, guard0, guard1, today, work, time.time() - t_start,
                              changed))


def _report(a, o: Outcome) -> int:
    """出报告(格式见模块说明「输出与退出码」),打到标准输出,--out 另写一份不截断的;返回退出码。
    --brief 时差异只列位置与行数,源仓库、临时目录、目录版本的路径换成占位符。"""
    full, short = [], []

    def put(line="", cap_only=False):
        full.append(line)
        if not cap_only:
            short.append(line)

    put(f"# 重放 {a.pattern}:A = {a.a},B = {a.b}")
    put()
    put(f"源仓库 {o.source};轮次 {', '.join(r.stem for r in o.rounds)};共 {o.seconds:.0f} 秒")
    for side in ("A", "B"):
        commits = sorted({o.specs[(side, r.stem)].key for r in o.rounds if (side, r.stem) in o.specs})
        put(f"- 代码 {side}:{getattr(a, side.lower())} → 提交 {', '.join(commits) or '无'}"
            "(+wt 表示另带了那个工作目录没提交的改动与新文件)")
    put("- 比之前的替换:两边 checkout 根目录 → <checkout>;临时目录 → <tmp>;源仓库 → <source>;"
        f"今天 {o.today} → <today>,今天的时刻 → <today>T<time>;pytest 耗时 → <t>s;round 文件去掉 code_version")

    status = 0
    changed_ann, added_ann = listing_change(o.guard0["annotations"], o.guard1["annotations"])
    changed_rd, added_rd = listing_change(o.guard0["rounds"], o.guard1["rounds"])
    same_status = o.guard0["status"] == o.guard1["status"]
    put("- 护栏:真标注目录 " + ("已有的文件没变" if not changed_ann else f"**变了或没了:{', '.join(changed_ann)}**")
        + (f";期间多出来的批次 {', '.join(added_ann)}(重放不写真标注,多半是页面上新标的)" if added_ann else ";没有多出来的")
        + ";轮次目录 " + ("没变" if not (changed_rd or added_rd) else f"**变了:{', '.join(changed_rd + added_rd)}**")
        + ";源仓库 git status " + ("前后一样" if same_status else "**前后不一样**")
        + ("(重放不写轮次目录与工作区,多半是同时开着的一轮在写;要不要作废这次结果看列出的文件判)"
           if changed_rd or added_rd or not same_status else ""))
    if not same_status:
        put("  - git status 跑前:" + (o.guard0["status"].strip().replace("\n", ";") or "空")
            + ";跑后:" + (o.guard1["status"].strip().replace("\n", ";") or "空"))
    if changed_ann:
        status = 2
    put()

    findings: list[Finding] = []
    for case in o.rounds:
        res_a, res_b = o.results.get(("A", case.stem)), o.results.get(("B", case.stem))
        put(f"## {case.stem}")
        put()
        for side, r in (("A", res_a), ("B", res_b)):
            notes = (r.notes if r else []) + ([f"**没跑成:{r.error}**"] if r and r.error else [])
            put(f"- {side}({r.seconds:.0f} 秒):" + (";".join(notes) if notes else "—") if r else f"- {side}:没跑")
        if res_a is None or res_b is None or res_a.error or res_b.error:
            status = 2
            put()
            continue
        put()
        put("| 步 | 说明 | 结果 | 秒(A / B) |")
        put("|---|---|---|---|")
        for key, title in STEPS:
            step_a, step_b = res_a.steps.get(key), res_b.steps.get(key)
            if step_a is None and step_b is None:
                continue
            step_a = step_a or StepResult(key, skipped="没跑到")
            step_b = step_b or StepResult(key, skipped="没跑到")
            verdict, fs = compare_step(case.stem, key, step_a, step_b, res_a.subs, res_b.subs, o.today)
            if verdict == "跳过":
                verdict = f"跳过({step_a.skipped})"
            put(f"| `{key}` | {title} | {verdict} | {step_a.seconds:.0f} / {step_b.seconds:.0f} |")
            findings += fs
        put()
    if findings:
        status = max(status, 1)
        put("## 不一样的地方")
        put()
        for f in findings:
            head = f"### {f.stem} · `{f.key}`({TITLES.get(f.key, f.key)})· {f.item}"
            if a.brief:
                put(f"{head}:差异 {len(f.lines)} 行(--brief 不列内容)")
                continue
            put(head)
            put("```")
            for i, ln in enumerate(f.lines):
                put(ln, cap_only=i >= a.max_lines)
            if len(f.lines) > a.max_lines:
                short.append(f"…(还有 {len(f.lines) - a.max_lines} 行,--out 里有全文)")
            put("```")
            put()
    for line, cap_only in gap_section([o.results.get(("A", r.stem)) for r in o.rounds],
                                      [o.results.get(("B", r.stem)) for r in o.rounds], o.changed):
        put(line, cap_only=cap_only)
    if a.save:
        _save(Path(a.save), o.rounds, o.results, o.today)
        put("各步原始输出另存在 --save 给的目录" if a.brief else f"各步原始输出存在 {a.save}")
    put("结论:" + {0: "处处一样", 1: f"有 {len(findings)} 处不一样", 2: "没跑全或真标注已有的文件变了(见上)"}[status]
        + (f";临时目录留在 {o.work}" if a.keep else ""))
    if a.brief:
        subs = [(str(o.work), "<tmp>"), (str(o.source), "<source>")]
        subs += [(str(Path(spec).expanduser().resolve()), f"<目录 {side}>") for side, spec in (("A", a.a), ("B", a.b))
                 if Path(spec).expanduser().is_dir()]
        subs += [(spec, f"<目录 {side}>") for side, spec in (("A", a.a), ("B", a.b)) if Path(spec).expanduser().is_dir()]
        full, short = ([_mask(ln, subs) for ln in lines] for lines in (full, short))
    print("\n".join(short))
    if a.out:
        Path(a.out).write_text("\n".join(full) + "\n", encoding="utf-8")
    return status


# ───────────────────────── 空档 ─────────────────────────
@dataclass
class SideKinds:
    """一边各轮的条数相加(tally_side):totals {名字: 条数};order 是这边代码认得的名字的次序;sources {名字: {来源: 条数}};
    formats 读到的账本格式;uncheckable [(名字, 为什么)];missing 是没数到的轮次与原因;problems 是读不了的账本。"""
    totals: dict = field(default_factory=dict)
    order: list = field(default_factory=list)
    sources: dict = field(default_factory=dict)
    formats: set = field(default_factory=set)
    uncheckable: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    counted: int = 0


def tally_side(per_round: list) -> SideKinds:
    """一边各轮(SideRound 或 _COUNT 的输出 dict,没跑到的为 None)的条数相加。"""
    out = SideKinds()
    for i, r in enumerate(per_round):
        k = r.kinds if isinstance(r, SideRound) else r
        if not isinstance(k, dict) or "missing" in k:
            out.missing.append(f"第 {i + 1} 轮:" + ((k or {}).get("missing") if isinstance(k, dict) else "没数到"))
            continue
        out.counted += 1
        for n in k.get("names") or []:
            if n not in out.totals:
                out.order.append(n)
                out.totals[n] = 0
        for n, c in (k.get("counts") or {}).items():
            if n not in out.totals:
                out.order.append(n)
            out.totals[n] = out.totals.get(n, 0) + c
        for n, src in (k.get("by_source") or {}).items():
            mine = out.sources.setdefault(n, {})
            for where, c in src.items():
                mine[where] = mine.get(where, 0) + c
        out.formats |= {str(f) for f in k.get("formats") or []}
        unc = k.get("uncheckable")
        if unc and tuple(unc) not in [tuple(u) for u in out.uncheckable]:
            out.uncheckable.append(list(unc))
        out.problems += k.get("problems") or []
    return out


LEGACY_PREFIX = "旧账本 "


def gap_names(a: SideKinds, b: SideKinds) -> tuple[list, list, list]:
    """(空档的名字, 两边条数对不上的 [(名字, A, B)], 只有一边认得的名字)。数得了的边才算;空档取两边的并集,
    次序先 B 后 A。"""
    sides = [x for x in (b, a) if x.counted]
    gaps = []
    for side in sides:
        for n in side.order:
            if side.totals.get(n, 0) == 0 and n not in gaps:
                gaps.append(n)
    differ, only = [], []
    if a.counted and b.counted:
        for n in dict.fromkeys(b.order + a.order):
            if n in a.totals and n in b.totals:
                if a.totals[n] != b.totals[n]:
                    differ.append((n, a.totals[n], b.totals[n]))
            else:
                only.append(n)
    return gaps, differ, only


def _hint_token(name: str) -> Optional[str]:
    """名字提示用的字:有取值的取值本身,没有的取种类名最后一段;不到 3 个字的不提示(到处都有)。"""
    tail = name.split("=", 1)[1] if "=" in name else re.split(r"[ .]", name)[-1]
    return tail if len(tail) >= 3 else None


def _hinted(token: Optional[str], changed: list) -> bool:
    if not token:
        return False
    if token.isascii():
        pat = re.compile(rf"(?<![A-Za-z0-9]){re.escape(token)}(?![A-Za-z0-9])", re.IGNORECASE)
        return any(pat.search(ln) for ln in changed)
    return any(token in ln for ln in changed)


def gap_section(per_round_a: list, per_round_b: list, changed: list) -> list:
    """报告末尾「空档」一节:[(行, 只进 --out 全文)]。各轮相加、两边并起来(模块说明「数空档」)。"""
    a, b = tally_side(per_round_a), tally_side(per_round_b)
    lines = [("## 空档", False), ("", False)]
    if not a.counted and not b.counted:
        why = "; ".join(a.missing[:1] + b.missing[:1]) or "没有一轮跑到数的那一步"
        return lines + [(f"两边都数不了空档({why}):没有空档清单,重放报「一样」的不能当成材料里有过这些情形", False),
                        ("", False)]
    lines.append(("被重放各轮读到的材料里一条都没有的记录(两边各用自己代码的格式定义数,各轮相加):改动碰到这些"
                  "记录的处理时,重放报「一样」不算验过。", False))
    lines.append(("", False))
    gaps, differ, only = gap_names(a, b)
    legacy_seen = "legacy" in (a.formats | b.formats)
    shown = [n for n in gaps if legacy_seen or not n.startswith(LEGACY_PREFIX)]
    for n in shown:
        tok = _hint_token(n)
        lines.append((f"- {n}" + (f"(改动的行里出现了「{tok}」,只作提示)" if _hinted(tok, changed) else ""), False))
    if not legacy_seen and len(shown) < len(gaps):
        lines.append((f"- {LEGACY_PREFIX.strip()}:被重放的各轮里没有旧格式的账本,旧格式的各种记录({len(gaps) - len(shown)} 种)"
                      "全是空档", False))
    for name, why in (b.uncheckable or a.uncheckable):
        lines.append((f"- {name}:{why}", False))
    if differ:
        lines.append(("- 两边条数对不上(格式定义或读法改了,要由这条改动解释):"
                      + ";".join(f"{n} A {x} / B {y}" for n, x, y in differ), False))
    if only:
        lines.append(("- 只有一边的代码认得的种类:" + "、".join(only), False))
    for side, k in (("A", a), ("B", b)):
        if not k.counted:
            lines.append((f"- {side} 边数不了({k.missing[0] if k.missing else '没数到'}),只用另一边", False))
        elif k.missing:
            lines.append((f"- {side} 边有几轮没数到:" + ";".join(k.missing), False))
        if k.problems:
            lines.append((f"- {side} 边读不了的账本:" + ";".join(dict.fromkeys(k.problems)), False))
    lines.append(("", False))
    lines.append(("### 各种记录的条数(不是 0 的;B 边分来源)", True))
    for n in dict.fromkeys(b.order + a.order):
        x, y = a.totals.get(n), b.totals.get(n)
        if not x and not y:
            continue
        src = "、".join(f"{w} {c}" for w, c in (b.sources.get(n) or {}).items())
        lines.append((f"- {n}:A {'—' if x is None else x} / B {'—' if y is None else y}" + (f"({src})" if src else ""),
                      True))
    lines.append(("", False))
    return lines


_SKIP_PARTS = {"__pycache__", ".venv", "node_modules", ".pytest_cache"}


def changed_tool_lines(root_a: Path, root_b: Path) -> list[str]:
    """B 相对 A 改了的工具代码行(TOOL_DIRS 下的文字文件;去掉 __pycache__ 等运行产物与 app 的 mapping.yaml):
    删掉与加上的行原样,不带文件名。只给名字提示用。"""
    out = []
    for d in TOOL_DIRS:
        files = set()
        for root in (root_a, root_b):
            base = root / d
            if base.is_dir():
                files |= {p.relative_to(root) for p in base.rglob("*")
                          if p.is_file() and not (_SKIP_PARTS & set(p.parts)) and p.suffix != ".pyc"
                          and p.name != "mapping.yaml"}
        for rel in sorted(files):
            fa, fb = root_a / rel, root_b / rel
            try:
                ta = fa.read_text(encoding="utf-8") if fa.exists() else ""
                tb = fb.read_text(encoding="utf-8") if fb.exists() else ""
            except UnicodeDecodeError:
                continue
            if ta == tb:
                continue
            for ln in difflib.unified_diff(ta.splitlines(), tb.splitlines(), lineterm="", n=0):
                if ln[:1] in "+-" and not ln.startswith(("+++", "---")):
                    out.append(ln[1:])
    return out


def _mask(line: str, subs: list) -> str:
    """--brief:把路径换成占位符(长的先换)。"""
    for old, new in sorted(subs, key=lambda x: -len(x[0])):
        line = line.replace(old, new)
    return line


def _save(dst: Path, rounds, results, today) -> None:
    """--save:每边每轮每步一个文件(输出、退出码、这一步产出的文件,都做过替换)。"""
    order = {k: i for i, (k, _t) in enumerate(STEPS)}
    for side in ("A", "B"):
        for case in rounds:
            r = results.get((side, case.stem))
            if r is None:
                continue
            d = dst / side / case.stem
            d.mkdir(parents=True, exist_ok=True)
            if r.error:
                (d / "error.txt").write_text(r.error + "\n", encoding="utf-8")
            for key, st in r.steps.items():
                body = [f"退出码 {st.rc};{'跳过:' + st.skipped if st.skipped else ''}", normalize(st.out, r.subs, today)]
                for name, text in sorted(st.files.items()):
                    body += [f"===== 文件 {name} =====", normalize(text, r.subs, today)]
                if st.round_json is not None:
                    body += ["===== round 文件(去掉 code_version)=====",
                             json.dumps(_norm_round_json(st.round_json, r.subs, today), ensure_ascii=False, indent=1)]
                (d / f"{order.get(key, 99):02d}-{key}.txt").write_text("\n".join(body) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
