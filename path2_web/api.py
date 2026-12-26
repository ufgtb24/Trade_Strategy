"""HTTP 路由 + SSE 扫描编排。create_app 注入 registry/config/outputs_root。

读行情一律经 data.read_bars(数据墙:行截到训练段末日 TRAIN_END,代码常量;扫描 worker 由
cap_at_train_end=True 走同一个函数),目录取配置的 view_dataset_dir(截到训练段末日的那份副本)。
单股预览与扫描的区间终点截到 TRAIN_END;越过数据墙的扫描文件(scan.within_data_wall 为假)不给打开。"""
from __future__ import annotations

import asyncio
import dataclasses
import json
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Request
from fastapi import Path as FPath
from pydantic import BaseModel, Field, field_validator
from sse_starlette.sse import EventSourceResponse

from path2.dag import diagnose as _dag_diagnose
from path2.dag.engine import analyze as _dag_analyze_engine
from path2_web import scan as scan_mod
from path2_web.app_run import (BarsUnavailable, NoDataDir, NoSymbol, app_buys, load_bars,
                               require_eval_meta, run_app)
from path2_web.app_version import app_ver
from path2_web.config import finder_settings, machine_name, page_origins, rounds_dir, train_segment
from path2_web.data import TRAIN_END, list_symbols, serialize_ohlc, slice_window
from path2_web.diagnose import diagnose_symbol, derive_response, Query
from path2_web.finder import Finder, random_window
from path2_web.peaks import peak_lines
from path2_web.mapping import read_mappings
from path2_web.snapshot_fingerprint import ManifestMissing
from path2_web.tip_text import bi
from path2_web.gate_collector import attach_and_collect, detach
from path2_web.serialize import serialize_pattern
from path2_web.annotation import authorship as annotation_authorship
from path2_web.annotation import membership as annotation_membership
from path2_web.annotation import match as annotation_match
from path2_web.annotation.cut_check import check_cut
from path2_web.annotation import store as annotation_store
from path2_web.annotation import question_refs as annotation_question_refs
from path2_web.annotation import questions as annotation_questions
from path2_web.annotation import remarks as annotation_remarks
from path2_web.annotation import round_step as annotation_round_step
from path2_web.annotation import fix_jump as annotation_fix_jump
from path2_web.annotation import fix_window as annotation_fix_window
from path2_web.annotation import tool_bugs as annotation_tool_bugs
from path2_web.annotation import ledger as annotation_ledger
from path2_web.annotation import standardized
from path2_web.annotation.changes import pattern_changes
from path2_web.config import view_dataset_dir

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ParamsSaveRequest(BaseModel):
    pattern_id: str
    name: str          # app 目录下文件名,白名单 ^[A-Za-z0-9_\-]+\.yaml$
    params: dict


class WcMirrorRequest(BaseModel):
    """WC 镜像落盘请求(探索态诊断用):前端修改 WC 时把当前 WC 落盘 wc.json,供终端读。"""
    pid: str
    scan_ts: str
    win_start: str
    win_end: str
    start_date: str
    end_date: str
    wc: dict          # WC.currentDict(完整 Params dict,容忍探索改坏,不走 strict 校验)
    enabled: bool     # WC.enabled(终端据此判断探索态:enabled=false 忽略 wc.json)


class RepairJumpRequest(BaseModel):
    """去一段对话所在的终端窗口:只给对话编号(path2_web/annotation/fix_jump.py)。"""
    session: str


class WcClearRequest(BaseModel):
    """WC 镜像清理请求:discardWorkingCopy 触发,删 wc.json。"""
    pid: str


_PARAM_FILE_RE = re.compile(r"^[A-Za-z0-9_\-]+\.yaml$")

# \w 含中文; 允许小数点(调参脚本产物如 tune-bo-exceed_threshold-0.01-buf250),
# 但禁首点 → 排除 . / .. / 隐藏文件; \w 天然排除 / \ 空格(防穿越)
_SCAN_NAME_RE = re.compile(r"^(?!\.)[\w\-.]+$", re.UNICODE)


def _data_dir(cfg: dict) -> Path:
    """网页读行情的目录:配置的 view_dataset_dir(相对路径按 repo root 解析);目录不存在 → 503。"""
    d = view_dataset_dir(cfg)
    if not d.is_dir():
        raise HTTPException(503, f"行情目录不存在: {d}(用 scripts/data/make_train_snapshot.py 生成)")
    return d


def _bars_http_error(e: BarsUnavailable) -> HTTPException:
    """读不到行情 → HTTP:行情目录不存在 503,没有这只股票 404,代码名不合格 400(文字取 app_run 的原文)。"""
    code = 503 if isinstance(e, NoDataDir) else 404 if isinstance(e, NoSymbol) else 400
    return HTTPException(code, str(e))


def _bars(cfg: dict, symbol: str) -> pd.DataFrame:
    """读一只股票(app_run.load_bars → data.read_bars:截到训练段末日)。代码名不合格 → 400;
    没有这只股票 → 404;行情目录不存在 → 503。"""
    try:
        return load_bars(cfg, symbol)
    except BarsUnavailable as e:
        raise _bars_http_error(e) from None


def _all_bars(cfg: dict, symbol: str) -> pd.DataFrame:
    """一只股票截到训练段末日的全部行情(按代码打开、参照层用)。截完一根都不剩的(2026 年才上市的)→ 404:
    配置的目录误指到完整行情也打不开它。代码名不合格 → 400,没有这只股票 → 404(同 _bars)。"""
    df = _bars(cfg, symbol)
    if len(df) == 0:
        raise HTTPException(404, f"{symbol} 在训练段末日 {TRAIN_END} 及以前没有行情")
    return df


def _check_dates(start, end) -> None:
    if not (isinstance(start, str) and _DATE_RE.fullmatch(start)
            and isinstance(end, str) and _DATE_RE.fullmatch(end)):
        raise HTTPException(400, "start / end 必须是 YYYY-MM-DD")


def _clamp_range(start: str, end: str) -> tuple[str, str]:
    """单股预览 / 扫描的区间:终点截到训练段末日 TRAIN_END;起点晚于它 → 400。"""
    _check_dates(start, end)
    end = min(end, TRAIN_END)
    if start > end:
        raise HTTPException(400, f"{start} 晚于区间终点 {end}(行情只到训练段末日 {TRAIN_END})")
    return start, end


def _main_checkout() -> Path:
    """工具的毛病在哪个仓库认修好没有:本仓库的主目录。"""
    return annotation_tool_bugs.main_checkout(Path(__file__).resolve().parent)


def _page_changed() -> Optional[float]:
    """跑着的这份代码里前端源文件最新的修改时刻(秒);没有前端目录为 None。页面拿它认「载入以后换过新的」:用文件的修改时刻,不用
    提交时刻——从另一台拉来的提交时刻是老的,普通对话里直接改的还没提交。目录也算:删掉一个文件只改它所在目录的时刻。"""
    src = Path(__file__).resolve().parents[1] / "path2_web_ui" / "src"
    return max(f.stat().st_mtime for f in (src, *src.rglob("*"))) if src.is_dir() else None


def _repairs(cfg: dict) -> annotation_fix_window.Board:
    """标注工具的毛病现在的样子,连同这台机器上开着的对话。认不出主目录、git 出错或跑不起来、机器名不合格、读不了文件 → 503。"""
    try:
        return annotation_fix_window.look(rounds_dir(cfg), _main_checkout, machine_name(cfg), annotation_fix_window.agents())
    except (annotation_tool_bugs.NotInRepo, RuntimeError, ValueError, OSError, subprocess.SubprocessError) as e:
        raise HTTPException(503, str(e)) from None


def _validate_scan_name(name: str) -> None:
    """扫描结果文件名 stem 白名单校验。非法 → 400。默认时间戳名也满足。"""
    if not name or not _SCAN_NAME_RE.fullmatch(name):
        raise HTTPException(400, f"非法扫描名称: {name!r}(仅允许字母/数字/下划线/连字符/中文)")


def _order_like_schema(data: dict, params_cls) -> dict:
    """把手写 params.yaml 解析出的 dict 按 `Params.key_order()` 重排(顶层 section +
    每个 section 内字段两层)。

    只动顺序:不校验、不补默认、不丢弃——声明里没有的键按原相对顺序追加在各自末尾,
    因而不破坏 /params/file「允许装载任意 yaml」的语义。Params 缺失或不认识
    key_order(非 ParamsBase 后代)→ 原样返回。

    落盘不受影响:/params/save 仍走 ruamel round-trip 保注释保键序,文件里人工维护的
    顺序与注释归属不动,归一只发生在读出来给编辑区显示这一路。
    """
    key_order = getattr(params_cls, "key_order", None)
    if not callable(key_order):
        return data
    try:
        order = key_order()
    except Exception:
        return data

    def _reorder(d: dict, keys) -> dict:
        known = [k for k in keys if k in d]
        return {k: d[k] for k in known + [k for k in d if k not in known]}

    out = _reorder(data, list(order))
    for name, field_names in order.items():
        sect = out.get(name)
        if isinstance(sect, dict):
            out[name] = _reorder(sect, field_names)
    return out


