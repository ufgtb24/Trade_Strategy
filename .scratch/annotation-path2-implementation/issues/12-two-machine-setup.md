# 两台机器的环境准备与首次往返（V-SYNC-1）

Status: ready-for-human
Progress: done
Claimed: 2026-12-02 ufgtb24 @ worktree impl/12-two-machine-setup
Blocked by: 05

## Purpose

让 upc 上也能标注，并且确认两台机器的标注和 K 线确实一致。

## Source

- [spec](../annotation-path2/spec.md) 的这几处：1.7；5.9；第 7 节 V-SYNC-1；第 13 节「upc」「一次性准备」。
- 决策：[数据和标注在两台机器之间同步](../annotation-path2/issues/07-two-machine-sync.md)的 Answer。
- 前置交付：[05](05-boxes-and-vocabulary.md)。第 1～3 步只要 [01](01-snapshot-fingerprint-and-annotation-dir.md) 完成就能做；第 4 步要用 05 的界面。

## Inherited Direction

- **cc 不碰用户的环境配置**（Syncthing、upc），由用户自己做，或者由用户在 upc 上开的 cc 会话来做。
- **upc 上的旧标注，删之前先列出来请用户确认**（用户 11-03）。
- **副本以 pc 那份为准，一次性拷到 upc**，不在 upc 上重新生成（spec 1.7）。

## What to build（人手步骤）

1. **Syncthing**：让 pc 和 upc 共享主目录下的 `annotations/`，打开文件版本保留。
   - 自测：在 pc 的 `annotations/` 里放一个临时文件，等它出现在 upc 上之后删掉。
2. **训练段副本**：把 pc 的 `datasets/pkls_until_20251231/`（含 01 写的指纹清单）拷到 upc。upc 上的旧副本先改名留底，确认无误后再删。
   - 自测：两台各跑一次 01 完成记录里给出的读指纹命令，输出相同。
3. **upc 上的旧标注**：在 upc 上开 cc，让它列出旧看图工具留下的文件（至少包括 `outputs/chart_workflow/` 下没进 git 的文件）。用户确认后再删。
4. **首次往返**：
   - 在 upc 上拉取已经合进 01～05 的 `annotation-path2`，运行 `uv sync`，启动网页，标一个框；
   - 等 Syncthing 同步完，在 pc 上刷新，看三件事：框在不在，有没有冲突提示，有没有指纹不符的提示。

## Blocked by

05

## Acceptance criteria

- V-SYNC-1 按 spec 第 7 节判：
  - pc 重放出的状态和 upc 一致，两边指纹相同，没有冲突提示；
  - 如果有冲突，提示要能说清是哪个对象。
- 结果记进 `evidence/12/`。
- 本票由用户亲自做：它要另一台机器、Syncthing 和人工操作。

## Validation responsibility

本票收口 V-SYNC-1。

## 完成记录

2026-12-04 关闭。合并提交 9c78d674（`--no-ff` 合回 `annotation-path2`）；本票只加了核对脚本和存证，都在 `evidence/12/`，没有改产品代码。

**用户的决定**：upc → pc 那一趟往返（在 upc 上标一个框、回 pc 看）不做，直接完结。原话：「我懒得做 upc → pc 那一趟了，因为 Syncthing 已经完全同步了相应的文件夹。直接完结」。

**核实了什么**（pc 本机只读，2026-12-04 11:26）
- Syncthing：upc 在线；`annotations/`、`outputs/annotation_rounds/`、`datasets/` 三个共享目录 upc 完成度都是 100%，两边都没有待收文件、没有拉取错误，三个目录里没有冲突副本（`evidence/12/syncthing-status.txt`）。
- 训练段副本：pc 重算指纹 `40508e77199b91e351ea09182fe7d3b87aadb2f50c6d82f4ddb30d578cbcf559`，5766 个文件，与清单一致；`datasets/` 全局 5768 个文件（5766 个 pkl 加两份清单）upc 已全部收齐，所以 upc 上是同一批文件（`evidence/12/pc-check.txt`）。
- 标注：pc 重放 323 批（全部是 pc 写的），没有冲突、没有依据未到的修改、没有越界成员框、没有不参与重放的文件；重放状态（去掉机器名）的 sha256 为 `a5f76e4c…`，标注文件清单的 sha256 为 `1fc34302…`（`evidence/12/pc-check.txt`）。核对脚本 `evidence/12/sync_check.py`，两台各跑一次比输出即可。

**V-SYNC-1 的结论：只验了一半。**
- 验过的：pc 写的文件完整到了 upc；两台副本相同。
- 没验的：upc 写的文件能不能到 pc、pc 读到后有没有冲突提示——upc 上还没标过，pc 的标注目录里没有 upc 的文件；upc 那边没跑过核对脚本，它检出的代码版本也没核对。
- upc 第一次真实标注之后，如果 pc 上出现冲突提示或指纹不符提示，按 spec 第 7 节 V-SYNC-1「没过」处理（回 5.9 改同步方法，已有文件不动）。

**没核实的人手步骤**
- 第 3 步 upc 上旧看图工具的标注是否已列出并删除：本会话没看到 upc 那边的结果。
- 第 1 步要求的「文件版本保留」：三个共享目录都没开（Syncthing 配置里 versioning 为空）。

**环境现状**（用户自己的配置，记下供以后参照）
- Syncthing 共享的是整个 `datasets/`，不只是副本目录。pc 的完整行情 `datasets/pkls`、`datasets/pkls_live` 由用户 2026-12-04 手动移进回收站；网页（看图、标注、找图、扫描档）和 annotation-round 都只读副本，不受影响。调参（tune-gates-v3 默认数据目录、旧版 tune-gates）和几个手动评估脚本仍读 `datasets/pkls`，下次调参前要重下；重下的完整行情会经这个共享传到 upc，下载脚本整目录重下时的删除也会传过去。
- `outputs/annotation_rounds/` 也在两台之间共享：一轮要在一台机器上走完，走完把 app 和 mapping 的改动提交推送后再换机器。

**没跑的检查**
- 独立代码审查（code-review）：没跑。本票没有产品代码，分支只加了 `.scratch/…/evidence/12/` 下一个只读核对脚本和两份存证。
- 全量测试：没跑。合并前后只差 `.scratch/` 下的文件，测试不读它们。

## Comments

- 2026-12-02 开工时补（调度会话，票面写成之后的变化）：① 远端 `origin/annotation-path2` 比 pc 落后 452 个提交，第 4 步在 upc 上拉取之前，pc 先推送一次（往外推，由用户自己推或批准）。② 票 23（feedback-atom-concept 实施批）之后反馈是新写法，旧版页面打开新写法的反馈可能存回旧样子；所以 upc 每次标注前先拉到和 pc 一样新的 `annotation-path2`，pc 合了新代码就再拉一次。③ 机器名：`configs/path2_web.yaml` 的 `machine` 为 null 时取主机名，只许字母、数字和下划线；upc 的主机名不合格时在 upc 本机配置里另起。
