// spec §7 后端 JSON 契约的 TS 镜像。字段名与后端严格一致。
// 带 `_bi` 后缀的字段是同级原字段的悬停说明两版(path2_web/tip_text.py 的 bi);原字段原值保留给 Python 一侧读,前端显示只读 `_bi`。
import type { Bi } from './i18n/tipText'

export interface WhereRule {
  clause_id?: string; op?: string | null; threshold?: unknown
  kind?: string; field?: string | null; key?: string
  children?: WhereRule[]
}
export interface TopoNode {
  node_id: string
  solve?: boolean               // 求解参与标志(solve=False 只显示;前端 level 门控免疫判据,Task 6 serialize 契约)
  render_grid?: 'price' | 'time'
  is_point?: boolean            // 事件类声明为点(Event.is_point);副图按它分画 ▼ 还是画条 / 格,不按单个实例的起止
  materialize_keys?: string[]
  where_rules: WhereRule[]
  produced_by?: string | null   // 子结构 node 的物化来源父 node_id(独立 node 缺省/None)
  child_slot?: string | null    // 子结构 node 在父 children 中的 slot 名(独立 node 缺省/None)
  parent_refs?: [string, string][]  // 被哪些父的 children 引用:[父 node_id, slot 名] 全量(独立 node 也收录)
}
export interface TopoEdge { src: string; dst: string; kind: string; rule: string; anchor_field?: string | null }
export interface Topology { nodes: TopoNode[]; edges: TopoEdge[] }
export interface SerializedPattern {
  pattern_id: string
  topology: Topology; event_styles: Record<string, string>
  // ★ v4 契约 C · 挂了 debug_break 的 node_id 列表(拓扑序 · 去重)
  debug_enabled_nodes: string[]
}

export interface EventDict {
  instance_id: string            // 唯一实例键 = span_id(node_id, start, end) + "#" + instance_idx(恒含 #idx)
  node_id: string                // 物化来源 node(band 分组键)
  instance_idx: number           // 桶 (node_id, start, end) 内按流序从 0 起的序号
  start_idx: number; end_idx: number; confirm_idx?: number
  child_refs?: Record<string, string[]>   // 全实例化引用:{slot: [instance_id]}
  ref_ids?: Record<string, string[]>      // 引用型槽(ref_slots 协议):{slot: [instance_id]}
  [attr: string]: unknown        // 其余属性平铺(旧身份字段体系已消灭,见 instance_id/node_id/instance_idx)
}

export interface ClauseWitness {
  satisfied: boolean; measured: unknown; op: string | null
  threshold: unknown
  label?: string | null
  children?: ClauseWitness[]
}
export interface MeasuredKindAware { kind: string; value: unknown; label: string }
export interface EdgeWitness { satisfied: boolean; measured: MeasuredKindAware; src: string; dst: string }
export interface PredicateTrace {
  where_results: Record<string, Record<string, ClauseWitness>>
  edge_results: Record<string, EdgeWitness>
}
export interface FirstPassageCounts { up: number; down: number; both: number; none: number }
// per-pattern 集合级统计:ratio = up/(up+down),both/none 排除分母(后端已算好,前端只展示);null=分母为 0
export interface FirstPassageStats extends FirstPassageCounts {
  n_bars: number
  ratio: number | null
  random_up: number; random_down: number; random_both: number; random_none: number
  random_n: number
  random_ratio: number | null
  k: number                    // 几何对称单参数(波动率标准化阈值 = k × σ)
}
// per-pattern 首次穿越方向比例对(命中集 vs 随机基线);null = 分母为 0(全 both/none)
export interface FirstPassageRatio {
  ratio: number | null
  random_ratio: number | null
}

export interface HitDict {
  hit_id: string                 // 唯一 hit 键(含 node_index 组合位)
  start_idx: number; end_idx: number
  node_index: Record<string, string>      // nid -> instance_id 字符串(全实例化引用)
  children: string[]                       // instance_id 列表
  predicate_trace?: PredicateTrace | null
  forward_return?: number | null
  // per-hit forward_drawdown(T1 注入,与 forward_return 并列;null=窗口内未触底,undefined=老 scan file 无此字段)
  forward_drawdown?: number | null
  // 按买点聚合锚:leaf 事件 instance_id(同 leaf 可被多 hit 共享,多对一确认)
  leaf?: string
}
export interface Analysis { events: EventDict[]; hits: HitDict[] }

