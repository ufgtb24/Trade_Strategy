"""票 02 的核对:抽出 standing 前后,brief 的 text / lines / unclean / record、再跑一次的结果、轮次目录里全部文件,
在四个场景上逐字相同。

    uv run python .scratch/page-header-redesign/evidence/02/compare_brief.py <改前的提交> <临时目录>

改前的 tool_fixes.py 用 git show <改前的提交> 取出来另行载入;两边各在自己的临时主目录与轮次目录上跑同一个场景,
git 提交时刻固定(提交号两边相同)。唯一允许的差别是 decline 写的那一条 history 时刻(它取墙上时钟、不收 now),
与 brief 无关。"""
import copy, importlib.util, os, shutil, sys, json
os.environ["GIT_AUTHOR_DATE"] = os.environ["GIT_COMMITTER_DATE"] = "2026-12-14T00:00:00+0000"
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "tests" / "path2_web"))
import tests.path2_web.test_annotation_tool_fixes as T
from path2_web.annotation import tool_bugs as tb, tool_fixes as new_tf

def load_old():
    import subprocess, tempfile
    code = subprocess.run(["git", "show", f"{sys.argv[1]}:path2_web/annotation/tool_fixes.py"], check=True,
                          capture_output=True, text=True).stdout
    path = Path(tempfile.mkdtemp()) / "old_tool_fixes.py"
    path.write_text(code, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("old_tool_fixes", path)
    m = importlib.util.module_from_spec(spec); sys.modules["old_tool_fixes"] = m; spec.loader.exec_module(m); return m
old_tf = load_old()

def scenario_all(w):
    w.fixed(tb.SAID, summary="以后给你看的东西里不会再出现内部词")
    w.fixed(tb.MOVED_OUT, summary="上次挪出去的那道题这次能摆了")
    w.fixed(tb.COUNTED, summary="没答的题不会再越攒越多")
    w.fixed(tb.SPOTTED, summary="对话里的一处说法")
    w.fixed(tb.SAID, summary="页面上答题那一块挪到右边", tier="notice")
    a = w.bug(tb.SAID); w.mark(a, tb.ASKED, summary="这类毛病要修，就得让工具每轮多问你一题", tier="question")
    o = w.bug(tb.SAID); w.mark(o, tb.UNFIXABLE, summary="按特征名挂话那处还没修好", note="重放对不上")
    t = w.bug(tb.MOVED_OUT); w.mark(t, tb.UNFIXABLE, note="一"); w.mark(t, tb.UNFIXABLE, summary="切法那处修不了", note="二")
    u = w.bug(tb.SAID); w.mark(u, tb.UNFOUNDED, summary="查下来是我判错了", note="判错")
    ib = w.bug(tb.SPOTTED); w.mark(ib, tb.UNFIXABLE, note="没找到原因")
    w.bug(tb.SAID)
    n = w.fixed(tb.SAID, summary="不要的这条"); new_tf.decline(w.repo, w.rounds, n, "不要", machine="pc")
    g = w.bug(); w.mark(g, tb.FIXED, summary="被挡的", tier="direct"); held = w.fix(g, {"held.txt": "x\n"})
    w.fixed(summary="反馈 f-pc-92 那处修好了")
    x = w.bug(); w.mark(x, tb.FIXED, summary="没提交的", tier="direct")
    q = w.fixed(summary="档不对", tier="question")
    return dict(tainted=[new_tf.Tainted(batches=("pc-20261214T070809.123Z-5",), commits=(held,))])

def scenario_running(w):
    w.fixed(); late = w.fixed(); w.bug()
    import datetime as dt
    started = dt.datetime.fromisoformat(tb.get(w.rounds, late)["history"][-1]["at"].replace("Z", "+00:00"))
    return dict(running_since=started)

def scenario_only_open(w):
    w.bug(); return {}

def scenario_empty(w):
    return {}

def run(scn, tmp, which):
    w = T.World(tmp)
    kw = scn(w)
    tf = old_tf if which == "old" else new_tf
    br = tf.brief(w.repo, w.rounds, T.P, machine="pc", allowed=T.OK_WORDS, now=T._t(200 + w.n), **kw)
    again = tf.brief(w.repo, w.rounds, T.P, machine="pc", allowed=T.OK_WORDS, now=T._t(500 + w.n), **kw)
    files = sorted((p.relative_to(w.rounds).as_posix(), p.read_text()) for p in w.rounds.rglob("*") if p.is_file())
    def norm(s): return s.replace(str(tmp), "<tmp>")
    return [norm(br.text), [norm(l) for l in br.lines], br.unclean, br.record, norm(again.text),
            [norm(l) for l in again.lines], again.record, files]

base = Path(sys.argv[2])
ok = True
for scn in (scenario_all, scenario_running, scenario_only_open, scenario_empty):
    outs = {}
    for which in ("old", "new"):
        tmp = base / f"{scn.__name__}-{which}"
        shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
        outs[which] = run(scn, tmp, which)
    # sha 不同(不同仓库的提交时刻相同、内容相同 → sha 相同);直接比
    def strip_time(out):
        return out[:7] + [[(f, [x for x in t.splitlines() if '"at"' not in x]) for f, t in out[7]]]
    same = outs["old"] == outs["new"]
    same_but_time = strip_time(outs["old"]) == strip_time(outs["new"])
    ok &= same_but_time
    print(scn.__name__, "same" if same else ("same except history times" if same_but_time else "DIFF"))
    if not same:
        for i, (a, b) in enumerate(zip(outs["old"], outs["new"])):
            if a == b:
                continue
            if i == 7:          # 轮次目录里的文件:逐个报不同的那几个,只报 history 时刻以外的差别
                for (fa, ta), (fb, tb_) in zip(a, b):
                    if (fa, ta) != (fb, tb_):
                        la = [x for x in ta.splitlines() if '"at"' not in x]
                        lb = [x for x in tb_.splitlines() if '"at"' not in x]
                        print("  file", fa, "only history time differs" if la == lb and fa == fb else "DIFFERS BEYOND TIME")
            else:
                print("  part", i, "differs")
print("ALL SAME (history times aside)" if ok else "DIFFERENT")
