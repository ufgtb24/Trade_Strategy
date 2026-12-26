"""毛病记录:标注工具本身(annotation-round skill、会话侧代码、标注页面)的毛病,所有 pattern 共用一份。

放在哪
- 主目录(git 的主工作区)的轮次目录 outputs/annotation_rounds/ 下的 DIR_NAME 子目录,一条一个 `<编号>.bug`
  文件(内容是 JSON)。轮次目录随 Syncthing 在两台机器间同步、不进 git,两台都看得到;从哪个 worktree 调用都写
  主目录这一份(main_checkout 问 git 找主目录):worktree 里没有轮次目录,写进 worktree 自己的 outputs/,另一台
  机器和别的 worktree 都看不到。
- 轮次目录下的子目录本来按 pattern 名分:DIR_NAME 以下划线打头,读各轮的代码按它跳过;扩展名不用 .json,
  还没更新代码的那台机器把它当成「改过名的 pattern 的各轮」扫时扫不到这些文件。

四种来源(source)
- said:他说的——照字面记,不核原话(他就是原话的出处);修的时候排在前面(open_entries)。
- moved_out:annotation-round 把一处挪出这一轮——带那一处的键(place)和为什么挪(reason)。只经 move_out.py 写
  (path2_web/annotation/move_out.py:键由贴旁注的地方生成——反馈、题、样本的编号或「股票 日期」,提前结束是「整轮」;
  同一处第二次被挪出去照它认)。字段 moved_out 为假的是同一种来源里这一处没挪的:会话绕过去照常做了;另带
  `deferral: true` 的是回来的那一处又出了毛病、改成问他一题(交还前的检查按它要那道题)。deferral 是可有可无的字段,
  只在为真时写;还没更新代码的那台机器读得出(不认多出的字段),只把没挪的也当成挪出去的数(多数一处)。
- spotted:翻对话记录从他的话里找出来的,每段引文带着在哪份记录的哪一行(locations)。只有旧条目是这种,现在不再写;
  维修窗口从对话里找出来的,他点了头才记,记成 said。
- counted:开轮的脚本数出来的(spec §4.5、§4.6;path2_web/annotation/backlog.py)——每轮开头数的积压数连着两轮涨、
  待办过期两轮还没做。带一个键(place,如「new_step 计数 open_questions」「new_step 待办 t-3」:同一件事还没修完时
  不重记)和脚本写的说明(quotes 里 kind 为 error 的一段:几轮各是多少、哪条待办等了几轮),不核原话。还没更新代码
  的那台机器读到它报「来源不在……」,这一条读不出、其余照读。

每条的字段
    {schema, id, source, machine, created, round, step,
     quotes: [{kind: words | error, text, locations?: [位置]}],   # 原话或报错;locations 只在 spotted 时有
     moved_out, place, reason, cost, category, status, summary, tier,
     history: [{at, machine, status, note}]}
- round、step:哪一轮哪一步(写的人自己写,如「new_step/2026-12-11-1」「第 2 步」「两轮之间」);
- cost:让他多花了什么(多问一题、多读一段、多懂一个机制);category:像哪一类;
- summary:给他看的一句话——记他说的那条时是记的哪件事,处理完换成改成了什么;tier:旧条目里才有值,新写的
  恒为 null(没有这个键,还没更新代码的那台机器读不出这一条);
- context:可有可无,记他说的那条时会话写的当时的情况——他在看什么、答案当时写没写、写在哪:事后从对话记录里看不出他
  眼前是什么。只给修的人当线索,不给他看;
- session、held、aside、window、raised:可有可无,转给维修窗口、开轮前问一次、答题完核一次时用(path2_web/annotation/fix_window.py)。session
  是在哪个对话里记的(对话编号,修的人从那段记录里读来龙去脉);held 是他因为这处毛病放下、要回来做的事,写明他要的是什么、现在存的是什么,
  了结了就去掉(update 的 held_done,原话留在 history 的说明里);aside 是先不修的时刻:他攒着的(记下时没说要修),或他说不急,
  有它就不自动交给维修窗口,他应了就去掉。时刻后面空一格可以跟缘由(如「在走 wayfinder」):有缘由的不算攒着的;window 是 {session, machine, at, waits?, since?, beyond?, tip?}:归哪台机器上的哪个维修窗口
  (对话编号)、几时交给它的,waits 取 WAITS——look 改好了等他看,answer 等他定一处,ok 改好了(要先给他看的,他也点过头了)、等着合或等开着的那一轮交还,没有这一格
  就是还没改好;since 是现在这一步从几时起:有 waits 的是几时给他看的、问他的、改好等着合的,没有 waits 的是几时起正在改它(没有这一格:还没轮到,或没记),换一步就换掉,
  旧记录没有;beyond 随 look、ok 写,为真是那一批动到页面以外(开着轮时合不进来,等着是正常的);tip 随 ok 写,是那时分支末尾的提交(以后又动过的,存着的正文就不能再用);raised 是开轮前跟他提过一次的时刻(只管 held)。还没更新代码的那台机器读得出,只是不认。旧条目里的 files 不再用;
- to_desk:可有可无,{machine, at}:他在标注对话里(或转给客服的普通对话里)说了修、转给哪台机器上的客服去安排(fix_launch.ask_desk),几时转的。交给维修窗口、先不修时去掉;客服关了、
  它还在的,照断了的算(fix_window.py 的 Board.arranging);
- by、offered:可有可无。by 是在哪种对话里记的(KINDS;认法在 fix_window.py 的 kind_of),没有的(旧条目、不是他说的那几种来源)按 marking 算;offered 是
  三个选项(现在修、先攒着、撤销)摆给他的时刻,他自己先说了的也写上(转给客服安排的 put_to_desk、说了修又改口先不修的 put_aside)。和 raised 是两件事:raised 只说开轮前提过没有,合用一个,
  问过修不修以后,他放下的事开轮前就不会再问;
- shown:可有可无,给他看这件时的正文(改了什么、现在怎样、图的链接或原文),由 window.py show、merge 写,再写一次就换成新的。维修看板上点开那一行显示的就是它:
  那条消息只在维修窗口的对话里,窗口接着改下一件,它就被顶上去了。图的链接只在出图的那台电脑上打得开;
- needs_ok:可有可无,为真是先给他看过(会改变他怎么操作的)、他还没点头:说了不对、又在改的时候也留着,window.py ok 去掉。有它就合不进;
- tickets:可有可无,{dir, machine}:一个对话做不完、拆成了实施票的(fix_window.py「大件」),dir 是主目录里的实施目录(.scratch/<名字>-implementation,
  相对主目录),machine 是在哪台上做。写上它时去掉 window;重新归维修窗口时去掉它;
- status 只取 STATUSES:recorded 记下、还没修完 → fixed 修好、合进来了 / declined 他说不要 / unfounded 不是毛病,必须带
  说明(为什么)。每次改状态在 history 末尾追加一条(时刻、机器、新状态、说明);旧条目的 history 里还有不再用的状态,照读。
- 「已生效」不存进记录:修好的改动每条毛病一个提交,提交说明里有一整行 `Tool-Bug: <编号>`(trailer_line 生成、
  ids_in_message 解析);一台机器认不认生效,看它自己的工作分支上有没有这样的提交、且没被 `git revert` 撤掉
  (effective_ids;按提交给出的是 live_fix_commits)。防:一台机器合了,另一台读到同步过来的「已生效」却还在跑旧版。
  「还没修的」都按没修完、且在这台没生效算(fix_window.py 的 Board.left):合进来的提交带了编号就算修好,不靠谁记得去
  改状态。

写与读
- 编号 = 机器名-UTC 时刻(到毫秒)。新条目先写隐藏的临时文件,再硬链接成正式名;正式名已存在就换下一毫秒,
  绝不覆盖。两台机器同时各写一条,编号带机器名,不会撞。
- 短编号(no,给他说的,写成 #63):不存,读的时候照文件名现算(short_numbers)——同一台机器的按先后排,两台错开着取(先有记录的那台 1、3、5…,
  另一台 2、4、6…;再多出一个机器名,如换了主机名,从 30001 起另取,前两台的不动)。两台离线时各记各的也不撞,后来又记、改状态、修好都不变,
  读不出的文件照样占着它的号;只有同步时同一台的后一条先到,差的那条到之前(几秒)会小一号。所以记录只增不删:删一条,同一台后面的号全变;不要的
  改成 unfounded。命令里写短编号的,先经 full_id 换成编号;提交说明里只认编号。
- 改一条:先写临时文件再原子改名替换,读的人看不到写了一半的文件。两台机器同时改同一条,Syncthing 会留一份
  冲突副本,读的时候报出来。
- 读:写坏的文件(写了一半、不是 JSON、字段不对、格式版本比这份代码新)和冲突副本逐个报进 unreadable(文件名、原因
  成对;problems 是拼成一句的;维修看板 GET /repairs 列在末尾),不妨碍读其余条目;目录里别的
  文件(隐藏的临时文件、锁文件)不管。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from path2_web.config import MACHINE_PATTERN

SCHEMA = 1
DIR_NAME = "_tool_bugs"
SUFFIX = ".bug"
TRAILER_KEY = "Tool-Bug"

WORDS, ERROR = QUOTE_KINDS = ("words", "error")            # 一段引文是他的原话还是报错
SAID, MOVED_OUT, SPOTTED, COUNTED = "said", "moved_out", "spotted", "counted"
SOURCES = (SAID, MOVED_OUT, SPOTTED, COUNTED)

RECORDED, FIXED, DECLINED, UNFOUNDED = STATUSES = ("recorded", "fixed", "declined", "unfounded")
LOOK, ANSWER, OK = WAITS = ("look", "answer", "ok")      # window.waits(模块说明)
MARKING, DESK, REPAIR, OTHER = KINDS = ("marking", "desk", "repair", "other")      # by:标注对话、客服、维修窗口、普通对话

BUG_ID = re.compile(rf"(?:{MACHINE_PATTERN})-\d{{8}}T\d{{6}}\.\d{{3}}Z")
_TRAILER_RE = re.compile(rf"^{TRAILER_KEY}:[ \t]*(\S+)[ \t]*$", re.MULTILINE)
_REVERT_RE = re.compile(r"This reverts commit ([0-9a-f]{40})")
_KEYS = ("schema", "id", "source", "machine", "created", "round", "step", "quotes", "moved_out", "place", "reason",
         "cost", "category", "status", "summary", "tier", "history")


class Refused(Exception):
    """不记、不改:reasons 是每一条原因。"""

    def __init__(self, reasons: list[str]):
        super().__init__(";".join(reasons))
        self.reasons = reasons


class NotInRepo(Exception):
    """起点不在 git 仓库里,或主目录不是普通的工作区:找不到主目录,就不知道写哪一份。"""


@dataclass
class Reading:
    """读一遍毛病记录:entries 按编号排;unreadable 是读不出的文件 [(文件名, 原因)](原因只有中文)。"""
    entries: list[dict] = field(default_factory=list)
    unreadable: list[tuple[str, str]] = field(default_factory=list)

    # check: none — 列出读不出的毛病记录文件,不是规矩
    @property
    def problems(self) -> list[str]:
        """读不出的文件,每条「文件名：原因」。"""
        return [f"{where}：{why}" for where, why in self.unreadable]


# ---------------------------------------------------------------- 位置

def main_checkout(start: Path) -> Path:
    """start 所在仓库的主目录(git 的主工作区;start 在链接 worktree 里也一样)。找不到 → NotInRepo。"""
    r = subprocess.run(["git", "-C", str(start), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise NotInRepo(f"{start} 不在 git 仓库里:{r.stderr.strip()}")
    common = Path(r.stdout.strip())
    if common.name != ".git":
        raise NotInRepo(f"{start} 所在仓库的 git 目录是 {common},不是某个工作区下的 .git,认不出主目录")
    return common.parent


def rounds_dir_of(main: Path) -> Path:
    """主目录的轮次目录。"""
    return Path(main) / "outputs" / "annotation_rounds"


def bug_dir(rounds_dir: Path) -> Path:
    """轮次目录下的毛病记录目录。"""
    return Path(rounds_dir) / DIR_NAME


# ---------------------------------------------------------------- 写

def record_said(rounds_dir: Path, *, rnd: str, step: str, quotes: Iterable[str], machine: str,
                cost: str | None = None, category: str | None = None, summary: str | None = None,
                context: str | None = None, session: str | None = None, held: str | None = None, aside: bool = False,
                by: str | None = None, offered: bool = False, now: dt.datetime | None = None) -> dict:
    """记一条他说的(照字面,不核原话);summary 是记的哪件事,一句话;context 是当时的情况,session、held、by 见模块说明;aside
    为真时记成先不修(他没说要修,先攒着),offered 为真时记成三个选项已经摆给他。返回写下的条目;缺哪一轮哪一步、没有原话 → Refused。"""
    qs = _quotes(quotes, ())
    _require(round=rnd, step=step, quotes=qs)
    return _write_new(rounds_dir, machine, now, source=SAID, round=rnd, step=step, quotes=qs, moved_out=False,
                      cost=cost, category=category, summary=(summary or "").strip() or None,
                      context=(context or "").strip() or None, session=session,
                      held=(held or "").strip() or None, aside=aside and _iso(_now(now)), by=by,
                      offered=offered and _iso(_now(now)))


# check: verdict
def record_moved_out(rounds_dir: Path, *, rnd: str, step: str, place: str, reason: str, machine: str,
                     quotes: Iterable[str] = (), errors: Iterable[str] = (), cost: str | None = None,
                     category: str | None = None, now: dt.datetime | None = None, moved: bool = True,
                     deferral: bool = False) -> dict:
    """记一条 annotation-round 在一处碰到的工具毛病:那一处(place)、为什么(reason),原话或报错至少一段(不核)。
    moved 为假时这一处没挪;deferral 为真(只和 moved 为假一起)时这一处改成问他一题(模块说明「moved_out」)。"""
    qs = _quotes(quotes, errors)
    _require(round=rnd, step=step, quotes=qs, place=place, reason=reason)
    if deferral and moved:
        raise Refused(["改成问他的那一处没挪:deferral 只和 moved=False 一起"])
    return _write_new(rounds_dir, machine, now, source=MOVED_OUT, round=rnd, step=step, quotes=qs, moved_out=moved,
                      place=place, reason=reason, cost=cost, category=category,
                      **({"deferral": True} if deferral else {}))


def record_counted(rounds_dir: Path, *, rnd: str, step: str, place: str, text: str, machine: str,
                   cost: str | None = None, category: str | None = None, now: dt.datetime | None = None) -> dict | None:
    """记一条开轮脚本数出来的(模块说明「counted」):place 是这件事的键,text 是脚本写的说明。同一个键已有一条
    counted 还没修完(open_entries)的,不重记,返回 None;否则返回写下的条目。缺哪一轮、哪一步、键、说明 → Refused。"""
    qs = _quotes((), [text])
    _require(round=rnd, step=step, quotes=qs, place=place)
    if any(e["source"] == COUNTED and e["place"] == place for e in open_entries(read(rounds_dir).entries)):
        return None
    return _write_new(rounds_dir, machine, now, source=COUNTED, round=rnd, step=step, quotes=qs, moved_out=False,
                      place=place, cost=cost, category=category)


# check: verdict
def update(rounds_dir: Path, bug_id: str, *, machine: str, status: str | None = None, note: str | None = None,
           summary: str | None = None, category: str | None = None, held_done: str | None = None, context: str | None = None,
           now: dt.datetime | None = None) -> dict:
    """改一条:status 给了就改状态并在 history 追加一条(同一状态再给一次也追加);summary、
    category 给了就换成新的;context 给了接到原来写的后面(空一行);held_done 给了(「弄好了」这类几个字)时,他放下的那件了结了:去掉 held,连同它记进 history 的说明(状态不变)。
    返回改后的条目。状态不在可取的值里、不是毛病没带说明、什么都没给、没有放下的事却说弄好了、这一条不存在或
    读不出 → Refused。"""
    reasons = []
    if status is None and summary is None and category is None and not held_done and not (context or "").strip():
        reasons.append("什么都没给:要改状态、一句话或类,至少给一样")
    if status is not None and status not in STATUSES:
        reasons.append(f"状态只能是 {'、'.join(STATUSES)} 之一:{status!r}")
    if status == UNFOUNDED and not (note or "").strip():
        reasons.append(f"改成 {status} 要带说明(为什么)")
    if status is None and note is not None:
        reasons.append("说明跟着状态写:只给说明、不改状态,说明没处放")
    if reasons:
        raise Refused(reasons)
    path = _path(rounds_dir, bug_id)
    entry = _load(path)
    if status is not None:
        entry["status"] = status
        entry["history"].append({"at": _iso(_now(now)), "machine": machine, "status": status, "note": note})
    if held_done:
        if "held" not in entry:
            raise Refused(["这一条没记着他放下的事"])
        entry["history"].append({"at": _iso(_now(now)), "machine": machine, "status": entry["status"],
                                 "note": f"他放下的事{held_done}:{entry.pop('held')}"})
    for key, value in (("summary", summary), ("category", category)):
        if value is not None:
            entry[key] = value
    if (context or "").strip():
        entry["context"] = "\n\n".join(filter(None, (entry.get("context"), context.strip())))
    _replace(path, entry)
    return _numbered(rounds_dir, entry)


def put_aside(rounds_dir: Path, bug_id: str, why: str | None = None) -> dict:
    """这一条先不修:记成 aside(why 是缘由,模块说明),在窗口里等什么不再算数。也算问过他修不修了(offered);只有数出来的、挪出去的里没归过
    谁的不算:那是会话自己先放下的,他还不知道。返回改后的条目。"""
    e, at = get(rounds_dir, bug_id), _iso(_now(None))
    window = {k: v for k, v in e.get("window", {}).items() if k in ("session", "machine", "at")}
    asked = {"offered": at} if e["source"] == SAID or {"offered", "window"} & e.keys() else {}
    put(rounds_dir, [bug_id], aside=" ".join([at, *(why or "").split()]), window=window or None, to_desk=None, **asked)
    return get(rounds_dir, bug_id)


def put_offered(rounds_dir: Path, bug_ids: Iterable[str]) -> None:
    """三个选项把这几条摆给他了:从此算他攒着的,原来写的缘由不留。"""
    at = _iso(_now(None))
    put(rounds_dir, bug_ids, offered=at, aside=at)


def put_to_desk(rounds_dir: Path, bug_ids: Iterable[str], machine: str) -> None:
    """他在别的对话里说了修这几条,转给 machine 上的客服安排(模块说明的 to_desk):不再是先不修的,也不用再问他修不修。"""
    at = _iso(_now(None))
    for i in bug_ids:
        put(rounds_dir, [i], to_desk={"machine": machine, "at": at}, aside=None, offered=get(rounds_dir, i).get("offered") or at)


def put(rounds_dir: Path, bug_ids: Iterable[str], **fields) -> None:
    """给几条各写上 window、to_desk、aside、raised、tickets 这类可有可无的字段(值为 None 的去掉),别的不动。"""
    for bug_id in bug_ids:
        path = _path(rounds_dir, bug_id)
        entry = {**_load(path), **fields}
        _replace(path, {k: v for k, v in entry.items() if k not in fields or v is not None})


# ---------------------------------------------------------------- 读

# check: none — 列出读不出的毛病记录文件,不是规矩
def read(rounds_dir: Path) -> Reading:
    """读全部条目,各带短编号 no;目录不存在就是一条也没有。"""
    out = Reading()
    folder = bug_dir(rounds_dir)
    if not folder.is_dir():
        return out
    numbers = short_numbers(rounds_dir)
    for f in sorted(folder.iterdir()):
        if f.name.startswith(".") or not f.name.endswith(SUFFIX) or not f.is_file():
            continue
        stem = f.name[:-len(SUFFIX)]
        if not BUG_ID.fullmatch(stem):
            what = "Syncthing 冲突副本(两台机器同时改了同一条)" if ".sync-conflict-" in stem else "文件名不是编号"
            out.unreadable.append((f.name, what))
            continue
        try:
            out.entries.append({**_load(f), "no": numbers.get(stem) or short_numbers(rounds_dir)[stem]})      # 刚记下的,上面那遍还没有
        except Refused as e:
            out.unreadable.append((f.name, str(e)))
    return out


def get(rounds_dir: Path, bug_id: str) -> dict:
    """某一条,带短编号 no。不存在、读不出 → Refused。"""
    return _numbered(rounds_dir, _load(_path(rounds_dir, bug_id)))


def short_numbers(rounds_dir: Path) -> dict[str, int]:
    """每一条的短编号 {编号: 短编号}(模块说明),只看文件名。"""
    folder, by_machine = bug_dir(rounds_dir), {}
    names = sorted(f.name[:-len(SUFFIX)] for f in folder.iterdir() if f.name.endswith(SUFFIX)) if folder.is_dir() else []
    for i in filter(BUG_ID.fullmatch, names):
        by_machine.setdefault(i.rpartition("-")[0], []).append(i)
    lanes = sorted(by_machine.values(), key=lambda ids: ids[0].rpartition("-")[2])
    return {i: k * 2 + lane if lane <= 2 else lane * 10_000 + k + 1 for lane, ids in enumerate(lanes, 1) for k, i in enumerate(ids)}


# check: none — 认短编号,不是规矩
def full_id(rounds_dir: Path, said: str) -> str:
    """他说的短编号(63、#63)是哪一条的编号;不是短编号的原样返回。没有这个号 → Refused。"""
    if not (m := re.fullmatch(r"#?(\d+)", said)):
        return said
    found = next((i for i, no in short_numbers(rounds_dir).items() if no == int(m[1])), None)
    if not found:
        raise Refused([f"没有 #{m[1]} 这一件"])
    return found


def open_entries(entries: Iterable[dict]) -> list[dict]:
    """没修完的(recorded):他说的排在前面,其余按编号。"""
    return sorted((e for e in entries if e["status"] == RECORDED), key=lambda e: (e["source"] != SAID, e["id"]))


# ---------------------------------------------------------------- 生效

def trailer_line(bug_id: str) -> str:
    """修这条毛病的提交说明里要带的那一整行。"""
    if not BUG_ID.fullmatch(bug_id):
        raise ValueError(f"不是毛病编号:{bug_id!r}")
    return f"{TRAILER_KEY}: {bug_id}"


def ids_in_message(message: str) -> list[str]:
    """提交说明里整行写着的毛病编号(按出现先后)。"""
    return [m for m in _TRAILER_RE.findall(message) if BUG_ID.fullmatch(m)]


def effective_ids(repo: Path, branch: str = "HEAD") -> set[str]:
    """branch 上生效的毛病编号:分支上能走到的提交里,说明带 trailer_line 那一行、本身不是反向提交、也没被
    (没再被撤掉的)`git revert` 撤掉的那些提交所修的毛病。撤回要对修它的那个提交做 `git revert`(说明里留着
    「This reverts commit <完整提交号>」);撤掉整个合并提交认不出来。git 出错 → RuntimeError。"""
    return {i for ids in live_fix_commits(repo, [branch]).values() for i in ids}


def live_fix_commits(repo: Path, refs: Iterable[str]) -> dict[str, list[str]]:
    """refs 上能走到的、还算数的修改提交 {完整提交号: 它修的毛病编号}(认法见 effective_ids)。一个副本里有几件、
    各是哪几个提交照它认。refs 为空 → {};git 出错 → RuntimeError。"""
    refs = list(refs)
    if not refs:
        return {}
    r = subprocess.run(["git", "-C", str(repo), "log", *refs, "--fixed-strings", f"--grep={TRAILER_KEY}:",
                        "--grep=This reverts commit", "--format=%H%x1f%B%x1e"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git log {' '.join(refs)} 出错:{r.stderr.strip()}")
    fixes: dict[str, list[str]] = {}
    reverted_by: dict[str, list[str]] = {}
    for chunk in r.stdout.split("\x1e"):
        sha, sep, body = chunk.strip("\n").partition("\x1f")
        if not sep:
            continue
        targets = _REVERT_RE.findall(body)
        for t in targets:
            reverted_by.setdefault(t, []).append(sha)
        ids = [] if targets else ids_in_message(body)
        if ids:
            fixes[sha] = ids
    memo: dict[str, bool] = {}

    def undone(sha: str) -> bool:
        if sha not in memo:
            memo[sha] = any(not undone(r) for r in reverted_by.get(sha, ()))
        return memo[sha]
    return {sha: ids for sha, ids in fixes.items() if not undone(sha)}


def checked_out_branch(repo: Path) -> str:
    """repo 当前检出的分支名(分离头指针时是 HEAD)。"""
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"读不出 {repo} 检出的分支:{r.stderr.strip()}")
    return r.stdout.strip()


# ---------------------------------------------------------------- 内部

def _quotes(quotes: Iterable[str], errors: Iterable[str]) -> list[dict]:
    return [{"kind": WORDS, "text": q} for q in quotes] + [{"kind": ERROR, "text": e} for e in errors]


# check: verdict
def _require(**fields) -> None:
    """必填的几项缺了 → Refused(全部原因一起报)。"""
    reasons = _missing(**fields)
    if reasons:
        raise Refused(reasons)


def _missing(**fields) -> list[str]:
    """必填的几项缺了哪些:字符串不能是空白,quotes 至少一段且每段不空。"""
    names = {"round": "哪一轮(round)", "step": "哪一步(step)", "place": "那一处(place)",
             "reason": "为什么挪(reason)", "cost": "让他多花了什么(cost)"}
    reasons = [f"缺{names[k]}" for k, v in fields.items() if k != "quotes" and not (v or "").strip()]
    qs = fields["quotes"]
    if not qs:
        reasons.append("缺原话或报错(至少一段)")
    elif any(not q["text"].strip() for q in qs):
        reasons.append("有一段原话或报错是空的")
    return reasons


def _write_new(rounds_dir: Path, machine: str, now: dt.datetime | None, **fields) -> dict:
    """新写一条,返回它。编号撞上已有的就换下一毫秒。"""
    if not re.fullmatch(MACHINE_PATTERN, machine or ""):
        raise ValueError(f"机器名不合格:{machine!r}")
    folder = bug_dir(rounds_dir)
    folder.mkdir(parents=True, exist_ok=True)
    t = _now(now).astimezone(dt.timezone.utc)
    t = t.replace(microsecond=t.microsecond // 1000 * 1000)
    for _ in range(1000):
        bug_id = f"{machine}-{t.strftime('%Y%m%dT%H%M%S')}.{t.microsecond // 1000:03d}Z"
        at = _iso(t)
        entry = {"schema": SCHEMA, "id": bug_id, "source": fields["source"], "machine": machine, "created": at,
                 "round": fields["round"], "step": fields["step"], "quotes": fields["quotes"],
                 "moved_out": fields["moved_out"], "place": fields.get("place"), "reason": fields.get("reason"),
                 "cost": fields.get("cost"), "category": fields.get("category"), "status": RECORDED,
                 "summary": fields.get("summary"), "tier": None,
                 "history": [{"at": at, "machine": machine, "status": RECORDED, "note": None}],
                 **{k: fields[k] for k in ("deferral", "context", "session", "held", "aside", "by", "offered") if fields.get(k)}}
        path = folder / f"{bug_id}{SUFFIX}"
        tmp = folder / f".{path.name}.{os.getpid()}.tmp"
        tmp.write_text(_dump(entry), encoding="utf-8")
        try:
            os.link(tmp, path)
            return _numbered(rounds_dir, entry)
        except FileExistsError:
            t += dt.timedelta(milliseconds=1)
        finally:
            tmp.unlink()
    raise RuntimeError("连着 1000 个编号都被占了")


def _numbered(rounds_dir: Path, entry: dict) -> dict:
    """交给外面用的一条:带上短编号。存进文件的不带。"""
    return {**entry, "no": short_numbers(rounds_dir)[entry["id"]]}


def _replace(path: Path, entry: dict) -> None:
    """改写一条:先写隐藏的临时文件,再原子改名替换正式文件。"""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(_dump(entry), encoding="utf-8")
    os.replace(tmp, path)


# check: verdict
def _path(rounds_dir: Path, bug_id: str) -> Path:
    if not BUG_ID.fullmatch(bug_id or ""):
        raise Refused([f"不是毛病编号:{bug_id!r}"])
    return bug_dir(rounds_dir) / f"{bug_id}{SUFFIX}"


# check: verdict
def _load(path: Path) -> dict:
    """读一条并核形状。不存在、不是 JSON、形状不对、格式版本比这份代码新 → Refused。"""
    try:
        entry = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Refused([f"没有这一条:{path.name[:-len(SUFFIX)]}"]) from None
    except (OSError, ValueError) as e:
        raise Refused([f"读不出({type(e).__name__}),可能只写了一半"]) from None
    problems = _shape_problems(entry, path.name[:-len(SUFFIX)])
    if problems:
        raise Refused(problems)
    return entry


# check: verdict
def _shape_problems(e, stem: str) -> list[str]:
    """一条读出来的 JSON 哪里不合格式(stem 是文件名去掉扩展名);空列表即合格。格式版本比代码新时只报这一条。"""
    if not isinstance(e, dict):
        return ["顶层不是对象"]
    if isinstance(e.get("schema"), int) and e["schema"] > SCHEMA:
        return [f"格式版本 {e['schema']} 比这份代码认得的 {SCHEMA} 新,先更新代码再读"]
    out = []
    if e.get("schema") != SCHEMA:
        out.append(f"格式版本不是 {SCHEMA}:{e.get('schema')!r}")
    missing = [k for k in _KEYS if k not in e]
    if missing:
        out.append(f"缺字段 {missing}")
        return out
    if e["id"] != stem:
        out.append(f"id {e['id']!r} 和文件名对不上")
    if e["source"] not in SOURCES:
        out.append(f"来源不在 {SOURCES} 里:{e['source']!r}")
    if e["status"] not in STATUSES:
        out.append(f"状态不在 {STATUSES} 里:{e['status']!r}")
    for k in ("machine", "created", "round", "step"):
        if not isinstance(e[k], str) or not e[k]:
            out.append(f"{k} 不是非空字符串")
        elif k == "created" and not _is_moment(e[k]):
            out.append(f"created 不是时刻:{e[k]!r}")
    for k in ("place", "reason", "cost", "category", "summary"):
        if e[k] is not None and not isinstance(e[k], str):
            out.append(f"{k} 不是字符串")
    if not isinstance(e["moved_out"], bool):
        out.append("moved_out 不是 true / false")
    elif e["moved_out"] and not (e["place"] and e["reason"]):
        out.append("挪出去的条目缺那一处或为什么挪")
    if "context" in e and not (isinstance(e["context"], str) and e["context"].strip()):
        out.append("context 要是一句非空的当时的情况")
    for k in ("session", "held", "aside", "raised", "offered", "shown"):
        if k in e and not (isinstance(e[k], str) and e[k].strip()):
            out.append(f"{k} 要是非空字符串")
    if e.get("by", MARKING) not in KINDS:
        out.append(f"by 只取 {KINDS}:{e['by']!r}")
    w = e.get("window", {"session": "-", "machine": "-", "at": "-"})
    if not (isinstance(w, dict) and all(isinstance(w.get(k), str) and w[k] for k in ("session", "machine", "at"))
            and w.get("waits", LOOK) in WAITS and isinstance(w.get("since", ""), str)):
        out.append(f"window 要带 session、machine、at,waits 只取 {WAITS},since 是时刻")
    t = e.get("tickets", {"dir": "-", "machine": "-"})
    if not (isinstance(t, dict) and all(isinstance(t.get(k), str) and t[k] for k in ("dir", "machine"))):
        out.append("tickets 要带 dir、machine")
    d = e.get("to_desk", {"machine": "-", "at": "-"})
    if not (isinstance(d, dict) and all(isinstance(d.get(k), str) and d[k] for k in ("machine", "at"))):
        out.append("to_desk 要带 machine、at")
    if "deferral" in e and (e["deferral"] is not True or e["moved_out"] is not False):
        out.append("deferral 只在为真、且这一处没挪(moved_out 为 false)时写")
    qs = e["quotes"]
    if not isinstance(qs, list) or not qs or not all(
            isinstance(q, dict) and q.get("kind") in QUOTE_KINDS and isinstance(q.get("text"), str) for q in qs):
        out.append("quotes 要是非空列表,每段带 kind(words / error)与 text")
    h = e["history"]
    if not isinstance(h, list) or not h or not all(isinstance(x, dict) and x.get("status") for x in h):
        out.append("history 要是非空列表,每条带状态")
    elif h[-1]["status"] != e["status"]:
        out.append("status 和 history 最后一条对不上")
    return out


def _now(now: dt.datetime | None) -> dt.datetime:
    return now or dt.datetime.now(dt.timezone.utc)


def _is_moment(text: str) -> bool:
    """读得成时刻的为真。"""
    try:
        dt.datetime.fromisoformat(text)
    except ValueError:
        return False
    return True


def _iso(t: dt.datetime) -> str:
    t = t.astimezone(dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S") + f".{t.microsecond // 1000:03d}Z"


def _dump(entry: dict) -> str:
    return json.dumps(entry, ensure_ascii=False, indent=1) + "\n"


def clip(text: str, n: int = 40) -> str:
    """引文压成一行、过长截断:拒绝原因、命令行的列表与回执里用。"""
    t = " ".join(text.split())
    return t if len(t) <= n else t[:n] + "…"
