"""一次性只读抽查（critic B 段）：逐批截取重放，看共享 issue 之后有没有「各处一起改」（同一批里一个 issue 的
几处 note / nodes 同时变了），以及每处反馈加入 issue 时是新写的还是挑来的。不写任何文件。从仓库根运行。"""
import yaml
from path2_web.annotation.store import read_annotations

cfg = yaml.safe_load(open('configs/path2_web.yaml'))
last = read_annotations(cfg)['machines']['pc']['through']
prev = {}
for seq in range(150, last + 1):
    st = read_annotations(cfg, as_of={'pc': seq})['state']
    cur = {f['id']: (ch['symbol'], f.get('issue'), f['note'], tuple(f.get('nodes') or ()))
           for ch in st['charts'] for f in (ch.get('feedback') or [])}
    if cur != prev:
        changed = [k for k in set(cur) | set(prev) if cur.get(k) != prev.get(k)]
        for k in sorted(changed):
            a, b = prev.get(k), cur.get(k)
            if a is None:
                kind = '新建'
            elif b is None:
                kind = '删除'
            else:
                kind = '改' + ('note' if a[2] != b[2] else '') + ('nodes' if a[3] != b[3] else '') + ('issue' if a[1] != b[1] else '')
            sym = (b or a)[0]
            iss = (b or a)[1]
            print(seq, k, sym, kind, 'issue=', iss, '|', (b or a)[2][:20].replace('\n', '/'))
        # 同一批里同一 issue 有 >=2 处 note/nodes 都变了
        by_issue = {}
        for k in changed:
            a, b = prev.get(k), cur.get(k)
            if a and b and b[1] and (a[2] != b[2] or a[3] != b[3]):
                by_issue.setdefault(b[1], []).append(k)
        for iss, ks in by_issue.items():
            if len(ks) >= 2:
                print('   >>> 各处一起改:', seq, iss, ks)
    prev = cur
