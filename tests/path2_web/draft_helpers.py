"""起草题测试的共用搭法(全在临时目录上):造一份对话记录、摆一道起草题、替他在页面上点「好 / 不好」。

两个写定义脚本只认他点了「好」的起草题(path2_web/annotation/draft.py、questions.py「起草题」),所以写定义的测试都先
经这里摆题、作答,再带 --question 写。
"""
from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path
from typing import Sequence

from path2_web.annotation import draft, store
from path2_web.annotation import questions as Q


def said_at(day: str, hour: int = 12) -> str:
    """本机日期 day 那天 hour 点的时刻,写成对话记录里的 UTC 时刻(…Z):不论本机在哪个时区,读回来都是 day 那天。"""
    local = dt.datetime.fromisoformat(f"{day}T{hour:02d}:00:00").astimezone()
    return local.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def transcript(path: Path, said: Sequence[tuple[str, str]], *, session: str = "s-test") -> Path:
    """写一份对话记录:said 是 [(本机日期, 他打的一段字)…],每段一条他发的消息(verbatim 认作他的原话)。"""
    rows = []
    for i, (day, text) in enumerate(said, 1):
        rows.append({"type": "user", "origin": {"kind": "human"}, "sessionId": session, "uuid": f"u-{i}",
                     "timestamp": said_at(day), "message": {"role": "user", "content": text}})
        rows.append({"type": "assistant", "sessionId": session, "uuid": f"a-{i}", "timestamp": said_at(day),
                     "message": {"role": "assistant", "content": [{"type": "text", "text": "好的，记下了"}]}})
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path


def part(cfg: dict, kind: str, key: str, text: str, *, new: bool = False, sources: Sequence[str] = (),
         added: Sequence[str] = ()) -> dict:
    """照临时标注目录现在的样子起草一处(draft.build_part):kind 是 pattern / feature,key 是名字(特征也可以是编号)。"""
    state = store.read_annotations(cfg)["state"]
    return draft.build_part(state, draft.resolve(state, kind, key, new=new), text, sources=sources, added=added)


def place(rounds: Path, parts: list, *, pattern: str = "new_step", topic: str = "测试起草",
          transcripts: Sequence[Path] = ()) -> dict:
    """在临时轮次目录里摆一道起草题,返回摆下的题。"""
    q = {"type": Q.DRAFT, "topic": topic, "parts": parts}
    if transcripts:
        q["transcripts"] = [str(t) for t in transcripts]
    return Q.place(rounds, pattern, q, machine="pc")


def answer(cfg: dict, q: dict, value: str = "approve", note: str | None = None) -> str:
    """替他在页面上答这道题:写一条回答记录(页面写的那种批次,不带会话代写的标记),返回它的编号。"""
    r = store.read_annotations(cfg)
    rid = f"r-{cfg.get('machine', 'pc')}-{r['next_seq']}"
    v = {"id": rid, "pattern": q["pattern"], "question": q["id"], "value": value, **({"note": note} if note else {})}
    store.append_batch(cfg, [{"kind": "reply", "id": rid, "base": None, "value": v}])
    return rid


def approved(cfg: dict, rounds: Path, kind: str, key: str, text: str, *, new: bool = False,
             sources: Sequence[str] = (), added: Sequence[str] = (), transcripts: Sequence[Path] = ()) -> str:
    """起草一处、摆成题、他点了「好」:返回题号。"""
    q = place(rounds, [part(cfg, kind, key, text, new=new, sources=sources, added=added)], transcripts=transcripts)
    answer(cfg, q)
    return q["id"]


def chat_answer(mapping: Path, qid: str, value: str, quote: str, *, at: str = "2026-12-14T09:00:00Z", **extra) -> None:
    """账本里早先替他记下的、他在对话里答题的那一处(answer <题号>):现在 say 不收了,旧的照样要读得出,直接写进去。"""
    from path2_web.annotation import ledger as L
    doc = L._open(mapping)
    new = copy.deepcopy(L._current(doc))
    new.setdefault("user", {}).setdefault("places", {})[f"answer {qid}"] = {"value": value, "quote": quote, "at": at, **extra}
    L._commit(doc, new, "", None)
