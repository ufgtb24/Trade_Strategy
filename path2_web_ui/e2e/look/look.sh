#!/bin/sh
# 截图工具：在本 worktree 起一套隔离的前后端，打开页面、照步骤操作、拍整页图，打印图的路径，给 agent 读图看页面。
# 不是测试，不进页面测试清单。用法（在哪个目录运行都行，相对路径按运行时所在目录算）：
#   sh path2_web_ui/e2e/look/look.sh [步骤...]
# 步骤按顺序做，一个参数一步（含空格时加引号）；不写 shot 时最后拍一张，存在 path2_web_ui/test-results/look/：
#   goto:<路径>          打开页面，如 goto:/ （第一步不是 goto 时先打开首页）
#   mine                 用真标注的一份临时拷贝（写在哪一步都一样，从头生效），页面上怎么改都不碰真的
#   seed:<pattern>       在临时后端上现扫几只种子股票（new_step 或 bottom_burst），打开扫描、选一只有命中的
#   symbol:<代码>        在搜索框里打开一只股票
#   click:<选择器>       点一下（Playwright 选择器，如 'text=打开历史'、'role=button[name="Open"]'、'.sidebar .tab'）
#   hover:<选择器或 x,y>  鼠标停在那里。写选择器的，浏览器自带的悬停框截图拍不到，会打印原文、照原文在旁边画一个框；
#                        图画在 canvas 上、没有选择器的写 x,y，图自己弹的提示拍得到
#   press:<键>           按键，如 press:Escape
#   wait:<毫秒>          等一会儿
#   eval:<js>            在页面里执行一段 JS（如调 window.__e2e 上的函数）
#   size:<宽>x<高>       换浏览器窗口大小（默认 1920x1080）
#   shot:<路径>          拍一张整页图存到这里（可写多次）
# 一次约 5～10 秒。不写 mine 时临时后端的标注目录是空的（标注、反馈相关的面板是空态）。不碰用户开着的标注工具和真标注；前端端口每次
# 自选空闲的。每步最多等 30 秒；某一步出错时照样拍下当时的页面再报错。
set -e
LOOK_CWD=$(pwd)
cd "$(dirname "$0")/../.."
flock . sh -c 'test -d node_modules || npm ci --no-audit --no-fund --loglevel=error'
LOOK_STEPS=$(node -e 'process.stdout.write(JSON.stringify(process.argv.slice(1)))' -- "$@")
export LOOK_CWD LOOK_STEPS
exec npx --no-install playwright test --config playwright.look.config.ts --workers=1
