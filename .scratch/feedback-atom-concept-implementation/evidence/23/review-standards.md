# 代码审查：照编码规范（独立子代理，对 fed6bec7...732aa624）

## 原文要点

- 没有硬违规：没有超过 1 MB 的文件；证据脚本里没有 `rm`；删句之后「两个例外」「只有两种写」的数目对得上；没有地方还指向已删的
  between-rounds.md 第 7 节；`git grep standardize_feedback -- ':!.scratch'` 为空；例子文件说明新写的那句指向的测试和两个函数都在；
  产品文件里没起新名字。
- 待确认（Completion artifacts「证据写明跑的是哪份代码」）：写入、写后核对、单项核对三份输出没写明是哪份代码跑的；
  `scripts/gen_table.py` 从当前目录加载已删的脚本，HEAD 上跑不起来，只能靠 fed6bec7 复现。
- 酌情：
  1. `test-runs.md` 引了 `~/.cache/test-suite/...` 的记录路径（临时产物不引用）。
  2. `table-sha256.txt`、`write-output.txt` 里是含用户名的绝对路径，和 `test-runs.md` 的 `<主目录>/...` 写法不一。
  3. `references/ledger.md` 第 102 行、`ledger.py` 的 `standardize` 子命令仍说「标准化写进标注之后记一条」，写入脚本已删。
  4. `path2_web/annotation/heads.py` 第 85 行「和……旧反馈标准化同一种拆法」说的是已结束的过程。
  5. 证据脚本用了别的模块不对外的函数（`revision._digest_changes`、`_link`、`_find_mapping`、`_registry`、`store._value_problems`）。

## 处理

- 待确认的那条：新加 `runs.md`，逐份写明命令和代码（fed6bec7，脚本与相关模块的 blob id、app 版本指纹，`scripts/` 的 sha256），
  并写明 `gen_table.py` 只能在 fed6bec7 上重跑。
- 1：`test-runs.md` 去掉记录路径，只留数字。
- 2：`table-sha256.txt` 改成相对主目录的路径并写明是用户说同意时的那份；`write-output.txt` 是脚本原样输出，不改。
- 3：不改，理由：票 22 完成记录把账本的 `standardize` 子命令与 `references/ledger.md` 新加的段列为「长期留着、不删」，
  会话侧读这一批（变化归一项、升级接到新组）还靠它们认账本那一行；说法照的是「写进之后记一条」，仍成立。
- 4：不改，理由：那句说的是拆行的规则（旧 note 只在已有换行处拆），对换过去的这一批仍是事实，读法不变。
- 5：不改，理由：一次性证据脚本，只为当场核对；改用公开接口要为它们加接口，属于本票之外的改动。
