# 每遍一个目录。用法:RUN=r1 . env.sh
T=/home/yu/PycharmProjects/Trade_Strategy/docs/research/2026-12-22_annotation-fix-orchestration/repro/trial
W=/tmp/claude-1000/s/741873430119/scratchpad/ws; B=$W/${RUN:?先给 RUN}; R=$B/Trade_Strategy; L=$B/log; mkdir -p "$L"
SLUG=$(printf %s "$R" | sed 's/[^A-Za-z0-9]/-/g'); PJ=$HOME/.claude/projects/$SLUG
export TRIAL_DIR=$B TRIAL_REPO=$R TRIAL_LOG=$L ANNOTATION_FIX_BIN=$W/bin DBUS_SESSION_BUS_ADDRESS=unix:path=$B/nobus PATH=$W/bin:$PATH
unset DISPLAY WAYLAND_DISPLAY
