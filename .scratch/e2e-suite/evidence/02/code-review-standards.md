# 票 02 独立审查：规范轴（code-review 子代理报告原文，2026-12-11，审 b06ca865...667c6070）

## 规范轴审查：票 02 证据（下文路径都相对 `.scratch/e2e-suite/evidence/02/`）

### 硬违规（成文规范）
1. **rm 的路径用了裸变量**（用户级 rm 规则）：`scripts/repro_old.sh` 第 39、40、92、101 行，变量是 `$UI`、`$TMP`、`$LEFT`。脚本只开了 `set -u`，如果 git rev-parse 失败，`$UI` 会变成 `/path2_web_ui`。应写成 `"${UI:?}"` 这种形式。
2. **证据认不出跑的是哪版代码**（implementation-tickets.md「Completion artifacts」）：跑前跑后的状态只记 HEAD，git status 又排除了 `.scratch`，所以认不出脚本的版本。
   - `raw/old-326ab558/state.txt` 记的是 d75d652a，但产出它的 `repro_old.sh` 是后来 667c6070 才提交的那版。
   - `raw/diag/*.log` 没记任何版本。
   - `raw/smoke-2workers` 跑在 b06ca865 上，工作区有 1 处改动，却只留了哈希。
   - 四遍主数据都在 a16657e9 上、工作区干净，没有问题。
3. **外部输入没记身份**（同一节）：`analyze.py` 第 29、39 行读的是当前工作树里的 e2e，用来定「serial 模式」那一列。等票 04 改了 spec，再跑这个脚本，这一列就会变。
4. **缺 docstring**（CLAUDE.md 编码规范）：`analyze.py` 里只有 `browser_steps` 有，`sample_procs.py` 里只有 `widx` 有，其余函数和类都没有。

### 判断题（基线坏味道）
- **Data Clumps**：`analyze.py:91` 的 8 元组靠 `w[2]`、`w[5..7]` 取值；`mem()` 返回 7 元组；`sample_procs.py:173` 用 4 元列表。
- **Duplicated Code / Repeated Switches**：第一例、最后一例的时刻在 189、245、309、323 行各算一遍；「skipped」的分类在 113–117 行和 210–214 行写了两套，而且标签不一致。
- **Mysterious Name**：`ms`、`tb`/`te`、`P`/`S`、`rd`；第 116 行的 `st_` 赋值后没用到。
- **敏感内容（轻）**：raw 日志里有含用户名的绝对路径；`state.txt` 列出了桌面进程（远程桌面、代理客户端）。

### 通过的项
- 没有超过 1 MB 的文件，最大 471 KB。
- 关进程都按记下的进程号或进程组。
- 注释是中文；没有引用 `docs/research`；项目 rules 的适用路径都不含 `.scratch`。
