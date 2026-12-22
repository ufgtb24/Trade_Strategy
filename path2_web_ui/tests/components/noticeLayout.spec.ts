/**
 * 页头通知区的分类、合并与撤销那一行的截短(src/components/noticeLayout.ts):
 * - 分类:九种提示各落进哪一类(被拒、一直成立的状态、看一眼点掉的清单、撤销那一行);小块的先后与字;
 * - 在哪几块显示:标注块只摆标注的小块(含别的 pattern 有轮在走的 other),扫描块只摆 dormant_drafts;
 * - 合并:小块合成 notices N(N 是块数),撤销那一行永不进合并块;被拒在里面时合成块标为自己展开;
 * - 撤销那一行的截短次序:先截名字(连同说明收进悬停),最后才收种类词;undo、ok 不在可收起的段里;
 * - notices N 的悬停与截短后撤销那一行的悬停,中英两版各断言一次。
 */
import { describe, it, expect, afterEach, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import {
  FIT_LEVELS, MERGE_LEVEL, NOTICE_CLASS, chipHead, chipLabel, chipPieces, fitNotices, hasDropdown, mergedLabel, mergedTip, noticeChips,
  undoParts, undoTruncated, type NoticeSnapshot,
} from '../../src/components/noticeLayout'
import UndoRow from '../../src/components/UndoRow.vue'
import { useAnnotationStore } from '../../src/stores/annotation'
import { tipLang, tipText } from '../../src/i18n/tipText'

vi.mock('../../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  return Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
})

const none: NoticeSnapshot = {
  scanBlock: false, saveReasons: null, pageOutdated: false, annotations: null, fingerprintMismatch: false, conflicts: 0, sameName: null,
  url: false, dormantDrafts: 0, otherRound: null,
}
const all: NoticeSnapshot = {
  scanBlock: false, saveReasons: 2, pageOutdated: true, annotations: 'load_failed', fingerprintMismatch: true, conflicts: 3, sameName: 1,
  url: true, dormantDrafts: 1, otherRound: { pattern: 'bottom_burst', stepName: 'ask' },
}

describe('分类', () => {
  it('九种提示各落进一类', () => {
    expect({
      save: NOTICE_CLASS.save,
      annotations: NOTICE_CLASS.annotations, fingerprint: NOTICE_CLASS.fingerprint,
      conflict: NOTICE_CLASS.conflict, same_name: NOTICE_CLASS.same_name, url: NOTICE_CLASS.url,
      deleted: NOTICE_CLASS.deleted, to_text: NOTICE_CLASS.to_text, merge: NOTICE_CLASS.merge,
    }).toEqual({
      save: 'rejected',
      annotations: 'status', fingerprint: 'status',
      conflict: 'list', same_name: 'list', url: 'list',
      deleted: 'undo', to_text: 'undo', merge: 'undo',
    })
    expect(NOTICE_CLASS.dormant_drafts).toBe('list')
    expect(NOTICE_CLASS.other).toBe('other')
    expect(NOTICE_CLASS.page).toBe('status')
  })

  it('标注块:被拒最前,其次状态、清单;状态小块不带 ▾、没有下拉', () => {
    const chips = noticeChips(all)
    expect(chips.map(c => c.kind)).toEqual(['save', 'page', 'annotations', 'fingerprint', 'conflict', 'same_name', 'url', 'other'])
    expect(chips.map(chipLabel)).toEqual(['save rejected 2 ▾', 'page outdated', 'annotations load_failed', 'data_fingerprint mismatched',
      'conflict 3 ▾', 'same_name 1 ▾', 'url 1 ▾', 'other bottom_burst ask ▾'])
    expect(chips.filter(c => !hasDropdown(c.kind)).map(c => c.kind)).toEqual(['page', 'annotations', 'fingerprint'])
    // 合成的下拉里每一节的头一行:同小块上的字,不带 ▾
    expect(chips.map(chipHead)).toEqual(['save rejected 2', 'page outdated', 'annotations load_failed', 'data_fingerprint mismatched',
      'conflict 3', 'same_name 1', 'url 1', 'other bottom_burst ask'])
    // other 的名字是用户起的,另成一段(画成浅灰底)
    expect(chipPieces(chips[7], true)).toEqual({ key: 'other', name: 'bottom_burst', rest: 'ask ▾' })
    expect(chipPieces(chips[4], true)).toEqual({ key: 'conflict', name: null, rest: '3 ▾' })
    expect(noticeChips(none)).toEqual([])
  })

  it('扫描块只摆扫描的通知(dormant_drafts),标注的通知不摆', () => {
    expect(noticeChips({ ...all, scanBlock: true }).map(chipLabel)).toEqual(['dormant_drafts 1 ▾'])
    expect(noticeChips({ ...none, scanBlock: true })).toEqual([])
    expect(noticeChips({ ...none, dormantDrafts: 2 })).toEqual([])
  })
})

