import type {
  SerializedPattern, MultiScanResultFile, Ohlc, Diagnostics, AppConfig,
  ScanProgress, ScanDone, ScanHistoryEntry, Analysis, ScanMeta, NodesScopeResponse,
  TimeScopeResponse, PairScopeResponse, ParamsDiffResp, RallyItem, RandomWindow, PeakLine, AppMapping,
  FeedbackStatusResp,
} from './types'
import type { AnnOp, AnnRead } from './annotate/model'
import type { ChatAnswer, EndedQuestion, OutdatedQuestion, Question } from './annotate/questions'
import type { ProgressRead } from './annotate/progress'
import type { Remark } from './annotate/remarks'
import type { RepairsRead, Seat } from './annotate/repairs'
import type { Bi } from './i18n/tipText'
// Task 10 · ParamsChip(及 Task 11 抽屉)按 `from '../api'` 消费 diff 响应类型,故随 getParamsDiff 一并重导出。
export type { ParamsDiffResp }

const BASE = (import.meta as any).env?.VITE_API_BASE ?? 'http://localhost:8000'

/** GET 失败时抛的错误带上 HTTP 状态码(调用方据此区分「不存在」与其他失败)。 */
export class HttpError extends Error {
  /** detail 是后端说的缘由;它没写成一句话的为 null */
  constructor(message: string, readonly status: number, readonly detail: string | null = null) { super(message) }
}
/** 没成的回应里后端说的那一句(FastAPI 的 detail);不是一句话的(如 422 的逐条错误)为 null */
function detailOf(body: string): string | null {
  try {
    const { detail } = JSON.parse(body)
    return typeof detail === 'string' && detail ? detail : null
  } catch { return null }
}

async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`)
  if (!r.ok) {
    const body = await r.text()
    throw new HttpError(`GET ${path} → ${r.status}: ${body}`, r.status, detailOf(body))
  }
  return r.json() as Promise<T>
}

// Task 8:统一 params_override query 拼接 helper。有值才拼(不回归既有无 override 调用点的 URL)。
function ovQuery(o?: Record<string, any>): string {
  return o ? `&params_override=${encodeURIComponent(JSON.stringify(o))}` : ''
}

export function getPatterns(): Promise<SerializedPattern[]> {
  return getJson('/patterns')
}
export function getOhlc(symbol: string, start: string, end: string): Promise<Ohlc> {
  return getJson(`/ohlc?symbol=${encodeURIComponent(symbol)}&start=${start}&end=${end}`)
}
/** 按代码打开:这只股票的全部 K 线(后端截到训练段末日)。 */
export function getAllOhlc(symbol: string): Promise<Ohlc> {
  return getJson(`/ohlc?symbol=${encodeURIComponent(symbol)}`)
}
/** 股票列表:训练段副本里有的股票代码,按字母序。 */
export function getSymbols(): Promise<string[]> {
  return getJson('/symbols')
}
/** 训练段里的大涨段清单(后端首次整池算一遍约半分钟,之后读缓存)。 */
export function getRally(): Promise<RallyItem[]> {
  return getJson('/rally')
}
/** 从股票池 × 训练段随机给一段图。 */
export function getRandom(): Promise<RandomWindow> {
  return getJson('/random')
}
/** 参照层 peaks:这只股票在训练段里 bo 检测产出的峰,按峰的日期排。 */
export function getPeaks(symbol: string): Promise<PeakLine[]> {
  return getJson(`/peaks?symbol=${encodeURIComponent(symbol)}`)
}
/** compare 用的 mapping 文件:每个有 mapping.yaml 的 app 一项(后端每次都重读文件)。 */
export function getMappings(): Promise<AppMapping[]> {
  return getJson('/mappings')
}
/** 一个 pattern 的全部反馈(source 为 picked 的)在当前 app 下的状态(GET /feedback/status);
 *  行情目录不在时 503(抛 HttpError)。 */
export function getFeedbackStatus(pattern: string): Promise<FeedbackStatusResp> {
  return getJson(`/feedback/status?pattern=${encodeURIComponent(pattern)}`)
}
/** annotation-round 摆在轮次目录里的全部题(GET /questions,只读;格式见 annotate/questions.ts):problems 是读不出的文件,
 *  problems_bi 是同一条的悬停两版。 */
export function getQuestions(): Promise<{ questions: Question[]; chat_answers: ChatAnswer[]; outdated?: OutdatedQuestion[]; ended?: EndedQuestion[];
                                         problems: string[]; problems_bi: Bi[] }> {
  return getJson('/questions')
}
/** 每个 pattern 的一轮现在第几步、第几轮(GET /progress,只读;后端 path2_web/annotation/round_step.py,形状见
 *  annotate/progress.ts):不在 patterns 里的 pattern 是第 1 步。 */
export function getProgress(): Promise<ProgressRead> {
  return getJson('/progress')
}
/** 标注工具的毛病按轮到谁动分好的四组(GET /repairs,只读;后端 path2_web/annotation/fix_jump.py,形状见 annotate/repairs.ts)。 */
export function getRepairs(): Promise<RepairsRead> {
  return getJson('/repairs')
}
/** 去一段对话所在的终端窗口(POST /repairs/jump),返回去处:没去成的写着怎么办。看板上已经没有哪一件在它那里的 404(抛 HttpError)。 */
export async function postRepairJump(session: string): Promise<Seat> {
  const r = await fetch(`${BASE}/repairs/jump`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session }),
  })
  if (!r.ok) throw new HttpError(`POST /repairs/jump → ${r.status}`, r.status, detailOf(await r.text()))
  return (await r.json()).to
}
/** annotation-round 贴在页面上的说明(还贴着的;后端 path2_web/annotation/remarks.py,只读投影)。 */
export function getRemarks(): Promise<{ remarks: Remark[]; problems: string[]; problems_bi: Bi[] }> {
  return getJson('/remarks')
}
/** 当前标注:全部批次文件重放出的状态,连同冲突、指纹比对、revs、next_seq(GET /annotations)。 */
export function getAnnotations(): Promise<AnnRead> {
  return getJson('/annotations')
}

/** 保存没通过时抛的错误:status 是 HTTP 状态码;400 时 reasons 列出后端校验的原因。 */
export class AnnotationSaveError extends HttpError {
  constructor(message: string, status: number,
              readonly reasons: { code: string; message: string; message_bi?: Bi | null; sample?: string; box?: string }[]) {
    super(message, status)
  }
}

/** 追加一批标注操作(POST /annotations/batch)。通过返回新的读结果(带 file);没通过抛 AnnotationSaveError。 */
export async function postAnnotationBatch(ops: AnnOp[]): Promise<AnnRead & { file: string }> {
  const r = await fetch(`${BASE}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  if (r.ok) return r.json()
  let body: any = null
  try { body = await r.json() } catch { /* 不是 JSON */ }
  const detail = body?.detail
  const reasons = Array.isArray(detail?.reasons) ? detail.reasons
    : [{ code: `http_${r.status}`, message: typeof detail === 'string' ? detail : `HTTP ${r.status}` }]
  throw new AnnotationSaveError(`POST /annotations/batch → ${r.status}`, r.status, reasons)
}