class ScanRequest(BaseModel):
    pattern_ids: list[str] = Field(..., min_length=1)
    start_date: str
    end_date: str
    workers: int = 8
    ticker_regex: str | None = None
    label_horizon: int = 20
    # 按值通道:pid → 完整参数 dict。语义 = 前端会话态 Working Copy(磁盘上无对应物,只能整份传)
    params_overrides: dict[str, dict] | None = None
    # 按引用通道:pid → app 目录下的 yaml 文件名(白名单 ^[A-Za-z0-9_\-]+\.yaml$)。
    # 语义 = 磁盘具名文件,后端自读自校验;文件身份落盘进 params_provenance
    params_files: dict[str, str] | None = None
    price_min: float | None = None      # hit 级:end_node 事件日收盘价下限(闭区间)
    price_max: float | None = None      # hit 级:end_node 事件日收盘价上限(闭区间)
    volume_min: float | None = None     # 股票级预筛:扫描区间内日均成交量必须严格大于此值
    note: str | None = None                             # scan 备注(命名实验)
    # 首次穿越方向(分类量):per-hit 注入 + ticker-scoped 随机日基线 + 集合级 stats
    first_passage_enabled: bool = True                  # 开关(False=不算首穿、向后兼容)
    first_passage_k: float = 5.0                        # 几何对称阈值倍数(上行 P(1+kM)、下行 P/(1+kM))

    @field_validator("pattern_ids")
    @classmethod
    def _dedupe(cls, v: list[str]) -> list[str]:
        seen: set = set()
        out: list = []
        for x in v:
            if x not in seen:
                seen.add(x)
                out.append(x)
        return out


class RenameRequest(BaseModel):
    name: str


class ScanManager:
    """每个 scan_id 一个 asyncio.Queue + cancel_event;后台线程跑阻塞 run_scan,
    进度经 call_soon_threadsafe 投递。cancel(scan_id) set cancel_event → run_scan
    检测点抛 ScanCancelled → runner 捕获并发 done {cancelled: true}。"""

    def __init__(self):
        self._scans: dict = {}

    def start(self, loop, scan_id, job, done_meta_fn):
        q: asyncio.Queue = asyncio.Queue()
        cancel_event = threading.Event()
        save_event = threading.Event()
        self._scans[scan_id] = {"queue": q, "done": False, "last": None,
                                "cancel": cancel_event, "save": save_event}

        def on_progress(scanned, total, hit_stocks, errors):
            evt = {"scanned": scanned, "total": total, "hit_stocks": hit_stocks, "errors": errors}
            self._scans[scan_id]["last"] = evt
            loop.call_soon_threadsafe(q.put_nowait, evt)

        def runner():
            try:
                result = job(on_progress, cancel_event, save_event)
                done = {"type": "done", **done_meta_fn(result)}
            except scan_mod.ScanCancelled:
                done = {"type": "done", "cancelled": True, "error": None,
                        "hit_stocks": 0, "errors": 0, "total": 0}
            except Exception as e:           # noqa: BLE001
                done = {"type": "done", "error": f"{type(e).__name__}: {e}",
                        "hit_stocks": 0, "errors": 0, "total": 0}
            self._scans[scan_id]["last"] = done
            self._scans[scan_id]["done"] = True
            loop.call_soon_threadsafe(q.put_nowait, done)

        loop.run_in_executor(None, runner)

    def cancel(self, scan_id, save: bool = False) -> bool:
        """set cancel_event;save=True 时同时 set save_event,run_scan 检测点会优雅退出并落盘。
        scan_id 已知返 True(幂等);scan_id 未知返 False。"""
        entry = self._scans.get(scan_id)
        if entry is None:
            return False
        if save:
            entry["save"].set()
        entry["cancel"].set()
        return True

    async def stream(self, scan_id):
        entry = self._scans.get(scan_id)
        if entry is None:
            yield {"event": "message", "data": '{"type":"error","msg":"unknown scan_id"}'}
            return
        q = entry["queue"]
        # 晚连补发末态
        if entry["done"] and entry["last"] is not None:
            yield {"event": "message", "data": json.dumps(entry["last"], ensure_ascii=False)}
            return
        while True:
            evt = await q.get()
            yield {"event": "message", "data": json.dumps(evt, ensure_ascii=False)}
            if evt.get("type") == "done":
                return


