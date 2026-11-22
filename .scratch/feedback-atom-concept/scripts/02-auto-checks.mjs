// 票 02：在无头 Chromium 里对试验页逐条自动核对（模拟组字：CDP Input.imeSetComposition / insertText）。
// 测不到真输入法的按键序列——那几条另由用户试打。
// 运行：node .scratch/feedback-atom-concept/scripts/02-auto-checks.mjs [输出 json] [截图目录]
// 依赖：借用 path2_web_ui/node_modules 里已装的 playwright-core（只读使用，不装新东西）。
import { createRequire } from 'node:module'
import { writeFileSync, mkdirSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const repo = resolve(here, '../../..')
const require = createRequire(resolve(repo, 'path2_web_ui/package.json'))
const { chromium } = require('playwright-core')
const PAGE = pathToFileURL(resolve(repo, '.scratch/feedback-atom-concept/prototypes/02-inline-atom/index.html')).href
const OUT = process.argv[2] ?? resolve(here, '02-auto-checks.out.json')
const SHOTS = process.argv[3] ?? null
if (SHOTS) mkdirSync(SHOTS, { recursive: true })

const proxy = process.env.https_proxy || process.env.HTTPS_PROXY
// CHANNEL=chrome / msedge：改用本机装的 Chrome / Edge（无头），结果落在用户实际用的浏览器版本上
const channel = process.env.CHANNEL || undefined
const browser = await chromium.launch({ headless: true, ...(channel ? { channel } : {}), ...(proxy ? { proxy: { server: proxy } } : {}) })
const results = { page: PAGE, chromium: browser.version(), when: new Date().toISOString(), kinds: {}, misc: {} }

const J = x => JSON.stringify(x)
async function run(kind) {
  const ctx = await browser.newContext({ viewport: { width: 1100, height: 640 }, deviceScaleFactor: 1 })
  const page = await ctx.newPage()
  const errors = []
  page.on('pageerror', e => errors.push(String(e)))
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) })
  const cdp = await ctx.newCDPSession(page)
  const R = []
  const check = (name, ok, detail) => { R.push({ name, ok: !!ok, detail }); }

  const T = () => page.evaluate(() => { const t = window.__trial; return { C: { ...t.C }, ser: t.serialize(), pop: t.pop.open, items: t.pop.items.slice(), ok: t.atomsOk, rt: t.roundtrip, n: t.lines.length } })
  const body = async (i = 0) => (await T()).ser.lines[i]?.body
  const ready = async () => {
    await page.waitForFunction(() => window.__trial && window.__trial.lines.length > 0, null, { timeout: 30000 })
    await page.waitForTimeout(100)
  }
  const reset = async () => { await page.click('#btnReset'); await ready(); await focusEd() }
  const focusEd = async (i = 0) => { await page.evaluate(i => window.__trial.lines[i].ed.focus('end'), i); await page.waitForTimeout(30) }
  const compose = async t => { await cdp.send('Input.imeSetComposition', { text: t, selectionStart: t.length, selectionEnd: t.length }); await page.waitForTimeout(20) }
  const commit = async t => { await cdp.send('Input.insertText', { text: t }); await page.waitForTimeout(40) }
  // 输入法吃掉的那一下：keydown 的 keyCode 是 229（Chrome 在 Windows / Linux 上的常见形态）
  const imeKey = async (key, code) => {
    await cdp.send('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Process', code, windowsVirtualKeyCode: 229, nativeVirtualKeyCode: 229 })
    await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode: key === 'Enter' ? 13 : 27 })
    await page.waitForTimeout(20)
  }
  const press = async k => { await page.keyboard.press(k); await page.waitForTimeout(40) }
  const sel = (b, s) => J(b) === J(s)

  await page.goto(`${PAGE}#${kind}`)
  await ready()
  const lib = await page.textContent('#libStatus')
  check('library loaded', kind !== 'pm' || /ready/.test(lib), lib)
  await focusEd()

  // ── 1 组字中 Enter / Esc ──
  await compose('j'); await compose('jia'); await imeKey('Enter', 'Enter'); await commit('jia')
  let s = await T()
  check('1a composing Enter (kc229) does not save', s.C.saved === 0, s.C)
  check('1a committed text in place', sel(s.ser.lines[0].body, ['jia']), s.ser.lines[0].body)
  await compose('ge'); await imeKey('Escape', 'Escape'); await compose('')
  s = await T()
  check('1b composing Esc (kc229) does not close', s.C.closed === 0, s.C)
  check('1b cancelled composition leaves text', sel(s.ser.lines[0].body, ['jia']), s.ser.lines[0].body)
  // 变体：组字中来了一个 keyCode=13 的 Enter（Blink 是否标 isComposing）
  await compose('xy')
  await cdp.send('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 })
  await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 })
  await page.waitForTimeout(40)
  s = await T()
  const lastKd = await page.evaluate(() => window.__trial.logLines.filter(l => l.includes('keydown') && l.includes('"Enter"')).slice(-1)[0])
  results.misc[`${kind}_enter_kc13_during_composition`] = { saved: s.C.saved, body: s.ser.lines[0].body, keydown: lastKd }
  await commit('xy')

  // ── 2 提示：[ 打开、提示开着时组字、组字中 Enter 不挑、上屏后 Enter 挑 ──
  await reset()
  await page.keyboard.type('jia'); await page.keyboard.type('[')
  s = await T()
  check('2a [ opens popup', s.pop, s)
  await compose('yin'); await imeKey('Enter', 'Enter'); s = await T()
  check('2b composing Enter does not pick', s.C.picked === 0 && s.C.saved === 0, s.C)
  await commit('阴跌'); s = await T()
  check('2c popup still open, filtered by committed text', s.pop && J(s.items) === J(['持续阴跌', '较长时间的阴跌']), s.items)
  await press('Enter'); s = await T()
  check('2d Enter picks', s.C.picked === 1 && s.C.saved === 0 && sel(s.ser.lines[0].body, ['jia', { atom: '持续阴跌' }]), s.ser.lines[0].body)
  // 【 由输入法上屏
  await reset(); await compose('【'); s = await T()
  check('2e0 【 still in composition: popup not open yet', !s.pop, s)
  await commit('【'); s = await T()
  check('2e 【 committed by IME opens popup', s.pop, s.ser.lines[0].body)
  await press('Escape')

  // ── 3 原子紧后、紧前组字 ──
  await reset(); await page.keyboard.type('jia['); await press('Enter')
  await compose('fang'); await commit('放量'); s = await T()
  check('3a compose right after atom', sel(s.ser.lines[0].body, ['jia', { atom: '持续阴跌' }, '放量']) && s.ok, s.ser.lines[0].body)
  await press('Home'); for (let i = 0; i < 3; i++) await press('ArrowRight')
  await compose('qian'); await commit('前'); s = await T()
  check('3b compose right before atom', sel(s.ser.lines[0].body, ['jia前', { atom: '持续阴跌' }, '放量']) && s.ok, s.ser.lines[0].body)

  // ── 4 两个相邻原子之间 ──
  await reset(); await page.keyboard.type('['); await press('Enter'); await page.keyboard.type('['); await press('ArrowDown'); await press('Enter')
  s = await T()
  const two = sel(s.ser.lines[0].body, [{ atom: '持续阴跌' }, { atom: '较长时间的阴跌' }])
  check('4a two adjacent atoms inserted', two, s.ser.lines[0].body)
  await press('ArrowLeft'); await compose('zhong'); await commit('中间'); s = await T()
  check('4b compose between two atoms (ArrowLeft from end)', sel(s.ser.lines[0].body, [{ atom: '持续阴跌' }, '中间', { atom: '较长时间的阴跌' }]) && s.ok, s.ser.lines[0].body)

  // ── 5 Backspace 整个删、Ctrl+Z 回来；选中标原子 ──
  // 停 0.7 秒再删：pm 的撤销把 0.5 秒内的连续改动并成一步，测得太快会一次撤回好几步
  await page.waitForTimeout(700)
  await press('End'); await press('Backspace'); s = await T()
  check('5a Backspace after atom deletes it whole', sel(s.ser.lines[0].body, [{ atom: '持续阴跌' }, '中间']), { body: s.ser.lines[0].body, byOwnHandler: s.C.atom_del === 1 })
  await press('Control+z'); s = await T()
  check('5b Ctrl+Z brings the atom back whole', sel(s.ser.lines[0].body, [{ atom: '持续阴跌' }, '中间', { atom: '较长时间的阴跌' }]), s.ser.lines[0].body)
  await reset(); await page.keyboard.type('abc def'); for (let i = 0; i < 3; i++) await press('Shift+ArrowLeft')
  await page.click('#btnMark'); s = await T()
  check('5c mark selected words', sel(s.ser.lines[0].body, ['abc ', { atom: 'def' }]) && s.C.marked === 1, s.ser.lines[0].body)
  await press('Backspace'); s = await T()
  check('5d marked atom deletes whole', sel(s.ser.lines[0].body, ['abc ']), s.ser.lines[0].body)

  // ── 6 Esc 三档、Enter 存 ──
  await reset(); await page.keyboard.type('x['); await press('Escape'); s = await T()
  check('6a Esc closes popup only', !s.pop && s.C.popup_esc === 1 && s.C.closed === 0, s.C)
  await page.click('#btnPeriod'); await press('Escape'); s = await T()
  check('6b Esc cancels waiting only', s.C.wait_cancel === 1 && s.C.closed === 0, s.C)
  await press('Escape'); s = await T()
  check('6c third Esc closes panel', s.C.closed === 1, s.C)
  await press('Enter'); s = await T()
  check('6d Enter saves', s.C.saved === 1 && s.ser.note === 'x', s.ser.note)

  // ── 7 Shift+Enter 另起一行；空行 Backspace 删行 ──
  await reset(); await page.keyboard.type('a'); await press('Shift+Enter'); await page.keyboard.type('b'); s = await T()
  check('7a Shift+Enter starts a new line', s.n === 2 && s.ser.note === 'a\nb', s.ser.note)
  await press('Backspace'); await press('Backspace'); s = await T()
  check('7b Backspace on empty line removes it', s.n === 1, s.n)

  // ── 8 存下的格式还原 ──
  await page.click('#btnSample'); await page.waitForTimeout(200); s = await T()
  check('8 sample round-trip', s.rt === true, s.ser)
  if (SHOTS) await page.locator('#panel').screenshot({ path: `${SHOTS}/${kind}-sample.png` })

  // ── 9 点在原子正中、10 点在行尾原子右边 ──
  const atomSel = kind === 'ta' ? '.line >> nth=0 >> .hl-atom' : '.line >> nth=0 >> .atom'
  const box = await page.locator(atomSel).nth(0).boundingBox()
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2); await page.waitForTimeout(60)
  await page.keyboard.type('Q'); s = await T()
  const b9 = s.ser.lines[0].body
  check('9 click in atom middle then type: atom intact, Q outside', s.ok && b9.some(x => x.atom === '持续阴跌') && plainOf(b9).includes('Q') && !b9.some(x => x.atom && x.atom.includes('Q')), b9)
  await page.click('#btnSample'); await page.waitForTimeout(200)
  const last = await page.locator(atomSel).last().boundingBox()
  const edBox = await page.locator('.line >> nth=0 >> .ed-box').boundingBox()
  await page.mouse.click(edBox.x + edBox.width - 4, last.y + last.height / 2); await page.waitForTimeout(60)
  await page.keyboard.type('R'); s = await T()
  const b10 = s.ser.lines[0].body
  check('10 click right of trailing atom then type: goes after it', J(b10.slice(-2)) === J([{ atom: '派发' }, 'R']), b10)
  await compose('wei'); await commit('尾'); s = await T()
  check('11 compose after trailing atom', J(s.ser.lines[0].body.slice(-2)) === J([{ atom: '派发' }, 'R尾']) && s.ok, s.ser.lines[0].body)

  // ── 12 行首日期 ──
  await page.click('#btnSample'); await page.waitForTimeout(200)
  const start = page.locator('.line >> nth=0 >> .hd-date[data-which="start"]')
  const endD = page.locator('.line >> nth=0 >> .hd-date[data-which="end"]')
  // 没点过：滚轮不拨
  await focusEd(1)
  const eb = await endD.boundingBox()
  await page.mouse.move(eb.x + eb.width / 2, eb.y + eb.height / 2); await page.mouse.wheel(0, -100); await page.waitForTimeout(60)
  s = await T()
  check('12a wheel over an unfocused date does nothing', s.ser.lines[0].head.end === '2022-08-01', s.ser.lines[0].head)
  await start.click(); await page.waitForTimeout(30)
  const sb = await page.locator('.line >> nth=0 >> .hd-date[data-which="start"]').boundingBox()
  await page.mouse.move(sb.x + sb.width / 2, sb.y + sb.height / 2)
  const y0 = await page.evaluate(() => scrollY)
  await page.mouse.wheel(0, -100); await page.waitForTimeout(60); s = await T()
  check('12b wheel up on focused date: one bar later, page not scrolled', s.ser.lines[0].head.start === '2022-07-26' && (await page.evaluate(() => scrollY)) === y0, s.ser.lines[0].head)
  await page.keyboard.down('Shift'); await page.mouse.wheel(0, -100); await page.keyboard.up('Shift'); await page.waitForTimeout(60); s = await T()
  const shiftWheel = await page.evaluate(() => window.__trial.logLines.filter(l => l.startsWith(' ') && l.includes('head:')).slice(-1)[0])
  check('12c Shift+wheel: five bars (clamped at end)', /start \+5 ->/.test(shiftWheel ?? ''), { head: s.ser.lines[0].head, log: shiftWheel })
  await press('ArrowDown'); s = await T()
  const afterDown = s.ser.lines[0].head.start
  await press('ArrowUp'); s = await T()
  check('12d ↓ one bar earlier, ↑ one bar later', s.ser.lines[0].head.start !== afterDown, { afterDown, now: s.ser.lines[0].head.start })
  const yb = await page.evaluate(() => scrollY)
  await press(' '); s = await T()
  check('12e Space confirms and does not scroll the page', s.ser.lines[0].head.ok.start === true && (await page.evaluate(() => scrollY)) === yb, s.ser.lines[0].head)
  await press('Backspace'); s = await T()
  check('12f Backspace returns to unmoved', s.ser.lines[0].head.start === '2022-07-25' && s.n === 2, s.ser.lines[0].head)
  await press('ArrowLeft'); await press('ArrowRight'); s = await T()
  check('12g ←/→ on date do nothing', s.ser.lines[0].head.start === '2022-07-25' && s.C.global_fired === 0, s.C)
  await press('Delete'); await press('PageDown'); await press('PageUp'); await press('Shift+F'); await press('Shift+B'); s = await T()
  check('12h Delete / PageUp / PageDown / Shift+F / Shift+B blocked while focus on date', s.C.global_fired === 0, s.C)
  await press('Enter'); s = await T()
  check('12i Enter on date saves', s.C.saved >= 1, s.C)

  // 长句折行截图（看 ta 高亮层与字对不对得上）
  await reset()
  await page.keyboard.type('这是一句很长的话用来看折行时原子的底色和字能不能对得上')
  await page.keyboard.type('['); await press('Enter')
  await page.keyboard.type('然后接着写一段 mixed English words and 数字 12345 再接一个')
  await page.keyboard.type('['); await press('ArrowDown'); await press('Enter')
  await page.keyboard.type('结尾。')
  if (SHOTS) await page.locator('#panel').screenshot({ path: `${SHOTS}/${kind}-wrap.png` })
  s = await T()
  check('13 long wrapped line keeps atoms', s.ok && s.ser.lines[0].body.filter(x => x.atom).length === 2, s.ser.lines[0].body)

  // ── 14 选区与原子：双击、Shift+方向键扩选、选区盖住原子后组字替换、Ctrl+Backspace、组字后撤销 ──
  await page.click('#btnSample'); await page.waitForTimeout(200)
  const a0 = await page.locator(atomSel).nth(0).boundingBox()
  await page.mouse.dblclick(a0.x + a0.width / 2, a0.y + a0.height / 2); await page.waitForTimeout(60)
  await page.keyboard.type('W'); s = await T()
  const b14 = s.ser.lines[0].body
  check('14a dblclick in atom then type: atom never half-edited', s.ok && !b14.some(x => x.atom && x.atom !== '持续阴跌' && x.atom !== '缩量横盘' && x.atom !== '派发'), b14)
  results.misc[`${kind}_dblclick_type`] = b14
  await page.click('#btnSample'); await page.waitForTimeout(200)
  await focusEd(1); await press('Home'); await press('Shift+ArrowRight'); s = await T()
  // 行 2 以原子开头：Shift+→ 一下要么选中整个原子，要么不进原子
  await compose('ti'); await commit('替'); s = await T()
  const b14b = s.ser.lines[1].body
  check('14b Shift+→ over leading atom then compose: atom removed whole or kept whole', s.ok && (J(b14b[0]) === J('替之后没有回踩，疑似') || J(b14b[0]) === J({ atom: '放量突破' }) || J(b14b.slice(0, 2)) === J(['替', { atom: '放量突破' }])), b14b)
  results.misc[`${kind}_shift_right_compose`] = b14b
  await page.click('#btnSample'); await page.waitForTimeout(200)
  await focusEd(0); await press('Control+Backspace'); s = await T()
  const b14c = s.ser.lines[0].body
  check('14c Ctrl+Backspace after trailing atom: atom gone whole or intact, never half', s.ok && !b14c.some(x => typeof x === 'string' && /派|发/.test(x)), b14c)
  results.misc[`${kind}_ctrl_backspace`] = b14c
  await reset(); await page.keyboard.type('ab'); await page.waitForTimeout(1000)
  await compose('ce'); await commit('测试'); await page.waitForTimeout(1000); await press('Control+z'); s = await T()
  check('14d Ctrl+Z after composition undoes the committed words', J(s.ser.lines[0].body) === J(['ab']), s.ser.lines[0].body)

  // ── 15 鼠标拖选与 Shift+← 往回缩 ──
  // 第 i 个字（按原话的纯文字数，原子的字也算）的屏幕位置：ta 量高亮层里的字，pm / ce 量编辑区里的字
  const charPt = (i, side = 'mid') => page.evaluate(([i, side, kind]) => {
    const line = window.__trial.lines[0]
    const root = kind === 'ta' ? line.row.querySelector('.ta-hl') : line.ed.el
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
    let n, k = 0
    while ((n = w.nextNode())) {
      const len = n.data.replace(/​/g, '').length
      if (i < k + len) {
        const r = document.createRange(); r.setStart(n, i - k); r.setEnd(n, i - k + 1)
        const b = r.getBoundingClientRect()
        return { x: side === 'left' ? b.left + 1 : side === 'right' ? b.right - 1 : (b.left + b.right) / 2, y: (b.top + b.bottom) / 2 }
      }
      k += len
    }
    return null
  }, [i, side, kind])
  // 坐标取整：无头 Chromium 里按下点带小数时拖选不成立（实测，测试工具的假象，真鼠标给的是整数）
  const drag = async (p, q) => { p = { x: Math.round(p.x), y: Math.round(p.y) }; q = { x: Math.round(q.x), y: Math.round(q.y) }; await page.mouse.move(p.x, p.y); await page.mouse.down(); await page.mouse.move((p.x + q.x) / 2, q.y, { steps: 4 }); await page.mouse.move(q.x, q.y, { steps: 4 }); await page.mouse.up(); await page.waitForTimeout(80) }
  const setLine0 = async b => { await reset(); await page.evaluate(b => { window.__trial.lines[0].ed.setBody(b) }, b); await page.waitForTimeout(50) }
  const DRAG_BODY = ['abc ', { atom: '持续阴跌' }, ' xyz']   // 原子占第 4～7 个字
  await setLine0(DRAG_BODY)
  await drag(await charPt(0, 'left'), await charPt(2, 'right')); await page.click('#btnMark'); s = await T()
  check('15a mouse-drag over plain words then mark', J(s.ser.lines[0].body) === J([{ atom: 'abc' }, ' ', { atom: '持续阴跌' }, ' xyz']), s.ser.lines[0].body)
  await setLine0(DRAG_BODY)
  await page.mouse.click(5, 620); await page.waitForTimeout(700); await focusEd(0)
  await drag(await charPt(1, 'left'), await charPt(5)); await page.keyboard.type('X'); s = await T()
  const b15b = s.ser.lines[0].body
  check('15b drag from words into atom middle, then type: atom gone whole or kept whole', s.ok && !/持续|阴跌/.test(b15b.filter(x => typeof x === 'string').join('')) && (b15b.some(x => x.atom === '持续阴跌') || J(b15b) === J(['aX xyz'])), b15b)
  results.misc[`${kind}_drag_into_atom`] = b15b
  await setLine0(DRAG_BODY)
  // 先在远处点一下、停 0.7 秒：免得浏览器把这次按下和上一次连成双击
  await page.mouse.click(5, 620); await page.waitForTimeout(700); await focusEd(0)
  const selAfter = async () => page.evaluate(k => { if (k === 'ta') { const t = document.querySelector('.ta-in'); return [t.selectionStart, t.selectionEnd] } return getSelection().toString() }, kind)
  await drag(await charPt(5), await charPt(10, 'right'))
  results.misc[`${kind}_drag_out_selection`] = await selAfter()
  await page.keyboard.type('Y'); s = await T()
  const b15c = s.ser.lines[0].body
  check('15c drag from atom middle out to words, then type: atom gone whole or kept whole', s.ok && !/持续|阴跌/.test(b15c.filter(x => typeof x === 'string').join('')), b15c)
  results.misc[`${kind}_drag_out_of_atom`] = b15c
  await setLine0(['abc', { atom: '持续阴跌' }]); await page.evaluate(() => window.__trial.lines[0].ed.focus('start'))
  await press('Shift+End'); await press('Shift+ArrowLeft'); await page.keyboard.type('Z'); s = await T()
  check('15d Shift+End then Shift+← shrinks back over the atom', J(s.ser.lines[0].body) === J(['Z', { atom: '持续阴跌' }]), s.ser.lines[0].body)
  if (kind === 'ta') results.misc.ta_shift_left_log = await page.evaluate(() => window.__trial.logLines.filter(l => l.includes('snap')).slice(-3))

  check('no page errors', errors.length === 0, errors)
  results.kinds[kind] = R
  await ctx.close()
}
function plainOf(b) { return b.map(s => (typeof s === 'string' ? s : s.atom)).join('') }

