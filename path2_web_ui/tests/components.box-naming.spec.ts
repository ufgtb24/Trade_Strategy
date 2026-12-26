// 给框起名、加属性时的提示(src/components/BoxPanel.vue + FeatureSeen.vue;规格 .scratch/feature-unification/spec.md
// 第 7 节、D4～D6、D32):列出全部特征(下次保存会补建的主动引用也算),先按当前 pattern 用到没有、用到的里只在反馈原话
// 里用到的排在有框或属性的后面,同档按框数、属性数加样本原话里的处数(反馈原话里的不算)、最近用过排;这个 pattern
// 什么都没用过时按全局这些处数排;
// 敲的字和已有特征同名、或含着它的名字时,输入框下面列出那个特征和它在框里、原话里用过几处,点它就是用它;
// 回车用敲的名字(同名的就是那个特征,不另起)。加属性的下拉照同样的排法,输入框下面同样看得见已有的。
// 后端换成内存里的假实现;别的读请求(含 mapping)一律挂起。
import { afterEach, describe, it, expect, beforeEach, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead } from '../src/annotate/model'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[], fail: false }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      if (fake.fail) throw new Error('down')
      fake.batches.push(structuredClone(ops))
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { (revs[op.kind] ??= {})[op.id] = `pc-batch-${fake.batches.length}#${i}` })
      fake.read = { ...next, revs }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
  }
})

import BoxPanel from '../src/components/BoxPanel.vue'
import { tipLang } from '../src/i18n/tipText'
import { useAnnotationStore } from '../src/stores/annotation'
import { unsavedNow } from '../src/stores/unsaved'

const fb = (id: string, pattern: string, body: unknown[]) => ({
  id, pattern, app_id: 'app1', app_ver: 'v0', start: '2025-01-20', end: '2025-01-20', target: 'point', source: 'picked',
  lines: [{ body }], note: body.map(x => (typeof x === 'string' ? x : (x as { atom: string }).atom)).join(''),
})

// p:样本 s-pc-6 收着框 b-pc-1(框「横盘」、属性「缩量」);p 的反馈写了「持续阴跌」(一处亲手标、一处没标)、「派发」、
// 还没有特征记录的「回吐」;「稳定」只在 q 的反馈里写过两处;r 什么都没用过。b-pc-2 还没起名。
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-1', name: '横盘' }, { id: 'w-pc-2', name: '缩量' }, { id: 'w-pc-3', name: '派发', definition: '高位卖出' },
                 { id: 'w-pc-4', name: '稳定' }, { id: 'w-pc-5', name: '持续阴跌' }],
      patterns: [{ name: 'p' }, { name: 'q' }, { name: 'r' }],
      charts: [{ symbol: 'AAA',
        boxes: [{ id: 'b-pc-1', feature: 'w-pc-1', start: '2025-01-06', end: '2025-01-10', attrs: { 'w-pc-2': true } },
                { id: 'b-pc-2', feature: null, start: '2025-01-13', end: '2025-01-17' }],
        samples: [{ id: 's-pc-6', date: '2025-02-10', pattern: 'p', judgment: 'pos', members: ['b-pc-1'] }],
        feedback: [fb('f-pc-7', 'p', [{ atom: '持续阴跌' }, ',派发']), fb('f-pc-8', 'p', ['持续阴跌又来了']),
                   fb('f-pc-9', 'q', ['稳定']), fb('f-pc-10', 'q', ['不稳定']), fb('f-pc-11', 'p', [{ atom: '回吐' }])] }],
    } as any,
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 20, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

enableAutoUnmount(afterEach)          // 留着的面板里打了一半的字也会被算成没存的
beforeEach(() => {
  setActivePinia(createPinia())
  fake.read = annRead()
  fake.batches = []
  fake.fail = false
  localStorage.clear()
})

