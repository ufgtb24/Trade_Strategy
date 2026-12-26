// 页面引导里随反馈做的部分(spec 6.14 G3、G4):
// - 特征定义格写之前就提示定义的锁(灰字占位与悬停:释义意思不改、条目可加减、单条不改字);
// - pattern 定义框悬停「定级照这句定」;样本的 judgment 与 delete 悬停写分流口诀;
// - 删样本:有只服务它的框才展开一行问(yes 一起删 / no 只删样本 / cancel 不删),没有就直接删;
// - 撤销那一行 deleted … undo:删框、删样本、删反馈后出现,点 undo 放回并消失。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead } from '../src/annotate/model'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[] }))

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
  }
})

import UndoRow from '../src/components/UndoRow.vue'
import BoxPanel from '../src/components/BoxPanel.vue'
import DefinitionField from '../src/components/DefinitionField.vue'
import FeaturesPanel from '../src/components/FeaturesPanel.vue'
import PatternPanel from '../src/components/PatternPanel.vue'
import SamplePanel from '../src/components/SamplePanel.vue'
import { tipLang } from '../src/i18n/tipText'
import { useAnnotationStore } from '../src/stores/annotation'

const TRIAGE = 'visible that day it should not buy → neg; not this pattern at all → move to unsorted or another pattern; '
  + 'bad data → delete'

// AAA:s-pc-5 的成员 b1、b2(b2 挂在 b1 上,两个都只服务它)、b3(也是 s-pc-6 的成员);s-pc-6 只有共用的 b3
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-9', name: '横盘' }, { id: 'w-pc-8', name: '放量' }],
      patterns: [{ name: 'p', definition: '台阶后的平台' }],
      charts: [{ symbol: 'AAA',
        boxes: [{ id: 'b-pc-1', feature: 'w-pc-9', start: '2025-01-06', end: '2025-01-10' },
                { id: 'b-pc-2', feature: null, start: '2025-01-07', end: '2025-01-09', attach: 'b-pc-1' },
                { id: 'b-pc-3', feature: null, start: '2025-01-13', end: '2025-01-17' }],
        samples: [{ id: 's-pc-5', date: '2025-02-10', pattern: 'p', judgment: 'pos', members: ['b-pc-1', 'b-pc-2', 'b-pc-3'] },
                  { id: 's-pc-6', date: '2025-02-12', pattern: 'p', judgment: 'pos', members: ['b-pc-3'] }],
        feedback: [{ id: 'f-pc-7', pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-20', end: '2025-01-24',
                     target: 'range', source: 'picked', answer: 'neg', note: '追高' }] }],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

const STUBS = { MemberChain: true, PatternPicker: true, SampleDiagnose: true, BoxName: true }

async function setup() {
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  return ann
}

const sampleIds = (ann: ReturnType<typeof useAnnotationStore>) => ann.state!.charts[0].samples.map(x => x.id)
const boxIds = (ann: ReturnType<typeof useAnnotationStore>) => ann.state!.charts[0].boxes.map(x => x.id)

beforeEach(() => {
  setActivePinia(createPinia())
  fake.read = annRead()
  fake.batches = []
  localStorage.clear()
})

