// 原话编辑器里的旧名(components/LinesEditor.vue;规格 `.scratch/feature-unification/spec.md` 第 6 节「写着旧名的残留主动引用
// 照改名记录认」「用户此刻亲手标一个旧名时」「名字被再用时让它看得见」,第 13 节「『稳定』已改名『企稳』,用户在新一条反馈
// 里亲手标{稳定}」一行):
// - 写着旧名的主动引用照名字历史认到现在那个特征,原子框换成虚线框(data-former),悬停写旧名、现名;没接上的不画线;
// - 选中一个旧名点 to feature / Alt+M:先不标,出 former_name 二选一;use 把字换成现名再标;new 照字标、交给装它的一方
//   存时另起新特征(ops.fresh,记进草稿再经 fresh 回来),之后这几个字不当旧名画线(草稿里没记着就照旧名画);选区一变二选一收起、什么都不标;
// - 选中的字是别的特征以前叫过、还有主动引用写着它的名字时,工具行下面多一行 reuse(名字被再用);
// - 只被已删特征叫过的名字:不问,照标,同样交给 ops.fresh;现在的名字照常标、不交。
import { describe, it, expect, afterEach } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import LinesEditor, { type LinesOps } from '../src/components/LinesEditor.vue'
import { mergeUp, setText, splitLine, toStoredLines, type DraftLine } from '../src/annotate/draftLines'
import { buildHintPool, type HintSource } from '../src/annotate/hints'
import { lineText, type AnnFeedback, type AnnLine, type AnnRead, type AnnState } from '../src/annotate/model'

const fb = (id: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): AnnFeedback => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked', lines,
  note: lines.map(l => lineText(l)).join('\n'), ...extra,
})
/** 「企稳」以前叫「稳定」,盲看标记里还写着{稳定};「连续阴线」被并掉(已删),盲看标记里还写着它;「箱体」「平台」以前
 *  先后都叫「震荡」、「大阴线」建了又删,这两个名字哪儿都没写着 */
const STATE: AnnState = {
  machine: 'pc', data_fingerprint: null, patterns: [{ name: 'p' }],
  features: [{ id: 'w-pc-1', name: '企稳', definition: '回踩后站稳' }, { id: 'w-pc-2', name: '持续阴跌' },
             { id: 'w-pc-5', name: '箱体' }, { id: 'w-pc-6', name: '平台' }],
  charts: [{ symbol: 'BBB', boxes: [], samples: [], feedback: [
    fb('f-pc-3', [{ body: ['看着像', { atom: '稳定' }] }], { source: 'random', answer: 'neg' }),
    fb('f-pc-4', [{ body: [{ atom: '连续阴线' }] }], { source: 'random', answer: 'neg' }),
  ] }],
}
const READ = {
  state: STATE,
  name_history: { features: [{ id: 'w-pc-1', former_names: ['稳定'] },
                             { id: 'w-pc-9', former_names: ['连续阴线'], deleted: true, survivor: 'w-pc-2' },
                             { id: 'w-pc-5', former_names: ['震荡'] }, { id: 'w-pc-6', former_names: ['震荡'] },
                             { id: 'w-pc-8', former_names: ['大阴线'], deleted: true }],
                  by_name: { 稳定: ['w-pc-1'], 震荡: ['w-pc-5', 'w-pc-6'] } },
} as Pick<AnnRead, 'state' | 'name_history'>
const SOURCE: HintSource = { pool: buildHintPool(READ), pattern: 'p', selfId: null }

let w: VueWrapper | null = null
afterEach(() => { w?.unmount(); w = null })

async function mountEditor(start: DraftLine[]) {
  const lines = ref<DraftLine[]>(start)
  const cur = ref(0)
  const fresh = ref<string[]>([])
  const ops: LinesOps = {
    focus: (i) => { cur.value = i },
    setText: (i, text, atoms, exits) => { lines.value = setText(lines.value, i, text, atoms, exits); return cur.value },
    split: (i, at) => { lines.value = splitLine(lines.value, i, at); cur.value = i + 1 },
    mergeUp: (i) => { const r = mergeUp(lines.value, i); if (!r) return null; lines.value = r.lines; return r.caret },
    restore: (ls, c) => { lines.value = ls; cur.value = c },
    fresh: (name) => { if (!fresh.value.includes(name)) fresh.value = [...fresh.value, name] },
  }
  const Host = defineComponent(() => () => h(LinesEditor, {
    lines: lines.value, cur: cur.value, ops, tid: 't', hints: SOURCE, historyKey: 0, fresh: fresh.value,
  }))
  w = mount(Host, { attachTo: document.body })
  await flushPromises()
  return { fresh: () => fresh.value, body: () => toStoredLines(lines.value).map(l => l.body), clearFresh: () => { fresh.value = [] } }
}
const area = () => w!.get('[data-testid="t-note"]').element as HTMLTextAreaElement
async function place(el: HTMLTextAreaElement, s: number, e = s) {
  el.focus()
  el.setSelectionRange(s, e)
  document.dispatchEvent(new Event('selectionchange'))
  await flushPromises()
}
async function altM(el: HTMLTextAreaElement) {
  el.dispatchEvent(new KeyboardEvent('keydown', { key: 'm', code: 'KeyM', altKey: true, bubbles: true, cancelable: true }))
  await flushPromises()
}
const former = () => w!.find('[data-testid="t-former"]')
const feats = () => w!.findAll('[data-testid="t-feature"]').map(x => [x.text(), x.attributes('data-feature'), x.attributes('data-former')])

