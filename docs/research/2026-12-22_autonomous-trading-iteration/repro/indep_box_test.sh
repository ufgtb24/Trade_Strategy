#!/bin/bash
# 试隔离箱:箱里跑得动 claude、连得上 Anthropic;看不到 home、docker、Clash,连不上行情站。用法: bash indep_box_test.sh <空目录>
set -u; D=${1:?要一个空目录}; HERE=$(cd "$(dirname "$0")" && pwd); mkdir -p "$D"/{home,work,net}
python3 -I "$HERE/indep_box_gate.py" "$D/net/s.sock" "$D/net/log" & GP=$!; sleep 1
bwrap --ro-bind /usr /usr --ro-bind /etc /etc --ro-bind "$HOME/.local/share/claude" /opt/claude \
  --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp \
  --bind "$D/home" /home/w --bind "$D/work" /work --bind "$D/net/s.sock" /gate.sock --chdir /work --clearenv \
  --setenv PATH /usr/bin:/bin --setenv HOME /home/w --setenv HTTPS_PROXY http://127.0.0.1:8888 --setenv https_proxy http://127.0.0.1:8888 \
  --unshare-net --unshare-pid --die-with-parent /bin/bash -c '
socat TCP-LISTEN:8888,fork,reuseaddr UNIX-CONNECT:/gate.sock & sleep 1
for u in https://api.anthropic.com/ https://arxiv.org/ https://query1.finance.yahoo.com/ https://data.alpaca.markets/; do echo "$u $(curl -sS -m 20 -o /dev/null -w "%{http_code}" $u 2>/dev/null)"; done
echo "Clash: $(curl -sS --noproxy "*" -m 5 http://127.0.0.1:7897/ 2>&1)"
CLAUDE_CODE_OAUTH_TOKEN=${TOK:-fake} timeout 60 /opt/claude/versions/$(ls /opt/claude/versions | sort -V | tail -1) -p "say ok" </dev/null 2>&1 | head -2
ls /home/yu /var/run/docker.sock 2>&1'; kill $GP; echo "--- 口子日志"; sort "$D/net/log" | uniq -c
