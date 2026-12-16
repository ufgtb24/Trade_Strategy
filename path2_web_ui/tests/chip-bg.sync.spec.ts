// 名字的浅灰底(--chip-bg)全界面一个值:CSS 里是 App.vue 的 :root 变量,画布(ECharts 的轨标题、band 表头)和悬停框里的
// HTML 用 render/annotateLanes.ts 的 CHIP_BG,两处必须同值。悬停行的底(--hover-bg)要比它深、栏边的底(--edge-bg)
// 不跟着它走——行里的名字悬停时照样看得出,栏边开着、悬停、收着三档照样分得开。
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { CHIP_BG } from '../src/render/annotateLanes'

const APP = readFileSync(join(__dirname, '../src/components/App.vue'), 'utf8')
const cssVar = (name: string): string => {
  const m = APP.match(new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})\\s*;`))
  if (!m) throw new Error(`App.vue 的 :root 里没有 --${name}`)
  return m[1].toLowerCase()
}
/** 相对亮度(sRGB),比深浅用 */
const lum = (hex: string): number => {
  const ch = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(c => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
}

describe('名字的浅灰底 --chip-bg', () => {
  it('CSS 变量与画布、悬停框里用的 CHIP_BG 同值', () => {
    expect(cssVar('chip-bg')).toBe(CHIP_BG.toLowerCase())
  })
  it('悬停行的底比它深(行里的名字看得出);栏边开着时的底比栏边悬停的 --line-soft 浅(栏边三档不并成一档)', () => {
    expect(lum(cssVar('hover-bg'))).toBeLessThan(lum(cssVar('chip-bg')))
    expect(lum(cssVar('edge-bg'))).toBeGreaterThan(lum(cssVar('line-soft')))
  })
})