describe('悬停与占位提示', () => {
  it('特征定义格:写之前就有灰字占位与悬停,先说它怎么来的、再说新锁(释义意思不改、条目可加减、单条不改字),旧的写下就不能改不见了', async () => {
    const ann = await setup()
    const w = mount(DefinitionField, { props: { feature: ann.state!.features[1] } })
    const area = w.get('[data-testid="definition-input"]')
    expect(area.attributes('placeholder')).toBe('gloss fixed · items add / delete · no reword')
    const tip = 'what: what counts as this 特征 and what does not\n'
      + 'origin: you write it here; or the skill drafts it from your own words and it goes in only after you press approve (those lines are then marked drafted, only to show where they came from)\n'
      + 'link: belongs to the 特征 (the class): all boxes with this name share it\n'
      + 'First line is the gloss: keep its meaning, or start a new 特征. '
      + 'Items can be added or deleted; to reword one, delete it and add it with a new number. '
      + 'The session sees every change next round'
    expect(area.attributes('title')).toBe(tip)
    expect(w.get('.ann-k').attributes('title')).toBe(tip)
    expect(w.html()).not.toContain('fixed once written')
    try {
      tipLang.value = 'zh'
      await nextTick()
      expect(area.attributes('title')).toBe('是什么：这个特征什么算、什么不算\n'
        + '怎么来的：你在这一格写；或 skill 照你的原话起草，你点 approve 才写进来（之后那几行标 drafted，只记来历）\n'
        + '对应：跟着特征（class）走，同名的框共用一份\n第一行是释义：意思不改，要改就另起一个特征。'
        + '条目可以加、可以删；要改某一条的字，就删掉它、用新编号再加一条。会话下一轮会看到每一处改动')
      expect(area.attributes('placeholder')).toBe('gloss fixed · items add / delete · no reword')   // 占位提示不随之切换
    } finally {
      tipLang.value = 'en'
    }
  })

  it('pattern 定义框:标签与框都悬停「定级照这句定」', async () => {
    await setup()
    const w = mount(PatternPanel, { global: { stubs: { CountButton: true, CountParts: true, FeatureBlockView: true,
                                                     PatternPicker: true, SampleCard: true } } })
    const tip = 'one sentence: what this pattern should catch; grading follows this sentence'
    expect(w.get('[data-testid="pattern-definition"]').attributes('title')).toBe(tip)
    expect(w.findAll('.ann-k').find(x => x.text() === 'definition')!.attributes('title')).toBe(tip)
  })

  it('样本页:judgment 标签与 delete 的悬停都带分流口诀;judgment 的先说它怎么来的', async () => {
    const ann = await setup()
    ann.selectSample('s-pc-5')
    const w = mount(SamplePanel, { global: { stubs: STUBS } })
    const judgment = w.findAll('.ann-k').find(x => x.text() === 'judgment')!.attributes('title')!
    expect(judgment.split('\n').map(l => l.split(': ')[0])).toEqual(['what', 'origin', 'link', 'pos'])
    expect(judgment).toContain("\npos: the pattern's app should buy on this date; ")
    expect(judgment.endsWith(TRIAGE)).toBe(true)
    const del = w.get('[data-testid="sample-delete"]').attributes('title')!
    expect(del).toBe(`delete this sample (asks first if some boxes serve only it); ${TRIAGE}`)
  })
})

