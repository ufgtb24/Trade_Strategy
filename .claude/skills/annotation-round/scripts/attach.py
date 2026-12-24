"""他说的一句话挂在哪个特征下、该和哪些句子比(annotation-round 的只读工具;挂法全在 path2_web/annotation/attach.py,
这里只是外壳)。怎么用见 references/sentence-landing.md。

    S=.claude/skills/annotation-round/scripts/attach.py
    uv run python $S <P> --text "他的原话" [--feature 特征]… [--pattern] [--place 一处的键]…
    uv run python $S <P> --record <记录编号> [--line N] [--feature 特征]… [--pattern] [--place 一处的键]…

- --text:他在对话里说的一句(照他打的字给)。--record:他在页面上写的一条(反馈、样本,或答题时附的话,编号 r-…);
  --line 只看它的第几行(从 1 起)。
- 打印:这句话点名了哪几个特征(照认引用的规则、按特征现在的名字逐字配,不用你判);每个点名的特征下当下有效的句子
  (它的定义、pattern 定义里点名它的、别的特征的定义里写到它的、他在页面上写的、账本里他说的、待办、还摆着没答的
  题、skill 自己的),比的时候这些全部都比。一个特征名都没点到的,列出现有的特征(名字与释义),挂哪由你判。
- --feature:你判的挂在哪个特征下(名字或编号,可给几次),列出那几个特征下的句子;--pattern:你判的挂 pattern(这个
  pattern 的定义全部各行,加别处没挂任何特征的句子)。
- --place:这句话说的是哪一处(账本「一处的值」的键,如 "days f-pc-92 2025-05-08"),列出这一处现在的值(账本与
  页面上的作答取晚的)和 skill 在这一处判的。
- 毛病记录里有「误盖」那一类的(他说过你把不是改口的判成了改口),开头先打印一句:凡新话碰到列出的已有的话,一律
  出题问他。
- 试跑参数:--annotation-dir、--mapping(直接给 mapping 文件)、--apps-pkg、--rounds-dir(题与毛病记录都从它读;
  缺省题读配置的轮次目录、毛病记录读主目录的)。

只读:不写标注、账本、题。读标注只经 read_annotations。读不出时打印「读不了：…」并以 1 退出。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REREAD = "规则：上下文压缩过或记不清时，重读 .claude/skills/annotation-round/SKILL.md 与 references/sentence-landing.md"


def _sections(A) -> tuple:
    """每个特征下的句子按住处分几小节 (住处, 只要它自己的定义 True / 只要别的特征的 False / 不分 None, 小节名),
    和挂 pattern 时的几小节 (住处, 小节名)。A 是 path2_web.annotation.attach。"""
    per_feature = (
        (A.FEATURE_DEF, True, "它的定义"),
        (A.PATTERN_DEF, None, "pattern 定义里点名它的"),
        (A.FEATURE_DEF, False, "别的特征的定义里写到它的"),
        (A.PAGE, None, "他在页面上写的"),
        (A.SAID, None, "账本里他说的（一处现在的值，和页面上的作答取晚的）"),
        (A.TODO, None, "待办（盖不盖不按特征判，列出来只为你看得见）"),
        (A.QUESTION, None, "还摆着、没答的题"),
        (A.SKILL, None, "skill 自己的（不是他的话：他纠正的是这些，就换掉它，不记成他改口）"),
    )
    per_pattern = (
        (A.PATTERN_DEF, "pattern 定义（全部各行）"),
        (A.PAGE, "他在页面上写的、没点名任何特征的"),
        (A.SAID, "账本里他说的、没挂任何特征的"),
        (A.TODO, "待办、没点名任何特征的（盖不盖不按特征判）"),
        (A.QUESTION, "还摆着、没答、没点名任何特征的题"),
        (A.SKILL, "skill 自己的、没挂任何特征的（不是他的话）"),
    )
    return per_feature, per_pattern


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="一句话挂在哪个特征下、该和哪些句子比(只读)")
    ap.add_argument("pattern", help="标注里的 pattern 名")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="他在对话里说的一句")
    src.add_argument("--record", help="他在页面上写的一条:反馈、样本或回答记录的编号")
    ap.add_argument("--line", type=int, help="--record 只看第几行(从 1 起)")
    ap.add_argument("--feature", action="append", default=[], help="你判的挂在哪个特征下(名字或编号,可给几次)")
    ap.add_argument("--pattern", dest="as_pattern", action="store_true", help="你判的挂 pattern")
    ap.add_argument("--place", action="append", default=[], help="这句话说的是哪一处(一处的值的键,可给几次)")
    ap.add_argument("--annotation-dir", help="标注目录(试跑用)")
    ap.add_argument("--mapping", help="直接给 mapping 文件(试跑用)")
    ap.add_argument("--apps-pkg", default="path2_apps", help="app 所在的包(试跑用)")
    ap.add_argument("--rounds-dir", help="轮次目录(试跑用;题与毛病记录都从它读)")
    return ap


def _mapping_file(a):
    """这个 pattern 的 mapping 文件;还没有 app 为 None(没有账本那几样)。"""
    if a.mapping:
        return Path(a.mapping)
    from path2_web.annotation.revision import _find_mapping
    from path2_web.discovery import PatternRegistry
    from path2_web.mapping import mapping_path
    found = _find_mapping(a.pattern, PatternRegistry(a.apps_pkg))
    return mapping_path(found[1]) if found is not None else None


def _nth(a, lines: list):
    """--line 说的那一行。"""
    if not 1 <= a.line <= len(lines):
        raise ValueError(f"{a.record} 没有第 {a.line} 行(共 {len(lines)} 行)")
    return lines[a.line - 1]


def _renamed(text: str, features: list, by_name: dict) -> list:
    """附话里写着的旧名 [(旧名, 现在的名字)]:答题时标的字存下来只剩字,特征后来改了名,认引用认不到它(没标的字只认
    现在的名字)。只告知,挂不挂由会话判。已经认出的名字里的字不算(「高位派发」里的「派发」),长的旧名先占;一个字的旧名、现在
    指向几个不同名字的、又给别的特征用着的不列。"""
    from path2_web.annotation.mentions import mentions
    now = {f["id"]: (f.get("name") or "").strip() for f in features}
    for m in mentions(text, None, features):
        text = text[:m.s] + "\n" * (m.e - m.s) + text[m.e:]
    out = []
    for old in sorted(by_name, key=len, reverse=True):
        names = {now[fid] for fid in by_name[old] if fid in now}
        if len(old) > 1 and len(names) == 1 and old not in now.values() and old in text:
            out.append((old, names.pop()))
            text = text.replace(old, "\n" * len(old))
    return out


def _sentence(a, state: dict) -> tuple:
    """(给 named 的 body, 记录种类, 退出的各处, 给人看的原话)。--record 的从标注里取:反馈、样本带主动引用与退出,
    --line 只取那一行;回答记录的附话是纯文字(他标的记号不存,只存字)。"""
    from path2_web.annotation import store
    if a.text is not None:
        return a.text, None, (), a.text
    for c in state["charts"]:
        for kind, key in (("feedback", "feedback"), ("sample", "samples")):
            for v in c.get(key) or ():
                if v["id"] != a.record:
                    continue
                if a.line is None:
                    m = store.text_marks(kind, v)
                    return m["body"], kind, m["exits"], m["text"]
                lines = v["lines"] if "lines" in v else [{"body": [s] if s else []}
                                                          for s in (v.get("note") or "").split("\n")]
                m = store.body_marks(_nth(a, lines)["body"])
                return m["body"], kind, m["exits"], m["text"]
    for r in state.get("replies") or ():
        if r["id"] == a.record:
            text = r.get("note") or ""
            if a.line is not None:
                text = _nth(a, text.split("\n"))
            return text, None, (), text
    raise ValueError(f"标注里没有记录 {a.record}(反馈、样本或回答记录的编号)")


def _brief(e) -> str:
    """一句句子写成一行。"""
    text = " ".join(e.text.split())
    return f"- {e.ref}" + (f"：{text}" if text else "") + (f"（{e.note}）" if e.note else "")


def _feature_block(out: list, title: str, fids: tuple, items: list, pattern: str) -> None:
    from path2_web.annotation import attach as A
    out += ["", f"## {title}", "",
            f"挂哪处由你判：讲它是什么 → 它的定义；讲它在 {pattern} 里起什么作用 → pattern 定义、点名它。"
            "比的时候下面全部都比。"]
    scope = A.in_scope(items, fids)
    if not scope:
        out += ["", "这个特征下还没有句子。"]
        return
    for home, own, name in _sections(A)[0]:
        rows = [e for e in scope if e.home == home and (own is None or (e.owner in fids) == own)]
        if rows:
            out += ["", f"### {name}", "", *(_brief(e) for e in rows)]


def _pattern_block(out: list, pattern: str, items: list) -> None:
    from path2_web.annotation import attach as A
    scope = A.pattern_scope(items)
    out += ["", f"## 挂 pattern「{pattern}」", "", "比的时候下面全部都比。"]
    for home, name in _sections(A)[1]:
        rows = [e for e in scope if e.home == home]
        if rows:
            out += ["", f"### {name}", "", *(_brief(e) for e in rows)]


def _place_block(out: list, keys: list, values: dict, by_session: dict) -> None:
    from path2_web.annotation import ledger as L
    out += ["", "## 同一处现在的值", ""]
    for key in keys:
        kind, target = L.parse_place(key)
        key = " ".join([kind, *target])
        v = values.get(key)
        out.append(f"- {key}：" + (f"{v.value}（{'页面上' if v.source == 'page' else '对话里'} {v.at or '时刻不明'}）"
                                   + (f"「{v.quote}」" if v.quote else "") if v else "还没有他说的值"))
        if kind == "days":
            mine = ((by_session.get("days") or {}).get(target[0]) or {}).get(target[1])
            if mine:
                out.append(f"  - skill 判的：{mine.get('value')}" + (f"（{mine['why']}）" if mine.get("why") else ""))


def _misjudged(rounds) -> list:
    """毛病记录里「误盖」那一类的编号(不是毛病的不算)。"""
    from path2_web.annotation import attach as A
    from path2_web.annotation import tool_bugs as T
    if rounds is None:
        rounds = T.rounds_dir_of(T.main_checkout(Path(__file__).resolve().parent))
    return [e["id"] for e in T.read(rounds).entries
            if e.get("category") == A.MISJUDGED and e.get("status") != T.UNFOUNDED]


def run(a, cfg: dict | None = None) -> str:
    """照参数读好标注、账本、题,返回要打印的 Markdown;读不出抛 ValueError。"""
    from path2_web.annotation import attach as A
    from path2_web.annotation import ledger as L
    from path2_web.annotation import question_refs as R
    from path2_web.annotation import questions as Q
    from path2_web.annotation.ledger_legacy import LedgerError, find_feature
    from path2_web.annotation.store import read_annotations, record_history
    from path2_web.config import load_config, rounds_dir, with_annotation_dir

    cfg = cfg if cfg is not None else load_config()
    if a.annotation_dir:
        cfg = with_annotation_dir(cfg, a.annotation_dir)
    read = read_annotations(cfg)
    state, hist = read["state"], read["name_history"]
    features = state["features"]
    rounds = Path(a.rounds_dir).resolve() if a.rounds_dir else None
    reading = Q.read(rounds if rounds is not None else rounds_dir(cfg), a.pattern)
    path = _mapping_file(a)
    led = L.load(path) if path is not None else L.read_session(None)
    values = L.now(led.session, L.page_values(read, a.pattern))
    _left, gone = R.waiting(Q.unanswered(reading.questions, Q.current_answers(read, led.session, a.pattern,
                                                                              reading.questions)), record_history(cfg))
    items = A.entries(state, a.pattern, session=led.session, values=values,
                      questions=[q for q in reading.questions if q not in gone],
                      history=hist["by_name"], gone=A.survivors(hist))

    body, kind, exits, shown = _sentence(a, state)
    found = A.named(body, features, kind=kind, history=hist["by_name"], exits=exits)
    out = [f"# 这句话挂在哪、和哪些句子比（pattern {a.pattern}）", "", f"原话：{' '.join(shown.split())}"]
    bugs = _misjudged(rounds)
    if bugs:
        out += ["", f"**你误盖过一次**（毛病记录 {'、'.join(bugs)}）：凡这句话碰到下面列出的已有的话，一律出 "
                    "`supersession` 题问他，不自己判改口还是补充。"]
    out += ["", "## 点名的特征（照认引用的规则、按现在的名字逐字配，不用你判）", ""]
    if found:
        out += [f"- 「{n.name}」（{'、'.join(n.fids)}）：对上「{'」「'.join(n.words)}」" for n in found]
    else:
        out.append("没有：挂哪由你判（references/sentence-landing.md「挂哪个特征」），判好了带 --feature 或 --pattern "
                   "重跑。现有的特征（名字：释义）：")
        from path2_web.annotation.feature_definition import parse_definition
        for f in features:
            d = parse_definition(f.get("definition"))
            gloss = d.gloss.text if d.gloss else "；".join(x.strip() for x in (f.get("definition") or "").split("\n")
                                                          if x.strip())
            out.append(f"- {f.get('name')}：{' '.join(gloss.split()) or '（没有定义）'}")
    if a.record and a.record.startswith("r-"):
        out += [f"- 附话里的「{old}」是「{new}」以前的名字：说的是它就带 --feature 重跑"
                for old, new in _renamed(shown, features, hist["by_name"])]
    for n in found:
        _feature_block(out, f"「{n.name}」下当下有效的句子", n.fids, items, a.pattern)
    for key in a.feature:
        try:
            f = find_feature(key, features)
        except LedgerError as e:
            raise ValueError(str(e)) from None
        _feature_block(out, f"你判的：挂在「{f.get('name')}」下", A.same_name(features, f["id"]), items, a.pattern)
    if a.as_pattern:
        _pattern_block(out, a.pattern, items)
    if a.place:
        _place_block(out, a.place, values, led.by_session)
    if reading.unreadable:
        out += ["", "题目录里读不出的文件（不在上面）：" + "；".join(f"{w}（{why}）" for w, why in reading.unreadable)]
    return "\n".join(out)


def main(argv=None, cfg: dict | None = None) -> int:
    """命令行入口;cfg 缺省读网页那份配置(测试传临时标注目录的配置)。"""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:      # 从仓库根以外的目录调起时也找得到 path2_web
        sys.path.insert(0, str(root))
    a = _parser().parse_args(argv)
    try:
        print(run(a, cfg))
        code = 0
    except (ValueError, OSError) as e:      # LedgerError 是 ValueError
        print(f"读不了：{e}")
        code = 1
    print(REREAD)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