// ── 多 pattern schema ───────────────────────────────────────────────
export interface PerPatternResult {
  summary: Record<string, number>            // {node_id: count} ∪ {hits: n}
  analysis: Analysis
  max_forward_return: number | null
  // per-symbol-per-pattern 最差下行(T1 注入,聚合用 min;null=无 hit,undefined=老 scan file)
  min_forward_drawdown?: number | null
}
export interface PatternStats {
  count: number
  mean: number | null
  min: number | null
  q25: number | null
  median: number | null
  q75: number | null
  max: number | null
  win_rate: number | null
}
export interface PerPatternMeta {
  pattern_spec: SerializedPattern
  end_node: string
  stats?: PatternStats
  // per-pattern 全局 drawdown 分布(T1 注入,与 stats 同 shape 的 PatternStats;undefined=老 scan file)
  stats_drawdown?: PatternStats
  // per-pattern 首次穿越集合级统计(T3 注入;单组(几何对称单 k);undefined=老 scan file 或 first_passage_enabled=False)
  first_passage_stats?: FirstPassageStats
  // Task 3:参数快照落盘字段。三者仅当调用方传入 pattern_params_dicts[pid] 时才存在,老 scan file 没有。
  params_snapshot?: Record<string, any>
  params_hash?: string
  params_provenance?: string
}
export interface ScanMeta {
  scan_ts: string; name?: string; start_date: string; end_date: string; workers: number
  scanned: number; hit_stocks: number; errors: number; dataset_dir: string
  params?: string                                      // legacy 字段;Task 3 起新 scan 不再落盘,仅老 scan file 可能仍带
  params_schema_version?: number                       // Task 3 新增
  note?: string | null                                 // Task 3 新增(扫描备注,可为 null)
  win_start: string; win_end: string                  // 必有(非 optional)
  label_horizon: number                                // 必有(非 optional)
  first_passage_k: number                              // 几何对称单 k(波动率标准化阈值 = k × σ)
  partial?: boolean
}
export interface StockResult {
  symbol: string
  per_pattern: Record<string, PerPatternResult>        // key = pattern_id
  // 随机日基线首次穿越计数(T3 注入;单组;undefined=老 scan file 或 first_passage_enabled=False)
  random_first_passage?: { n_sampled: number; counts: FirstPassageCounts }
}
export interface MultiScanResultFile {
  pattern_ids: string[]
  per_pattern: Record<string, PerPatternMeta>          // key = pattern_id
  scan: ScanMeta
  results: StockResult[]
}

export interface Bar { date: string; o: number; h: number; l: number; c: number; v: number; rv: number }
export interface Ohlc { symbol: string; bars: Bar[] }
/** 图窗:打开一只股票时停在哪段(两端日期 YYYY-MM-DD,含)。 */
export interface ViewWindow { start: string; end: string }
/** 大涨段清单的一行(/rally):涨前那天 date、最高点 peak_date、拿得到的涨幅 rise(小数)、
 *  相对涨幅 rel(几倍止损距离)、图窗 view_start..view_end(停在涨之前,看得见那段涨)。 */
export interface RallyItem {
  symbol: string; date: string; peak_date: string; rise: number; rel: number
  view_start: string; view_end: string
}
/** 随机给的一段图(/random)。 */
export interface RandomWindow { symbol: string; start: string; end: string }
/** 参照层 peaks 的一条线(/peaks):峰那根 K 线 date、峰登记时的价 price、画到第一次被突破的那根 end
 *  (没被突破的到最后一根)。都截到训练段末日。 */
export interface PeakLine { date: string; price: number; end: string }
/** compare 用的 mapping 文件(path2_apps/<app>/mapping.yaml,GET /mappings):标注里的 pattern 用哪个 app,
 *  特征编号 → 认它的 node_id。problem 非 null(文件读不懂、node 不在 app 里、两个 app 写了同一个 pattern)时不能用。 */