async function setup(box: string, pattern = 'p') {
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern(pattern)
  ann.selectBox(box)
  const w = mount(BoxPanel)
  await flushPromises()
  return { ann, w }
}
const suggestions = (w: ReturnType<typeof mount>) =>
  w.get('[data-testid="feature-suggestions"]').findAll('button').map(b => [b.text(), b.classes().includes('near')])
const seenRows = (w: ReturnType<typeof mount>, tid: string) => w.findAll(`[data-testid="${tid}-row"]`).map(r =>
  [r.attributes('data-seen'), r.get(`[data-testid="${tid}-pick"]`).text(), r.get(`[data-testid="${tid}-boxes"]`).text(),
   r.get(`[data-testid="${tid}-words"]`).text()])
/** 最后一批里写框 b 的那一条的特征,和这一批新建的特征名 */
const lastBatch = (b: string) => {
  const ops = fake.batches.at(-1) as AnnOp[]
  return { feature: (ops.find(o => o.kind === 'box' && o.id === b)!.value as any).feature,
           created: ops.filter(o => o.kind === 'feature').map(o => (o.value as any).name) }
}

describe('起名:排法', () => {
  it('当前 pattern 用到的在前;用到的里只在反馈原话里用到的排在有框或属性的后面;同档按框数、属性数加样本原话里的处数、最近用过', async () => {
    const { w } = await setup('b-pc-2')
    // 只在反馈原话里用到的三个样本里都没用过:最近用过的在前(回吐 f-pc-11、持续阴跌 f-pc-8、派发 f-pc-7)
    expect(suggestions(w).map(s => s[0])).toEqual(['横盘', '缩量', '回吐', '持续阴跌', '派发', '稳定'])
  })

  it('当前 pattern 什么都没用过:全部特征按全局框数、属性数加样本原话里的处数排(D32)', async () => {
    const { w } = await setup('b-pc-2', 'r')
    // 横盘(框)、缩量(属性)各 1;其余 0,最近用过的在前(回吐 f-pc-11、稳定 f-pc-10、持续阴跌 f-pc-8、派发 f-pc-7)
    expect(suggestions(w).map(s => s[0])).toEqual(['横盘', '缩量', '回吐', '稳定', '持续阴跌', '派发'])
  })

  it('敲了字:和它有共同字(名字或定义里)的排最前、加粗', async () => {
    const { w } = await setup('b-pc-2')
    await w.get('[data-testid="feature-input"]').setValue('卖出')
    expect(suggestions(w)[0]).toEqual(['派发', true])
    expect(suggestions(w).slice(1).every(s => !s[1])).toBe(true)
  })
})

describe('起名:看得见已有的', () => {
  it('敲「不稳定」:看得到「稳定」和它在框里、原话里用过几处;点它,框用的就是「稳定」,不新建特征', async () => {
    const { w } = await setup('b-pc-2')
    expect(w.find('[data-testid="feature-seen"]').exists()).toBe(false)
    await w.get('[data-testid="feature-input"]').setValue('不稳定')
    expect(seenRows(w, 'feature-seen')).toEqual([['contained', '稳定', 'box×0 · attr×0', 'words×2']])
    await w.get('[data-testid="feature-seen-pick"]').trigger('click')
    await flushPromises()
    // 这一批顺带补建的只有还没有记录的「回吐」(每次保存都补),没有另起「稳定」
    expect(lastBatch('b-pc-2')).toEqual({ feature: 'w-pc-4', created: ['回吐'] })
  })

  it('敲一个只在原话里用过的特征的名字:看得到它在原话里用过几处(same_name);回车,框用的就是那个特征', async () => {
    const { w } = await setup('b-pc-2')
    const input = w.get('[data-testid="feature-input"]')
    await input.setValue('持续阴跌')
    expect(seenRows(w, 'feature-seen')).toEqual([['same_name', '持续阴跌', 'box×0 · attr×0', 'words×2']])
    await input.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(lastBatch('b-pc-2')).toEqual({ feature: 'w-pc-5', created: ['回吐'] })
  })

  it('还没有特征记录的说法也列着;选它就按这个名字建一条,框用它', async () => {
    const { w } = await setup('b-pc-2')
    await w.get('[data-testid="suggest-回吐"]').trigger('click')
    await flushPromises()
    const got = lastBatch('b-pc-2')
    expect(got.created).toEqual(['回吐'])
    expect(fake.read.state.features.find((f: any) => f.name === '回吐').id).toBe(got.feature)
  })

  it('看得见已有的最多列 5 个', async () => {
    const { w } = await setup('b-pc-2')
    await w.get('[data-testid="feature-input"]').setValue('横盘缩量派发稳定持续阴跌回吐')
    expect(seenRows(w, 'feature-seen')).toHaveLength(5)
  })
})

