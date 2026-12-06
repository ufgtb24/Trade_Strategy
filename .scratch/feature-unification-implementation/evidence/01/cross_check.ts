// 票 01 的一次性核对:后端 dump_inputs.py 摊出的全部原话(连同后端的输出),前端 mentions 逐段再认一遍,逐处比。
// 跑法(在 path2_web_ui 里):npx esbuild <本文件> --bundle --platform=node --format=esm --outfile=<临时>.mjs
//   && node <临时>.mjs <dump_inputs.py 写出的 json>
import { readFileSync } from 'node:fs'
import { mentions } from '../../../../path2_web_ui/src/annotate/mentions'

const d = JSON.parse(readFileSync(process.argv[2], 'utf8'))
let bad = 0
for (const it of d.items) {
  const js = mentions(it.body, it.kind, d.features, { owner: it.owner, exits: it.exits })
  if (JSON.stringify(js) !== JSON.stringify(it.py)) {
    bad++
    console.log('DIFF', JSON.stringify(it.body), JSON.stringify(js), JSON.stringify(it.py))
  }
}
console.log('items', d.items.length, 'diff', bad)
