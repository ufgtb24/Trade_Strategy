"""箱子唯一的出网口:监听一个 unix socket,只转发 HTTPS CONNECT;行情站点与本机地址一律拒绝,其余交给上游代理。"""
import socket,socketserver,sys,threading,os
SOCK,LOG=sys.argv[1],sys.argv[2]
UP=('127.0.0.1',7897)
DENY=('finance.yahoo.com','stooq.com','alpaca.markets','tiingo.com','eodhd.com','polygon.io','massive.com','alphavantage.co','nasdaq.com','marketwatch.com')
def pump(a,b):
    try:
        while (d:=a.recv(65536)): b.sendall(d)
    except OSError: pass
    for s in (a,b):
        try: s.shutdown(socket.SHUT_RDWR)
        except OSError: pass
class H(socketserver.BaseRequestHandler):
    def handle(self):
        c=self.request; buf=b''
        while b'\r\n\r\n' not in buf:
            d=c.recv(4096)
            if not d: return
            buf+=d
        verb,target=buf.split(b' ',2)[:2]; host=target.decode().rsplit(':',1)[0].strip('[]').lower()
        bad=verb!=b'CONNECT' or host in('localhost','::1') or host.startswith(('127.','10.','192.168.','169.254.')) or any(host==x or host.endswith('.'+x) for x in DENY)
        open(LOG,'a').write(('拒 ' if bad else '放 ')+host+'\n')
        if bad: c.sendall(b'HTTP/1.1 403 Forbidden\r\n\r\n'); return
        u=socket.create_connection(UP); u.sendall(buf)
        t=threading.Thread(target=pump,args=(u,c),daemon=True); t.start(); pump(c,u); t.join()
class S(socketserver.ThreadingMixIn,socketserver.UnixStreamServer): daemon_threads=True
if os.path.exists(SOCK): os.unlink(SOCK)
S(SOCK,H).serve_forever()
