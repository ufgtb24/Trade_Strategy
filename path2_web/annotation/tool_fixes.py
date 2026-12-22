"""修好的工具修改怎样生效、怎样撤:两轮之间修好的,他回「好」才合进主目录当前检出的分支;单条不要,生效后单条撤回。

annotation-round 的会话经命令 .claude/skills/annotation-round/scripts/tool_fixes.py 调这里(开轮第 1 件事,与两轮之间
他说「这条不要」「这条不对」时)。FIX_BRANCH 是修的分支的名字;Tainted 是批次清单变了的那一批交给 brief 的形状;
status_line 是给续跑的一行事实。他不碰 git。

一条修改从修好到生效
--------------------
- 修的模块把每条毛病修成一个提交,提交说明里一整行 `Tool-Bug: <编号>`(tool_bugs.trailer_line),放在修的分支
  FIX_BRANCH 上(推到远端 REMOTE,换台机器开轮也拿得到),再把那条毛病改成 fixed、写给他看的一句话(summary)与档
  (tier)。第三档(会改变工具替他做什么、或改错了平时看不出的)不修,改成 asked、summary 写成题干。
- 开轮时会话先跑 settle_answers(他在答题那一块对已摆的工具题的作答记下),再跑 brief:列出这一批、拼成给他看的
  一小段白话,存一份说明记录(下面「说明记录」),同时记下在等他回话(round_step.mark_waiting:页头第 2 步改成该他,
  apply 时去掉)。修的运行正在跑时,它跑起之后才改成 fixed 的还没比过批次清单,
  算还在修、这次不合(brief 的 running_since)。
- 他回话:「第 N 条不要」记成 declined(decline);第三档的题他在对话里答了的照答的记(answer)。然后跑 apply:
  把说明里列过、现在仍是 fixed、还没生效的,逐条 cherry-pick 进主目录当前检出的分支;没答的第三档摆成答题那一块里
  的题(questions.py 的 fix 题型)。只合给他看过的:说明发出后修的运行又交出的,等下一次说明。
- 「已生效」不另记,照 tool_bugs.effective_ids 认:这台机器检出的分支上有带那一行、没被撤掉的提交。cherry-pick
  出来的提交保留原说明(带那一行),所以合进来就认得出生效。

毛病记录的状态怎么读成「这一条到哪了」(只用 tool_bugs 已有的状态,不另加)
---------------------------------------------------------------------
- fixed、没生效:待合;fixed、生效:已生效;
- declined、没生效:他说不要(没合,以后也不合);declined、生效:他说不对、等撤(revert 撤);
- asked:改成问他的第三档;他在对话里答「做」记回 recorded(修的模块下一次照做,history 里有他的话),答「先不做」
  记 declined;摆到答题那一块后他在页面上答的,下一次开轮 settle_answers 照样记(选 a 做 / b 先不做;点「不问了」算先不做;
  「先放着」不动);
- recorded、只修不了过一次的 unfixable:还在修(开头说明里数进「上次记的 N 条还在修」);
- unfixable(每修不了一次)、unfounded:开头说明里一句带过(修的模块写的那句,没写就用它写的原因),同一状态说过一次
  不再说。

什么时候合、什么时候撤
----------------------
两轮之间随时,不用先开轮。有开着的轮时只合、只撤只改页面的(page_only:提交改的文件全在页面那一边),动到会话的规则、脚本、
后端的留到交还之后:一轮前后按两套规矩做,题照旧规矩出、交还照新规矩查,改前改后的对比也分不清是 app 变了还是工具变了。
是不是只改页面照提交改的文件认,不由会话说。brief 这时也只列能合的那几条,其余一句带过、留给之后的说明;只改页面的
那条接在一条要等的后面、单独合不上时同样留下,不算修不了。
开着的轮 = 定格到交还。认法(open_rounds)在 path2_web/annotation/round_step.py,开头判断、挪出去、定格与这里共用
一处:轮次目录里任一 pattern 下有 round 文件(`<YYYY-MM-DD>-<n>.json`),同名的交还记录(.handback.md)与旧流程的报告
(.report.md)都没有,就算开着。skill 与会话侧代码各 pattern 共用,所以任一 pattern 开着都不合、不撤。

合、撤之前查(都不过就一个也不动,告诉他是什么挡着)
------------------------------------------------
- 检出的是分支(不是分离头指针),没有做到一半的合并、cherry-pick、撤回、变基;
- 暂存区是空的(git 在暂存区有改动时拒绝 cherry-pick;主目录里别的会话暂存的东西不能被卷进来);
- 这批提交要碰的文件在工作区里干净:没提交的改动、要新建的路径上已有的未跟踪文件,都算不干净,报出文件名
  (spec §5.6:防把他还没看的一轮改动卷进去或冲掉)。别的文件上没提交的改动(一轮的产物)不碍事,合完、撤完原样还在。
- 合照修的分支上提交的先后(先修的先合),撤照合进来的先后倒着来(后合的先撤):几条改同一份文字时,顺序反了会碰不上。
- 一条合不进来(冲突、合进来是空的),只退回这一条、报出原因,其余照合(spec §5.5「合不进来的不进这一批」);那条记成
  unfixable(说明写合不进来),交回修的模块照最新的工作分支重修——重修前要在修的分支上撤掉旧提交,否则新旧两个
  提交会一起被挑出来再碰一次;
  退回用 `git cherry-pick --abort` / `git revert --abort` 与 `git reset --keep`,不 stash、不 reset --hard。
- 合完、撤完再用 effective_ids 核一遍:生效的编号恰好多了(少了)这几条。

撤回
----
对他说不对、记成 declined 的那条:把它在这台机器检出的分支上没被撤掉的提交(cherry-pick 出来的那个,不是修的分支上
的原提交)逐个 `git revert --no-edit`,新的在前;说明里留着「This reverts commit <完整提交号>」,effective_ids 据此认
成不生效。一个提交说明里带两个以上编号的不合也不撤(撤一条会连带别的),报出来。

开头说明(brief)
---------------
读毛病记录里修的模块写的那一句话与档,拼成给他看的一小段白话(从短,spec D7):
- 修好了、待合的:他上次指出的(said)、上一轮挪到下一轮的(moved_out 里挪出去了的;没挪、带 deferral 的说成「又出了
  毛病、改成问你的那一处」,_lead)、开轮时数出来的(counted)各一行;档为 notice(会动他已有东西)的单列一段,summary
  里写会变什么、带改前改后的例子;他没见过的(_unseen:找毛病代理找的 spotted,会话绕过去照常做了的——moved_out 里
  没挪、不带 deferral)、档为 direct 的合成一句「另修了 N 处内部问题」。带编号的行他可以说「第 N 条不要」。
- 要他定的(asked):每条一行题,选项固定「做 / 先不做」;推荐照修的模块的看法(spec §5.4):缺省推荐做,毛病记录带
  recommend_later 的推荐先不做、那句为什么跟在题后(_asked_line)。他没在对话里答的摆进答题那一块,推荐项照样标推荐
  (题的 recommendation 取 a 或 b,页面把推荐项排第一)。那句为什么和题干一样过内部词检查。
- 没修好的(unfixable)、查下来不是毛病的(unfounded):他见过的各一行带过;他没见过的修不了合成一句,不是毛病不说
  (他没见过、什么也没改)。
- 修的运行前后真标注批次清单变了的那一批(Tainted,起修的运行比出来交给 brief):运行前就有的批次改了或没了,单列是
  哪几批(哪台机器、几点存的),这一批修改不合,要不要照运行前的样子恢复由他定(多出来的批次不算,起修的运行不报)。
- 还没修完的(recorded、只修不了过一次的 unfixable 里这次没单说、也没生效的,正在跑的运行里刚修好的):一句「上次记的 N 条
  还在修」,修好了下次开轮再说,这一轮照旧版走。
- declined 的不在说明里(他自己说的);已生效的不再说。
整段过内部词检查(path2_web/annotation/internal_words.py,pattern 名与 node 名放过);毛病编号、说明编号只出现在给
会话看的对照里。查到内部词的那一条是修的模块写错了,不进这一次说明(Brief.unclean;这就是把它挪出这一次),由这里
记一条毛病(来源 counted,键「开头说明里的一句 <毛病编号>」,还没修完时不重记),其余照常发——会话不替修的模块改它写
的话(spec §5.4:修什么、怎么修全在修的模块里)。这时没有开着的轮,挪出去的命令(move_out.py)用不上。缺一句话的:他说的
用他的原话兜底,其余的待合并进「内部问题」,notice / asked 缺一句话的不进(没法告诉他会变什么、问什么),报给会话。

认法只写一处(开头说明与 GET /progress 的两个数、两份清单)
-------------------------------------------------------
一条这次列不列进说明、待合的要合哪些提交、算不算还在修,只在 standing 里认:只读毛病记录、说明记录、交来的批次清单
与本机 git,不写任何东西、不取远端。brief 拿它的结果拼说明、存说明记录、记等回话、把查到内部词的那句记成毛病;
页面后端 GET /progress 顶层的 fixes 也拿它数——to_merge 是列进说明的修好的条数(合进「内部问题」那一句的也算),
fixing 是「上次记的 N 条还在修」的 N;顶层的 fix_items 是这两个数各自是哪几条(page_items)。两处各认各的,一处改了另一处没跟上,/progress 和开轮说明就说两样(同 round_step.py
的「认法只写一处」)。
- /progress 不取远端、不跑 settle_answers、不补比没跑完的修的运行:远端刚推上来的修改、他在页面上刚答的工具题、
  补比出来的批次清单,要等下一次开轮 brief 跑过才数进 /progress。
- 查内部词按 pattern 放词,/progress 的两个数不分 pattern:放过轮次目录里各 pattern 的 pattern 名与 node 名(并集)。
  给他看的那句只点了另一个 pattern 的 node 名时,两边会差这一条。

说明记录(.brief)
-----------------
毛病记录目录(tool_bugs.bug_dir)下 `<机器名>-<UTC 时刻到毫秒>.brief`(JSON),一次 brief 一份,只经本模块写;
tool_bugs.read 只认 .bug,不读它。字段:
    {schema, id, machine, created, pattern, branch,
     items: [{bug, kind: fixed | asked | unfixable | unfounded, n, commits?, state}],
     tainted: [{batches, commits}], text,
     replied: null | {at, machine, merged, not_merged: [{bug, why}], placed: {毛病编号: 题号}}}
- kind 是列进说明时那条毛病的状态(fixed 的带要合的提交 commits);n 是说明里给他看的序号(内部问题、没修好、不是毛病的为 null);state 是列进说明时那条毛病 history 最后一条的时刻;
- replied 由 apply 写:他回过话,这份说明就算说过了——之后的 brief 不再说同一状态的没修好 / 不是毛病、同几批的批次
  清单变了,已摆成题的不再问(题号记在 placed,之后的 settle_answers 读他在页面上的作答)。没回话(没跑 apply)的说明
  不算说过。
- 读时文件名不是说明编号的(含 Syncthing 冲突副本)、写坏的、编号与文件名对不上的、格式版本更新的逐个报出,其余照读。
- tainted 里的提交一直不合:之后的 brief 不管起修的运行还报不报,都把各说明记录里记下的这些提交排除在外。
- 两台机器各写各的(编号带机器名),Syncthing 同步;「说过」是对他说的,两台共用;「生效」照旧各认各的分支。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Iterable, Mapping, NamedTuple, Optional

from path2_web.annotation import internal_words, questions, round_step, tool_bugs, verbatim
from path2_web.config import MACHINE_PATTERN

SCHEMA = 1
FIX_BRANCH = "annotation-tool-fixes"     # 修的分支(spec D22 候选名);修的模块在它上面提交、推到 REMOTE
REMOTE = "origin"
BRIEF_SUFFIX = ".brief"
PAGE_DIR = "path2_web_ui/"                # 页面的代码与测试都在它下面(page_only)
PAGE_TESTS = ".test-suite-e2e"            # 页面测试的清单(scripts/e2e_suite_manifest.py 生成)
QUESTION_RANK = 5                        # 第三档摆成题时的要紧程度:不挡这一轮改 app,排在 app 的题后面(待验证)
OPTIONS = ("做：照这样改工具", "先不做：这类毛病先留着，不改工具")   # 第三档的题,a 做、b 先不做;推荐哪个见 _recommend
FETCH_TIMEOUT = 60

_EACH, _NOTICE, _INNER = "each", "notice", "inner"      # 说明里分到哪一段:单列一行 / 会动他东西的 / 合成一句内部问题
_SOURCE_LEAD = {tool_bugs.SAID: "你上次指出的", tool_bugs.MOVED_OUT: "上一轮挪到下一轮的那一处",
                tool_bugs.COUNTED: "开轮时数出来的"}
_DEFERRAL_LEAD = "又出了毛病、改成问你的那一处"          # moved_out 里没挪、带 deferral 的
_UNCLEAN_PLACE = "开头说明里的一句 "                        # 说明里查到内部词记成的那条毛病的键,后接毛病编号
_UNCLEAN_WORDS = "有一句给你的说明夹了内部用语，没发出来"    # 那条毛病在页面上写的话(记下的原文是写给会话看的)
_HELD = "动到会话的规则或检查"                              # 有开着的轮时先不合、先不撤的原因(给他看的话)
_BRIEF_RE = re.compile(rf"(?:{MACHINE_PATTERN})-\d{{8}}T\d{{6}}\.\d{{3}}Z")
_BATCH_RE = re.compile(rf"({MACHINE_PATTERN})-(\d{{8}}T\d{{6}}\.\d{{3}}Z)-[1-9]\d*")
_IN_PROGRESS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")


class Refused(Exception):
    """不合、不撤、不记:reasons 是每一条原因(给会话看,转述给他时说人话)。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


