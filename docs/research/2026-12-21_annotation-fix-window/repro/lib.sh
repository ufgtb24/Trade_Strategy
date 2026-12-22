P=/tmp/claude-1000/s/741873430119/scratchpad/probe; J=~/.claude/projects/-tmp-claude-1000-s-741873430119-scratchpad-probe-repo
say(){ printf '%s' "$2" > $P/s/$1/in; sleep 0.6; printf '\r' > $P/s/$1/in; }
stat_of(){ python3 -c "import json,sys;print(json.load(open('/home/yu/.claude/sessions/'+open('$P/s/$1/pid').read()+'.json')).get('status'))" 2>/dev/null || echo 无登记; }
idle(){ sleep 2; for i in $(seq 1 ${2:-240}); do [ "$(stat_of $1)" = idle ] && return 0; sleep 0.5; done; echo "$1 没等到 idle: $(stat_of $1)"; return 1; }
