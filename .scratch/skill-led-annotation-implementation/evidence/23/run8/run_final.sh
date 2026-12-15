#!/bin/bash
# 票 23 最终版演练：一份新副本上从头走一遍（只写会话临时目录；真标注、真账本只读）
set -e
# 用法：S=<会话临时目录> REAL=<主目录> RUN=run8 bash run_final.sh（在本仓库任一 checkout 里跑；写的只有 $S 下）
W=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
E=$W/.scratch/skill-led-annotation-implementation/evidence/23
S=${S:?给会话临时目录}
REAL=${REAL:?给主目录（只读）}
O=$S/${RUN:-run7}
cd $W
M="uv run python $E/migrate.py"
rm -rf "${O:?}"
$M prepare $O --real $REAL
$M apply $O
F=$O/src/outputs/annotation_rounds/new_step/factcheck
cp $E/run8/factcheck/2026-12-15-migrate-fc-*.md $F/     # 演练里派核对员核出的结果（稿的指纹对得上才认）
$M post $O --factcheck $F/2026-12-15-migrate-fc-*.md
mkdir -p $O/days
$M material $O --out $O/days/material-all.md
cp $E/run8/days/result-{1,2,3,4}.md $O/days/            # 演练里派逐天判读代理判出的结果
R=$O/src/outputs/annotation_rounds/new_step/2026-12-11-1.json
C="--mapping $O/src/path2_apps/new_step/mapping.yaml --annotation-dir $O/src/annotations"
uv run python .claude/skills/annotation-round/scripts/days.py apply $R $O/days/result-{1,2,3,4}.md $C > $O/days/apply.txt
uv run python .claude/skills/annotation-round/scripts/days.py count $R $C > $O/days/count.txt
approve() { uv run python - "$O/src/annotations" "$1" <<'PY'
import sys
from path2_web.annotation.store import read_annotations, append_batch
from path2_web.config import load_config, with_annotation_dir
cfg = with_annotation_dir(load_config(), sys.argv[1])
r = read_annotations(cfg); rid = f"r-pc-{r['next_seq']}"
print("替他点 approve（只为演练写入）:", sys.argv[2], append_batch(cfg, [{"kind":"reply","id":rid,"base":None,"value":{"id":rid,"pattern":"new_step","question":sys.argv[2],"value":"approve"}}]))
PY
}
WD=".claude/skills/annotation-round/scripts/write_definition.py"
WC="--rounds-dir $O/src/outputs/annotation_rounds --annotation-dir $O/src/annotations --mapping new_step=$O/src/path2_apps/new_step/mapping.yaml"
{
  echo "== 第一道写进定义之前摆第二道（应拒）"; $M place-draft2 $O 2>&1 | tail -1 || true
  D1=$(python3 -c "import json;print(json.load(open('$O/applied.json'))['draft'])")
  approve $D1
  echo "== 写第一道（只凭新账本与留存的试走对话记录）"; uv run python $WD new_step --question $D1 --write $WC 2>&1 | grep -v '^规则'
  echo "== 摆第二道（字取切法的条件）"; $M place-draft2 $O 2>&1 | tail -1
  D2=$(python3 -c "import json;print(json.load(open('$O/applied.json'))['draft2'])")
  approve $D2
  echo "== 写第二道"; uv run python $WD new_step --question $D2 --write $WC 2>&1 | grep -v '^规则'
  echo "== 两道都写完，拿掉带着原话的待办"; $M todo-done $O t-5 t-6
} > $O/drafts.txt 2>&1
$M report $O --out $O/reconcile.md
rm -rf "${S:?}/replay-post-${RUN:-run7}"
PT_TICKET=23 python3 .claude/skills/annotation-round/scripts/replay.py new_step --a $W --b $W --source $O/src --save $S/replay-post-${RUN:-run7} --out $S/replay-post-${RUN:-run7}.md > $S/replay-post-${RUN:-run7}.log 2>&1
echo DONE
