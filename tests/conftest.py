"""所有测试共用的总闸:测试里弹不出真窗口、发不出真桌面提醒。

记下一件标注工具的毛病就会自己弹窗(path2_web/annotation/fix_launch.py),测试忘了换成假的就弹到用户桌面上。所以在这里一次关死,
不靠每份测试记得:弹窗与提醒用的命令一律到一个不存在的目录里去找,测试起的子进程也一样。要看它们怎么被调的测试,把 BIN_ENV 指到
自己放了假命令的目录。核它关得住的测试在 tests/path2_web/test_annotation_fix_window.py。
"""
import os

os.environ["ANNOTATION_FIX_BIN"] = "/nonexistent/测试里没有真的"
