"""起一个交互 claude,不弹窗:伪终端里跑,输入从 fifo 来,输出写日志。一次性试验脚本。

用法: python3 ptyrun.py <状态目录> <工作目录> -- <命令...>
状态目录里:in(fifo,写进去的字节原样打进终端)、tty.log(输出)、pid(命令的进程号)、rc(退出后写)。
"""
import fcntl, os, pty, select, struct, sys, termios
st, cwd = sys.argv[1:3]; cmd = sys.argv[4:]
os.makedirs(st, exist_ok=True)
fifo = f"{st}/in"
if not os.path.exists(fifo): os.mkfifo(fifo)
if os.path.exists(f"{st}/rc"): os.remove(f"{st}/rc")
if os.fork(): os._exit(0)
os.setsid()
if os.fork(): os._exit(0)
nul = os.open(os.devnull, os.O_RDWR)
for i in (0, 1, 2): os.dup2(nul, i)
pid, fd = pty.fork()
if pid == 0:
    for k in list(os.environ):
        if k.startswith("CLAUDE") and k not in ("CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS",) and not k.startswith("CLAUDE_CONFIG"):
            del os.environ[k]
    os.environ["TERM"] = "xterm-256color"
    os.chdir(cwd); os.execvp(cmd[0], cmd)
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 45, 160, 0, 0))
open(f"{st}/pid", "w").write(str(pid))
inp = os.open(fifo, os.O_RDWR | os.O_NONBLOCK)
log = open(f"{st}/tty.log", "ab", buffering=0)
while True:
    r, _, _ = select.select([fd, inp], [], [], 1)
    if fd in r:
        try: b = os.read(fd, 65536)
        except OSError: b = b""
        if not b: break
        log.write(b)
    if inp in r:
        os.write(fd, os.read(inp, 65536))
_, rc = os.waitpid(pid, 0)
open(f"{st}/rc", "w").write(str(rc))
