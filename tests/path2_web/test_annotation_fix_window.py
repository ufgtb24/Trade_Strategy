"""维修窗口:现在各到哪一步(path2_web/annotation/fix_window.py)、交过去与弹窗(fix_launch.py)、窗口里跑的命令
(.claude/skills/annotation-fix/scripts/window.py)。

绝不真弹窗、不碰真对话:每条测试都在假的 home 目录里跑(autouse),那里的 ghostty 只记下参数、把要起的对话写进
「活着的对话」,claude 只照着打印,notify-send 只记下正文;PATH 里只剩假的命令和系统目录,代理是测试自己开的一个本地端口。
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from path2_web.annotation import fix_launch as L
from path2_web.annotation import fix_window as F
from path2_web.annotation import tool_bugs as tb

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".claude/skills/annotation-fix/scripts/window.py"
ROUND_SKILL = REPO / ".claude/skills/annotation-round/SKILL.md"
GATE = os.environ[L.BIN_ENV]      # 总闸指的那个不存在的目录:下面的 home 会换成放假命令的
TICKETS = Path.home() / ".claude/skills/parallel-tickets"
AGENTS = F.agents                 # conftest 换成一问就失败的;这里的 claude 是假的,用回真的那个函数
ME = "11111111-aaaa-bbbb-cccc-000000000001"
OLD = "22222222-aaaa-bbbb-cccc-000000000002"

GHOSTTY = """#!/bin/bash
# 假的:一行记一个参数;要起的对话加进活着的(没有 up 这个文件时不加,像停在某个要他按的页面)。hold 在就等着,像弹得慢
echo x >> "$HOME/popped"
while [ -e "$HOME/hold" ]; do sleep 0.02; done
printf '%s\\n' "$@" > "$HOME/ghostty.args"
cp "${@: -1}" "$HOME/ghostty.script"
[ -e "$HOME/up" ] || exit 0
id=$(grep -oE -- '(--session-id|-r) [0-9a-f-]{36}' "${@: -1}" | cut -d' ' -f2)
name=$(grep -oE -- "--name '[^']*'" "${@: -1}" | cut -d"'" -f2)
rows=$(cat "$HOME/agents.json"); rows=${rows%]}
[ "$rows" = "[" ] || rows="$rows, "
printf '%s{"pid": %s, "sessionId": "%s", "name": "%s", "status": "busy"}]' "$rows" "$((76 + $(wc -l < "$HOME/popped")))" "$id" "$name" > "$HOME/agents.json"
"""


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """假的 home 目录(见开头);返回它。代理端口开着,ghostty 起得来。"""
    h = tmp_path / "home"
    (h / ".local/bin").mkdir(parents=True)
    for name, body in (("ghostty", GHOSTTY), ("claude", '#!/bin/bash\ncat "$HOME/agents.json"\n'),
                       ("notify-send", '#!/bin/bash\nprintf "%s\\n" "$*" >> "$HOME/notified"\n')):
        f = h / ".local/bin" / name
        f.write_text(body, encoding="utf-8")
        f.chmod(0o755)
    (h / "agents.json").write_text("[]", encoding="utf-8")
    (h / "up").touch()
    (h / ".gitconfig").write_text("[user]\n name = t\n email = t@example.invalid\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(h))
    monkeypatch.setenv("PATH", f"{h / '.local/bin'}:/usr/bin:/bin")
    monkeypatch.setenv(L.BIN_ENV, str(h / ".local/bin"))             # 总闸(tests/conftest.py)换成上面那几个假的
    monkeypatch.setattr(L, "WAIT", 0.5)
    monkeypatch.delenv("CLAUDE_CODE_MESSAGING_SOCKET", raising=False)
    monkeypatch.setattr(F, "agents", AGENTS)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))         # 窗口里跑的脚本写在这里:假的不会去跑、不会自己删掉
    monkeypatch.setenv("TMPDIR", str(tmp_path))                     # 另起的进程也用这里的锁,不和真的挤一把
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


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


@pytest.fixture
def cli(repo, monkeypatch):
    """window.py 的 main:轮次目录是临时主目录里的,机器名 pc。给他看、合(show、merge)没写 --text 的,每件的正文当写了「换好了」;真的怎么取在 cli.given、
    cli.texts。"""
    import path2_web.config as config
    monkeypatch.setattr(config, "load_config", lambda: {**config.DEFAULT_CONFIG, "machine": "pc"})
    spec = importlib.util.spec_from_file_location("_annotation_fix_window", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.given = mod._given
    monkeypatch.setattr(mod, "_given", lambda f, entries, branches: mod.given(f, entries, branches) if f else {
        i: "换好了" for i, e in entries.items() if "shown" not in e or F.waits(e) not in (tb.LOOK, tb.OK)})
    mod.texts = mod._texts
    monkeypatch.setattr(mod, "_texts", lambda f, entries, branches, old, again, given=None: mod.texts(
        f, entries, branches, old, again, dict.fromkeys(entries, "换好了") if f is None and given is None else given))
    return mod


def _said(repo, summary, **kw):
    return tb.record_said(tb.rounds_dir_of(repo), rnd="p/2026-12-18-1", step="两轮之间", quotes=["原话"], machine="pc",
                          summary=summary, **kw)


def _own(repo, e, session, machine="pc", at="2026-12-20T10:00:00.000Z", registered=True, **waits):
    if registered and machine == "pc":
        F.register(repo, session, "测试")
    tb.put(tb.rounds_dir_of(repo), [e["id"]], window={"session": session, "machine": machine, "at": at, **waits})


def _now(repo, e):
    return tb.get(tb.rounds_dir_of(repo), e["id"])


def _board(repo):
    return F.look(tb.rounds_dir_of(repo), lambda: repo, "pc")


def test_which_files_count_as_the_page():
    """页面的代码与测试、页面测试的清单算页面的:只动它们的,开着轮也换得上。"""
    page, rest = ["path2_web_ui/src/a.vue", "path2_web_ui/e2e/a.spec.ts", ".test-suite-e2e"], [".test-suite", "path2_web/api.py", "docs/path2_web_ui/x.md"]
    assert [f for f in page + rest if F.outside_page(f)] == rest


def _owner_of(repo, e):
    return tb.get(tb.rounds_dir_of(repo), e["id"]).get("window", {}).get("session")


def _alive(home, *rows):
    """活着的对话,一行 (编号, 状态[, 现在的名字])。"""
    (home / "agents.json").write_text(json.dumps([{"pid": 40 + i, "sessionId": s, "status": st, **({"name": name[0]} if name else {})}
                                                  for i, (s, st, *name) in enumerate(rows)]), encoding="utf-8")


def _transcript(home, session, *records):
    f = home / ".claude/projects/-some-dir" / f"{session}.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    return f


# ---------------------------------------------------------------- 交过去

def test_open_pops_a_new_window_and_hands_it_the_ids(cli, repo, home, capsys):
    """新开:从主目录弹窗,窗口里用交互的 bash 起对话,开场白带编号;登记了才算开成,这一条归它。脚本一跑就删掉自己。断了的一起
    带上,先不修的不带;点到的那条先不修的从此算他要修。"""
    e, loose, later, asked = (_said(repo, x) for x in ("拨到某一天会变回 …", "上次没弹成的", "不急的", "问过、他应了的"))
    for x in (later, asked):
        tb.put_aside(tb.rounds_dir_of(repo), x["id"])
    assert cli.main(["open", e["id"], asked["id"]]) == 0
    assert "弹出了「维修窗口」（在 pc 上）" in capsys.readouterr().out
    args = (home / "ghostty.args").read_text(encoding="utf-8").splitlines()
    assert args[:5] == ["+new-window", f"--working-directory={repo}", "-e", "bash", "-i"] and len(args) == 6
    lines = (home / "ghostty.script").read_text(encoding="utf-8").splitlines()
    session, ids = _owner_of(repo, e), " ".join(x["id"] for x in (e, asked, loose))
    assert lines == ['rm -f -- "${0:?}"', f"claude --session-id {session} --name '维修窗口' '/annotation-fix {ids}'", "exec bash"]
    assert _owner_of(repo, loose) == _owner_of(repo, asked) == session and "aside" not in _now(repo, asked)
    assert _owner_of(repo, later) is None and "aside" in _now(repo, later)


def test_open_resumes_a_closed_window_with_everything_it_had_left(cli, repo, home):
    """窗口关了、手上还有没修完的:用原来的编号重开,归它的没修完的一起带上,在等他看的那件标记还在;记录找不到的起新的。"""
    was, now, done = _said(repo, "手上的"), _said(repo, "刚说的"), _said(repo, "修完了的")
    _own(repo, was, OLD, waits=tb.LOOK)
    _own(repo, done, OLD)
    tb.update(tb.rounds_dir_of(repo), done["id"], machine="pc", status=tb.FIXED)
    _transcript(home, OLD)
    assert cli.main(["open", now["id"]]) == 0
    assert f"claude -r {OLD} '/annotation-fix {now['id']} {was['id']}'" in (home / "ghostty.script").read_text(encoding="utf-8")
    assert _owner_of(repo, now) == _owner_of(repo, was) == OLD and F.waits(_now(repo, was)) == tb.LOOK
    (home / "agents.json").write_text("[]", encoding="utf-8")
    (home / ".claude/projects/-some-dir" / f"{OLD}.jsonl").unlink()
    assert cli.main(["open", now["id"]]) == 0
    assert _owner_of(repo, now) != OLD


def test_open_can_ask_it_to_read_through(cli, repo, home, capsys):
    """他要从头看一遍:写明才叫,开场白不带编号(说明照它分出这件事);窗口开着就转一句。只是没收到编号的(`open #63`,# 后面被 shell 丢掉)不当成它。"""
    assert cli.main(["open"]) == 1 and "只写数字" in capsys.readouterr().out and not (home / "ghostty.script").exists()
    assert cli.main(["open", "--read-through"]) == 0
    assert re.search(r"--session-id \S+ --name '维修窗口' /annotation-fix$",
                     (home / "ghostty.script").read_text(encoding="utf-8"), re.M)
    e = _said(repo, "在改的")
    _own(repo, e, OLD)
    _alive(home, (OLD, "busy"))
    capsys.readouterr()
    assert cli.main(["open", "--read-through"]) == 0
    out = capsys.readouterr().out
    assert "照说明第 5 节做" in out and e["id"] not in out


def test_a_window_with_nothing_on_its_hands_is_still_the_window(cli, repo, home, monkeypatch, capsys):
    """从头看一遍的那种窗口,手上一条也没有:标注对话再说一件,转给它,不弹第二个。他自己打 /annotation-fix 开的没登记,它自己记的
    那条归它,别的不收;标注对话哪怕也调过一次,仍是标注对话。"""
    assert cli.main(["open", "--read-through"]) == 0
    popped = json.loads((home / "agents.json").read_text(encoding="utf-8"))[0]["sessionId"]
    (home / "ghostty.args").unlink()
    e = _said(repo, "标注时又说的一件")
    capsys.readouterr()
    assert cli.main(["open", e["id"]]) == 0
    assert "cc-socks/77.sock" in capsys.readouterr().out and _owner_of(repo, e) == popped and not (home / "ghostty.args").exists()
    _alive(home, (ME, "busy"))
    _transcript(home, ME, _skill("a", None, "正文", name="annotation-fix"))
    spec = importlib.util.spec_from_file_location("_tool_bug", REPO / ".claude/skills/annotation-round/scripts/tool_bug.py")
    bug = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bug)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    capsys.readouterr()
    assert bug.main(["said", "--round", "r", "--step", "s", "--quote", "x", "--session", OLD]) == 0
    assert "归这个对话了，在这里改" in capsys.readouterr().out and _board(repo).left[-1]["window"]["session"] == ME
    assert ME not in F.registered(repo)
    assert not (home / "ghostty.args").exists()
    _transcript(home, OLD, _skill("a", None, "正文", name="annotation-round"), _skill("b", "a", "正文", name="annotation-fix"))
    assert F.kind_of(OLD, repo) == F.kind_of("没有记录的", repo) == tb.MARKING and F.kind_of(ME, repo) == tb.OTHER


