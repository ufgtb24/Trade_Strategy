// 票 02 探针：光标在行尾原子后面时，Home / ←  能不能把光标移出来（pm、ce、ta 各试一次）
import { createRequire } from 'node:module'
import { resolve, dirname } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const here = dirname(fileURLToPath(import.meta.url)); const repo = resolve(here, '../../..')
const { chromium } = createRequire(resolve(repo, 'path2_web_ui/package.json'))('playwright-core')
const PAGE = pathToFileURL(resolve(repo, '.scratch/feedback-atom-concept/prototypes/02-inline-atom/index.html')).href
const proxy = process.env.https_proxy || process.env.HTTPS_PROXY
const browser = await chromium.launch({ headless: true, ...(proxy ? { proxy: { server: proxy } } : {}) })
const out = {}
for (const kind of ['ta', 'pm', 'ce']) {
  const page = await browser.newPage(); await page.goto(`${PAGE}#${kind}`)
  await page.waitForFunction(() => window.__trial && window.__trial.lines.length > 0)
  await page.click('#btnSample'); await page.waitForTimeout(200)
  const r = {}
  for (const [name, keys] of [['Home', ['Home']], ['ArrowLeft x1', ['ArrowLeft']], ['ArrowLeft x2', ['ArrowLeft', 'ArrowLeft']], ['End after Home', ['Home', 'End']]]) {
    await page.click('#btnSample'); await page.waitForTimeout(150)
    await page.evaluate(() => window.__trial.lines[1].ed.focus('end')); await page.waitForTimeout(30)
    for (const k of keys) { await page.keyboard.press(k); await page.waitForTimeout(30) }
    await page.keyboard.type('H'); await page.waitForTimeout(30)
    r[name] = await page.evaluate(() => window.__trial.serialize().lines[1].body)
  }
  out[kind] = r; await page.close()
}
await browser.close(); console.log(JSON.stringify(out, null, 1))