describe('合并', () => {
  it('第 0 步各自一块;从第 1 步起合成 notices N,N 是块数,下拉里按先后全列', () => {
    const chips = noticeChips({ ...none, conflicts: 3, sameName: 2, fingerprintMismatch: true })
    expect(MERGE_LEVEL).toBe(1)
    expect(fitNotices(chips, 0).merged).toBeNull()
    for (let lv = 1; lv < FIT_LEVELS; lv++) {
      const f = fitNotices(chips, lv)
      expect(mergedLabel(f.merged!)).toBe('notices 3 ▾')
      expect(f.merged!.chips.map(c => c.kind)).toEqual(['fingerprint', 'conflict', 'same_name'])
    }
  })

  it('撤销那一行永不进合并块:合并块里只有小块的种类', () => {
    for (let lv = 0; lv < FIT_LEVELS; lv++) {
      const kinds = fitNotices(noticeChips(all), lv).merged?.chips.map(c => NOTICE_CLASS[c.kind]) ?? []
      expect(kinds).not.toContain('undo')
    }
  })

  it('被拒在里面时合成块标为自己展开,不在时不标', () => {
    expect(fitNotices(noticeChips(all), 1).merged!.autoOpen).toBe(true)
    expect(fitNotices(noticeChips({ ...all, saveReasons: null }), 1).merged!.autoOpen).toBe(false)
  })

  it('没有小块时不合出空块', () => {
    expect(fitNotices([], 3).merged).toBeNull()
  })
})

describe('撤销那一行的截短次序', () => {
  it('先截名字(短、再收起,连同说明),最后才收种类词;不压时全露', () => {
    const seq = Array.from({ length: FIT_LEVELS }, (_, lv) => undoParts(lv))
    expect(seq[0]).toEqual({ names: 'full', detailsShown: true, kindShown: true })
    expect(seq.map(p => p.names)).toEqual(['full', 'full', 'short', 'hidden', 'hidden'])
    // 种类词收起时,名字和说明早已收起;名字没收起时种类词一定在
    for (const p of seq) {
      if (!p.kindShown) expect([p.names, p.detailsShown]).toEqual(['hidden', false])
      if (p.names !== 'hidden') expect(p.kindShown).toBe(true)
    }
    expect(seq[FIT_LEVELS - 1]).toEqual({ names: 'hidden', detailsShown: false, kindShown: false })
    expect(seq.map(undoTruncated)).toEqual([false, false, true, true, true])
    expect(undoParts(99)).toEqual(seq[FIT_LEVELS - 1])
  })
})

describe('悬停两版', () => {
  afterEach(() => { tipLang.value = 'en' })

  it('notices N:写合了几块、是哪几种', () => {
    const m = fitNotices(noticeChips({ ...none, conflicts: 1, sameName: 2 }), 1).merged!
    expect(tipText(mergedTip(m))).toBe('notices: 2 folded together because the page header is too narrow '
      + '(conflict, same_name); click to list them')
    tipLang.value = 'zh'
    expect(tipText(mergedTip(m))).toBe('notices：页头放不下，2 块合在一起（conflict, same_name）；点开全列出来')
  })
})

describe('撤销那一行(UndoRow)', () => {
  beforeEach(() => { setActivePinia(createPinia()); localStorage.clear() })
  afterEach(() => { tipLang.value = 'en' })

  function withDeletion() {
    const ann = useAnnotationStore()
    ann.lastDeletion = { intent: () => [], removed: [{ kind: 'box', id: 'b-pc-1',
      value: { id: 'b-pc-1', symbol: 'AAPL', start: '2025-01-02', end: '2025-01-09', feature: null } }] } as any
    return ann
  }

  it('undo、ok 不带可收起的类名(名字 nm、说明 dt、种类词 kd),压到底也露着', () => {
    withDeletion()
    const w = mount(UndoRow, { props: { parts: undoParts(FIT_LEVELS - 1) } })
    const row = w.get('[data-testid="notice-undo"]')
    for (const id of ['notice-undo-btn', 'notice-undo-ok']) {
      const cls = row.get(`[data-testid="${id}"]`).classes()
      expect(cls.some(c => ['nm', 'dt', 'kd'].includes(c))).toBe(false)
    }
    expect(row.findAll('.kd').map(e => e.text())).toEqual(['deleted', 'box'])
    expect(row.findAll('.nm').map(e => e.text())).toEqual(['AAPL 2025-01-02 – 2025-01-09'])
  })

  it('有几段收起时,整行与 undo、ok 的悬停先写整行说明,再写原来那句;不收起时只写后者', async () => {
    withDeletion()
    const w = mount(UndoRow, { props: { parts: undoParts(0) } })
    const tip = (id: string) => w.get(`[data-testid="${id}"]`).attributes('title')
    expect(tip('notice-undo')).toBe('undo the last delete: puts the deleted objects back under their old ids; '
      + 'changes made since then are kept')
    expect(tip('notice-undo-btn')).toBe('put back what this delete removed')
    await w.setProps({ parts: undoParts(FIT_LEVELS - 1) })
    const desc = 'deleted box AAPL 2025-01-02 – 2025-01-09\n'
    expect(tip('notice-undo')).toBe(desc
      + 'undo the last delete: puts the deleted objects back under their old ids; changes made since then are kept')
    expect(tip('notice-undo-btn')).toBe(`${desc}put back what this delete removed`)
    expect(tip('notice-undo-ok')).toBe(`${desc}hide; this delete can no longer be undone`)
    tipLang.value = 'zh'
    await nextTick()
    expect(tip('notice-undo')).toBe(`${desc}撤销最近一次删除：把删掉的对象按原来的编号放回；之后做的修改都保留`)
    expect(tip('notice-undo-btn')).toBe(`${desc}放回这次删掉的东西`)
  })
})
