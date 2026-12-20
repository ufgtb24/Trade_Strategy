"""起一个带屏幕的命令，常驻；往 <名>.in 写一行 JSON 发按键，屏幕随时落到 <名>.scr。
用法：ptyd.py <名> <cwd> -- 命令…  输入行：{"t":"文字"} 或 {"k":"enter|esc|left|up|down|ctrl-c|ctrl-z|space|right"}"""
import sys,os,pty,select,json,time,fcntl,termios,struct,signal
import pyte
name,cwd=sys.argv[1],sys.argv[2]; cmd=sys.argv[4:]
W=os.path.dirname(os.path.abspath(__file__)); inp=f'{W}/{name}.in'; scr=f'{W}/{name}.scr'; raw=f'{W}/{name}.raw'
K={'enter':'\r','esc':'\x1b','left':'\x1b[D','right':'\x1b[C','up':'\x1b[A','down':'\x1b[B','ctrl-c':'\x03','ctrl-z':'\x1a','space':' ','ctrl-o':'\x0f'}
if os.path.exists(inp): os.remove(inp)
os.mkfifo(inp)
pid,fd=pty.fork()
if pid==0:
    os.chdir(cwd); os.environ['TERM']='xterm-ghostty'; os.environ['COLUMNS']='150'; os.environ['LINES']='50'
    os.execvp(cmd[0],cmd)
fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',50,150,0,0))
open(f'{W}/{name}.pid','w').write(f'{os.getpid()} {pid}')
screen=pyte.Screen(150,50); st=pyte.ByteStream(screen); rf=open(raw,'wb')
ifd=os.open(inp,os.O_RDWR|os.O_NONBLOCK); buf=b''; last=0
def dump():
    open(scr,'w').write(f'title={screen.title!r} t={time.strftime("%T")}\n'+'\n'.join(''.join(screen.buffer[y][x].data for x in range(150)).rstrip() for y in range(50))+'\n')
while True:
    r,_,_=select.select([fd,ifd],[],[],0.3)
    if fd in r:
        try: d=os.read(fd,65536)
        except OSError: break
        if not d: break
        rf.write(d); rf.flush()
        try: st.feed(d)
        except Exception: pass
    if ifd in r:
        buf+=os.read(ifd,65536)
        while b'\n' in buf:
            l,buf=buf.split(b'\n',1); e=json.loads(l)
            os.write(fd,(e['t'] if 't' in e else K[e['k']]).encode()); time.sleep(0.15)
    if time.time()-last>0.3: dump(); last=time.time()
dump(); open(scr,'a').write('\n[进程已退出]\n'); os.remove(inp)
