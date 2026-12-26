// 页头上标注工具的毛病两个按钮(components/RepairsNav.vue)与维修看板(components/RepairBoard.vue),状态在 stores/repairs.ts:
// - board 一直都在(进度没取到、取失败、没有毛病时也在),是到看板页的链接;
// - needs you N 是「等你」那组的件数,0 件、读不到时不出现;有等他看图的(看板上有得看)点了到看板,那几行到了就展开;没有的,只牵涉一个窗口的点了直接去(几件都在它那里也一样),牵涉几个的展开单子,点哪行去哪个;
// - 去不成的不问后端,直接写怎么办;到了还要自己点标签的、后端说没去成的、已经不在看板上的、后端没应答的,各写一句;能粘贴的一行有 copy;
// - 看板:空的组不出现,今天换上的折叠着,一件都没有时写一句,读不到时写明、上一次的照旧留着,读不出的记录另列;
// - 看板:带着正文的行点得开(整行都能点),看改了什么和图;自己刷新、换了组不收;图没取到写一句;别处的网址不当图取;
// - 看得见时按各自的间隔重取;悬停与说明句中英两版。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, enableAutoUnmount } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import RepairBoard from '../../src/components/RepairBoard.vue'
import RepairsNav from '../../src/components/RepairsNav.vue'
import TopBar from '../../src/components/TopBar.vue'
import { YOURS_WORD, shownParts, type RepairGroup, type RepairRow, type Seat } from '../../src/annotate/repairs'
import { HttpError } from '../../src/api'
import * as api from '../../src/api'
import { setTipLang } from '../../src/i18n/tipText'
import { usePopoverStore } from '../../src/stores/popovers'
import { POLL_MS } from '../../src/stores/progress'

vi.mock('../../src/api', async (original) => ({
  HttpError: ((await original()) as any).HttpError,
  getSymbols: vi.fn(() => Promise.resolve([])),
  getProgress: vi.fn(() => Promise.resolve({ patterns: {} })),
  getRepairs: vi.fn(),
  postRepairJump: vi.fn(),
}))
enableAutoUnmount(afterEach)

const TAB = { en: 'click the tab yourself', zh: '到了以后自己点那个标签' }
const seat = (session: string | null, name = '维修窗口', more: Partial<Seat> = {}): Seat =>
  ({ session, name, how: 'jump', say: null, paste: null, ...more })
const CLOSED = seat(null, '客服', { how: 'closed', say: { en: 'not open; paste this:', zh: '没开着，粘贴这一行：' }, paste: 'cd /x && claude' })
const row = (text: string, to: Seat | null, kind = 'review', more: Partial<RepairRow> = {}): RepairRow =>
  ({ kind, no: 63, word: `叫法 ${kind}`, text, quote: null, noted: '12-23', why: `为什么 ${text}`, to, shown: null, ...more })
const groups = (g: Partial<Record<RepairGroup['group'], RepairRow[]>>): RepairGroup[] =>
  ([['yours', '等你'], ['going', '不用你管'], ['held', '你说了才修'], ['landed', '今天换上的']] as const)
    .map(([group, name]) => ({ group, name, rows: g[group] ?? [] }))
const answer = (g: Parameters<typeof groups>[0], problems: string[] = []) =>
  vi.mocked(api.getRepairs).mockResolvedValue({ groups: groups(g), problems })

async function mounted(what: any) {
  const w = mount(what, { attachTo: document.body })
  await flushPromises()
  return w
}
const get = (w: any, id: string) => w.get(`[data-testid="${id}"]`)
const has = (w: any, id: string): boolean => w.find(`[data-testid="${id}"]`).exists()
const click = async (el: any) => { await el.trigger('click'); await flushPromises() }

beforeEach(() => { setActivePinia(createPinia()); setTipLang('en'); vi.clearAllMocks(); document.body.innerHTML = '' })

