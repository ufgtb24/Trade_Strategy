"""票 02：按天数标注批次文件（只读，只列文件名，不读文件内容）。

用 path2_web.annotation.store 自己的 _list_names 与文件名规则 _FILE_RE 取「机器名-UTC 时间戳-序号」，
时间换成本机时区（美东 EST，与提交记录、轮次文件名同一时区）后按 日期×机器 计批次数（每次保存 = 一个批次文件）。
用法：在仓库根目录 uv run python .scratch/skill-led-annotation/scripts/02-annotation-batch-days.py
"""
import collections, datetime
from path2_web.config import load_config, annotation_dir
from path2_web.annotation import store

def main():
    cfg = load_config()
    adir = annotation_dir(cfg)
    c = collections.Counter()
    for name in store._list_names(adir):
        m = store._FILE_RE.fullmatch(name)
        if not m:
            continue
        ts = m.group(2)  # 例 20261103T142530.123Z
        t = datetime.datetime.strptime(ts, "%Y%m%dT%H%M%S.%fZ").replace(
            tzinfo=datetime.timezone.utc).astimezone()
        c[(t.strftime("%Y-%m-%d"), m.group(1))] += 1
    for (d, mach), n in sorted(c.items()):
        print(d, mach, n)

if __name__ == "__main__":
    main()
