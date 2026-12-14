// 票 13 的核对一(前端一侧):used_cross_check.py 写出的读结果,用前端的候选(buildHintPool)与档算每个 pattern 用到的
// 特征编号(「用到」= 档不是「没用到」),和后端 used_features 逐 pattern 比;另打出几处给完成记录用的数:
// 「持续阴跌」原话里用过几处、敲「不稳定」时看得见已有的、每个 pattern 给框起名时的前几个。
// 跑法(在 path2_web_ui 里):npx esbuild <本文件> --bundle --platform=node --format=esm --outfile=<临时>.mjs
//   && node <临时>.mjs <used_cross_check.py 写出的临时 json>
import { readFileSync } from 'node:fs'
import { buildHintPool, featureTier, namingHints, seenOf, type HintCtx } from '../../../../path2_web_ui/src/annotate/hints'

const d = JSON.parse(readFileSync(process.argv[2], 'utf8'))
const pool = buildHintPool(d.read)
const mappedOf = (p: string) => new Set<string>(d.mappings.filter((m: any) => m.pattern === p).flatMap((m: any) => Object.keys(m.features)))
let bad = 0
for (const p of Object.keys(d.backend)) {
  const ctx: HintCtx = { pattern: p, nodes: [], selfId: null, mapped: mappedOf(p) }
  const used = pool.features.filter(e => featureTier(e, ctx) === 0)
  const fids = [...new Set(used.flatMap(e => e.fids))].sort()
  const pending = used.filter(e => !e.fids.length).map(e => e.text)
  // 后端只认有特征记录的(编号);还没有记录、下次保存会补建的说法前端另列,不进比较
  const want: string[] = (d.backend[p] as string[]).filter(id => d.read.state.features.some((f: any) => f.id === id))
  const same = JSON.stringify(fids) === JSON.stringify(want)
  if (!same) bad++
  console.log(`pattern ${p}: 前端用到 ${fids.length} 个、后端 ${want.length} 个,${same ? '一致' : '不一致'}`
    + (pending.length ? `;另有还没有特征记录的 ${pending.length} 个` : ''))
  if (!same) console.log('  前端多', fids.filter(x => !want.includes(x)), '后端多', want.filter(x => !fids.includes(x)))
  const naming = namingHints(pool, { ...ctx, naming: true }, '').list.slice(0, 6).map(i => i.text)
  console.log(`  起名时前 6 个:${naming.join('、')}`)
}
const down = pool.features.find(e => e.text === '持续阴跌')
console.log('持续阴跌 原话里用过', down?.places.length ?? '没有这个特征', '处;框', down?.box, '属性', down?.attr)
const p0 = Object.keys(d.backend)[0]
console.log('敲「不稳定」看得见已有的:', JSON.stringify(seenOf(pool, { pattern: p0, nodes: [], selfId: null }, '不稳定')
  .map(i => [i.seen, i.text, i.box, i.attr, i.places])))
console.log('不一致的 pattern 数', bad)
process.exit(bad ? 1 : 0)
