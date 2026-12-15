"""票 23 的迁移脚本：把旧账本、第 4 轮留下的 14 条、试走作答照决定表（同目录 plan.yaml）搬进新流程，出逐项对账表。

只在副本上跑（演练）；25 在他点头之后照同一份决定表在真数据上跑之前，先 `check` 重数、和 23 的对账表比。

    uv run python .scratch/skill-led-annotation-implementation/evidence/23/migrate.py <子命令> <工作目录> [...]

子命令（工作目录 <OUT> 是一个空目录或 prepare 建好的目录，不能在主目录或任何 worktree 里）：
  prepare <OUT> --real <主目录>   从主目录拷出副本：<OUT>/src 下 annotations/、outputs/annotation_rounds/new_step/（不拷
                                  transcripts/）、path2_apps/new_step/mapping.yaml、datasets 软链（只读行情），src 另做成一个
                                  git 仓库（重放要它当源仓库）；旧格式账本另存一份 <OUT>/legacy-mapping.yaml（迁移前留底）。
  check <OUT>                     重数：旧账本逐句、逐天判断、第 4 轮「下一轮要问你的」各条、试走作答、16 句读成 X、特征
                                  定义里「账本」出处，逐样对决定表；有没决定的、决定表里对不上东西的，打印出来、以 1 退出。
  apply <OUT>                     先 check；再在副本上搬：账本整段换成新格式（升级题照组名搬、补原话，补上一处的值与试走
                                  逐天、改待办，11-16 两句原话由待办带着），条件补理由与门槛，摆第一道起草题（出处在新
                                  账本与轮次目录留存的试走对话记录里核）；第 4 轮的题与试走时答过的四道先写成稿（<轮次>/
                                  new_step/factcheck/，等核对员核），16 句读成 X 照 10 的输入重判。做了什么写进
                                  <OUT>/applied.json。
  rehold <OUT> <题…>              照核对结果改过决定表里的题之后，只为这几道重写稿（同名覆盖）；决定表里拿掉的题不再摆。
  post <OUT> --factcheck <结果…>   核对员交回之后照结果摆题（questions.py place --from 稿 --factcheck 结果）；拒摆的记原因；
                                  试走时答过的（决定表里带 answered）摆上就经 ledger.py say answer 记成他在对话里答的。
  place-draft2 <OUT>              第一道起草题写进定义之后，照那时的定义摆第二道（阶跃切法六条）。
  todo-done <OUT> <待办…>          起草题写完之后删掉带着原话的待办（t-5、t-6），记进 applied.json。
                                  核对员照 .claude/skills/annotation-round/references/agents.md「事实核对」派（每组至多 3 份稿）。
  material <OUT> --out <材料>     还没评的日子交逐天判读代理的材料（days.py material，副本上）。代理照
                                  .claude/skills/annotation-round/references/agents.md「逐天判读」派；交回后
                                  `days.py apply <轮次文件> <结果…> --mapping … --annotation-dir …` 照办。
  report <OUT> --out <对账表.md>   逐项对账表与计数（读副本现在的样子与 applied.json）。

护栏：<OUT> 解析软链后不能落在主目录或任何 worktree 里；写的只有 <OUT> 下的文件。真标注、真账本、主目录轮次目录只读。
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
SCRIPTS = REPO / ".claude/skills/annotation-round/scripts"
MATERIAL = REPO / ".scratch/skill-led-annotation/scripts"          # 迁移材料（spec Further Notes：迁移可读）
SLV5 = REPO / ".scratch/skill-led-annotation-implementation/evidence/10/slv5-rewrite-drafts.json"
PLAN = HERE / "plan.yaml"
P = "new_step"
R4 = "2026-12-11-1"                 # 第 4 轮（最后一轮）
DEST_KINDS = ("defn", "draft", "draft2", "keep", "place", "todo", "question", "tell", "first_round", "days_agent",
              "condition", "reading", "superseded", "note", "dropped")
NOT_MOVED = {"superseded": "§8.2 被改口盖掉的不搬", "note": "§8.4 skill 自己的注记", "dropped": "§8.4 旧反馈换新写法那一批",
             "condition": "§8.4 skill 的译法和门槛只搬现在的值", "reading": "§8.4 skill 的译法只搬现在的值"}


# ───────────────────────────── 路径与护栏 ─────────────────────────────

def _worktrees() -> list[Path]:
    out = subprocess.run(["git", "-C", str(REPO), "worktree", "list", "--porcelain"], capture_output=True, text=True,
                         check=True).stdout
    return [Path(line.split(" ", 1)[1]).resolve() for line in out.splitlines() if line.startswith("worktree ")]


def _guard(out: Path) -> Path:
    """<OUT> 不能落在主目录或任何 worktree 里（worktree 里的 annotations 是指向真标注的软链）。"""
    o = out.resolve()
    for w in _worktrees():
        if o == w or w in o.parents:
            raise SystemExit(f"不做：{o} 在 git 工作目录 {w} 里；演练只在会话临时目录的副本上做")
    return o


def _src(out: Path) -> Path:
    return out / "src"


def _ann(out: Path) -> Path:
    a = _src(out) / "annotations"
    if a.is_symlink() or not a.is_dir():
        raise SystemExit(f"不做：{a} 不是副本目录（是软链或不存在）")
    return a


def _rounds(out: Path) -> Path:
    return _src(out) / "outputs/annotation_rounds"


def _mapping(out: Path) -> Path:
    return _src(out) / "path2_apps/new_step/mapping.yaml"


def _legacy(out: Path) -> Path:
    return out / "legacy-mapping.yaml"


def _round_file(out: Path) -> Path:
    return _rounds(out) / P / f"{R4}.json"


def _common(out: Path) -> list[str]:
    return ["--annotation-dir", str(_ann(out)), "--rounds-dir", str(_rounds(out))]


def _run(script: str, *args, ok=(0,)) -> str:
    r = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], cwd=REPO, capture_output=True,
                       text=True)
    out = r.stdout + r.stderr
    if r.returncode not in ok:
        raise SystemExit(f"{script} {' '.join(map(str, args))[:300]}\n退出码 {r.returncode}\n{out}")
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _plan() -> dict:
    return yaml.safe_load(PLAN.read_text(encoding="utf-8"))


def _cfg(out: Path) -> dict:
    from path2_web.config import load_config, with_annotation_dir
    return with_annotation_dir(load_config(), str(_ann(out)))


def _read(out: Path) -> dict:
    from path2_web.annotation.store import read_annotations
    return read_annotations(_cfg(out))


def _transcript(plan: dict) -> Path:
    """试走那份对话记录：先取主目录轮次目录里的留存（transcripts/，12-15 复制进去、Syncthing 同步），没有再取本机 cc 的
    对话记录目录（本机 14 天一清）。"""
    main = _worktrees()[0]
    name = f"{plan['trial']['transcript']}.jsonl"
    kept = main / "outputs/annotation_rounds" / P / "transcripts" / name
    return kept if kept.exists() else Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(main)) / name


_FULL_AT = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")


def _trial_evidence(plan: dict) -> list[str]:
    """试走的逐天作答（trial_days）、整天判断（places.set 里的 sample，Q04 之后没有）与开轮四道的作答（questions 里带
    answered 的）记账本前的依据核对，代替记账命令的规则一。

    记账命令（ledger.py say days / sample）要「他答的那道题点到这一天」或「含原话的那条消息写着这一天」：试走用的是另一张
    答题页，题不在轮次目录里；他贴进对话的那条消息一行一题、只写题号（「B14 | 不带 | 附话 | t=…」），不写日子，命令拒写
    （副本实测：B14、A5 拒，B2 只因附话里恰好写着 2025-02-10 才过）。这里照同样的意思核两头：
    - 原话：12-14 对话记录里他自己打的消息中，逐字有「<题号> | <作答> | <附话> | t=」这一行，账本记的原话等于作答
      （附话不是「-」时接「 | 附话」）；
    - 日子：题号对到的反馈与日子，等于试走出题时的抽样表（B 类，08-sample-days.txt 的先后）或开轮题（A 类，08-opening.json）。
    对话记录本机 14 天一清：读不到就报，25 照 Q03 末节先复制一份再跑。"""
    from path2_web.annotation import verbatim
    problems: list[str] = []
    path = _transcript(plan)
    try:
        msgs = [t for _loc, t in verbatim.texts(path, verbatim.WORDS)]
    except OSError as e:
        return [f"试走那份对话记录读不到（{e}）：核不了试走作答的原话"]
    lines = {}
    for t in msgs:
        for ln in t.splitlines():
            m = re.match(r"^([ABC]\d+) \| (.*?) \| (.*?) \| t=\d+s$", ln.strip())
            if m:
                lines.setdefault(m.group(1), (m.group(2), m.group(3)))
    def said(tid):
        if tid not in lines:
            return None
        ans, note = lines[tid]
        return ans if note == "-" else f"{ans} | {note}"
    picks = []
    for ln in (MATERIAL / "08-sample-days.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(f-\S+) \S+（\d+ 天）抽 \d+：(.*)$", ln)
        if m:
            picks += [(m.group(1), d.strip()) for d in m.group(2).split(",")]
    bmap = {f"B{i}": x for i, x in enumerate(picks, 1)}
    for bid, d in plan["places"]["trial_days"].items():
        if bmap.get(bid) != (d["fid"], d["date"]):
            problems.append(f"试走 {bid} 对到的反馈与日子是 {bmap.get(bid)}，决定表写的是 {(d['fid'], d['date'])}")
        if said(bid) != d["quote"]:
            problems.append(f"试走 {bid} 的原话在他的消息里对不上：消息里是 {said(bid)!r}，决定表写的是 {d['quote']!r}")
    opening = {x["id"]: x for x in json.loads((MATERIAL / "08-opening.json").read_text(encoding="utf-8"))}
    by_day = {(x["symbol"], x["day"]): i for i, x in opening.items()}
    for x in plan["places"]["set"]:
        kind, *t = x["key"].split(" ")
        if kind != "sample":
            continue
        aid = by_day.get((t[0], t[1]))
        if aid is None:
            problems.append(f"{x['key']} 对不上试走开轮的哪一题")
        elif said(aid) != x["quote"]:
            problems.append(f"{x['key']}（试走 {aid}）的原话在他的消息里对不上：{said(aid)!r} ≠ {x['quote']!r}")
    typed = {ln.strip() for t in msgs for ln in t.splitlines()}
    for name, q in plan["questions"].items():               # 试走时答过的四道（Q04）：作答原话是他贴进对话的整行
        ans = q.get("answered")
        if not ans:
            continue
        aid = ans["quote"].split(" | ", 1)[0]
        if ans["quote"] not in typed:
            problems.append(f"{name} 记的作答原话不是他消息里的一整行：{ans['quote']!r}")
        if (opening.get(aid) or {}).get("symbol") != q.get("symbol") or opening.get(aid, {}).get("day") != q.get("date"):
            problems.append(f"{name} 贴的图 {q.get('symbol')} {q.get('date')} 对不上试走开轮第 {aid} 题")
    return problems


# ───────────────────────────── 重数（输入逐样枚举） ─────────────────────────────

def sentence_key(s: dict) -> str:
    return hashlib.sha1(f"{s['where']}|{s.get('date')}|{s['text']}".encode()).hexdigest()[:8]


def ledger_inputs(out: Path):
    """(旧账本逐句, 逐天判断, 转换结果)。"""
    from path2_web.annotation import ledger as L
    raw = yaml.safe_load(_legacy(out).read_text(encoding="utf-8"))
    conv = L.convert_legacy(raw["session"])
    verdicts = []
    for fid, v in (raw["session"].get("verdicts") or {}).items():
        for val in ("upheld", "cleared"):
            verdicts += [(fid, str(d), val) for d in v.get(val) or []]
    import dataclasses
    sentences = [dataclasses.asdict(x) if dataclasses.is_dataclass(x) else dict(x) for x in conv.sentences]
    return sentences, verdicts, conv


def round4_items(out: Path) -> list[str]:
    text = (_rounds(out) / P / f"{R4}.report.md").read_text(encoding="utf-8")
    sec = text.split("## 下一轮要问你的", 1)[1].split("\n## ", 1)[0]
    return [re.sub(r"\]\([^)]*\)", "]", ln[2:]).strip() for ln in sec.splitlines() if ln.startswith("- ")]


def trial_inputs() -> list[tuple[str, str, str]]:
    rows = []
    for ln in (MATERIAL / "08-user-answers.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([ABC]\d+) \| (.*?) \| (.*?) \| t=\d+s$", ln)
        if m:
            rows.append(m.groups())
    return rows


def oneliner_inputs() -> list[tuple[int, str]]:
    out = []
    for ln in (MATERIAL / "08-oneliners.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d+)\. (.*)$", ln)
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


def ledger_sources(out: Path) -> list[tuple[str, str]]:
    """特征定义里写成「账本 <pattern> <日期>「原话」」的出处：[(特征名, 那一行)]。"""
    found = []
    for f in _read(out)["state"]["features"]:
        for ln in (f.get("definition") or "").splitlines():
            if ln.strip().startswith("出处：账本 "):
                found.append((f["name"], ln.strip()))
    return found


def check(out: Path, quiet: bool = False) -> list[str]:
    plan = _plan()
    problems: list[str] = []
    sentences, verdicts, _ = ledger_inputs(out)
    keys = {sentence_key(s): s for s in sentences}
    planned = {x["key"]: x for x in plan["ledger"]}
    problems += [f"旧账本第 {s['row']} 行第 {s['k']} 句（{k}）没有决定：{s['text'][:40]}" for k, s in keys.items()
                 if k not in planned]
    problems += [f"决定表里的 {k}（{x['short']}）对不上旧账本的任何一句" for k, x in planned.items() if k not in keys]
    for x in plan["ledger"]:
        bad = [d for d in x["to"] if list(d)[0] not in DEST_KINDS]
        problems += [f"{x['key']} 的去处认不出：{bad}"] if bad else []
    items = round4_items(out)
    for i, it in enumerate(items, 1):
        hits = [r for r in plan["round4"] if r["match"] in it]
        if len(hits) != 1:
            problems.append(f"第 4 轮第 {i} 条对上 {len(hits)} 条决定：{it[:40]}")
    for r in plan["round4"]:
        if not any(r["match"] in it for it in items):
            problems.append(f"第 4 轮的决定 {r['n']} 对不上报告里任何一条：{r['match']}")
    trial = {t[0] for t in trial_inputs()}
    tplan = {x["id"] for x in plan["trial_answers"]}
    problems += [f"试走作答 {i} 没有决定" for i in sorted(trial - tplan)]
    problems += [f"决定表里的试走作答 {i} 在作答里没有" for i in sorted(tplan - trial)]
    srcs = ledger_sources(out)
    problems += _trial_evidence(plan)
    if not quiet:
        print(f"旧账本 {len(sentences)} 句（每句都有决定：{not any('没有决定' in p for p in problems)}）；"
              f"逐天判断 {len(verdicts)} 天；第 4 轮 {len(items)} 条；试走作答 {len(trial)} 条；"
              f"读成 X {len(oneliner_inputs())} 句；特征定义里「账本」出处 {len(srcs)} 处；"
              f"试走作答的原话与日子逐条核过（对话记录 {plan['trial']['transcript'][:8]}…）")
        for p in problems:
            print("  ·", p)
        print("重数一致" if not problems else f"有 {len(problems)} 处对不上，先分拣再搬")
    return problems


# ───────────────────────────── prepare ─────────────────────────────

def prepare(out: Path, real: Path) -> None:
    out = _guard(out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"不做：{out} 不是空目录")
    src = _src(out)
    (src / "outputs/annotation_rounds").mkdir(parents=True)
    (src / "path2_apps/new_step").mkdir(parents=True)
    shutil.copytree(real / "annotations", src / "annotations", symlinks=False)
    shutil.copytree(real / "outputs/annotation_rounds" / P, src / "outputs/annotation_rounds" / P,
                    ignore=shutil.ignore_patterns("transcripts"))
    shutil.copy2(real / "path2_apps/new_step/mapping.yaml", _mapping(out))
    shutil.copy2(real / "path2_apps/new_step/mapping.yaml", _legacy(out))
    (src / "datasets").symlink_to(real / "datasets")
    subprocess.run(["git", "init", "-q", str(src)], check=True)
    files = sorted(p.name for p in (src / "annotations").iterdir() if p.is_file())
    rec = {"real": str(real), "mapping_sha256": _sha(_legacy(out)), "annotation_files": len(files),
           "annotations_sha256": hashlib.sha256("".join(_sha(src / "annotations" / f) for f in files).encode()).hexdigest(),
           "machines": _read(out)["machines"]}
    (out / "prepared.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rec, ensure_ascii=False))


# ───────────────────────────── apply ─────────────────────────────

def _said_by_command(x: dict) -> bool:
    """这一处经记账命令（ledger.py say）记：cut、segment 的值命令不要依据，时刻到秒的就走命令。其余直接写进转出的账本：
    旧账本转来的时刻只到天（命令要到秒）；试走的逐天与整天判断命令拒（依据见 _trial_evidence），由 check 核过。"""
    return x["key"].split(" ")[0] in ("cut", "segment") and bool(_FULL_AT.fullmatch(str(x.get("at") or "")))


def _new_session(plan: dict, conv) -> dict:
    import copy
    s = copy.deepcopy(conv.session)
    user = s.setdefault("user", {})
    places = user.setdefault("places", {})
    for k, quote in plan["places"]["quote_fill"].items():
        if k not in places or places[k].get("quote"):
            raise SystemExit(f"要补原话的 {k} 不在转出的账本里，或已经有原话")
        places[k] = {**places[k], "quote": quote}
    for x in plan["places"]["set"]:
        if _said_by_command(x):
            continue
        v = {k: str(x[k]) for k in ("value", "quote", "at", "charts") if x.get(k) is not None}
        places[x["key"]] = v
    at = plan["trial"]["at"]
    for _bid, d in plan["places"]["trial_days"].items():
        places[f"days {d['fid']} {d['date']}"] = {"value": d["value"], "quote": d["quote"], "at": at}
    ids = _todo_ids(plan, user.get("todos") or [])
    todos = [t for t in user.get("todos") or [] if t["id"] not in {x.get("replaces") for x in plan["todos"]}]
    for t in plan["todos"]:
        todos.append({"id": ids[t["id"]], **{k: (list(t[k]) if k == "feedback" else str(t[k])) for k in
                      ("what", "quote", "when", "at", "single_task", "feedback") if t.get(k) is not None}})
    user["todos"] = todos
    return s


def _todo_ids(plan: dict, existing: list) -> dict:
    """决定表里待办的编号只是标签：带 replaces 的换掉转出来的那一条、用它的编号；其余照迁移时账本里现有的往后排，
    按决定表的先后。返回 {标签: 实际编号}（apply 存进 applied.json 的 todo_ids，对账表照它认）。"""
    def num(i):
        return int(i.split("-")[1])
    taken = {t["id"] for t in existing}
    out, top = {}, max([num(i) for i in taken] or [0])
    for t in plan["todos"]:
        if t.get("replaces"):
            if t["replaces"] not in taken:
                raise SystemExit(f"待办 {t['id']} 要换掉的 {t['replaces']} 不在转出的账本里")
            out[t["id"]] = t["replaces"]
    for t in plan["todos"]:
        if t["id"] not in out:
            top += 1
            out[t["id"]] = f"t-{top}"
    return out


def _condition_text(out: Path, where: str) -> str:
    """第二道起草题的字：副本账本里 skill 一侧那条条件的理由里，「阶跃切法六条：」之后、「会话 11-16 复述」之前那段
    （Q03：六条迁移时先记在切法的条件上，起草题从它取字）。取不到就拒。"""
    from path2_web.annotation import ledger as L
    led = L.read_session(yaml.safe_load(_mapping(out).read_text(encoding="utf-8"))["session"])
    why = ((led.session.get("by_session") or {}).get("conditions") or {}).get(where, {}).get("why") or ""
    m = re.search(r"阶跃切法六条：(.+?)会话 11-16 复述", why)
    if not m:
        raise SystemExit(f"账本里条件 {where} 的理由里取不到六条的字：{why[:80]!r}")
    return m.group(1).strip()


def _draft_yaml(out: Path, plan: dict, key: str = "draft") -> Path:
    """决定表里一道起草题（draft 第一道 / draft2 第二道）照副本现在的定义起草：新行接在定义末尾，他没说过的字标会话加。"""
    from path2_web.annotation import draft as D
    state = _read(out)["state"]
    base = next(p for p in state["patterns"] if p["name"] == P)["definition"]
    lines = plan[key].get("lines") or {"L3": _condition_text(out, plan[key]["from_condition"])}
    text = base.rstrip("\n") + "\n" + "\n".join(lines[k] for k in sorted(lines))
    (out / f"{key}-new_step.txt").write_text(text + "\n", encoding="utf-8")
    sources = plan[key]["sources"]
    added = D.unmarked(text, D._inserted_spans(base, text), D._quotes_of(sources), [])
    doc = {"topic": plan[key]["topic"],
           "parts": [{"pattern": P, "file": str(out / f"{key}-new_step.txt"), "sources": sources, "added": added}]}
    path = out / f"{key}.yaml"
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def _qid(text: str) -> str:
    m = re.search(r"摆好了：(q-[A-Za-z0-9_]+-\d+)", text)
    if not m:
        raise SystemExit(f"没摆上：\n{text}")
    return m.group(1)


def _remarks(out: Path) -> list[dict]:
    """16 句读成 X 照 10 的输入（18 条）在副本上重判：写 / 省 / 改成题（只判，不写）。"""
    pins = {"A1": ("--chart", "INDO", "2024-10-21"), "A2": ("--chart", "KULR", "2022-11-25"),
            "A5": ("--chart", "SMMT", "2024-06-14"), "A6": ("--chart", "QBTS", "2023-06-01"),
            "A3": ("--chart", "JZ", "2023-02-28"), "A4": ("--chart", "GEVO", "2024-09-23"),
            "C1": ("--chart", "GOVX", "2022-07-25"), "C3": ("--feedback", "f-pc-108"),
            "C4": ("--feedback", "f-pc-104"), "C6": ("--feedback", "f-pc-107"),
            "C7": ("--feedback", "f-pc-94")}
    bfid = {b: d["fid"] for b, d in _plan()["places"]["trial_days"].items()}
    res = []
    for x in json.loads(SLV5.read_text(encoding="utf-8")):
        q = x["pin"]["question"]
        pin = pins.get(q) or ("--feedback", bfid[q])
        args = ["check", P, "--round", R4, *pin, "--read", x["read"], "--change", x["change"],
                "--mapping", str(_mapping(out)), *_common(out)]
        for k, flag in (("readings", "--reading"), ("conditions", "--condition"), ("stocks", "--stock"),
                        ("other_feedback", "--other-feedback"), ("definitions", "--definition")):
            for v in x.get(k) or []:
                args += [flag, v]
        if x.get("general"):
            args.append("--general")
        for d in x.get("days") or []:
            args += ["--day", d["symbol"], d["date"], d["value"], *([d["feedback"]] if d.get("feedback") else [])]
        text = _run("remarks.py", *args, ok=(0, 1))
        verdict = "ask" if "改成题" in text.splitlines()[0] else ("skip" if "省" in text.splitlines()[0] else "write")
        res.append({"n": x["n"], "pin": q, "verdict": verdict, "out": text.strip().splitlines()[:3]})
    return res


def apply(out: Path) -> None:
    out = _guard(out)
    if check(out, quiet=False):
        raise SystemExit("重数对不上，不搬")
    plan = _plan()
    applied: dict = {"questions": {}}
    from path2_web.annotation import ledger as L
    # 1. 账本整段换成新格式
    _s, _v, conv = ledger_inputs(out)
    applied["todo_ids"] = _todo_ids(plan, (conv.session.get("user") or {}).get("todos") or [])
    print(L.write_session(_mapping(out), _new_session(plan, conv), replace_legacy=True))
    for x in plan["places"]["set"]:
        if _said_by_command(x):
            print(_run("ledger.py", P, "--mapping", _mapping(out), *_common(out), "say", *x["key"].split(" "),
                       "--value", x["value"], "--quote", x["quote"], "--at", x["at"]).splitlines()[0])
    # 2. 条件补理由、门槛、读定义的哪一句（读特征条目的经 cond 记指纹）
    for where, c in plan["conditions"].items():
        args = ["--mapping", _mapping(out), *_common(out), "cond", where]
        if c.get("from"):
            args += ["--from", *c["from"]]
        for r in c.get("reads") or []:
            args += (["--reads-pattern", r["pattern"]] if "pattern" in r else
                     ["--reads-feature", r["feature"], "--item", r["item"], "--use", r["use"]])
        if c.get("segment"):
            args += ["--segment", *c["segment"]]
        if c.get("threshold"):
            args += ["--threshold", c["threshold"]["value"], *(["--by", *c["threshold"]["by"]]
                                                               if c["threshold"].get("by") else [])]
        if c.get("why"):
            args += ["--why", c["why"]]
        _run("ledger.py", P, *args)
    # 3. 起草题（过规则二；出处引旧账本的，带迁移前留底）
    d = _draft_yaml(out, plan)
    text = _run("questions.py", "place", P, "--type", "draft", "--draft", d, "--rank", 1,
                "--mapping", f"{P}={_mapping(out)}", "--transcript", _transcript(plan), *_common(out))
    applied["draft"] = _qid(text)
    # 4. 进答题那一块的题：先写成稿（字段与内部词照样核，不上页面），派核对员核过再 post 摆（21 起的闸）
    applied["holds"] = {}
    for name, q in plan["questions"].items():
        applied["holds"][name] = _hold(out, name, q)
    # 6. 16 句读成 X 重判
    applied["remarks"] = _remarks(out)
    (out / "applied.json").write_text(json.dumps(applied, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "ledger-show.txt").write_text(_run("ledger.py", P, "--mapping", _mapping(out), *_common(out), "show"),
                                         encoding="utf-8")
    print(json.dumps({k: v for k, v in applied.items() if k != "remarks"}, ensure_ascii=False))
    print("读成 X 重判：", {r["n"]: r["verdict"] for r in applied["remarks"]})


def _hold(out: Path, name: str, q: dict) -> str:
    """把决定表里的一道题写成稿（questions.py place --hold；同名覆盖，指纹跟着变），返回稿的路径。"""
    hold = _rounds(out) / P / "factcheck" / f"{dt.date.today().isoformat()}-migrate-{name}.json"
    args = ["place", P, "--type", q["type"], "--text", q["text"], "--rank", q["rank"], "--hold", hold]
    for key in ("topic", "about", "recommendation"):
        if q.get(key) is not None:
            args += [f"--{key}", q[key]]
    if q.get("unannotated"):
        args.append("--unannotated")
    for o in q.get("options") or ():
        args += ["--option", o]
    if q.get("symbol"):
        args += ["--symbol", q["symbol"], "--date", q["date"]]
    _run("questions.py", *args, *_common(out))
    return str(hold)


def rehold(out: Path, names: list[str]) -> None:
    """照核对结果改过决定表之后：只为点名的几道重写稿（同名覆盖）；决定表里已拿掉的题，稿记进 dropped、post 不摆。"""
    out = _guard(out)
    plan = _plan()
    applied = json.loads((out / "applied.json").read_text(encoding="utf-8"))
    for name in names:
        applied["holds"][name] = _hold(out, name, plan["questions"][name])
    for name in [n for n in applied["holds"] if n not in plan["questions"]]:
        applied.setdefault("dropped", {})[name] = applied["holds"].pop(name)
    (out / "applied.json").write_text(json.dumps(applied, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"holds": applied["holds"], "dropped": applied.get("dropped", {})}, ensure_ascii=False, indent=1))


def post(out: Path, results: list[Path]) -> None:
    """照核对结果摆题：每份稿 questions.py place --from 稿 --factcheck 结果…；拒摆的记下原因（不上页面）。"""
    out = _guard(out)
    plan = _plan()
    applied = json.loads((out / "applied.json").read_text(encoding="utf-8"))
    applied.setdefault("refused", {})
    for name, hold in applied["holds"].items():
        if name in applied["questions"]:
            continue
        args = ["place", P, "--from", hold]
        for r in results:
            args += ["--factcheck", r]
        text = _run("questions.py", *args, *_common(out), ok=(0, 1))
        m = re.search(r"摆好了：(q-[A-Za-z0-9_]+-\d+)", text)
        if m:
            applied["questions"][name] = m.group(1)
            applied["refused"].pop(name, None)
            ans = plan["questions"].get(name, {}).get("answered")
            if ans:                                          # Q04：试走时答过的，记成他在对话里答的（answer 不要依据）
                said = _run("ledger.py", P, "--mapping", _mapping(out), *_common(out), "say", "answer", m.group(1),
                            "--value", ans["value"], "--quote", ans["quote"], "--at", ans["at"])
                applied.setdefault("answered", {})[name] = said.strip().splitlines()[0]
        else:
            applied["refused"][name] = text.strip().splitlines()[0]
    (out / "applied.json").write_text(json.dumps(applied, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"questions": applied["questions"], "refused": applied["refused"]}, ensure_ascii=False, indent=1))


def place_draft2(out: Path) -> None:
    """第二道起草题（阶跃切法六条）：第一道写进定义之后，照那时的定义起草、摆（同一个定义上两道起草题，先写的那道会
    让后一道写不进）。第一道还没写进定义就拒。"""
    out = _guard(out)
    plan = _plan()
    applied = json.loads((out / "applied.json").read_text(encoding="utf-8"))
    state = _read(out)["state"]
    now_def = next(x for x in state["patterns"] if x["name"] == P)["definition"]
    first = (out / "draft-new_step.txt").read_text(encoding="utf-8").rstrip("\n")
    if now_def.rstrip("\n") != first:
        raise SystemExit("不摆：第一道起草题还没写进定义（定义和第一道起草的不一样），等他点了「好」、写完再摆第二道")
    d = _draft_yaml(out, plan, "draft2")
    text = _run("questions.py", "place", P, "--type", "draft", "--draft", d, "--rank", 1,
                "--mapping", f"{P}={_mapping(out)}", *_common(out))
    applied["draft2"] = _qid(text)
    (out / "applied.json").write_text(json.dumps(applied, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(text.strip().splitlines()[0])


def todo_done(out: Path, ids: list[str]) -> None:
    """迁移带着原话的待办（t-5、t-6）在对应起草题写进定义之后删掉（ledger.py todo rm），记进 applied.json，对账表照它
    认作「照办删掉」。已经不在账本里的照记。"""
    out = _guard(out)
    applied = json.loads((out / "applied.json").read_text(encoding="utf-8"))
    led = yaml.safe_load(_mapping(out).read_text(encoding="utf-8"))["session"]
    have = {t["id"] for t in (led.get("user") or {}).get("todos") or ()}
    ids = [applied.get("todo_ids", {}).get(t, t) for t in ids]          # 给标签照迁移时的编号换
    for t in ids:
        if t in have:
            print(_run("ledger.py", P, "--mapping", _mapping(out), *_common(out), "todo", "rm", t).splitlines()[0])
        applied.setdefault("todos_done", [])
        if t not in applied["todos_done"]:
            applied["todos_done"].append(t)
    (out / "applied.json").write_text(json.dumps(applied, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def material(out: Path, dest: Path) -> None:
    out = _guard(out)
    print(_run("days.py", "material", _round_file(out), "--out", dest, "--mapping", _mapping(out),
               "--annotation-dir", _ann(out)))


# ───────────────────────────── report ─────────────────────────────

def _dest(d: dict, applied: dict) -> str:
    k, v = next(iter(d.items()))
    if k == "question":
        qid = applied["questions"].get(v) or "（未摆）"
        return f"题 {v}（{qid}）"
    if k == "draft":
        return f"起草题 {v}（{applied.get('draft', '（未摆）')}）"
    if k == "draft2":
        return f"第二道起草题 {v}（{applied.get('draft2', '第一道写完再摆')}）"
    if k == "tell":
        return f"先告诉他 {v}"
    if k == "todo":
        real = applied.get("todo_ids", {}).get(v, v)
        return f"待办：{real}" + ("" if real == v else f"（决定表里的 {v}）")
    label = {"defn": "已在定义里", "place": "一处的值", "todo": "待办", "first_round": "交给第一轮",
             "days_agent": "逐天判读", "condition": "条件（现在的值）", "reading": "读法（现在的值）",
             "superseded": "不搬·被改口盖掉", "note": "不搬·skill 注记", "dropped": "不搬", "keep": "原样留着"}[k]
    return f"{label}：{v}"


def _check_landed(d: dict, session: dict, applied: dict) -> str:
    """去处在副本上落没落下（一处的值、待办、条件、读法、题）。"""
    k, v = next(iter(d.items()))
    places = (session.get("user") or {}).get("places") or {}
    if k == "place":
        return "✓" if v in places else "✗ 没有这一处"
    if k == "todo":
        v = applied.get("todo_ids", {}).get(v, v)
        if any(t["id"] == v for t in (session.get("user") or {}).get("todos") or []):
            return "✓"
        return "✓ 起草题写完已照办删掉" if v in applied.get("todos_done", ()) else "✗"
    if k == "condition":
        return "✓" if v in (session.get("by_session") or {}).get("conditions", {}) else "✗"
    if k == "reading":
        return "✓" if v in (session.get("by_session") or {}).get("readings", {}) else "✗"
    if k == "question":
        if v in applied["questions"]:
            if v in applied.get("answered_plan", ()):        # 试走时答过的：还要账本里记着他的作答
                return "✓ 记成答过" if f"answer {applied['questions'][v]}" in places else "✗ 摆了没记作答"
            return "✓"
        if v in applied.get("refused", {}):              # 没过核对的不上页面（记成去处，不算没落地；原因列在计数里）
            return "· 没摆（核对没过）"
        return "✗ 没摆（还没核）"
    if k == "draft":
        return "✓" if applied.get("draft") else "✗"
    if k == "draft2":
        return "✓" if applied.get("draft2") else ""
    return ""


def report(out: Path, dest: Path) -> None:
    out = _guard(out)
    plan = _plan()
    applied = json.loads((out / "applied.json").read_text(encoding="utf-8"))
    applied["answered_plan"] = [n for n, q in plan["questions"].items() if q.get("answered")]
    session = yaml.safe_load(_mapping(out).read_text(encoding="utf-8"))["session"]
    sentences, verdicts, conv = ledger_inputs(out)
    planned = {x["key"]: x for x in plan["ledger"]}
    to_migrate = {sentence_key(s) for s in sentences if "to_migrate" in s["to"] or "places" in s["to"]}
    rows, counts, bad = [], {}, []

    def emit(group, ident, short, dests):
        cells = []
        for dd in dests:
            k = list(dd)[0]
            counts.setdefault(group, {}).setdefault(k, 0)
            counts[group][k] += 1
            mark = _check_landed(dd, session, applied)
            if mark.startswith("✗"):
                bad.append(f"{group} {ident}：{_dest(dd, applied)} {mark}")
            cells.append(f"{_dest(dd, applied)} {mark}".strip())
        rows.append((group, ident, short.replace("|", "｜"), "；".join(cells), list(dests[0])[0]))

    for s in sentences:
        k = sentence_key(s)
        x = planned[k]
        tag = "他的话" if k in to_migrate else "skill 的话"
        emit("旧账本", f"{s['where']} {s['date'] or ''} [{k}]（{tag}）", x["short"], x["to"])
    for fid, day, val in verdicts:
        emit("旧账本逐天", f"{fid} {day}", f"{'不算' if val == 'cleared' else '还算'}", [{"place": f"days {fid} {day}"}])
    items = round4_items(out)
    for it in items:
        r = next(r for r in plan["round4"] if r["match"] in it)
        emit("第 4 轮", f"#{r['n']}", it[:60], r["to"])
    trial = {t[0]: t for t in trial_inputs()}
    for x in plan["trial_answers"]:
        t = trial[x["id"]]
        emit("试走作答", x["id"], f"{t[1]}{' ｜ ' + t[2] if t[2] != '-' else ''}"[:80], x["to"])
    rem = {}
    for r in applied["remarks"]:
        rem.setdefault(r["n"], []).append(r)
    od = plan["oneliner_dest"]
    for n, text in oneliner_inputs():
        verdicts_n = "、".join(f"{r['pin']}：{ {'write': '写', 'skip': '省', 'ask': '改成题'}[r['verdict']]}"
                               for r in rem.get(n, []))
        dests = [{"note": "不照搬（他没审、已知有错，§8.5）"},
                 od.get(n) or {"first_round": "第一轮改版照他的作答改时，照 §4.4 重写贴在旁边"}]
        emit("读成 X", f"第 {n} 句（重判：{verdicts_n}）", text[:50], dests)
    for name, ln in ledger_sources(out):
        emit("账本出处（§8.3）", name, ln[:60], [{"keep": "Q03：§8.3 不做"}])

    # 每样东西（不是每个去处）各算一次：按它的第一个去处归类
    items: dict = {}
    for g, _i, _s, _d, first in rows:
        items.setdefault(g, {}).setdefault(first, 0)
        items[g][first] += 1
    # 副本上现在的题与 skill 判的逐天
    from path2_web.annotation import questions as Q
    from path2_web.annotation import ledger as L
    rd = Q.read(_rounds(out), P)
    by_type: dict = {}
    for q in rd.questions:
        by_type[q["type"]] = by_type.get(q["type"], 0) + 1
    done = L.question_answers(session, _read(out), P, rd.questions)        # 页面上答的与对话里记下的（取晚的）
    done_by: dict = {}
    for (_p, qid), v in done.items():
        t = next(q["type"] for q in rd.questions if q["id"] == qid)
        done_by[t] = done_by.get(t, 0) + 1
    sdays = (session.get("by_session") or {}).get("days") or {}
    up = sum(1 for ds in sdays.values() for v in ds.values() if v["value"] == "upheld")
    cl = sum(1 for ds in sdays.values() for v in ds.values() if v["value"] == "cleared")
    lines = ["# 迁移演练对账表（副本）", "",
             f"副本：{out}；代码：{subprocess.run(['git', '-C', str(REPO), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()}",
             "", "「✓」是在副本上核过落下了（一处的值、待办、条件、读法在新账本里，题摆上了）；「·」是题写成了稿、"
             "核对没过不摆；没标的是不落地的去处（已在定义里、先告诉他、交给第一轮、不搬的几类）。", "", "## 计数", ""]
    lines += ["每样东西按它的第一个去处归一次类（条数）：", ""]
    for g, c in items.items():
        lines.append(f"- {g}（{sum(c.values())} 样）：" + "、".join(f"{k} {n}" for k, n in sorted(c.items())))
    lines += ["", "全部去处（一样东西可以去几处，去处次数）：", ""]
    for g, c in counts.items():
        lines.append(f"- {g}：" + "、".join(f"{k} {n}" for k, n in sorted(c.items())))
    lines += ["", f"副本上摆过、没结束的题：{len(rd.questions)} 道，按题型 "
              + "、".join(f"{k} {n}" for k, n in sorted(by_type.items()))
              + f"；其中已答 {len(done)} 道（"
              + ("、".join(f"{k} {n}" for k, n in sorted(done_by.items())) or "无")
              + f"），还等他答 {len(rd.questions) - len(done)} 道。"
              f"skill 判的逐天：还带毛病 {up} 天、不带 {cl} 天。"]
    refused = applied.get("refused", {})
    if refused or applied.get("dropped"):
        lines += ["", "没摆的题（核对没过；核对结果在轮次副本 factcheck/ 下）："
                  + ("；".join(f"{k}：{v.removeprefix('没摆：')[:60]}" for k, v in refused.items()) or "无")
                  + f"。核对后拿掉、不再出的题：{'、'.join(applied.get('dropped', {})) or '无'}。"]
    lines += ["", f"落地核对没过：{len(bad)} 处" + ("" if not bad else "：" + "；".join(bad)), "",
              "## 逐项", "", "| 类 | 哪一条 | 内容（短） | 去处 |", "|---|---|---|---|"]
    lines += [f"| {g} | {i} | {s} | {d} |" for g, i, s, d, _f in rows]
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"写了 {dest}：{len(rows)} 行；落地核对没过 {len(bad)} 处")
    for b in bad:
        print("  ✗", b)


def main() -> None:
    ap = argparse.ArgumentParser(description="票 23 迁移：在副本上照决定表搬、出对账表")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("prepare", "check", "apply", "rehold", "post", "place-draft2", "todo-done", "material", "report"):
        p = sub.add_parser(name)
        p.add_argument("out", help="工作目录（会话临时目录里；不能在主目录或 worktree 里）")
        if name == "prepare":
            p.add_argument("--real", required=True, help="主目录（只读：从它拷出副本）")
        if name in ("material", "report"):
            p.add_argument("--out", dest="dest", required=True)
        if name == "rehold":
            p.add_argument("names", nargs="+", help="改过的题（决定表 questions 段的键）")
        if name == "todo-done":
            p.add_argument("ids", nargs="+", help="照办删掉的待办编号")
        if name == "post":
            p.add_argument("--factcheck", nargs="+", required=True, help="核对员交回的结果（轮次副本 <P>/factcheck/ 里）")
    a = ap.parse_args()
    out = Path(a.out)
    if a.cmd == "prepare":
        prepare(out, Path(a.real).resolve())
    elif a.cmd == "check":
        raise SystemExit(1 if check(_guard(out)) else 0)
    elif a.cmd == "apply":
        apply(out)
    elif a.cmd == "rehold":
        rehold(out, a.names)
    elif a.cmd == "post":
        post(out, [Path(x) for x in a.factcheck])
    elif a.cmd == "place-draft2":
        place_draft2(out)
    elif a.cmd == "todo-done":
        todo_done(out, a.ids)
    elif a.cmd == "material":
        material(out, Path(a.dest))
    else:
        report(out, Path(a.dest))


if __name__ == "__main__":
    main()
