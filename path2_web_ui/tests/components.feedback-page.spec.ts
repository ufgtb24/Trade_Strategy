// 侧栏 feedback 页(components/FeedbackPage.vue)与页签(AnnotationSidebar.vue):
// - 页签 feedback 在 annotate、compare 下都有,换档不把页签翻走;annotate 下翻到这页才去取状态,点一行落到 compare;
// - 当前 pattern 的全部反馈跨股票列出,按接口给的 red 排前、不买了却挂着标签的其次、再按股票日期;行的颜色档(朱红 / 浅蓝 / 浅黄)、状态、
//   答案 / node / 理由;只列用户自己挑的(盲看标记不列);会话原因标签照接口给的挂(含不红的
//   redefined);会话段有问题时页头一行;loading;
// - 分组:旧形状一个 issue 一组;一行一行写的按原子分组(一处两个原子进两组、还红着的那处两组都算进 matched),
//   没有原子的一行按这一行成组;原子组一行写 atom、原子的字与计数,按行成的组字在第二行;
// - 点一行:compare 里打开那只股票,图窗包住那段日期,选中那条(当前日竖线停在范围起点走图的默认聚焦,
//   挂上图在 tests/components/KlineChart.landing.spec.ts 里测);
// - 行上 delete 删掉那条;
// - 原子组组头的 all to text:确认行分四类数处数,confirm 一批存完(盲看标记不动)、这一组没了、图上方的提示条可撤;
//   有面板开着没存时按钮、confirm、撤销都点不了,悬停写先存或关掉哪一样;选中的样本 note 没改动的存完按存下的重开。
// - 收起与展开(stores/itemCollapse.ts):组初始收起、只留组头;小三角点开一组,页头按钮全收全展;各 pattern 分开记;
//   选中的那一处在收起的组里时不自动展开、整组描粗边(一处在几组里几组都描);收起的组上 all to text 的确认行照常。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead } from '../src/annotate/model'
import type { FeedbackStatusResp } from '../src/types'

const fake = vi.hoisted(() => ({
  read: null as any,
  batches: [] as any[],
  answer: null as any,
  mappings: [] as any[],
  statusCalls: 0,
}))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      fake.batches.push(structuredClone(ops))
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { revs[op.kind][op.id] = `pc-batch-${fake.batches.length}#${i}` })
      fake.read = { ...next, revs }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
    getFeedbackStatus: async (): Promise<FeedbackStatusResp> => {
      fake.statusCalls++
      return structuredClone(fake.answer ?? { app: 'app1', app_ver: 'v1', items: [], reason: null })
    },
    getMappings: async () => structuredClone(fake.mappings),
  }
})

import AnnotationSidebar from '../src/components/AnnotationSidebar.vue'
import AnnotationNotices from '../src/components/AnnotationNotices.vue'
import { useSampleNoteStore } from '../src/stores/sampleNote'
import { useAtomPeekStore } from '../src/stores/atomPeek'
import FeedbackPage from '../src/components/FeedbackPage.vue'
import { useAnnotationStore } from '../src/stores/annotation'
import { useAppLinkStore } from '../src/stores/appLink'
import { useFeedbackStore } from '../src/stores/feedback'
import { ITEM_COLLAPSE_KEY } from '../src/stores/itemCollapse'
import { useLandingStore } from '../src/stores/landing'
import { useViewStore } from '../src/stores/view'
import { rangeLinkWindow } from '../src/annotate/directLinks'
import { tipLang } from '../src/i18n/tipText'

// 默认是以前存下的带 answer 的形状(侧栏不显示 answer);f-pc-1、f-pc-5 是界面现在写出的不带 answer 的形状
const fbRec = (id: string, start: string, end: string, extra: Record<string, unknown> = {}) => {
  const { answer, ...rest } = { id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start, end, target: 'range',
                                source: 'picked', answer: 'neg', note: `why ${id}`, ...extra } as any
  return (answer === undefined ? rest : { ...rest, answer }) as any
}

function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }, { name: 'q' }],
      charts: [
        { symbol: 'BBB', boxes: [], samples: [], feedback: [
          fbRec('f-pc-1', '2025-01-06', '2025-01-08', { answer: undefined }),
          fbRec('f-pc-2', '2025-01-02', '2025-01-02', { target: 'point', answer: 'off_pattern', note: undefined,
                                                       nodes: ['plateau', 'step'] }),
        ] },
        { symbol: 'AAA', boxes: [], samples: [], feedback: [
          fbRec('f-pc-3', '2025-01-03', '2025-01-07'),
          fbRec('f-pc-4', '2025-01-09', '2025-01-10', { pattern: 'q' }),
          fbRec('f-pc-5', '2025-01-09', '2025-01-09', { target: 'point', answer: undefined }),
          fbRec('f-pc-6', '2025-01-10', '2025-01-10', { target: 'point', source: 'random' }),   // 盲看标记:不列
          fbRec('f-pc-7', '2025-01-02', '2025-01-03', { answer: 'off_pattern', nodes: ['step'], note: undefined }),
        ] },
      ],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

const item = (id: string, status: string | null, red: boolean, tag: string | null = null) =>
  ({ id, status, red, tag, reason: status === null ? 'no bars' : null })

async function settle() {
  for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0))
  await flushPromises()
}

/** 标注读好、当前 pattern p、AAA 打开在 compare(现算结果由测试直接放进 view);mapping 有 p 的 app。 */
async function setup() {
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const appLink = useAppLinkStore()
  await appLink.load()
  const view = useViewStore()
  view.openSymbol('AAA')
  view.mode = 'compare'
  view.setLinkedRun({ symbol: 'AAA', app: 'app1', analysis: { events: [], hits: [] } as any,
                      pattern_spec: {} as any, scan: {} as any })
  const fb = useFeedbackStore()
  await settle()
  return { ann, view, fb, appLink }
}

beforeEach(() => {
  setActivePinia(createPinia())
  fake.read = annRead()
  fake.batches = []
  fake.statusCalls = 0
  fake.answer = { app: 'app1', app_ver: 'v1', reason: null, items: [
    item('f-pc-1', 'unmatched', false),                   // 常色:不买了,接口不给标签
    item('f-pc-2', 'unmatched', false, 'unhandled'),      // 不买了,但会话说毛病还在(基准 node 对不上、认法变了):接口照给标签
    item('f-pc-3', 'matched', true, 'not_worth'),
    item('f-pc-5', null, false),
    item('f-pc-7', 'matched', false, 'redefined'),        // 定义改过:matched 也不红,标签照挂
  ] }
  fake.mappings = [{ app: 'app1', pattern: 'p', features: {}, problem: null, session: null, session_problem: null }]
  localStorage.clear()
  // 侧栏 feedback 页的组初始是收起的(stores/itemCollapse.ts);这里的用例要看组里的各处,基线先定成展开
  localStorage.setItem(ITEM_COLLAPSE_KEY, JSON.stringify({ feedback: { collapsed: false } }))
})
afterEach(() => { useFeedbackStore().$dispose() })

