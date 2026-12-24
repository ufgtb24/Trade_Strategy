// 名字的浅灰底(--chip-bg)全界面一个值:CSS 里是 shared/theme.css 的 :root 变量,画布(ECharts 的轨标题、band 表头)和悬停框里的
// HTML 用 render/annotateLanes.ts 的 CHIP_BG,两处必须同值。悬停行的底(--hover-bg)要比它深、栏边的底(--edge-bg)
// 不跟着它走——行里的名字悬停时照样看得出,栏边开着、悬停、收着三档照样分得开。
// 唯一的例外是副图 band 表头隔行灰条上的名字底 CHIP_BG_ON_STRIPE:CHIP_BG 和灰条几乎一样深,那里深一档,和灰条拉开的
// 深浅不少于 CHIP_BG 和白底拉开的(用户靠深浅分色),黑字照样读得清。
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { CHIP_BG, CHIP_BG_ON_STRIPE } from '../src/render/annotateLanes'
import { BAND_STRIPE_OPAQUE } from '../src/render/subGeometry'

const THEME = readFileSync(join(__dirname, '../src/shared/theme.css'), 'utf8')
const cssVar = (name: string): string => {
  const m = THEME.match(new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})\\s*;`))
  if (!m) throw new Error(`theme.css 的 :root 里没有 --${name}`)
  return m[1].toLowerCase()
}
/** 相对亮度(sRGB),比深浅用 */
const lum = (hex: string): number => {
  const ch = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(c => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
}
/** 两色的对比(亮的比暗的,同 WCAG 的算法) */
const contrast = (a: string, b: string): number => {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p)
  return (x + 0.05) / (y + 0.05)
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

describe('灰条上的名字底 CHIP_BG_ON_STRIPE', () => {
  it('比灰条深,和灰条拉开的深浅不少于 CHIP_BG 和白底拉开的', () => {
    expect(lum(CHIP_BG_ON_STRIPE)).toBeLessThan(lum(BAND_STRIPE_OPAQUE))
    expect(contrast(CHIP_BG_ON_STRIPE, BAND_STRIPE_OPAQUE)).toBeGreaterThanOrEqual(contrast(CHIP_BG, '#ffffff'))
  })
  it('黑字读得清(对比不低于 7)', () => {
    expect(contrast(CHIP_BG_ON_STRIPE, '#000000')).toBeGreaterThanOrEqual(7)
  })
})