def test_open_hands_over_to_a_window_that_is_still_open(cli, repo, home, capsys):
    """窗口开着(哪怕手上的都修完了):不弹第二个,这条归它,打印发给它的话和收信地址;它手上的说明旧了,叫它先重读。"""
    done, e = _said(repo, "修完了的"), _said(repo, "新说的")
    _own(repo, done, OLD)
    tb.update(tb.rounds_dir_of(repo), done["id"], machine="pc", status=tb.FIXED)
    _alive(home, (OLD, "idle"))
    assert cli.main(["open", e["id"]]) == 0
    out = capsys.readouterr().out
    assert f"uds:/run/user/{os.getuid()}/cc-socks/40.sock" in out and f"- {e['id']} 新说的" in out
    assert "不用再问他要不要修" in out and "重读" not in out
    assert _owner_of(repo, e) == OLD and not (home / "ghostty.args").exists()
    f = repo / ".claude/skills/annotation-fix/SKILL.md"
    f.parent.mkdir(parents=True)
    f.write_text("---\nname: x\n---\n\n新的\n", encoding="utf-8")
    _transcript(home, OLD, _skill("a", None, "旧的", name="annotation-fix"))
    assert cli.main(["open", _said(repo, "又一件")["id"]]) == 0
    out = capsys.readouterr().out
    assert "你手上的说明旧了：先重读 .claude/skills/annotation-fix/SKILL.md" in out
    pile = [_said(repo, x)["id"] for x in ("攒着的一件", "攒着的另一件")]
    for i in pile:
        tb.put_aside(tb.rounds_dir_of(repo), i)
    assert cli.main(["open", *pile]) == 0                              # 攒着的一次交过去:叫它先全部查完再分,告诉他是几件
    out = capsys.readouterr().out
    assert "一次来了几件：照说明第 3 节，先全部查完原因、分好再动手。" in out and "跟他说一句：2 件一起，交给「维修窗口」了" in out
    assert not any("aside" in e for e in tb.read(tb.rounds_dir_of(repo)).entries)


def test_a_window_that_stopped_is_told_to_go_on(cli, repo, home, capsys):
    """窗口开着却停住了:没在忙,这一件也没在等他,就是断了,发一句叫它接着做——同一个窗口里另一件在等他看也一样(转交的那句话没送到时,
    新的那件才不会一直等着)。开着选择框的、这一件在等他看或等他定的都不算停住;他点过头却没合的算,只有开着轮、那一批动到页面以外的
    (本来就在等交还)不算。窗口还在忙时,照样认得出有东西在等他。"""
    e, other = _said(repo, "停在半路的"), _said(repo, "同一个窗口里的另一件")
    _own(repo, other, OLD, waits=tb.LOOK)
    for status, waits, stopped in (("idle", None, True), ("busy", None, False), ("waiting", None, False),
                                   ("idle", tb.LOOK, False), ("idle", tb.ANSWER, False), ("idle", tb.OK, True),
                                   ("idle", "只动页面的", True), ("idle", "动到页面以外的", False)):
        if waits == "只动页面的":
            _open_round(repo)
        _own(repo, e, OLD, **({"waits": tb.OK if stopped or waits not in tb.WAITS else waits} if waits else {}),
             **({"beyond": True} if waits == "动到页面以外的" else {}))
        _alive(home, (OLD, status))
        assert bool(_board(repo).loose) == stopped, (status, waits)
        assert cli.main(["open", e["id"]]) == 0
        out = capsys.readouterr().out
        assert (f"- {e['id']} 停在半路的" in out and "cc-socks" in out) if stopped else out == "不用交：这几条已经修好，或者已经在改了\n"
    _alive(home, (OLD, "busy"))
    _own(repo, e, OLD)
    assert [e["summary"] for e in _board(repo).left if F.waits(e)] == ["同一个窗口里的另一件"]
    assert not (home / "ghostty.args").exists()


def test_what_is_on_the_other_machine_is_left_alone(cli, repo, home):
    """在另一台机器的窗口手上的:这台查不到它活没活,不算断了、不抢。"""
    far = _said(repo, "在另一台修着的")
    _own(repo, far, "s-far", machine="upc")
    assert _board(repo).loose == [] and cli.main(["open", far["id"]]) == 0
    assert _owner_of(repo, far) == "s-far" and not (home / "ghostty.args").exists()


def test_open_sends_nothing_when_the_same_session_is_open_twice(cli, repo, home, capsys):
    e, new = _said(repo, "手上的"), _said(repo, "新说的")
    _own(repo, e, OLD)
    _alive(home, (OLD, "idle"), (OLD, "idle"))
    assert cli.main(["open", new["id"]]) == 0
    out = capsys.readouterr().out
    assert "不发消息" in out and "uds:" not in out and not (home / "ghostty.args").exists()


def test_open_that_does_not_come_up_gives_a_line_to_paste(cli, repo, home, capsys):
    """没开成给一条能粘贴的命令,这一条谁也不归(下次照样算断了),不再试第二次。对话没登记(停在要他按的页面)的,先请他看一眼弹没
    弹;弹窗的命令本身失败的肯定没弹,不叫他去找,写给窗口的脚本也不留。"""
    e = _said(repo, "一处")
    paste = re.compile(rf"`cd {re.escape(str(repo))} && claude --session-id (\S+) --name '维修窗口' '/annotation-fix {re.escape(e['id'])}'`")
    (home / "up").unlink()
    assert cli.main(["open", e["id"]]) == 1
    out = capsys.readouterr().out
    assert (m := paste.search(out)) and m[1] in F.registered(repo) and "真有新窗口，就照它的提示按完" in out and _owner_of(repo, e) is None
    (home / "up").touch()
    (home / ".local/bin/ghostty").write_text("#!/bin/bash\nexit 1\n", encoding="utf-8")       # 没有正在跑的 ghostty 时就这样
    before = set(home.parent.glob("annotation-fix-*.sh"))
    assert cli.main(["open", e["id"]]) == 1
    out = capsys.readouterr().out
    assert (m := paste.search(out)) and m[1] in F.registered(repo) and "看一眼" not in out and _board(repo).loose == [_now(repo, e)]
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


def test_saving_up_ends_when_he_says_fix_even_if_no_window_came_up(cli, repo, home, capsys):
    """攒着的他说了修、窗口却没弹成:从此算断了的,下次会接着交,不再当成攒着的又去问他。--dry-run 不动它。"""
    e = _said(repo, "攒着的")
    tb.put_aside(tb.rounds_dir_of(repo), e["id"])
    assert cli.main(["open", e["id"], "--dry-run"]) == 0 and [x["id"] for x in F.piled(_board(repo))] == [e["id"]]
    (home / "agents.json").write_text("出错了", encoding="utf-8")
    assert cli.main(["open", e["id"]]) == 1
    (home / "agents.json").write_text("[]", encoding="utf-8")
    b = _board(repo)
    assert F.piled(b) == [] and [x["id"] for x in b.loose] == [e["id"]]


