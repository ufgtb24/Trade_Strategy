"""上限「调高要附他的原话」那道检查的原型。只在临时 clone 里跑过,结论是不建(见 03 第一部分第 4 节)。
已知会误拦:现在的 HEAD(79570 > 曾到过的 79550);他批准调高一次之后,每次正当调低都再被拦。"""
import re, subprocess, sys
P=".claude/skills/annotation-fix/scripts/rules.py"
def raised(root="."):
    log=subprocess.run(["git","-C",root,"log","-p","--format=","-G^LIMIT = ","--",P],capture_output=True,text=True).stdout
    past=[int(x) for x in re.findall(r"^\+LIMIT = (\d+)",log,re.M)]
    line=re.search(r"^LIMIT = (\d+).*$",open(f"{root}/{P}").read(),re.M)
    if past and int(line[1])>min(past) and not re.search(r"他 20\d\d-\d\d-\d\d 说「[^」]+」",line[0]):
        return f"上限 {line[1]} 比以前降到过的 {min(past)} 高:先问他,同意了在这一行末尾写「他 <日期> 说「<原话>」」;没同意就删文字"
    return None
if __name__=="__main__": print(raised(sys.argv[1] if len(sys.argv)>1 else ".") or "没调高")
