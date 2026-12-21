"""另开窗口修标注工具的毛病:查询(path2_web/annotation/fix_window.py)与开窗、认领的脚本
(.claude/skills/annotation-fix/scripts/window.py)。

绝不真弹窗、不碰真对话:每条测试都在假的 home 目录里跑(autouse),那里的 ghostty 只记下参数、把要起的对话写进
「活着的对话」,claude 只照着打印;PATH 里只剩假的命令和系统目录,代理是测试自己开的一个本地端口。
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import socket
import subprocess
import tempfile
from pathlib import Path

import pytest

from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".claude/skills/annotation-fix/scripts/window.py"
ROUND_SKILL = REPO / ".claude/skills/annotation-round/SKILL.md"
AGENTS = F.agents                 # conftest 换成一问就失败的;这里的 claude 是假的,用回真的那个函数
ME = "11111111-aaaa-bbbb-cccc-000000000001"
OLD = "22222222-aaaa-bbbb-cccc-000000000002"

GHOSTTY = """#!/bin/bash
# 假的:一行记一个参数;要起的对话登记成活着的(没有 up 这个文件时不登记,像停在某个要他按的页面)
printf '%s\\n' "$@" > "$HOME/ghostty.args"
cp "${@: -1}" "$HOME/ghostty.script"
[ -e "$HOME/up" ] || exit 0
id=$(grep -oE -- '(--session-id|-r) [0-9a-f-]{36}' "${@: -1}" | cut -d' ' -f2)
printf '[{"pid": 77, "sessionId": "%s", "status": "busy"}]' "$id" > "$HOME/agents.json"
"""


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """假的 home 目录(见开头);返回它。代理端口开着,ghostty 起得来。"""
    h = tmp_path / "home"
    (h / ".local/bin").mkdir(parents=True)
    for name, body in (("ghostty", GHOSTTY), ("claude", '#!/bin/bash\ncat "$HOME/agents.json"\n')):
        f = h / ".local/bin" / name
        f.write_text(body, encoding="utf-8")
        f.chmod(0o755)
    (h / "agents.json").write_text("[]", encoding="utf-8")
    (h / "up").touch()
    monkeypatch.setenv("HOME", str(h))
    monkeypatch.setenv("PATH", f"{h / '.local/bin'}:/usr/bin:/bin")
    monkeypatch.delenv("CLAUDE_CODE_MESSAGING_SOCKET", raising=False)
    monkeypatch.setattr(F, "agents", AGENTS)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))         # 窗口里跑的脚本写在这里:假的不会去跑、不会自己删掉
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        (h / ".bashrc").write_text(f"export https_proxy=http://127.0.0.1:{s.getsockname()[1]}\necho 代理已启用\n", encoding="utf-8")
        yield h


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """当主目录用的临时仓库。"""
    r = tmp_path / "main"
    r.mkdir()
    _git(r, "init", "-q", "-b", "work")
    _git(r, "commit", "-q", "--allow-empty", "-m", "init")
    monkeypatch.setattr(tb, "main_checkout", lambda start: r)
    return r


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@example.invalid", "-c", "user.name=t", "-c",
                    "commit.gpgsign=false", *args], check=True, capture_output=True)


@pytest.fixture
def cli(repo, monkeypatch):
    """window.py 的 main:轮次目录是临时主目录里的,机器名 pc。"""
    import path2_web.config as config
    monkeypatch.setattr(config, "load_config", lambda: {**config.DEFAULT_CONFIG, "machine": "pc"})
    spec = importlib.util.spec_from_file_location("_annotation_fix_window", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "WAIT", 0.5)
    return mod


def _said(repo, summary, **kw):
    return tb.record_said(tb.rounds_dir_of(repo), rnd="p/2026-12-18-1", step="两轮之间", quotes=["原话"], machine="pc",
                          summary=summary, **kw)


def _own(repo, e, session, machine="pc", at="2026-12-20T10:00:00.000Z"):
    tb.put(tb.rounds_dir_of(repo), [e["id"]], window={"session": session, "machine": machine, "at": at})


def _owner_of(repo, e):
    return tb.get(tb.rounds_dir_of(repo), e["id"]).get("window", {}).get("session")


def _alive(home, *rows):
    (home / "agents.json").write_text(json.dumps([{"pid": 40 + i, "sessionId": s, "status": st}
                                                  for i, (s, st) in enumerate(rows)]), encoding="utf-8")


def _transcript(home, session, *records):
    f = home / ".claude/projects/-some-dir" / f"{session}.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    return f


# ---------------------------------------------------------------- 开窗

def test_open_pops_a_new_window_and_hands_it_the_ids(cli, repo, home, capsys):
    """新开:从主目录弹窗,窗口里用交互的 bash 起对话,开场白带编号;登记了才算开成,这一条归它。脚本一跑就删掉自己。"""
    e = _said(repo, "拨到某一天会变回 …")
    assert cli.main(["open", e["id"]]) == 0
    out = capsys.readouterr().out
    args = (home / "ghostty.args").read_text(encoding="utf-8").splitlines()
    assert args[:5] == ["+new-window", f"--working-directory={repo}", "-e", "bash", "-i"] and len(args) == 6
    lines = (home / "ghostty.script").read_text(encoding="utf-8").splitlines()
    session = _owner_of(repo, e)
    assert lines == ['rm -f -- "${0:?}"', f"claude --session-id {session} --name '修标注工具' '/annotation-fix {e['id']}'", "exec bash"]
    assert "维修窗口开在 pc 上，叫「修标注工具」，先改这件：拨到某一天会变回 …" in out


def test_open_without_ids_always_starts_afresh(cli, repo, home, capsys):
    """交还那句之后的「修」不带编号:就算有窗口关掉时手上还有没修完的,也新开一个收齐清单的。"""
    e = _said(repo, "一处")
    _own(repo, e, OLD)
    _transcript(home, OLD)
    assert cli.main(["open"]) == 0
    assert re.search(r"--session-id \S+ --name '修标注工具' /annotation-fix$",
                     (home / "ghostty.script").read_text(encoding="utf-8"), re.M)
    assert _owner_of(repo, e) == OLD and "推荐怎么改" in capsys.readouterr().out


def test_open_resumes_a_closed_window_with_everything_it_had_left(cli, repo, home):
    """窗口关了、手上还有没修完的:用原来的编号重开,开场白带上归它的全部没修完的,不只他刚说的那条;记录找不到的起新的。"""
    was, now, done = _said(repo, "手上的"), _said(repo, "刚说的"), _said(repo, "修完了的")
    for e in (was, done):
        _own(repo, e, OLD)
    tb.update(tb.rounds_dir_of(repo), done["id"], machine="pc", status=tb.FIXED)
    _transcript(home, OLD)
    assert cli.main(["open", now["id"]]) == 0
    assert f"claude -r {OLD} '/annotation-fix {now['id']} {was['id']}'" in (home / "ghostty.script").read_text(encoding="utf-8")
    assert _owner_of(repo, now) == _owner_of(repo, was) == OLD
    (home / "agents.json").write_text("[]", encoding="utf-8")
    (home / ".claude/projects/-some-dir" / f"{OLD}.jsonl").unlink()
    assert cli.main(["open", now["id"]]) == 0
    assert _owner_of(repo, now) != OLD


def test_open_hands_over_to_a_window_that_is_still_open(cli, repo, home, capsys):
    """窗口开着(哪怕手上的都修完了):不弹第二个,这条归它,打印发给它的话和收信地址。"""
    done, e = _said(repo, "修完了的"), _said(repo, "新说的")
    _own(repo, done, OLD)
    tb.update(tb.rounds_dir_of(repo), done["id"], machine="pc", status=tb.FIXED)
    _alive(home, (OLD, "idle"))
    assert cli.main(["open", e["id"]]) == 0
    out = capsys.readouterr().out
    assert f"uds:/run/user/{os.getuid()}/cc-socks/40.sock" in out and f"- {e['id']} 新说的" in out
    assert "不用再问他要不要一起修" in out
    assert _owner_of(repo, e) == OLD and not (home / "ghostty.args").exists()


def test_open_without_ids_hands_over_everything_not_in_a_window(cli, repo, home, monkeypatch, capsys):
    """窗口开着、他没点哪一件:没在窗口手上的都归它、逐条列出,叫它收齐了讲给他听;之后收窄放回的不说「他说过要修」。"""
    a, b, far = _said(repo, "甲"), _said(repo, "乙"), _said(repo, "在另一台修着的")
    _own(repo, a, OLD)
    _own(repo, far, "s-far", machine="upc")
    _alive(home, (OLD, "idle"))
    assert cli.main(["open"]) == 0
    out = capsys.readouterr().out
    assert _owner_of(repo, b) == OLD and _owner_of(repo, far) == "s-far"
    assert f"转来 1 条，已归这个窗口，排在手上那件后面：\n- {b['id']} 乙\n" in out and "他点头才动手" in out
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OLD)
    assert cli.main(["here", a["id"], "--only"]) == 0
    assert f"放回清单：{b['id']} 乙\n" in capsys.readouterr().out


def test_narrowing_flags_what_was_handed_over_later(cli, repo, home, monkeypatch, capsys):
    """窗口开着时转进来的,收窄时没点到也放回清单,但单独标明:他说过要修,别悄悄漏掉。"""
    a, late = _said(repo, "甲"), _said(repo, "后来转来的")
    _own(repo, a, ME)
    _alive(home, (ME, "idle"))
    assert cli.main(["open", late["id"]]) == 0 and _owner_of(repo, late) == ME
    capsys.readouterr()
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    assert cli.main(["here", a["id"], "--only"]) == 0
    assert f"放回清单：{late['id']} 后来转来的（标注窗口后来转进来的，他说过要修" in capsys.readouterr().out
    assert _owner_of(repo, late) is None


def test_open_sends_nothing_when_the_same_session_is_open_twice(cli, repo, home, capsys):
    e = _said(repo, "新说的")
    _own(repo, e, OLD)
    _alive(home, (OLD, "idle"), (OLD, "idle"))
    assert cli.main(["open", e["id"]]) == 0
    out = capsys.readouterr().out
    assert "不发消息" in out and "uds:" not in out and not (home / "ghostty.args").exists()


def test_open_that_does_not_come_up_gives_a_line_to_paste(cli, repo, home, capsys):
    """没开成给一条能粘贴的命令,这一条谁也不归,不再试第二次。对话没登记(停在要他按的页面)的,先请他看一眼弹没弹;弹窗的
    命令本身失败的肯定没弹,不叫他去找,写给窗口的脚本也不留。"""
    e = _said(repo, "一处")
    paste = f"cd {repo} && claude --name '修标注工具' '/annotation-fix {e['id']}'"
    (home / "up").unlink()
    assert cli.main(["open", e["id"]]) == 1
    out = capsys.readouterr().out
    assert paste in out and "有就照它的提示按完，不用再贴命令" in out and _owner_of(repo, e) is None
    (home / "up").touch()
    (home / ".local/bin/ghostty").write_text("#!/bin/bash\nexit 1\n", encoding="utf-8")       # 没有正在跑的 ghostty 时就这样
    before = set(home.parent.glob("annotation-fix-*.sh"))
    assert cli.main(["open", e["id"]]) == 1
    out = capsys.readouterr().out
    assert paste in out and "看一眼" not in out and _owner_of(repo, e) is None
    assert set(home.parent.glob("annotation-fix-*.sh")) == before


def test_open_does_not_pop_a_window_without_the_proxy(cli, repo, home, capsys):
    """~/.bashrc 里设着代理、端口却连不上:不弹窗。"""
    e = _said(repo, "一处")
    with socket.socket() as s:                                      # 占一个端口又放开:没有人在听
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    (home / ".bashrc").write_text(f"export https_proxy=http://127.0.0.1:{port}\necho 代理已启用\n", encoding="utf-8")
    assert cli.main(["open", e["id"]]) == 1
    assert "代理没开" in capsys.readouterr().out and not (home / "ghostty.args").exists() and _owner_of(repo, e) is None


@pytest.mark.parametrize("answer", ["出错了", '{"error": "合法的 JSON,不是列表"}'])
def test_nothing_is_done_when_it_cannot_tell_what_is_open(cli, repo, home, monkeypatch, capsys, answer):
    """查活着的对话没查成:当成没开,open 会把开着的那个再开一遍、here 会抢走它手上的,所以都不做。只读的打印照常。"""
    e = _said(repo, "一处")
    _own(repo, e, OLD)
    _transcript(home, OLD)
    (home / "agents.json").write_text(answer, encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    for args in (["open", e["id"]], ["here"], ["here", e["id"]]):
        assert cli.main(args) == 1
        assert "查不到现在开着哪些对话" in capsys.readouterr().out
    assert _owner_of(repo, e) == OLD and not (home / "ghostty.args").exists()
    assert F.list_lines(F.look(tb.rounds_dir_of(repo), lambda: repo, "pc"), in_window=False)[0] == "没修的 1 条"


def test_dry_run_only_prints(cli, repo, home, capsys):
    e = _said(repo, "一处")
    assert cli.main(["open", e["id"], "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert f"{home}/.local/bin/ghostty +new-window --working-directory={repo} -e bash -i" in out
    assert f"'/annotation-fix {e['id']}'" in out and "exec bash" in out
    assert not (home / "ghostty.args").exists() and _owner_of(repo, e) is None
    assert cli.main(["open", "pc-20261214T000000.000Z", "--dry-run"]) == 1        # 没有这一条


# ---------------------------------------------------------------- 认领

def test_here_claims_and_says_where_the_copy_is(cli, repo, home, monkeypatch, capsys):
    """不带编号:没修的、没归别的活着的窗口的都认下。带编号:这几条归它,原来归它的照旧(压缩后照原编号再跑一次不丢活);
    --only 才把没点到的放回清单。打印出自哪段记录、他放下的事,副本在就叫先进去,不在就说建在哪。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    a = _said(repo, "甲", session="s-1", held="CBUS 要拨到 01-31")
    b, other, far = _said(repo, "乙"), _said(repo, "归别的窗口的"), _said(repo, "在另一台修着的")
    _own(repo, b, OLD)                                              # 原来的窗口关了
    _own(repo, other, "33333333-x")
    _own(repo, far, "44444444-x", machine="upc")
    _alive(home, ("33333333-x", "busy"))
    seen = _transcript(home, "s-1")
    assert cli.main(["here"]) == 0
    out = capsys.readouterr().out
    assert [_owner_of(repo, e) for e in (a, b, other, far)] == [ME, ME, "33333333-x", "44444444-x"]
    assert "已经有一个维修窗口开着" in out and "手上：归别的窗口的" in out
    assert str(seen) in out and "CBUS 要拨到 01-31" in out
    copy = repo / ".claude/worktrees/fix-11111111"
    assert f"还没有副本：动手前先建在 {copy}" in out
    copy.mkdir(parents=True)
    _alive(home)
    assert cli.main(["here", a["id"]]) == 0
    out = capsys.readouterr().out
    assert _owner_of(repo, a) == _owner_of(repo, b) == ME and "归这个窗口的 2 条" in out and "放回清单" not in out
    assert cli.main(["here", a["id"], "--only"]) == 0
    out = capsys.readouterr().out
    assert "归这个窗口的 1 条" in out
    assert _owner_of(repo, a) == ME and _owner_of(repo, b) is None and f"放回清单：{b['id']} 乙\n" in out
    assert f"副本在 {copy}：先进这个副本再动手" in out and "已经有一个维修窗口" not in out