@dataclass(frozen=True)
class Tainted:
    """修的运行前后真标注批次清单变了的那一批(起修的运行比出来、交给 brief):batches 是运行前就有、改了或没了的批次
    (批次文件名去掉 .json),commits 是那一次运行交出的提交——这些提交一个也不合。"""
    batches: tuple
    commits: tuple


@dataclass
class Brief:
    """一次开头说明。text 发给他;lines 是给会话看的对照(序号 → 毛病编号、该跑什么);unclean 是查到内部词、没进说明的
    [(毛病编号, 查到的内部词那句)];record 是存下的说明记录(没东西要他回话时为 None)。"""
    text: str
    lines: list[str] = field(default_factory=list)
    unclean: list[tuple[str, str]] = field(default_factory=list)
    record: Optional[dict] = None


@dataclass
class Outcome:
    """apply / revert 的结果:done 是合进来(撤掉)的毛病编号,failed 是 [(毛病编号, 原因)],placed 是摆成题的
    {毛病编号: 题号},to_him 是要转告他的几句,held 是有开着的轮、这次先不动的 [(毛病编号, 原因)](状态不变,之后再说)。"""
    done: list[str] = field(default_factory=list)
    failed: list[tuple[str, str]] = field(default_factory=list)
    placed: dict = field(default_factory=dict)
    to_him: list[str] = field(default_factory=list)
    held: list[tuple[str, str]] = field(default_factory=list)


