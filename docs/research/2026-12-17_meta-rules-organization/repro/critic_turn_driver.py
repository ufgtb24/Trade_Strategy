"""critic 一次性实验的驱动：在同一个 claude -p 进程里一条一条喂用户消息，
每条都等上一条的 result 事件出来再发，保证回合先后分得开。
用法：python3 critic_turn_driver.py <输出 stream.jsonl> <消息1> [<消息2> ...] -- <claude 参数...>
最后一条发出后关闭 stdin，读到进程结束（子代理在后台时进程会等它回来）。
"""
import json, subprocess, sys, threading, queue

def main():
    args = sys.argv[1:]
    out = args[0]
    sep = args.index('--')
    msgs, cargs = args[1:sep], args[sep + 1:]
    p = subprocess.Popen(['claude', '-p', '--input-format', 'stream-json', '--output-format', 'stream-json',
                          '--verbose'] + cargs, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    q = queue.Queue()
    f = open(out, 'w')
    def reader():
        for line in p.stdout:
            f.write(line); f.flush()
            try:
                if json.loads(line).get('type') == 'result':
                    q.put(1)
            except Exception:
                pass
        q.put(None)
    threading.Thread(target=reader, daemon=True).start()
    for i, m in enumerate(msgs):
        p.stdin.write(json.dumps({'type': 'user', 'message': {'role': 'user', 'content': m}}, ensure_ascii=False) + '\n')
        p.stdin.flush()
        if i < len(msgs) - 1:
            if q.get(timeout=400) is None:
                break
    p.stdin.close()
    p.wait(timeout=500)

main()