describe('加属性', () => {
  it('下拉里的特征照起名的排法;敲的字含着已有特征的名字时输入框下面列出它,点它就加这个属性', async () => {
    const { w } = await setup('b-pc-1')
    expect(w.findAll('#ann-attr-words option').map(o => o.attributes('value')))
      .toEqual(['横盘', '回吐', '持续阴跌', '派发', '稳定'])                   // 缩量上面已经列着,不再列
    await w.get('[data-testid="attr-input"]').setValue('有派发')
    expect(seenRows(w, 'attr-seen')).toEqual([['contained', '派发', 'box×0 · attr×0', 'words×1']])
    await w.get('[data-testid="attr-seen-pick"]').trigger('click')
    await flushPromises()
    const ops = fake.batches.at(-1) as AnnOp[]
    expect((ops.find(o => o.kind === 'box')!.value as any).attrs).toEqual({ 'w-pc-2': true, 'w-pc-3': true })
    expect((w.get('[data-testid="attr-input"]').element as HTMLInputElement).value).toBe('')
  })

  it('输入框空着(或只有空白)时 + 与 + attr 灰、点不了,悬停写先打名字;打了字就能点(规格 def-nearby-gray-disabled D14)', async () => {
    const { w } = await setup('b-pc-2')
    const plus = () => w.get('[data-testid="feature-use-typed"]')
    expect(plus().attributes('disabled')).toBeDefined()
    expect(plus().attributes('title')).toBe('type a name in the input first')
    await w.get('[data-testid="feature-input"]').setValue('   ')
    expect(plus().attributes('disabled')).toBeDefined()
    await w.get('[data-testid="feature-input"]').setValue('回吐')
    expect(plus().attributes('disabled')).toBeUndefined()
    expect(plus().attributes('title')).toBe('use this name (an existing 特征 with the same name is reused)')
    await plus().trigger('click')
    await flushPromises()
    expect((fake.batches.at(-1) as AnnOp[]).find(o => o.kind === 'box')!.value).toMatchObject({ id: 'b-pc-2' })

    const { w: w1 } = await setup('b-pc-1')
    const add = () => w1.get('[data-testid="attr-add"]')
    expect(add().attributes('disabled')).toBeDefined()
    expect(add().attributes('title')).toBe('type the name of an attribute in the input first')
    await w1.get('[data-testid="attr-input"]').setValue('派发')
    expect(add().attributes('disabled')).toBeUndefined()
    expect(add().attributes('title')).toBe('add an attribute (an existing 特征, or a new one); starts as true')
  })

  describe('上面已经列着的名字不能再加:+ attr 灰、悬停写该点哪里,回车、点下面那条都不加,字留着', () => {
    const tryAll = async (w: ReturnType<typeof mount>, typed: string) => {
      const n = fake.batches.length
      const input = w.get('[data-testid="attr-input"]')
      await input.setValue(typed)
      const add = w.get('[data-testid="attr-add"]')
      expect(add.attributes('disabled')).toBeDefined()
      const pick = w.find('[data-testid="attr-seen-pick"]')
      if (pick.exists()) {
        expect(pick.attributes('disabled')).toBeDefined()
        expect(pick.attributes('title')).toBe(add.attributes('title'))
      }
      await input.trigger('keydown', { key: 'Enter' })
      await add.trigger('click')
      await flushPromises()
      expect(fake.batches).toHaveLength(n)
      expect((input.element as HTMLInputElement).value).toBe(typed)
      return add.attributes('title')
    }

    it('属性那几行:判过的、点回 null 还列着的都算;首尾空格不算不同;照现在的值说该点哪个(按下的那个再点会回到 null);没有可存的,刷新时不拦', async () => {
      const { ann, w } = await setup('b-pc-1')
      expect(await tryAll(w, ' 缩量 ')).toBe('already listed above, now true; to change it to lacks, press false in its row')
      await w.get('[data-testid="attr-false-缩量"]').trigger('click')
      await ann.flushed()
      await flushPromises()
      expect(await tryAll(w, '缩量')).toBe('already listed above, now false; to change it to has, press true in its row')
      expect(unsavedNow()).toEqual([])
      await w.get('[data-testid="attr-input"]').setValue('稳定')
      await w.get('[data-testid="attr-add"]').trigger('click')
      await ann.flushed()
      await flushPromises()
      await w.get('[data-testid="attr-true-稳定"]').trigger('click')
      await ann.flushed()
      await flushPromises()
      expect(w.find('[data-testid="attr-null-稳定"]').exists()).toBe(true)
      expect(await tryAll(w, '稳定')).toBe('already listed above: press true / false in its row')
      await w.get('[data-testid="attr-input"]').setValue('缩量明显')      // 只是含着它的,照样能加;下面那条「缩量」仍点不了
      expect(w.get('[data-testid="attr-add"]').attributes('disabled')).toBeUndefined()
      expect(w.get('[data-testid="attr-seen-pick"]').attributes('disabled')).toBeDefined()
      expect(unsavedNow()).toEqual(['input'])
    })

    it('带 ∪ 的那几行:悬停写有就在框里画、没有点 false;不会存成一个看不见的 true', async () => {
      fake.read.state.charts.push({ symbol: 'BBB', samples: [], feedback: [], boxes: [
        { id: 'b-pc-3', feature: 'w-pc-1', start: '2025-01-06', end: '2025-01-17' },
        { id: 'b-pc-4', feature: 'w-pc-3', start: '2025-01-07', end: '2025-01-09' }] })
      const { ann, w } = await setup('b-pc-1')
      expect(w.find('[data-testid="kid-派发"]').exists()).toBe(true)
      expect(await tryAll(w, '派发')).toBe('“∪ 派发” is already listed above: if this box has it, draw a “派发” box inside (the row then shows true; if not, see the tip on ∪); if it lacks it, press false in that row')
      expect(ann.state!.charts[0].boxes[0].attrs).toEqual({ 'w-pc-2': true })
      expect(w.findAll('#ann-attr-words option').map(o => o.attributes('value'))).not.toContain('派发')
      try {
        tipLang.value = 'zh'
        await flushPromises()
        expect(w.get('[data-testid="attr-add"]').attributes('title')).toBe('上面已经有「∪ 派发」这一行：这个框要是有它，就在框里面画一个「派发」的框（画完那一行写 true，没变就看 ∪ 的说明）；要是没有，点那一行的 false')
      } finally { tipLang.value = 'en' }
      await w.get('[data-testid="kid-派发"] button').trigger('click')
      await ann.flushed()
      await flushPromises()
      expect(await tryAll(w, '派发')).toBe('“∪ 派发” is already listed above, now false; if this box has it, draw a “派发” box inside (the row then shows true; if not, see the tip on ∪)')
      ann.selectBox('b-pc-3')                                              // 里面已经画了的那个框
      await flushPromises()
      expect(await tryAll(w, '派发')).toBe('“∪ 派发” is already listed above and shows true: a “派发” box is already drawn inside')
    })

    it('按名字认:两台机器各建过一条同名的特征、列着的是后一条时也拦;打旧名时下面那条的两处悬停都写已经列着', async () => {
      fake.read.state.features.push({ id: 'w-up-9', name: '缩量' })
      fake.read.state.charts[0].boxes[0].attrs = { 'w-up-9': true }
      const { w } = await setup('b-pc-1')
      await tryAll(w, '缩量')
      expect(w.get('[data-testid="attr-seen-row"] .seen-kind').attributes('title')).toMatch(/^already listed above/)
    })
  })
})

