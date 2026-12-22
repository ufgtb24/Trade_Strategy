#!/bin/bash
python3 - $1 ${2:-1200} <<'X'
import re,sys
t=open('/tmp/claude-1000/s/741873430119/scratchpad/probe/s/'+sys.argv[1]+'/tty.log','rb').read().decode('utf8','replace')
t=re.sub(r'\x1b\[(\d+)C',lambda m:' '*int(m[1]),t);t=re.sub(r'\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07|\x1b.','',t);t=re.sub(r'\n\s*\n+','\n',t.replace('\r','\n'))
print(t[-int(sys.argv[2]):])
X
