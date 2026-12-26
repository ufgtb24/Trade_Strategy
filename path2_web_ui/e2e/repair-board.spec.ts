import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { execFileSync, spawn, type ChildProcess } from 'node:child_process'
import { chmodSync, copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { apiBase } from './ports'

/**
 * 维修看板(board.html,components/RepairBoard.vue)与标注页头的 board、needs you N(components/RepairsNav.vue):
 * 1. 看板:四组、每行六格照后端给的,哪天记下的按这台的钟;长的截短、不撑出去;今天换上的点开才看得到;等他看图的、今天换上的那一行点得开,
 *    看得到改了什么和图,自己刷新不收,图没了写一句;点「去」真的发到后端、到的是那个窗口;
 *    另一个对话也开在同一个终端窗口里的,写着自己点标签;客服没开着的给一行能粘贴的;一件都没有时写一句。
 * 2. 页头:没有事等他时只有 board;有等他看图的,点 needs you 到看板那一页,那几行展开着,看板开着时再点一次也一样、不另开一页;没有要看图的,一个窗口
 *    等他时直接去、不展开单子,两个窗口时展开单子,点哪行去哪个;单子不出窗口。1640 宽(用户的窗口大小)下页头是一行。
 *
 * 临时后端(e2e/annotationBackend.py),毛病记录、归哪个窗口由 e2e/repairRecords.py 造。对话的进程是这里起的 sleep(窗口号写在它的环境里),把窗口调到
 * 最前的命令是假的,只记下窗口号:绝不真切窗口,也不问用户开着哪些对话。
 * 截图挂在测试结果里(board-*.png、header-*.png);PATH2_E2E_SHOTS 给了目录时另复制一份。
 */

/** 这台的钟上,几天前是几月几日;不是今年的带年份 */
const day = (ago: number) => {
  const d = new Date(), year = d.getFullYear()
  d.setDate(d.getDate() - ago)
  return `${d.getFullYear() === year ? '' : `${d.getFullYear()}-`}${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} 记下`
}
const [ONE, TWO, DESK, TALK, , OTHER] = [1, 2, 3, 4, 5, 6].map(i => `${i}0000000-aaaa-bbbb-cccc-000000000000`)
type Talk = [session: string, name: string, window: number, status: string]
const WINDOW_1: Talk = [ONE, '维修窗口', 111, 'busy'], WINDOW_2: Talk = [TWO, '维修窗口 2', 222, 'busy'], SUPPORT: Talk = [DESK, '客服', 333, 'idle']

let backend: Backend | null = null
const started: ChildProcess[] = []
const went = () => {
  const f = join(backend!.root, 'desk/went')
  return existsSync(f) ? readFileSync(f, 'utf8').trim().split('\n') : []
}

/** 摆一套毛病记录和开着的对话(见 repairRecords.py) */
function setUp(which: 'none' | 'pick' | 'picks' | 'look' | 'board' | 'rest', talks: Talk[]) {
  const rows = talks.map(([sessionId, name, window, status], startedAt) => {
    const p = spawn('sleep', ['300'], { env: { PATH: '/usr/bin:/bin', DISPLAY: ':7', WINDOWID: String(window) }, stdio: 'ignore' })
    started.push(p)
    return { pid: p.pid, sessionId, name, status, startedAt }
  })
  execFileSync('uv', ['run', 'python', join(HERE, 'repairRecords.py'), backend!.root, which, JSON.stringify(rows)], { cwd: REPO })
}

async function shot(page: Page, testInfo: TestInfo, name: string, clip?: { x: number; y: number; width: number; height: number }) {
  const path = testInfo.outputPath(name)
  await page.screenshot({ path, scale: 'device', ...(clip ? { clip } : { fullPage: true }) })
  await testInfo.attach(name, { path, contentType: 'image/png' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) { mkdirSync(dir, { recursive: true }); copyFileSync(path, join(dir, name)) }
}

test.beforeAll(async () => {
  test.setTimeout(300_000)
  backend = await startBackend()
  const bin = join(backend.root, 'desk/bin')
  mkdirSync(bin, { recursive: true })
  writeFileSync(join(bin, 'raise-window'), `#!/bin/bash\necho "$1" >> "${join(backend.root, 'desk/went')}"\n`)
  chmodSync(join(bin, 'raise-window'), 0o755)
})
test.afterAll(() => { for (const p of started) p.kill(); stopBackend(backend); backend = null })

test.describe('维修看板', () => {
  test.use({ viewport: { width: 1300, height: 700 }, deviceScaleFactor: 2 })

  test('四组照轮到谁动分,点「去」到那个窗口;去不成的写怎么办;一件都没有时写一句', async ({ page }, testInfo) => {
    const texts = async (id: string) => (await page.getByTestId(id).getByTestId('board-row').allInnerTexts()).map(t => t.replace(/^▸\s*/, '').split(/\n+/))
    setUp('board', [WINDOW_1, WINDOW_2, [OTHER, '别的对话', 222, 'idle']])
    await routeTo(page, backend!)
    await page.goto('/board.html')
    await expect(page.getByTestId('board-yours')).toBeVisible()
    expect(await texts('board-yours')).toEqual([
      ['#7', '看改好的图', '日期拨到哪天就停在哪天，不再变回前一个交易日', day(0), '去「维修窗口」 ↗', '等了 12 分钟'],
      ['#5', '选改法', '逐天题按同一条反馈并成一道', day(1), '去「维修窗口 2」 ↗', '等了 3 分钟']])
    expect((await texts('board-going')).map(r => [r[0], r[1], r[3], r[5]])).toEqual([
      ['#9', '正在修', day(0), '修了 8 分钟'], ['#11', '排队', day(0), '排在「答题时的 note …」后面'],
      ['#1', '等换上', day(3), expect.stringMatching(/你点过头，等这一轮的新版 app 交给你以后换上$/)],
      ['#13', '等换上', day(0), expect.stringMatching(/^(\d\d:\d\d |昨天)你点过头，在等测试$/)]])
    expect((await texts('board-held')).map(r => [r[0], r[1], r[3], r[5]])).toEqual([
      ['#3', '攒着', day(2), expect.stringMatching(/^\d\d-\d\d 起先攒着$/)], ['#19', '还没问你', day(0), '标注时自动记下的'], ['#15', '大件停着', day(0), '5 张票做完 2 张']])
    await expect(page.getByTestId('board-landed')).toHaveText(/^▸\s*今天换上的\s*1$/)
    await shot(page, testInfo, 'board.png')

    await page.getByTestId('board-yours').getByTestId('board-go').first().click()
    await expect.poll(went).toEqual(['111'])
    await expect(page.getByTestId('seat-note')).toHaveCount(0)
    await page.getByTestId('board-yours').getByTestId('board-go').nth(1).click()         // 窗口里还开着别的对话
    await expect(page.getByTestId('seat-note')).toHaveText('切到那个终端窗口了，里面开着几个对话，自己点「维修窗口 2」那个标签')
    expect(went()).toEqual(['111', '222'])
    await page.getByTestId('board-held').getByTestId('board-go').first().click()         // 客服没开着
    await expect(page.getByTestId('seat-paste')).toHaveText(/^cd \S+ && claude --name 客服 "\/annotation-support"$/)
    await page.getByTestId('board-landed-fold').click()
    await expect(page.getByTestId('board-landed').getByTestId('board-row')).toHaveCount(1)
    await expect(page.getByTestId('board-landed').getByTestId('board-row')).toContainText(day(0))
    await shot(page, testInfo, 'board-notes.png')

    // ── 点开那一行:改了什么和图 ──
    const png = await page.screenshot()
    await page.route('http://127.0.0.1:5190/e2e/1.png', r => r.fulfill({ contentType: 'image/png', body: png }))
    const look = page.getByTestId('board-yours').getByTestId('board-row').first()
    await look.locator('.text').click()
    await expect(look.getByTestId('board-shown')).toContainText('存下的也是 1-31：')
    await expect.poll(() => look.locator('img').evaluate((e: HTMLImageElement) => e.naturalWidth)).toBeGreaterThan(0)
    const wide = (await look.locator('img').boundingBox())!, board = (await look.boundingBox())!
    expect(wide.x >= board.x && wide.x + wide.width <= board.x + board.width).toBe(true)
    await shot(page, testInfo, 'board-open.png')
    const read = await page.getByTestId('board-read-at').innerText()
    await expect(page.getByTestId('board-read-at')).not.toHaveText(read, { timeout: 15_000 })        // 自己刷新过了,还开着
    await expect(look.getByTestId('board-shown')).toBeVisible()
    await expect(page.getByTestId('board-yours').getByTestId('board-open')).toHaveCount(1)             // 选改法的那件没有可看的
    await page.getByTestId('board-landed').getByTestId('board-open').click()
    await expect(page.getByTestId('board-landed').getByTestId('board-image-lost')).toHaveText('图打不开：只有出图的那台电脑上有，重启过也打不开。')
    await shot(page, testInfo, 'board-open-landed.png')
    await look.getByTestId('board-open').press('Enter')                                                // 键盘也收得起
    await expect(look.getByTestId('board-shown')).toHaveCount(0)

    await page.setViewportSize({ width: 900, height: 700 })                               // 窄了:长的截短,不撑出去,哪件事还认得出
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    expect((await page.locator('.item .text').first().boundingBox())!.width).toBeGreaterThan(150)

    await page.setViewportSize({ width: 1300, height: 700 })
    setUp('rest', [WINDOW_1, [TWO, '维修窗口 2', 222, 'waiting'], SUPPORT, [TALK, '随便聊聊', 444, 'idle'], [OTHER, '做大件', 555, 'busy']])
    await expect(page.getByTestId('board-yours').getByTestId('board-row')).toHaveCount(4, { timeout: 15_000 })     // 自己刷新
    expect((await texts('board-yours')).map(r => [r[1], r[4]])).toEqual([
      ['点选择框', '去「维修窗口 2」 ↗'], ['大件问你', '去「做大件」 ↗'], ['等你回话', '去「随便聊聊」 ↗'], ['没人在修', '去「客服」 ↗']])
    await shot(page, testInfo, 'board-rest.png')

    setUp('none', [])
    await expect(page.getByTestId('board-none')).toHaveText('没有在修的，也没有等你的', { timeout: 15_000 })
    await expect(page.getByTestId('board-yours')).toHaveCount(0)
  })
})

test.describe('标注页头', () => {
  test.use({ viewport: { width: 1640, height: 850 }, deviceScaleFactor: 2 })

  test('没有事等他、一个窗口、两个窗口、有图要看:页头都是一行;点 needs you 直接去、展开单子或到看板', async ({ page }, testInfo) => {
    const top = { x: 0, y: 0, width: 1640, height: 150 }
    const oneRow = async () => {
      expect(await page.getByTestId('top-bar').getAttribute('data-rows')).toBe('1')
      const bar = (await page.getByTestId('top-bar').boundingBox())!
      for (const id of ['board-link', 'tip-group']) {
        const b = (await page.getByTestId(id).boundingBox())!
        expect(b.y >= bar.y && b.y + b.height <= bar.y + bar.height, id).toBe(true)
      }
    }
    const refocus = () => page.evaluate(() => window.dispatchEvent(new Event('focus')))
    const before = went().length
    setUp('none', [])
    await routeTo(page, backend!)
    await page.goto('/')
    await expect(page.getByTestId('board-link')).toHaveAttribute('href', '/board.html')
    await expect(page.getByTestId('needs-you')).toHaveCount(0)
    await oneRow()
    await shot(page, testInfo, 'header-none.png', top)

    setUp('pick', [WINDOW_1, SUPPORT])
    await refocus()
    await expect(page.getByTestId('needs-you')).toHaveText('needs you 1')
    await oneRow()
    await shot(page, testInfo, 'header-one-window.png', top)
    await page.getByTestId('needs-you').click()
    await expect.poll(() => went().slice(before)).toEqual(['111'])
    await expect(page.getByTestId('needs-you-list')).toHaveCount(0)

    setUp('picks', [WINDOW_1, WINDOW_2, SUPPORT])
    await refocus()
    await expect(page.getByTestId('needs-you')).toHaveText('needs you 2')
    await oneRow()
    await page.getByTestId('needs-you').click()
    const rows = page.getByTestId('needs-you-row')
    await expect(rows).toHaveCount(2)
    const list = (await page.getByTestId('needs-you-list').boundingBox())!
    expect(list.x >= 0 && list.x + list.width <= 1640).toBe(true)
    await rows.first().hover()
    await shot(page, testInfo, 'header-two-windows.png', top)
    await rows.nth(1).click()
    await expect.poll(() => went().slice(before)).toEqual(['111', '222'])
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('needs-you-list')).toHaveCount(0)

    // ── 有等他看图的:到看板那一页,那一行展开着 ──
    setUp('look', [WINDOW_1, WINDOW_2, SUPPORT])
    await refocus()
    await expect(page.locator('a[data-testid="needs-you"]')).toHaveText('needs you 2')
    await oneRow()
    await shot(page, testInfo, 'header-look.png', top)
    const png = await page.screenshot()
    await page.context().route('http://127.0.0.1:5190/e2e/1.png', r => r.fulfill({ contentType: 'image/png', body: png }))
    await page.context().route(u => u.href.startsWith(`${apiBase}/`), async r =>      // 新开的那一页也只连测试后端
      r.fulfill({ response: await r.fetch({ url: r.request().url().replace(apiBase, backend!.base) }) }))
    const [board] = await Promise.all([page.waitForEvent('popup'), page.getByTestId('needs-you').click()])
    await expect(board.getByTestId('board-shown')).toHaveCount(1)
    await expect(board.getByTestId('board-shown')).toContainText('CBUS 上 1-30 往后拨一格')
    await shot(board, testInfo, 'board-from-needs-you.png')
    await board.getByTestId('board-go-end').click()                                        // 看到底了,从末尾去窗口
    await expect.poll(() => went().slice(before)).toEqual(['111', '222', '111'])
    await board.getByTestId('board-open').click()
    await expect(board.getByTestId('board-shown')).toHaveCount(0)
    await page.getByTestId('needs-you').click()
    await expect(board.getByTestId('board-shown')).toHaveCount(1)
    expect(page.context().pages()).toHaveLength(2)
    expect(went().slice(before)).toEqual(['111', '222', '111'])                           // 点 needs you 没有切过窗口
  })
})