describe('判过的属性不会看不见', () => {
  it('别处把这个词画成了子框,这一行变成带 ∪ 的:以前点的 true 照样显示、存的不动;点掉才没,点 false 就是 false', async () => {
    fake.read.state.charts.push({ symbol: 'BBB', samples: [], feedback: [], boxes: [
      { id: 'b-pc-3', feature: 'w-pc-1', start: '2025-01-06', end: '2025-01-17' },
      { id: 'b-pc-4', feature: 'w-pc-2', start: '2025-01-07', end: '2025-01-09' }] })
    const { ann, w } = await setup('b-pc-1')
    const attrs = () => ann.state!.charts[0].boxes[0].attrs
    const row = () => w.get('[data-testid="kid-缩量"]')
    expect(row().findAll('button').map(b => [b.text(), b.classes().includes('on')])).toEqual([['true', true], ['false', false]])
    expect(row().find('.ann-nil').exists()).toBe(false)
    expect(attrs()).toEqual({ 'w-pc-2': true })
    await w.get('[data-testid="attr-input"]').setValue('缩量')
    expect(w.get('[data-testid="attr-add"]').attributes('title')).toBe('“∪ 缩量” is already listed above, now true; to change it to lacks, press false in that row')
    await row().findAll('button')[1].trigger('click')
    await ann.flushed()
    await flushPromises()
    expect(attrs()).toEqual({ 'w-pc-2': false })
    expect(row().findAll('button').map(b => [b.text(), b.classes().includes('on')])).toEqual([['false', true]])
  })

  it('刚选中就把唯一一个框上的属性点回 null:这一行还在,能再点', async () => {
    const { ann, w } = await setup('b-pc-1')
    await w.get('[data-testid="attr-true-缩量"]').trigger('click')
    await ann.flushed()
    await flushPromises()
    expect(w.find('[data-testid="attr-null-缩量"]').exists()).toBe(true)
    await w.get('[data-testid="attr-true-缩量"]').trigger('click')
    await ann.flushed()
    expect(ann.state!.charts[0].boxes[0].attrs).toEqual({ 'w-pc-2': true })
  })
})

