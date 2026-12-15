"""修的运行的钩子:无人值守的修的运行(path2_web/annotation/fix_run.py 起的 claude -p)每调一次工具之前,Claude Code 先跑
这个脚本;它按命令文字和工具参数,拦下碰他的真标注、碰他开着的页面的调用(spec §5.5 第 ② 道与「他开着的页面碰不到」)。

    <python> -I fix_guard.py <规则.json>          # 钩子输入从标准输入读(Claude Code 的 PreToolUse 钩子)

只用标准库:钩子用的解释器里未必装着项目依赖。规则(真标注目录、页面端口、本机名)由起运行的代码从主目录的配置读好、
写成一份 JSON 交给它(fix_run.guard_rules);修的 worktree 里那份配置不算——那份修的运行自己改得到。

拦什么(都按文字认,不解析 shell 的全部语法:防的是修的运行无意中碰到,特意绕的拦不住,spec §5.5 已认)
- **真标注**:命令里写到真标注目录(配置给的路径、解析软链后的路径;~ 与 $HOME 写法也算;后面紧跟名字字符的不算,
  如 annotations-x、annotations.bak),或展开修的运行的标记变量(它的值就是真标注目录;只提到变量名不拦);读、写、改、
  搜文件的工具,路径落在真标注目录里。
- **起页面**:跑 run_path2_web.py(它起之前会先杀掉占着页面端口的进程)——直接执行、交给 python / uv run / sh 执行、
  python -m;只是搜、看、改这个文件不拦。
- **停页面**:kill、fuser -k、kill-port 这类命令和页面端口一起出现;pkill / killall 按名字关页面一类的进程(uvicorn、vite、
  node、python……)或带页面端口。关自己起的进程按进程号 kill 照放。
- **往页面发请求**:curl、wget、nc、浏览器这类客户端,参数里有本机的页面端口(localhost:8001、127.0.0.1:5171、:8009……;
  nc / telnet 单写端口数也算);python / node 等的内联代码(-c、-e、heredoc)里既有本机页面端口、又有发请求的写法;
  给程序设的环境变量指到本机页面端口;工具参数里的网址指到本机页面端口。
  命令里只是提到这个数(如在代码里搜 8001),或搜索、比对、改写带页面端口的网址文字(grep、sed、heredoc 写进文件)不拦:
  改版报告给他点的链接就是 http://localhost:<前端端口>/#…,修这段代码和测试少不了在命令里写到它。

拦下时回 deny 和原因,原因里写明这一条当成修不了、不换写法绕过去。读不懂钩子输入或规则时一律拦(以 2 退出)。
规则里给了 log 时,每次判定追加一行(时刻、工具、拦 / 放、原因、命令开头),供核对。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shlex
import sys

_SKIP = {"sudo", "nohup", "setsid", "exec", "time", "command", "builtin", "!", "then", "do", "else", "elif", "if",
         "while", "until", "{", "}"}
_WITH_OPTIONS = {"nice", "ionice", "stdbuf", "env", "npx", "bunx"}      # 后面跟着自己的选项,再跟真正的程序
_OPTION_ARGS = {"timeout": {"-s", "--signal", "-k", "--kill-after"},
                "xargs": {"-I", "-n", "-P", "-L", "-d", "-s", "-a", "-E", "--max-args", "--max-procs", "--delimiter"},
                "uv": {"--with", "--project", "--directory", "--python", "-p", "--group", "--extra", "--package",
                       "--env-file", "--index", "--index-url"},
                "nice": {"-n"}, "ionice": {"-c", "-n"}, "env": {"-u", "--unset", "-C", "--chdir"}}
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
_INTERPRETER = re.compile(r"(?:python[\d.]*|node|nodejs|deno|bun|ruby|perl|php)")
_INLINE = {"python": {"-c"}, "node": {"-e", "-p", "--eval", "--print"}, "nodejs": {"-e", "-p", "--eval", "--print"},
           "deno": {"eval"}, "bun": {"-e", "--eval"}, "ruby": {"-e"}, "perl": {"-e", "-E"}, "php": {"-r"}}
_PY_OPTION_ARGS = {"-W", "-X", "-Q"}
_REDIRECTS = {">", ">>", "<", ">&", "<&", ">|", "&>", "&>>", "<>"}
_CLIENTS = {"curl", "wget", "http", "https", "httpie", "xh", "nc", "ncat", "netcat", "telnet", "socat", "websocat",
            "xdg-open", "open", "gio", "sensible-browser", "x-www-browser", "firefox", "google-chrome",
            "google-chrome-stable", "chromium", "chromium-browser", "w3m", "lynx", "links", "ab", "hey", "wrk",
            "playwright"}
_PORT_ONLY_CLIENTS = {"nc", "ncat", "netcat", "telnet"}
_KILLERS = {"kill", "kill-port"}
_NAME_KILLERS = {"pkill", "killall"}
_PAGE_PROCESSES = re.compile(r"uvicorn|vite|node|npm|npx|python|path2_web|run_path2_web|esbuild|fastapi|gunicorn")
_REQUEST = re.compile(r"urlopen|urllib|requests|httpx|http\.client|aiohttp|fetch\s*\(|axios|XMLHttpRequest|socket|"
                      r"websocket|webbrowser|playwright|puppeteer|selenium|\.goto\s*\(|curl|wget")
_SCRIPT = "run_path2_web.py"
_RUNS_PAGE = "要跑 run_path2_web.py(它会先杀掉占着页面端口的进程)"
_MODULE = re.compile(r"(?:^|\.)run_path2_web$")
_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][\w.-]*)\1")
_ASSIGN = re.compile(r"[A-Za-z_]\w*=")
_PATH_KEYS = ("file_path", "notebook_path", "path")
DENY_TAIL = "。这一条当成修不了，记下原因，不换写法绕过去"


# ---------------------------------------------------------------- 判定

def check(tool: str, tool_input: dict, rules: dict, cwd: str | None = None) -> str | None:
    """一次工具调用该不该拦:拦返回原因(一句中文),放返回 None。rules 见 fix_run.guard_rules。"""
    if not isinstance(tool_input, dict):
        return None
    for key in _PATH_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value and _inside_annotations(value, rules, cwd):
            return f"{tool} 的路径落在他的真标注目录里:{value}"
    url = tool_input.get("url")
    if isinstance(url, str) and _local_page(rules).search(url):
        return f"{tool} 要打开他开着的页面端口:{url}"
    command = tool_input.get("command")
    if isinstance(command, str) and command.strip():
        return check_command(command, rules)
    return None


def check_command(command: str, rules: dict) -> str | None:
    """一条 shell 命令该不该拦(模块说明「拦什么」):拦返回原因,放返回 None。"""
    expanded = _expand_home(command, rules.get("home") or os.path.expanduser("~"))
    marker = rules.get("marker_env")
    if marker and re.search(rf"\$\{{?{re.escape(marker)}(?!\w)", command):
        return f"命令里展开了修的运行的标记 ${marker}(它的值就是他的真标注目录)"
    for d in rules["annotation_dirs"]:
        if re.search(re.escape(d.rstrip("/")) + r"(?![\w.\-])", expanded):
            return f"命令里写到了他的真标注目录 {d}"
    return _check_shell(command, rules, depth=0)


def _check_shell(text: str, rules: dict, depth: int) -> str | None:
    """按行、按段查一段 shell 文字(拦起页面、停页面、往页面发请求);depth 是 sh -c / eval 套了几层,超过 3 层不再查。"""
    if depth > 3:
        return None
    lines, bodies = _split_heredocs(text)
    for line, body in zip(lines, bodies):
        segments = _segments(line)
        for seg in segments:
            why = _check_segment(seg, body, rules, depth)
            if why:
                return why
        why = _check_killers(segments, line, rules)
        if why:
            return why
    return None


def _check_segment(seg: list[str], body: str, rules: dict, depth: int) -> str | None:
    """一段简单命令(没有 ; | && 这类连接符):body 是这一行挂的 heredoc 正文;shell -c、eval 里的命令递归查。"""
    page = _local_page(rules)
    words, assigns = _program_words(seg)
    for a in assigns:
        if page.search(a):
            return f"给程序设的环境变量指到他开着的页面:{a}"
    if not words:
        return None
    prog, args = os.path.basename(words[0]), words[1:]
    if prog == _SCRIPT:
        return _RUNS_PAGE
    if prog in _SHELLS:
        for i, w in enumerate(args):
            if w.startswith("-") and not w.startswith("--") and "c" in w[1:] and i + 1 < len(args):
                return _check_shell(args[i + 1], rules, depth + 1)
            if not w.startswith("-"):
                return _RUNS_PAGE if os.path.basename(w) == _SCRIPT else None
        return None
    if prog == "eval":
        return _check_shell(" ".join(args), rules, depth + 1)
    if _INTERPRETER.fullmatch(prog):
        return _check_interpreter(prog, args, body, rules)
    if prog in _CLIENTS:
        hit = next((w for w in args if page.search(w)), None)
        if hit is None and prog in _PORT_ONLY_CLIENTS:
            hit = next((w for w in args if w in rules["ports"]), None)
        if hit is not None:
            return f"要用 {prog} 往他开着的页面端口发请求:{hit}"
    return None


def _check_interpreter(prog: str, args: list[str], body: str, rules: dict) -> str | None:
    """python / node 这类:跑的是 run_path2_web.py 拦;内联代码里既有本机页面端口又有发请求的写法拦。"""
    flags = _INLINE.get(re.sub(r"[\d.]+$", "", prog), set())
    code = None
    i = 0
    while i < len(args):
        w = args[i]
        if w in ("<<", "<<-"):                    # heredoc 正文就是代码
            code = body
            break
        if w == "<<<":
            code = args[i + 1] if i + 1 < len(args) else ""
            break
        if w in _REDIRECTS:
            i += 2
            continue
        if w == "-m" and i + 1 < len(args):
            return _RUNS_PAGE if _MODULE.search(args[i + 1]) else None
        if w in flags and i + 1 < len(args):
            code = args[i + 1]
            break
        if w.startswith("-") and w != "-":
            i += 2 if w in _PY_OPTION_ARGS else 1
            continue
        if w != "-":                               # 脚本文件
            return _RUNS_PAGE if os.path.basename(w) == _SCRIPT else None
        i += 1
    else:
        code = body or None                        # 不带脚本:代码从标准输入来(管道进来的 heredoc)
    if code and _local_page(rules).search(code) and _REQUEST.search(code):
        return f"{prog} 的内联代码要往他开着的页面端口发请求"
    return None


def _check_killers(segments: list[list[str]], line: str, rules: dict) -> str | None:
    """停页面端口上的进程:同一行里有关进程的命令,又出现页面端口(或按名字关页面一类的进程)。"""
    port = _port_token(rules)
    for seg in segments:
        words, _ = _program_words(seg)
        if not words:
            continue
        prog, args = os.path.basename(words[0]), words[1:]
        killer = prog in _KILLERS or (prog == "fuser" and any(w.startswith("-") and "k" in w for w in args))
        if killer and port.search(line):
            return f"要用 {prog} 停他开着的页面端口上的进程(关自己起的进程按进程号)"
        if prog in _NAME_KILLERS:
            named = [w for w in args if not w.startswith("-")]
            if port.search(line) or any(_PAGE_PROCESSES.search(w) for w in named):
                return f"要用 {prog} 按名字关进程,会连带他开着的页面(关自己起的进程按进程号)"
    return None


# ---------------------------------------------------------------- 拆命令

def _split_heredocs(text: str) -> tuple[list[str], list[str]]:
    """按行拆开:heredoc 的正文从命令里拿掉,挂在引出它的那一行上。返回 (各行, 各行挂的正文)。"""
    lines, bodies = [], []
    raw = text.split("\n")
    i = 0
    while i < len(raw):
        line = raw[i]
        i += 1
        delims = [m.group(2) for m in _HEREDOC.finditer(line)]
        body = []
        for d in delims:
            while i < len(raw) and raw[i].strip() != d:
                body.append(raw[i])
                i += 1
            i += 1
        if lines and lines[-1].rstrip().endswith("\\"):     # 续行
            lines[-1] = lines[-1].rstrip()[:-1] + " " + line
            bodies[-1] += "\n".join(body)
            continue
        lines.append(line)
        bodies.append("\n".join(body))
    return lines, bodies


def _segments(line: str) -> list[list[str]]:
    """一行拆成几段简单命令:; & | ( ) 与反引号都算分隔(「$(」拆成 $ 与「(」,$ 丢掉);引号按 shell 的规矩去掉。
    拆不动(引号没配对)就按空白拆。重定向符号(> < << <<< 这些)留在段里,由各处自己认。"""
    text = line.replace("`", " ; ")
    try:
        lex = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>")
        lex.whitespace_split = True
        lex.commenters = ""
        tokens = list(lex)
    except ValueError:
        tokens = text.split()
    out, cur = [], []
    for t in tokens:
        if t and set(t) <= set(";&|()"):
            if cur:
                out.append(cur)
            cur = []
        elif t != "$":
            cur.append(t)
    if cur:
        out.append(cur)
    return out


def _program_words(seg: list[str]) -> tuple[list[str], list[str]]:
    """去掉打头的环境变量赋值与包装(sudo、nohup、timeout、xargs、uv run、npx……),返回 (程序及其参数, 赋值)。"""
    assigns, i = [], 0
    while i < len(seg):
        w = seg[i]
        if _ASSIGN.match(w):
            assigns.append(w)
            i += 1
            continue
        if w in _REDIRECTS:
            i += 2
            continue
        base = os.path.basename(w)
        if base in _SKIP:
            i += 1
        elif base == "uv" and i + 1 < len(seg) and seg[i + 1] == "run":
            i = _skip_options(seg, i + 2, _OPTION_ARGS["uv"])
        elif base == "pnpm" and i + 1 < len(seg) and seg[i + 1] in ("dlx", "exec"):
            i = _skip_options(seg, i + 2, set())
        elif base == "timeout":
            i = _skip_options(seg, i + 1, _OPTION_ARGS["timeout"]) + 1      # 再跳过时长
        elif base in _WITH_OPTIONS or base == "xargs":
            i = _skip_options(seg, i + 1, _OPTION_ARGS.get(base, set()))
        else:
            return seg[i:], assigns
    return [], assigns


def _skip_options(words: list[str], i: int, with_arg: set) -> int:
    """从 i 起跳过选项(带参数的连参数一起),返回第一个不是选项的位置。"""
    while i < len(words) and words[i].startswith("-") and words[i] != "-":
        i += 2 if words[i] in with_arg else 1
    return i


# ---------------------------------------------------------------- 规则

def _expand_home(text: str, home: str) -> str:
    home = home.rstrip("/")
    text = text.replace("${HOME}", home).replace("$HOME", home)
    return re.sub(r"(?<![\w./-])~(?=/|$|\s)", home, text)


def _local_page(rules: dict) -> re.Pattern:
    """本机页面端口的写法:本机主机名(或不写主机)加冒号加页面端口。"""
    hosts = ["localhost", r"127(?:\.\d{1,3}){3}", r"0\.0\.0\.0", r"\[::1?\]", "::1"]
    if rules.get("hostname"):
        hosts.append(re.escape(rules["hostname"]))
    ports = "|".join(re.escape(p) for p in rules["ports"])
    return re.compile(rf"(?:(?<![\w.-])(?:{'|'.join(hosts)})|(?<![\w.\]:-])):(?:{ports})(?!\d)", re.IGNORECASE)


def _port_token(rules: dict) -> re.Pattern:
    """命令里单独出现的页面端口数(前后不连着别的数字、字母和点)。"""
    ports = "|".join(re.escape(p) for p in rules["ports"])
    return re.compile(rf"(?<![\w.])(?:{ports})(?![\w.])")


def _inside_annotations(path: str, rules: dict, cwd: str | None) -> bool:
    """工具参数里的路径(相对的按工具的工作目录解析、解析软链)是不是真标注目录或在它里面。"""
    p = os.path.expanduser(path)
    if not os.path.isabs(p):
        p = os.path.join(cwd or os.getcwd(), p)
    real = os.path.realpath(p)
    for d in rules["annotation_dirs"]:
        for base in {os.path.normpath(d), os.path.realpath(d)}:
            if real == base or real.startswith(base.rstrip("/") + "/"):
                return True
    return False


# ---------------------------------------------------------------- 钩子入口

def main(argv=None) -> int:
    """钩子入口:argv[0] 是规则文件,钩子输入从标准输入读。拦就打印 deny;读不懂就以 2 退出(Claude Code 拦下)。"""
    argv = sys.argv[1:] if argv is None else argv
    try:
        with open(argv[0], encoding="utf-8") as f:
            rules = json.load(f)
        event = json.load(sys.stdin)
        tool, tool_input = event.get("tool_name", ""), event.get("tool_input") or {}
        why = check(tool, tool_input, rules, event.get("cwd"))
    except Exception as e:  # noqa: BLE001 —— 读不懂就拦(钩子以 2 退出时 Claude Code 拦下这次调用)
        print(f"修的运行护栏读不懂这次调用({type(e).__name__}: {e}),先拦下", file=sys.stderr)
        return 2
    if rules.get("log"):
        _log(rules["log"], tool, tool_input, why)
    if why:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": f"修的运行护栏拦下:{why}{DENY_TAIL}"}}, ensure_ascii=False))
    return 0


def _log(path: str, tool: str, tool_input, why) -> None:
    head = tool_input.get("command") or tool_input.get("file_path") or tool_input.get("url") or "" \
        if isinstance(tool_input, dict) else ""
    line = {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "tool": tool,
            "deny": why, "input": str(head)[:200]}
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    except OSError:
        pass


if __name__ == "__main__":
    raise SystemExit(main())
