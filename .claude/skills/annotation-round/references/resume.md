# 开头判断与续跑

每次被调起、上下文被压缩、或记不清做到哪时读。

## 开头判断

```bash
uv run python .claude/skills/annotation-round/scripts/round_state.py --pattern <P>
```

照它的结论办。他没点名 pattern 时不加 `--pattern`；结论要你问他是哪个 pattern 的，用业务话问。

## 记下走到哪

页头「下一步」一格和开头判断都照这里记的认：磁盘上没记，页头就停在上一步。

```bash
S=.claude/skills/annotation-round/scripts/round_step.py
uv run python $S opened <P>      # 开轮：开头判断给出新开之后
uv run python $S asked <R>       # 出题完：题都摆上页面，接着写开轮那条消息
uv run python $S answered <R>    # 答题完：他说「答完了」或「先改吧」
uv run python $S revised <R>     # 改版完：app 改完、账记完、说明贴完，接下来跑交还前的检查
uv run python $S cancel <P>      # 记了开轮、定格之前他改主意不开了
```

往回记它拒：照开头判断的结论走，不改记录文件。

## 续跑

- **先重读**本 skill 和当前这一步的说明，再接着做。
- **断在出题中**：还没摆的，摆之前的事实核对没做完、或核过之后题又改过，补核到通过再摆：断在派核对途中时，核对结果可能没写完，或对不上现在的题。
- **停在答题**：开轮那条消息没发出的补发。
- **断在改版中**：对照这一轮答了的题和他自己标的改动，逐条看 app 现在的声明（`dag_spec.py`、`params.yaml`、`mapping.yaml`）改完没有，没改的补上再往下。`git diff path2_apps/<app>` 只作参考：这一轮新建的 app 还没进 git，diff 是空的；app 的版本指纹只看包里的 `.py` 和默认参数文件，指纹没变不等于 `mapping.yaml` 没动。
- **中断期间他又改的标注不进这一轮**，留给下一轮；他问起时告诉他「这一轮先收尾，你后来改的下一轮处理」。他说「新一轮」而这一轮还没交还，先把这一轮收尾再新开。
- 摘要、`look.py` 随时能重跑，但读的不是同一版：摘要固定按定格时的标注和改之前的买点出，`look.py` 跑的是现在的 app，改过之后给的是新版；两边的数别混着当同一版用。