describe('attrs 里「∪ 词」一行:源自哪只股票上的框、泛化到所有同名的框、值按框各判', () => {
  const kidBoxes = (sym: string) => ({ symbol: sym, samples: [], boxes: [
    { id: `b-${sym}-1`, feature: 'w-pc-9', start: '2025-01-06', end: '2025-01-17' },
    { id: `b-${sym}-2`, feature: 'w-pc-8', start: '2025-01-07', end: '2025-01-09' }] })
  const tipOn = async (...syms: string[]) => {
    fake.read.state.charts.push(...syms.map(kidBoxes))
    const ann = await setup()
    ann.selectBox('b-pc-1')
    const w = mount(BoxPanel)
    await flushPromises()
    return w
  }
  it('选中的框里没画,∪ 照样列出,悬停写明是从哪只股票来的;两版', async () => {
    const w = await tipOn('BBB')
    const row = w.get('[data-testid="kid-放量"]')
    expect(row.text()).toContain('null')
    expect(row.get('.ann-sym').attributes('title')).toContain('from an instance: on BBB a “放量” box belongs to a “横盘” box')
    try {
      tipLang.value = 'zh'
      await nextTick()
      expect(row.get('.ann-sym').attributes('title')).toBe('是什么：∪：有没有「放量」的框属于这个框（parent 那行的 ∩ 反过来，是这个框属于谁）\n'
        + '怎么来的：源自实例：BBB 上有「放量」的框属于「横盘」的框（日期整个落在它里面，或你在它的 parent 里点亮 ∩ 挂上的）。泛化到特征（class）：所有股票上「横盘」的框都列出这一行，不表示它们已经有\n'
        + '对应：有没有，每个框（实例）各判各的，在这里判不改别的框\n'
        + '有：在这个框里面画一个「放量」的框，变成 true；没变，是新画的归了别的框：选中新画的，在它的 parent 里点亮现在这个框的 ∩ · 没有：点 false · null：还没判\n'
        + '去掉 ∪：这里点不了；到 BBB 上把这样的「放量」框逐个选中，在它的 parent 里点灭 ∩（或删掉它），所有框上的 ∪ 就都没了；同名的框里有一个点过 true / false 的，就只去掉 ∪，这一行还留在所有框上，当普通属性')
      expect(w.findAll('.ann-k').find(e => e.text() === 'attrs')!.attributes('title')).toContain('只要一只股票上有一个，所有股票上同名的框就都列出它')
    } finally { tipLang.value = 'en' }
  })
  it('来自好几只的:列前三只,多的写总数', async () => {
    const w = await tipOn('BBB', 'CCC', 'DDD', 'EEE')
    const sym = w.get('[data-testid="kid-放量"] .ann-sym')
    expect(sym.attributes('title')).toContain('on BBB, CCC, DDD and 1 more a “放量” box belongs')
    try {
      tipLang.value = 'zh'
      await nextTick()
      expect(sym.attributes('title')).toContain('源自实例：BBB、CCC、DDD 等 4 只股票上有「放量」的框')
      expect(sym.attributes('title')).toContain('到那几只股票上把这样的「放量」框逐个选中')
    } finally { tipLang.value = 'en' }
  })
  it('说明里写的去掉 ∪ 照着做得到:同一只股票上两个,去掉一个还在、都去掉才没;有框点过 false 的,这一行在没点过的框上也留着', async () => {
    const two = kidBoxes('BBB')
    two.boxes.push({ id: 'b-BBB-3', feature: 'w-pc-8', start: '2025-01-13', end: '2025-01-14' },
                   { id: 'b-BBB-4', feature: 'w-pc-9', start: '2025-02-03', end: '2025-02-07', attrs: { 'w-pc-8': false } } as any)
    fake.read.state.charts.push(two)
    const ann = await setup()
    ann.selectBox('b-pc-1')
    const w = mount(BoxPanel)
    await flushPromises()
    const has = (t: string) => w.find(`[data-testid="${t}-放量"]`).exists()
    ann.deleteBox('b-BBB-2')
    await flushPromises()
    ann.selectBox('b-pc-1')
    await nextTick()
    expect([has('kid'), has('attr')]).toEqual([true, false])
    ann.deleteBox('b-BBB-3')
    await flushPromises()
    ann.selectBox('b-pc-1')
    await nextTick()
    expect([has('kid'), has('attr')]).toEqual([false, true])
    expect(w.get('[data-testid="attr-null-放量"]').text()).toBe('null')
  })
})