describe('打了还没加的字不丢(stores/boxDrafts.ts)', () => {
  const val = (w: ReturnType<typeof mount>, tid: string) => (w.get(`[data-testid="${tid}"]`).element as HTMLInputElement).value
  it('换框、清掉选中、换页签(面板拆掉)都按框留着,回来还在;别的框上没有;加进去、框删了就不算没存的', async () => {
    const { ann, w } = await setup('b-pc-1')
    await w.get('[data-testid="attr-input"]').setValue('跳空')
    ann.selectBox('b-pc-2')
    await flushPromises()
    await w.get('[data-testid="feature-input"]').setValue('高位')
    expect(unsavedNow()).toEqual(['input'])
    ann.selectBox('b-pc-1')
    await flushPromises()
    expect(val(w, 'attr-input')).toBe('跳空')
    ann.clearSelection()                              // 侧栏这时把整块拆掉(AnnotationSidebar.vue 的 v-if)
    w.unmount()
    expect(unsavedNow()).toEqual(['input'])
    ann.selectBox('b-pc-1')
    const w2 = mount(BoxPanel)
    expect(val(w2, 'attr-input')).toBe('跳空')
    await w2.get('[data-testid="attr-add"]').trigger('click')
    await ann.flushed()
    ann.selectBox('b-pc-2')
    await flushPromises()
    expect(val(w2, 'feature-input')).toBe('高位')
    ann.selectBox('b-pc-1')
    await flushPromises()
    expect(val(w2, 'attr-input')).toBe('')
    expect(unsavedNow()).toEqual(['input'])           // 只剩 b-pc-2 上那个名字
    ann.deleteBox('b-pc-2')
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
  })

  it('没存成的:加的属性名、起的名字都留在页头的通知里,写明是哪个框的', async () => {
    const { ann, w } = await setup('b-pc-1')
    fake.fail = true
    await w.get('[data-testid="attr-input"]').setValue('跳空')
    await w.get('[data-testid="attr-add"]').trigger('click')
    await ann.flushed()
    ann.selectBox('b-pc-2')
    await flushPromises()
    await w.get('[data-testid="feature-input"]').setValue('高位')
    await w.get('[data-testid="feature-input"]').trigger('keydown', { key: 'Enter' })
    await ann.flushed()
    expect(ann.lostWords).toEqual([
      { field: 'attr', at: 'AAA 2025-01-06 – 2025-01-10', text: '跳空' },
      { field: 'feature', at: 'AAA 2025-01-13 – 2025-01-17', text: '高位' },
    ])
    expect(ann.state!.charts[0].boxes.map(b => [b.feature, b.attrs])).toEqual([['w-pc-1', { 'w-pc-2': true }], [null, undefined]])
  })

  it('⇄ 换特征时打了一半的名字也留着,回来那一格照样开着;cancel、点了候选就清掉,不再冒出来', async () => {
    const { ann, w } = await setup('b-pc-1')
    const open = () => w.get('[data-testid="box-change-feature"]').trigger('click')
    await open()
    await w.get('[data-testid="feature-input"]').setValue('高位')
    ann.selectBox('b-pc-2')
    await flushPromises()
    expect(val(w, 'feature-input')).toBe('')
    ann.selectBox('b-pc-1')
    await flushPromises()
    expect(val(w, 'feature-input')).toBe('高位')
    await w.get('[data-testid="feature-cancel"]').trigger('click')
    expect(unsavedNow()).toEqual([])
    await open()
    expect(val(w, 'feature-input')).toBe('')
    await w.get('[data-testid="feature-input"]').setValue('缩')
    await w.get('[data-testid="suggest-派发"]').trigger('click')
    await ann.flushed()
    await open()
    expect(val(w, 'feature-input')).toBe('')
  })

  it('打着字时删掉这个框:刷新不问,撤销后字回来', async () => {
    const { ann, w } = await setup('b-pc-1')
    await w.get('[data-testid="attr-input"]').setValue('跳空')
    ann.deleteBox('b-pc-1')
    await ann.flushed()
    await flushPromises()
    expect(unsavedNow()).toEqual([])
    ann.undoDeletion()
    await ann.flushed()
    ann.selectBox('b-pc-1')
    await flushPromises()
    expect(val(w, 'attr-input')).toBe('跳空')
  })

  it('留着的属性名后来在那个框上列着了(在同名的另一个框上加了它):没有可存的,刷新不问', async () => {
    fake.read.state.charts[0].boxes[1].feature = 'w-pc-1'
    const { ann, w } = await setup('b-pc-1')
    await w.get('[data-testid="attr-input"]').setValue('派发')
    ann.selectBox('b-pc-2')
    await flushPromises()
    expect(unsavedNow()).toEqual(['input'])
    await w.get('[data-testid="attr-input"]').setValue('派发')
    await w.get('[data-testid="attr-add"]').trigger('click')
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
  })

  it('框没了(画它那次没存成),接着起的新名字:不单独留下一个没人用的特征,名字进通知', async () => {
    const { ann } = await setup('b-pc-1')
    fake.fail = true
    const id = ann.createBox('AAA', '2025-01-20', '2025-01-24', null)!
    ann.setBoxFeature(id, { name: '高位' })
    await new Promise(r => setTimeout(r, 0))
    fake.fail = false
    await ann.flushed()
    expect(ann.state!.features.some(f => f.name === '高位')).toBe(false)
    expect(ann.lostWords).toEqual([{ field: 'feature', at: 'AAA 2025-01-20 – 2025-01-24', text: '高位' }])
  })
})