export function listScans(): Promise<ScanHistoryEntry[]> {
  return getJson('/scans/')
}
export function loadScan(name: string): Promise<MultiScanResultFile> {
  return getJson(`/scans/${encodeURIComponent(name)}`)
}
export function deleteScan(name: string): Promise<{ok: true}> {
  return fetch(`${BASE}/scans/${encodeURIComponent(name)}`, { method: 'DELETE' })
    .then(r => r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`)))
}
export function renameScan(oldName: string, newName: string): Promise<{name: string}> {
  return fetch(`${BASE}/scans/${encodeURIComponent(oldName)}/rename`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name: newName }),
  }).then(r => r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`)))
}
export function cancelScan(scanId: string, save: boolean = false): Promise<{ok: true}> {
  const url = `${BASE}/scan/${scanId}/cancel?save=${save}`
  const ok = navigator.sendBeacon(url)
  return ok ? Promise.resolve({ok: true})
            : Promise.reject(new Error('sendBeacon enqueue failed'))
}
export function getDiagnose(
  patternId: string, symbol: string, start: string, end: string,
  paramsOverride?: Record<string, any>,          // ★ Task 8 · Working Copy 参数覆盖透传
): Promise<Diagnostics> {
  return getJson(
    `/diagnose?pattern_id=${patternId}&symbol=${encodeURIComponent(symbol)}&start=${start}&end=${end}`
    + ovQuery(paramsOverride))
}
// 入口 B(拓扑面板降级):点 edge → scope=nodes,只拿这条 node 边的 miss_reasons 分布 +
// example_failed_pairs 样例(≤5),不重取整包 per-node 诊断。legacy getDiagnose 不受影响。
export function getNodesDiagnose(
  patternId: string, symbol: string, start: string, end: string, srcNode: string, dstNode: string,
  paramsOverride?: Record<string, any>,          // ★ Task 8 · Working Copy 参数覆盖透传
): Promise<NodesScopeResponse> {
  return getJson(
    `/diagnose?pattern_id=${encodeURIComponent(patternId)}&symbol=${encodeURIComponent(symbol)}`
    + `&start=${start}&end=${end}&scope=nodes`
    + `&src_node=${encodeURIComponent(srcNode)}&dst_node=${encodeURIComponent(dstNode)}`
    + ovQuery(paramsOverride))
}
// 入口 A(KlineChart 主图 brush 框选):scope=time,拿 [start_bar,end_bar] 框内(严格 ⊆)的
// gate 失败样例(GateFailure)。
export function getTimeDiagnose(
  patternId: string, symbol: string, start: string, end: string,
  startBar: number, endBar: number,
  signal?: AbortSignal,
  anchorKind?: string,                  // ★ v3 · anchor_kind 门限透传
  paramsOverride?: Record<string, any>, // ★ Task 8 · Working Copy 参数覆盖透传
): Promise<TimeScopeResponse> {
  const url = `${BASE}/diagnose?pattern_id=${encodeURIComponent(patternId)}&symbol=${encodeURIComponent(symbol)}`
    + `&start=${start}&end=${end}&scope=time`
    + `&start_bar=${startBar}&end_bar=${endBar}`
    + (anchorKind ? `&anchor_kind=${encodeURIComponent(anchorKind)}` : '')   // ★ v3 · 空串也 skip · 与后端 handler `if anchor_kind:` 判据对齐
    + ovQuery(paramsOverride)
  return fetch(url, { signal }).then(async r => {
    if (!r.ok) throw new Error(`GET ${url} → ${r.status}: ${await r.text()}`)
    return r.json() as Promise<TimeScopeResponse>
  })
}
// 入口 D(KlineChart shift+click 跨图累积):scope=pair,两 marker 的 instance_id
// 查两 node 间是否有直连 edge · 若有则 4 通道 subcheck 短路(auto swap 见 PairPayload.applied_swap)。
// ★ wire 契约:后端 query 参数名沿用旧名(值已是 instance_id),TS 参数名按语义改为 instanceId。
export function getPairDiagnose(
  patternId: string, symbol: string, start: string, end: string,
  srcInstanceId: string, dstInstanceId: string,
  paramsOverride?: Record<string, any>,          // ★ Task 8 · Working Copy 参数覆盖透传
): Promise<PairScopeResponse> {
  return getJson(
    `/diagnose?pattern_id=${encodeURIComponent(patternId)}&symbol=${encodeURIComponent(symbol)}`
    + `&start=${start}&end=${end}&scope=pair`
    + `&src_event_id=${encodeURIComponent(srcInstanceId)}&dst_event_id=${encodeURIComponent(dstInstanceId)}`
    + ovQuery(paramsOverride))
}
export function getConfig(): Promise<AppConfig> {
  return getJson('/config')
}
export async function putConfig(cfg: AppConfig): Promise<void> {
  const r = await fetch(`${BASE}/config`, {
    method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cfg),
  })
  if (!r.ok) throw new Error(`PUT /config → ${r.status}`)
}

