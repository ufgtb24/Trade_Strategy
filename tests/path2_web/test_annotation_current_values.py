"""几样判断读现在的值(spec §2.7):他先说 A、后改口 B,判断按 B 走,不翻全部历史、不只认最早一句。

只用合成数据:mapping 写在临时目录,账本只经 path2_web/annotation/ledger.py 的写命令写(say / unsay / tag / cond /
rename / todo),标注用临时目录(store.append_batch 写),不读真实标注、不读行情。

§2.7 每条一组,旧 4 轮里没有材料的几条(还作不作数、node 改名)只能由这里核(重放报「一样」不算核过):
- 升级题怎么答过:每条反馈一个现在的答法,先答「接受」后改「换个译法」,交还前的检查与旧的升级计数都按后一句走;
  答法只按反馈记,写组名拒写;
- 还作不作数:同意后能撤回,撤回后反馈状态照常算(redefined 不再起作用);没带原话写不进;
- 回不来的写法:只看 pattern 定义里有没有他明说的那句,定义里删掉之后不再被认可,账本里的旧出局核对句不算;
- 条件的译法:读定义的那句被改了 → 要重译;照新句重记一次就不再报;读法同样;
- node 改名:a → b → c 之后账本里引它的地方都是 c,不留改名链;
- 切法题答了改切法、下一轮只改切法:存成待办上的结构(single_task),开头判断照它,做完拿掉就不再判;
- 旧反馈换新写法那一批:由配置点名的标注批次认,不读账本;
- 增删特征定义条目前找他以前的话:四项核对 ② 只列三个住处现在的话,账本里被换掉的旧话不列。
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from path2_web.annotation import ledger as L
from path2_web.annotation import match

HEAD = """# compare 用的 mapping(合成)
pattern: p
reference: bo    # 基准 node
features:
  w-pc-1: bo
notes:
  bo: 放量突破
"""
T1, T2, T3 = "2026-12-14T10:00:00Z", "2026-12-14T10:05:09Z", "2026-12-14T10:10:00Z"


@pytest.fixture
def mp(tmp_path):
    p = tmp_path / "mapping.yaml"
    p.write_text(HEAD, encoding="utf-8")
    return p


def _session(p) -> dict:
    return yaml.safe_load(Path(p).read_text(encoding="utf-8")).get("session")


def _red(p, fid: str, status: str = "matched", read=None) -> bool:
    """反馈在这份账本下算不算朱红(后端 /feedback/status 的判法:status_inputs 的原因标签 + match.is_red)。"""
    tags, _ = L.status_inputs(_session(p), read, "p")
    return match.is_red(status, tags.get(fid))


# ───────────────────────── 还作不作数 ─────────────────────────

def test_counts_withdrawn_after_consent_makes_the_feedback_count_again(mp):
    assert _red(mp, "f-pc-1")
    L.say(mp, ["counts f-pc-1"], "no", "这条不作数了", at=T1)
    L.set_tag(mp, "f-pc-1", "redefined")
    assert not _red(mp, "f-pc-1")                       # A:他同意不再作数,在买也不红
    L.say(mp, ["counts f-pc-1"], "yes", "还是作数吧", at=T2)
    assert _red(mp, "f-pc-1")                           # B:他撤回,照常算
    assert "tags" not in (_session(mp).get("by_session") or {})


def test_counts_removed_by_unsay_also_stops_redefined(mp):
    L.say(mp, ["counts f-pc-1"], "no", "这条不作数了", at=T1)
    L.set_tag(mp, "f-pc-1", "redefined")
    assert "redefined 一并拿掉了" in L.unsay(mp, ["counts f-pc-1"])
    assert _red(mp, "f-pc-1")


def test_a_stored_redefined_without_his_current_no_does_not_count(mp):
    """存着的 redefined 只跟着 counts 现在的值:他现在没说着 no 的(整段写进来的账本),读的时候不作数。"""
    L.write_session(mp, {"format": 2, "by_session": {"tags": {"f-pc-1": "redefined", "f-pc-2": "hindsight"}},
                         "user": {"places": {"counts f-pc-1": {"value": "yes", "quote": "还是作数", "at": T1}}}})
    tags, _ = L.status_inputs(_session(mp))
    assert tags == {"f-pc-2": "hindsight"}
    assert L.tags(_session(mp)) == {"f-pc-2": "hindsight"}


def test_counts_needs_his_words(mp):
    for quote in ("", "  ", None):
        with pytest.raises(L.LedgerError, match="原话"):
            L.say(mp, ["counts f-pc-1"], "no", quote, at=T1)
    assert not mp.read_text(encoding="utf-8").count("session")
    with pytest.raises(L.LedgerError, match="不再作数"):
        L.set_tag(mp, "f-pc-1", "redefined")