class _Listed(NamedTuple):
    """说明里列的一条:kind 是当时的状态(fixed / asked / unfixable / unfounded),words 是给他看的那句,section 是分到哪一段(_EACH / _NOTICE /
    _INNER;要他定的、没修好与不是毛病里他看得见的为 _EACH)。"""
    kind: str
    entry: dict
    words: str
    section: str


@dataclass
class Standing:
    """这一次开头说明会怎样认每一条(standing 的结果;模块说明「认法只写一处」)。listed 是会列进说明的(查到内部词的
    已拿掉),unclean 是查到内部词、没列进的 [(毛病编号, 查到的内部词那句)],commits 是待合的那几条各自要合的提交
    {毛病编号: [提交号]},tainted 是这次新说到的批次清单变了的那几批,still 是「上次记的 N 条还在修」的那几条(先后照
    _order),notes 是给会话看的「注意」几行,unreadable 是读不出的毛病记录 [(文件名, 原因)](不计数)。"""
    listed: list[_Listed]
    unclean: list[tuple[str, str]]
    commits: dict[str, list[str]]
    tainted: list[Tainted]
    still: list[dict]
    notes: list[str]
    unreadable: list[tuple[str, str]]

    @property
    def fixing(self) -> int:
        """「上次记的 N 条还在修」的 N。"""
        return len(self.still)

    @property
    def to_merge(self) -> int:
        """修好、会列进说明、等他回「好」才合的条数(内部问题那一句里的也算)。"""
        return sum(1 for x in self.listed if x.kind == tool_bugs.FIXED)


# ---------------------------------------------------------------- 开着的轮

def open_rounds(rounds_dir: Path) -> list[str]:
    """开着的轮(模块说明「什么时候合、什么时候撤」):[「<pattern>/<round 文件名>」],按 pattern、文件名排。
    认法在 path2_web/annotation/round_step.py(open_rounds),这里只换成给他看的写法。"""
    return [f"{f.parent.name}/{f.name}" for f in round_step.open_rounds(rounds_dir)]


# check: verdict
def _refuse_if_open(rounds_dir: Path, what: str) -> None:
    rounds = open_rounds(rounds_dir)
    if rounds:
        raise Refused([f"有开着的轮({'、'.join(rounds)}):这时只{what}得了只改页面的,动到规则、检查的交还之后再{what}"])


def page_only(repo: Path, shas: Iterable[str]) -> bool:
    """这几个提交是不是只改了页面(改的文件全在 PAGE_DIR 下;页面测试的清单随页面测试生成,也算)。一个文件也没改的不算。"""
    files = [f for sha in shas for f in _git(repo, "show", "--name-only", "--format=", "-z", sha).stdout.split("\0") if f.strip()]
    return bool(files) and all(f.startswith(PAGE_DIR) or f == PAGE_TESTS for f in files)


# ---------------------------------------------------------------- 修的分支上的提交

def source_refs(repo: Path) -> list[str]:
    """修的分支在这台机器上看得到的样子:本地分支与远端跟踪分支里存在的那些。"""
    out = []
    for ref in (f"refs/heads/{FIX_BRANCH}", f"refs/remotes/{REMOTE}/{FIX_BRANCH}"):
        if _git(repo, "rev-parse", "--verify", "--quiet", ref, check=False).returncode == 0:
            out.append(ref)
    return out


