"""票 02：11-15 以后每个标注批次改了哪几种记录（只读：经 store.batch_changes，不自己解析文件）。
用途：分清哪些批次是用户在页面上标的（反馈、样本、框），哪些是会话经脚本代写的（pattern 定义、特征定义、
旧反馈标准化那一批）。会话代写的批次不当成「恢复标注」。时间为本机时区（EST）。
用法：在仓库根目录 uv run python .scratch/skill-led-annotation/scripts/02-batch-kinds.py"""
import collections, datetime
from path2_web.config import load_config, annotation_dir
from path2_web.annotation import store

def main():
    cfg = load_config()
    names = []
    for n in store._list_names(annotation_dir(cfg)):
        m = store._FILE_RE.fullmatch(n)
        if not m:
            continue
        t = datetime.datetime.strptime(m.group(2), "%Y%m%dT%H%M%S.%fZ").replace(
            tzinfo=datetime.timezone.utc).astimezone()
        if t.strftime("%Y-%m-%d") >= "2026-11-15":
            names.append((t, n[:-5]))
    for t, stem in sorted(names):
        ch = store.batch_changes(cfg, stem)
        kinds = collections.Counter()
        for op in ch["ops"]:
            act = "新建" if op["before"] is None else ("删" if op["after"] is None else "改")
            kinds[f"{op['kind']}{act}"] += 1
        print(f"{t:%m-%d %H:%M} {stem} " + " ".join(f"{k}×{v}" for k, v in sorted(kinds.items())))

if __name__ == "__main__":
    main()