describe('标注面板的悬停两版:切到 zh 后各处 title 都换成中文那版,没有漏成 [object Object] / undefined', () => {
  type Ann = ReturnType<typeof useAnnotationStore>
  // LinesEditor 归别的组件,桩掉;s-pc-6 只有共用的 b3,b1、b2 落在 others 里
  const SAMPLE_STUBS = { PatternPicker: true, SampleDiagnose: true, LinesEditor: true }
  const CASES: Record<string, (ann: Ann) => VueWrapper> = {
    sample: (ann) => { ann.selectSample('s-pc-5'); return mount(SamplePanel, { global: { stubs: SAMPLE_STUBS } }) },
    sample_with_others: (ann) => { ann.selectSample('s-pc-6'); return mount(SamplePanel, { global: { stubs: SAMPLE_STUBS } }) },
    box: (ann) => { ann.selectBox('b-pc-1'); return mount(BoxPanel) },
    unnamed_box: (ann) => { ann.selectBox('b-pc-2'); return mount(BoxPanel) },
    pattern: () => mount(PatternPanel, { global: { stubs: { PatternPicker: true } } }),
    features: () => mount(FeaturesPanel),
  }
  const titles = (w: VueWrapper) => w.findAll('[title]').map(e => e.attributes('title')!)

  for (const [name, mk] of Object.entries(CASES)) {
    it(name, async () => {
      const ann = await setup()
      const w = mk(ann)
      await flushPromises()
      const en = titles(w)
      try {
        tipLang.value = 'zh'
        await nextTick()
        const zh = titles(w)
        expect(zh).toHaveLength(en.length)
        for (const t of [...en, ...zh]) expect(t).not.toMatch(/\[object Object\]|undefined/)
        expect(zh.filter((t, i) => t !== en[i]).length).toBeGreaterThan(0)
        expect(zh.some(t => /[，；：（）]/.test(t))).toBe(true)   // 中文版是全角标点的中文句子
      } finally {
        tipLang.value = 'en'
      }
    })
  }
})

describe('删样本的提示一行', () => {
  async function panel(sampleId: string) {
    const ann = await setup()
    ann.selectSample(sampleId)
    const w = mount(SamplePanel, { global: { stubs: STUBS } })
    return { ann, w }
  }

  it('没有只服务它的框:点 delete 直接删,不展开提示', async () => {
    const { ann, w } = await panel('s-pc-6')
    await w.get('[data-testid="sample-delete"]').trigger('click')
    expect(w.find('[data-testid="sample-delete-ask"]').exists()).toBe(false)
    expect(sampleIds(ann)).toEqual(['s-pc-5'])
    await ann.flushed()
    expect(fake.batches).toEqual([[{ kind: 'sample', id: 's-pc-6', base: null, value: null }]])
  })

  it('有 2 个:展开一行和三个按钮;cancel 什么都不删、收起', async () => {
    const { ann, w } = await panel('s-pc-5')
    await w.get('[data-testid="sample-delete"]').trigger('click')
    const ask = w.get('[data-testid="sample-delete-ask"]')
    expect(ask.attributes('data-count')).toBe('2')
    expect(ask.text()).toContain('also delete 2 boxes only it uses?')
    for (const b of ['yes', 'no', 'cancel']) expect(w.get(`[data-testid="sample-delete-${b}"]`).text()).toBe(b)
    expect(sampleIds(ann)).toEqual(['s-pc-5', 's-pc-6'])        // 问的时候还没删
    await w.get('[data-testid="sample-delete-cancel"]').trigger('click')
    expect(w.find('[data-testid="sample-delete-ask"]').exists()).toBe(false)
    await ann.flushed()
    expect(fake.batches).toEqual([])
  })

  it('yes:一批里删样本和只服务它的两个框(两个框之间不清 attach),共用的框留着', async () => {
    const { ann, w } = await panel('s-pc-5')
    await w.get('[data-testid="sample-delete"]').trigger('click')
    await w.get('[data-testid="sample-delete-yes"]').trigger('click')
    expect(sampleIds(ann)).toEqual(['s-pc-6'])
    expect(boxIds(ann)).toEqual(['b-pc-3'])
    await ann.flushed()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0].map((o: AnnOp) => `${o.kind}:${o.id}:${o.value === null}`))
      .toEqual(['sample:s-pc-5:true', 'box:b-pc-1:true', 'box:b-pc-2:true'])
  })

  it('展开期间只服务它的框变成 0:收起;之后又有只服务它的框也不自己冒出来', async () => {
    const { ann, w } = await panel('s-pc-5')
    await w.get('[data-testid="sample-delete"]').trigger('click')
    expect(w.find('[data-testid="sample-delete-ask"]').exists()).toBe(true)
    ann.toggleMember('s-pc-6', 'b-pc-1')                    // 别的样本收进 b1、b2:不再只服务 s-pc-5
    ann.toggleMember('s-pc-6', 'b-pc-2')
    await flushPromises()
    expect(w.find('[data-testid="sample-delete-ask"]').exists()).toBe(false)
    ann.toggleMember('s-pc-6', 'b-pc-1')                    // 又只服务它了:提示行不自己出现
    await flushPromises()
    expect(w.find('[data-testid="sample-delete-ask"]').exists()).toBe(false)
    await ann.flushed()
    expect(sampleIds(ann)).toEqual(['s-pc-5', 's-pc-6'])
  })

  it('no:只删样本,框都留在图上', async () => {
    const { ann, w } = await panel('s-pc-5')
    await w.get('[data-testid="sample-delete"]').trigger('click')
    await w.get('[data-testid="sample-delete-no"]').trigger('click')
    expect(sampleIds(ann)).toEqual(['s-pc-6'])
    expect(boxIds(ann)).toEqual(['b-pc-1', 'b-pc-2', 'b-pc-3'])
  })
})

