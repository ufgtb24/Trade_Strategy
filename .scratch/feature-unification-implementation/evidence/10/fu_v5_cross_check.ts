// 票 10 的 FU-V5 前端一侧:fu_v5_count.py 写出的每段文字(连同后端的输出),用前端的认引用规则(annotate/mentions.ts)
// 逐段再认一遍,逐处比,并照同样的分法数自动匹配。
// 跑法(在 path2_web_ui 里):npx esbuild <本文件> --bundle --platform=node --format=esm --outfile=<临时>.mjs
//   && node <临时>.mjs <fu_v5_count.py 写出的临时 json>
import { readFileSync } from 'node:fs'
import { counted, mentions } from '../../../../path2_web_ui/src/annotate/mentions'

const d = JSON.parse(readFileSync(process.argv[2], 'utf8'))
const name = new Map<string, string>(d.features.map((f: any) => [f.id, f.name]))
const auto: Record<string, Record<string, number>> = {}
let bad = 0
let marked = 0
for (const it of d.items) {
  const js = mentions(it.body, it.kind, d.features, { owner: it.owner, exits: it.exits, history: d.history ?? undefined })
  if (JSON.stringify(js) !== JSON.stringify(it.py)) bad++
  for (const m of js) {
    if (m.state === 'auto_matched' && counted(m)) {
      const k = (auto[it.kind] ??= {})
      const n = name.get(m.fids[0])!
      k[n] = (k[n] ?? 0) + 1
    } else if (m.state === 'marked' && m.fids.length) marked++
  }
}
const total = Object.values(auto).reduce((a, k) => a + Object.values(k).reduce((x, y) => x + y, 0), 0)
console.log('段数', d.items.length, '与后端逐处不同的段', bad)
console.log('自动匹配', JSON.stringify(auto), '合计', total)
console.log('主动引用接上特征', marked)
