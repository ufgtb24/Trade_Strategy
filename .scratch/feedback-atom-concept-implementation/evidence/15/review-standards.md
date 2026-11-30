# 票 15 代码审查：规范轴（Standards）

固定点：b7b625d（本票分支与调度分支 annotation-path2 的分叉点）；审的是 32efe2c～e776539 四个提交。规范来源：项目 `CLAUDE.md`（编码规范、术语、研究目录、前端边界）、`GLOSSARY-MAP.md`「命名规则」与 `path2_web/GLOSSARY.md`、`~/.claude/rules/ui-text-style.md`、`~/.claude/rules/color-vision.md`、拆分总览「各票共用的执行边界」，外加代码坏味道基线。审查子代理的报告原文如下，后面附处理。

---

## 标准维度审查：票 15（原话里嵌原子的编辑器）

只找到一处硬违规，其余都是判断题。没发现能直接认定的 bug。

### 一、违反成文规范（硬违规）

**1. `LinesEditor.vue` 模块说明写了还没做的设计。**
- 改动处是这句：「反馈面板用它；正样本 note、盲看作答也装它（spec 第 1 节「一个组件三处用」）」。
- 实际情况：仓库里引用 `LinesEditor` 的只有 `FeedbackPanel.vue` 一处。正样本 note 接新编辑器要等票 18 才做。
- 违反的是 CLAUDE.md「文档只反映当前代码状态……不写未实现的设计」。
- 改法：删掉后半句，或改成只写当前事实。

### 二、和规范有关、但属于判断题的

**2. 新的界面固定文字 `to atom` 不在 D5 清单里。**
- D5 只列了悬停里的 `atom`，没有 `to atom`。照执行边界第 4、7 条，它和 Alt+M 都要写进完成记录给用户过目（票里还没写完成记录，没法核实）。
- 另一个问题是词表：`path2_web/GLOSSARY.md:109` 的词头是「原子 / atom」，规范词是中文，还注明 atom 只作别名。而 `GLOSSARY-MAP.md`「命名规则」第 1 条要求英文作规范名，第 6 条要求词表跟界面走。现在界面上用的是 `atom` / `to atom`，和词头顺序对不上。建议问用户一句要不要调整词表。

**3. 原子的颜色直接写死在样式里。**
- 原子底色写死为 `#d6d6d6`，边框写死为 `#555`，没有用 `App.vue` 里的颜色变量（如 `--ink`、`--chip-bg`）。
- 配色本身合规：灰底和白底深浅拉得开，深色边框也压得住，不靠色相区分，色盲规则没问题。

**4. `editHistory.ts` 注释里的「（照试验页）」指不到地方。**
- 它没写路径，试验页又是 `.scratch` 下的临时原型，读代码的人找不到它指的是什么。
- 这不算违反研究目录那条规则，但精神相近。

### 三、代码坏味道（都是判断题）

- **重复代码**
  - `segmentsOf()`（在 LinesEditor 里）和 `bodyOf()`（在 `atomText.ts` 里）都是「按原子区间切字」，写法几乎一样。前者可以直接用 `bodyOf` 的结果映射出来。
  - `dropAtom`、`onCompEnd`（以及 `onInput` 的一部分）都重复同一串五步：写 `el.value`、`setSelectionRange`、`expectChange({kind:'edit'…})`、`ops.setText`、`prevSel = …`。可以抽成一个函数。
- **数据泥团**
  - `prevSel` 和 `sel` 的类型都现写成 `{ line; s; e }`，和 `editHistory.ts` 里已经导出的 `Caret` 完全一样，直接用 `Caret` 就行。
  - 「text + atoms」这一对在 `withText`、`setText`、`ops.setText`、`fromBody`、`splitByNewlines`、`removeRanges` 之间到处成对传递，像是缺一个类型。
- **名字看不出意思**：`doomed`、`Struct` 及其字段 `t`、`nv`、`ed`、`hls`。`removeRanges` 里的变量名 `as` 是 TS 的上下文关键字，读起来容易误会。
- **为没有的需求留扩展**：`historyKey?: number | string` 实际只传了数字（`fb.opens`）。
- **缺函数说明**：`applyStruct`、`onSelChange`、`onCompStart` 没有 docstring，违反 CLAUDE.md「编码规范」要求函数说明用途和算法。其中 `applyStruct` 逻辑不浅，最该补。

### 四、测试卫生

- e2e 用的是临时后端，没碰真标注，合规。
- 模拟组字那段用了 `waitForTimeout(30/60)` 硬等，容易时好时坏（判断题）。

### 五、核对过、没问题的

- 改动文件里没有引用 `docs/research`。`.scratch/annotation-path2/spec.md` 里能搜到的几处都是原来就有的行。
- 前端没有为任何具体 pattern 写分支。
- 注释都是中文，悬停里的说明是英文固定文字，符合界面文字规则。

---

## 处理（修正提交 65ac7b5d）

- 一·1 改了：模块说明改成「现在装它的是反馈面板；它不认反馈面板（spec 第 1 节「一个组件三处用」）」。
- 二·2 不改代码：`to atom`、Alt+M 列进完成记录给用户过目；词表词头顺序（「原子 / atom」规范词是中文）在完成记录里提一句「要不要进词表」，不自行改词表。
- 二·3 不改：两种灰只在原子灰底一处用，取的是用户在 ED-1 试打时认过的试验页那两种灰（`#d6d6d6` 底、`#555` 框与竖条）；另起全局变量没有第二个用处。
- 二·4 改了：去掉「（照试验页）」。
- 三 重复代码：`segmentsOf` 改成由 `bodyOf` 映射；程序改一行的五步抽成 `commitLine`（组字结束删残字、整删的退路、改动里碰坏原子都走它）。
- 三 数据泥团：`prevSel`、`sel` 改用 `Caret`。「字 + 原子」成对传递不另立类型：存储形状是 body，草稿行 `DraftLine` 本身就是这对字段的容器，纯函数各取所需，再包一层只多一次装拆。
- 三 名字：`doomed` → `compCuts`，`Struct` → `RowChange`（字段 `t` → `kind`），`applyStruct` → `followRows`，`removeRanges` 里的 `as` → `kept`；`nv`、`ed`、`hls` 是局部短名，各处都有类型与说明，不改。
- 三 `historyKey` 改成只收数字。
- 三 补了 `followRows`、`onSelChange`、`onCompStart` 的说明。
- 四 组字那段的断言改成 `expect.poll` 等到为止；CDP 事件之间的短等照留（同试验页自动核对的做法）。