describe('写着旧名的主动引用', () => {
  it('照名字历史认到现在那个特征,原子框换成虚线框;没接上的不画线', async () => {
    await mountEditor([{ text: '稳定了，连续阴线', nodes: [], atoms: [{ s: 0, e: 2 }, { s: 4, e: 8 }] }])
    expect(feats()).toEqual([['稳定', '企稳', 'true']])
    const atoms = w!.findAll('[data-testid="t-atom"]')
    expect(atoms.map(a => a.classes().includes('is-former'))).toEqual([true, false])
  })
})

describe('亲手标一个旧名:二选一', () => {
  it('选中「稳定」:看得见 former_name 企稳与 reuse;Alt+M 先不标、出二选一;use 换成现名并标上', async () => {
    const { body, fresh } = await mountEditor([{ text: '没有真的稳定', nodes: [] }])
    const el = area()
    await place(el, 4, 6)
    const seen = w!.findAll('[data-testid="t-mark-seen-row"]').map(r => [r.attributes('data-seen'), r.text()])
    expect(seen[0][0]).toBe('former_name')
    expect(seen[0][1]).toContain('企稳')
    expect(w!.get('[data-testid="t-mark-seen-reuse"]').text()).toContain('words×1')
    await altM(el)
    expect(body()).toEqual([['没有真的稳定']])
    expect(former().attributes('data-word')).toBe('稳定')
    expect(former().attributes('data-now')).toBe('企稳')
    expect(former().get('[data-testid="t-former-new"]').attributes('title')).toContain('the 1 place elsewhere written 稳定')
    await former().get('[data-testid="t-former-use"]').trigger('click')
    await flushPromises()
    expect(body()).toEqual([['没有真的', { atom: '企稳' }]])
    expect(fresh()).toEqual([])
    expect(former().exists()).toBe(false)
  })

  it('new:照字标上、交给装它的一方存时另起;之后不当旧名画线;草稿里没记着了(换了一份)又照旧名画', async () => {
    const { body, fresh, clearFresh } = await mountEditor([{ text: '没有真的稳定', nodes: [] }])
    const el = area()
    await place(el, 4, 6)
    await w!.get('[data-testid="t-mark"]').trigger('click')
    await flushPromises()
    await former().get('[data-testid="t-former-new"]').trigger('click')
    await flushPromises()
    expect(body()).toEqual([['没有真的', { atom: '稳定' }]])
    expect(fresh()).toEqual(['稳定'])
    expect(feats()).toEqual([])
    clearFresh()
    await flushPromises()
    expect(feats()).toEqual([['稳定', '企稳', 'true']])
  })

  it('选区一变二选一就收起,什么都不标', async () => {
    const { body, fresh } = await mountEditor([{ text: '没有真的稳定', nodes: [] }])
    const el = area()
    await place(el, 4, 6)
    await altM(el)
    expect(former().exists()).toBe(true)
    await place(el, 0, 2)
    expect(former().exists()).toBe(false)
    expect(body()).toEqual([['没有真的稳定']])
    expect(fresh()).toEqual([])
  })
})

describe('只被已删特征叫过的名字、现在的名字', () => {
  it('「连续阴线」:选中时列 reuse;Alt+M 不问、照标,交给 ops.fresh', async () => {
    const { body, fresh } = await mountEditor([{ text: '又是连续阴线', nodes: [] }])
    const el = area()
    await place(el, 2, 6)
    expect(w!.get('[data-testid="t-mark-seen-reuse"]').attributes('data-text')).toBe('连续阴线')
    await altM(el)
    expect(former().exists()).toBe(false)
    expect(body()).toEqual([['又是', { atom: '连续阴线' }]])
    expect(fresh()).toEqual(['连续阴线'])
  })

  it('哪儿都没写着的「震荡」(先后两个还在的特征叫过)、「大阴线」(只被已删的叫过):不列 reuse,不问、照标,交给 ops.fresh', async () => {
    for (const word of ['震荡', '大阴线']) {
      const { body, fresh } = await mountEditor([{ text: `又是${word}`, nodes: [] }])
      const el = area()
      await place(el, 2, 2 + word.length)
      expect(w!.find('[data-testid="t-mark-seen-reuse"]').exists()).toBe(false)
      await altM(el)
      expect(former().exists()).toBe(false)
      expect(body()).toEqual([['又是', { atom: word }]])
      expect(fresh()).toEqual([word])
      w!.unmount(); w = null
    }
  })

  it('现在的名字:照常标,不问、不交', async () => {
    const { body, fresh } = await mountEditor([{ text: '持续阴跌了', nodes: [] }])
    const el = area()
    await place(el, 0, 4)
    expect(w!.find('[data-testid="t-mark-seen-reuse"]').exists()).toBe(false)
    await altM(el)
    expect(body()).toEqual([[{ atom: '持续阴跌' }, '了']])
    expect(fresh()).toEqual([])
  })
})
