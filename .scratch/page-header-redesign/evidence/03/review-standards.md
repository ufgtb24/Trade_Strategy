# 票 03 独立审查 · Standards（code-review 子代理，2026-12-16）

审查范围：`git diff 19a0bf66...ef11d98c`（impl/03-block-tabs-and-two-bars）。下面是子代理报告原文。

共有两处确定违反文档规范，主要在悬停文字和注释上。另有几处属于判断项，不算硬性违规。下文路径都在 `path2_web_ui/` 下。

## 一、违反文档规范

1. **悬停中文版违反翻译规则**（`.claude/rules/ui-tip-bilingual.md` 翻译规则 1、2）：`src/components/TopBar.vue:131` 的 `ANNOTATION_TAB_TIP`，中文版写成 `'标注：你的框和样本…'`。
   - 规则 2 要求「标签: 解释」开头的说明，冒号前照界面写，两版都应是 `annotation：`。
   - 规则 1 要求 `sample` 的中文版也写 `sample`。同文件的 `PATTERN_TIP` 已写作「新的 sample」。
   - 覆盖率测试查不出这类问题。
2. **注释写了开发历史或未来安排**（`CLAUDE.md`「不写开发历史、不写未实现的设计」）。这条规则原本针对文档，用在代码注释上算轻度。都在本次新加的行里：
   - `TopBar.vue:3`：「沿用原来 mode 第四档的 testid」
   - `ChartHeader.vue:79`：「(同在页头时)」
   - `tests/components/TopBar.activePattern.spec.ts:1`：「(从深色副图控件条挪来)」
   - `tests/components/TopBar.spec.ts:3`：「暂放在图头」

## 二、与规范相关的判断项

- **新旧叫法混用**：`src/stores/appLink.ts:2` 写「两种看法」，同一段第 8 行仍写「两档」。`view.ts:659` 的 `noteScanEntry` 说明里，「前三档」「scan 档」和「看法」三种叫法并存。
- **没改动的行被改动弄成了过时说法**：`appLink.ts:12`「从顶栏切到的 app」，现在 mode 已在图头。`ChartArea.vue:17`、`:106` 的「顶栏」「scan 档」也一样。
- **注释与样式不符**：`TopBar.vue:197` 和 `ChartHeader.vue:153` 注释写「一行的高度定死」，实际只设了 `min-height`，页头还开着 `flex-wrap: wrap`，窗口窄时会变高。
- **brush 悬停不准**：`ChartHeader.vue:101` 写「off only when…」，只列了再点、Shift+, 、换股票三种。代码在 Esc、换 active pattern、关时段卡片、切到 annotate 时也会熄灭。
- **ParamsChip 的配色是老问题，这次只修了一半**：挪到白底页头后，`ParamsChip.vue:102` 仍是灰字 `#475569`、红点，碰到 ui-text-style「文字一律用黑色」。这次只把 `.warn` 和 `.anchor-missing` 改成了黑字。同文件头部注释还留着研究编号 D3、P3（`CLAUDE.md`：实施产出不写研究内部编号）。
- **字段名 `active` 是形容词**：与 ui-text-style「字段名用名词」不符，但这是规格 D8 定的名字，交用户过目即可。

## 三、代码异味（都是判断项）

- **重复代码**：`.grp`、`.key`、`.status`、`.entry`、`.entry.on`、`.spacer` 这几段样式在 `TopBar.vue` 和 `ChartHeader.vue` 里逐字重复。`Heads` 包装组件在 `TopBar.mode.spec.ts:34` 和 `TopBar.spec.ts:28` 里也重复了一份。
- **名字不符内容**：`TopBar.mode.spec.ts` 和 `TopBar.spec.ts` 现在主要测的是「图头 · mode」和「图头 · ref」，文件名没跟着改。
- **方法放错地方**：`appLink.enterAnnotationBlock` 基本只读写 view store 的状态，自己只用到 `available`。写法和原有的 `setMode` 一样，也可以算顺势而为。

## 不算违规的几处

- 词表里 scan 那条已过时，这归票 10 处理，实施者不改词表。
- 块页签沿用 `mode-scan` 这个 testid 是 D6 定的。
- 页头、图头、块这些新名字不进词表是 D8 定的。
- `mainGridTop` 按看法分支，不按事件类型分支，没碰「前端类型无关」的红线。
- 改动文件里 grep `docs/research` 结果为空；grep 退出码是 123，只是因为删掉的测试文件找不到。
