// 提示条 AnnotationNotices 的悬停两版(顶栏 tip: en | zh):
// - 指纹对不上:一句说明随语言切换,local / recorded 两行是数据;本机读不到的原因读后端的 local_error_bi,老接口没有时按原话;
// - 保存被拒:每条原因悬停读后端的 message_bi,页面自己造的 save_failed 只有原话,按数据原样;
// - 标注读不到:悬停是后端原样的报错(数据)。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnRead } from '../src/annotate/model'

const fake = vi.hoisted(() => ({ read: null as any }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return { ...out, getAnnotations: async () => structuredClone(fake.read) }
})

import AnnotationNotices from '../src/components/AnnotationNotices.vue'
import { tipLang } from '../src/i18n/tipText'
import { useAnnotationStore } from '../src/stores/annotation'

function annRead(fingerprint: AnnRead['fingerprint']): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [], charts: [] },
    conflicts: [], unsynced: [], violations: [], fingerprint, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 1, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  } as AnnRead
}

const RECORDED = [{ fingerprint: 'abcdef0123456789', batches: 3 }]

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
})
afterEach(() => { tipLang.value = 'en' })

async function mounted(fingerprint: AnnRead['fingerprint']) {
  fake.read = annRead(fingerprint)
  const ann = useAnnotationStore()
  await ann.load()
  await flushPromises()
  return { ann, w: mount(AnnotationNotices) }
}

describe('指纹对不上', () => {
  it('说明随语言切换;本机读不到的原因取 local_error_bi', async () => {
    const { w } = await mounted({ local: null, local_error: '配置里没有 view_dataset_dir', recorded: RECORDED,
                                  consistent: false,
                                  local_error_bi: { en: 'view_dataset_dir is not set in the config',
                                                    zh: '配置里没有 view_dataset_dir' } })
    const row = w.get('[data-testid="notice-fingerprint"]')
    expect(row.attributes('title')).toBe('annotations were made on another training snapshot; the chart is shown as usual\n'
      + 'local: none (view_dataset_dir is not set in the config)\nrecorded: abcdef012345… (3 batches)')
    tipLang.value = 'zh'
    await nextTick()
    expect(row.attributes('title')).toBe('标注是在另一份训练数据快照上做的；图照常显示\n'
      + 'local: none（配置里没有 view_dataset_dir）\nrecorded: abcdef012345…（3 批）')
  })

  it('老接口没有 local_error_bi:原因按原话,两种语言一样', async () => {
    const { w } = await mounted({ local: null, local_error: 'no FINGERPRINT.json', recorded: RECORDED, consistent: false })
    const row = w.get('[data-testid="notice-fingerprint"]')
    expect(row.attributes('title')).toContain('local: none (no FINGERPRINT.json)')
    tipLang.value = 'zh'
    await nextTick()
    expect(row.attributes('title')).toContain('local: none（no FINGERPRINT.json）')
    expect(row.attributes('title')).toContain('训练数据快照')
  })
})

describe('保存被拒与读不到', () => {
  it('原因悬停读 message_bi;save_failed 只有原话时按原样', async () => {
    const { ann, w } = await mounted({ local: 'fp', local_error: null, recorded: [], consistent: true })
    ann.saveError = [
      { code: 'bad_op', message: 'ops 应为非空数组', message_bi: { en: 'ops should be a non-empty array', zh: 'ops 应为非空数组' } },
      { code: 'save_failed', message: 'HTTP 500: boom' },
    ]
    await nextTick()
    const reasons = w.findAll('[data-testid="notice-save-reason"]')
    expect(reasons.map(r => r.attributes('title'))).toEqual(['ops should be a non-empty array', 'HTTP 500: boom'])
    tipLang.value = 'zh'
    await nextTick()
    expect(reasons.map(r => r.attributes('title'))).toEqual(['ops 应为非空数组', 'HTTP 500: boom'])
  })

  it('标注读不到:悬停是原样的报错,两种语言一样', async () => {
    const { ann, w } = await mounted({ local: 'fp', local_error: null, recorded: [], consistent: true })
    ann.status = 'load_failed'
    ann.loadError = 'HTTP 503: annotation dir missing'
    await nextTick()
    expect(w.get('[data-testid="notice-annotations"]').attributes('title')).toBe('HTTP 503: annotation dir missing')
    tipLang.value = 'zh'
    await nextTick()
    expect(w.get('[data-testid="notice-annotations"]').attributes('title')).toBe('HTTP 503: annotation dir missing')
  })
})
