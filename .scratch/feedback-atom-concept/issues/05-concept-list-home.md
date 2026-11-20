# 概念清单放哪、谁来写

Type: grilling (HITL)
Class: direction —— 要改用户已学会的两条规矩（特征定义「意思定下不改」、特征定义只由用户自己在页面上写）；会话代写若越出用户原话，错在用户自己的话里，平时看不出
Status: open
Blocked by: 04

## Question

### Purpose

概念的读法和痕迹清单是会话每轮照着认用户反馈的那份定义；这张票定它存在哪、谁有权写进去，从而定会话去哪读、这份定义怎么随用户的理解一点点改。

### 选项（概念研究 `final_report.md` 第 13 节 Q2，研究推荐第一个）

| 选项 | 内容 |
|---|---|
| 特征词表；用户能改，会话也能用用户原话起草、逐次同意后代写 | 放开「特征定义只由用户写」，换成「只用用户说出内容的话、看过改前改后全文、逐次同意后由脚本写」，照 pattern 定义的先例（`.claude/skills/annotation-round/references/between-rounds.md` 第 4 步） |
| 特征词表；只有用户自己写 | 规矩不变，每加一种痕迹都要用户在页面上动手 |
| `path2/GLOSSARY.md` | 零代码，但标注时看不见、用户在工具里改不了 |

### 同一个决定还管着这几处（批准本票即一并定，不留第二处开着）

- 旧图 spec `.scratch/annotation-path2/spec.md` 第 11 节 U9「特征定义的锁何时放开」及它引的 6.14 G3。
- `path2/GLOSSARY.md:141`「意思一旦定下就不改」——改成什么字由票「起名：原子、概念、痕迹、读法、切法陈述，以及 issue 改义」写，本票只定规矩。
- `.scratch/annotation-path2/manual.md:40`、`:287`（定义的意思不能改）。
- `.claude/skills/annotation-round/SKILL.md:23`（特征定义一律请用户自己在页面上做；这条在 skill 的「别加回来」名单里）。
- 要动的代码随选项变：概念研究 `final_report.md` 第 9 节「要动的代码」7 条，选「`path2/GLOSSARY.md`」时第 1、6 条不做、第 2、3 条改成读词表。
