# 票 01 独立审查：编码规范轴

审查对象：`impl/01-isolation` 相对分叉点 `326ab55839ec300aa89cb50328ca76d66b3bdc2a` 的改动（提交 ece284c0、a5f28668、4419aecf）。
由 code-review skill 派出的子代理给出，原文如下。

---

本次改动在编码规范上没有铁定的违规。最站得住的规范问题是几个新函数缺说明，另外有几处注释写的已不是现在的情形，但套用的那条规则原本管的是文档，用到注释上算引申。下文文件都在 `path2_web_ui/e2e/`。

**(a) 成文规范**
- **函数说明**（CLAUDE.md「编码规范」：类/函数说明用途、参数；条文点名 `__init__.py`，我按也管 TS 理解）：
  - `ports.ts` 的 `newRunId` 没有说明。
  - `smallScan.ts` 的 `runSmallScan` 新加的参数 `b` 没写。
  - `useBackend` 的 `route` 参数没写。
  - `globalTeardown.ts` 的说明块挂在辅助函数 `gone` 上，不在导出的收尾函数上。
- **注释写的不是现状**（「文档只反映当前代码状态，不写开发历史」；这条在「上下文入口」节，用到注释是引申，可按判断题看）：
  - 11 处新注释写「本文件原来就没写」。
  - kline-ctrl-wheel、subchart-band-zoom、subchart-scroll-drag、subchart-tooltip-crosshair 这四个文件开头是本次新写的，先说前提是「后端 + fixture」，隔两行又说页面请求碰不到任何后端，前后矛盾。
  - `shift-pair-feedback:118`「共用同一后端」、`subchart-blankclick-yaxis:13`「共享后端」已不属实。
- 其余没发现违规：注释是中文；夹具脚本从命令行取参数，属于「由测试调起」的豁免；新增行没用到词表里避用的词，也没有引用 `docs/research`。

**(b) 判断题**
- **可能是 Speculative Generality（为用不到的需求加的参数）**：`useBackend` 的 `route` 选项，11 个调用处都传同一个值 `itemsCollapsed: true`，还配着同一句注释。可以把默认值反过来，或者干脆去掉这个选项。
- **可能是 Duplicated Code（重复代码）**：
  - `backend.pid`、`annotationBackend.py` 这两个字面量在 `annotateHelpers.ts` 和 `globalTeardown.ts` 里各写一遍。
  - 临时后端扫描输出放在哪，Python 后端和 miss-detection 的 spec 各自算一遍。
- **可能是 Mysterious Name（名字和内容对不上）**：`ports.ts` 里已经装着运行编号和临时目录；`annotateHelpers.ts` 实际成了所有 spec 起后端用的工具。