describe('页头 · board 与 needs you', () => {
  it('board 一直都在,另开一个标签页;没有等他的、读不到时没有 needs you;进度取失败也不影响', async () => {
    answer({ going: [row('在修', seat('s-1'), 'fixing')] })
    const w = await mounted(TopBar)
    expect([get(w, 'board-link').attributes('href'), get(w, 'board-link').attributes('target')]).toEqual(['/board.html', 'path2_repair_board'])
    expect(get(w, 'board-link').text()).toBe('board ↗')
    expect(has(w, 'needs-you')).toBe(false)
    w.unmount()
    setActivePinia(createPinia())
    vi.mocked(api.getRepairs).mockRejectedValue(new Error('没起'))
    vi.mocked(api.getProgress).mockRejectedValueOnce(new Error('没起'))
    const w2 = await mounted(TopBar)
    expect(has(w2, 'next-status') && has(w2, 'board-link')).toBe(true)
    expect(has(w2, 'needs-you')).toBe(false)
  })

  it('有等他看图的:点了到看板那个标签页,几个窗口也一样;没存正文的看板上没得看,照旧去窗口', async () => {
    const went = vi.spyOn(window, 'open').mockReturnValue(null)
    answer({ yours: [row('甲', seat('s-1'), 'review', { shown: '好了' }), row('乙', seat('s-2', '维修窗口 2'), 'decide')] })
    const w = await mounted(RepairsNav)
    const btn = () => get(w, 'needs-you')
    expect(btn().text()).toBe('needs you 2')
    expect(btn().attributes('title')).toBe(
      'needs you: problems of the annotation tool waiting for you. Click to open the board: the ones with screenshots to look at are unfolded there')
    setTipLang('zh')
    await flushPromises()
    expect(btn().attributes('title')).toBe('needs you：标注工具有几件在等你。点一下到维修看板，等你看图的几件都展开着')
    const el = btn().element
    await click(btn())
    expect(went.mock.calls).toEqual([['/board.html#look', get(w, 'board-link').attributes('target')]])
    expect(has(w, 'needs-you-list')).toBe(false)
    expect(api.postRepairJump).not.toHaveBeenCalled()
    answer({ yours: [row('甲', seat('s-1'))] })
    vi.mocked(api.postRepairJump).mockResolvedValue(seat('s-1'))
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(btn().element).toBe(el)                                          // 去处变了还是同一个按钮,按到一半不会丢
    await click(btn())
    expect([went.mock.calls.length, vi.mocked(api.postRepairJump).mock.calls]).toEqual([1, [['s-1']]])
    went.mockRestore()
  })

  it('只牵涉一个窗口:点了直接去,不展开单子,几件也一样;悬停写去哪', async () => {
    answer({ yours: [row('甲', seat('s-1')), row('乙', seat('s-1'), 'decide')] })
    vi.mocked(api.postRepairJump).mockResolvedValue(seat('s-1'))
    const w = await mounted(RepairsNav)
    const btn = get(w, 'needs-you')
    expect(btn.text()).toBe('needs you 2')
    expect(btn.attributes('title')).toBe('needs you: problems of the annotation tool waiting for you. Click to go to the window 「维修窗口」')
    await click(btn)
    expect(vi.mocked(api.postRepairJump).mock.calls).toEqual([['s-1']])
    expect(has(w, 'needs-you-list')).toBe(false)
    setTipLang('zh')
    await flushPromises()
    expect(btn.attributes('title')).toBe('needs you：标注工具有几件在等你。点一下到「维修窗口」窗口去')
  })

  it('一个窗口、去了还要自己点标签,或本来就去不成的:展开单子写怎么办,去不成的不问后端', async () => {
    answer({ yours: [row('甲', seat('s-1', '维修窗口', { how: 'tab', say: TAB }))] })
    vi.mocked(api.postRepairJump).mockResolvedValue(seat('s-1', '维修窗口', { how: 'tab', say: TAB }))
    const w = await mounted(RepairsNav)
    await click(get(w, 'needs-you'))
    expect(get(w, 'seat-note').text()).toBe(TAB.en)
    setTipLang('zh')
    await flushPromises()
    expect(get(w, 'seat-note').text()).toBe(TAB.zh)
    await click(get(w, 'needs-you'))
    expect(has(w, 'needs-you-list')).toBe(false)
    w.unmount()
    setActivePinia(createPinia())
    vi.mocked(api.postRepairJump).mockClear()
    answer({ yours: [row('没人在修的', CLOSED, 'stalled')] })
    const w2 = await mounted(RepairsNav)
    await click(get(w2, 'needs-you'))
    expect(get(w2, 'seat-paste').text()).toBe('cd /x && claude')
    expect(api.postRepairJump).not.toHaveBeenCalled()
  })

  it('牵涉几个窗口:展开单子,一行一件写做什么、哪件、去哪个窗口,点哪行去哪个;都没了自己收起', async () => {
    answer({ yours: [row('日期拨到哪天就停在哪天', seat('s-1'), 'review', { quote: '拨不到 1-31' }), row('逐天题并成一道', seat('s-2', '维修窗口 2'), 'decide'),
                     row('以后才有的状态', seat('s-2', '维修窗口 2'), 'brand_new')] })
    vi.mocked(api.postRepairJump).mockResolvedValue(seat('s-2', '维修窗口 2'))
    const w = await mounted(RepairsNav)
    await click(get(w, 'needs-you'))
    expect(api.postRepairJump).not.toHaveBeenCalled()
    const rows = () => w.findAll('[data-testid="needs-you-row"]')
    expect(rows().map((r: any) => r.text())).toEqual([
      'review日期拨到哪天就停在哪天go to 维修窗口 ↗', 'decide逐天题并成一道go to 维修窗口 2 ↗', '叫法 brand_new以后才有的状态go to 维修窗口 2 ↗'])
    expect(rows()[0].attributes('title')).toBe(`${YOURS_WORD.review.tip.en}\nnoted as: 拨不到 1-31`)
    await click(rows()[1])
    expect(vi.mocked(api.postRepairJump).mock.calls).toEqual([['s-2']])
    expect(has(w, 'seat-note')).toBe(false)
    answer({})
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(has(w, 'needs-you') || has(w, 'needs-you-list')).toBe(false)
    expect(usePopoverStore().current).toBeNull()
  })

  it('点了去、那件刚变了(404)、后端答了却没做成、没应答:各写一句,并重取', async () => {
    answer({ yours: [row('甲', seat('s-1')), row('乙', seat('s-2'))] })
    const w = await mounted(RepairsNav)
    await click(get(w, 'needs-you'))
    for (const [err, say] of [[new HttpError('x', 404), 'not switched: this one has just changed; the list below is up to date'],
                              [new HttpError('x', 503, 'git 出错了'), 'not switched: git 出错了'],
                              [new Error('断了'), 'not switched: the backend of the annotation tool did not answer']] as const) {
      vi.mocked(api.postRepairJump).mockRejectedValueOnce(err)
      const before = vi.mocked(api.getRepairs).mock.calls.length
      await click(w.findAll('[data-testid="needs-you-row"]')[0])
      expect(get(w, 'seat-note').text()).toBe(say)
      expect(vi.mocked(api.getRepairs).mock.calls.length).toBe(before + 1)
    }
  })

  it('页面看得见时每分钟重取;看不见时不取;拿掉以后不再取', async () => {
    vi.useFakeTimers()
    const seen = vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('visible')
    try {
      answer({})
      const w = await mounted(RepairsNav)
      answer({ yours: [row('甲', seat('s-1'))] })
      await vi.advanceTimersByTimeAsync(POLL_MS)
      expect(get(w, 'needs-you').text()).toBe('needs you 1')
      seen.mockReturnValue('hidden')
      await vi.advanceTimersByTimeAsync(3 * POLL_MS)
      expect(api.getRepairs).toHaveBeenCalledTimes(2)
      seen.mockReturnValue('visible')
      w.unmount()
      await vi.advanceTimersByTimeAsync(3 * POLL_MS)
      window.dispatchEvent(new Event('focus'))
      expect(api.getRepairs).toHaveBeenCalledTimes(2)
    } finally {
      seen.mockRestore()
      vi.useRealTimers()
    }
  })
})

