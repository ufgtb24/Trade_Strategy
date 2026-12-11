"""记录用桩:在给定端口上同时听 127.0.0.1 与 ::1,记下每个 TCP 连接和收到的第一段字节(请求行),回 503。
用法: python stub.py <日志> <端口> [<端口> ...]"""
import socket, sys, threading, time

log_path, ports = sys.argv[1], [int(p) for p in sys.argv[2:]]
lock = threading.Lock()

def record(line):
    with lock, open(log_path, 'a') as f:
        f.write(f"{time.strftime('%H:%M:%S')} {line}\n")

def serve(family, host, port):
    s = socket.socket(family, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if family == socket.AF_INET6:
        s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
    s.bind((host, port)); s.listen(64)
    while True:
        c, addr = s.accept()
        try:
            c.settimeout(2)
            data = c.recv(4096)
        except Exception:
            data = b''
        record(f"CONNECT port={port} from={addr[0]} first={data[:120]!r}")
        try:
            c.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 4\r\nConnection: close\r\n\r\nstub")
        except Exception:
            pass
        c.close()

for p in ports:
    for fam, host in [(socket.AF_INET, '127.0.0.1'), (socket.AF_INET6, '::1')]:
        threading.Thread(target=serve, args=(fam, host, p), daemon=True).start()
record(f"READY ports={ports}")
while True:
    time.sleep(3600)