def fetch(repo: Path) -> Optional[str]:
    """从远端取修的分支(换台机器开轮时修的分支只在远端);没有远端、远端还没有这个分支时什么也不做。
    取不到返回一句原因,否则 None。"""
    if _git(repo, "remote", "get-url", REMOTE, check=False).returncode != 0:
        return None
    try:
        r = subprocess.run(["git", "-C", str(repo), "fetch", "--quiet", REMOTE,
                            f"+refs/heads/{FIX_BRANCH}:refs/remotes/{REMOTE}/{FIX_BRANCH}"],
                           capture_output=True, text=True, timeout=FETCH_TIMEOUT,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        return f"从 {REMOTE} 取修的分支超时({FETCH_TIMEOUT} 秒),只看本机的"
    if r.returncode != 0:
        if "couldn't find remote ref" in r.stderr:
            return None
        return f"从 {REMOTE} 取修的分支出错,只看本机的:{r.stderr.strip()}"
    return None


def pending_fixes(repo: Path, refs: Iterable[str], head: str = "HEAD") -> list[tuple[str, list[str]]]:
    """修的分支上、head 还走不到的修改提交 [(提交号, 毛病编号)],旧的在前;合并提交不算。"""
    refs = list(refs)
    if not refs:
        return []
    live = tool_bugs.live_fix_commits(repo, refs)
    order = _git(repo, "rev-list", "--reverse", "--topo-order", "--no-merges", *refs, "--not", head).stdout.split()
    return [(sha, live[sha]) for sha in order if sha in live]


# ---------------------------------------------------------------- 开头说明

def brief(repo: Path, rounds_dir: Path, pattern: str, *, machine: str, tainted: Iterable[Tainted] = (),
          running_since: Optional[dt.datetime] = None, allowed: Optional[Iterable[str]] = None,
          now: Optional[dt.datetime] = None) -> Brief:
    """给他看的那一小段(模块说明「开头说明」):开轮时,或他说「把修好的合进来」时。有开着的轮时只列只改页面的(模块说明
    「什么时候合、什么时候撤」)。修的分支取 source_refs(要先取远端的,调用方先调 fetch);
    tainted 是起修的运行报的批次清单变了的那几批;running_since 是正在跑的修的运行起的时刻(没有在跑的为 None):
    这之后才改成 fixed 的还没比过批次清单,算还在修、这次不合;allowed 是内部词检查额外放过的词(缺省 pattern 名与
    node 名)。有东西要他回话时存一份说明记录(Brief.record),并记下在等他回话(round_step.mark_waiting:开轮之后、
    定格之前页头第 2 步该他;没记开轮时不记)。他在页面上的作答先经 settle_answers 记下再调它。
    列不列、算不算还在修照 standing 认(GET /progress 顶层的两个数用同一个);这里只做写的那几件。"""
    ok_words = tuple(internal_words.allowed(pattern) if allowed is None else allowed)
    s = standing(repo, rounds_dir, tainted=tainted, running_since=running_since, allowed=ok_words)
    held = 0
    if open_rounds(rounds_dir):
        now_ok = [x for x in s.listed if x.kind == tool_bugs.FIXED and page_only(repo, s.commits[x.entry["id"]])]
        held = s.to_merge - len(now_ok)
        s = replace(s, listed=now_ok, unclean=[], tainted=[], still=[])
        head = "这几处只改页面，这一轮里就能合。页面可能会刷新、没保存的会丢，先保存，再回「好」我就合进来"
    elif _opening(rounds_dir, pattern):
        head = "两轮之间工具修好了这些，你回「好」我就合进来再开轮"
    else:
        head = "工具修好了这些，你回「好」我就合进来"
    lines = list(s.notes)
    if s.unclean:
        lines += [f"没进说明:{b} 给他看的那句{why}" for b, why in s.unclean]
        for b, why in s.unclean:
            tool_bugs.record_counted(rounds_dir, rnd=f"{pattern}/开轮前", step="开头说明", place=f"{_UNCLEAN_PLACE}{b}",
                                     text=f"修的模块写给他看的那句{why}", machine=machine, now=now)
        lines.append("这是修的模块写错了:已从这一次说明里拿掉、记成一条毛病,其余照常发;它留到修好那句之后的说明再说")
    text, numbered = _compose(s.listed, s.tainted, s.fixing, head)
    if held:
        text += f"{'另有' if text else '有'} {held} 条修好了，动到会话的规则或检查，等这一轮交还后再合。\n"
    hits = internal_words.find(text, ok_words)
    if hits:          # 拼出来的固定说法本身不该有内部词;有就是本模块的毛病
        raise RuntimeError(f"开头说明里{internal_words.describe(hits)}")
    record = None
    items = [{"bug": x.entry["id"], "kind": x.kind, "n": numbered.get(x.entry["id"]), "state": _state(x.entry),
              **({"commits": s.commits[x.entry["id"]]} if x.kind == tool_bugs.FIXED else {})} for x in s.listed]
    if items or s.tainted:
        record = _write_brief(rounds_dir, machine, now, pattern=pattern,
                              branch=tool_bugs.checked_out_branch(repo), items=items,
                              tainted=[{"batches": list(t.batches), "commits": list(t.commits)} for t in s.tainted],
                              text=text)
        lines.insert(0, f"说明记录 {record['id']}:他回话后(不要的先 decline,对话里答了的题先 answer)跑 "
                        f"apply {record['id']}")
        round_step.mark_waiting(rounds_dir, pattern, record["id"], machine=machine, now=now)   # 页头:第 2 步该他
    for x in s.listed:
        n = numbered.get(x.entry["id"])
        where = f"第 {n} 条" if n else ("内部问题" if x.section == _INNER else "带过")
        extra = f",提交 {'、'.join(c[:10] for c in s.commits[x.entry['id']])}" if x.kind == tool_bugs.FIXED else ""
        lines.append(f"{where} → {x.entry['id']}({x.kind}{extra})")
    return Brief(text=text, lines=lines, unclean=s.unclean, record=record)


def _opening(rounds_dir: Path, pattern: str) -> bool:
    """是不是正在开轮(记了开轮、还没定格);开轮记号读不出按不是算。"""
    try:
        return round_step.pending_opened(rounds_dir, pattern) is not None
    except ValueError:
        return False


def standing(repo: Path, rounds_dir: Path, *, tainted: Iterable[Tainted] = (),
             running_since: Optional[dt.datetime] = None, allowed: Iterable[str] = ()) -> Standing:
    """这一次开头说明会怎样认每一条毛病(模块说明「认法只写一处」):列不列进说明、待合的要合哪些提交、算不算还在修。
    只读毛病记录、说明记录、运行记录交来的 tainted 与本机 git(修的分支只看 source_refs 里本地已有的引用,不取远端),
    不写任何东西。tainted、running_since 同 brief;allowed 是查内部词时额外放过的词(给他看的那句查到内部词的不列)。"""
    recs, problems = read_briefs(rounds_dir)
    lines = [f"注意:说明记录读不出,当它不在:{p}" for p in problems]
    bugs = tool_bugs.read(rounds_dir)
    entries = {e["id"]: e for e in bugs.entries}
    effective = tool_bugs.effective_ids(repo, "HEAD")
    tainted = list(tainted)
    bad = {sha for t in tainted for sha in t.commits} | {sha for r in recs for t in r["tainted"] for sha in t["commits"]}
    held = {i for sha in bad for i in _ids_of(repo, sha)}        # 批次清单变了的那几次运行修的毛病
    commits: dict[str, list[str]] = {}
    for sha, ids in pending_fixes(repo, source_refs(repo)):
        if sha in bad:
            continue
        if len(ids) != 1:
            lines.append(f"注意:提交 {sha[:10]} 带了几个毛病编号({'、'.join(ids)}),不合也不撤:撤一条会连带别的")
            continue
        commits.setdefault(ids[0], []).append(sha)
    told, placed, told_batches = _told(recs)
    running = _iso(running_since) if running_since is not None else None
    listed: list[_Listed] = []
    still: list[dict] = []                                       # 还在修的;先收正在跑的运行里刚修好、还没比过批次清单的
    for e in sorted(entries.values(), key=_order):
        bug, status = e["id"], e["status"]
        if status == tool_bugs.FIXED and bug not in effective:
            if running is not None and _state(e) >= running:
                still.append(e)
                continue
            if bug not in commits:
                if bug not in held:
                    lines.append(f"注意:{bug} 标着修好了,这台机器上找不到它在修的分支上的提交(远端没取到?),这次不合")
                continue
            tier = e["tier"] or "direct"
            if tier == "question":
                lines.append(f"注意:{bug} 标着修好了,档却是要问他的那档,不合:修的模块该把它改成 asked")
                continue
            words = _summary(e)
            if tier == "notice" and not (e["summary"] or "").strip():     # 他的原话兜不了「会变什么」
                lines.append(f"注意:{bug} 会动他已有的东西,却没写给他看的一句话(会变什么),不合")
                continue
            section = _NOTICE if tier == "notice" else (_INNER if _unseen(e) or not words else _EACH)
            if section == _INNER and not _unseen(e):
                lines.append(f"注意:{bug} 没写给他看的一句话,算进「内部问题」")
            listed.append(_Listed(status, e, words, section))
        elif status == tool_bugs.ASKED and bug not in placed:
            if not _summary(e):
                lines.append(f"注意:{bug} 要问他,却没写题干(给他看的一句话),这次不问")
                continue
            listed.append(_Listed(status, e, _summary(e), _EACH))
        elif status in (tool_bugs.UNFIXABLE, tool_bugs.UNFOUNDED) and (bug, status, _state(e)) not in told:
            if status == tool_bugs.UNFOUNDED and _unseen(e):
                continue
            if _unseen(e):
                listed.append(_Listed(status, e, "", _INNER))
            else:
                words = (e["summary"] or "").strip() or (e["history"][-1]["note"] or "")
                listed.append(_Listed(status, e, words, _EACH))
        elif status == tool_bugs.DECLINED and bug in effective:
            lines.append(f"注意:{bug} 他说不对、还生效着:先跑 revert 撤掉,撤完告诉他")
    ok_words = tuple(allowed)
    unclean = [(x.entry["id"], internal_words.describe(hits)) for x in listed
               if x.words and (hits := internal_words.find(f"{x.words} {_later(x.entry)}", ok_words))]
    if unclean:
        out_ids = {b for b, _ in unclean}
        listed = [x for x in listed if x.entry["id"] not in out_ids]
    new_tainted = [t for t in tainted if not set(t.batches) <= told_batches]
    mentioned = {x.entry["id"] for x in listed if x.kind == tool_bugs.UNFIXABLE}
    still += [e for e in tool_bugs.open_entries(entries.values()) if e["id"] not in mentioned | effective]
    return Standing(listed=listed, unclean=unclean, commits=commits, tainted=new_tainted,
                    still=sorted(still, key=_order), notes=lines, unreadable=bugs.unreadable)


def page_items(s: Standing) -> dict:
    """页面流程面板 fixes 节列的那几条(GET /progress 顶层的 fix_items):{fixing: [...], to_merge: [...]},各与同名的那个数
    同数、先后照 _order(他说的在前)。一条是 {source, text, quote, cost}:
    - source:tool_bugs.SOURCES 之一;
    - text:显示的那句。还在修的是它说的事(_told_words);待合的是修的模块写给他看的 summary,没写时同还在修的;
    - quote:text 是 summary 时,它说的事(悬停里给);否则 null;
    - cost:让他多花了什么(悬停里给);记的时候没写为 null(代理找的必写,其余可不写)。
    他的原话照字面;cost、挪的原因、数出来的说明原本写给会话看,去掉里面的记录编号(internal_words.without_records)。
    毛病编号、对话记录的位置不给页面。"""
    return {"fixing": [_page_item(e) for e in s.still],
            "to_merge": [_page_item(x.entry, (x.entry["summary"] or "").strip()) for x in s.listed
                         if x.kind == tool_bugs.FIXED]}


def _page_item(e: dict, summary: str = "") -> dict:
    told = _told_words(e)
    return {"source": e["source"], "text": summary or told, "quote": told if summary else None,
            "cost": internal_words.without_records(e["cost"] or "") or None}


def _told_words(e: dict) -> str:
    """这条毛病说的事:他说的、代理找的是他的原话(几段各一行;代理找的只引了报错时用 cost),挪出来的是为什么挪,
    数出来的是脚本写的说明(其中说明里查到内部词的那种写 _UNCLEAN_WORDS)。"""
    if e["source"] == tool_bugs.COUNTED and (e["place"] or "").startswith(_UNCLEAN_PLACE):
        return _UNCLEAN_WORDS
    if e["source"] in (tool_bugs.MOVED_OUT, tool_bugs.COUNTED):      # 没挪的那种可以不带为什么挪,写它引的话
        return internal_words.without_records(e["reason"] or "\n".join(q["text"] for q in e["quotes"]))
    words = [q["text"].strip() for q in e["quotes"] if q["kind"] == verbatim.WORDS]
    return "\n".join(words) or internal_words.without_records(e["cost"] or "")


def _compose(listed: list[_Listed], tainted: list[Tainted], still: int, head: str) -> tuple[str, dict]:
    """拼给他看的那一段;head 是修好的那几条前面的一句(什么时候合)。返回 (正文, {毛病编号: 序号})。"""
    numbered: dict[str, int] = {}
    group: dict[tuple, list[_Listed]] = {}
    for x in listed:
        group.setdefault((x.kind, x.section), []).append(x)

    def numbered_line(x: _Listed, words: str) -> str:
        numbered[x.entry["id"]] = len(numbered) + 1
        return f"{numbered[x.entry['id']]}. {words}"

    def lead(x: _Listed) -> str:
        return _lead(x.entry)

    each, notice, inner = (group.get((tool_bugs.FIXED, k), []) for k in (_EACH, _NOTICE, _INNER))
    out: list[str] = []
    if each or notice or inner:
        out.append(head + ("；哪条不要，说「第几条不要」：" if each or notice else "："))
        out += [numbered_line(x, f"{lead(x)}：{x.words}") for x in each]
        if notice:
            out.append("会动你已有东西的：")
            out += [numbered_line(x, x.words) for x in notice]
        if inner:
            out.append(f"另修了 {len(inner)} 处内部问题。")
    asked = group.get((tool_bugs.ASKED, _EACH), [])
    if asked:
        out.append("要你定的（这里不答也行，会摆到答题那一块）：")
        out += [numbered_line(x, _asked_line(x.words, x.entry)) for x in asked]
    bad, bad_inner = (group.get((tool_bugs.UNFIXABLE, k), []) for k in (_EACH, _INNER))
    if bad or bad_inner:
        out.append("没修好：")
        out += [f"- {lead(x)}：{x.words}（{_again(x.entry)}）" for x in bad]
        if bad_inner:
            out.append(f"- 另有 {len(bad_inner)} 处内部问题这次没修好。")
    unfounded = group.get((tool_bugs.UNFOUNDED, _EACH), [])
    if unfounded:
        out.append("查下来不是工具的毛病：")
        out += [f"- {lead(x)}：{x.words}" for x in unfounded]
    for t in tainted:
        out.append(f"修的时候你的标注里改了或没了这几批：{_batches_said(t.batches)}。"
                   "那一次修的改动不合；要不要照运行前的样子恢复由你定。")
    if still:
        out.append(f"上次记的{'另外 ' if out else ' '}{still} 条还在修。")
    return "\n".join(out) + ("\n" if out else ""), numbered


def _again(e: dict) -> str:
    """没修好的那条以后怎样。"""
    return "下次再试" if tool_bugs.unfixable_streak(e) < tool_bugs.UNFIXABLE_TRIES else "不再自动修"


def _batches_said(batches: Iterable[str]) -> str:
    """批次清单变了的那几批,说成「哪台机器、几点存的」(批次名是内部词,不给他看)。"""
    counts: dict[str, int] = {}
    for b in batches:
        m = _BATCH_RE.fullmatch(b)
        if m:
            t = dt.datetime.strptime(m.group(2), "%Y%m%dT%H%M%S.%fZ").replace(tzinfo=dt.timezone.utc).astimezone()
            key = f"{m.group(1)} 上 {t.strftime('%m-%d %H:%M')}"
        else:
            key = "认不出时刻的"
        counts[key] = counts.get(key, 0) + 1
    return "、".join(f"{k} 存的{f' {n} 批' if n > 1 else '一批'}" for k, n in counts.items())


def _later(e: dict) -> str:
    """修的模块推荐先不做时那句为什么(毛病记录的 recommend_later);推荐做的为空。"""
    return (e.get(tool_bugs.RECOMMEND_LATER) or "").strip() if e["status"] == tool_bugs.ASKED else ""


def _recommend(e: dict) -> str:
    """第三档的题推荐哪个选项:a 做(缺省)、b 先不做(修的模块认为现在的工具对、不该改)。"""
    return "b" if _later(e) else "a"


def _asked_line(words: str, e: dict) -> str:
    """开头说明里第三档那一行:推荐的排前面,推荐先不做的把为什么跟在问号后。"""
    why = _later(e)
    return f"{words}——先不做（推荐）还是做？{why}" if why else f"{words}——做（推荐）还是先不做？"


def _asked_text(e: dict) -> str:
    """摆进答题那一块的第三档题干:推荐先不做的带上那句为什么。"""
    why = _later(e)
    return f"{_summary(e)}（{why}）" if why else _summary(e)


def _summary(e: dict) -> str:
    """给他看的那句:修的模块写的 summary;他说的没写时用他的原话兜底。"""
    if e["summary"]:
        return e["summary"].strip()
    if e["source"] == tool_bugs.SAID:
        return f"你说的「{tool_bugs.clip(e['quotes'][0]['text'], 30)}」"
    return ""


def _unseen(e: dict) -> bool:
    """他没见过这条:找毛病代理找的,或会话绕过去照常做了的(来源 moved_out、没挪、不带 deferral:他既没看到旁注,
    也没被问)。修好了、档为 direct 的不单列,合进「另修了 N 处内部问题」;修不了的合进「另有 N 处内部问题这次没修好」;
    不是毛病的不说。档为 notice 的照样单列在会动他东西的那一段(会变什么要告诉他)。"""
    return e["source"] == tool_bugs.SPOTTED or (
        e["source"] == tool_bugs.MOVED_OUT and not e["moved_out"] and not e.get("deferral"))


def _lead(e: dict) -> str:
    """说明里单列那一行的开头:按来源说出处;来源 moved_out、没挪、带 deferral 的说成改成问他的那一处(tool_bugs 模块
    说明「moved_out」)。他没见过的(_unseen)不单列,到不了这里。"""
    if e["source"] == tool_bugs.MOVED_OUT and e.get("deferral"):
        return _DEFERRAL_LEAD
    return _SOURCE_LEAD[e["source"]]


def _state(e: dict) -> str:
    return e["history"][-1]["at"]


def _order(e: dict):
    """说明里的先后照 tool_bugs.SOURCES:他说的、来源 moved_out 的(挪出去了的与没挪的两种)、代理找的、数出来的,
    同一种按编号。"""
    return (tool_bugs.SOURCES.index(e["source"]) if e["source"] in tool_bugs.SOURCES else 9, e["id"])


def _ids_of(repo: Path, sha: str) -> list[str]:
    return tool_bugs.ids_in_message(_git(repo, "log", "-1", "--format=%B", sha).stdout)


def status_line(repo: Path, rounds_dir: Path) -> str:
    """给开头判断与续跑的一行事实(不发给他):等撤几条、最近一份还没回话的说明、还在修几条。"""
    entries = tool_bugs.read(rounds_dir).entries
    effective = tool_bugs.effective_ids(repo, "HEAD")
    undo = sum(1 for e in entries if e["status"] == tool_bugs.DECLINED and e["id"] in effective)
    waiting = [r["id"] for r in read_briefs(rounds_dir)[0] if r["replied"] is None]
    parts = [f"等撤 {undo} 条(先 revert)" if undo else "没有等撤的",
             f"最近一份没回话的说明 {waiting[-1]}(他回话后 apply)" if waiting else "没有等他回话的说明",
             f"还在修 {len(tool_bugs.open_entries(entries))} 条"]
    return "工具修改:" + ";".join(parts)


# ---------------------------------------------------------------- 他回话之后:合

# check: verdict
def apply(repo: Path, rounds_dir: Path, brief_id: str, *, machine: str, now: Optional[dt.datetime] = None) -> Outcome:
    """他对说明 brief_id 回了话之后(不要的已 decline、对话里答了的题已 answer):把说明里列过、现在仍 fixed、还没生效
    的逐条合进来,没答的第三档摆成题,这份说明记成说过了,去掉这个 pattern 的等回话记号(round_step.clear_waiting:页头
    回到第 2 步该 skill)。有开着的轮时只合只改页面的,其余进 held、第三档不摆题;一条能合的也没有 → Refused。检出的
    分支变了、暂存区不空、要碰的文件不干净 → Refused,什么也不动(仍在等他)。"""
    path = _brief_path(rounds_dir, brief_id)
    rec = _load_brief(path)
    if rec["replied"] is not None:
        raise Refused([f"说明 {brief_id} 已经处理过({rec['replied']['at']});要再合,重跑 brief"])
    branch = _branch(repo)
    if branch != rec["branch"]:
        raise Refused([f"主目录检出的分支从 {rec['branch']} 换成了 {branch}:重跑 brief,让他看这个分支要合什么"])
    entries = {e["id"]: e for e in tool_bugs.read(rounds_dir).entries}
    effective = tool_bugs.effective_ids(repo, "HEAD")
    todo = [(it["bug"], it["commits"]) for it in rec["items"] if it["kind"] == tool_bugs.FIXED
            and entries.get(it["bug"], {}).get("status") == tool_bugs.FIXED and it["bug"] not in effective]
    out, mid = Outcome(), bool(open_rounds(rounds_dir))
    if mid:
        out.held = [(b, _HELD) for b, shas in todo if not page_only(repo, shas)]
        todo = [(b, shas) for b, shas in todo if page_only(repo, shas)]
        if not todo:
            _refuse_if_open(rounds_dir, "合")
    if todo:
        shas = [sha for _, xs in todo for sha in xs]
        _refuse_if_unsafe(repo, shas)
        # 照修的先后合:说明里按来源排,后修的那条可能改在先修的那条之上,先合它会碰不上
        pos = {sha: i for i, sha in enumerate(_git(repo, "rev-list", "--reverse", "--topo-order", "--no-merges",
                                                   *shas, "--not", "HEAD").stdout.split())}
        todo.sort(key=lambda t: min(pos.get(sha, len(pos)) for sha in t[1]))
    for bug, shas in todo:
        why = _pick(repo, shas)
        if why and mid:         # 多半是接在一条要等的后面:交还后照先后一起合,不算修不了
            out.held.append((bug, "单独合不上"))
        elif why:          # 合不进来的不进这一批,交回修的模块照最新的工作分支重修(否则每轮都请他批准一条合不进的)
            out.failed.append((bug, why))
            tool_bugs.update(rounds_dir, bug, machine=machine, status=tool_bugs.UNFIXABLE, now=now,
                             note=f"合进 {branch} 时{why}:照最新的工作分支重修,重修前先在修的分支上撤掉旧提交")
        else:
            out.done.append(bug)
    _check_effective(repo, effective, set(out.done), added=True)
    entries = {e["id"]: e for e in tool_bugs.read(rounds_dir).entries}
    for it in rec["items"]:
        e = entries.get(it["bug"])
        if not mid and it["kind"] == tool_bugs.ASKED and e is not None and e["status"] == tool_bugs.ASKED:
            q = questions.place(rounds_dir, rec["pattern"], {
                "type": "fix", "rank": QUESTION_RANK, "topic": f"{_local_day(now)} 开轮时问你的工具修改",
                "text": _asked_text(e), "options": list(OPTIONS), "recommendation": _recommend(e)},
                machine=machine, now=now)
            out.placed[e["id"]] = q["id"]
    rec["replied"] = {"at": _iso(now), "machine": machine, "merged": out.done,
                      "not_merged": [{"bug": b, "why": w} for b, w in out.failed + out.held], "placed": out.placed}
    _replace(path, rec)
    round_step.clear_waiting(Path(rounds_dir) / rec["pattern"])      # 他回过话了:页头回到第 2 步该 skill
    numbers = {it["bug"]: it["n"] for it in rec["items"]}
    out.to_him = [f"第 {numbers[b]} 条没合进来：{w}" if numbers.get(b) else f"有一处内部问题的修改没合进来：{w}"
                for b, w in out.failed]
    out.to_him += [f"{f'第 {numbers[b]} 条' if numbers.get(b) else '有一处内部问题的修改'}{w}，等这一轮交还后再合" for b, w in out.held]
    return out


def _pick(repo: Path, shas: list[str]) -> Optional[str]:
    """把一条毛病的几个提交依次 cherry-pick 进来;有一个进不来就退回这一条已进来的,返回原因(给他看的话)。"""
    start = _head(repo)
    for sha in shas:
        r = _git(repo, "cherry-pick", "-x", sha, check=False)
        if r.returncode != 0:
            empty = "empty" in (r.stdout + r.stderr)
            if _git_path(repo, "CHERRY_PICK_HEAD").exists():
                _git(repo, "cherry-pick", "--abort")
            _git(repo, "reset", "--keep", start)
            return "这台上已经有同样的改动" if empty else "和后来别的改动碰在同一处，合不进来"
    return None


# ---------------------------------------------------------------- 撤

# check: verdict
def revert(repo: Path, rounds_dir: Path, bug_ids: Optional[Iterable[str]] = None, *, machine: str) -> Outcome:
    """撤他说不对的:bug_ids 给了就撤这几条(每条要生效着、已记成 declined),不给就撤全部「declined、生效」的。
    有开着的轮时只撤只改页面的,其余进 held;一条能撤的也没有 → Refused。暂存区不空、要碰的文件不干净 → Refused,什么也
    不动;撤不掉的那条退回、报原因,其余照撤。"""
    _branch(repo)
    entries = {e["id"]: e for e in tool_bugs.read(rounds_dir).entries}
    effective = tool_bugs.effective_ids(repo, "HEAD")
    if bug_ids is None:
        targets = sorted(b for b in effective if entries.get(b, {}).get("status") == tool_bugs.DECLINED)
    else:
        targets, reasons = list(dict.fromkeys(bug_ids)), []
        for b in targets:
            if b not in effective:
                reasons.append(f"{b} 在这台机器检出的分支上没生效,不用撤")
            elif entries.get(b, {}).get("status") != tool_bugs.DECLINED:
                reasons.append(f"{b} 还没记成他说不对:先 decline 记下他的话,再撤")
        if reasons:
            raise Refused(reasons)
    live = tool_bugs.live_fix_commits(repo, ["HEAD"])
    order = _git(repo, "rev-list", "--topo-order", "HEAD").stdout.split()       # 新的在前
    pos = {sha: i for i, sha in enumerate(order)}
    plan, reasons = [], []
    for b in targets:
        shas = [s for s in order if b in live.get(s, ())]
        if any(len(live[s]) != 1 for s in shas):
            reasons.append(f"{b} 的提交里还带着别的毛病编号,撤它会连带别的,不撤")
        plan.append((b, shas))
    if reasons:
        raise Refused(reasons)
    plan.sort(key=lambda t: min((pos[s] for s in t[1]), default=len(pos)))     # 后合进来的先撤
    out = Outcome()
    if open_rounds(rounds_dir):
        out.held = [(b, _HELD) for b, shas in plan if not page_only(repo, shas)]
        plan = [(b, shas) for b, shas in plan if page_only(repo, shas)]
        if not plan:
            _refuse_if_open(rounds_dir, "撤")
    _refuse_if_unsafe(repo, [s for _, shas in plan for s in shas])
    for b, shas in plan:
        start = _head(repo)
        for sha in shas:
            r = _git(repo, "revert", "--no-edit", sha, check=False)
            if r.returncode != 0:
                if _git_path(repo, "REVERT_HEAD").exists():
                    _git(repo, "revert", "--abort")
                _git(repo, "reset", "--keep", start)
                out.failed.append((b, "后来别的改动动过同一处，撤不掉"))
                break
        else:
            out.done.append(b)
    _check_effective(repo, effective, set(out.done), added=False)
    for b in out.done:
        words = _summary(entries[b])
        out.to_him.append(f"你说不对的那条已撤掉：{words}" if words else "你说不对的那条修改已撤掉")
    out.to_him += [f"你说不对的那条（{_summary(entries[b]) or '一处修改'}）没撤成：{w}" for b, w in out.failed]
    out.to_him += [f"你说不对的那条（{_summary(entries[b]) or '一处修改'}）{w}，等这一轮交还后再撤" for b, w in out.held]
    return out


# ---------------------------------------------------------------- 记他的话

# check: verdict
def decline(repo: Path, rounds_dir: Path, bug_id: str, said: str, *, machine: str) -> str:
    """他说「这条不要」(还没合)或「这条不对」(已生效):记成 declined,说明里带他的原话。返回给会话的一句:还没合的
    以后不合;生效着的接着跑 revert 撤。"""
    if not (said or "").strip():
        raise Refused(["缺他的原话"])
    e = tool_bugs.get(rounds_dir, bug_id)
    if e["status"] not in (tool_bugs.FIXED, tool_bugs.ASKED):
        raise Refused([f"{bug_id} 的状态是 {e['status']},不是修好待合、已生效或要问他的,没什么可不要的"])
    on = bug_id in tool_bugs.effective_ids(repo, "HEAD")
    tool_bugs.update(rounds_dir, bug_id, machine=machine, status=tool_bugs.DECLINED,
                     note=f"他说{'这条不对' if on else '不要'}:「{said.strip()}」")
    return (f"记下:{bug_id} 他说不对,生效着——跑 revert 撤掉" if on
            else f"记下:{bug_id} 他说不要,不合")


# check: verdict
def answer(rounds_dir: Path, bug_id: str, do: bool, said: str, *, machine: str) -> str:
    """他在对话里答了第三档的题:做 → 记回 recorded(修的模块下一次照做),先不做 → declined;都带他的原话。"""
    if not (said or "").strip():
        raise Refused(["缺他的原话"])
    e = tool_bugs.get(rounds_dir, bug_id)
    if e["status"] != tool_bugs.ASKED:
        raise Refused([f"{bug_id} 的状态是 {e['status']},不是在问他的那种"])
    status = tool_bugs.RECORDED if do else tool_bugs.DECLINED
    tool_bugs.update(rounds_dir, bug_id, machine=machine, status=status,
                     note=f"他答{'做' if do else '先不做'}:「{said.strip()}」")
    return f"记下:{bug_id} 他答{'做,修的模块下一次照做' if do else '先不做'}"


def settle_answers(rounds_dir: Path, annotations: Mapping, *, machine: str,
                   now: Optional[dt.datetime] = None) -> list[tuple[str, str]]:
    """已摆成题的第三档,他在页面上答了的照答的记(模块说明「状态怎么读」asked 一条);annotations 是
    store.read_annotations 的结果。开轮时在 brief 之前调。返回 [(毛病编号, 新状态)]。"""
    _, placed, _ = _told(read_briefs(rounds_dir)[0])
    if not placed:
        return []
    entries = {e["id"]: e for e in tool_bugs.read(rounds_dir).entries}
    got = questions.answers(annotations)
    out = []
    for bug, (pattern, qid) in sorted(placed.items()):
        e = entries.get(bug)
        a = got.get((pattern, qid))
        if e is None or e["status"] != tool_bugs.ASKED or a is None:
            continue
        if a.value == "choice" and a.option in ("a", "b"):
            status, what = (tool_bugs.RECORDED, "做") if a.option == "a" else (tool_bugs.DECLINED, "先不做")
        elif a.value == "drop":
            status, what = tool_bugs.DECLINED, "不问了"
        else:
            continue
        note = f"他在答题那一块答了{what}" + (f":「{a.note}」" if a.note else "")
        tool_bugs.update(rounds_dir, bug, machine=machine, status=status, note=note, now=now)
        out.append((bug, status))
    return out


# ---------------------------------------------------------------- 说明记录

def read_briefs(rounds_dir: Path) -> tuple[list[dict], list[str]]:
    """全部说明记录(按编号排)与读不出的文件(「文件名：原因」):写坏的、文件名不是说明编号的(含 Syncthing 两台同时改
    同一份留下的冲突副本)、编号和文件名对不上的、格式版本比这份代码新的,逐个报出,不妨碍读其余的。"""
    folder = tool_bugs.bug_dir(rounds_dir)
    recs, problems = [], []
    for f in sorted(folder.iterdir()) if folder.is_dir() else []:
        if f.name.startswith(".") or not f.name.endswith(BRIEF_SUFFIX) or not f.is_file():
            continue
        stem = f.name[:-len(BRIEF_SUFFIX)]
        if not _BRIEF_RE.fullmatch(stem):
            what = "Syncthing 冲突副本(两台机器同时改了同一份)" if ".sync-conflict-" in stem else "文件名不是说明编号"
            problems.append(f"{f.name}：{what}")
            continue
        try:
            rec = _load_brief(f)
        except Refused as e:
            problems.append(f"{f.name}：{e}")
            continue
        if rec["id"] != stem:
            problems.append(f"{f.name}：编号 {rec['id']!r} 和文件名对不上")
            continue
        recs.append(rec)
    return recs, problems


def _told(recs: Iterable[dict]) -> tuple[set, dict, set]:
    """他回过话的说明里说过的:({(毛病编号, 状态, 那时的 state)}, {毛病编号: (pattern, 题号)}, {批次})。"""
    told, placed, batches = set(), {}, set()
    for rec in recs:
        if rec["replied"] is None:
            continue
        for it in rec["items"]:
            if it["kind"] in (tool_bugs.UNFIXABLE, tool_bugs.UNFOUNDED):
                told.add((it["bug"], it["kind"], it["state"]))
        for bug, qid in rec["replied"]["placed"].items():
            placed[bug] = (rec["pattern"], qid)
        for t in rec["tainted"]:
            batches.update(t["batches"])
    return told, placed, batches


def _write_brief(rounds_dir: Path, machine: str, now: Optional[dt.datetime], **fields) -> dict:
    """新写一份说明记录:先写隐藏的临时文件再硬链接成正式名;编号撞上就换下一毫秒。"""
    if not re.fullmatch(MACHINE_PATTERN, machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")
    folder = tool_bugs.bug_dir(rounds_dir)
    folder.mkdir(parents=True, exist_ok=True)
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    t = t.replace(microsecond=t.microsecond // 1000 * 1000)
    for _ in range(1000):
        rid = f"{machine}-{t.strftime('%Y%m%dT%H%M%S')}.{t.microsecond // 1000:03d}Z"
        rec = {"schema": SCHEMA, "id": rid, "machine": machine, "created": _iso(t), **fields, "replied": None}
        path = folder / f"{rid}{BRIEF_SUFFIX}"
        tmp = folder / f".{path.name}.{os.getpid()}.tmp"
        tmp.write_text(_dump(rec), encoding="utf-8")
        try:
            os.link(tmp, path)
            return rec
        except FileExistsError:
            t += dt.timedelta(milliseconds=1)
        finally:
            tmp.unlink()
    raise RuntimeError("连着 1000 个编号都被占了")


# check: verdict
def _brief_path(rounds_dir: Path, brief_id: str) -> Path:
    if not _BRIEF_RE.fullmatch(brief_id or ""):
        raise Refused([f"不是说明编号:{brief_id!r}"])
    return tool_bugs.bug_dir(rounds_dir) / f"{brief_id}{BRIEF_SUFFIX}"


_BRIEF_KEYS = ("schema", "id", "machine", "created", "pattern", "branch", "items", "tainted", "text", "replied")


# check: verdict
def _load_brief(path: Path) -> dict:
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Refused([f"没有这份说明:{path.name[:-len(BRIEF_SUFFIX)]}"]) from None
    except (OSError, ValueError) as e:
        raise Refused([f"读不出({type(e).__name__}),可能只写了一半"]) from None
    if not isinstance(rec, dict):
        raise Refused(["顶层不是对象"])
    if isinstance(rec.get("schema"), int) and rec["schema"] > SCHEMA:
        raise Refused([f"格式版本 {rec['schema']} 比这份代码认得的 {SCHEMA} 新,先更新代码再读"])
    missing = [k for k in _BRIEF_KEYS if k not in rec]
    if rec.get("schema") != SCHEMA or missing:
        raise Refused([f"格式不对:版本 {rec.get('schema')!r},缺 {missing}"])
    return rec


def _replace(path: Path, rec: dict) -> None:
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(_dump(rec), encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------- git

def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env={**os.environ, "GIT_EDITOR": "true", "GIT_TERMINAL_PROMPT": "0"})
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} 出错:{r.stderr.strip()}")
    return r


def _git_path(repo: Path, name: str) -> Path:
    p = Path(_git(repo, "rev-parse", "--git-path", name).stdout.strip())
    return p if p.is_absolute() else Path(repo) / p


def _head(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


# check: verdict
def _branch(repo: Path) -> str:
    """主目录检出的分支;分离头指针 → Refused。"""
    b = tool_bugs.checked_out_branch(repo)
    if b == "HEAD":
        raise Refused(["主目录没检出分支(分离头指针):合、撤都要落在他的工作分支上"])
    return b


# check: verdict
def _refuse_if_unsafe(repo: Path, shas: list[str]) -> None:
    """合、撤之前查(模块说明):做到一半的操作、暂存区、要碰的文件。不过 → Refused。"""
    _branch(repo)
    busy = [n for n in _IN_PROGRESS if _git_path(repo, n).exists()]
    if busy:
        raise Refused([f"主目录里有做到一半的 git 操作({'、'.join(busy)}),先收拾好再合、撤"])
    staged = _git(repo, "diff", "--cached", "--name-only").stdout.split("\n")
    staged = [s for s in staged if s]
    if staged:
        raise Refused([f"暂存区里有改动:{'、'.join(staged)}——不是这批修改的,合、撤会被它挡住或把它卷进去"])
    files: list[str] = []
    for sha in shas:
        for f in _git(repo, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", sha).stdout.split("\0"):
            if f and f not in files:
                files.append(f)
    if not files:
        return
    dirty = []
    st = _git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", *files).stdout
    for rec in st.split("\0"):
        if len(rec) > 3:
            dirty.append(rec[3:])
    if dirty:
        raise Refused([f"这批修改要碰的文件在工作区里有没提交的改动:{'、'.join(sorted(set(dirty)))}"])


def _check_effective(repo: Path, before: set, changed: set, *, added: bool) -> None:
    """合完 / 撤完核一遍:生效的编号恰好多了 / 少了 changed 这几条。对不上 → RuntimeError(本模块的毛病)。"""
    after = tool_bugs.effective_ids(repo, "HEAD")
    want = (before | changed) if added else (before - changed)
    if after != want:
        raise RuntimeError(f"合 / 撤之后生效的毛病对不上:多了 {sorted(after - want)},少了 {sorted(want - after)}")


# ---------------------------------------------------------------- 小件

def _iso(now: Optional[dt.datetime]) -> str:
    t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S") + f".{t.microsecond // 1000:03d}Z"


def _local_day(now: Optional[dt.datetime]) -> str:
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone().strftime("%m-%d")


def _dump(rec: dict) -> str:
    return json.dumps(rec, ensure_ascii=False, indent=1) + "\n"