/** /mappings 的一项:notes 是可选的用户原话附注(键 node 或 node.where,值一句话;后端校验过键存在)。
 *  session 是会话段(会话的账本,新旧两种格式,见 path2_web/annotation/ledger.py 文件说明),后端原样带出,页面不读它的内容;
 *  没写或写坏了为 null。session_problem 是会话段的形状问题(一句英文),没有为 null;它不进 problem,不影响 compare 用这个
 *  mapping。verdicts 是用户说的逐天判断(反馈编号 → FeedbackVerdict),后端从账本现在的值算好(两种格式都读,和页面上的
 *  作答取晚的);缺这个键时退回读旧格式会话段里的 verdicts。 */
export interface AppMapping {
  app: string; pattern: string | null; features: Record<string, string>; notes?: Record<string, string>
  /** 说某一段的性质、由一条 where 认的特征:特征编号 → `node.where 名`;不在里面的,features 写的 node 本身就是它
   *  (老后端没有这个键,当空) */
  feature_wheres?: Record<string, string>
  /** 基准 node(path2/GLOSSARY.md 的 reference node):三种反馈都按它认「同一次形状」;没写或写错时为 null,
   *  这时 problem 非 null(mapping 不能用) */
  reference?: string | null
  problem: string | null
  problem_bi?: Bi | null
  session?: unknown
  session_problem?: string | null
  session_problem_bi?: Bi | null
  verdicts?: Record<string, FeedbackVerdict>
  /** 他在对话里对整天下的、现在作数的判断(后端 ledger.dialog_samples;老后端没有这个键,当空),见 annotate/saidSamples.ts */
  said_samples?: SaidSample[]
}
/** 对话样本(/mappings 的 said_samples 的一项):id 是账本里那一处的键(`sample <股票> <日期>`,不是标注的编号);
 *  judgment 同样本;quote 他的原话、at 他说的时刻(UTC);covers 是同一天被它盖掉的页面样本编号。 */
export interface SaidSample {
  id: string; symbol: string; date: string; pattern: string; judgment: 'pos' | 'neg'
  quote: string | null; at: string | null; covers: string[]
}
/** 用户对一条反馈逐天下的判断(/mappings 的 verdicts 的一项,只有用户说的):upheld 是说「还算」的日子
 *  (这天 app 在买就还算这条的错),cleared 是说「不算」的日子(不计)。两个键都可能没有(当空)。 */
export interface FeedbackVerdict { upheld?: string[]; cleared?: string[] }
/** 一条反馈当前在买的日子按用途拆开(后端 path2_web/annotation/match.py 的 feedback_check;各组升序、互不重叠):
 *  in_range 范围里在买、用户没说「不算」的;upheld 范围外在买、用户说「还算」的;unjudged 同一次形状上范围外在买、
 *  用户还没评过的;cleared 本该计进前几组、但用户说「不算」的(只给悬停写来由);pos_sample 同一次形状上范围外在买、
 *  用户还没评过、正好是他在这只股票上放了正样本的那天(当他已判「不算」,不计,只给悬停写来由;键名同后端
 *  match.POS_SAMPLE);skill_upheld / skill_cleared 是 skill 拿他标的那天比着判过还带 / 不带毛病、他还没亲口评过的
 *  日子,从 unjudged 里拆出来单列,不改状态(状态照旧 unjudged,不朱红、不算改好了;键名同后端 match.SKILL_UPHELD,
 *  老后端没有这两个键,当空)。 */
export interface FeedbackDays {
  in_range: string[]; upheld: string[]; unjudged: string[]; cleared: string[]; pos_sample: string[]
  skill_upheld?: string[]; skill_cleared?: string[]
}
/** 反馈在当前 app 下的状态(GET /feedback/status 的一条):status 是 matched(还在买用户说不该买的日子)/
 *  unjudged(同一次形状上还在买用户没评过的日子)/ unmatched(不买了),读不到行情时为 null,原因在 reason;
 *  tag 是会话段里这条的原因标签(没有为 null);red 是画不画朱红(后端判一次,前端照着画、照着排);days 是按天
 *  拆开的买点日(悬停写来由),读不到行情时为 null。 */