describe('撤销那一行 deleted … undo', () => {
  it('删样本(连同 2 个框)后出现一行,点 undo 放回、这一行消失', async () => {
    const ann = await setup()
    const w = mount(UndoRow)
    expect(w.find('[data-testid="notice-undo"]').exists()).toBe(false)
    ann.deleteSample('s-pc-5', ['b-pc-1', 'b-pc-2'])
    await flushPromises()
    const row = w.get('[data-testid="notice-undo"]')
    expect(row.attributes('data-kind')).toBe('sample')
    expect(row.text()).toContain('deleted')
    expect(row.text()).toContain('AAA ▲ 2025-02-10')
    expect(row.text()).toContain('+2 boxes')
    await ann.flushed()
    await w.get('[data-testid="notice-undo-btn"]').trigger('click')
    expect(w.find('[data-testid="notice-undo"]').exists()).toBe(false)
    await ann.flushed()
    expect(sampleIds(ann)).toEqual(['s-pc-5', 's-pc-6'])
    expect(boxIds(ann)).toEqual(['b-pc-1', 'b-pc-2', 'b-pc-3'])
    expect(ann.state!.charts[0].boxes[1].attach).toBe('b-pc-1')
  })

  it('ok:这一行消失,放弃撤销(之后什么都撤不回)', async () => {
    const ann = await setup()
    const w = mount(UndoRow)
    ann.deleteBox('b-pc-3')
    await flushPromises()
    const ok = w.get('[data-testid="notice-undo-ok"]')
    expect(ok.text()).toBe('ok')
    expect(ok.attributes('title')).toBe('hide; this delete can no longer be undone')
    await ok.trigger('click')
    expect(w.find('[data-testid="notice-undo"]').exists()).toBe(false)
    expect(ann.lastDeletion).toBeNull()
    await ann.flushed()
    ann.undoDeletion()
    await ann.flushed()
    expect(fake.batches).toHaveLength(1)                    // 只有删除那一批
    expect(boxIds(ann)).toEqual(['b-pc-1', 'b-pc-2'])
  })

  it('删框写特征名与日期,删反馈写股票与日期;再删一次换成新的', async () => {
    const ann = await setup()
    const w = mount(UndoRow)
    ann.deleteBox('b-pc-1')
    await flushPromises()
    let row = w.get('[data-testid="notice-undo"]')
    expect(row.attributes('data-kind')).toBe('box')
    expect(row.get('.biz').text()).toBe('横盘')
    expect(row.text()).toContain('AAA 2025-01-06 – 2025-01-10')
    ann.deleteFeedback('f-pc-7')
    await flushPromises()
    row = w.get('[data-testid="notice-undo"]')
    expect(row.attributes('data-kind')).toBe('feedback')
    expect(row.text()).toContain('AAA 2025-01-20 – 2025-01-24')
    expect(row.find('.biz').exists()).toBe(false)
  })
})