def build_router(*, registry, config_path, get_config, set_config,
                 outputs_root, use_thread_pool=False) -> APIRouter:
    router = APIRouter()
    manager = ScanManager()
    _exec_factory = ((lambda w: ThreadPoolExecutor(max_workers=w)) if use_thread_pool
                     else (lambda w: ProcessPoolExecutor(max_workers=w)))

    _TS_PATTERN = r"^\d{8}T\d{6}$"

    @router.get("/patterns")
    def get_patterns():
        out = []
        for pid in registry.ids():
            mod = registry.get(pid)
            # 与 /scan 同口径:每次重新 build_pattern(load_params()) 反映当前 yaml(SSoT)。
            # mod 缺 load_params → 回退用模块级 PATTERN_DAG(Params.default() 闭合)。
            _load = getattr(mod, "load_params", None)
            spec = mod.build_pattern(_load()) if callable(_load) else mod.PATTERN_DAG
            out.append(serialize_pattern(spec))
        return out

    @router.get("/ohlc")
    def get_ohlc(symbol: str, start: Optional[str] = None, end: Optional[str] = None):
        """一只股票的 K 线。start / end 都不给 → 截到训练段末日的全部 K 线(按代码打开用,见 _all_bars);
        给了就两个都要是 YYYY-MM-DD。代码名不合格 → 400;没有这只股票 → 404。"""
        if start is None and end is None:
            return serialize_ohlc(symbol, _all_bars(get_config(), symbol).reset_index())
        _check_dates(start, end)
        return serialize_ohlc(symbol, slice_window(_bars(get_config(), symbol), start, end))

    @router.get("/symbols")
    def get_symbols():
        """股票列表:训练段副本里有的股票代码(data.list_symbols),按字母序。"""
        return list_symbols(_data_dir(get_config()))

    @router.get("/peaks")
    def get_peaks(symbol: str):
        """参照层 peaks:这只股票截到训练段末日的行情里 bo 检测产出的峰,[{date, price, end}](path2_web/peaks.py)。
        代码名不合格 → 400;没有这只股票、或截完一根不剩 → 404(见 _all_bars)。"""
        return peak_lines(_all_bars(get_config(), symbol))

    @router.get("/mappings")
    def get_mappings():
        """compare 用的 mapping 文件(path2_apps/<app>/mapping.yaml,格式见 path2_web/mapping.py):
        [{app, pattern, features: {特征编号: node_id}, feature_wheres: {特征编号: node.where 名}, notes, problem, problem_bi, session, session_problem,
        session_problem_bi, verdicts, said_samples}],problem 为 null 才能用;session 是会话段(原样带出,两种格式都可能;写坏了为
        null、原因在 session_problem,不影响 problem)。verdicts 是用户说的逐天判断 {反馈编号: {upheld, cleared}}
        (path2_web/annotation/ledger.py 的 status_inputs:两种格式都读成现在的值,和页面上的作答取晚的;会话段写坏了
        为 {};标注读不出时只按账本)。said_samples 是他在对话里对整天下的、现在作数的判断(ledger.said_samples:
        [{id, symbol, date, pattern, judgment, quote, at, covers}],和页面上同一天的样本取晚的,covers 是被它
        盖掉的页面样本编号;标注读不出时不和页面比),页面把它画成样本、标出来自对话。_bi 是悬停说明的两版 {en, zh}
        (path2_web/tip_text.py),原字段为 null 时也为 null。每次请求都重读文件。"""
        out = read_mappings(registry)
        read = None
        if any(m["session"] for m in out):
            try:
                read = annotation_store.read_annotations(get_config())
            except (OSError, ValueError, KeyError):       # 标注读不出、配置里没有标注目录:只按账本
                read = None
        for m in out:
            m["verdicts"] = annotation_ledger.status_inputs(m["session"], read, m["pattern"])[1]
            m["said_samples"] = (annotation_ledger.said_samples(m["session"], read, m["pattern"])
                                 if m["pattern"] is not None else [])
        return out

    @router.get("/config")
    def read_config():
        return get_config()

    @router.put("/config")
    def write_config(cfg: dict):
        set_config(cfg)
        return {"ok": True}

    @router.get("/scans/")
    def scans_list_flat():
        return scan_mod.list_scans_flat(outputs_root)

    @router.get("/scans/{name}")
    def scan_load_flat(name: str):
        _validate_scan_name(name)
        try:
            data = scan_mod.load_scan_flat(name, outputs_root)
        except FileNotFoundError:
            raise HTTPException(404, "scan not found")
        if not scan_mod.within_data_wall(data.get("scan")):
            # 数据墙:没记 data_until(截断之前扫的)或晚于训练段末日的扫描,成绩可能用到 2026 年以后的走势
            raise HTTPException(409, f"这份扫描没有截到训练段末日 {TRAIN_END} 的记录,可能用到了之后的行情,"
                                     f"不能打开;请重新扫描")
        # 用当前 palette 覆盖历史 scan file 里冻结的 event_styles。颜色是纯 UI 关注点,
        # 不属于扫描结果快照的必要部分——允许调 palette 后不用重扫也生效。
        # pattern 在 registry 缺失(被删/改名)时跳过,保留文件里的原值。
        for pid, meta in (data.get("per_pattern") or {}).items():
            mod = registry.get(pid)
            if mod is None:
                continue
            _load = getattr(mod, "load_params", None)
            spec = mod.build_pattern(_load()) if callable(_load) else mod.PATTERN_DAG
            pattern_spec = meta.get("pattern_spec")
            if isinstance(pattern_spec, dict) and "event_styles" in pattern_spec:
                fresh = serialize_pattern(spec)
                pattern_spec["event_styles"] = fresh["event_styles"]
                pattern_spec["debug_enabled_nodes"] = fresh["debug_enabled_nodes"]  # v4 backfill:老 scan 文件补齐 non-optional 字段
        return data

    @router.delete("/scans/{name}")
    def scan_delete_flat(name: str):
        _validate_scan_name(name)
        try:
            scan_mod.delete_scan_flat(name, outputs_root)
        except FileNotFoundError:
            raise HTTPException(404, "scan not found")
        return {"ok": True}

    @router.post("/scans/{name}/rename")
    def scan_rename(name: str, req: RenameRequest):
        new_name = req.name.strip()
        _validate_scan_name(name)
        _validate_scan_name(new_name)
        if new_name == name:
            return {"name": new_name}
        try:
            scan_mod.rename_scan_flat(name, new_name, outputs_root)
        except FileNotFoundError:
            raise HTTPException(404, "scan not found")
        except FileExistsError:
            raise HTTPException(409, f"名称已存在: {new_name}")
        return {"name": new_name}

    @router.get("/diagnose")
    def get_diagnose(pattern_id: str, symbol: str, start: str, end: str,
                     scope: Optional[str] = None,
                     src_node: Optional[str] = None, dst_node: Optional[str] = None,
                     node: Optional[str] = None, event_id: Optional[str] = None,
                     src_event_id: Optional[str] = None, dst_event_id: Optional[str] = None,
                     edge_id: Optional[str] = None,
                     start_bar: Optional[int] = None, end_bar: Optional[int] = None,
                     anchor_kind: Optional[str] = None,
                     params_override: Optional[str] = None):
        # spec 2026-07-14-path2-web-debug-breakpoints §D: time diag 写 DEBUG_BAR_RANGE
        # 供 path2.debug_ctx.debug_break 消费。v2(2026-07-15 event-debug-dual-emit) 契约 #7:
        # handler 结束必 pop env(request 级作用域, 防跨 request 污染 + scan pool 继承挂死)。
        # v3(2026-07-16 node-gated-debug,后更名 anchor_kind) 契约 #7 扩展:双 env 独立
        # (DEBUG_BAR_RANGE + DEBUG_ANCHOR_KIND)· finally 无条件 pop 两 env(即使本次未写
        # DEBUG_ANCHOR_KIND 也 pop 兜底)。
        try:
            mod = registry.get(pattern_id)
            if mod is None:
                raise HTTPException(404, f"unknown pattern: {pattern_id}")
            _check_dates(start, end)
            if params_override:
                # A5:params_override 存在时用它闭合 spec(Working Copy 直诊断,不落 yaml)。
                try:
                    _p = mod.Params.from_dict(json.loads(params_override), strict=False)
                except (ValueError, json.JSONDecodeError) as e:
                    raise HTTPException(400, f"params_override 非法: {e}") from e
            else:
                # 现状路径:诊断每次都重新 build_pattern(load_params())——与 /scan 同口径(yaml SSoT 热加载)。
                # 不能复用 mod.PATTERN_DAG(它是 import 时一次性 build,Params.default() 闭合,与 yaml 漂移)。
                _p = mod.load_params()
            spec = mod.build_pattern(_p)
            win = slice_window(_bars(get_config(), symbol), start, end)   # start 含探测器预热
            if start_bar is not None and end_bar is not None:
                os.environ["DEBUG_BAR_RANGE"] = f"{start_bar},{end_bar}"
            if anchor_kind:                             # ★ v3 · 空串也视同未传
                os.environ["DEBUG_ANCHOR_KIND"] = anchor_kind
            if scope is None:
                # legacy 路径:无 scope 参数 → 前端旧 api.ts::getDiagnose 不用改。
                return diagnose_symbol(spec, win, None, symbol=symbol, pattern_id=pattern_id)
            # A' 按 scope 分派:
            # scope=nodes 只需 diag · scope=time/pair 只需 result(+ gate_failures) · 三 scope 数据依赖完全正交
            # (derive_response 三 branch 逐字核实无 hidden cross-dep)· 只跑该 scope 需要的那 pass 消双 pause。
            query = Query(symbol=symbol, scope=scope, src_node=src_node, dst_node=dst_node,
                         node=node, event_id=event_id,
                         src_event_id=src_event_id, dst_event_id=dst_event_id,
                         edge_id=edge_id, start_bar=start_bar, end_bar=end_bar)
            diag = None
            result = None
            if scope == "nodes":
                diag = _dag_diagnose(spec, win, None)
            elif scope in ("time", "pair"):
                collector = attach_and_collect(spec)
                try:
                    result = _dag_analyze_engine(spec, win, None)
                    result = dataclasses.replace(result, gate_failures=collector.snapshot())
                finally:
                    detach(spec)
            # unknown scope 走 derive_response · 由其抛 ValueError → HTTPException(400)
            try:
                return derive_response(query, diag=diag, spec=spec, result=result)
            except ValueError as e:
                raise HTTPException(400, str(e)) from e
        # ⚠ env is process-wide; concurrent /diagnose calls race — v2 finally-pop 让并发下互相清 env,
        # undefined under concurrency, single-user debug tool.
        finally:
            os.environ.pop("DEBUG_BAR_RANGE", None)
            os.environ.pop("DEBUG_ANCHOR_KIND", None)   # ★ v3 · 无条件 pop 兜底

    @router.get("/preview")
    def get_preview(pattern_id: str, symbol: str, start: str, end: str,
                    label_horizon: int = 20, params_override: Optional[str] = None):
        """单股临时计算 — 复刻 multi-scan worker 的 buffered+label 链路,不落盘,单 pattern。"""
        mod = registry.get(pattern_id)
        if mod is None:
            raise HTTPException(404, f"unknown pattern: {pattern_id}")
        cfg = get_config()
        start, end = _clamp_range(start, end)   # 终点截到训练段末日

        try:
            if params_override:
                # A5:params_override 存在时闭合 analyze/eval_meta 同一份 params
                # (head_buffer 必须按 override 算,否则缓冲不足导致漏检伪装成"参数没起效")。
                try:
                    p = mod.Params.from_dict(json.loads(params_override), strict=False)
                except (ValueError, json.JSONDecodeError) as e:
                    raise HTTPException(400, f"params_override 非法: {e}") from e
            else:
                _load = getattr(mod, "load_params", None)
                p = _load() if callable(_load) else None
            # 跑 app(缓冲窗、读行情、analyze)与反馈状态接口、会话的定格与 version_diff 共用 path2_web/app_run.py 的 run_app
            res, win, scan_meta = run_app(mod, cfg, symbol, start, end, p, label_horizon)
            from path2_web.serialize import serialize_per_pattern_result
            start_ts, end_ts = pd.to_datetime(start), pd.to_datetime(end)
            lo = int(win["date"].searchsorted(start_ts, "left"))
            hi = int(win["date"].searchsorted(end_ts, "right")) - 1
            out = serialize_per_pattern_result(
                res, end_node=scan_meta["end_node"], label_horizon=label_horizon,
                win=win, start_ts=start_ts, end_ts=end_ts,
                sample_window=(lo, hi))
            pattern_spec = serialize_pattern(mod.build_pattern(p if p is not None else mod.load_params()))
        except HTTPException:
            raise
        except BarsUnavailable as e:    # 读不到行情:同 _bars 的 503 / 404 / 400
            raise _bars_http_error(e) from None
        except Exception as e:
            raise HTTPException(500, f"{type(e).__name__}: {e}") from e
        # app_ver:这一版 app 的指纹(path2_web/app_version.py),前端存反馈时记进记录
        return {"analysis": out["analysis"], "summary": out["summary"],
                "pattern_spec": pattern_spec, "scan": {**scan_meta, "app_ver": app_ver(mod)}}

    # ── 参数文件层:app 目录多 yaml(dev 式 File 层) ─────────────────────────
    def _params_dir(mod) -> Path:
        """pattern 的参数目录 = DEFAULT_YAML_PATH 所在目录(即 path2_apps/<app>/)。"""
        yaml_path = getattr(mod, "DEFAULT_YAML_PATH", None) \
            or getattr(getattr(mod, "params", None), "DEFAULT_YAML_PATH", None)
        if yaml_path is None:
            raise HTTPException(500, "pattern 无 DEFAULT_YAML_PATH")
        return Path(yaml_path).parent

    def _checked_param_path(mod, name: str) -> Path:
        """文件名白名单校验(防路径穿越)后拼绝对路径。fullmatch(非 match):Python
        正则 `$` 会放过「结尾换行前」,match() 会让 "a.yaml\n" 这类名字漏网——写路径
        (Task 2)会因此在磁盘建出带换行的文件,且与前端 Save As 校验(JS `$` 无 m
        flag、不放过尾换行)语义分叉,违反三处共用白名单的约定。"""
        if not _PARAM_FILE_RE.fullmatch(name):
            raise HTTPException(400, f"非法参数文件名: {name}")
        return _params_dir(mod) / name

    @router.get("/params/files")
    def get_params_files(pattern_id: str):
        """列 app 目录下 *.yaml 文件名。params.yaml 恒第一,其余字典序。用与
        /params/file 相同的白名单正则过滤:glob 比白名单宽,不过滤会列出
        /params/file 打不开(400)的文件(如含空格/非 ASCII 字符的文件名)。"""
        mod = registry.get(pattern_id)
        if mod is None:
            raise HTTPException(404, f"unknown pattern: {pattern_id}")
        names = sorted(p.name for p in _params_dir(mod).glob("*.yaml")
                       if _PARAM_FILE_RE.fullmatch(p.name))
        if "params.yaml" in names:
            names.remove("params.yaml")
            names.insert(0, "params.yaml")
        return {"files": names}

    @router.get("/params/file")
    def get_params_file(pattern_id: str, name: str):
        """读单个参数文件为原始 dict(safe_load,不经 Params 校验——编辑区允许装载
        任意 yaml,严格校验发生在 Apply(前端)与 /params/save、/scan(后端)。手写坏
        的 yaml 语法是这个端点的预期输入,解析失败包成 400(而非裸 500)。

        键序按 `Params.key_order()` 归一(值与键集合原样不动,见 _order_like_schema):
        编辑区的三个内容源里只有本端点带着文件的手写键序,不归一就会和另两源(恒为
        dataclass 声明序)diff 出「移动」型假差异。"""
        mod = registry.get(pattern_id)
        if mod is None:
            raise HTTPException(404, f"unknown pattern: {pattern_id}")
        p = _checked_param_path(mod, name)
        if not p.exists():
            raise HTTPException(404, f"参数文件不存在: {name}")
        import yaml as _yaml
        try:
            data = _yaml.safe_load(p.read_text())
        except _yaml.YAMLError as e:
            raise HTTPException(400, f"{name} 解析失败: {e}") from e
        if not isinstance(data, dict):
            raise HTTPException(400, f"{name} 根必须是映射")
        return {"params": _order_like_schema(data, getattr(mod, "Params", None))}

    @router.get("/params_diff")
    def get_params_diff(pattern_id: str, scan_ts: str):
        """snapshot(scan file 内嵌 per_pattern[pid].params_snapshot)vs 该次扫描实际
        所用参数文件当前内容的字段级 diff(锚由 params_provenance 决定:"file:X" → X,
        否则 params.yaml)。前端 hash mismatch dot 数据源。老 scan(无 snapshot)→
        has_snapshot=False,不 crash。"""
        mod = registry.get(pattern_id)
        if mod is None:
            raise HTTPException(404, f"unknown pattern: {pattern_id}")
        try:
            data = scan_mod.load_scan_flat(scan_ts, outputs_root)
        except FileNotFoundError:
            raise HTTPException(404, "scan not found")
        entry = (data.get("per_pattern") or {}).get(pattern_id, {})
        snap = entry.get("params_snapshot")
        # provenance 是这次扫描用了哪份参数的唯一记录;"yaml" ≡ "file:params.yaml"(白名单
        # 不含冒号,前缀可靠反解)。缺字段的老 scan 一律回 params.yaml。
        prov = entry.get("params_provenance")
        anchor_file = (prov[len("file:"):]
                       if isinstance(prov, str) and prov.startswith("file:")
                       else "params.yaml")
        if snap is None:
            return {"has_snapshot": False, "match": False, "diffs": [],
                    "anchor_file": anchor_file}
        if anchor_file == "params.yaml":
            _load = getattr(mod, "load_params", None)
            current = _load().to_dict() if callable(_load) else {}
        else:
            import yaml as _yaml
            path = _checked_param_path(mod, anchor_file)
            if not path.exists():
                # 锚缺失是 diff 合法状态(snapshot 在、锚没了),复用 has_snapshot:false 的 200 先例,
                # 诚实标记 anchor_missing 让前端显灰"?"dot,而非抛 400 被静默吞或退化到 params.yaml。
                return {"has_snapshot": True, "anchor_missing": True, "match": False,
                        "diffs": [], "anchor_file": anchor_file}
            try:
                current = mod.Params.from_yaml(path).to_dict() if hasattr(mod, "Params") else {}
            except (ValueError, _yaml.YAMLError) as e:
                raise HTTPException(400, f"锚参数文件 {anchor_file} 读取失败: {e}") from e
        diffs = []
        for section in sorted(set(snap) | set(current)):
            s_sect, c_sect = snap.get(section) or {}, current.get(section) or {}
            for key in sorted(set(s_sect) | set(c_sect)):
                sv, cv = s_sect.get(key), c_sect.get(key)
                if sv != cv:
                    diffs.append({"path": f"{section}.{key}", "snapshot": sv, "current": cv})
        return {"has_snapshot": True, "match": not diffs, "diffs": diffs,
                "anchor_file": anchor_file}

    @router.post("/params/save")
    def post_params_save(req: ParamsSaveRequest):
        """参数存盘(dev 式 Save/Save As 共用):strict 校验后写 app 目录下 <name>。
        目标已存在 → ruamel round-trip 只改值保注释(safe_dump 整文件覆盖会杀光
        注释——params.yaml 的注释是字段语义 SSoT,禁用);新文件 → safe_dump。
        name=params.yaml 即原「晋升基线」语义(该端点吸收已删除的 /params/apply)。"""
        mod = registry.get(req.pattern_id)
        if mod is None:
            raise HTTPException(404, f"unknown pattern: {req.pattern_id}")
        try:
            validated = mod.Params.from_dict(req.params, strict=True)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        p = _checked_param_path(mod, req.name)
        existing_text = p.read_text() if p.exists() else ""   # 只在 exists() 为真时读,避免"文件不存在"分支读坏
        if existing_text.strip():
            from ruamel.yaml import YAML
            from ruamel.yaml.comments import CommentedMap
            from ruamel.yaml.error import YAMLError
            ry = YAML()   # round-trip 模式(默认):保注释/保键序
            ry.preserve_quotes = True
            try:
                doc = ry.load(existing_text)
            except YAMLError as e:
                # 与 GET /params/file 的坏 yaml→400 惯例对称。Save As 之后用户可能手改坏
                # 实验文件再点 Save,是可预期输入;此处无数据丢失风险(load 发生在
                # open(p,"w") 截断之前)。
                raise HTTPException(400, f"{req.name} 解析失败: {e}") from e
            if not isinstance(doc, dict):
                # F-D:与 GET /params/file 的根非映射守卫对称。doc 可能是 CommentedSeq(顶层是
                # list)、标量或 None(ry.load("null")/全 null 文档)——不挡的话下面 `doc[section] = ...`
                # 对 list/None/标量取下标会抛 TypeError,逃出 handler 变成裸 500。
                raise HTTPException(400, f"{req.name} 根必须是映射")
            for section, fields in validated.to_dict().items():
                if not isinstance(fields, dict) or not fields:
                    continue                      # edges 空 section 不写入
                if section not in doc or doc[section] is None:
                    doc[section] = CommentedMap()
                for k, v in fields.items():
                    doc[section][k] = v
            with open(p, "w") as f:
                ry.dump(doc, f)
        else:
            import yaml as _yaml
            out = {s: f for s, f in validated.to_dict().items()
                   if isinstance(f, dict) and f}   # 空 section(edges)同样不写
            with open(p, "w") as f:
                _yaml.safe_dump(out, f, allow_unicode=True, sort_keys=False)
        return {"ok": True, "path": str(p)}

    @router.delete("/params/file")
    def param_file_delete(pattern_id: str, name: str):
        """删 app 目录下的具名参数文件。与 GET /params/file 同 query(对称)。
        params.yaml 是 CLI/新扫描缺省源,显式硬拒(白名单放行它,不能靠白名单挡)。
        硬 unlink;不存在 → 404(幂等,与 delete_scan_flat 一致);异常对齐 scan 删除
        (只 catch FileNotFoundError→404,其余走 FastAPI 默认 500,不为权限错加分支)。"""
        mod = registry.get(pattern_id)
        if mod is None:
            raise HTTPException(404, f"unknown pattern: {pattern_id}")
        if name == "params.yaml":
            raise HTTPException(400, "params.yaml 不可删除(基线)")
        p = _checked_param_path(mod, name)
        try:
            p.unlink()
        except FileNotFoundError:
            raise HTTPException(404, f"参数文件不存在: {name}")
        return {"ok": True}

    @router.post("/params/wc-mirror")
    def post_wc_mirror(req: WcMirrorRequest):
        """WC 镜像落盘:前端"修改 WC"操作(fork/ensure/update/setEnabled/restore)触发,
        把当前 WC(currentDict+enabled)写到 outputs/path2_web/wc.json(单一覆盖,不入 git)。
        localStorage 行为不变,本端点只是额外镜像,供终端诊断探索态读 WC。
        不走 strict 校验(WC 是任意探索 dict,容忍改坏);scan_ts 校验格式防脏数据。"""
        if not re.match(_TS_PATTERN, req.scan_ts):
            raise HTTPException(400, f"scan_ts 格式非法: {req.scan_ts}")
        out_dir = Path(outputs_root)
        out_dir.mkdir(parents=True, exist_ok=True)
        p = out_dir / "wc.json"
        payload = {"pid": req.pid, "scan_ts": req.scan_ts,
                   "win_start": req.win_start, "win_end": req.win_end,
                   "start_date": req.start_date, "end_date": req.end_date,
                   "wc": req.wc, "enabled": req.enabled,
                   "written_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        p.write_text(json.dumps(payload, ensure_ascii=False))
        return {"ok": True, "path": str(p)}

    @router.post("/params/wc-clear")
    def post_wc_clear(req: WcClearRequest):
        """WC 镜像清理:discardWorkingCopy 触发,删 wc.json(不存在不报错)。"""
        p = Path(outputs_root) / "wc.json"
        if p.exists():
            p.unlink()
        return {"ok": True}

    @router.post("/scan")
    async def post_scan(req: ScanRequest):           # async:在 event loop 线程跑,get_running_loop 可用
        # 校验所有 pattern_id 在 registry
        for pid in req.pattern_ids:
            if registry.get(pid) is None:
                raise HTTPException(404, f"unknown pattern: {pid}")
        start_date, end_date = _clamp_range(req.start_date, req.end_date)   # 终点截到训练段末日
        data_dir = str(_data_dir(get_config()))
        scan_ts = time.strftime("%Y%m%dT%H%M%S")
        import yaml as _yaml

        specs: dict = {}
        module_paths: dict = {}
        end_nodes: dict = {}
        head_bufs: list = []
        pattern_params_dicts: dict = {}
        provenance: dict = {}
        for pid in req.pattern_ids:
            mod = registry.get(pid)
            ov = (req.params_overrides or {}).get(pid)
            fname = (req.params_files or {}).get(pid)
            if ov is not None and fname is not None:
                # 显式拒绝 > 悄悄挑一个:两个字段是两种来源,不是叠加
                raise HTTPException(
                    400, f"{pid}: params_files 与 params_overrides 互斥,只能指定一个参数源")
            if ov is not None and hasattr(mod, "Params"):
                try:
                    p = mod.Params.from_dict(ov, strict=True)   # 扫描入口严格校验
                except ValueError as e:
                    raise HTTPException(400, f"params_overrides[{pid}]: {e}") from e
                provenance[pid] = "working_copy"
            elif fname is not None and fname != "params.yaml" and hasattr(mod, "Params"):
                # 归一化在后端:fname == "params.yaml" 落到 else 分支,与「不传」逐字等价
                try:
                    path = _checked_param_path(mod, fname)      # 白名单校验,防路径穿越
                except HTTPException as e:
                    raise HTTPException(400, f"params_files[{pid}]: {e.detail}") from e
                if not path.exists():
                    raise HTTPException(400, f"params_files[{pid}]: 参数文件不存在: {fname}")
                try:
                    p = mod.Params.from_yaml(path)              # 与 load_params 同一校验路径
                except (ValueError, _yaml.YAMLError) as e:
                    raise HTTPException(400, f"params_files[{pid}]={fname}: {e}") from e
                provenance[pid] = f"file:{fname}"
            else:
                _load = getattr(mod, "load_params", None)
                p = _load() if callable(_load) else None
                provenance[pid] = "yaml"
            spec_json = serialize_pattern(mod.build_pattern(p) if p is not None
                                          else mod.build_pattern(mod.load_params()))
            specs[pid] = spec_json
            module_paths[pid] = registry.module_path(pid)
            meta = require_eval_meta(mod, params=p)
            end_nodes[pid] = meta["end_node"]
            head_bufs.append(meta["head_buffer_trading_days"])
            pattern_params_dicts[pid] = p.to_dict() if (p is not None and hasattr(p, "to_dict")) else None
        head_buffer = max(head_bufs)
        loop = asyncio.get_running_loop()

        def job(on_progress, cancel_event, save_event):
            return scan_mod.run_scan_multi(
                data_dir=data_dir,
                pattern_specs_json=specs,
                module_paths=module_paths,
                pattern_ids=req.pattern_ids,
                end_nodes=end_nodes,
                head_buffer_trading_days=head_buffer,
                label_horizon=req.label_horizon,
                start_date=start_date, end_date=end_date,
                workers=req.workers, ticker_regex=req.ticker_regex,
                scan_ts=scan_ts, outputs_root=outputs_root,
                on_progress=on_progress, executor_factory=_exec_factory,
                cancel_event=cancel_event, save_event=save_event,
                pattern_params_dicts=pattern_params_dicts, params_provenance=provenance, note=req.note,
                name=name,
                price_min=req.price_min, price_max=req.price_max,
                volume_min=req.volume_min,
                first_passage_enabled=req.first_passage_enabled,
                first_passage_k=req.first_passage_k,
                cap_at_train_end=True,          # 数据墙:网页扫描只读到训练段末日,落盘 data_until
            )

        def done_meta(result):
            s = result["scan"]
            return {"pattern_ids": req.pattern_ids, "scan_ts": scan_ts,
                    "name": name,
                    "hit_stocks": s["hit_stocks"], "errors": s["errors"], "total": s["scanned"],
                    "partial": bool(s.get("partial", False))}

        name = (req.note or "").strip() or scan_ts
        _validate_scan_name(name)
        if (Path(outputs_root) / "scans" / f"{name}.json").exists():
            raise HTTPException(409, f"扫描名称已存在: {name}，请改名后重试")
        manager.start(loop, scan_ts, job, done_meta)
        return {"scan_id": scan_ts}

    @router.get("/scan/{scan_id}/stream")
    async def scan_stream(scan_id: str, request: Request):
        return EventSourceResponse(manager.stream(scan_id))

    @router.post("/scan/{scan_id}/cancel")
    def scan_cancel(scan_id: str, save: bool = False):
        if not manager.cancel(scan_id, save=save):
            raise HTTPException(404, "scan not running or unknown")
        return {"ok": True}

    # ---- 标注:读重放出的当前状态、追加一批操作(path2_web/annotation/store.py 模块说明) ----
    # 只读写标注目录和训练段副本的指纹清单,不读行情。

    def _annotation_failure(e: Exception) -> HTTPException:
        """标注读写的异常 → HTTP:没通过校验 400(detail {reasons: [{code, message, …}]}),
        标注目录不存在 503,其余(批次文件读不懂、机器名不合格、写文件失败)500。"""
        if isinstance(e, annotation_store.BatchRejected):
            return HTTPException(400, {"reasons": e.reasons})
        if isinstance(e, annotation_store.AnnotationDirMissing):
            return HTTPException(503, str(e))
        return HTTPException(500, str(e))

    def _annotation_read(cfg: dict) -> dict:
        """读结果再带上成员框推断的默认值 membership: {gap, near},以及 match 的容差 match: {pos, neg}。
        界面本地推断成员框、找「画了没收」、判 match 时读它们,和后端的设定(path2_web/annotation/membership.py、
        path2_web/annotation/match.py)是同一处。有会话代写过的定义时另带 drafted_lines:
        {pattern: {pattern 名: [每一行]}, feature: {特征编号: [每一行]}},每一行是 null(他写的)或
        {question: 起草题题号或 null}(会话起草、他点了「好」的;path2_web/annotation/authorship.py),页面上的定义据此
        标出每一行的出处;没有就不出这个键。"""
        read = annotation_store.read_annotations(cfg)
        out = {**read,
               "membership": {"gap": annotation_membership.GAP, "near": annotation_membership.NEAR},
               "match": {"pos": annotation_match.POS_TOL, "neg": annotation_match.NEG_TOL,
                         "sub": annotation_match.SUB_TOL}}
        authors = annotation_authorship.line_authors(read["state"])
        if authors:
            lines: dict = {"pattern": {}, "feature": {}}
            for (kind, oid), tags in authors.items():
                lines[kind][oid] = tags
            out["drafted_lines"] = lines
        return out

    @router.get("/annotations")
    def annotations_read():
        """当前标注:{state, conflicts, unsynced, violations, fingerprint, merges, name_history, revs, next_seq,
        ignored_files, membership, match, drafted_lines?}(drafted_lines 见 _annotation_read)。"""
        try:
            return _annotation_read(get_config())
        except (OSError, ValueError) as e:
            raise _annotation_failure(e) from None

    # check: verdict
    @router.post("/annotations/batch")
    def annotations_append(batch: dict):
        """追加一批操作:body {ops: [{kind, id, base, value}]}。校验不过一条也不写;
        通过就写一个新批次文件,返回 {file, …同 GET /annotations}。"""
        cfg = get_config()
        try:
            if set(batch) != {"ops"}:
                why = bi("body should be {ops: [{kind, id, base, value}]}", "body 应为 {ops: [{kind, id, base, value}]}")
                raise annotation_store.BatchRejected([{"code": "bad_op", "message": why["zh"], "message_bi": why}])
            name = annotation_store.append_batch(cfg, batch["ops"])
            return {"file": name, **_annotation_read(cfg)}
        except (OSError, ValueError) as e:
            raise _annotation_failure(e) from None

    @router.get("/questions")
    def questions_read():
        """annotation-round 摆在轮次目录里的全部题(path2_web/annotation/questions.py,只读投影;题只经会话侧脚本写):
        {questions: [题…], chat_answers: [对话里答过的…], outdated: [引的标注后来改过的…], ended: [撤下的…], problems: [读不出的
        文件「位置：原因」…], problems_bi: [同一条的悬停两版…]}。questions 按 pattern、rank、摆题时刻、题号排,这里不筛;
        答没答由页面判:标注里的作答(同
        questions.answers),加上 chat_answers。chat_answers 是会话在对话里替他记下作答的题(写在账本里、不在标注里):
        [{pattern, question, value, at?, option?, scope?, other?, note?}](后几样是他答的什么,questions.said_in_chat,
        页面上翻看答过的题用),照 ledger.question_answers 只看账本那一边(answer <题号>;逐天题另认他在对话里对那一天
        说的 days <反馈编号> <日期>);账本从写了这个 pattern 的 app 的 mapping 会话段读(两种格式都行),读不了的只按标注。
        outdated 是引的标注(反馈、样本)他后来改过、删过的题:[{pattern, question, gone, items: 题引的几条}],一条是
        {role, symbol, start, end, outdated, ref?, was?, now?}(was / now 是 {start, end, judgment?, lines},删掉的 now 为
        null),分了条的题先后同题里的 items;gone 为真的要他判的全过时了,页面没答就不摆(path2_web/annotation/
        question_refs.py 的 look;答过的题也在内);标注读不出时为空。
        ended 是撤下的题(有结束记录的,不在 questions 里):[{pattern, question, by?}],by 是接替它、现在还摆着的题号(接替的也换过,顺到最后一道);页面拿它告诉他正写着的那道
        换成了哪道。
        problems_bi 里原因是逐字段的形状原话,两版原样(同保存被拒里的形状校验原话,path2_web/tip_text.py),只有分隔
        换成各自那种语言的;外面那层说明由页面加。轮次目录取配置的 rounds_dir,不存在就是一道也没有。"""
        r = annotation_questions.read(rounds_dir(get_config()))
        chat = []
        if r.questions:
            sessions = {m["pattern"]: m["session"] for m in read_mappings(registry)
                        if m["pattern"] is not None and m["session"]}
            for pattern, session in sessions.items():
                mine = [q for q in r.questions if q["pattern"] == pattern]
                by_id = {q["id"]: q for q in mine}
                said = annotation_ledger.question_answers(session, None, pattern, mine)
                chat += [{"pattern": pat, "question": qid,
                          **annotation_questions.said_in_chat(by_id[qid], said[(pat, qid)])} for pat, qid in sorted(said)]
        try:
            history = annotation_store.record_history(get_config())
        except (OSError, ValueError):            # 标注读不出由 GET /annotations 报
            history = {"records": {}, "cuts": {}, "renames": []}
        looks = [(q, annotation_question_refs.look(q, history)) for q in r.questions]
        outdated = [{"pattern": q["pattern"], "question": q["id"], **seen} for q, seen in looks
                    if any(x["outdated"] for x in seen["items"])]
        ended = [{"pattern": q["pattern"], "question": q["id"], **({"by": by} if (by := annotation_questions.successor(r, q["id"])) else {})}
                 for q, _e in r.ended]
        return {"questions": r.questions, "chat_answers": chat, "outdated": outdated, "ended": ended, "problems": r.problems,
                "problems_bi": [bi(f"{where}: {why}", f"{where}：{why}") for where, why in r.unreadable]}

    @router.get("/remarks")
    def remarks_read():
        """annotation-round 贴在页面上的说明(「读成 X」、其余说明与挪出去的旁注,path2_web/annotation/remarks.py,只读
        投影;只经会话侧脚本写):{remarks: [还贴着的说明…], problems: [读不出的文件「位置：原因」…], problems_bi:
        [同一条的悬停两版…]}。已撤回的、已过了那一轮的挪出去的旁注不在里面;他点没点「不对」由页面照标注里的回答记录判
        (value wrong、question 是说明编号;挪出去的旁注没有「不对」)。problems_bi 的
        写法同 /questions。轮次目录取配置的 rounds_dir,不存在就是一条也没有。"""
        r = annotation_remarks.read(rounds_dir(get_config()))
        return {"remarks": r.remarks, "problems": r.problems,
                "problems_bi": [bi(f"{where}: {why}", f"{where}：{why}") for where, why in r.unreadable]}

    @router.get("/progress")
    def progress_read():
        """每个 pattern 的一轮现在第几步(path2_web/annotation/round_step.py,只读投影;只经会话侧命令记):
        {patterns: {<pattern>: {step, round, last, problems, problems_bi}}}。step 1~4(1 看图、2 出题中、
        3 答题、4 改版中;步名与该谁由页面照 step 显示);round 是开着的那一轮(round 文件名去掉 .json),
        记了开轮还没定格、第 1 步为 null;last 是那一轮最后记的记号(asked / answered / revised),没记过为 null;
        problems 是读不出的记录、不止一轮开着,problems_bi 是同一条的悬停两版(文字在 round_step 一处)。只列轮次目录里有目录的
        pattern,不在里面的是第 1 步。轮次目录取配置的 rounds_dir,不存在就一个也没有。
        每个 pattern 另有第几轮与改了几处(round_step.numbers,认法见它的模块说明「第几轮」):ordinal
        是第几轮(从 1 数,旧流程走完的轮也算;有开着的轮是它排第几,没有是 round 文件个数 + 1);numbers_round
        是一轮的数按它算的那一轮(有开着的轮就是它,没有是最后一个 round 文件,一个都没有为 null),numbers_ordinal 是它
        第几轮;changed 是那一轮交还时存下的改了几处(交还那几句里说的那个数,会话侧存、这里只读;还没交还、旧流程的轮、
        没存的为 null)。改了几处的记录读不出时同样进 problems。

        顶层的 page_changed 是前端源文件最新的修改时刻(_page_changed)。"""
        cfg = get_config()
        rd = rounds_dir(cfg)
        out = {}
        for name, st in annotation_round_step.statuses(rd).items():
            n = annotation_round_step.numbers(rd, name)
            out[name] = {"step": st.step, "round": st.round, "last": st.last,
                         "ordinal": n.ordinal, "numbers_round": n.round, "numbers_ordinal": n.round_ordinal,
                         "changed": n.changed,
                         "problems": st.problems + n.problems, "problems_bi": st.problems_bi + n.problems_bi}
        return {"patterns": out, "page_changed": _page_changed()}

    @router.get("/repairs")
    def repairs_read():
        """维修看板(页面 board.html)与标注页头「等你」几件:{groups: [{group, name, rows}], problems}。groups 是按轮到谁动分的四组,
        每件恰好在一组(path2_web/annotation/fix_window.py 的 place),形状见 fix_jump.page;problems 是读不出的毛病记录「文件名：原因」,
        它们不在任何一组里。只读。"""
        b = _repairs(get_config())
        return {"groups": annotation_fix_jump.page(b), "problems": [f"{where}：{why}" for where, why in b.unreadable]}

    @router.post("/repairs/jump")
    def repairs_jump(req: RepairJumpRequest, request: Request):
        """去一段对话所在的终端窗口(path2_web/annotation/fix_jump.py):{to: 去处},没去成的写着怎么办。后端只投影、不动手,这是唯一的例外:
        看图、回话只能在那个窗口里做,页面替他把它调到最前。只理标注页面自己发来的(CORS 对别的网站也开着),别处来的 → 403;不是看板现在
        哪一行的去处 → 404。"""
        if request.headers.get("origin") not in page_origins(get_config()):
            raise HTTPException(403, "只理标注页面自己发来的")
        if not (seat := annotation_fix_jump.jump(_repairs(get_config()), req.session)):
            raise HTTPException(404, "看板上没有哪一件在这个对话里")
        return {"to": seat}

    # ---- 反馈状态、自上次以来的变化(spec 6.13「状态判法」、6.14 第 2 条)----
    # 两个都是只读路由:状态接口跑 app(行情只经 app_run.load_bars,截到训练段末日),变化接口不读行情。

    def _mappings_of(pattern: str) -> tuple[list[dict], Optional[dict]]:
        """写了这个 pattern 的 mapping(path2_web/mapping.py 的 read_mappings,每次重读文件)。
        返回 (这些 mapping, 原因);恰好一个时原因为 None,否则是原因的两版 bi(原来那一句英文是它的 en)。"""
        ms = [m for m in read_mappings(registry) if m["pattern"] == pattern]
        if not ms:
            return ms, bi(f"no app is mapped to pattern {pattern}", f"没有哪个 app 的 mapping 写了 pattern {pattern}")
        if len(ms) > 1:
            apps = ", ".join(m["app"] for m in ms)
            return ms, bi(f"pattern {pattern} is mapped by several apps: {apps}",
                          f"好几个 app 的 mapping 都写了 pattern {pattern}：{apps}")
        return ms, None

    # 反馈状态接口的买点缓存:{app: ((app_ver, 基准 node), {股票: AppBuys})},即按 (app, app_ver, 基准 node, 股票)
    # 存:基准 node 写在 mapping.yaml 里,不进 app_ver,会话改了它也要重取。app 换了版本(改了 .py 或默认参数文件)
    # 或换了基准 node 就整个丢掉旧的条目,不让旧版本越攒越多。
    buys_cache: dict[str, tuple[tuple, dict]] = {}

    def _buys_of(app: str, ver: str, reference: str, mod, cfg: dict, symbol: str, params):
        """这只股票在当前 app 下的买点(AppBuys,带 mapping 声明的基准 node 的 event,连同各 node 的事件,切法记录的
        每版核对要用),有缓存用缓存。区间与 compare 的图一致:全历史(1900-01-01)到训练段末日,label_horizon 20
        (前端 stores/appLink.ts 调单股预览就是这么调的;app_buys 不按区间筛 hit,区间不同买点就可能不同)。
        读不到行情抛 BarsUnavailable。"""
        entry = buys_cache.get(app)
        if entry is None or entry[0] != (ver, reference):
            entry = ((ver, reference), {})
            buys_cache[app] = entry
        by_symbol = entry[1]
        if symbol not in by_symbol:
            res, win, meta = run_app(mod, cfg, symbol, "1900-01-01", TRAIN_END, params, 20)
            by_symbol[symbol] = app_buys(res, win, meta["end_node"], reference=reference, nodes=True)
        return by_symbol[symbol]

    @router.get("/feedback/status")
    def get_feedback_status(pattern: str):
        """这个 pattern 的全部反馈(source 为 picked 的,和题带出的作答里答「不是」的 asked;盲看标记、答「是」的
        作答不在内)在当前 app 下的状态。

        当前 app = 写了这个 pattern、没有问题的那个 mapping 的 app;找不到(没有、几个 app 都写了、mapping 有问题,
        含没写基准 node reference、或它指向不存在的 node)→ {app: null, app_ver: null, items: [], reason: 原因}。
        整族反馈按 mapping 声明的基准 node 判(交给 app_buys 取基准 event),用户的逐天判断取 mapping 会话段里他说的
        逐天(path2_web/annotation/ledger.py 的 status_inputs:两种格式都读成现在的值,和页面上的作答、他在页面上
        对某一天点的取晚的;skill 判的不算进它,另由 ledger.skill_days 取、只在日子里单列;会话段写坏了当没有),用户自己的正样本日取同一份现读的标注里这个 pattern 在这只股票上的正样本
        (judgment 为 pos)的样本日(只取当天;样本删掉或挪走,下次请求就不再算),并上他在对话里对整天下的正判断、
        拿掉被对话里更晚的判断盖掉的(ledger.merge_samples,同一天取晚的),认同一次形状时并上同一份标注里
        这只股票上这个 pattern 的切法记录(match.pattern_cuts),判法见 match.feedback_check。
        返回 {app, app_ver, items: [{id, status, tag, red, reason, reason_bi, days}], cuts: [{id, symbol, check, reason}],
        reason: null, reason_bi: null}(找不到 app 时顶层 reason_bi 是 reason 的悬停说明两版 {en, zh},
        path2_web/tip_text.py;reason 是原来那一句英文):
        - status:页面上显示的状态 'matched' / 'unjudged' / 'unmatched'(path2_web/annotation/match.py 的
          feedback_check 经 shown_status:基准 node 对不上的 lost 并进 unmatched);这只股票读不到行情(没有这只股票、
          代码名不合格)时为 null,原因写在这一条的 reason 里(两版在 reason_bi,别的时候为 null),其余条照常;
        - tag:页面上要挂的原因标签(match.shown_tag):mapping 会话段原因标签里这条的标签,只在 app 还在买、或
          基准 node 对不上而会话挂了标签(认法变了、毛病还在)时给,其余为 null(会话段写坏了也当没有);
        - red:画不画朱红(match.is_red,只在这里判一次,前端照着画、照着排);
        - days:feedback_check 按天拆开的买点日 {in_range, upheld, unjudged, cleared, pos_sample, skill_upheld,
          skill_cleared}(悬停照它写来由;pos_sample 是同一次形状上范围外在买、用户还没评、又正好是他正样本日的日子,
          当他已判「不算」,键名见 match.POS_SAMPLE;skill_upheld / skill_cleared 是 skill 判过还带 / 不带毛病、他还没
          亲口评过的日子,从 unjudged 里拆出来单列,不改状态,取自账本 by_session.days(ledger.skill_days),键名见
          match.SKILL_UPHELD);读不到行情时为 null;
        - items 已按侧栏的顺序排好:朱红在前,其次是 unjudged 的和不买了却还挂着原因标签的,其余在后;
          同档按股票、start、end、编号;
        - cuts:这个 pattern 的每份切法记录(不论挂没挂反馈)在当前 app 下的每版核对事实,按股票、再按重放结果里的
          先后(node、用户那段、编号)。check 是 path2_web/annotation/cut_check.py 的 check_cut 的结果(只报事实,
          不判算不算对上);这只股票读不到行情时 check 为 null、原因写在 reason 里。
        行情目录不存在 → 503(同单股预览);app 自身出错(声明漂移等)→ 500;标注目录不存在 → 503。"""
        cfg = get_config()
        ms, top = _mappings_of(pattern)
        reason = top and top["en"]
        if top is None and ms[0]["problem"] is not None:
            m0 = ms[0]
            inner = m0.get("problem_bi") or bi(m0["problem"], m0["problem"])
            head = bi(f"mapping of app {m0['app']} has a problem: ", f"app {m0['app']} 的 mapping 用不了：")
            reason = head["en"] + m0["problem"]        # 原字段用 problem 原字段拼,_bi 用 problem_bi 拼
            top = bi(head["en"] + inner["en"], head["zh"] + inner["zh"])
        if top is not None:
            return {"app": None, "app_ver": None, "items": [], "cuts": [], "reason": reason, "reason_bi": top}
        m = ms[0]
        app, mod = m["app"], registry.get(m["app"])
        try:
            read = annotation_store.read_annotations(cfg)
        except (OSError, ValueError) as e:
            raise _annotation_failure(e) from None
        state = read["state"]
        tags, verdicts = annotation_ledger.status_inputs(m["session"], read, pattern)
        skill = annotation_ledger.skill_days(m["session"])
        fbs = [(c["symbol"], fb) for c in state["charts"] for fb in c.get("feedback", [])
               if fb["pattern"] == pattern and annotation_store.own_feedback(fb)]
        page_samples = {s["id"]: {**s, "symbol": c["symbol"]} for c in state["charts"] for s in c["samples"]
                        if s["pattern"] == pattern}
        pos_days: dict = {}                     # 每只股票上这个 pattern 的正样本日(页面上的并上对话里的)
        for s in annotation_ledger.merge_samples(page_samples, m["session"], read, pattern).values():
            if s["judgment"] == "pos":
                pos_days.setdefault(s["symbol"], set()).add(s["date"])
        cuts = annotation_match.pattern_cuts(state, pattern)   # 每只股票上这个 pattern 的切法记录
        ver = app_ver(mod)
        _load = getattr(mod, "load_params", None)
        params = _load() if callable(_load) and (fbs or cuts) else None
        rows, cut_rows = [], []
        try:
            for symbol, fb in fbs:
                try:
                    buys = _buys_of(app, ver, m["reference"], mod, cfg, symbol, params)
                except NoDataDir:
                    raise                     # 行情目录整个不在:整体 503,同单股预览
                except BarsUnavailable as e:  # 只是这只股票读不到(没有 / 代码名不合格):记在这一条上
                    status, days, why = None, None, f"{symbol}: {e}"
                    why_bi = (bi(f"{symbol}: {e.tip['en']}", f"{symbol}：{e.tip['zh']}") if e.tip is not None
                              else bi(why, why))     # 没有 tip 的原话是数据,两版相同
                else:
                    status, days = annotation_match.feedback_check(fb, buys, verdicts.get(fb["id"]),
                                                                   pos_days=pos_days.get(symbol),
                                                                   cuts=cuts.get(symbol),
                                                                   skill=skill.get(fb["id"], {}))
                    why = why_bi = None
                red = annotation_match.is_red(status, tags.get(fb["id"]))
                shown = annotation_match.shown_status(status)
                tag = annotation_match.shown_tag(status, tags.get(fb["id"]))
                rank = 0 if red else 1 if shown == "unjudged" or (shown == "unmatched" and tag) else 2
                rows.append(((rank, symbol, fb["start"], fb["end"], fb["id"]),
                             {"id": fb["id"], "status": shown, "tag": tag, "red": red, "reason": why,
                              "reason_bi": why_bi, "days": days}))
            for symbol in sorted(cuts):
                try:
                    buys = _buys_of(app, ver, m["reference"], mod, cfg, symbol, params)
                except NoDataDir:
                    raise
                except BarsUnavailable as e:
                    cut_rows += [{"id": c["id"], "symbol": symbol, "check": None, "reason": f"{symbol}: {e}"}
                                 for c in cuts[symbol]]
                else:
                    cut_rows += [{"id": c["id"], "symbol": symbol, "check": check_cut(c, buys), "reason": None}
                                 for c in cuts[symbol]]
        except NoDataDir as e:
            raise _bars_http_error(e) from None
        except Exception as e:
            raise HTTPException(500, f"{type(e).__name__}: {e}") from e
        return {"app": app, "app_ver": ver, "items": [r for _, r in sorted(rows, key=lambda r: r[0])],
                "cuts": cut_rows, "reason": None, "reason_bi": None}

    @router.get("/annotations/changes")
    def annotations_changes(pattern: str):
        """这个 pattern 的标注自会话上次定格以来改了什么(path2_web/annotation/changes.py 的 pattern_changes)。

        定格取写了这个 pattern 的那个 mapping 的会话段 snapshot.seen(mapping 有别的问题不影响:定格与 app 无关);
        按它截批次重放出当时的状态,和现在的比;定格之后写进了旧反馈标准化那一批(账本记的「旧反馈换成新写法」)时,
        当时的状态先换成那一批写之后的样子,那一批归成一项(kind standardize)排在最前,不逐条报。
        返回 {since, changes: [{kind, id, change}], reason}:since 是定格的 seen({机器名: 批次序号});changes 含全部
        特征的定义改动(kind 为 feature 的几条另带 part、old、new);
        没有定格(没有 / 几个 mapping 写了这个 pattern、没有会话段、会话段写坏了、没有 snapshot)→
        since 为 null、changes 为空、reason 写原因。不读行情;标注目录不存在 → 503。"""
        cfg = get_config()
        ms, why = _mappings_of(pattern)
        reason = why and why["en"]      # 这个接口不进悬停(前端不调),只给原来那一句英文
        if reason is None:
            m = ms[0]
            if m["session_problem"] is not None:
                reason = f"session of app {m['app']} has a problem: {m['session_problem']}"
            elif not (m["session"] or {}).get("snapshot"):
                reason = f"no session snapshot in the mapping of app {m['app']}"
        if reason is not None:
            return {"since": None, "changes": [], "reason": reason}
        seen = ms[0]["session"]["snapshot"]["seen"]
        try:
            # 定格之后写进的旧反馈标准化那一批:先换进定格时的标注,归成一项排在最前(annotation/standardized.py)
            old, std = standardized.prior_state(cfg, seen, None)
            new = annotation_store.read_annotations(cfg)["state"]
        except (OSError, ValueError) as e:
            raise _annotation_failure(e) from None
        return {"since": seen, "changes": standardized.change_items(std, pattern) + pattern_changes(old, new, pattern),
                "reason": None}

    # ── 找图:股票池 /pool、大涨段清单 /rally、随机给一段图 /random(path2_web/finder.py)──
    # 只读,看过什么一律不记。整池算一遍(首次约半分钟)的结果缓存在 <outputs_root>/finder/,
    # 训练段设置、副本指纹、找图参数、名称表、数据错误登记任一变化就重算。
    finder = Finder()

    def _finder_ctx():
        """(找图结果, 行情目录, 训练段, 找图参数)。副本没有指纹清单、训练段或数据错误登记不合格 → 503。"""
        cfg = get_config()
        data_dir = _data_dir(cfg)
        try:
            segment, settings = train_segment(cfg), finder_settings(cfg)
            index = finder.index(data_dir, segment=segment, settings=settings,
                                 cache_dir=Path(outputs_root) / "finder")
        except ManifestMissing as e:
            raise HTTPException(503, str(e)) from None
        except ValueError as e:
            raise HTTPException(503, f"找图配置不合格: {e}") from None
        return index, data_dir, segment, settings

    @router.get("/pool")
    def get_pool():
        """股票池:有进池股票日的股票、进池股票日总数、读不了而跳过的股票。"""
        index = _finder_ctx()[0]
        return {"symbols": list(index.symbols), "stock_days": int(len(index.pool_date)),
                "skipped": list(index.skipped)}

    @router.get("/rally")
    def get_rally():
        """大涨段清单,按相对涨幅从大到小:[{symbol, date, peak_date, rise, rel, view_start, view_end}]。"""
        return _finder_ctx()[0].rally

    @router.get("/random")
    def get_random(seed: Optional[int] = None):
        """随机给一段图 {symbol, start, end}。seed 给了就可复现(测试用);股票池为空 → 404。"""
        index, data_dir, segment, settings = _finder_ctx()
        try:
            return random_window(index, data_dir, segment=segment,
                                 window_bars=int(settings["random_window_bars"]),
                                 rng=np.random.default_rng(seed))
        except LookupError as e:
            raise HTTPException(404, str(e)) from None

    return router