export interface FeedbackStatusItem {
  id: string
  status: 'matched' | 'unjudged' | 'unmatched' | null
  tag: string | null
  red: boolean
  reason: string | null
  reason_bi?: Bi | null
  days?: FeedbackDays | null
}
/** 切法记录动过的一头在这一版的事实(后端 path2_web/annotation/cut_check.py 的 check_cut):user 是用户那天;app 是
 *  同一次形状的各个 hit 里 app 这一头是哪天(hit 是 hit 在结果里的下标,候选为 null)、差几根(app 那天的交易日下标减
 *  用户那天的,负数是 app 早;容差 0 根,一律报数;日子不在窗口交易日里为 null;有 hit 绑着这个 node 时只列各 hit 的,
 *  一个都没有时列候选);varied 是这一头在各项里变不变。 */
export interface CutCheckEnd {
  user: string
  app: { hit: number | null; day: string; diff: number | null }[]
  varied: boolean
}
/** 一份切法记录在当前 app 下的每版核对事实(check_cut 的结果,只报事实;「算不算对上」由会话判)。kind 是归类名
 *  follows / off / split / merged / not_found / node_gone(不带日期又认不出形状的补认为 null)。 */
export interface CutCheck {
  id: string
  node: string
  span: [string, string] | null
  shape: 'ref' | 'overlap' | null
  hits: number[]
  groups: { spans: [string, string][]; hits: number[] }[]
  ends: { start?: CutCheckEnd; end?: CutCheckEnd }
  overlaps: number
  inside: boolean
  deny: { events: [string, string][]; exceeded: boolean } | null
  kind: 'follows' | 'off' | 'split' | 'merged' | 'not_found' | 'node_gone' | null
}
/** GET /feedback/status 的 cuts 里的一条:这份切法记录的核对事实;这只股票读不到行情时 check 为 null、原因在 reason。 */
export interface CutCheckItem {
  id: string
  symbol: string
  check: CutCheck | null
  reason: string | null
}
/** GET /feedback/status:app 是当前 pattern 的 app(找不到为 null,原因在 reason);items 已按侧栏顺序排好;cuts 是
 *  这个 pattern 每份切法记录的核对事实(按股票排)。 */
export interface FeedbackStatusResp {
  app: string | null
  app_ver: string | null
  items: FeedbackStatusItem[]
  cuts?: CutCheckItem[]
  reason: string | null
  reason_bi?: Bi | null
}

export interface AttrRow {
  instance_id: string; node_id: string
  start_idx: number; end_idx: number
  clauses: Record<string, ClauseWitness>
}
export interface RelRow { src: string; kind: string; total_src: number; ok_count: number; ok_src_ids: string[] }
export interface NodeDiag { attr: AttrRow[]; rel: RelRow[] }
export interface Diagnostics {
  symbol: string; pattern_id: string; nodes: Record<string, NodeDiag>; note: string
}

// ─── Sprint 1 Task 8:scope-based /diagnose 路由(§3.1)── scope=nodes 载荷 ──────
export interface Caveat { code: string; message: string; affected_fields?: string[] }
export interface PairFailure {
  // ★ wire 字段名沿用后端旧名,值已是 instance_id(前端只读值,不当作身份键)
  src_event_id: string; dst_event_id: string
  subcheck_stage: string
  measured: Record<string, unknown> | null
  threshold: unknown
  edge_kind: string
}
export interface NodesPayload {
  edge_id: string; total_pair: number; ok_pair: number
  miss_reasons: Record<string, number>
  example_failed_pairs: PairFailure[]
  per_pair?: PairFailure[] | null
}
export interface NodesScopeResponse { scope: 'nodes'; payload: NodesPayload; caveats: Caveat[] }

// ─── Sprint 2 Task 15/18:scope=time 载荷(入口 A · brush 时段查询) ───────────
export interface GateFailure {
  failure_event_window: [number, number]
  start_idx: number; gate_idx: number
  anchor_bar: number; node_id: string; gate_name: string   // node_id 值 = 物化来源 node(Task 1)
  measured: MeasuredKindAware
  threshold: unknown
  op: string | null
  threshold_param: string | null
  evaluation_lookback: [number, number] | null
  symbol: string
  code_location: string          // ← 手二·后端 __post_init__ 自动填, '' 表示未定位
}
export interface TimePayload {
  frame: [number, number]
  failed_attempts: GateFailure[]
  /** 该 pattern 全部 node 的 node_id 全集(后端从 spec.nodes 提取,与 gate 过滤契约面一致)。
   * 下拉选项锚:区间内无失败的 node 置灰可见。可选——旧后端/测试 fixture 缺失时前端
   * 回退到 failed_attempts 实际提取(退化为"所见即所败")。 */
  all_nodes?: string[]
}
export interface TimeScopeResponse { scope: 'time'; payload: TimePayload; caveats: Caveat[] }