@pytest.mark.parametrize("answer", ["出错了", '{"error": "合法的 JSON,不是列表"}'])
def test_nothing_is_done_when_it_cannot_tell_what_is_open(cli, repo, home, monkeypatch, capsys, answer):
    """查活着的对话没查成:当成没开,open 会把开着的那个再开一遍、here 会抢走它手上的,所以都不做。只读的打印照常。"""
    e = _said(repo, "一处")
    _own(repo, e, OLD)
    _transcript(home, OLD)
    (home / "agents.json").write_text(answer, encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    for args, why in ((["open", e["id"]], "没查到维修窗口开没开着"), (["here"], "查不到现在开着哪些对话"),
                      (["here", e["id"]], "查不到现在开着哪些对话")):
        assert cli.main(args) == 1 and why in capsys.readouterr().out
    assert _owner_of(repo, e) == OLD and not (home / "ghostty.args").exists()
    assert F.list_lines(_board(repo), kind=tb.MARKING)[0] == "没修的 1 条"


def test_it_never_opens_outside_the_real_rounds_dir(cli, repo, home, tmp_path, capsys):
    """轮次目录不是主目录那一份(试跑、测试):不弹窗、不改条目。--dry-run 只打印会怎么开。"""
    e = tb.record_said(tmp_path / "try", rnd="r", step="s", quotes=["x"], machine="pc")
    assert cli.main(["open", e["id"], "--rounds-dir", str(tmp_path / "try")]) == 0
    assert "试跑" in capsys.readouterr().out and "window" not in tb.get(tmp_path / "try", e["id"])
    e = _said(repo, "一处")
    assert cli.main(["open", e["id"], "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert f"{home}/.local/bin/ghostty +new-window --working-directory={repo} -e bash -i" in out
    assert f"'/annotation-fix {e['id']}'" in out and "exec bash" in out
    assert not (home / "ghostty.args").exists() and _owner_of(repo, e) is None


def test_it_waits_for_his_hands_to_stop(home, monkeypatch):
    """弹窗之前等键盘鼠标停下几秒;一直不停的也只等到上限;问不出空闲了多久(别的桌面)的不等。"""
    gdbus, asked = home / ".local/bin/gdbus", home / "asked"

    def times(body, patience) -> int:
        """gdbus 换成 body(n 是第几次问),跑一遍,返回问了几次。"""
        gdbus.write_text('#!/bin/bash\necho x >> "$HOME/asked"; n=$(wc -l < "$HOME/asked")\n' + body, encoding="utf-8")
        gdbus.chmod(0o755)
        asked.unlink(missing_ok=True)
        monkeypatch.setattr(L, "PATIENCE", patience)
        L._hands_off()
        return len(asked.read_text().splitlines())
    assert times("[ $n -ge 3 ] && echo '(uint64 2500,)' || echo '(uint64 40,)'\n", 20.0) == 3
    assert times("echo '(uint64 40,)'\n", 0.01) == 1
    assert times("exit 1\n", 20.0) == 1


# ---------------------------------------------------------------- 认领

def test_here_claims_and_says_where_each_one_is(cli, repo, home, monkeypatch, capsys):
    """顺手只认他说了修、又从没归过谁的:没问过他修不修的、别的窗口关掉后留下的、先不修的都不认。打印出自哪段记录、他放下的事、每件到哪了、
    副本在哪、有没有开着的轮。在等他看的平常再跑一次不动它,带 --start 才清掉。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    F.register(repo, ME, "测试")
    rounds = tb.rounds_dir_of(repo)
    a = _said(repo, "甲", session="s-1", held="CBUS 要拨到 01-31")
    b, other, far, aside = (_said(repo, x) for x in ("乙", "归别的窗口的", "在另一台修着的", "不急的"))
    moved = tb.record_moved_out(rounds, rnd="r", step="s", place="q-pc-1", reason="检查判错", errors=["x"], machine="pc")
    tb.put_aside(rounds, aside["id"])
    _own(repo, b, OLD)                                              # 原来的窗口关了
    _own(repo, other, "33333333-x")
    _own(repo, far, "44444444-x", machine="upc")
    _alive(home, ("33333333-x", "busy"))
    seen = _transcript(home, "s-1")
    assert cli.main(["here"]) == 0
    out = capsys.readouterr().out
    assert [_owner_of(repo, e) for e in (a, b, moved, other, far, aside)] == [ME, OLD, None, "33333333-x", "44444444-x", None]
    assert f"别的维修窗口手上的：\n- 「维修窗口」：忙，手上 1 件\n  - {other['id']} 归别的窗口的（在修或排队，在「维修窗口」：那个窗口在忙，没记是哪件在修） | 没写动哪些文件\n" in out
    assert str(seen) in out and "CBUS 要拨到 01-31" in out and "归这个窗口的 1 条" in out and "没有开着的轮" in out
    copy = repo / ".claude/worktrees/fix-11111111"
    assert f"worktree add {copy} -b <分支> <从哪长出来>`" in out and f"- {a['id']} 甲 | 还没动\n" in out
    _alive(home)
    _fix(repo, copy, "fix-a", a)
    assert cli.main(["show", "fix-a"]) == 0
    (rounds / "p").mkdir()
    (rounds / "p" / "2026-12-19-1.json").write_text("{}", encoding="utf-8")
    capsys.readouterr()
    assert cli.main(["here", a["id"]]) == 0
    out = capsys.readouterr().out
    assert f"- {a['id']} 甲 | 在等他看 | 分支 fix-a\n" in out and f"副本 1 份" in out
    assert f"\n- {copy} | 分支 fix-a | 甲\n" in out and f"worktree add {copy}-2 -b" in out
    assert "有开着的轮（p 2026-12-19-1）" in out
    assert cli.main(["here", a["id"], "--start"]) == 0
    assert f"- {a['id']} 甲 | 正在改 | 分支 fix-a\n" in capsys.readouterr().out


def test_here_says_to_ask_with_a_box_only_when_nothing_else_is_left(cli, repo, home, monkeypatch, capsys):
    """手上只剩等他看、等他定的,才提醒用选择框问:还有没动的就弹,窗口会停在那里,那一件跟着停。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    F.register(repo, ME, "测试")
    _alive(home)
    a, b = _said(repo, "甲"), _said(repo, "乙")

    def says() -> bool:
        capsys.readouterr()
        assert cli.main(["here"]) == 0
        return "就用选择框问他" in capsys.readouterr().out
    assert not says()
    assert cli.main(["ask", a["id"]]) == 0 and not says()               # 乙还没动
    assert cli.main(["ask", b["id"]]) == 0 and says()
    tb.put(tb.rounds_dir_of(repo), [a["id"], b["id"]], window={**tb.get(tb.rounds_dir_of(repo), a["id"])["window"], "waits": tb.OK})
    assert not says()                                                   # 都点过头、在等合:没有要问的


# ---------------------------------------------------------------- 给他看、问他、合

PAGE, RULE = "path2_web_ui/src/a.ts", ".claude/skills/annotation-round/SKILL.md"
RULES_FILE = ".claude/skills/annotation-fix/scripts/rules.py"


def _fix(repo, copy, branch, *entries, path=PAGE) -> list[str]:
    """在副本 copy(没有就从工作分支建,检出 branch)里一条一个提交;返回提交号。"""
    if not copy.is_dir():
        _git(repo, "worktree", "add", "-q", str(copy), "-b", branch)
    shas = []
    for e in entries:
        f = copy / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text((f.read_text(encoding="utf-8") if f.exists() else "") + f"{e['id']}\n", encoding="utf-8")
        _git(copy, "add", ".")
        _git(copy, "commit", "-q", "-m", "改", "-m", tb.trailer_line(e["id"]))
        shas.append(_git(copy, "rev-parse", "HEAD").strip())
    return shas


@pytest.fixture
def window(cli, repo, home, monkeypatch, tmp_path):
    """维修窗口 ME 手上有三件,工作分支上的规则总量检查放行;副本放在 window.copy。"""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    f = repo / RULES_FILE
    f.parent.mkdir(parents=True)
    f.write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
    _git(repo, "add", RULES_FILE)
    _git(repo, "commit", "-q", "-m", "规则总量")
    cli.three = [_said(repo, x) for x in ("拨不到 1-31", "存过了 save 还能点", "说明写错了")]
    for e in cli.three:
        _own(repo, e, ME)
    cli.copy = repo / ".claude/worktrees/fix-11111111"
    (home / ".claude/skills").mkdir(parents=True, exist_ok=True)
    return cli


def _open_round(repo):
    d = tb.rounds_dir_of(repo) / "p"
    d.mkdir(exist_ok=True)
    (d / "2026-12-19-1.json").write_text("{}", encoding="utf-8")


def test_he_reads_the_same_number_everywhere(window, repo, home, capsys, short_numbers):
    """写给他的每一种话里,一件前面都是看板上的那个号:刚记下、转给客服、早就记下、问他修不修、请他看图、桌面提醒、清单。维修窗口的命令也认它。"""
    a, b, c = window.three
    assert [e["no"] for e in (a, b, c)] == [1, 3, 5]
    for line in (F.noted_line(b), F.kept_line(b, None), F.kept_line(b, "客服"), F.routed_line(b, "客服", False), F.choice_lines([b], [])):
        assert line.startswith("📝 **记下了") and "**：#3 存过了 save 还能点" in line
    assert "（#1「拨不到 1-31」）" in F.choice_lines([b], [a])
    board = _board(repo)
    assert "**：记的是#3「存过了 save 还能点」（" in F.known_line(board, _now(repo, b))
    listed = "\n".join(F.list_lines(board, kind=tb.MARKING))
    assert "| 📝 **早就记下了" in listed and "说号的照 # 后面的数认；命令里也认这个号，只写 1 这样的数字" in listed
    _fix(repo, window.copy, "fix-1", a, b)
    capsys.readouterr()
    assert window.main(["here", "3", "--start"]) == 0 and f"- {b['id']} #3 存过了 save 还能点 | 正在改" in capsys.readouterr().out
    assert window.main(["show", "fix-1"]) == 0 and "\n- #1 拨不到 1-31\n  换好了\n" in capsys.readouterr().out
    assert "#1「拨不到 1-31」#3「存过了 save 还能点」" in (home / "notified").read_text(encoding="utf-8")
    assert window.main(["ask", "7"]) == 1 and capsys.readouterr().out == "没做：没有 #7 这一件\n"


def test_show_marks_them_and_tells_him_once(window, repo, home, capsys):
    """给他看:分支上的几条标成在等他看,桌面提醒一条、正文写要他做什么,打印那条消息的开头。重改过一处再给他看,只列那一处。
    开着轮、动到页面以外的写明要等交还。分支上没有编号的不给看。"""
    a, b, c = window.three
    _fix(repo, window.copy, "fix-1", a, b)
    assert window.main(["show", "fix-1"]) == 0
    out = capsys.readouterr().out
    assert [F.waits(_now(repo, e)) for e in (a, b, c)] == [tb.LOOK, tb.LOOK, None]
    assert (home / "notified").read_text(encoding="utf-8") == (
        "-- 标注工具 2 处改好了，请到「维修窗口」看图，看板上点开那一行也有（网页还没换）：「拨不到 1-31」「存过了 save 还能点」\n")
    assert "**2 处改好了，请看图：都对就回一个「好」；哪处不对，说它的号、哪里不对。**只说其中一处不对，另外的就算你点过头；那处改好再给你看，一起换上。\n" in out
    assert "没带编号" not in out
    assert "\n网页上还是旧的：你回了「好」，我就换上。\n- " in out
    assert "- 拨不到 1-31\n  换好了\n- 存过了 save 还能点\n  换好了\n" in out and "出题的规矩" not in out
    assert window.main(["here", b["id"], "--start"]) == 0 and F.waits(_now(repo, b)) is None
    _fix(repo, window.copy, "fix-1", b, path=RULE)
    _open_round(repo)
    capsys.readouterr()
    assert window.main(["show", "fix-1"]) == 0
    out = capsys.readouterr().out
    assert "**1 处改好了，请看图：对就回「好」；不对，说哪里不对。**\n" in out
    assert "- 存过了 save 还能点" in out and "拨不到 1-31" not in out
    assert "\n#3 还改了出题的规矩，要等这一轮的新版 app 交给你以后才换" in out
    (window.copy / PAGE).write_text("照审查补的\n", encoding="utf-8")
    _git(window.copy, "commit", "-qam", "照审查补的，混着两件")
    assert window.main(["show", "fix-1"]) == 0
    out = capsys.readouterr().out
    assert "没带编号的提交" in out and "照审查补的，混着两件" in out and "**2 处改好了" in out
    _git(repo, "branch", "空的")
    assert window.main(["show", "空的"]) == 1 and "没有带 `Tool-Bug: <编号>` 的提交" in capsys.readouterr().out


def test_what_he_is_shown_is_kept_with_each_bug(window, repo, home, capsys, monkeypatch, tmp_path, short_numbers):
    """给他看的正文每件一段,存进那件的记录、原样打印。缺一件、写了不在分支上的号、不知道是哪件的字,都什么也不做。重改过的要重写;还在等他看的
    不写也行,重看一遍用上次存的。"""
    monkeypatch.setattr(window, "_given", window.given)
    a, b, c = window.three
    _fix(repo, window.copy, "fix-1", a, b)
    f = tmp_path / "给他看.txt"

    def show(text: str | None) -> tuple[int, str]:
        if text is not None:
            f.write_text(text, encoding="utf-8")
        got = window.main(["show", "fix-1", *(["--text", str(f)] if text is not None else [])])
        return got, capsys.readouterr().out
    link = "http://127.0.0.1:5190/1226-010203-abcdef/1.png"
    for text, why in ((None, "也要重写）：#1、#3。"), (f"#1\n拨得到了\n{link}\n\n#3\n\n", "也要重写）：#3。"),
                      ("#1\n拨得到了\n#5\n别的\n", "#5 不在这几个分支上：fix-1"), ("两处都改好了\n#1\n拨得到了\n#3\n灰了\n", "「两处都改好了」不知道是哪件的。"),
                      ("#1\n拨得到了\n#3 灰了\n", "「#3 灰了」：号要单独一行")):
        got, out = show(text)
        assert got == 1 and out.startswith("没做：") and why in out
    assert window.main(["show", "fix-1", "--text", str(tmp_path / "没有")]) == 1 and "读不出（FileNotFoundError）" in capsys.readouterr().out
    assert not (home / "notified").exists() and not any(F.waits(_now(repo, e)) or "shown" in _now(repo, e) for e in (a, b))
    got, out = show(f"#1\n1-31 拨得到了\n{link}\n\n别的日子照旧\n#3 \n存过了，save 是灰的\n")
    assert got == 0 and [_now(repo, e).get("shown") for e in (a, b, c)] == [f"1-31 拨得到了\n{link}\n\n别的日子照旧", "存过了，save 是灰的", None]
    assert f"\n- #1 拨不到 1-31\n  1-31 拨得到了\n  {link}\n\n  别的日子照旧\n- #3 存过了 save 还能点\n  存过了，save 是灰的\n" in out
    got, out = show(None)
    assert got == 0 and "  1-31 拨得到了\n" in out and "  存过了，save 是灰的\n" in out                  # 他要重看一遍
    assert window.main(["here", b["id"], "--start"]) == 0
    capsys.readouterr()
    assert "也要重写）：#3。" in show(None)[1] and show("#3\n灰了，悬停说为什么\n")[0] == 0
    assert [_now(repo, e)["shown"] for e in (a, b)] == [f"1-31 拨得到了\n{link}\n\n别的日子照旧", "灰了，悬停说为什么"]
    got, out = show("#1\n新的链接\n")                                                                       # 图重新贴:只列写了的那件
    assert got == 0 and "\n- #1 拨不到 1-31\n  新的链接\n" in out and "- #3" not in out and _now(repo, a)["shown"] == "新的链接"


def test_nothing_real_can_pop_up_in_a_test():
    """总闸(tests/conftest.py):没有换成假命令的测试,连同它起的子进程,弹不出真窗口、发不出真提醒。在一个只有总闸的新进程里核。"""
    code = ("import os; from pathlib import Path; from path2_web.annotation import fix_launch as L; L.WAIT = 0.1; "
            "L.notify('x'); print(L._program('ghostty')); print(L._program('notify-send')); "
            "print(L._launch(Path('/'), ['x'], 's'))")
    env = {**os.environ, L.BIN_ENV: GATE}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env).stdout.splitlines()
    assert GATE and not Path(GATE).exists()
    assert out == [f"{GATE}/ghostty", f"{GATE}/notify-send", "请你"]                # 「请你」:命令没跑成,照没弹出来说


def test_the_installed_program_goes_first(home, monkeypatch):
    """平时(没设总闸):装在 home 目录里的那个在前,没装才用 PATH 里的。只看用哪个命令,不跑。"""
    monkeypatch.delenv(L.BIN_ENV)
    assert L._program("ghostty") == str(home / ".local/bin/ghostty") and L._program("没装的") == "没装的"


def test_quotes_survive_the_notification(home):
    """桌面提醒的正文认标记写法:他话里的 < 和 & 转义;以横线开头的不当成参数。"""
    L.notify("-改 a<b & c")
    assert (home / "notified").read_text(encoding="utf-8") == "-- 标注工具 -改 a&lt;b &amp; c\n"


def test_ask_marks_what_he_has_to_decide(window, repo, home):
    a, b, _ = window.three
    assert window.main(["ask", a["id"]]) == 0
    assert F.waits(_now(repo, a)) == tb.ANSWER and F.waits(_now(repo, b)) is None
    assert "有 1 处要你定，请到「维修窗口」回一句：「拨不到 1-31」" in (home / "notified").read_text(encoding="utf-8")


def test_merge_tells_him_what_went_in(window, repo, home, capsys):
    """先给他看了、他还没点头的,并起来规则总量超了的都不合,什么也不动;工作分支往前走了、没有冲突的照合;合好标成修好、清掉在等他看,弹提醒,他因此
    放下的事写在里面。"""
    a, b, _ = window.three
    tb.put(tb.rounds_dir_of(repo), [a["id"]], held="CBUS 要拨到 01-31")
    _fix(repo, window.copy, "fix-1", a, b)
    before = _git(repo, "rev-parse", "HEAD")

    def refused(why):
        assert window.main(["merge", "fix-1"]) == 1 and why in capsys.readouterr().out
        assert _git(repo, "rev-parse", "HEAD") == before and _now(repo, a)["status"] == tb.RECORDED
    assert window.main(["show", "fix-1"]) == 0
    refused("还在等他看、等他定的：拨不到 1-31；存过了 save 还能点")
    assert window.main(["ok", "fix-1"]) == 0 and F.waits(_now(repo, a)) == tb.OK
    capsys.readouterr()
    (window.copy / RULES_FILE).write_text("import sys\nprint('超过上限 3')\nsys.exit(1)\n", encoding="utf-8")
    _git(window.copy, "commit", "-qam", "规则变多了", "-m", tb.trailer_line(a["id"]))
    refused("超过上限 3")
    _git(window.copy, "revert", "--no-edit", "HEAD")
    (repo / "别的.py").touch()
    _git(repo, "add", "别的.py")
    _git(repo, "commit", "-q", "-m", "别的对话提交的")
    (home / "notified").unlink()
    _git(window.copy, "switch", "-q", "-c", "fix-2")                 # 等他看时副本已经换去改下一批:照样合得进
    assert window.main(["merge", "fix-1"]) == 0
    out = capsys.readouterr().out
    assert ("\n**换上了，刷新页面就是新的：**「拨不到 1-31」「存过了 save 还能点」\n哪处不对，在「维修窗口」或客服说它的号、哪里不对，接着改或退掉；都对不用回。\n"
            "- 拨不到 1-31\n  换好了\n- 存过了 save 还能点\n  换好了\n你放下的事现在能弄了：CBUS 要拨到 01-31\n") in out
    got = _now(repo, a)
    assert got["status"] == tb.FIXED and "waits" not in got["window"] and (repo / PAGE).is_file()
    assert (home / "notified").read_text(encoding="utf-8") == (
        "-- 标注工具 换上了 2 处，刷新页面就是新的，哪处不对到「维修窗口」说：「拨不到 1-31」「存过了 save 还能点」。你放下的事现在能弄了：CBUS 要拨到 01-31\n")
    assert [e["summary"] for e in _board(repo).left] == ["说明写错了"] and window.copy.is_dir()      # 副本在改 fix-2,不删


def test_merge_waits_for_the_round_unless_it_is_only_the_page(window, repo, home, capsys):
    """开着一轮:动到页面以外的不合,打印怎么等;只动页面的照合。交还以后同一条命令合得进。"""
    a, b, _ = window.three
    _fix(repo, window.copy, "fix-rule", a, path=RULE)
    _fix(repo, window.copy.with_name("copy-2"), "fix-page", b)
    assert window.main(["show", "fix-rule", "fix-page"]) == window.main(["ok", "fix-rule"]) == window.main(["ok", "fix-page"]) == 0
    assert "另外的就算你点过头；那处改好再给你看。\n" in capsys.readouterr().out           # 分在两个分支上的各合各的,不说一起换上
    _open_round(repo)
    capsys.readouterr()
    assert window.main(["merge", "fix-rule"]) == 1
    out = capsys.readouterr().out
    assert "有开着的轮（p 2026-12-19-1）" in out and RULE in out and "round_step.py open --wait" in out
    assert F.waits(_now(repo, a)) == tb.OK and not (repo / RULE).exists()
    assert window.main(["merge", "fix-page"]) == 0 and _now(repo, b)["status"] == tb.FIXED
    assert "\nfix-rule 在等交还，等这一轮的新版 app 交给你以后再合\n" in capsys.readouterr().out
    assert window.copy.is_dir() and not window.copy.with_name("copy-2").exists()                   # 合进来的那份副本顺手删掉
    (tb.rounds_dir_of(repo) / "p" / "2026-12-19-1.handback.md").write_text("交还了\n", encoding="utf-8")
    capsys.readouterr()
    assert window.main(["merge", "fix-rule"]) == 0 and _now(repo, a)["status"] == tb.FIXED
    assert "在等交还" not in capsys.readouterr().out and not window.copy.exists()


def test_without_a_round_nothing_is_said_to_wait_for_one(window, repo, home, capsys):
    """没有开着的轮:另一批动到页面以外,也不说在等交还,写明它还差什么——他没点头;不差的叫它改完、测过就合;没有别的批时什么也不多说。"""
    a, b, c = window.three
    second = window.copy.with_name("copy-2")
    _fix(repo, window.copy, "fix-rule", a, path=RULE)
    _fix(repo, second, "fix-page", b)
    third = window.copy.with_name("copy-3")
    _fix(repo, third, "fix-more", c, path="path2_web_ui/src/b.ts")
    assert window.main(["show", "fix-rule", "fix-page"]) == window.main(["ok", "fix-page"]) == 0
    capsys.readouterr()
    assert window.main(["merge", "fix-page"]) == 0
    out = capsys.readouterr().out
    assert "\nfix-rule 还没合，还差：等他看了点头：「拨不到 1-31」\n" in out and "交还" not in out and "这一轮" not in out
    assert "\nfix-more 还没合：改完、测过就合，uv run python .claude/skills/annotation-fix/scripts/window.py merge fix-more --text <文件>\n" in out
    assert window.main(["ok", "fix-rule"]) == window.main(["show", "fix-more"]) == window.main(["ok", "fix-more"]) == 0
    capsys.readouterr()
    assert window.main(["merge", "fix-more"]) == 0
    assert "\nfix-rule 还没合：改完、测过就合，" in capsys.readouterr().out
    assert window.main(["merge", "fix-rule"]) == 0 and "还没合" not in capsys.readouterr().out


def test_only_what_he_was_told_about_goes_in(window, repo, home, capsys):
    """没带编号的提交不合;他点头以后又动过的,正文要重写,只改了提交说明的不用。"""
    a, b, _ = window.three
    _fix(repo, window.copy, "fix-1", a, b)
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    _git(window.copy, "commit", "-q", "--amend", "-m", "只改了说明", "-m", tb.trailer_line(b["id"]))
    (window.copy / PAGE).write_text("审查提的\n", encoding="utf-8")
    _git(window.copy, "commit", "-qam", "没带编号就补了一处")
    capsys.readouterr()
    assert window.main(["merge", "fix-1"]) == 1
    out = capsys.readouterr().out
    assert "有没带编号的提交：" in out and " 没带编号就补了一处。" in out and "只改了说明" not in out and _now(repo, a)["status"] == tb.RECORDED
    _git(window.copy, "commit", "-q", "--amend", "-m", "补齐了对不齐的一处", "-m", tb.trailer_line(a["id"]))
    window._given, window._texts = window.given, window.texts
    assert window.main(["merge", "fix-1"]) == 1 and "写过、以后分支又动了的也要重写）：#" in capsys.readouterr().out
    said = window.copy.parent / "正文.txt"
    said.write_text(f"#{_now(repo, a)['no']}\n拨得到了\n#{_now(repo, b)['no']}\n点不动了，对齐了\n", encoding="utf-8")
    assert window.main(["merge", "fix-1", "--text", str(said)]) == 0 and "点不动了，对齐了" in capsys.readouterr().out
    assert set(_now(repo, a)["window"]) == {"session", "machine", "at"}


def test_his_ok_counts_for_what_he_has_seen(window, repo, home, capsys):
    """一批两处,他说第 2 处不对(第 1 处说了好、或没提到):第 1 处当场记成点过头,不再写着在等他;第 2 处改好再给他看,各记各的那一次点头。"""
    a, b, _ = window.three
    _fix(repo, window.copy, "fix-1", a, b)
    assert window.main(["show", "fix-1"]) == window.main(["here", b["id"], "--start"]) == 0
    capsys.readouterr()
    assert window.main(["ok", "fix-1"]) == 1
    out = capsys.readouterr().out
    assert "记下他点过头的 1 处：拨不到 1-31\n" in out and "他看过又重改的：存过了 save 还能点。" in out
    assert (F.waits(_now(repo, a)), F.waits(_now(repo, b))) == (tb.OK, None)
    first = _now(repo, a)["window"]["tip"]
    _fix(repo, window.copy, "fix-1", b)
    assert window.main(["merge", "fix-1"]) == 1 and "他说过不对、改了还没再给他看的：存过了 save 还能点。" in capsys.readouterr().out
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    assert _now(repo, a)["window"]["tip"] == first != _now(repo, b)["window"]["tip"]        # 各记各的那一次
    assert window.main(["merge", "fix-1"]) == 0


def test_what_he_put_off_does_not_slip_in(window, repo, home, capsys):
    """给他看过以后,他在标注对话里说其中一件先不修:那件的提交还在就不合,也不重新给他看;退掉以后别的照合,他应了就再给他看。"""
    a, b, _ = window.three
    _, second = _fix(repo, window.copy, "fix-1", a, b)
    assert window.main(["show", "fix-1"]) == 0
    tb.put_aside(tb.rounds_dir_of(repo), b["id"])
    capsys.readouterr()
    for args in (["ok", "fix-1"], ["show", "fix-1"], ["merge", "fix-1"]):
        assert window.main(args) == 1
        assert "他说先不修的，提交却还在分支上：存过了 save 还能点。它的每个提交都逐个 `git revert`" in capsys.readouterr().out
    assert F.waits(_now(repo, a)) == tb.OK and F.waits(_now(repo, b)) is None
    _git(window.copy, "revert", "--no-edit", second)
    assert window.main(["merge", "fix-1"]) == 0
    assert (_now(repo, a)["status"], _now(repo, b)["status"]) == (tb.FIXED, tb.RECORDED) and "aside" in _now(repo, b)


def test_he_can_turn_down_one_of_them(window, repo, home, capsys):
    """他不要其中一件:那件的提交全部退掉再合,它没有标成修好,别的算修好;只退了一个的不合。"""
    a, b, _ = window.three
    first, _, second = _fix(repo, window.copy, "fix-1", a, b, a)
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    tb.update(tb.rounds_dir_of(repo), a["id"], machine="pc", status=tb.UNFOUNDED, note="第 1 处不要")
    _git(window.copy, "revert", "--no-edit", second)
    capsys.readouterr()
    assert window.main(["merge", "fix-1"]) == 1
    assert "他不要的，提交却还在分支上：拨不到 1-31" in capsys.readouterr().out
    subprocess.run(["git", "-C", str(window.copy), "revert", "--no-edit", first], capture_output=True)      # 相邻行撞上了,就地解开
    (window.copy / PAGE).write_text(f"{b['id']}\n", encoding="utf-8")
    _git(window.copy, "commit", "-qam", f"Revert\n\nThis reverts commit {first}.")
    assert window.main(["merge", "fix-1"]) == 0
    assert (_now(repo, a)["status"], _now(repo, b)["status"]) == (tb.UNFOUNDED, tb.FIXED)
    assert (repo / PAGE).read_text(encoding="utf-8") == f"{b['id']}\n"


def test_the_next_batch_grows_from_the_one_he_is_looking_at(window, repo, home, capsys):
    """等他看的时候接着改下一批(从前一批的末尾另起分支,副本换过去):各在哪个分支认得清,给他看只列新的。他只对其中一批点头的,
    另一批不算他点过头、不跟着合:两批哪批先点都一样,前一批后来又补了几个提交也认得清。"""
    a, b, _ = window.three
    _fix(repo, window.copy, "fix-1", a)
    assert window.main(["show", "fix-1"]) == 0
    _git(window.copy, "switch", "-q", "-c", "fix-2")
    _fix(repo, window.copy, "fix-2", b)
    capsys.readouterr()
    assert window.main(["here"]) == 0
    out = capsys.readouterr().out
    assert "拨不到 1-31 | 在等他看 | 分支 fix-1\n" in out and "存过了 save 还能点 | 改过了，还没合 | 分支 fix-2\n" in out
    assert window.main(["show", "fix-2"]) == 0
    out = capsys.readouterr().out
    assert "**1 处改好了" in out and "- 存过了 save 还能点" in out
    first = window.copy.with_name("first")
    _git(repo, "worktree", "add", "-q", str(first), "fix-1")
    _fix(repo, first, "fix-1", a, a)
    assert window.main(["ok", "fix-2"]) == 1
    out = capsys.readouterr().out
    assert "记下他点过头的 1 处：存过了 save 还能点\n" in out and "前一批的、他还没点头的：拨不到 1-31。" in out and " ok fix-1；" in out
    assert (F.waits(_now(repo, a)), F.waits(_now(repo, b))) == (tb.LOOK, tb.OK)
    assert window.main(["merge", "fix-2"]) == 1 and "还在等他看、等他定的：拨不到 1-31。" in capsys.readouterr().out
    assert window.main(["ok", "fix-1"]) == window.main(["merge", "fix-1"]) == 0
    assert (_now(repo, a)["status"], F.waits(_now(repo, b))) == (tb.FIXED, tb.OK)


def test_ok_right_after_the_next_batch_was_started(window, repo):
    """刚从前一批长出下一批、还没改,两个分支是同一个提交:他点头的那几处照样当场记下。"""
    a, b, _ = window.three
    _fix(repo, window.copy, "fix-2", a, b)
    _git(repo, "branch", "fix-1", "fix-2")
    assert window.main(["show", "fix-2"]) == window.main(["ok", "fix-2"]) == 0 and F.waits(_now(repo, a)) == tb.OK


def test_merge_reports_what_git_refuses(window, repo, home, capsys):
    """主目录里同一个文件有没提交的改动:git 不合,照实说,什么也没标。"""
    a, *_ = window.three
    _fix(repo, window.copy, "fix-1", a)
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    (repo / PAGE).parent.mkdir(parents=True)
    (repo / PAGE).write_text("别的对话正在改\n", encoding="utf-8")
    capsys.readouterr()
    assert window.main(["merge", "fix-1"]) == 1
    assert "git 没合成，什么也没动" in capsys.readouterr().out and F.waits(_now(repo, a)) == tb.OK
    assert (repo / PAGE).read_text(encoding="utf-8") == "别的对话正在改\n"


def test_merge_leaves_a_half_done_merge_alone(window, repo, home, capsys):
    """主目录里别人正解着冲突:不合,他解到一半的一个字不动。"""
    a, *_ = window.three
    _fix(repo, window.copy, "fix-1", a)
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    _git(repo, "branch", "别的")
    f = repo / "他的.txt"
    for branch, text in (("work", "一"), ("别的", "二")):
        _git(repo, "switch", "-q", branch)
        f.write_text(text, encoding="utf-8")
        _git(repo, "add", f.name)
        _git(repo, "commit", "-q", "-m", text)
    _git(repo, "switch", "-q", "work")
    subprocess.run(["git", "-C", str(repo), "merge", "别的"], capture_output=True)
    f.write_text("手解到一半的", encoding="utf-8")
    _git(repo, "add", f.name)
    capsys.readouterr()
    assert window.main(["merge", "fix-1"]) == 1 and "主目录里有人合到一半" in capsys.readouterr().out
    assert f.read_text(encoding="utf-8") == "手解到一半的" and (repo / ".git/MERGE_HEAD").exists()
    _git(repo, "merge", "--abort")
    assert window.main(["merge", "fix-1"]) == 0


def test_a_conflict_touches_nothing(window, repo, home, capsys):
    """和工作分支有冲突:不合,主目录、副本都没动,写明撞在哪个文件;在副本里并进来、解开以后合得进。"""
    a = window.three[0]
    _fix(repo, window.copy, "fix-1", a)
    _commit(repo, PAGE, "那边写的\n")
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    before = [_git(r, "rev-parse", "HEAD") for r in (repo, window.copy)]
    capsys.readouterr()
    assert window.main(["merge", "fix-1"]) == 1 and f"和 work 有冲突，没合，什么也没动。撞在：{PAGE}。" in capsys.readouterr().out
    assert [_git(r, "rev-parse", "HEAD") for r in (repo, window.copy)] == before and not _git(window.copy, "status", "--porcelain")
    assert not (repo / ".git/MERGE_HEAD").exists() and _now(repo, a)["status"] == tb.RECORDED
    subprocess.run(["git", "-C", str(window.copy), "merge", "work"], capture_output=True)
    assert window.main(["merge", "fix-1"]) == 1 and f"副本 {window.copy} 里正合到一半" in capsys.readouterr().out
    (window.copy / PAGE).write_text("解开了\n", encoding="utf-8")
    _git(window.copy, "commit", "-qam", "解开")
    assert window.main(["merge", "fix-1"]) == 0 and (repo / PAGE).read_text(encoding="utf-8") == "解开了\n"


def test_it_goes_in_without_asking_him(window, repo, home, capsys, tmp_path, short_numbers):
    """改好就合,不用先给他看;正文没写的不合。开着一轮、动到页面以外的先不合,正文存下来、记成改好等着合,交还以后不用再写。"""
    a, b, _ = window.three
    said = tmp_path / "正文.txt"
    window._given, window._texts = window.given, window.texts
    _fix(repo, window.copy, "fix-page", a)
    assert window.main(["merge", "fix-page"]) == 1 and "以后分支又动了的也要重写）：#1。" in capsys.readouterr().out and _now(repo, a)["status"] == tb.RECORDED
    said.write_text("#1\n拨得到了\n", encoding="utf-8")
    assert window.main(["merge", "fix-page", "--text", str(said)]) == 0
    assert "\n  拨得到了\n" in capsys.readouterr().out and (_now(repo, a)["status"], _now(repo, a)["shown"]) == (tb.FIXED, "拨得到了")
    _fix(repo, window.copy.with_name("copy-2"), "fix-rule", b, path=RULE)
    _alive(home, (ME, "busy"))
    _open_round(repo)
    (home / "notified").unlink()
    said.write_text("#3\n存过了就点不动\n", encoding="utf-8")
    assert window.main(["merge", "fix-rule", "--text", str(said)]) == 1 and not (home / "notified").exists()
    assert F.place(_board(repo), _now(repo, b)).why.endswith("改好，等这一轮的新版 app 交给你以后换上")
    (tb.rounds_dir_of(repo) / "p" / "2026-12-19-1.handback.md").write_text("交还了\n", encoding="utf-8")
    capsys.readouterr()
    _fix(repo, window.copy.with_name("copy-2"), "fix-rule", b, path=RULE)                    # 审查以后又改了:存着的正文过时了
    assert window.main(["merge", "fix-rule"]) == 1 and "以后分支又动了的也要重写）：#3" in capsys.readouterr().out
    _git(window.copy.with_name("copy-2"), "reset", "-q", "--hard", "HEAD~1")
    assert window.main(["merge", "fix-rule"]) == 0 and "\n  存过了就点不动\n" in capsys.readouterr().out


def test_the_batch_before_goes_in_first(window, repo, home, capsys):
    """后一批从前一批的末尾长出来,他两批都点过头:后一批先不合,写明带着哪件、在哪个分支——前一批可能还在审;前一批合了以后才合得进。"""
    a, b, _ = window.three
    _fix(repo, window.copy, "fix-1", a)
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    _git(window.copy, "switch", "-q", "-c", "fix-2")
    _fix(repo, window.copy, "fix-2", b)
    assert window.main(["show", "fix-2"]) == window.main(["ok", "fix-2"]) == 0
    capsys.readouterr()
    assert window.main(["merge", "fix-2"]) == 1 and "还带着前一批没合的：拨不到 1-31（fix-1）。先合前一批" in capsys.readouterr().out
    assert _now(repo, a)["status"] == _now(repo, b)["status"] == tb.RECORDED
    assert window.main(["merge", "fix-1"]) == window.main(["merge", "fix-2"]) == 0 and _now(repo, b)["status"] == tb.FIXED


def test_rules_that_were_already_over_do_not_block_him(window, repo, home, capsys):
    """工作分支上的规则总量早就超了:没让它更多的照合,更多了的不合。"""
    a, b, _ = window.three
    (repo / RULES_FILE).write_text("import subprocess, sys\nn = len(subprocess.run(['git', 'show', sys.argv[3] + ':规则'], capture_output=True).stdout)\n"
                                   "print(f'规则总量 {n},超过上限')\nsys.exit(n > 3)\n", encoding="utf-8")
    _commit(repo, "规则", "12345")
    _git(repo, "commit", "-qam", "数规则的")
    _fix(repo, window.copy, "fix-1", a)
    _fix(repo, window.copy.with_name("copy-2"), "fix-2", b, path="规则")
    for br in ("fix-1", "fix-2"):
        assert window.main(["show", br]) == window.main(["ok", br]) == 0
    capsys.readouterr()
    assert window.main(["merge", "fix-2"]) == 1 and "超过上限" in capsys.readouterr().out
    assert window.main(["merge", "fix-1"]) == 0


def test_what_was_not_committed_is_not_left_behind(window, repo, home, capsys):
    """副本里有没提交的改动(没加进提交的新文件也算):不合,写明是哪几个文件。"""
    _fix(repo, window.copy, "fix-1", window.three[0])
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    (window.copy / PAGE).write_text("改到一半\n", encoding="utf-8")
    (window.copy / "新的.py").touch()
    capsys.readouterr()
    assert window.main(["merge", "fix-1"]) == 1 and f"有没提交的改动：{PAGE}、新的.py" in capsys.readouterr().out
    _git(window.copy, "checkout", "-q", PAGE)
    (window.copy / "新的.py").unlink()
    assert window.main(["merge", "fix-1"]) == 0


# ---------------------------------------------------------------- 合到一半、等锁的时候

DRIVER = '''"""在另一个进程里跑 window.py:同 cli 那几处替换。"""
import importlib.util, sys
from pathlib import Path
script, repo = map(Path, sys.argv[1:3])
sys.path.insert(0, str(script.parents[4]))
import path2_web.config as config
from path2_web.annotation import tool_bugs as tb
tb.main_checkout = lambda start: repo
config.load_config = lambda: {**config.DEFAULT_CONFIG, "machine": "pc"}
spec = importlib.util.spec_from_file_location("_annotation_fix_window", script)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
sys.exit(mod.main(sys.argv[3:]))
'''


@pytest.fixture
def spawn(repo, tmp_path):
    """另起一个进程跑 window.py,自成一个进程组;打印的写进文件。用完还活着的都停掉。"""
    driver = tmp_path / "driver.py"
    driver.write_text(DRIVER, encoding="utf-8")
    started = []

    def go(*args):
        out = tmp_path / f"out-{len(started)}.txt"
        with out.open("w", encoding="utf-8") as f:
            p = subprocess.Popen([sys.executable, str(driver), str(SCRIPT), str(repo), *args], stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        p.said = lambda: out.read_text(encoding="utf-8")
        started.append(p)
        return p
    yield go
    for p in started:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()


def _until(true, what="") -> None:
    end = time.monotonic() + 20
    while not true():
        assert time.monotonic() < end, f"等不到{what}"
        time.sleep(0.02)


@pytest.mark.skipif(not TICKETS.is_dir(), reason="这台没装 parallel-tickets")
def test_told_to_stop_while_merging_it_finishes_first(window, repo, home, spawn):
    """正往主目录合时收到终止信号(连它起的 git 一起收到):合完、放掉合并锁、写明换上了什么,再退。"""
    (home / ".claude/skills/parallel-tickets").symlink_to(TICKETS)
    a = window.three[0]
    _fix(repo, window.copy, "fix-1", a)
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    hook = repo / ".git/hooks/pre-merge-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text('#!/bin/bash\n[ -e "$(git rev-parse --git-common-dir)/parallel-tickets.lock" ] && touch "$HOME/merging"\nsleep 1\n', encoding="utf-8")
    hook.chmod(0o755)
    p = spawn("merge", "fix-1")
    _until((home / "merging").exists, "开始合")
    os.killpg(p.pid, signal.SIGTERM)
    assert p.wait(20) == -signal.SIGTERM, p.said()
    assert _now(repo, a)["status"] == tb.FIXED and (repo / PAGE).is_file() and not (repo / ".git/MERGE_HEAD").exists()
    assert not (repo / ".git/parallel-tickets.lock").exists() and "**换上了，刷新页面就是新的：**#1「拨不到 1-31」" in p.said()


@pytest.mark.skipif(not TICKETS.is_dir(), reason="这台没装 parallel-tickets")
@pytest.mark.parametrize("change, why", [("他改口", "等着合的时候变了：拨不到 1-31"), ("又开一轮", "先不合：有开着的轮"),
                                         ("又合进来", "和 work 有冲突")])
def test_what_changed_while_waiting_for_the_lock(window, repo, home, monkeypatch, capsys, change, why):
    """有票正往主目录合,这边在等锁;这时变了的,拿到锁以后都再核一次,不合。"""
    a = window.three[0]
    (home / ".claude/skills/parallel-tickets").symlink_to(TICKETS)
    _fix(repo, window.copy, "fix-1", a, path=RULE)
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    lock = [sys.executable, str(TICKETS / "scripts/ticket_lock.py"), "-C", str(repo)]
    subprocess.run([*lock, "acquire", "06", "--who", "ticket-06", "--op", "merge"], check=True, capture_output=True)

    def meanwhile(_) -> None:
        subprocess.run([*lock, "release", "06"], check=True, capture_output=True)
        {"他改口": lambda: window.main(["here", a["id"], "--start"]), "又开一轮": lambda: _open_round(repo),
         "又合进来": lambda: _commit(repo, RULE, "那边写的\n")}[change]()
    # 只换这个脚本眼里的 time:换掉全局的,subprocess 等命令退出时也会叫到 meanwhile,它跑 here 时手上还拿着的锁就等死了
    monkeypatch.setattr(window, "time", SimpleNamespace(monotonic=time.monotonic, sleep=meanwhile))
    capsys.readouterr()
    assert window.main(["merge", "fix-1"]) == 1
    assert why in capsys.readouterr().out and _now(repo, a)["status"] == tb.RECORDED and _git(repo, "log", "--merges", "--format=%H") == ""
    assert not (repo / ".git/parallel-tickets.lock").exists()


def _commit(repo, name, text, subject="别的对话提交的") -> None:
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(text, encoding="utf-8")
    _git(repo, "add", name)
    _git(repo, "commit", "-q", "-m", subject)


def test_nothing_is_sent_to_the_talk_he_annotates_in(window, repo, home, capsys):
    """这几条毛病是标注对话记的,它正开着:给他看、点头、合,打印里都没有发给它的消息。"""
    a = window.three[0]
    tb.put(tb.rounds_dir_of(repo), [a["id"]], session=OLD)
    _alive(home, (ME, "busy"), (OLD, "idle", "标注"))
    _transcript(home, OLD, _skill("a", None, "正文", name="annotation-round"))
    _fix(repo, window.copy, "fix-1", a)
    capsys.readouterr()
    assert [window.main([x, "fix-1"]) for x in ("show", "ok", "merge")] == [0] * 3
    out = capsys.readouterr().out
    assert "cc-socks" not in out and "SendMessage" not in out and OLD not in out


# ---------------------------------------------------------------- 大件:拆成票,交给调度窗口

BIG_DIR = ".scratch/认出改过的反馈-implementation"


def _tickets(repo, *states, folder=BIG_DIR) -> None:
    """实施目录里的票,一张一个 Progress(wontfix 的写在 Status);有的字段名加粗。"""
    d = repo / folder / "issues"
    d.mkdir(parents=True, exist_ok=True)
    for n, state in enumerate(states, 1):
        status, progress = (state, "not-started") if state == "wontfix" else ("ready-for-agent", state)
        text = f"# {n:02d}: 一张\n\nStatus: {status}\n**Progress**: {progress}\nBlocked by: none\n\n## Notes\n\nProgress: 正文里的不算\n"
        (d / f"{n:02d}-x.md").write_text(text, encoding="utf-8")


def _dispatcher(home, repo, doing, pid=None, session="44444444-aaaa-bbbb-cccc-000000000004") -> None:
    """登记一个调度窗口,在做 doing;pid 不给就是活着的(这个测试进程)。"""
    if not (home / ".claude/skills/parallel-tickets").exists():
        (home / ".claude/skills").mkdir(parents=True, exist_ok=True)
        (home / ".claude/skills/parallel-tickets").symlink_to(TICKETS)
    d = repo / ".git/parallel-tickets"
    d.mkdir(exist_ok=True)
    start = Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()[19]
    (d / "dispatcher.json").write_text(json.dumps({"identity": {"pid": pid or os.getpid(), "start": start, "session": session}}),
                                       encoding="utf-8")
    _transcript(home, session, *(_rec("a", None, f"<command-message>x</command-message>\n<command-name>/parallel-tickets</command-name>"
                                      f"\n<command-args>{x}</command-args>") for x in (".scratch/更早的-implementation", doing)))


def test_a_big_one_goes_to_a_dispatcher_window(window, repo, home, capsys):
    """拆成票的大件:弹出「做大件」窗口跑 /parallel-tickets,那条不再归维修窗口。它不算断了、谁也不去抢;改工具前的清单写明提交不写编号。"""
    a, b, _ = window.three
    _tickets(repo, "done", "not-started")
    assert window.main(["dispatch", str(a["no"]), str(repo / BIG_DIR) + "/"]) == 0
    assert "告诉他：开始了，在「做大件」窗口里做，要你定的也在那边问你。关了它就停下，说一声能接着做。" in capsys.readouterr().out
    line = (home / "ghostty.script").read_text(encoding="utf-8").splitlines()[1]
    assert re.fullmatch(rf"claude --session-id \S+ --name '做大件' '/parallel-tickets {BIG_DIR}'", line)
    got = _now(repo, a)
    assert got["tickets"] == {"dir": BIG_DIR, "machine": "pc"} and "window" not in got
    (home / "ghostty.args").unlink()
    _alive(home, (ME, "idle"))
    assert a["id"] not in [e["id"] for e in [*_board(repo).loose, *_board(repo).free()]]
    assert window.main(["open", a["id"]]) == 0                         # 照旧拿 open 去交:告诉它换哪条命令,不说已经在改了
    out = capsys.readouterr().out
    assert f"不归维修窗口，没交：「拨不到 1-31」。停着的，他说接着做就跑 {F.DISPATCH} {a['id']}\n" in out and "不用交" not in out
    assert window.main(["here", a["id"]]) == 0
    out = capsys.readouterr().out
    assert "拆成票在做的，不认领：拨不到 1-31\n" in out and "归这个窗口的 2 条" in out and _now(repo, a) == got
    lines = F.repair_lines(_board(repo))
    assert lines[0] == "清单里还没修的 2 条：" and lines[-2].startswith("拆成票在做的 1 条，提交不写编号") and a["id"] in lines[-1]
    assert not (home / "ghostty.args").exists()
    tb.put_aside(tb.rounds_dir_of(repo), a["id"])                    # 他说不拆了、直接改:先放下,再点名认领
    assert window.main(["here", a["id"]]) == 0 and "tickets" not in _now(repo, a) and _owner_of(repo, a) == ME


@pytest.mark.parametrize("states, fixed", [(["done", "in-progress"], False), (["done", "done"], True), (["done", "wontfix"], True),
                                           (["wontfix", "wontfix"], False), (["not-started", "wontfix"], False), ([], False)])
def test_a_big_one_is_fixed_when_its_tickets_are(window, repo, states, fixed):
    """大件修没修好看票:不做的以外张张做完、至少做成一张;提交里误写了它的编号也不算。认出来以后标成修好,票归了档也不会又冒出来。"""
    a, *_ = window.three
    _tickets(repo, *states)
    tb.put(tb.rounds_dir_of(repo), [a["id"]], tickets={"dir": BIG_DIR, "machine": "pc"}, window=None)
    _git(repo, "commit", "-q", "--allow-empty", "-m", "一张票", "-m", tb.trailer_line(a["id"]))
    b = _board(repo)
    assert (a["id"] in [e["id"] for e in b.left], bool(b.done(_now(repo, a)))) == (not fixed, fixed)
    assert (a["id"] in [x["id"] for x in b.halted]) == (not fixed)
    L.deliver(tb.rounds_dir_of(repo), repo, "pc")
    assert (_now(repo, a)["status"] == tb.FIXED) == fixed


def test_dispatch_needs_tickets_to_do(window, repo, home, capsys):
    """目录不对、没有要做的票:不记、不弹。没弹成的给一行能粘贴的命令,票记着,下次不用再写目录。"""
    a, b, _ = window.three
    assert window.main(["dispatch", a["id"]]) == 1 and "它们的实施目录" in capsys.readouterr().out
    assert window.main(["dispatch", a["id"], BIG_DIR]) == 1 and "没有要做的票：目录不对" in capsys.readouterr().out
    _tickets(repo, "done")
    assert window.main(["dispatch", a["id"], BIG_DIR]) == 1 and "都做完了" in capsys.readouterr().out
    assert "tickets" not in _now(repo, a) and not (home / "ghostty.args").exists()
    _tickets(repo, "in-progress")
    (home / "up").unlink()
    assert window.main(["dispatch", a["id"], b["id"], BIG_DIR]) == 1
    assert f"`cd {repo} && claude --name '做大件' '/parallel-tickets {BIG_DIR}'`" in capsys.readouterr().out
    (home / "up").touch()
    assert window.main(["dispatch", a["id"], b["id"]]) == 0 and "弹出了「做大件」窗口" in capsys.readouterr().out


@pytest.mark.skipif(not TICKETS.is_dir(), reason="这台没装 parallel-tickets")
def test_only_one_dispatcher_and_a_word_when_it_stopped(window, repo, home, capsys):
    """已有活着的调度窗口就不弹,照它在做哪一套告诉他;关了就停着,不当成断了,只在客服的清单里带一句(标注对话不提)。刚弹出来、还没登记的也认。"""
    a, *_ = window.three
    _tickets(repo, "done", "done", "in-progress", "wontfix", "not-started")
    _dispatcher(home, repo, ".scratch/别的-implementation")
    assert window.main(["dispatch", a["id"], BIG_DIR]) == 0
    assert "已经有一个调度窗口在做别的；它做完了请关掉它，说一声，我再开这个。" in capsys.readouterr().out

    def said() -> str:
        b = _board(repo)
        assert "要接着做" not in "\n".join(F.list_lines(b, kind=tb.MARKING))
        return "\n".join(F.list_lines(b, kind=tb.DESK))
    halted = "「拨不到 1-31」拆成 4 张票，做完 2 张，停着；要接着做，在这里说一声。"
    assert halted in said() and f"{F.DISPATCH} {a['id']}" in said()
    _dispatcher(home, repo, f"{BIG_DIR} 限额 80%")
    assert window.main(["dispatch", a["id"]]) == 0 and "做它的窗口开着，到那边说「继续」就行" in capsys.readouterr().out
    assert "停着" not in said() and "「拨不到 1-31」（大件在做，在「做大件」：4 张票做完 2 张）" in said()
    _dispatcher(home, repo, "")                                      # 他没带目录起的:认不出在做哪一套
    assert window.main(["dispatch", a["id"]]) == 0 and "认不出开着的那个在做哪一套" in capsys.readouterr().out
    assert "（大件在做，在「做大件」：4 张票做完 2 张；认不出开着的那个窗口做的是不是它）" in said() and "停着" not in said()
    assert not (home / "ghostty.args").exists()
    _dispatcher(home, repo, BIG_DIR, pid=2 ** 22 + 1)               # 窗口关了
    assert halted in said() and not any(e["id"] == a["id"] for e in _board(repo).loose)
    assert window.main(["here"]) == 0 and halted in capsys.readouterr().out
    assert window.main(["dispatch", a["id"]]) == 0 and (home / "ghostty.args").exists()
    (home / "ghostty.args").unlink()
    assert window.main(["dispatch", a["id"]]) == 0 and "没弹" in capsys.readouterr().out and not (home / "ghostty.args").exists()
    tb.put(tb.rounds_dir_of(repo), [a["id"]], tickets={"dir": BIG_DIR, "machine": "upc"})
    assert "在 upc 上做" in said() and "停着" not in said()


@pytest.mark.skipif(not TICKETS.is_dir(), reason="这台没装 parallel-tickets")
def test_merge_takes_the_lock_the_tickets_use(window, repo, home, monkeypatch, capsys):
    """有票正往主目录合:等,等不到不合。合的时候自己拿着那把锁,合完放掉。"""
    _fix(repo, window.copy, "fix-1", window.three[0])
    assert window.main(["show", "fix-1"]) == window.main(["ok", "fix-1"]) == 0
    _dispatcher(home, repo, BIG_DIR)
    monkeypatch.setattr(window, "LOCK_WAIT", 0)
    lock = [sys.executable, str(TICKETS / "scripts/ticket_lock.py"), "-C", str(repo)]
    subprocess.run([*lock, "acquire", "06", "--who", "ticket-06", "--op", "merge"], check=True, capture_output=True)
    capsys.readouterr()
    assert window.main(["merge", "fix-1"]) == 1 and "有一张票正往主目录合" in capsys.readouterr().out
    subprocess.run([*lock, "release", "06"], check=True, capture_output=True)
    hook = repo / ".git/hooks/post-merge"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text('#!/bin/bash\ncp "$(git rev-parse --git-common-dir)/parallel-tickets.lock/owner" "$HOME/owner"\n', encoding="utf-8")
    hook.chmod(0o755)
    assert window.main(["merge", "fix-1"]) == 0
    assert json.loads((home / "owner").read_text(encoding="utf-8"))["who"] == F.NAME and not (repo / ".git/parallel-tickets.lock").exists()


# ---------------------------------------------------------------- 清单与给他看的话

def test_noted_line_says_whether_it_really_got_there():
    e = {"no": 1, "summary": "这个序号\n是谁写的？", "quotes": []}
    assert F.noted_line(e) == ("📝 **记下了，已经交给「维修窗口」**：这个序号 是谁写的？你接着标，改好了直接换上，换上时弹桌面提醒。"
                               "记错了说一声。")
    assert F.noted_line({"no": 1, "summary": "一处。", "quotes": []}, "请你粘贴") == "📝 **记下了，但窗口没弹出来**：一处。请你粘贴"


def test_a_trouble_he_brings_up_again_gets_its_own_line(repo, home):
    """他又说到早就记过的:照现在的状态拼好整行,他看 📝 知道它记着,看「早就」知道不是又记了一件。他开口才修的写明怎么开口;
    改好的写等他看图,点过头的写还没换上,
    别的写还没修好。"""
    held = _said(repo, "两个样本不再共用一个框。", aside=True, offered=True)
    look, nod, mine = (_said(repo, n) for n in ("停在行名上弹说明", "点过头的", "在修的"))
    _own(repo, look, "s-busy", waits=tb.LOOK)
    _own(repo, nod, "s-busy", waits=tb.OK)
    _own(repo, mine, "s-busy", since=tb._iso(F.dt.datetime.now(F.dt.timezone.utc)))
    _alive(home, ("s-busy", "busy"))
    b = _board(repo)
    a, c = (F.known_line(b, _now(repo, e)) for e in (held, look))
    assert re.fullmatch(r"📝 \*\*早就记下了，还没修\*\*：记的是「两个样本不再共用一个框」（攒着：[^）]+）。要修就说「修」", a), a
    assert re.fullmatch(r"📝 \*\*早就记下了，改好了，等你看过再换上\*\*：记的是「停在行名上弹说明」（看改好的图，在「维修窗口」：[^）]+）", c), c
    assert [F.known_line(b, _now(repo, e)).split("「")[0] for e in (nod, mine)] == ["📝 **早就记下了，还没换上**：记的是", "📝 **早就记下了，还没修好**：记的是"]
    for kind in (tb.MARKING, tb.DESK, tb.OTHER):
        text = "\n".join(F.list_lines(b, kind=kind))
        assert f"| {a}\n" in text and f"| {c}\n" in text and text.count(F.PASTE_KNOWN) == 1
    assert f"| {a}\n" in (text := "\n".join(F.carry_lines(b, "客服"))) and text.count(F.PASTE_KNOWN) == 1


def test_board_sorts_the_list_by_commits_and_by_window(repo, home, monkeypatch):
    """还没修的按提交认(带编号的合进来就算修好,状态没人改也一样),一行两个编号的认不出;标成修好的,在哪台标的都算;每条写现在
    到哪了。"""
    rounds = tb.rounds_dir_of(repo)
    names = ("没归过", "在做", "等他看", "关了", "别处", "合了", "一行俩", "别的机器修的", "本机标的", "不急的")
    e = {n: _said(repo, n) for n in names}
    _own(repo, e["在做"], "s-busy")
    _own(repo, e["等他看"], "s-busy", waits=tb.LOOK)
    _own(repo, e["关了"], "s-gone")
    _own(repo, e["别处"], "s-far", machine="upc", at="2026-12-20T15:03:00.000Z")
    tb.put_aside(rounds, e["不急的"]["id"])
    _alive(home, ("s-busy", "busy"), ("not-a-window", "busy"))
    _git(repo, "commit", "-q", "--allow-empty", "-m", "修", "-m", tb.trailer_line(e["合了"]["id"]))
    _git(repo, "commit", "-q", "--allow-empty", "-m", "修", "-m", f"Tool-Bug: {e['一行俩']['id']}, {e['没归过']['id']}")
    tb.update(rounds, e["别的机器修的"]["id"], machine="upc", status=tb.FIXED)
    tb.update(rounds, e["本机标的"]["id"], machine="pc", status=tb.FIXED)
    b = _board(repo)
    got = {x["summary"]: x for x in b.entries}
    assert [x["summary"] for x in b.left] == ["没归过", "在做", "等他看", "关了", "别处", "一行俩", "不急的"]
    assert [b.state(got[n]) for n in names[:5]] == [None, F.WORKING, F.WORKING, F.CLOSED, F.ELSEWHERE]
    assert [x["summary"] for x in b.loose] == ["没归过", "关了", "一行俩"]
    assert [n for n in names if b.done(got[n])] == ["合了", "别的机器修的", "本机标的"]
    assert b.windows == {"s-busy", "s-gone"} and set(b.live) == {"s-busy"}
    text = "\n".join(F.list_lines(b, kind=tb.OTHER))
    assert text.startswith("没修的 7 条\n")
    for row in ("没归过（没人在修：还没交到维修窗口，去「客服」说一声接着修）", "在做（在修或排队，在「维修窗口」：那个窗口在忙，没记是哪件在修）",
                "等他看（看改好的图，在「维修窗口」：改好了，等你看图）", "关了（没人在修：原来修它的窗口关了，去「客服」说一声接着修）",
                "别处（另一台在修：在 upc 上）", "不急的（攒着："):
        assert re.search(rf"\| 📝 \*\*早就记下了，(还没修|还没修好|改好了，等你看过再换上)\*\*：记的是「{re.escape(row.replace("（", "」（", 1))}", text), row
    assert f"他说的就是其中哪条的（说号的照 # 后面的数认；命令里也认这个号，只写 1 这样的数字，带着 # 会被当成注释丢掉）：不另记，{F.PASTE_KNOWN}。只问记了几件、到哪了的，不贴 📝 那行（括号里的「你」指他）" in text and "刷新了还是旧的，多半是这台没更新代码" in text and "存好" not in text
    assert f"{F.OPEN} {' '.join(x['id'] for x in b.loose)}\n" in text and f"攒着的，他说修、一起修：{F.OPEN} {e['不急的']['id']}（" in text
    assert F.OPEN not in (mine := "\n".join(F.list_lines(b, kind=tb.REPAIR))) and "📝" not in mine
    assert f"`{tb.TRAILER_KEY}: <编号>`" in F.repair_lines(b)[-1] and len(F.repair_lines(b)) == 9
    monkeypatch.setattr(F, "RECENT_DAYS", -1)                       # 当成都是很久以前修好的:不再列
    assert "天内修好的" not in "\n".join(F.list_lines(b, kind=tb.MARKING))


def test_nothing_is_looked_up_for_an_empty_list(tmp_path):
    def never():
        raise AssertionError("清单空着,不该问仓库")
    b = F.look(tmp_path, never, "pc")
    assert F.list_lines(b, kind=tb.OTHER) == ["没修的 0 条"] and F.repair_lines(b) == []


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


def test_one_can_be_taken_away_to_talk_about(window, repo, home, monkeypatch, capsys):
    """维修窗口开着,他把其中一件拿去另一个对话谈:那边认得走,这边不再当成自己的,也不算断了;那边关了才算断。"""
    a, b, _ = window.three
    talk = "55555555-aaaa-bbbb-cccc-000000000005"
    _alive(home, (ME, "idle"), (talk, "busy"))
    tb.put_aside(tb.rounds_dir_of(repo), a["id"], "单独谈")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", talk)
    window.main(["here", a["id"]])
    capsys.readouterr()
    got = _now(repo, a)
    assert got["window"]["session"] == talk and "aside" not in got and _owner_of(repo, b) == ME
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    window.main(["here"])
    assert a["id"] not in capsys.readouterr().out and a["id"] not in {e["id"] for e in _board(repo).loose}
    _alive(home, (ME, "idle"))
    assert a["id"] in {e["id"] for e in _board(repo).loose}


def test_the_one_taken_away_is_not_merged_here(window, repo, home, monkeypatch, capsys):
    """拿去单独谈的那件,这边分支上还留着它的提交:给他看、记点头、合都不行,退掉才行。"""
    a, b, _ = window.three
    talk = "55555555-aaaa-bbbb-cccc-000000000005"
    _fix(repo, window.copy, "fix-1", a)
    (of_a,) = tb.live_fix_commits(repo, ["fix-1", "^work"])
    _fix(repo, window.copy, "fix-1", b, path="path2_web_ui/src/b.ts")
    _alive(home, (ME, "idle"), (talk, "idle", "谈那一件"))
    tb.put_aside(tb.rounds_dir_of(repo), a["id"], "单独谈")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", talk)
    assert window.main(["here", a["id"]]) == 0
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    capsys.readouterr()
    for x in ("show", "ok", "merge"):
        assert window.main([x, "fix-1"]) == 1 and "归别的对话的，提交却在这个分支上：拨不到 1-31（「谈那一件」）" in capsys.readouterr().out, x
    _git(window.copy, "revert", "--no-edit", of_a)
    assert [window.main([x, "fix-1"]) for x in ("show", "ok", "merge")] == [0, 0, 0]
    assert _now(repo, a)["status"] == tb.RECORDED and _now(repo, b)["status"] == tb.FIXED


def test_here_in_an_ordinary_talk_says_what_is_true(window, repo, home, monkeypatch, capsys):
    """没登记的对话:认到了才说在这里改;没认到的说清在谁手上、怎么拿过来;手上有件时再跑,不当成他在问用法。清单、open 都说得出它停在哪。"""
    a, talk = window.three[0], "55555555-aaaa-bbbb-cccc-000000000005"
    _alive(home, (ME, "busy", "修改修改工具"), (talk, "busy", "随便聊聊"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", talk)
    capsys.readouterr()
    assert window.main(["here", a["id"]]) == 0
    out = capsys.readouterr().out
    assert "没认到，不要改：拨不到 1-31（「修改修改工具」）" in out and "这件在这里改" not in out and "问用法" not in out
    mine = _said(repo, "这里在改的")
    assert window.main(["here", mine["id"]]) == 0 and "告诉他：「这件在这里改" in capsys.readouterr().out
    assert window.main(["here"]) == 0
    out = capsys.readouterr().out
    assert "只做他在这里点名的" in out and "问用法" not in out and "这件在这里改" not in out
    _alive(home, (ME, "busy", "修改修改工具"), (talk, "idle", "随便聊聊"))
    assert "「这里在改的」（等你回话，在「随便聊聊」：停在那个对话里，你回一句才接着做）" in "\n".join(F.list_lines(_board(repo), kind=tb.DESK))
    assert window.main(["open", mine["id"]]) == 0 and "还在「随便聊聊」对话手上" in capsys.readouterr().out and _owner_of(repo, mine) == talk
    tb.put_aside(tb.rounds_dir_of(repo), mine["id"])                                           # 照它说的先放着,就交得出去
    assert window.main(["open", mine["id"]]) == 0 and _owner_of(repo, mine) == ME
    done = _said(repo, "已经修好的")
    _own(repo, done, talk, registered=False)
    tb.update(tb.rounds_dir_of(repo), done["id"], machine="pc", status=tb.FIXED)
    capsys.readouterr()
    assert window.main(["open", done["id"]]) == 0 and "对话手上" not in capsys.readouterr().out


@pytest.mark.parametrize("text", ["{", "[1]", '{"x": 1}'])
def test_a_broken_list_of_windows_does_not_block(cli, repo, home, text):
    """登记名单坏了:当空的,交得出去,顺手重写。"""
    f = repo / ".git" / F.WINDOWS
    f.parent.mkdir()
    f.write_text(text, encoding="utf-8")
    e = _said(repo, "一处")
    assert cli.main(["open", e["id"]]) == 0 and F.registered(repo) == {_owner_of(repo, e)}


@pytest.mark.parametrize("taken_out", [False, True])
def test_an_ordinary_talk_keeps_its_one(window, repo, home, monkeypatch, capsys, taken_out):
    """普通对话(或拿去单独谈的那个)手上有一件,停下来等他回话。标注对话这时又记一件:新的交给维修窗口,那一件不动;关了才算断,
    自动交回维修窗口。"""
    talk, rounds = "55555555-aaaa-bbbb-cccc-000000000005", tb.rounds_dir_of(repo)
    a = window.three[0] if taken_out else _said(repo, "普通对话里在改的")
    if taken_out:
        tb.put_aside(rounds, a["id"], "单独谈")
    _alive(home, (ME, "idle"), (talk, "busy"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", talk)
    assert window.main(["here", a["id"]]) == 0
    assert "没登记成维修窗口" in capsys.readouterr().out and _owner_of(repo, a) == talk
    for status in ("busy", "idle", "waiting"):
        _alive(home, (ME, "idle"), (talk, status))
        assert a["id"] not in {e["id"] for e in _board(repo).loose}, status
    _alive(home, (ME, "busy"), (talk, "idle"))
    new = _said(repo, "标注时又说的")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OLD)
    assert window.main(["open", new["id"]]) == 0
    assert _owner_of(repo, new) == ME and _owner_of(repo, a) == talk and a["id"] not in capsys.readouterr().out
    _alive(home, (ME, "busy"))
    assert [e["id"] for e in _board(repo).loose] == [a["id"]]
    assert window.main(["open", "--read-through"]) == 0 and _owner_of(repo, a) == ME
    assert not (home / "ghostty.args").exists()


def test_he_agrees_to_make_it_the_window(window, repo, home, monkeypatch, capsys):
    """他明确同意以后,这个对话才收别的,当场告诉他;没同意、只打过 /annotation-fix 的不收,也不教它去收。同意只管这一次开着:关掉、改天接着开
    那段对话,不再是维修窗口。已经开着两个的,不再登记第三个。"""
    talk = "55555555-aaaa-bbbb-cccc-000000000005"
    e = _said(repo, "没人在改的")
    _transcript(home, talk, _skill("a", None, "正文", name="annotation-fix"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", talk)
    _alive(home, (talk, "busy", "随便聊聊"), (ME, "idle", "改过名的"))
    capsys.readouterr()
    assert window.main(["here"]) == 0 and _owner_of(repo, e) is None
    out = capsys.readouterr().out
    assert "他在问用法的，只答；他想从头看一遍" in out and "请他去「改过名的」说" in out and "从现在起是维修窗口" not in out
    F.register(repo, OLD, "脚本弹出来的")
    _alive(home, (talk, "busy", "随便聊聊"), (ME, "idle", "改过名的"), (OLD, "busy", "另一个"))
    assert window.main(["here", "--agreed", "就在这里收吧"]) == 1 and talk not in F.registered(repo)
    assert "没登记，维修窗口已经开着 2 个，最多 2 个（开着的：「改过名的」、「另一个」）。请他去开着的那边说" in capsys.readouterr().out
    _alive(home, (talk, "busy", "随便聊聊"))
    marking = "66666666-aaaa-bbbb-cccc-000000000006"                                          # 标注对话只记毛病,当不了;没查到自己的也不登记
    _transcript(home, marking, _skill("a", None, "正文", name="annotation-round"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", marking)
    assert window.main(["here", "--agreed", "就在这里收吧"]) == 1 and "只记毛病、不改工具" in capsys.readouterr().out
    _transcript(home, "没开着的")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "没开着的")
    assert window.main(["here", "--agreed", "就在这里收吧"]) == 1 and F.registered(repo) == {ME, OLD}
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", talk)
    capsys.readouterr()
    assert window.main(["here", "--agreed", "就在这里收吧"]) == 0 and _owner_of(repo, e) == talk
    out = capsys.readouterr().out
    assert "**这个对话（「随便聊聊」）从现在起是维修窗口**" in out and "现在读 .claude/skills/annotation-fix/SKILL.md，全文照做" in out
    assert talk in F.registered(repo) and talk in _board(repo).windows
    _alive(home, ("别的", "busy"), (talk, "idle", "随便聊聊"))                                  # 接着开,换了进程
    assert talk not in _board(repo).windows
    new = _said(repo, "又说一件")
    assert window.main(["open", new["id"]]) == 0 and _owner_of(repo, new) not in (talk, None)       # 弹了新的


def test_he_is_told_the_real_name_and_that_a_box_is_open(cli, repo, home, monkeypatch, capsys):
    """他把窗口改了名,📝、清单、提醒里写的都是现在的名字;关了的照对话记录里最后一次写的。那边正弹着选择框的,当场说点完才开始。"""
    a, b = _said(repo, "拨不到"), _said(repo, "又一处")
    _own(repo, a, OLD, waits=tb.LOOK)
    _alive(home, (OLD, "waiting", "修改修改工具"))
    spec = importlib.util.spec_from_file_location("_tool_bug", REPO / ".claude/skills/annotation-round/scripts/tool_bug.py")
    bug = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bug)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ME)
    _transcript(home, ME, _skill("a", None, "正文", name="annotation-round"))
    capsys.readouterr()
    assert bug.main(["said", "--round", "r", "--step", "s", "--quote", "x", "--summary", "第三处", "--fix"]) == 0
    assert "📝 **记下了，已经交给「修改修改工具」，但它正弹着一个框等你**：第三处。去那边点完，它马上开始这件。" in capsys.readouterr().out
    text = "\n".join(F.list_lines(_board(repo), kind=tb.MARKING))
    assert "（看改好的图，在「修改修改工具」：" in text and "（点选择框，在「修改修改工具」：那边弹着一个框，你点完它才接着做）" in text
    new = _said(repo, "再一处")
    assert cli.main(["open", new["id"]]) == 0 and "交给「修改修改工具」了，它正弹着一个框等你，点完马上开始" in capsys.readouterr().out
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OLD)
    assert cli.main(["ask", b["id"]]) == 0
    assert "请到「修改修改工具」回一句" in (home / "notified").read_text(encoding="utf-8")
    _alive(home)
    _transcript(home, OLD, {"type": "agent-name", "agentName": "旧名", "sessionId": OLD}, {"type": "agent-name", "agentName": "带\"引号的", "sessionId": OLD},
                {"type": "x", "pad": "长" * 100})
    assert F.name_of(OLD, {}) == '带"引号的' and F.name_of("没有记录的", {}) == F.NAME
    auto = {"type": "ai-title", "aiTitle": "自动起的标题"}                                     # 没改过名的,窗口上显示自动起的标题
    _transcript(home, "auto", auto)
    _transcript(home, "both", {"type": "agent-name", "agentName": "他起的"}, auto)
    assert F.name_of("auto", {}) == "自动起的标题" and F.name_of("both", {}) == "他起的"
    monkeypatch.setattr(F, "NAME_TAIL", 50)                                                   # 末尾那一段里没有,再从头找
    assert F.name_of(OLD, {}) == '带"引号的'


def test_the_review_goes_into_the_merge_message(window, repo, home, capsys):
    """审过的,结果写进合并说明;没审的照合,说明里没有这一段。"""
    a, b, _ = window.three
    for br, e, more in (("fix-r", a, ["--reviewed", "指出 1 处：\n已改"]), ("fix-s", b, [])):
        _fix(repo, repo / f".claude/worktrees/{br}", br, e, path=f"path2_web_ui/src/{br}.ts")
        assert window.main(["show", br]) == window.main(["ok", br]) == 0
        assert f"现在就合：uv run python .claude/skills/annotation-fix/scripts/window.py merge {br}。" in capsys.readouterr().out
        assert window.main(["merge", br, *more]) == 0
        assert ("审查：指出 1 处： 已改" in _git(repo, "log", "-1", "--format=%B")) is bool(more)
