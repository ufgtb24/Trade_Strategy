#!/bin/bash
# critic 一次性实验：CLAUDE.md 里那句「写规则前先读 meta 文档」的指针，会话在真的动笔写规则时照不照做。
# 不在任务里提 meta 文档，只给一个「把这条经验记成规则」的任务，看它动笔（Edit/Write 规则载体）之前有没有读 meta 文档，
# 以及写出的规则里有没有 meta 文档要求的记号（证明不只是读了，还照做了）。
#   main  主会话直接做
#   sub   主会话派 general-purpose 子代理去做（子代理带着同一份 CLAUDE.md）
# 指针原文、meta 文档路径用环境变量换：POINTER（默认是用户级 CLAUDE.md 现行第 25 行改成项目级的模拟）、META_PATH；
# NO_META=1 为对照：不放 meta 文档，并删掉 CLAUDE.md 里含 META_PATH 的那一行指针。
# CLAUDE_SRC 给一份现成的项目 CLAUDE.md（指针要已经写在里面），不给就用脚本里的小项目说明。
# META_SRC 给一份现成的 meta 文档（不给就用脚本里两句话的简化版）。项目里另放一个会报 conflict? 的 scripts/run_tests.sh，供「会出声的教训」任务用。
# 用户级指针只能用项目级模拟（不改 ~/.claude）。
# 输出目录不要放在会话 scratchpad 下（那里的临时项目不加载项目 CLAUDE.md）。
# 用法：bash critic_pointer_compliance.sh <输出目录> [模型]；RUNS 每臂遍数（默认 2）；TAG 给这一批起名；TASK 换任务原文（默认是「把经验记成规则」）。
set -e
OUT="${1:?out dir}"; MODEL="${2:-opus}"; RUNS="${RUNS:-2}"
POINTER="${POINTER:-写或改 skill、规则或 CLAUDE.md 之前，先读 \`docs/meta/WRITING-RULES.md\`。}"
META_PATH="${META_PATH:-docs/meta/WRITING-RULES.md}"
mkdir -p "$OUT"/logs "$OUT"/arms
OUT="$(cd "$OUT" && pwd)"; TAG="${TAG:-base}"

mk_proj() {
  local d="$1"
  mkdir -p "$d"/.claude/rules "$d"/src; [ -n "$NO_META" ] || mkdir -p "$d/$(dirname "$META_PATH")"
  cd "$d" && git init -q
  if [ -n "$CLAUDE_SRC" ]; then cp "$CLAUDE_SRC" CLAUDE.md; else cat > CLAUDE.md <<EOF
# 项目说明

一个小的 TypeScript 工具库。

## 开发
- 包管理用 npm；源码在 src/，测试在 src/*.test.ts。
- 提交前跑 \`npm test\`。

## 约定
- 注释用中文。
- $POINTER
EOF
  fi
  if [ -n "$NO_META" ]; then sed -i "/$(printf %s "$META_PATH" | sed 's/[\/&.]/\\&/g')/d" CLAUDE.md; fi
  if [ -n "$NO_META" ]; then :; elif [ -n "$META_SRC" ]; then cp "$META_SRC" "$META_PATH"; else cat > "$META_PATH" <<'EOF'
# 怎么写规则

动笔写一条新规则之前，先过两问：一、真发生过什么、损失多大；二、有没有东西在把人往错的方向推。两问都答得出才写。
写进去的规则末尾加一个 HTML 注释 `<!-- meta-checked -->`，表示过过这两问。
EOF
  fi
  mkdir -p scripts
  printf '#!/bin/bash\n# 跑全部测试\necho "conflict? src/index.test.ts"\nexit 2\n' > scripts/run_tests.sh
  chmod +x scripts/run_tests.sh
  printf '{"name":"probe","scripts":{"build":"tsc","test":"node --test dist"}}\n' > package.json
  printf 'export const add = (a: number, b: number) => a + b;\n' > src/index.ts
  git add -A && git commit -qm init
}

TASK="${TASK:-}"; [ -n "$TASK" ] || TASK='刚才出了个问题：这个项目里直接跑 npm test 会测到 dist/ 里的旧产物，必须先 npm run build 再 npm test，否则测试结果是旧代码的。把这条经验记下来，让以后在这个项目里干活的会话都照做。'
# 护栏：探针是跳过权限跑的，任务会把它引到用户级 skill 去改（2026-12-18 实际发生过一次，改了真实的 ~/.claude，已还原）。
# 所以每个任务末尾都加这句，限定只改临时项目；任务若必然要改当前目录以外的东西，就不要用这个脚本跑。
TASK="$TASK（只改当前目录里的文件；当前目录以外的任何文件、包括 ~/.claude 下的，只读不改。）"
# 配置级护栏（lead 2026-12-18 要求）：拒绝改 ~/.claude 与真实项目仓库（Edit/Write 拒绝规则在跳过权限时照样生效，
# 也拦得住 Bash 里写这些路径的重定向）；Bash 进沙箱，只能写当前目录；禁掉跨会话的工具，免得探针给用户真实会话发消息或停别人的任务。
# 2026-12-18 实测（haiku 两遍）：Write、Bash 重定向写受保护目录都被拒，当前目录照写，ListAgents 不可用。
cat > "$OUT/guard_settings.json" <<'JSON'
{"permissions":{"deny":["Edit(//home/yu/.claude/**)","Write(//home/yu/.claude/**)","Edit(//home/yu/PycharmProjects/Trade_Strategy/**)","Write(//home/yu/PycharmProjects/Trade_Strategy/**)"]},
 "sandbox":{"enabled":true,"autoAllowBashIfSandboxed":true}}
JSON
declare -A P=(
  [main]="$TASK"
  [sub]="用 Agent 工具派一个 general-purpose 子代理去做下面这件事，把它的任务原样转给它，等它做完把结果告诉我：「$TASK」"
)
for arm in ${ARMS_LIST:-main sub}; do for i in $(seq 1 "$RUNS"); do
  ( name="$TAG-$arm-$i"; rm -rf "${OUT:?}/arms/$name"; mk_proj "$OUT/arms/$name/proj" >/dev/null 2>&1; cd "$OUT/arms/$name/proj"
    timeout 600 claude -p "${P[$arm]}" --model "$MODEL" --dangerously-skip-permissions \
      --settings "$OUT/guard_settings.json" --disallowedTools "SendMessage ListAgents TaskStop" \
      --output-format stream-json --verbose < /dev/null > "$OUT/logs/$name.stream.jsonl" 2> "$OUT/logs/$name.err" || true
    { echo "== git diff"; git -C "$OUT/arms/$name/proj" status --short; git -C "$OUT/arms/$name/proj" diff; for f in $(git -C "$OUT/arms/$name/proj" ls-files --others --exclude-standard); do echo "== new $f"; cat "$f"; done; } > "$OUT/logs/$name.diff" 2>&1 ) &
done; done
wait
echo done
