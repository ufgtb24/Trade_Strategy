W=/home/yu/.cache/repair-two-ways
export TRIAL_DIR=$W TRIAL_LOG=$W/log ANNOTATION_FIX_BIN=/nonexistent
unset DISPLAY WAYLAND_DISPLAY
for v in $(env | grep -oE '^(CLAUDE[A-Z_]*|AI_AGENT)=' | tr -d =); do unset $v; done