for (const k of ['ta', 'pm', 'ce']) {
  try { await run(k) } catch (e) { results.kinds[k] = [{ name: 'run crashed', ok: false, detail: String(e.stack || e) }] }
}

// ── EditContext 元素（monaco 0.56 在 Chrome 上默认用它）能不能被现有守卫认成可编辑 ──
{
  const ctx = await browser.newContext(); const page = await ctx.newPage()
  await page.setContent('<div id="d" tabindex="0"></div>')
  results.misc.editContext = await page.evaluate(() => {
    const d = document.getElementById('d')
    const supported = typeof window.EditContext === 'function'
    if (supported) d.editContext = new EditContext()
    d.focus()
    return { supported, isContentEditable: d.isContentEditable, matchesGuardSelector: !!document.activeElement.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"]'), activeIsDiv: document.activeElement === d, tagName: document.activeElement.tagName }
  })
  await ctx.close()
}

await browser.close()
const summary = Object.fromEntries(Object.entries(results.kinds).map(([k, r]) => [k, `${r.filter(x => x.ok).length}/${r.length}`]))
results.summary = summary
writeFileSync(OUT, JSON.stringify(results, null, 1))
console.log(JSON.stringify(summary))
for (const [k, r] of Object.entries(results.kinds)) for (const x of r) if (!x.ok) console.log(`FAIL ${k} ${x.name} :: ${JSON.stringify(x.detail).slice(0, 300)}`)
console.log(JSON.stringify(results.misc, null, 1))
