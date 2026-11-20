# 起名：原子、概念、痕迹、读法、切法陈述，以及 issue 改义

Type: grilling (HITL)
Class: direction —— 这些是用户要学、以后天天在讨论里用的词；起错名或两个新词撞上，用户和会话会各自读成不同的东西
Status: open
Blocked by: 03, 04, 05

## Question

### Purpose

用户和会话讨论反馈时，这次新增和改了意思的东西各有一个不混的名字；这张票给它们定名并改写受影响的词条。

### 范围（只给前面几张票决定要做的东西起名；决定不做的就不起）

出自原子反馈 `final_report.md` 第 12 节、概念研究 `final_report.md` 第 13 节「要不要进词表」：

- 可复用的短语（研究里叫「原子」）。
- 「概念」：是作为特征词条 `path2/GLOSSARY.md:133` 里的一句，还是另立词头。
- 「痕迹」（若采用「第 n 种」引用，宜收为词头）、「读法」（照 `GLOSSARY-MAP.md` 命名规则另起名）。
- 「切法陈述」（这一段按我看）与「切法」，宜进 `path2_web/GLOSSARY.md`。
- issue 词条（`path2_web/GLOSSARY.md:88`）从「整段 note + nodes」改成「原子 + node」，组头计数「还在买几处」的读法跟着改。
- 词条改写：`path2/GLOSSARY.md:141` 按票「概念清单放哪、谁来写」定下的规矩改写；`:33` 派发瘦身成意思 + 指向特征定义。
- 「吸筹」不在本票（第二个概念，地图 Out of scope）。

### 做法

- 本票走 `/grill-with-docs`（它内含 grilling 与 domain-modeling）。
- 开场整读两份 `GLOSSARY.md`，起名前先读 `GLOSSARY-MAP.md`「命名规则」；原子与概念一起起名，免得撞。
- 新词只在 `/grill-with-docs` 里、经用户同意后写进词表。
- 面板上的固定文字（「和 app 不同」小标签、行首写法、提示里整行与原子的区分）是界面文字：会话按命名规则给默认、标待验证、列给用户过目，不逐个问。
