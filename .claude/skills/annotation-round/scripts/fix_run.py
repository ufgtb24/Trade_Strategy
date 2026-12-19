"""已停用:后台无人值守地修标注工具。只打印一句现在怎么办就退出,什么也不起。

留着这个文件名,是因为拿着旧规矩的会话(它开始之后 skill 才改的)交还时还会来跑 start / resume;删掉它,那些会话会把
「找不到文件」当成工具的毛病去绕。起修的运行的代码在 path2_web/annotation/fix_run.py,现在没有命令调它。
"""
from __future__ import annotations

STOPPED = ("已停用：标注工具的毛病不再在后台自动修。记下的照常记着，这里不用起什么；"
           "用户想改时，请他另开一个对话打 /annotation-fix。你手上的规矩是旧的：重新调一次 annotation-round 再往下走。")


def main(argv=None) -> int:
    """什么参数都收(旧规矩里的 start、resume、status 都会来),一律打印 STOPPED、以 0 退出。"""
    print(STOPPED)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