// ─── Sprint 2 Task 17/18:scope=pair 载荷(入口 D · shift+click 跨图 pair 查询) ──
export interface SubCheck {
  channel: string; passed: boolean
  measured: MeasuredKindAware | null
  threshold: unknown
  reason: string | null
}
export interface PairPayload {
  src_event_id: string; dst_event_id: string
  applied_swap: boolean
  original_first_click: string; original_second_click: string
  valid: boolean; invalid_reason: string | null
  edge_id: string | null; edge_kind: string | null
  subchecks: SubCheck[] | null
  hint?: Record<string, unknown> | null
}
// payload 与 {stub:true} 联合:api.py 尚未 recompute+attach AnalysisResult(Task 17 遗留 systemic
// gap,见 task-17-report.md)时端点诚实降级为 stub dict,前端须能分辨(见 DetailSidebar pairPayloadValid)。
export interface PairScopeResponse { scope: 'pair'; payload: PairPayload | { stub: true }; caveats: Caveat[] }

export interface ScanProgress { scanned: number; total: number; hit_stocks: number; errors: number }
export interface ScanDone {
  type: 'done'; hit_stocks: number; errors: number; total: number
  pattern_ids?: string[]; scan_ts?: string; name?: string; error?: string | null
  cancelled?: boolean
  partial?: boolean
}

export interface ScanHistoryEntry {
  scan_ts: string
  name: string
  pattern_ids: string[]                                 // 新增
  hit_stocks: number | null
  total: number | null
  size: number
  partial: boolean
  // history 列表聚合:每 pattern 的 hit 数 + forward_return 中位数(无 hit → null)
  // + 首次穿越方向比例对(fp 必填——显式标注的 fixture 会挡漏字段;null=该 pattern 无 first_passage 数据)
  // + 参数结构一致性(快照 vs 当前默认;false=当时代码与当前不同;null=无法判断:无快照或 pid 无 app)
  per_pattern: Record<string, { hits: number | null; median: number | null;
                                fp: FirstPassageRatio | null;
                                params_consistent: boolean | null }>
  // 越过数据墙的扫描(没记 data_until,或晚于训练段末日 2025-12-31):命中数、中位数、首次穿越比为 null
  // (可能用到了 2026 年以后的走势),打开会被后端拒绝(409)
  old_scan?: boolean
}

export interface AppConfig {
  dataset_dir: string
  scan: { start_date: string; end_date: string; workers: number; ticker_regex: string | null
          label_horizon?: number
          first_passage_k?: number
          price_min?: number | null; price_max?: number | null; volume_min?: number | null }
  last_selected_pattern: string
}

// ─── Task 6/7:GET /params_diff 载荷(scan 内嵌快照 vs 该次扫描实际所用参数文件当前
// 内容的字段级 diff;锚由 params_provenance 决定,不总是 params.yaml) ───────
export interface ParamsDiffEntry { path: string; snapshot: any; current: any }
export interface ParamsDiffResp { has_snapshot: boolean; match: boolean; diffs: ParamsDiffEntry[]
                                  anchor_file?: string   // 该次扫描实际所用参数文件(缺省 params.yaml)
                                  anchor_missing?: boolean }   // 锚参数文件被删:/params_diff 返回 200 标记,前端显灰"?"dot

// ─── Task 9:Working Copy 探索态状态机(per-pid) ───
export interface WorkingCopySlot {
  enabled: boolean                       // true=探索态(视图源=WC) false=浏览态(dict 保留)
  baseline: Record<string, any>          // fork 时的 snapshot(diff 基准/重置目标)
  currentDict: Record<string, any>
}

export function isPoint(e: { start_idx: number; end_idx: number }): boolean {
  return e.start_idx === e.end_idx
}

export type Level = 'in_hit' | 'qualified' | 'detected'
export type Tier = Level