describe('维修看板', () => {
  const rowsIn = (w: any, group: string) => get(w, `board-${group}`).findAll('[data-testid="board-row"]').map((r: any) => r.text())

  it('四组照后端给的排,每行六格;空的组不出现;今天换上的折叠着,点开才看得到', async () => {
    answer({ yours: [row('甲', seat('s-1'))], going: [row('在另一台', null, 'away')], landed: [row('乙', null, 'landed')] })
    const w = await mounted(RepairBoard)
    expect(w.findAll('section').map((s: any) => s.attributes('data-testid'))).toEqual(['board-yours', 'board-going', 'board-landed'])
    expect(get(w, 'board-yours').get('h2').text()).toBe('等你 1')
    expect(rowsIn(w, 'yours')).toEqual(['#63叫法 review甲12-23 记下去「维修窗口」 ↗为什么 甲'])
    expect(rowsIn(w, 'going')).toEqual(['#63叫法 away在另一台12-23 记下为什么 在另一台'])
    expect(get(w, 'board-landed').text()).toBe('▸今天换上的 1')
    await click(get(w, 'board-landed-fold'))
    expect(rowsIn(w, 'landed')).toEqual(['#63叫法 landed乙12-23 记下为什么 乙'])
    expect(get(w, 'board-going').find('[data-testid="board-go"]').exists()).toBe(false)
    expect(get(w, 'board-read-at').attributes('title')).toBe('read again by itself every 5 seconds')
    expect(get(w, 'board-read-at').text()).toMatch(/^最后读取 \d\d:\d\d:\d\d$/)
    expect(has(w, 'board-none') || has(w, 'board-failed') || has(w, 'board-problems')).toBe(false)
  })

  it('点去那个窗口;去不成的在那一行下面写怎么办,能粘贴的一行有 copy', async () => {
    answer({ yours: [row('甲', seat('s-1'))], held: [row('攒着的', CLOSED, 'piled')] })
    vi.mocked(api.postRepairJump).mockResolvedValue(seat('s-1'))
    const wrote: string[] = []
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (t: string) => { wrote.push(t) } } })
    const w = await mounted(RepairBoard)
    await click(get(w, 'board-yours').get('[data-testid="board-go"]'))
    expect(vi.mocked(api.postRepairJump).mock.calls).toEqual([['s-1']])
    expect(has(w, 'seat-note')).toBe(false)
    expect(get(w, 'board-held').get('[data-testid="board-go"]').attributes('title')).toBe('not open; paste this:\nto have it fixed, say 「修 63」 there')
    await click(get(w, 'board-held').get('[data-testid="board-go"]'))
    expect(get(w, 'board-held').find('[data-testid="seat-note"]').exists()).toBe(true)
    await click(get(w, 'seat-copy'))
    expect([wrote, get(w, 'seat-copy').text()]).toEqual([['cd /x && claude'], 'copied'])
  })

  it('带着正文的行点得开:字和图照原来的先后,再点收起;去窗口的按钮不算点它;自己刷新、换了组不收;没有正文的点不开', async () => {
    const LINK = 'http://127.0.0.1:5190/1226-010203-abcdef/1.png'
    const shown = `拨得到 1-31 了\n${LINK}\n\n存下的也是`
    answer({ yours: [row('甲', seat('s-1'), 'review', { no: 1, shown }), row('丙', seat('s-1'), 'decide', { no: 3 })] })
    vi.mocked(api.postRepairJump).mockResolvedValue(seat('s-1'))
    const w = await mounted(RepairBoard)
    expect(rowsIn(w, 'yours').map((t: string) => t.slice(0, 3))).toEqual(['▸#1', '#3叫'])
    await click(get(w, 'board-go'))
    expect(has(w, 'board-shown')).toBe(false)
    await click(w.findAll('.cells')[1])
    expect(has(w, 'board-shown')).toBe(false)
    await click(w.findAll('.cells')[0])
    const parts = () => [...get(w, 'board-shown').element.children].map((e: any) => e.tagName === 'A' ? e.querySelector('img').getAttribute('src')
      : e.textContent.replace(/\s*去「[^」]+」 ↗$/, ''))
    const LAST = '对，就到「维修窗口」回「好」；不对，说「#1」哪里不对'
    expect(parts()).toEqual(['拨得到 1-31 了', LINK, '存下的也是', LAST])
    expect(get(w, 'board-open').attributes('aria-expanded')).toBe('true')
    vi.mocked(api.postRepairJump).mockResolvedValue(seat('s-1', '维修窗口', { how: 'tab', say: TAB }))
    await click(get(w, 'board-go-end'))                                     // 看到底了直接去;要他做什么写在这个按钮下面
    expect(get(w, 'board-shown').get('[data-testid="seat-note"]').text()).toBe(TAB.zh)
    expect(w.findAll('[data-testid="seat-note"]')).toHaveLength(1)
    vi.mocked(api.postRepairJump).mockResolvedValue(seat('s-1'))
    await click(get(w, 'board-go-end'))
    expect(has(w, 'seat-note')).toBe(false)
    await get(w, 'board-shown').get('img').trigger('error')
    expect(parts()).toEqual(['拨得到 1-31 了', '图打不开：只有出图的那台电脑上有，重启过也打不开。要看，到「维修窗口」说「#1 的图重新贴」', '存下的也是', LAST])
    await click(get(w, 'board-open'))
    await click(get(w, 'board-open'))                                       // 重新点开:再取一次
    expect(parts()[1]).toBe(LINK)
    const range = document.createRange()                                    // 正文里选着字:▾ 照样收得起,点整行不算
    range.selectNodeContents(get(w, 'board-shown').get('.words').element)
    window.getSelection()!.addRange(range)
    await click(w.findAll('.cells')[0])
    expect(has(w, 'board-shown')).toBe(true)
    await click(get(w, 'board-open'))
    expect(has(w, 'board-shown')).toBe(false)
    window.getSelection()!.removeAllRanges()
    await click(get(w, 'board-open'))
    answer({ yours: [row('甲', seat(null, '维修窗口', { how: 'elsewhere' }), 'review', { no: 1, shown })] })
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    await get(w, 'board-shown').get('img').trigger('error')
    expect(parts()[1]).toBe('图打不开：只有出图的那台电脑上有，重启过也打不开。到那台电脑上看')
    answer({ yours: [row('甲', seat('s-1'), 'review', { no: 1, shown: '好了' }), row('丙', seat('s-1'), 'review', { no: 3 }), row('丁', seat('s-2', '维修窗口 2'))] })
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(parts()).toEqual(['好了', '等你看图的 2 件都对，就到「维修窗口」回「好」；这件不对，说「#1」哪里不对'])
    answer({ landed: [row('甲', null, 'landed', { no: 1, shown: '拨得到 1-31 了' })] })
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    await click(get(w, 'board-landed-fold'))
    expect(parts()).toEqual(['拨得到 1-31 了'])
    await click(get(w, 'board-open'))
    expect(has(w, 'board-shown')).toBe(false)
  })

  it('从 needs you 过来的:等他看图的几行取到就展开;收起以后再点一次又展开;自己打开的不展开', async () => {
    window.scrollTo = vi.fn() as any
    const rows = [row('甲', seat('s-1'), 'review', { no: 1, shown: '甲好了' }), row('乙', seat('s-1'), 'decide', { no: 3 }),
                  row('丙', seat('s-2'), 'review', { no: 5, shown: '丙好了' })]
    answer({ yours: rows, landed: [row('丁', null, 'landed', { no: 7, shown: '丁好了' })] })
    const open = (w: any) => w.findAll('[data-testid="board-shown"] .words').map((x: any) => x.text())
    const w0 = await mounted(RepairBoard)
    expect(open(w0)).toEqual([])
    w0.unmount()
    setActivePinia(createPinia())
    location.hash = '#look'
    const w = await mounted(RepairBoard)
    expect(open(w)).toEqual(['甲好了', '丙好了'])
    expect(location.hash).toBe('')
    await click(get(w, 'board-open'))
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(open(w)).toEqual(['丙好了'])                                      // 自己刷新不再展开
    expect(get(w, 'board-shown').get('.say').text()).toContain('对，就到「维修窗口」回「好」')      // 同名、另一段对话的不数进来
    location.hash = '#look'
    window.dispatchEvent(new Event('hashchange'))
    await flushPromises()
    expect(open(w)).toEqual(['甲好了', '丙好了'])
  })

  it('正文里只有本机发图服务的链接当图,别的网址照字写', () => {
    expect(shownParts('http://127.0.0.1:5190/a/1.png\nhttp://localhost:5191/a/2.jpg')).toEqual(
      [{ image: 'http://127.0.0.1:5190/a/1.png' }, { image: 'http://localhost:5191/a/2.jpg' }])
    expect(shownParts('看 https://example.com/1.png 和 /tmp/1.png')).toEqual([{ text: '看 https://example.com/1.png 和 /tmp/1.png' }])
    expect(shownParts('第一行\n  缩进的')).toEqual([{ text: '第一行\n  缩进的' }])
  })

  it('点了去、那件刚变了(404):写在最上面,那一行没了也看得到;单子换成新的', async () => {
    answer({ yours: [row('甲', seat('s-1'))] })
    const w = await mounted(RepairBoard)
    answer({ going: [row('甲', seat('s-1'), 'fixing')] })
    vi.mocked(api.postRepairJump).mockRejectedValue(new HttpError('x', 404))
    await click(get(w, 'board-go'))
    expect(get(w, 'seat-note').text()).toBe('没切过去：这一件刚变了，下面已经是新的')
    expect(has(w, 'board-yours')).toBe(false)
  })

  it('一件都没有写一句;读不到写明、上一次的留着;读不出的记录另列', async () => {
    answer({ landed: [row('乙', null, 'landed')] }, ['x.bug：读不出'])
    const w = await mounted(RepairBoard)
    expect(get(w, 'board-none').text()).toBe('没有在修的，也没有等你的')
    expect(get(w, 'board-problems').text()).toContain('有 1 条记录读不出，上面没有它们：x.bug：读不出')
    vi.mocked(api.getRepairs).mockRejectedValue(new Error('断了'))
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(get(w, 'board-failed').text()).toBe('读不到：标注工具的后端没应答，下面是上一次读到的')
    expect(has(w, 'board-landed')).toBe(true)
    vi.mocked(api.getRepairs).mockRejectedValue(new HttpError('x', 503, 'git 出错了'))
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(get(w, 'board-failed').text()).toBe('读不到：git 出错了，下面是上一次读到的')
    w.unmount()
    setActivePinia(createPinia())
    vi.mocked(api.getRepairs).mockRejectedValue(new Error('断了'))
    const w2 = await mounted(RepairBoard)
    expect(get(w2, 'board-failed').text()).toBe('读不到：标注工具的后端没应答')
    expect(has(w2, 'board-none')).toBe(false)
  })
})
