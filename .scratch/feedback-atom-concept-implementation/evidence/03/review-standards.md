# 独立审查：Standards 轴（mattpocock-skills:code-review，固定点 072388f，审查时 HEAD 175fd18）

**硬违规：没有。** 核过、合规的：
- argparse：属 cc 自己调起的脚本，CLAUDE.md 允许。
- 行情只经 load_bars 读，当天晚于 TRAIN_END 时拒绝。
- 改动里 grep `docs/research` 和底子脚本出处，结果都为空；png 只有 74KB。
- 读过那张 GOVX 图：中文没变成方块；空心中蓝和实心橘冷暖相反；黑虚线压在 K 线上分得开；固定文字是等宽标识符，标签是正常字体加灰底；文字全黑。
- 词表用词没有落进 `_Avoid_`；description 不用改。

**成文规范，软违规**
- SKILL.md 新一节写「段的终点晚于当天它不画」，但代码是 `_place` 抛 ValueError，整张图都不出，main 返回 2。这句会被读成「只跳过那一段」，不符合项目 CLAUDE.md「文档只反映当前代码状态」，建议改成「报错、整张图不画」。
- `draw` 的 docstring 说自己是「纯函数」，但 `plt.subplots` 会把图登记进 pyplot 的全局状态，测试也因此要自动关图，名不副实。
- cutoff_chart.py 的 `main` 和测试里几个辅助函数没有 docstring（CLAUDE.md 编码规范 Docstrings）。look.py 也这样，属于轻微问题。

**基线坏味道（都是判断题）**
- Mysterious Name：「尺子」在 SKILL.md 和两份 GLOSSARY 里都没定义。不过票 03 第 29 行原样规定了这句措辞，票 04 也会在 skill 里补「尺子」的规矩。另外，测试里的模块别名 `cc` 和项目简称「cc = claude code」撞了。
- Primitive Obsession / Repeated Switches：`Span.status` 用三个字符串值，`draw` 和 `render` 各判断一遍。量小，按反过度设计可以留着。
- Speculative Generality：`render(cfg=None)` 没有调用方传 cfg；`Chart.spans` 的默认值从来不会用上。

路径引导代码和测试的 importlib 载入是这个目录的既有惯例，不算新增重复。
