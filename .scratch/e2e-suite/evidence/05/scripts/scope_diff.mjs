// 票 05：对照改前、改后「看过什么一律不记」那例 recordsSnapshot 里 git status 一半读到的范围（只读）。用法：node scope_diff.mjs <仓库目录>；输出见 ../raw/scope-diff.txt
import { execSync } from 'node:child_process'
const REPO = process.argv[2]
const skip = [/^.. path2_web_ui\/test-results\//, /^.. path2_web_ui\/playwright-report\//,
              /^.. \.playwright-mcp\//, /^.. path2_web_ui\/node_modules\//, /__pycache__\//,
              /^.. \.venv\//, /^.. \.pytest_cache\//]
const big = { cwd: REPO, encoding: 'utf8', maxBuffer: 512 * 1024 * 1024 }
const oldL = execSync('git status --porcelain --ignored --untracked-files=all', big)
  .split('\n').filter(l => l && !skip.some(r => r.test(l)))
const EXCLUDE = ['.venv', '.pytest_cache', '.playwright-mcp', 'path2_web_ui/node_modules',
                 'path2_web_ui/test-results', 'path2_web_ui/playwright-report']
const pathspec = ['.', ...EXCLUDE.map(p => `':(exclude)${p}'`), "':(exclude,glob)**/__pycache__/**'"].join(' ')
const newL = execSync(`git status --porcelain --ignored --untracked-files=all -- ${pathspec}`, big)
  .split('\n').filter(Boolean)
const o = new Set(oldL), n = new Set(newL)
const onlyOld = oldL.filter(l => !n.has(l)), onlyNew = newL.filter(l => !o.has(l))
console.log(`repo ${REPO}\nold lines ${oldL.length}, new lines ${newL.length}, new bytes ${Buffer.byteLength(newL.join('\n'))}`)
console.log(`only in old: ${onlyOld.length}`)
const byPrefix = {}
for (const l of onlyOld) { const k = l.slice(0, 40); byPrefix[k] = (byPrefix[k] ?? 0) + 1 }
for (const [k, c] of Object.entries(byPrefix).sort((a, b) => b[1] - a[1]).slice(0, 10)) console.log(`  ${c}\t${k}…`)
console.log(`only in new: ${onlyNew.length}`)
for (const l of onlyNew.slice(0, 10)) console.log(`  ${l}`)