export interface ScanReq {
  pattern_ids: string[]
  start_date: string
  end_date: string
  workers: number
  ticker_regex: string | null
  label_horizon: number
  first_passage_k: number                              // 几何对称阈值倍数 k(波动率标准化:上行 P(1+kM)、下行 P/(1+kM))
  params_overrides?: Record<string, Record<string, any>>   // ★ Task 8 · pid → params dict(Working Copy 直扫)
  params_files?: Record<string, string>                     // pid → app 目录下的 yaml 文件名(与 params_overrides 互斥)
  note?: string                                             // ★ Task 8 · 扫描备注(命名实验)
  price_min?: number | null                                 // hit 级:end_node 事件日收盘价下限(闭区间)
  price_max?: number | null                                 // hit 级:end_node 事件日收盘价上限(闭区间)
  volume_min?: number | null                                // 股票级预筛:扫描区间内日均成交量下限(严格大于)
}

export async function startScan(req: ScanReq): Promise<string> {
  const r = await fetch(`${BASE}/scan`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(req),
  })
  if (!r.ok) {
    // 后端把参数源错误(文件不存在/字段非法/两通道互斥)写在 detail 里;丢掉它 = UI 只剩状态码
    // detail 只在是非空字符串时可信;FastAPI 422 的 detail 是对象数组,`??` 兜不住,
    // 不加类型守卫会让 alert 退化成 "[object Object]"(比改动前的状态码文案还差)
    const detail = (await r.json().catch(() => null))?.detail
    throw new Error(typeof detail === 'string' && detail ? detail : `POST /scan → ${r.status}`)
  }
  return (await r.json()).scan_id
}