# ---------------------------------------------------------------- 清单与推荐

def test_noted_line_recommends_by_whether_it_can_be_swapped_in_now():
    """没有开着的轮:都推荐现在修。开着轮:文件全在页面目录下的推荐现在修,其余(没写文件的也算)推荐先放着。"""
    def line(rounds_open, *files, **kw):
        return F.noted_line({"summary": "这个序号\n是谁写的？", "quotes": [], "files": list(files)}, rounds_open, **kw)
    now = ("📝 **记下了**：这个序号 是谁写的？推荐现在修，回「修」就另开窗口改，你接着标；不回先放着，记错了说「不算」。")
    page, rule = "path2_web_ui/src/a.vue", ".claude/skills/annotation-round/SKILL.md"
    assert line(False) == line(False, rule) == line(True, page) == line(True, f"/x/{page}") == now
    assert line(True) == line(True, page, rule) and "推荐先放着，交还时我再提：这一轮里就算改好了，也要等交还才换得上" in line(True)
    assert "修" not in line(False, in_window=True) and "说「不算」" in line(False, in_window=True)


def test_board_sorts_the_list_by_commits_and_by_window(repo, home, monkeypatch):
    """还没修的按提交认(带编号的合进来就算修好,状态没人改也一样),一行两个编号的认不出;标成修好的,在哪台标的都算;窗口
    在做、停着等他、关了、在别的机器上各是一种。"""
    rounds = tb.rounds_dir_of(repo)
    names = ("没归过", "在做", "等他", "关了", "别处", "合了", "一行俩", "别的机器修的", "本机标的")
    e = {n: _said(repo, n) for n in names}
    for n, s in (("在做", "s-busy"), ("等他", "s-idle"), ("关了", "s-gone")):
        _own(repo, e[n], s)
    _own(repo, e["别处"], "s-far", machine="upc", at="2026-12-20T15:03:00.000Z")
    _alive(home, ("s-busy", "busy"), ("s-idle", "idle"), ("not-a-window", "busy"))
    _git(repo, "commit", "-q", "--allow-empty", "-m", "修", "-m", tb.trailer_line(e["合了"]["id"]))
    _git(repo, "commit", "-q", "--allow-empty", "-m", "修", "-m", f"Tool-Bug: {e['一行俩']['id']}, {e['没归过']['id']}")
    tb.update(rounds, e["别的机器修的"]["id"], machine="upc", status=tb.FIXED)
    tb.update(rounds, e["本机标的"]["id"], machine="pc", status=tb.FIXED)
    b = F.look(rounds, lambda: repo, "pc")
    got = {x["summary"]: x for x in b.entries}
    assert [x["summary"] for x in b.left] == ["没归过", "在做", "等他", "关了", "别处", "一行俩"]
    assert [b.state(got[n]) for n in names[:5]] == [None, F.WORKING, F.WAITING, F.CLOSED, F.ELSEWHERE]
    assert [n for n in names if b.done(got[n])] == ["合了", "别的机器修的", "本机标的"]
    assert [F.is_window(b.entries, s) for s in ("s-idle", "not-a-window", None)] == [True, False, False]
    text = "\n".join(F.list_lines(b, in_window=False))
    first, second = text.index("在维修窗口里的 3 条"), text.index("14 天内修好的 3 条")
    assert text.startswith("没修的 3 条\n") and text.index(" 关了（") < first < text.index("| 等他（") < second < text.index("| 合了")
    assert "写明「这件早记着了」" in text and "说「直接改」也一样，不在这个对话里动文件" in text
    assert F.OPEN in text and F.OPEN not in "\n".join(F.list_lines(b, in_window=True))
    assert "在 upc 上修着，12-20" in text and "刷新了还是旧的，多半是这台没更新代码" in text
    assert f"`{tb.TRAILER_KEY}: <编号>`" in F.repair_lines(b)[-1] and len(F.repair_lines(b)) == 8
    monkeypatch.setattr(F, "RECENT_DAYS", -1)                       # 当成都是很久以前修好的:不再列
    assert "天内修好的" not in "\n".join(F.list_lines(b, in_window=False))