describe('页签', () => {
  it('feedback 页签在 annotate、compare 下都有;离开 compare 时页签留在 feedback', async () => {
    const { view, ann } = await setup()
    const w = mount(AnnotationSidebar)
    const tabs = () => w.findAll('[role="tab"]').map(t => t.text())
    expect(tabs()).toEqual(['selection', 'features', 'pattern', 'feedback'])
    await w.get('[data-testid="annotation-tab-feedback"]').trigger('click')
    expect(ann.tab).toBe('feedback')
    expect(w.find('[data-testid="annotation-page-feedback"] [data-testid="feedback-page"]').exists()).toBe(true)
    view.enterAnnotate()
    await nextTick()
    expect(tabs()).toEqual(['selection', 'features', 'pattern', 'feedback'])
    expect(ann.tab).toBe('feedback')
    expect(w.find('[data-testid="feedback-page"]').exists()).toBe(true)
    w.unmount()
  })

  it('annotate 下不开股票也能看:翻到 feedback 页才去取状态,颜色档照出;点一行切进 compare 打开那只股票', async () => {
    const ann = useAnnotationStore()
    await ann.load()
    ann.setCurrentPattern('p')
    await useAppLinkStore().load()
    const view = useViewStore()
    const fb = useFeedbackStore()
    await settle()
    expect([view.mode, view.symbol]).toEqual(['annotate', null])
    expect(fake.statusCalls).toBe(0)                       // 停在 selection 页:列表用不着,不去后端现算
    const w = mount(AnnotationSidebar)
    await w.get('[data-testid="annotation-tab-feedback"]').trigger('click')
    await settle()
    expect(fake.statusCalls).toBe(1)
    const rows = w.findAll('[data-testid="feedback-row"]')
    expect(rows.map(r => [r.attributes('data-id'), r.attributes('data-tone')]))
      .toEqual([['f-pc-3', 'red'], ['f-pc-2', 'unsure'], ['f-pc-7', 'fixed'], ['f-pc-5', 'unsure'], ['f-pc-1', 'fixed']])
    await w.get('[data-testid="feedback-row"][data-id="f-pc-1"]').trigger('click')
    expect([view.mode, view.symbol]).toEqual(['compare', 'BBB'])
    expect(fb.selectedId).toBe('f-pc-1')
    w.unmount()
  })
})

