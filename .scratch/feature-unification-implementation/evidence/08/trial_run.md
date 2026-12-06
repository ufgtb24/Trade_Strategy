# 票 08 试读怎么做的（FU-V1、FU-V7）

本文件中所有项目内路径均相对 repo root。

- **输入**：真标注目录的拷贝，输入身份 sha256 `5cf7a7452e53f89cd401527d52bee45abac5fafbb08cb67517c08b95b65ad204`（325 个批次文件，同票 04～07）。`trial_setup.py` 在拷贝上补建 9 条只有名字的特征（页面以后第一次保存要做的事），渲染摘要「按特征分组」一节（只凭 state，状态「没比」），sha256 `dec96740e8c7f49bfd7d124f2e47968d4bf3c870a9886ff8212fc9b576c4eda4`，含原话、留在会话暂存区。重数见 `trial_counts.txt`：主动引用 36（feedback 34、sample 2），自动匹配 feedback 8（派发 7、底部平稳 1）、pattern 定义 2、特征定义 9，和 spec 量的一致。
- **规则**：试读读的是本票分支提交 `204d48b` 的 skill（`.claude/skills/annotation-round/`）。
- **试读者**：一个新开的 general-purpose 子代理（不是 fork，没见过本票的对话和 spec 第 13 节的答案）。prompt 只给它 skill 的路径和摘要那一节，要求逐处写读成什么（默认 / 缺 / 过头 / 不是在说这一处；pattern 定义另可选「失败原因」），再照 SKILL.md 第 7 步写出报告「引用读成了什么」一节全文；不许读 `.scratch/`、研究目录、`annotations/`、`outputs/`，不看 git 历史，不跑脚本。prompt 没说哪几处特别、也没给否定 / 程度 / 假设各几处。
- **判分**：`trial_score.py` 拿子代理的逐处表对 spec 第 13 节（点名的 7 处与 JZ f-pc-108；pattern 定义两处读成用到它；其余照默认），再拿它写的报告「引用读成了什么」第一小节列了哪几处、各写成哪一种对同一份答案（不多不少），结果在 `trial_result.md`：逐处表 46 处、报告第一小节 8 处全部对上。试读只跑了一次，规则没有为它改过再重跑；审查之后改的几处措辞（次数按条数扣、两种新题的推荐与选项）不动读法本身，没有重跑。
- **报告那一节过了走完时的编号核对**：子代理写的「引用读成了什么」一节（4 个小节，42 行）里的 `mention:` 编号，交给 `path2_web/annotation/round_checks.py` 的 `report_mention_problems`（走完时核报告草稿的同一个函数）在同一份拷贝上核，0 处对不上。
- **可能的泄题**：JZ f-pc-108 那一行的原话在 skill 里原本就有（`references/reading-feedback.md` 开头的例子，示范的是「每一句都有去处」，不示范读法），本票没加；本票新写的规则里的例子都用 spec 第 13 节标「设想」的句子或另编的句子，不用要判分的那几句。
