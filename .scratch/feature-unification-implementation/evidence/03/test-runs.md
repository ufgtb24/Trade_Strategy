# 票 03 测试运行记录

- 相关测试（test-suite 的 select_tests.py --run）：审查修改之后，提交 `808e414` 上 41 个文件全过（ok=41）。
- 全量（run_suite.py run，合进 annotation-path2 之后）：提交 `809d087b26e48be93c8dafe28a0891f7174aba79`，工作区干净；collected 2558、全部跑完；ok=209 个文件，known=5 个文件（8 条已登记的已知失败：共用数据里缺 AA / ACUT 的 pkl、throwback_v4 四条算法期望、path2 自包含测试读到词表里一句 BreakoutStrategy），没有新增失败。运行记录里 commit 即上面那个、dirty=false、interrupted=null、new_fail=[]、gpu_busy=false、unrun=[]（显卡部分没有被挡、没有未跑的文件）。记录：`~/.cache/test-suite/Trade_Strategy-00866f96f8a6/runs/20261206T110600-976837.json`。
- 前端类型检查（path2_web_ui 里 `npx vue-tsc -b`）：通过。
- FU-V2 证据脚本（fu_v2_check.py，结果 fu_v2_result.txt）在审查修改后重跑：A、B、E、F 与 golden 全过；C、D 认不出（照实记）。
