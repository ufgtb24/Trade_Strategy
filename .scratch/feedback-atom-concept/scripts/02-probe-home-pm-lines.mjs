// 票 02 探针：pm 里 Home 失灵是不是只发生在「行以原子开头」的那一行（样例第 1 行以字开头、第 2 行以原子开头，两行都以原子结尾）
import { createRequire } from 'node:module'
import { resolve, dirname } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const here = dirname(fileURLToPath(import.meta.url)); const repo = resolve(here, '../../..')
const { chromium } = createRequire(resolve(repo, 'path2_web_ui/package.json'))('playwright-core')
const PAGE = pathToFileURL(resolve(repo, '.scratch/feedback-atom-concept/prototypes/02-inline-atom/index.html')).href
const proxy = process.env.https_proxy || process.env.HTTPS_PROXY
const browser = await chromium.launch({ headless: true, ...(proxy ? { proxy: { server: proxy } } : {}) })
const out = {}
const page = await browser.newPage(); await page.goto(`${PAGE}#pm`)
await page.waitForFunction(() => window.__trial && window.__trial.lines.length > 0)
for (const ln of [0, 1]) for (const where of ['end', 'mid']) {
  await page.click('#btnSample'); await page.waitForTimeout(150)
  await page.evaluate(n => window.__trial.lines[n].ed.focus('end'), ln); await page.waitForTimeout(30)
  if (where === 'mid') { for (let i = 0; i < 3; i++) await page.keyboard.press('ArrowLeft') }
  await page.keyboard.press('Home'); await page.waitForTimeout(30)
  await page.keyboard.type('H'); await page.waitForTimeout(30)
  out[`line${ln}-${where}-Home`] = await page.evaluate(n => window.__trial.serialize().lines[n].body, ln)
}
await browser.close(); console.log(JSON.stringify(out, null, 0))
