// 页头通知区(NoticeArea)的 same_name(升级时的同名):
// - 这个浏览器第一次读到标注时,旧版里标的原子和已有特征(有框、属性或定义的)同名的,小块写 same_name 1 ▾,
//   点开下拉列出特征名(浅灰底)和处数;不拦;
// - 下拉里点 ok 收起,刷新(换一个 store 重新读)后不再出现;
// - 悬停两版。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnLine, AnnRead } from '../src/annotate/model'

const fake = vi.hoisted(() => ({ read: null as any }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return { ...out, getAnnotations: async () => structuredClone(fake.read) }
})

import NoticeArea from '../src/components/NoticeArea.vue'
import { tipLang } from '../src/i18n/tipText'
import { useAnnotationStore } from '../src/stores/annotation'

const smp = (id: string, lines: AnnLine[]) => ({ id, date: '2025-01-03', pattern: 'p', judgment: 'pos', members: [],
  note: lines.map(l => l.body.map(e => (typeof e === 'string' ? e : 'atom' in e ? e.atom : e.exit)).join('')).join('\n'), lines })

/** 放量:有框,两个样本里标过;持续阴跌:只有名字(补建出来的那种),不列 */
function annRead(): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, patterns: [{ name: 'p' }],
             features: [{ id: 'w-pc-1', name: '放量' }, { id: 'w-pc-2', name: '持续阴跌' }],
             charts: [{ symbol: 'AAA', boxes: [{ id: 'b-pc-3', feature: 'w-pc-1', start: '2025-01-02', end: '2025-01-03' }],
                        samples: [smp('s-pc-4', [{ body: [{ atom: '放量' }, { atom: '持续阴跌' }] }]),
                                  smp('s-pc-5', [{ body: ['又', { atom: '放量' }] }])] }] } as any,
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  } as AnnRead
}

async function mounted() {
  fake.read = annRead()
  const ann = useAnnotationStore()
  await ann.load()
  await flushPromises()
  return { ann, w: mount(NoticeArea) }
}

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
})
afterEach(() => { tipLang.value = 'en' })

describe('same_name', () => {
  it('第一次读到:列出特征名和处数,只算有框、属性或定义的;ok 后收起,刷新后不再出现', async () => {
    const { w } = await mounted()
    const chip = w.get('[data-testid="notice-same-name-chip"]')
    expect(chip.text()).toBe('same_name 1 ▾')
    expect(w.find('[data-testid="notice-same-name-list"]').exists()).toBe(false)   // 不自己展开
    await chip.trigger('click')
    const list = w.get('[data-testid="notice-same-name-list"]')
    expect(list.findAll('[data-testid="notice-same-name-row"]').map(r => [
      r.get('[data-testid="notice-same-name-feature"]').text(), r.get('[data-testid="notice-same-name-places"]').text()]))
      .toEqual([['放量', 'places 2']])
    expect(chip.attributes('title')).toContain('so they count as that 特征')
    tipLang.value = 'zh'
    await nextTick()
    expect(chip.attributes('title')).toBe('same_name：这几处你亲手标的字（主动引用）和你已有的一个特征同名，所以算到了那个特征上'
      + '（同名就是同一个特征）。什么都没改；不是同一样东西的话，用 to text 把这几处退掉')
    await list.get('[data-testid="notice-same-name-ok"]').trigger('click')
    expect(w.find('[data-testid="notice-same-name"]').exists()).toBe(false)
    w.unmount()
    setActivePinia(createPinia())
    const again = await mounted()
    expect(again.w.find('[data-testid="notice-same-name"]').exists()).toBe(false)
    again.w.unmount()
  })
})
