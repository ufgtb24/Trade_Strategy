import { describe, it, expect, beforeEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { flushPromises } from '@vue/test-utils'
import { useScanStore } from '../src/stores/scan'
import { useLeaveDraftStore } from '../src/stores/leaveDraft'
import { useViewStore } from '../src/stores/view'
import * as api from '../src/api'

describe('scan store · rename + open(name)', () => {
  beforeEach(() => { setActivePinia(createPinia()) })

  it('rename 调 renameScan 并刷新 history', async () => {
    const renameSpy = vi.spyOn(api, 'renameScan').mockResolvedValue({ name: '新名字' })
    const listSpy = vi.spyOn(api, 'listScans').mockResolvedValue([
      { name: '新名字', scan_ts: '20260729T100000', pattern_ids: ['bo_only'],
        hit_stocks: 1, total: 10, size: 100, partial: false, per_pattern: {} },
    ])
    const s = useScanStore()
    await s.rename('old', '新名字')
    expect(renameSpy).toHaveBeenCalledWith('old', '新名字')
    expect(listSpy).toHaveBeenCalled()
    expect(s.history[0].name).toBe('新名字')
  })

  it('open(name) 调 loadScan(name)', async () => {
    const loadSpy = vi.spyOn(api, 'loadScan').mockResolvedValue({
      pattern_ids: [], per_pattern: {}, scan: {
        scan_ts: '20260729T100000', name: 'myexp', start_date: '', end_date: '',
        workers: 1, scanned: 0, hit_stocks: 0, errors: 0, dataset_dir: '',
        win_start: '', win_end: '', label_horizon: 20,
      } as any, results: [],
    } as any)
    const s = useScanStore()
    await s.open('myexp')
    expect(loadSpy).toHaveBeenCalledWith('myexp')
  })

  it('扫描跑完自动打开结果;有没存的字时不打开(不替他换走),只刷新历史', async () => {
    vi.spyOn(api, 'startScan').mockResolvedValue({ scan_id: 'x' } as any)
    const listSpy = vi.spyOn(api, 'listScans').mockResolvedValue([])
    vi.spyOn(api, 'loadScan').mockResolvedValue({ name: 'r1' } as any)
    const put = vi.spyOn(useViewStore(), 'loadScanFile').mockImplementation(() => {})
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(false)
    let done!: (e: any) => void
    vi.spyOn(api, 'streamScan').mockImplementation(((_id: string, on: any) => { done = on; return { close() {} } }) as any)
    const s = useScanStore()
    let dirty = true
    useLeaveDraftStore().hold('note', { dirty: () => dirty, drop: () => {} })
    await s.run({} as any)
    listSpy.mockClear()
    done({ type: 'done', name: 'r1' })
    await flushPromises()
    expect([put.mock.calls.length, listSpy.mock.calls.length, ask.mock.calls.length]).toEqual([0, 1, 0])
    dirty = false
    done({ type: 'done', name: 'r1' })
    dirty = true                                               // 读结果的这会儿又写了字
    await flushPromises()
    expect(put).not.toHaveBeenCalled()
    // 他自己点开的:问一声,不要就不换
    expect([await s.open('r1'), ask.mock.calls.length, put.mock.calls.length]).toEqual([false, 1, 0])
    ask.mockReturnValue(true)
    expect([await s.open('r1'), put.mock.calls.length]).toEqual([true, 1])
    ask.mockRestore()
  })
})