def test_nothing_is_looked_up_for_an_empty_list(tmp_path):
    def never():
        raise AssertionError("清单空着,不该问仓库")
    b = F.look(tmp_path, never, "pc")
    assert F.list_lines(b, in_window=False) == ["没修的 0 条"] and F.repair_lines(b) == []


# ---------------------------------------------------------------- 手上的规矩旧没旧

def _rec(uuid, parent, text, **kw):
    return {"uuid": uuid, "parentUuid": parent, "type": "user", "message": {"content": [{"type": "text", "text": text}]}, **kw}


def _skill(uuid, parent, body, name="annotation-round"):
    return _rec(uuid, parent, f"Base directory for this skill: /x/.claude/skills/{name}\n\n{body}\n", isMeta=True)


def test_stale_rules_compares_the_text_on_the_current_line(repo, home):
    """比现在这条线上最近一次调到的正文:一样的不旧;文件改了就旧;回退掉的那次不算;压缩过照样认得出;没调过的不提醒。"""
    f = repo / F._ROUND / "SKILL.md"
    f.parent.mkdir(parents=True)
    f.write_text("---\nname: x\n---\n\n# 新的\n\n正文\n", encoding="utf-8")
    new, old = "# 新的\n\n正文", "# 旧的\n\n正文"

    def stale(*records):
        return F.stale_rules(_transcript(home, "s", *records), lambda: repo)
    assert not stale(_skill("a", None, new), _rec("b", "a", "好"))
    assert stale(_skill("a", None, old), _rec("b", "a", "好"))
    assert not stale(_skill("a", None, old), _skill("b", "a", new), _rec("c", "b", "好"))
    assert stale(_skill("a", None, old), _skill("b", "a", new), _rec("c", "a", "回退到 a 重说"))
    assert not stale(_rec("a", None, "好"), _skill("b", "a", old), _rec("c", "a", "回退掉了唯一调过的那次"))
    assert stale(_skill("a", None, old), _rec("b", None, "压缩摘要", logicalParentUuid="a"), _rec("c", "b", "好"))
    assert not stale(_skill("a", None, old, name="annotation-fix"), _rec("b", "a", "好"))
    assert not F.stale_rules(F.transcript_of("没有这段"), lambda: repo)


def test_the_skill_text_has_nothing_that_gets_substituted():
    """调起时会被替换掉的写法出现在正文里,对话里存的那份就永远和文件对不上,每次都误报旧了。"""
    body = ROUND_SKILL.read_text(encoding="utf-8")
    assert not re.search(r"\$ARGUMENTS|\$\{CLAUDE_|!`|\$\d", body)
