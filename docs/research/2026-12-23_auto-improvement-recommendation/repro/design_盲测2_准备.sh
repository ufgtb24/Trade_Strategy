#!/bin/bash
# 盲测第二组的材料:在取证那组(<材料>/T1～T3)上,把「逐天题按反馈合并」写成清单里已经在修的一件(遮掉最显眼的那处),
# 看遮掉以后还挑得出什么;另照同一个脚本摆出 T5 = 现在。用法:design_盲测2_准备.sh <取证的材料目录> <新目录>
set -eu
here=$(cd "$(dirname "$0")" && pwd); src=$1; out=$2; mkdir -p "$out"
for t in T1 T2 T3; do
  rm -rf "${out:?}/${t}m"; cp -al "$src/$t" "$out/${t}m"
  { cat "$src/$t/毛病清单.md"; printf '\n## upc-20261216T200000.000Z（recorded，来源 said）\n- 哪一步：new_step/2026-12-11-1 · 两轮之间\n- 原话：逐天题按同一条反馈并成一道\n- 当时情况：已经在修：一条反馈一道，一张图上标出要问的几天，一次答完；摆着的旧题一起并。\n'; } > "$out/${t}m/清单.tmp"
  rm "$out/${t}m/毛病清单.md"; mv "$out/${t}m/清单.tmp" "$out/${t}m/毛病清单.md"
done
sed "s/^TS = .*/TS = {'T5': '2026-12-23 04:20'}/" "$here/盲测_材料.py" > "$out/材料_T5.py"
cd /home/yu/PycharmProjects/Trade_Strategy && uv run python "$out/材料_T5.py" "$out/t5src"
rm -rf "${out:?}/T5"; mv "$out/t5src/T5" "$out/T5"
