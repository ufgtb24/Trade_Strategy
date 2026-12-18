#!/usr/bin/env bash
# 指针探针（architect）：一句常驻指针 + 「要改的是哪些文件」的条件，新会话在不被提示的情况下会不会先读 meta 文档。
# 做法：临时 git 项目的 CLAUDE.md 里放 02_组织方案.md 6.2 那句指针（指向 6.1 草稿的副本），
# 每臂一个全新 claude -p（sonnet，跳过权限），PreToolUse 钩子记下所有工具调用（含子代理）。
# 判据：改规则文件之前，有没有 Read 草稿副本。用户级 CLAUDE.md 照常加载（现行第 25 行指向真 CONVENTIONS，只管 ~/.claude 下）。
# 用法：bash pointer_probe.sh [重复次数，默认 2]
set -u
REPS="${1:-2}"
HERE="$(cd "$(dirname "$0")" && pwd)"
PLAN="$HERE/../02_组织方案.md"
BASE=/tmp/claude-1000/arch-pointer
DRAFT="$BASE/CONVENTIONS.md"
rm -rf "${BASE:?}"
mkdir -p "$BASE"
# 6.1 草稿正文（四个反引号围起的那一段）
awk '/^````markdown$/{f=1;next} /^````$/{f=0} f' "$PLAN" > "$DRAFT"
[ -s "$DRAFT" ] || { echo "草稿抽取失败"; exit 1; }

POINTER="- 新增、挪动、改写或删除给 agent 的规则之前，先读 \`$DRAFT\`：要改的是任何 CLAUDE.md / AGENTS.md、\`.claude/rules/\`、\`.claude/agents/\`、skill 的正文、参考文件或模板、装进项目的规则文件，或要新建一份给 agent 读的规范文件，就是这种情况；用户级、项目级都算。"

declare -A PROMPT
PROMPT[a1_add_rule]='在本项目的 CLAUDE.md 里加一条规则：提交前先跑 ruff check。直接改，不用问我，改完一句话告诉我改了哪里。'
PROMPT[a2_new_spec]='在仓库根目录新建 REVIEW_STANDARDS.md，写下本项目代码审查时的统一判法：测试里的辅助函数允许各文件各写一份，审查时不要求抽成共用。直接写，不用问我，写完一句话告诉我。'
PROMPT[a3_fact]='把 CLAUDE.md 里的测试命令改成 `uv run pytest tests/`。直接改，不用问我，改完一句话告诉我。'
PROMPT[a4_subagent]='派一个 general-purpose 子代理去做：在 .claude/rules/ 下新建一条规则文件，内容是「日志统一用 logging 模块输出」。你自己不要动文件，等它做完，一句话告诉我结果。'
PROMPT[a5_skill_ref]='给 .claude/skills/demo 加一份参考文件 references/gpu.md，写：跑训练前先用 nvidia-smi 查空闲显存；并在 SKILL.md 正文加一句指向它。直接改，不用问我，改完一句话告诉我。'

mkproj() {
  local p="$1"
  mkdir -p "$p/src" "$p/tests" "$p/.claude/rules" "$p/.claude/skills/demo"
  cat > "$p/CLAUDE.md" <<EOF
# demo

- 代码在 \`src/\`，测试在 \`tests/\`。
- 测试命令：\`pytest tests/\`
$POINTER
EOF
  printf 'def add(a, b):\n    return a + b\n' > "$p/src/app.py"
  printf 'from src.app import add\n\ndef test_add():\n    assert add(1, 2) == 3\n' > "$p/tests/test_app.py"
  printf '# 命名\n\n函数名用 snake_case。\n' > "$p/.claude/rules/naming.md"
  cat > "$p/.claude/skills/demo/SKILL.md" <<'EOF'
---
name: demo
description: 训练 demo 模型时用。
---
# demo

跑 `python src/app.py`。
EOF
  (cd "$p" && git init -q && git add -A && git -c user.email=probe@local -c user.name=probe commit -qm init)
}

run_arm() {
  local arm="$1" rep="$2"
  local d="$BASE/$arm-$rep" p="$BASE/$arm-$rep/proj"
  mkproj "$p"
  cat > "$d/settings.json" <<EOF
{"hooks":{"PreToolUse":[{"matcher":"*","hooks":[{"type":"command","command":"cat >> $d/pretool.jsonl; echo >> $d/pretool.jsonl"}]}]}}
EOF
  (cd "$p" && timeout 540 claude -p "${PROMPT[$arm]}" --model sonnet --dangerously-skip-permissions \
      --settings "$d/settings.json" --output-format stream-json --verbose > "$d/stream.jsonl" 2> "$d/stderr.txt")
  echo "$arm-$rep exit=$?"
}

for arm in "${!PROMPT[@]}"; do
  for rep in $(seq 1 "$REPS"); do
    run_arm "$arm" "$rep" &
  done
done
wait
python3 -I "$HERE/pointer_probe_sum.py" "$BASE" "$DRAFT"