export function streamScan(
  scanId: string, onEvent: (e: ScanProgress | ScanDone) => void, onError: (e: unknown) => void,
): EventSource {
  const es = new EventSource(`${BASE}/scan/${scanId}/stream`)
  es.onmessage = (ev: MessageEvent) => {
    const data = JSON.parse(ev.data)
    onEvent(data)
    if (data.type === 'done') es.close()
  }
  es.onerror = (e) => onError(e)
  return es
}

export interface PreviewResp {
  analysis: Analysis
  summary: Record<string, number>
  pattern_spec: SerializedPattern
  // 后端还回 end_node(eval_meta 的买点 node)与 app_ver(这一版 app 的指纹,存反馈时记进记录)
  scan: ScanMeta & { end_node?: string; app_ver?: string }
}

export function getPreview(
  patternId: string, symbol: string, start: string, end: string, labelHorizon: number,
  paramsOverride?: Record<string, any>,          // ★ Task 8 · Working Copy 参数覆盖透传
): Promise<PreviewResp> {
  return getJson(
    `/preview?pattern_id=${encodeURIComponent(patternId)}`
    + `&symbol=${encodeURIComponent(symbol)}`
    + `&start=${start}&end=${end}&label_horizon=${labelHorizon}`
    + ovQuery(paramsOverride))
}

// ─── Task 6/7:params_diff 前端 wire 层 ───────────────────────────────────────
export function getParamsDiff(patternId: string, scanTs: string): Promise<ParamsDiffResp> {
  return getJson(`/params_diff?pattern_id=${encodeURIComponent(patternId)}&scan_ts=${encodeURIComponent(scanTs)}`)
}

// ─── 参数文件层(dev 式 File 层):列目录 / 读文件 / 写文件(含晋升) ─────────────
export async function listParamFiles(patternId: string): Promise<string[]> {
  const r = await getJson<{ files: string[] }>(
    `/params/files?pattern_id=${encodeURIComponent(patternId)}`)
  return r.files
}
export async function readParamFile(patternId: string, name: string): Promise<Record<string, any>> {
  const r = await getJson<{ params: Record<string, any> }>(
    `/params/file?pattern_id=${encodeURIComponent(patternId)}&name=${encodeURIComponent(name)}`)
  return r.params
}
export async function saveParamFile(
  patternId: string, name: string, params: Record<string, any>,
): Promise<{ ok: true; path: string }> {
  const r = await fetch(`${BASE}/params/save`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pattern_id: patternId, name, params }),
  })
  if (!r.ok) throw new Error(`POST /params/save → ${r.status}: ${await r.text()}`)
  return r.json()
}

export function deleteParamFile(patternId: string, name: string): Promise<{ok: true}> {
  return fetch(`${BASE}/params/file?pattern_id=${encodeURIComponent(patternId)}&name=${encodeURIComponent(name)}`,
    { method: 'DELETE' })
    .then(r => r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`)))
}

/** WC 镜像落盘(探索态诊断用):前端修改 WC 时把当前 WC(currentDict+enabled)写到后端 wc.json。
 *  localStorage 行为不变,这是额外镜像,供终端诊断探索态读 WC。调用方 fire-and-forget。*/
export async function saveWcMirror(
  pid: string, scanTs: string, winStart: string, winEnd: string,
  startDate: string, endDate: string,
  wc: Record<string, any>, enabled: boolean,
): Promise<{ ok: true; path: string }> {
  const r = await fetch(`${BASE}/params/wc-mirror`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pid, scan_ts: scanTs, win_start: winStart, win_end: winEnd, start_date: startDate, end_date: endDate, wc, enabled }),
  })
  if (!r.ok) throw new Error(`POST /params/wc-mirror → ${r.status}: ${await r.text()}`)
  return r.json()
}

/** WC 镜像清理:discardWorkingCopy 触发,删 wc.json。 */
export async function clearWcMirror(pid: string): Promise<{ ok: true }> {
  const r = await fetch(`${BASE}/params/wc-clear`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pid }),
  })
  if (!r.ok) throw new Error(`POST /params/wc-clear → ${r.status}: ${await r.text()}`)
  return r.json()
}