describe('页内容', () => {
  it('当前 pattern 用户挑的跨股票全列;朱红、不买了却挂着标签的、其余排序;颜色档、状态、node / 理由;接口给了标签的行照挂', async () => {
    await setup()
    const w = mount(FeedbackPage)
    await settle()
    const rows = w.findAll('[data-testid="feedback-row"]')
    expect(rows.map(r => r.attributes('data-id'))).toEqual(['f-pc-3', 'f-pc-2', 'f-pc-7', 'f-pc-5', 'f-pc-1'])
    // 三档:朱红 = 还在买;浅蓝 = 改好了(不买了没挂标签、定义改过);浅黄 = 说不准(不买了却挂着标签、状态读不到)
    expect(rows.map(r => r.attributes('data-tone'))).toEqual(['red', 'unsure', 'fixed', 'unsure', 'fixed'])
    expect(rows[0].classes()).toContain('red')
    expect(rows[2].classes()).toContain('fixed')
    expect(rows[1].classes()).toContain('unsure')
    // 都不和谁共享:一处一组,结构相同(组头写 node 与理由,下面一行写这一处)
    const groups = w.findAll('[data-testid="feedback-group"]')
    expect(groups.map(g => [g.attributes('data-key'), g.attributes('data-places')]))
      .toEqual([['f-pc-3', '1'], ['f-pc-2', '1'], ['f-pc-7', '1'], ['f-pc-5', '1'], ['f-pc-1', '1']])
    const head = (i: number, id: string) => groups[i].findAll(`[data-testid="${id}"]`).map(x => x.text())
    expect(head(0, 'feedback-row-node')).toEqual([])
    expect(head(0, 'feedback-row-nodes-none')).toEqual(['none'])                  // 一个 node 都没点:灰字 none
    expect(groups[0].get('[data-testid="feedback-row-nodes-none"]').classes()).toContain('ann-nil')
    expect(groups[0].get('[data-testid="feedback-row-nodes-none"]').attributes('title')).toBe('not on any one node, or not said')
    expect(head(0, 'feedback-row-note')).toEqual(['why f-pc-3'])
    expect(head(0, 'feedback-group-places')).toEqual(['places 1'])
    expect(head(0, 'feedback-group-matched')).toEqual(['matched 1'])
    expect(head(1, 'feedback-row-node')).toEqual(['plateau', 'step'])
    expect(head(1, 'feedback-row-nodes-none')).toEqual([])
    expect(head(1, 'feedback-row-note')).toEqual([])
    expect(head(1, 'feedback-group-matched')).toEqual(['matched 0'])
    const txt = (r: (typeof rows)[number], id: string) => r.findAll(`[data-testid="${id}"]`).map(x => x.text())
    expect(txt(rows[0], 'feedback-row-symbol')).toEqual(['AAA'])
    expect(txt(rows[0], 'feedback-row-range')).toEqual(['2025-01-03 – 2025-01-07'])
    expect(txt(rows[0], 'feedback-row-status')).toEqual(['matched'])
    expect(txt(rows[0], 'feedback-row-tag')).toEqual(['not_worth'])
    expect(txt(rows[0], 'feedback-row-note')).toEqual([])                         // 内容写在组头,不在每处那一行
    expect(txt(rows[1], 'feedback-row-range')).toEqual(['2025-01-02'])            // point:一天
    expect(txt(rows[1], 'feedback-row-status')).toEqual(['unmatched'])
    expect(txt(rows[1], 'feedback-row-tag')).toEqual(['unhandled'])
    // 标签的悬停逐个取值写意思
    expect(rows[1].get('[data-testid="feedback-row-tag"]').attributes('title')).toBe('the session has not dealt with this feedback yet')
    expect(rows[0].get('[data-testid="feedback-row-tag"]').attributes('title')).toContain('not be worth adding')
    // 定义改过:matched 了也不红、算改好了(浅蓝),标签说明为什么不红
    expect(txt(rows[2], 'feedback-row-status')).toEqual(['matched'])
    expect(txt(rows[2], 'feedback-row-tag')).toEqual(['redefined'])
    expect(txt(rows[3], 'feedback-row-status')).toEqual(['null'])                 // 读不到行情
    expect(rows[3].get('[data-testid="feedback-row-status"]').attributes('title')).toBe('no bars')
    expect(txt(rows[4], 'feedback-row-status')).toEqual(['unmatched'])
    expect(txt(rows[4], 'feedback-row-tag')).toEqual([])                          // 接口没给标签的行不挂
    expect(rows.every(r => r.find('[data-testid="feedback-row-delete"]').exists())).toBe(true)
    expect(w.find('[data-testid="feedback-session-problem"]').exists()).toBe(false)
    // 以前存下的记录上的 answer 不留痕:没有答案的 testid,整页没有这几个字
    expect(w.find('[data-testid="feedback-row-answer"]').exists()).toBe(false)
    expect(w.text()).not.toMatch(/off_pattern|\bneg\b|answer|dag|undefined/)
    w.unmount()
  })

  it('按 issue 分组:共享的几处在一组(跨股票),组头写处数与其中 app 还在买的处数;有朱红的组在前、其次有不买了却挂着标签的', async () => {
    const charts = fake.read.state.charts
    // f-pc-1(BBB,unmatched)与 f-pc-5(AAA,状态读不到)、再加一条 f-pc-8(AAA,matched、朱红)共享 i-pc-1
    charts[0].feedback[0] = { ...charts[0].feedback[0], note: '共用的理由', issue: 'i-pc-1' }
    charts[1].feedback[2] = { ...charts[1].feedback[2], note: '共用的理由', issue: 'i-pc-1' }
    charts[1].feedback.push(fbRec('f-pc-8', '2025-01-08', '2025-01-08', { target: 'point', note: '共用的理由', issue: 'i-pc-1' }))
    fake.answer.items.push(item('f-pc-8', 'matched', true))
    const { fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    const groups = w.findAll('[data-testid="feedback-group"]')
    // 朱红的组(f-pc-3 单独;i-pc-1 里有 f-pc-8)在前,同档按组里排第一的那处(AAA 2025-01-03 先于 AAA 2025-01-08);再不买了却挂着标签的;其余
    expect(groups.map(g => [g.attributes('data-key'), g.attributes('data-places')]))
      .toEqual([['f-pc-3', '1'], ['i-pc-1', '3'], ['f-pc-2', '1'], ['f-pc-7', '1']])
    const g = groups[1]
    expect(g.findAll('[data-testid="feedback-row"]').map(r => [r.attributes('data-id'), r.attributes('data-tone')]))
      .toEqual([['f-pc-8', 'red'], ['f-pc-5', 'unsure'], ['f-pc-1', 'fixed']])   // 组内:朱红在前,其余按股票、日期
    expect(g.findAll('[data-testid="feedback-row-symbol"]').map(x => x.text())).toEqual(['AAA', 'AAA', 'BBB'])
    expect(g.findAll('[data-testid="feedback-row-note"]').map(x => x.text())).toEqual(['共用的理由'])   // 内容只写一次
    expect(g.get('[data-testid="feedback-group-places"]').attributes('title')).toBe('places sharing this issue (same note and nodes)')
    expect(g.get('[data-testid="feedback-group-places"]').text()).toBe('places 3')
    expect(g.get('[data-testid="feedback-group-matched"]').text()).toBe('matched 1')
    expect(g.findAll('[data-testid="feedback-row-edit"]')).toHaveLength(3)
    // 行上 delete 只删这一处:组还在,少一处
    await g.get('[data-testid="feedback-row"][data-id="f-pc-5"] [data-testid="feedback-row-delete"]').trigger('click')
    await settle()
    expect(fake.batches).toEqual([[{ kind: 'feedback', id: 'f-pc-5', base: null, value: null }]])
    const g2 = w.get('[data-testid="feedback-group"][data-key="i-pc-1"]')
    expect(g2.attributes('data-places')).toBe('2')
    expect(g2.findAll('[data-testid="feedback-row"]').map(r => r.attributes('data-id'))).toEqual(['f-pc-8', 'f-pc-1'])
    // 点组里的一处:照旧跳过去并选中那一处(只那一行加框)
    await g2.get('[data-testid="feedback-row"][data-id="f-pc-1"]').trigger('click')
    expect(fb.selectedId).toBe('f-pc-1')
    await nextTick()
    expect(w.findAll('[data-testid="feedback-row"].on').map(r => r.attributes('data-id'))).toEqual(['f-pc-1'])
    w.unmount()
  })

  it('unjudged(同一次形状上还在买你没评过的日子):行底浅黄、状态写 unjudged、不挂标签;组头分开数 matched 与 unjudged;排在朱红之后', async () => {
    const charts = fake.read.state.charts
    // f-pc-3(AAA,matched、朱红)与 f-pc-8(AAA,unjudged)共享 i-pc-2;f-pc-9(BBB,unjudged)自成一组
    charts[1].feedback[0] = { ...charts[1].feedback[0], issue: 'i-pc-2' }
    charts[1].feedback.push(fbRec('f-pc-8', '2025-01-11', '2025-01-11', { target: 'point', note: 'why f-pc-3', issue: 'i-pc-2' }))
    charts[0].feedback.push(fbRec('f-pc-9', '2025-01-12', '2025-01-12', { target: 'point', answer: undefined }))
    fake.answer.items.push(item('f-pc-8', 'unjudged', false), item('f-pc-9', 'unjudged', false))
    await setup()
    const w = mount(FeedbackPage)
    await settle()
    const groups = w.findAll('[data-testid="feedback-group"]')
    // 有朱红的组在前;其次有 unjudged 或不买了却挂着标签的(同档按组里排第一的那处:BBB 01-02 先于 BBB 01-12);其余
    expect(groups.map(g => g.attributes('data-key'))).toEqual(['i-pc-2', 'f-pc-2', 'f-pc-9', 'f-pc-7', 'f-pc-5', 'f-pc-1'])
    const shared = groups[0]
    expect(shared.findAll('[data-testid="feedback-row"]').map(r => [r.attributes('data-id'), r.attributes('data-tone')]))
      .toEqual([['f-pc-3', 'red'], ['f-pc-8', 'unjudged']])
    // 分开数:只剩 unjudged 的组不会显示成 0 处还在买、像是清了
    expect(shared.get('[data-testid="feedback-group-matched"]').text()).toBe('matched 1')
    expect(shared.get('[data-testid="feedback-group-unjudged"]').text()).toBe('unjudged 1')
    expect(shared.get('[data-testid="feedback-group-unjudged"]').attributes('title')).toContain('not judged yet')
    const alone = groups[2]
    expect(alone.get('[data-testid="feedback-group-matched"]').text()).toBe('matched 0')
    expect(alone.get('[data-testid="feedback-group-unjudged"]').text()).toBe('unjudged 1')
    const row = alone.get('[data-testid="feedback-row"]')
    expect(row.attributes('data-tone')).toBe('unjudged')
    expect(row.classes()).toContain('unjudged')
    expect(row.get('[data-testid="feedback-row-status"]').text()).toBe('unjudged')
    expect(row.find('[data-testid="feedback-row-tag"]').exists()).toBe(false)
    w.unmount()
  })

  it('按原子分组:一处两个原子进两组,还红着的那处两组都算进 matched;组头写 atom / line 与这一组的字;没写字的一行写 none;旧形状照旧', async () => {
    const charts = fake.read.state.charts
    const lines = (ls: any[]) => ({ lines: ls, note: ls.map(l => l.body.map((e: any) => (typeof e === 'string' ? e : e.atom)).join('')).join('\n') })
    // f-pc-3(AAA,matched、朱红):两行各一个原子;f-pc-1(BBB,unmatched):原子「持续放量」挂在别的 node 上;
    // f-pc-5(AAA,状态读不到):共享 i-pc-4 的一行没有原子,另一行只挂行首、没写字
    charts[1].feedback[0] = { ...charts[1].feedback[0], ...lines([
      { body: [{ atom: '持续放量' }], nodes: [{ node: 'step', seen: [], ver: 'v1' }] },
      { body: ['又', { atom: '回吐过半' }] }]) }
    charts[0].feedback[0] = { ...charts[0].feedback[0], ...lines([
      { body: ['平台上', { atom: '持续放量' }], nodes: [{ node: 'plateau', seen: [], ver: 'v1' }] }]) }
    charts[1].feedback[2] = { ...charts[1].feedback[2], ...lines([
      { body: ['阶跃太短'], issue: 'i-pc-4' }, { body: [], nodes: [{ node: 'plateau', seen: [], ver: 'v1' }] }]) }
    const { fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    const groups = w.findAll('[data-testid="feedback-group"]')
    expect(groups.map(g => [g.attributes('data-key'), g.attributes('data-places')])).toEqual([
      ['atom:持续放量', '2'], ['atom:回吐过半', '1'],                   // 有朱红的组在前:f-pc-3 在两组里,两组都靠它排前
      ['f-pc-2', '1'], ['f-pc-7', '1'], ['i-pc-4', '1'], ['f-pc-5/2', '1']])
    const head = (key: string) => {
      const g = w.get(`[data-testid="feedback-group"][data-key="${key}"]`)
      const one = (id: string) => g.findAll(`[data-testid="${id}"]`).map(x => x.text())
      return { kind: one('feedback-group-kind'), text: one('feedback-group-text'), none: one('feedback-group-text-none'),
               nodes: one('feedback-row-node'), note: one('feedback-row-note'),
               counts: [...one('feedback-group-places'), ...one('feedback-group-matched'), ...one('feedback-group-unjudged')],
               rows: g.findAll('[data-testid="feedback-row"]').map(r => [r.attributes('data-id'), r.attributes('data-tone')]) }
    }
    // 原子组:组头写 atom 与原子的字(浅灰底),不写 node(行首各处各管各的);计数按处:还红着的那处两组都算
    expect(head('atom:持续放量')).toEqual({ kind: ['atom'], text: ['持续放量'], none: [], nodes: [], note: [],
      counts: ['places 2', 'matched 1', 'unjudged 0'], rows: [['f-pc-3', 'red'], ['f-pc-1', 'fixed']] })
    expect(head('atom:回吐过半')).toMatchObject({ kind: ['atom'], text: ['回吐过半'],
      counts: ['places 1', 'matched 1', 'unjudged 0'], rows: [['f-pc-3', 'red']] })
    // 按行成的组:共享的一行按共享标识;只挂行首、没写字的一行写灰字 none
    expect(head('i-pc-4')).toMatchObject({ kind: ['line'], text: ['阶跃太短'], none: [], rows: [['f-pc-5', 'unsure']] })
    expect(head('f-pc-5/2')).toMatchObject({ kind: ['line'], text: [], none: ['none'] })
    // 旧形状的组照旧写点出的 node 与 note,不写种类标记
    expect(head('f-pc-2')).toMatchObject({ kind: [], nodes: ['plateau', 'step'], note: [] })
    const g = w.get('[data-testid="feedback-group"][data-key="atom:持续放量"]')
    expect(g.get('[data-testid="feedback-group-text"]').classes()).toContain('ann-biz')
    expect(g.get('[data-testid="feedback-group-kind"]').classes()).toContain('ann-k')
    expect(g.get('[data-testid="feedback-group-kind"]').attributes('title')).toContain('whatever node')
    expect(g.get('[data-testid="feedback-group-places"]').attributes('title')).toBe('places using this 原子')
    expect(g.get('[data-testid="feedback-group-matched"]').attributes('title')).toContain('every group it is in')
    expect(w.get('[data-testid="feedback-group"][data-key="i-pc-4"] [data-testid="feedback-group-places"]').attributes('title'))
      .toBe('places sharing this line')
    expect(w.get('[data-testid="feedback-group"][data-key="f-pc-5/2"] [data-testid="feedback-group-text-none"]').classes())
      .toContain('ann-nil')
    // 一处在两组里:两组各有它的一行;点任一行照旧选中它,两行都加框
    await w.get('[data-testid="feedback-group"][data-key="atom:回吐过半"] [data-testid="feedback-row"]').trigger('click')
    expect(fb.selectedId).toBe('f-pc-3')
    await nextTick()
    expect(w.findAll('[data-testid="feedback-row"].on').map(r => r.attributes('data-id'))).toEqual(['f-pc-3', 'f-pc-3'])
    w.unmount()
  })

  it('页头:会话段有问题时一行 session ledger(悬停写全);状态正在取时 loading;没有反馈时 empty', async () => {
    fake.mappings = [{ app: 'app1', pattern: 'p', features: {}, problem: null, session: null,
                       session_problem: 'session.tags has unknown tags: wat' }]
    const { fb, ann } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    const head = w.get('[data-testid="feedback-session-problem"]')
    expect(head.text()).toBe('session ledger: session.tags has unknown tags: wat')
    expect(head.attributes('title')).toBe('session.tags has unknown tags: wat')
    fb.loading = true
    await nextTick()
    expect(w.find('[data-testid="feedback-loading"]').exists()).toBe(true)
    fb.loading = false
    ann.setCurrentPattern('q')
    await settle()
    expect(w.findAll('[data-testid="feedback-row"]').map(r => r.attributes('data-id'))).toEqual(['f-pc-4'])
    ann.setCurrentPattern(null)
    await nextTick()
    expect(w.find('[data-testid="feedback-empty"]').exists()).toBe(true)
    w.unmount()
  })

  it('悬停两版:会话段问题、没有 app 的原因读后端的 _bi,切到 zh 换成中文版;页上固定说明同样切换', async () => {
    fake.mappings = [{ app: 'app1', pattern: 'p', features: {}, problem: null, session: null,
                       session_problem: 'session.tags has unknown tags: wat',
                       session_problem_bi: { en: 'session.tags has unknown tags: wat',
                                             zh: 'session.tags 里有不认识的原因标签：wat' } }]
    fake.answer = { app: null, app_ver: null, items: [], reason: 'no app is mapped to pattern p',
                    reason_bi: { en: 'no app is mapped to pattern p', zh: '没有哪个 app 的 mapping 写了 pattern p' } }
    await setup()
    const w = mount(FeedbackPage)
    await settle()
    const head = w.get('[data-testid="feedback-session-problem"]')
    const noApp = w.get('[data-testid="feedback-no-app"]')
    const edit = w.get('[data-testid="feedback-row-edit"]')
    expect(head.attributes('title')).toBe('session.tags has unknown tags: wat')
    expect(noApp.attributes('title')).toBe('no app is mapped to pattern p')
    try {
      tipLang.value = 'zh'
      await nextTick()
      expect(head.text()).toBe('session ledger: session.tags has unknown tags: wat')     // 可见文字不随悬停语言变
      expect(head.attributes('title')).toBe('session.tags 里有不认识的原因标签：wat')
      expect(noApp.attributes('title')).toBe('没有哪个 app 的 mapping 写了 pattern p')
      expect(edit.attributes('title')).toBe('在图上打开这条 feedback 的面板')
    } finally {
      tipLang.value = 'en'
    }
    w.unmount()
  })
})

describe('点一行与删除', () => {
  it('点一行:compare 里打开那只股票,图窗包住那段日期,选中那条', async () => {
    const { view, fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    await w.get('[data-testid="feedback-row"][data-id="f-pc-1"]').trigger('click')
    expect(view.mode).toBe('compare')
    expect(view.symbol).toBe('BBB')
    expect(view.viewWindow).toEqual(rangeLinkWindow('2025-01-06', '2025-01-08'))
    expect(fb.selectedId).toBe('f-pc-1')
    await nextTick()
    expect(w.get('[data-testid="feedback-row"][data-id="f-pc-1"]').classes()).toContain('on')
    w.unmount()
  })

  it('同一只股票上点一行:不换股票,图窗照样挪过去', async () => {
    const { view } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    await w.get('[data-testid="feedback-row"][data-id="f-pc-3"]').trigger('click')
    expect([view.mode, view.symbol]).toEqual(['compare', 'AAA'])
    expect(view.viewWindow).toEqual(rangeLinkWindow('2025-01-03', '2025-01-07'))
    w.unmount()
  })

  it('行上 edit(在 delete 左边):同点一行落过去并选中;落下之后才请图表在那条记号旁打开面板', async () => {
    const { view, fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    const row = w.get('[data-testid="feedback-row"][data-id="f-pc-1"]')
    const btns = row.findAll('button')
    expect(btns.map(b => b.attributes('data-testid'))).toEqual(['feedback-row-edit', 'feedback-row-delete'])
    expect(btns[0].text()).toBe('edit')
    expect(btns[0].attributes('title')).toBe("open this feedback's panel on the chart")
    await btns[0].trigger('click')
    expect([view.mode, view.symbol]).toEqual(['compare', 'BBB'])
    expect(view.viewWindow).toEqual(rangeLinkWindow('2025-01-06', '2025-01-08'))
    expect(fb.selectedId).toBe('f-pc-1')
    await settle()
    expect(fb.editRequest).toBeNull()                       // 图还没落定:不提
    // 这张图的 K 线重读完、默认聚焦来问:落下那天,这时才提
    view.barDates = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08']
    expect(useLandingStore().claim()).toBe(true)
    expect(fb.editRequest).toBe('f-pc-1')
    expect(fb.selectedId).toBe('f-pc-1')
    expect(fake.batches).toEqual([])
    w.unmount()
  })

  it('点一行不提 edit 的请求(只跳过去并选中)', async () => {
    const { view, fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    await w.get('[data-testid="feedback-row"][data-id="f-pc-1"]').trigger('click')
    view.barDates = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08']
    expect(useLandingStore().claim()).toBe(true)
    expect(fb.editRequest).toBeNull()
    w.unmount()
  })

  it('组头的排法:第一行 node 小标签(没点写 none)与处数,第二行理由;以前存下的 answer、dag 不留痕', async () => {
    const charts = fake.read.state.charts
    charts[0].feedback[1] = { ...charts[0].feedback[1], note: '缺一段回踩', dag: true }      // f-pc-2:off_pattern、plateau、step + dag
    charts[1].feedback[0] = { ...charts[1].feedback[0], answer: 'off_pattern', dag: true }  // f-pc-3:off_pattern、只有 dag
    await setup()
    const w = mount(FeedbackPage)
    await settle()
    const row = (id: string) => w.get(`[data-testid="feedback-group"][data-key="${id}"]`)
    const head = (id: string) => row(id).findAll('.fb-ghead span[data-testid]').map(x => [x.attributes('data-testid'), x.text()])
    expect(head('f-pc-2')).toEqual([
      ['feedback-row-node', 'plateau'], ['feedback-row-node', 'step'],
      ['feedback-group-places', 'places 1'], ['feedback-group-matched', 'matched 0'],
      ['feedback-group-unjudged', 'unjudged 0'], ['feedback-row-note', '缺一段回踩']])
    expect(head('f-pc-3')).toEqual([
      ['feedback-row-nodes-none', 'none'], ['feedback-group-places', 'places 1'], ['feedback-group-matched', 'matched 1'],
      ['feedback-group-unjudged', 'unjudged 0'], ['feedback-row-note', 'why f-pc-3']])
    // 以前存下的「点了 node、没写理由」:只有第一行
    expect(head('f-pc-7')).toEqual([
      ['feedback-row-node', 'step'], ['feedback-group-places', 'places 1'], ['feedback-group-matched', 'matched 1'],
      ['feedback-group-unjudged', 'unjudged 0']])
    // 界面现在写出的不带 answer 的一条:同一种排法
    expect(head('f-pc-1')).toEqual([
      ['feedback-row-nodes-none', 'none'], ['feedback-group-places', 'places 1'], ['feedback-group-matched', 'matched 0'],
      ['feedback-group-unjudged', 'unjudged 0'], ['feedback-row-note', 'why f-pc-1']])
    expect(w.find('[data-testid="feedback-row-dag"]').exists()).toBe(false)
    expect(w.find('[data-testid="feedback-row-answer"]').exists()).toBe(false)
    expect(w.text()).not.toMatch(/off_pattern|\bneg\b|answer|dag|undefined/)
    w.unmount()
  })

  it('行上 delete:删掉那条(一批里一条删除),不跳图;选中的是它就清掉', async () => {
    const { view, fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    fb.select('f-pc-1')
    await w.get('[data-testid="feedback-row"][data-id="f-pc-1"] [data-testid="feedback-row-delete"]').trigger('click')
    await settle()
    expect(fake.batches).toEqual([[{ kind: 'feedback', id: 'f-pc-1', base: null, value: null }]])
    expect(view.symbol).toBe('AAA')
    expect(fb.selectedId).toBeNull()
    expect(w.findAll('[data-testid="feedback-row"]').map(r => r.attributes('data-id'))).not.toContain('f-pc-1')
    w.unmount()
  })
})

describe('all to text', () => {
  const X = '持续放量'
  const lines = (ls: any[]) => ({ lines: ls, note: ls.map(l => l.body.map((e: any) => (typeof e === 'string' ? e : e.atom)).join('')).join('\n') })
  /** 原子 X 用在:当前 pattern p 的 f-pc-1(BBB)、f-pc-3(AAA,两行,第二行还有原子「回吐过半」)、BBB 的一个样本、
   *  pattern q 的 f-pc-4、盲看标记 f-pc-6;f-pc-5 只用「回吐过半」。features 为 true 时两个说法都已有特征记录
   *  (补建过的状态:X 是 w-pc-7、回吐过半是 w-pc-8),为 false 时都还没有(新版第一次保存之前)。 */
  function seedAtoms(features = true) {
    if (features) fake.read.state.features = [{ id: 'w-pc-7', name: X }, { id: 'w-pc-8', name: '回吐过半' }]
    const [bbb, aaa] = fake.read.state.charts
    const answerless = (f: any) => { const { answer: _a, ...rest } = f; return rest }
    bbb.feedback[0] = { ...bbb.feedback[0], ...lines([{ body: ['平台上', { atom: X }] }]) }
    bbb.samples = [{ id: 's-pc-8', date: '2025-01-03', pattern: 'p', judgment: 'pos', members: [],
                     ...lines([{ body: ['回踩', { atom: X }] }]) }]
    aaa.feedback[0] = { ...answerless(aaa.feedback[0]), ...lines([{ body: [{ atom: X }] }, { body: ['又', { atom: '回吐过半' }] }]) }
    aaa.feedback[1] = { ...answerless(aaa.feedback[1]), ...lines([{ body: [{ atom: X }] }]) }
    aaa.feedback[2] = { ...aaa.feedback[2], ...lines([{ body: [{ atom: '回吐过半' }] }]) }
    aaa.feedback[3] = { ...aaa.feedback[3], ...lines([{ body: [{ atom: X }] }]) }
  }
  const group = (w: any, key: string) => w.find(`[data-testid="feedback-group"][data-key="${key}"]`)
  const atomsIn = (r: AnnRead, id: string) => r.state.charts.flatMap(c => [...(c.feedback ?? []), ...c.samples])
    .find(x => x.id === id)!.lines!.flatMap(l => l.body.filter(e => typeof e !== 'string').map((e: any) => e.atom))

  const featureOf = (r: AnnRead, id: string) => r.state.features.find(f => f.id === id)

  it('只在原子组的组头;点了出确认行,分四类数;confirm 一批存完(连同关掉它那个特征的自动匹配),盲看标记不动,这一组没了;提示条可撤,撤时开关一起恢复', async () => {
    seedAtoms()
    const { ann } = await setup()
    const w = mount(FeedbackPage)
    const n = mount(AnnotationNotices)
    await settle()
    expect(w.findAll('[data-testid="feedback-group-to-text"]').length).toBe(2)          // 两个原子组,别的组没有
    expect(group(w, 'f-pc-2').find('[data-testid="feedback-group-to-text"]').exists()).toBe(false)
    const btn = group(w, `atom:${X}`).get('[data-testid="feedback-group-to-text"]')
    expect(btn.text()).toBe('all to text')
    expect(btn.attributes('disabled')).toBeUndefined()
    expect(btn.attributes('title')).toContain('every place that uses it')
    await btn.trigger('click')
    const row = group(w, `atom:${X}`).get('[data-testid="feedback-to-text-confirm"]')
    expect(['group', 'samples', 'other', 'blind'].map(k => row.get(`[data-testid="feedback-to-text-${k}"]`).text()))
      .toEqual(['group 2', 'samples 1', 'other_patterns 1', 'blind_kept 1'])
    expect(row.get('[data-testid="feedback-to-text-auto-match"]').text()).toBe('auto_match → false')
    expect(fake.batches).toEqual([])
    // cancel 收起、不存
    await row.get('[data-testid="feedback-to-text-cancel"]').trigger('click')
    expect(w.find('[data-testid="feedback-to-text-confirm"]').exists()).toBe(false)
    await btn.trigger('click')
    await group(w, `atom:${X}`).get('[data-testid="feedback-to-text-confirm-btn"]').trigger('click')
    await settle()
    expect(fake.batches.length).toBe(1)
    expect(fake.batches[0].map((o: AnnOp) => o.id).sort()).toEqual(['f-pc-1', 'f-pc-3', 'f-pc-4', 's-pc-8', 'w-pc-7'])
    expect(fake.batches[0].find((o: AnnOp) => o.id === 'w-pc-7').value).toEqual({ id: 'w-pc-7', name: X, auto_match: false })
    const after = fake.read as AnnRead
    expect(featureOf(after, 'w-pc-8')).toEqual({ id: 'w-pc-8', name: '回吐过半' })          // 别的特征不动
    for (const id of ['f-pc-1', 'f-pc-3', 'f-pc-4', 's-pc-8']) expect(atomsIn(after, id)).not.toContain(X)
    expect(atomsIn(after, 'f-pc-3')).toEqual(['回吐过半'])                              // 别的原子照旧
    expect(atomsIn(after, 'f-pc-6')).toEqual([X])                                    // 盲看标记照原样
    expect(after.state.charts.flatMap(c => c.feedback ?? []).find(f => f.id === 'f-pc-3')!.note)
      .toBe(`${X}\n又回吐过半`)                                                      // 字不动
    expect(group(w, `atom:${X}`).exists()).toBe(false)
    expect(group(w, 'atom:回吐过半').exists()).toBe(true)
    // 提示条:to text、原子的字、改了几处;undo 另写一批换回,这一组回来
    const note = n.get('[data-testid="notice-to-text"]')
    expect(note.get('[data-testid="notice-to-text-atom"]').text()).toBe(X)
    expect(note.text()).toContain('places 4')
    expect(note.get('[data-testid="notice-to-text-auto-match"]').text()).toBe('auto_match: false')
    await note.get('[data-testid="notice-to-text-undo"]').trigger('click')
    await settle()
    expect(fake.batches.length).toBe(2)
    for (const id of ['f-pc-1', 'f-pc-3', 'f-pc-4', 's-pc-8']) expect(atomsIn(fake.read, id)).toContain(X)
    expect(featureOf(fake.read, 'w-pc-7')).toEqual({ id: 'w-pc-7', name: X })               // 自动匹配一起重新打开
    expect(n.find('[data-testid="notice-to-text"]').exists()).toBe(false)
    expect(group(w, `atom:${X}`).exists()).toBe(true)
    expect(ann.lastToText).toBeNull()
    w.unmount()
    n.unmount()
  })

  it('还没有特征记录时(新版第一次保存之前):同一批连同关着的开关建一条;别的说法照常补建;撤销时重新打开', async () => {
    seedAtoms(false)
    const { ann } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    ann.atomToText(X)
    await settle()
    expect(fake.batches.length).toBe(1)
    const fs = fake.batches[0].filter((o: AnnOp) => o.kind === 'feature').map((o: AnnOp) => o.value)
    expect(fs).toEqual([{ id: 'w-pc-10', name: X, auto_match: false }, { id: 'w-pc-11', name: '回吐过半' }])
    ann.undoToText()
    await settle()
    expect(featureOf(fake.read, 'w-pc-10')).toEqual({ id: 'w-pc-10', name: X })
    expect(fake.read.state.features.length).toBe(2)                                     // 不再另建
    w.unmount()
  })

  it('自动匹配关着的特征又被亲手标了:组头下一行 auto_match: false,点了重新打开(同名的两条一起开)', async () => {
    seedAtoms()
    fake.read.state.features = [{ id: 'w-pc-7', name: X, auto_match: false }, { id: 'w-upc-7', name: X, auto_match: false },
                                { id: 'w-pc-8', name: '回吐过半' }]
    const { ann } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    expect(group(w, 'atom:回吐过半').find('[data-testid="feedback-group-auto-match"]').exists()).toBe(false)
    const btn = group(w, `atom:${X}`).get('[data-testid="feedback-group-auto-match"]')
    expect(btn.text()).toBe('auto_match: false')
    expect(btn.attributes('title')).toContain('count only where you marked them by hand')
    // 已经关着时,all to text 的确认行不写 auto_match → false
    await group(w, `atom:${X}`).get('[data-testid="feedback-group-to-text"]').trigger('click')
    expect(group(w, `atom:${X}`).get('[data-testid="feedback-to-text-confirm"]')
      .find('[data-testid="feedback-to-text-auto-match"]').exists()).toBe(false)
    await btn.trigger('click')
    await ann.flushed()
    await settle()
    expect(fake.batches.length).toBe(1)
    expect(fake.read.state.features.map((f: any) => f.auto_match ?? true)).toEqual([true, true, true])
    expect(group(w, `atom:${X}`).find('[data-testid="feedback-group-auto-match"]').exists()).toBe(false)
    w.unmount()
  })

  it('ok 之后撤不了;再删一条换成那次删除', async () => {
    seedAtoms()
    const { ann } = await setup()
    const w = mount(FeedbackPage)
    const n = mount(AnnotationNotices)
    await settle()
    ann.atomToText(X)
    await settle()
    await n.get('[data-testid="notice-to-text-ok"]').trigger('click')
    expect(n.find('[data-testid="notice-to-text"]').exists()).toBe(false)
    ann.atomToText('回吐过半')
    await settle()
    expect(n.find('[data-testid="notice-to-text"]').exists()).toBe(true)
    ann.deleteFeedback('f-pc-1')
    await settle()
    expect(n.find('[data-testid="notice-to-text"]').exists()).toBe(false)
    expect(n.find('[data-testid="notice-undo"]').exists()).toBe(true)
    w.unmount()
    n.unmount()
  })

  it('组头的 places(在 all to text 左边):打开这个原子的对照窗、窗取得焦点;面板开着照样点得了、不算点面板外', async () => {
    seedAtoms()
    const { fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    expect(w.findAll('[data-testid="feedback-group-peek"]').length).toBe(2)              // 只在原子组
    const head = group(w, `atom:${X}`)
    expect(head.get('.fb-ghead').findAll('button').map((b: any) => b.text())).toEqual(['▾', 'places', 'rename', 'all to text'])
    fb.panel = { symbol: 'AAA', lines: [{ text: '', nodes: [] }], cur: 0, cuts: [] } as any
    await settle()
    const btn = head.get('[data-testid="feedback-group-peek"]')
    expect(btn.attributes('disabled')).toBeUndefined()
    expect(btn.attributes('data-feedback-keep')).toBeDefined()
    const peek = useAtomPeekStore()
    await btn.trigger('click')
    expect(peek.atom).toBe(X)
    expect(peek.ids.length).toBe(5)                                                     // 同 all to text 的四类加盲看标记
    expect(peek.focusReq).toBe(1)
    w.unmount()
  })

  it('有面板开着没存时:按钮、confirm、撤销都点不了,悬停写先存或关掉哪一样', async () => {
    seedAtoms()
    const { ann, fb } = await setup()
    const w = mount(FeedbackPage)
    const n = mount(AnnotationNotices)
    await settle()
    const btn = () => group(w, `atom:${X}`).get('[data-testid="feedback-group-to-text"]')
    await btn().trigger('click')
    ann.atomToText('回吐过半')                                                        // 让提示条上有一行可撤
    await settle()
    fb.panel = { symbol: 'AAA', lines: [{ text: '', nodes: [] }], cur: 0, cuts: [] } as any   // 反馈面板开着
    await settle()
    expect(btn().attributes('disabled')).toBeDefined()
    expect(btn().attributes('title')).toBe('save or close first: the feedback panel '
      + '(its draft was taken from the words saved when it opened; changing them now would not match it)')
    expect(group(w, `atom:${X}`).get('[data-testid="feedback-to-text-confirm-btn"]').attributes('disabled')).toBeDefined()
    const undo = n.get('[data-testid="notice-to-text-undo"]')
    expect(undo.attributes('disabled')).toBeDefined()
    expect(undo.attributes('title')).toContain('the feedback panel')
    tipLang.value = 'zh'
    await nextTick()
    expect(btn().attributes('title')).toBe('先存或关掉：feedback 面板（它的草稿是按打开时存下的原话取的，这时改了原话就和它对不上）')
    tipLang.value = 'en'
    fb.panel = null
    await settle()
    expect(btn().attributes('disabled')).toBeUndefined()
    w.unmount()
    n.unmount()
  })

  it('选中的样本 note:有没存的改动时点不了;没改动的存完按存下的重开(草稿里不再带这个原子)', async () => {
    seedAtoms()
    const { ann } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    const note = useSampleNoteStore()
    ann.selectSample('s-pc-8', { keepTab: true })
    await settle()
    expect(note.draft!.lines[0].atoms).toEqual([{ s: 2, e: 6 }])
    note.draft!.lines = [{ ...note.draft!.lines[0], text: '回踩持续放量了' }]
    await settle()
    expect(note.dirty).toBe(true)
    const btn = () => group(w, `atom:${X}`).get('[data-testid="feedback-group-to-text"]')
    expect(btn().attributes('disabled')).toBeDefined()
    expect(btn().attributes('title')).toContain("the changes not saved in the selected sample's note")
    note.discard()
    await settle()
    expect(btn().attributes('disabled')).toBeUndefined()
    await btn().trigger('click')
    await group(w, `atom:${X}`).get('[data-testid="feedback-to-text-confirm-btn"]').trigger('click')
    await settle()
    expect(note.draft!.lines[0].atoms ?? []).toEqual([])
    expect(note.draft!.lines[0].text).toBe('回踩持续放量')
    expect(note.dirty).toBe(false)
    w.unmount()
  })

  it('收起的原子组:all to text 的确认行照常出现;选中的一处在两个原子组里,两组都描粗边、都不展开;小三角与页头按钮不关面板', async () => {
    seedAtoms()
    localStorage.clear()                                   // 回到初始:组都收起
    const { fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    const gx = () => group(w, `atom:${X}`), gy = () => group(w, 'atom:回吐过半')
    expect(gx().attributes('data-collapsed')).toBe('true')
    expect(w.findAll('[data-testid="feedback-row"]').length).toBe(0)
    await gx().get('[data-testid="feedback-group-to-text"]').trigger('click')
    expect(gx().find('[data-testid="feedback-to-text-confirm"]').exists()).toBe(true)
    expect(gx().attributes('data-collapsed')).toBe('true')
    await gx().get('[data-testid="feedback-to-text-cancel"]').trigger('click')
    fb.select('f-pc-3')                                    // 两行:原子 X 与「回吐过半」
    await settle()
    for (const g of [gx(), gy()]) {
      expect(g.attributes('data-collapsed')).toBe('true')
      expect(g.attributes('data-selected')).toBe('true')
      expect(g.classes()).toContain('on')
      expect(g.get('[data-testid="feedback-group-collapse"]').attributes('title'))
        .toBe('expand: show the places of this group; the selected feedback is in it (thick outline)')
    }
    expect(gx().get('[data-testid="feedback-group-collapse"]').attributes('data-feedback-keep')).toBeDefined()
    expect(w.get('[data-testid="feedback-collapse-all"]').attributes('data-feedback-keep')).toBeDefined()
    await gx().get('[data-testid="feedback-group-collapse"]').trigger('click')
    expect(gx().classes()).not.toContain('on')            // 展开了:由那一行自己描
    expect(gx().get('[data-testid="feedback-row"][data-id="f-pc-3"]').classes()).toContain('on')
    expect(gy().classes()).toContain('on')
    w.unmount()
  })
})

describe('收起与展开', () => {
  const groupsOf = (w: any) => w.findAll('[data-testid="feedback-group"]')
  const rowsOf = (w: any) => w.findAll('[data-testid="feedback-row"]')
  const all = (w: any) => w.get('[data-testid="feedback-collapse-all"]')
  beforeEach(() => { localStorage.clear() })               // 回到初始:组都收起

  it('初始都收起:只留组头(字、三个计数照常),各处的行不在;小三角点开一组、再点收起,只动这一组', async () => {
    await setup()
    const w = mount(FeedbackPage)
    await settle()
    const n = groupsOf(w).length
    expect(n).toBeGreaterThan(1)
    expect(rowsOf(w).length).toBe(0)
    expect(groupsOf(w).every((g: any) => g.attributes('data-collapsed') === 'true')).toBe(true)
    expect(groupsOf(w).every((g: any) => g.find('[data-testid="feedback-group-places"]').exists()
      && g.find('[data-testid="feedback-group-matched"]').exists())).toBe(true)
    expect(w.findAll('[data-testid="feedback-row-note"]').length).toBeGreaterThan(0)      // 组头的理由照原样
    const g0 = () => groupsOf(w)[0]
    const tri = () => g0().get('[data-testid="feedback-group-collapse"]')
    expect(tri().text()).toBe('▸')
    expect(tri().attributes('title')).toBe('expand: show the places of this group')
    await tri().trigger('click')
    expect(g0().attributes('data-collapsed')).toBe('false')
    expect(tri().text()).toBe('▾')
    expect(g0().findAll('[data-testid="feedback-row"]').length).toBe(Number(g0().attributes('data-places')))
    expect(rowsOf(w).length).toBe(g0().findAll('[data-testid="feedback-row"]').length)
    await tri().trigger('click')
    expect(rowsOf(w).length).toBe(0)
    w.unmount()
  })

  it('页头按钮:expand all 全展、collapse all 全收;重新挂上(切页签回来)状态还在;悬停两版', async () => {
    await setup()
    let w = mount(FeedbackPage)
    await settle()
    expect(all(w).text()).toBe('expand all')
    await all(w).trigger('click')
    expect(all(w).text()).toBe('collapse all')
    expect(groupsOf(w).every((g: any) => g.attributes('data-collapsed') === 'false')).toBe(true)
    expect(rowsOf(w).length).toBe(5)                       // 当前 pattern 用户挑的 5 处(都是一处一组)
    await groupsOf(w)[1].get('[data-testid="feedback-group-collapse"]').trigger('click')
    const key = groupsOf(w)[1].attributes('data-key')
    w.unmount()
    w = mount(FeedbackPage)
    await settle()
    expect(w.get(`[data-testid="feedback-group"][data-key="${key}"]`).attributes('data-collapsed')).toBe('true')
    expect(rowsOf(w).length).toBe(4)
    expect(all(w).text()).toBe('collapse all')            // 还有展开的
    try {
      tipLang.value = 'zh'
      await nextTick()
      expect(all(w).attributes('title')).toBe('collapse all：把这个 pattern 的每一组都收起；以后新出现的组也先收起')
      expect(groupsOf(w)[0].get('[data-testid="feedback-group-collapse"]').attributes('title'))
        .toBe('收起：只留这一组的组头（记在这个浏览器里，各 pattern 分开记）')
    } finally { tipLang.value = 'en' }
    await all(w).trigger('click')
    expect(rowsOf(w).length).toBe(0)
    expect(all(w).text()).toBe('expand all')
    w.unmount()
  })

  it('选中的一处在收起的组里:不自动展开,整组描粗边;各 pattern 分开记', async () => {
    const { ann, fb } = await setup()
    const w = mount(FeedbackPage)
    await settle()
    fb.select('f-pc-1')
    await settle()
    expect(rowsOf(w).length).toBe(0)
    const marked = groupsOf(w).filter((g: any) => g.attributes('data-selected') === 'true')
    expect(marked.length).toBe(1)
    expect(marked[0].classes()).toContain('on')
    await marked[0].get('[data-testid="feedback-group-collapse"]').trigger('click')
    expect(w.get('[data-testid="feedback-row"][data-id="f-pc-1"]').classes()).toContain('on')
    const key = marked[0].attributes('data-key')
    ann.setCurrentPattern('q')
    await settle()
    expect(groupsOf(w).length).toBe(1)
    expect(groupsOf(w)[0].attributes('data-collapsed')).toBe('true')
    await groupsOf(w)[0].get('[data-testid="feedback-group-collapse"]').trigger('click')
    expect(rowsOf(w).map((r: any) => r.attributes('data-id'))).toEqual(['f-pc-4'])
    ann.setCurrentPattern('p')
    await settle()
    expect(groupsOf(w).filter((g: any) => g.attributes('data-collapsed') === 'false').map((g: any) => g.attributes('data-key')))
      .toEqual([key])
    w.unmount()
  })
})
