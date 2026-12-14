# 票 02 清点：由 scripts/analyze.py 从 raw/ 算出（不手改）

时刻一律相对各遍 playwright 主进程起点（秒）。各遍原始数据：`raw/<遍名>/`（timing.jsonl 每例与 hook/fixture 时间，samples.jsonl 每秒采样，report.json Playwright 原样报告，state.txt 跑前跑后状态与总墙钟，run.log 日志）。

## 1. 各遍总览

| 遍 | worker 数 | 总墙钟 s（state.txt） | Playwright 自报 s | 主进程起点→第一例开始 s | 最后一例结束→退出 s | 通过 | 失败 | 重试后过 | 条件跳过 | 没跑到 | 合计 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S | 1 | 766.1 | 765.6 | 1.68 | 0.53 | 175 | 3 | 0 | 1 | 4 | 183 |
| M1 | 14 | 211.4 | 211.0 | 1.78 | 0.42 | 174 | 4 | 0 | 1 | 4 | 183 |
| M2 | 14 | 206.1 | 205.6 | 1.81 | 0.44 | 175 | 3 | 0 | 1 | 4 | 183 |
| W7 | 7 | 212.2 | 211.7 | 1.73 | 0.51 | 175 | 3 | 0 | 1 | 4 | 183 |

## 2. 没过的与没跑到的（逐遍）

| 用例 | 标题（截断） | S | M1 | M2 | W7 |
|---|---|---|---|---|---|
| `annotate-rally-random.spec.ts:202` | 找图 · 左栏 rally / random 与顶栏 random › 看过什么一律不记、random 页不落盘:连点几 | failed | failed | failed | failed |
| `annotate-rally-random.spec.ts:265` | 找图 · 左栏 rally / random 与顶栏 random › 切到前三档再回 scan 档:扫描列表的滚动位置 | failed | failed | failed | failed |
| `feedback.spec.ts:487` | 反馈(new_step + 手写 mapping,CRNC) › 反馈带三种颜色、会话标签、侧栏排序;annotate  | passed | failed | passed | passed |
| `miss-detection-walkthrough.spec.ts:164` | 入口 A · 主图 brush 框选时段 → FailedAttemptsCard 出 gate 失败 attempt( | failed | failed | failed | failed |
| `miss-detection-walkthrough.spec.ts:205` | 入口 B · 拓扑面板点 burst→tb edge → PairListCard 出 miss_reasons 分布( | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） |
| `miss-detection-walkthrough.spec.ts:225` | 入口 D · shift+click burst+tb marker → PairDetailCard 出 4 subc | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） |
| `miss-detection-walkthrough.spec.ts:245` | 入口 D · 反向 shift+click(tb → burst)→ auto swap 提示 + 撤回按钮(LIXT) | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） |
| `miss-detection-walkthrough.spec.ts:274` | 入口 E · scan-top-miss workflow → markdown 榜含 DGNX | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） | 没跑到（前例或文件的准备步骤失败） |
| `sidebar-chart-focus.spec.ts:92` | 点 ▼ 选中叠着几次的那一天:这天几行黑粗边、蓝条只挂 ↓ 第一个;↓ 进到其中一次只剩那一行 | 条件跳过 | 条件跳过 | 条件跳过 | 条件跳过 |

各遍首条错误（第一行，截断）：

- `annotate-rally-random.spec.ts:202` S：Error: spawnSync /bin/sh ENOBUFS
- `annotate-rally-random.spec.ts:202` M1：Error: spawnSync /bin/sh ENOBUFS
- `annotate-rally-random.spec.ts:202` M2：Error: spawnSync /bin/sh ENOBUFS
- `annotate-rally-random.spec.ts:202` W7：Error: spawnSync /bin/sh ENOBUFS
- `annotate-rally-random.spec.ts:265` S：Error: expect(received).toBe(expected) // Object.is equality
- `annotate-rally-random.spec.ts:265` M1：Error: expect(received).toBe(expected) // Object.is equality
- `annotate-rally-random.spec.ts:265` M2：Error: expect(received).toBe(expected) // Object.is equality
- `annotate-rally-random.spec.ts:265` W7：Error: expect(received).toBe(expected) // Object.is equality
- `feedback.spec.ts:487` M1：Error: expect(locator).toBeVisible() failed
- `miss-detection-walkthrough.spec.ts:164` S：Error: Command failed: uv run python path2_web_ui/e2e/fixtures/build_miss_detection_fixture.py /tmp/path2-e2e-20261211T121406-1299650/backend-K7DXKk/outputs
- `miss-detection-walkthrough.spec.ts:164` M1：Error: Command failed: uv run python path2_web_ui/e2e/fixtures/build_miss_detection_fixture.py /tmp/path2-e2e-20261211T122652-1318749/backend-2HXIhY/outputs
- `miss-detection-walkthrough.spec.ts:164` M2：Error: Command failed: uv run python path2_web_ui/e2e/fixtures/build_miss_detection_fixture.py /tmp/path2-e2e-20261211T123025-1337417/backend-lMjNwM/outputs
- `miss-detection-walkthrough.spec.ts:164` W7：Error: Command failed: uv run python path2_web_ui/e2e/fixtures/build_miss_detection_fixture.py /tmp/path2-e2e-20261211T123352-1355832/backend-C01ata/outputs

## 3. 单进程（S）一遍的时间分解

| 项 | 秒 | 占总墙钟 |
|---|---|---|
| 总墙钟 | 766.1 | 100% |
| 主进程起点→第一例（含起前端开发服务、起 worker） | 1.7 | 0.2% |
| 各例墙钟之和 | 760.2 | 99.2% |
| 　其中 beforeAll（起临时后端与各文件的准备） | 121.6 | 15.9% |
| 　其中 afterAll（关临时后端） | 0.3 | 0.0% |
| 　其中 beforeEach | 1.0 | 0.1% |
| 　其中起浏览器（直接挂在 Before Hooks 下的几次） | 0.35 | 0.0% |
| 　其中 Worker Cleanup（关浏览器） | 1.4 | 0.2% |
| 　其余（用例本身，含页面 fixture） | 635.5 | 82.9% |
| 例与例之间的空隙（换文件、重起 worker 等） | 3.7 | 0.5% |
| 最后一例结束→退出（收尾、关开发服务） | 0.5 | 0.1% |

beforeAll 共 52 次。起浏览器 7 次，合计 0.64 s（各次 89, 116, 91, 85, 82, 94, 84 ms；其中 3 次嵌在 beforeAll / beforeEach 里）；关浏览器 3 次（各次 120, 1050, 242 ms，在 Worker Cleanup 里）。浏览器是 worker 级的，出错后重起 worker、或文件换了 worker 级选项时才重起。

### 3.1 最长的 15 例（S，墙钟含分到的 beforeAll）

| 用例 | 标题（截断） | 墙钟 s | 其中 beforeAll s | 结果 |
|---|---|---|---|---|
| `feedback.spec.ts:1535` | 反馈(new_step + 手写 mapping,CRNC) › issue 复用:跨股票挑一条共享 | 33.0 | 0 | passed |
| `columns.spec.ts:132` | 左右栏的收起与拖宽 › 左栏抽屉:拖窄从靠图一侧遮列、代码列最后遮,拖到最窄停住不收起,没有横向滚动 | 15.8 | 0.9 | passed |
| `annotate-rally-random.spec.ts:238` | 找图 · 左栏 rally / random 与顶栏 random › 切到 scan 档再切回来: | 15.3 | 14.2 | passed |
| `feedback.spec.ts:641` | 反馈(new_step + 手写 mapping,CRNC) › 点 ▼ / 格 / 族 / 记号只 | 15.2 | 0 | passed |
| `annotate-rally-random.spec.ts:126` | 找图 · 左栏 rally / random 与顶栏 random › rally:打开页面就在左栏 | 14.9 | 14.2 | passed |
| `annotate-compare.spec.ts:301` | compare / app 叠画(bo_only + 手写 mapping) › compare 下 | 14.4 | 0 | passed |
| `sample-note.spec.ts:494` | 正样本的 note 接新编辑器(new_step + 手写 mapping,CRNC) › 补认各说 | 14.4 | 0 | passed |
| `feedback.spec.ts:1305` | 反馈(new_step + 手写 mapping,CRNC) › 长 note 与 node:只点  | 12.7 | 0 | passed |
| `feedback-atoms.spec.ts:182` | 原话里嵌原子(new_step + 手写 mapping,CRNC) › 标原子:选中自己打的两个字 | 10.6 | 3.1 | passed |
| `feedback-stretch.spec.ts:201` | 现象时段与 dates › +stretch 拖一段存下;点一根 = 一天;到当天存成起点加 to_ | 10.2 | 3.3 | passed |
| `feedback.spec.ts:1028` | 反馈(new_step + 手写 mapping,CRNC) › feedback 工具:点亮与熄灭 | 10.2 | 0 | passed |
| `feedback-lines.spec.ts:201` | 反馈一行一行写、行首挂 node(new_step + 手写 mapping,CRNC) › 起一行 | 10.0 | 3.6 | passed |
| `feedback-atoms.spec.ts:243` | 原话里嵌原子(new_step + 手写 mapping,CRNC) › 只能整个删:Backspa | 9.9 | 0 | passed |
| `feedback-exit-one-place.spec.ts:288` | 逐处退出(new_step + 手写 mapping,CRNC) › 自动匹配上的字:to text | 9.7 | 0 | passed |
| `sample-note.spec.ts:256` | 正样本的 note 接新编辑器(new_step + 手写 mapping,CRNC) › 反馈里拨 | 9.6 | 1.5 | passed |

用例墙钟分布（S，183 次执行）：中位数 3.3 s，最长 5% 占用例总墙钟的 19.2%。

## 4. 每个文件（按 S 的墙钟排序）

| 文件 | 例数 | serial 模式（按 a16657e9 的 spec） | S 墙钟 s | S beforeAll s | beforeAll 次数 | S 用到的 worker 数（>1 = 出错重起） | M1 墙钟 s | M2 墙钟 s | W7 墙钟 s |
|---|---|---|---|---|---|---|---|---|---|
| `feedback.spec.ts` | 10 |  | 102.4 | 3.0 | 1 | 1 | 139.4 | 137.4 | 121.8 |
| `sample-note.spec.ts` | 8 | 是 | 50.7 | 1.5 | 1 | 1 | 73.9 | 73.8 | 63.4 |
| `feedback-exit-one-place.spec.ts` | 6 | 是 | 36.6 | 3.5 | 1 | 1 | 90.7 | 93.6 | 57.5 |
| `annotate-rally-random.spec.ts` | 5 |  | 34.8 | 28.3 | 4 | 2 | 85.6 | 87.7 | 52.2 |
| `columns.spec.ts` | 7 |  | 31.1 | 1.8 | 2 | 1 | 86.5 | 85.4 | 41.9 |
| `feedback-hints.spec.ts` | 4 |  | 31.0 | 3.0 | 1 | 1 | 74.5 | 77.2 | 49.3 |
| `def-in-lines-editor.spec.ts` | 8 | 是 | 30.3 | 2.9 | 1 | 1 | 48.6 | 49.9 | 37.2 |
| `rename-with-drafts.spec.ts` | 6 | 是 | 25.4 | 3.0 | 1 | 1 | 50.6 | 53.8 | 38.9 |
| `feedback-atoms.spec.ts` | 3 |  | 24.4 | 3.1 | 1 | 1 | 61.1 | 62.0 | 37.2 |
| `feature-name-def.spec.ts` | 6 | 是 | 23.3 | 2.9 | 1 | 1 | 63.6 | 63.1 | 36.9 |
| `feedback-deny-add.spec.ts` | 6 | 是 | 22.7 | 3.4 | 1 | 1 | 55.5 | 56.4 | 35.5 |
| `feedback-stretch.spec.ts` | 4 | 是 | 21.8 | 3.3 | 1 | 1 | 55.7 | 54.7 | 32.3 |
| `feedback-atom-peek.spec.ts` | 4 | 是 | 20.9 | 3.0 | 1 | 1 | 52.2 | 51.4 | 32.1 |
| `band-cuts.spec.ts` | 5 | 是 | 20.7 | 1.5 | 1 | 1 | 52.3 | 55.3 | 32.0 |
| `feedback-atom-to-text.spec.ts` | 4 | 是 | 19.2 | 2.7 | 1 | 1 | 47.3 | 44.9 | 30.4 |
| `feedback-cuts.spec.ts` | 5 | 是 | 18.4 | 1.9 | 1 | 1 | 45.6 | 46.9 | 29.7 |
| `annotate-compare.spec.ts` | 2 |  | 18.2 | 0.9 | 1 | 1 | 46.8 | 46.7 | 26.8 |
| `feedback-lines.spec.ts` | 3 |  | 17.0 | 3.6 | 1 | 1 | 40.1 | 43.4 | 25.0 |
| `feedback-groups.spec.ts` | 4 |  | 17.0 | 3.5 | 1 | 1 | 41.6 | 42.4 | 25.2 |
| `feature-peek.spec.ts` | 3 | 是 | 14.9 | 3.1 | 1 | 1 | 36.9 | 37.5 | 22.1 |
| `feedback-panel-keep.spec.ts` | 3 |  | 14.0 | 0.9 | 1 | 1 | 25.7 | 27.4 | 17.4 |
| `definition-panel.spec.ts` | 4 | 是 | 13.8 | 3.2 | 1 | 1 | 31.2 | 31.3 | 19.8 |
| `disabled-buttons-gray.spec.ts` | 3 |  | 12.3 | 3.7 | 1 | 1 | 30.4 | 29.9 | 15.3 |
| `annotate-boxes.spec.ts` | 4 |  | 11.8 | 1.8 | 2 | 1 | 40.3 | 39.4 | 20.1 |
| `annotate-samples.spec.ts` | 2 |  | 10.2 | 1.8 | 2 | 1 | 32.2 | 32.2 | 15.1 |
| `shift-copy-dates.spec.ts` | 2 |  | 9.5 | 1.0 | 1 | 1 | 27.7 | 29.2 | 14.2 |
| `fold-rows.spec.ts` | 3 |  | 9.2 | 1.9 | 1 | 1 | 23.2 | 23.2 | 12.3 |
| `pattern-definition-mentions.spec.ts` | 7 | 是 | 8.8 | 0.9 | 1 | 1 | 28.7 | 31.7 | 12.9 |
| `sidebar-chart-focus.spec.ts` | 3 |  | 8.7 | 1.9 | 1 | 1 | 25.4 | 27.0 | 13.8 |
| `feedback-verdicts.spec.ts` | 1 |  | 8.4 | 4.0 | 1 | 1 | 20.0 | 20.1 | 12.1 |
| `feedback-featurize.spec.ts` | 5 | 是 | 6.2 | 1.6 | 1 | 1 | 19.4 | 19.8 | 8.9 |
| `feature-merge.spec.ts` | 4 | 是 | 6.1 | 1.6 | 1 | 1 | 18.2 | 18.2 | 8.4 |
| `feature-definition-mentions.spec.ts` | 4 | 是 | 6.1 | 1.5 | 1 | 1 | 20.2 | 21.2 | 8.9 |
| `scan-tier.spec.ts` | 2 |  | 6.1 | 1.3 | 1 | 1 | 21.0 | 22.9 | 10.7 |
| `annotate-feature-definition.spec.ts` | 2 |  | 5.5 | 0.9 | 1 | 1 | 22.3 | 21.4 | 10.6 |
| `hit-event-disambig.spec.ts` | 3 |  | 5.4 | 1.9 | 1 | 1 | 14.7 | 14.4 | 7.6 |
| `feature-page-tidy.spec.ts` | 4 | 是 | 5.2 | 1.5 | 1 | 1 | 15.3 | 15.3 | 7.3 |
| `tip-lang.spec.ts` | 2 | 是 | 5.0 | 0.9 | 1 | 1 | 17.0 | 17.0 | 7.9 |
| `feature-hints.spec.ts` | 3 | 是 | 4.8 | 1.5 | 1 | 1 | 17.5 | 17.1 | 7.2 |
| `feature-rename.spec.ts` | 3 | 是 | 4.3 | 1.5 | 1 | 1 | 10.6 | 11.7 | 5.6 |
| `feedback-feature-groups.spec.ts` | 3 | 是 | 3.7 | 1.5 | 1 | 1 | 11.1 | 11.4 | 5.7 |
| `annotate-grouping.spec.ts` | 1 |  | 3.5 | 0.9 | 1 | 1 | 11.7 | 11.1 | 5.8 |
| `annotate-ref-peaks.spec.ts` | 2 |  | 3.5 | 0.9 | 1 | 1 | 11.2 | 10.8 | 5.4 |
| `annotate-direct-links.spec.ts` | 2 |  | 3.1 | 0.9 | 1 | 1 | 10.8 | 10.2 | 5.6 |
| `annotate-open-by-symbol.spec.ts` | 3 |  | 2.9 | 0.9 | 1 | 1 | 11.3 | 10.9 | 5.3 |
| `miss-detection-walkthrough.spec.ts` | 5 |  | 1.4 | 1.2 | 1 | 2 | 2.0 | 1.9 | 1.7 |

S 各文件墙钟之和 760.4 s；serial 模式文件 22 个，墙钟之和 369.1 s。

## 5. 多进程：用了几个核、worker 忙闲、关键路径

| 遍 | worker 数 | 总墙钟 s | scope CPU 秒 | 平均核数 | 核数 95 分位 | 核数最高 | 本遍以外的负载（平均核） | 本遍以外的负载（最高） | worker 忙碌占比（用例墙钟之和 / worker 数×跑用例的时段） | 最长的文件 | 最后结束的文件 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S | 1 | 766.1 | 1537.0 | 2.0 | 3.5 | 6.0 | 0.36 | 1.7 | 100% | `feedback.spec.ts` 102 s | `feedback-panel-keep.spec.ts` 结束于 766 s（起于 752 s） |
| M1 | 14 | 211.4 | 3006.0 | 14.2 | 26.3 | 28.7 | 1.72 | 5.8 | 60% | `feedback.spec.ts` 139 s | `feedback.spec.ts` 结束于 211 s（起于 72 s） |
| M2 | 14 | 206.1 | 3019.0 | 14.6 | 26.2 | 27.8 | 1.77 | 5.5 | 63% | `feedback.spec.ts` 137 s | `feedback.spec.ts` 结束于 206 s（起于 68 s） |
| W7 | 7 | 212.2 | 2216.0 | 10.4 | 17.5 | 19.8 | 1.0 | 2.6 | 74% | `feedback.spec.ts` 122 s | `feedback.spec.ts` 结束于 212 s（起于 90 s） |

- M1 每 10 秒同时在跑用例的 worker 数：1 14 14 14 14 14 14 14 14 12 14 10 8 4 2 2 1 1 1 1 1
- M2 每 10 秒同时在跑用例的 worker 数：1 14 14 14 14 14 14 14 14 14 14 11 8 4 2 2 1 1 1 1 1
- W7 每 10 秒同时在跑用例的 worker 数：1 7 7 7 7 7 7 7 7 7 7 7 7 6 6 3 2 1 1 1 1

### 5.1 同时跑的越多、每个文件越慢：各文件墙钟之和与理想排布的下限

| 遍 | worker 数 | 各文件墙钟之和 s | 相对 S 的倍数（拥挤放慢） | 最长文件 s | 之和 / worker 数 s | 理想排布下限 s（两者取大） | 实际总墙钟 s | 实际比下限多 s |
|---|---|---|---|---|---|---|---|---|
| S | 1 | 760.4 | 1.00 | 102.4 | 760.4 | 760.4 | 766.1 | 5.6 |
| M1 | 14 | 1767.9 | 2.32 | 139.4 | 126.3 | 139.4 | 211.4 | 72.1 |
| M2 | 14 | 1790.4 | 2.35 | 137.4 | 127.9 | 137.4 | 206.1 | 68.7 |
| W7 | 7 | 1092.7 | 1.44 | 121.8 | 156.1 | 156.1 | 212.2 | 56.1 |

## 6. 内存（PSS，MiB）

| 遍 | 整遍 PSS 峰值 | 峰值时的构成 | 峰值时的 worker 数 | 主进程 + 前端开发服务 峰值 | 单个 worker 子树峰值 | 它的构成 | 挪出 scope 的 Chrome 主进程 PSS 峰值 | scope memory.peak MiB（含页缓存） | 整机可用内存最低 MiB | oom_kill |
|---|---|---|---|---|---|---|---|---|---|---|
| S | 2374 | chrome 1141, worker 511, backend 265, main 232, vite 225, other 0 | 1 | 810 | 1915 | chrome 1139, worker 511, backend 265 | 160 | 2045 | 25769 | 0 |
| M1 | 12105 | chrome 5977, worker 3602, backend 2050, vite 256, main 220, other 0 | 14 | 719 | 1720 | chrome 1115, worker 341, backend 264 | 844 | 11659 | 15640 | 0 |
| M2 | 11871 | chrome 5814, worker 3552, backend 2020, vite 265, main 218, other 0 | 14 | 743 | 1829 | chrome 1190, worker 373, backend 266 | 847 | 11649 | 15732 | 0 |
| W7 | 7375 | chrome 3615, worker 2188, backend 1089, vite 257, main 226, other 0 | 7 | 803 | 1734 | chrome 1120, worker 351, backend 263 | 512 | 7022 | 20319 | 0 |

### 6.1 各文件跑时它那个 worker 子树的 PSS 峰值（S，单 worker，最高的 12 个）

| 文件 | worker 子树峰值 | 构成 | 加上同时刻主进程 + 开发服务 |
|---|---|---|---|
| `feedback.spec.ts` | 1915 | chrome 1139, worker 511, backend 265 | 2379 |
| `feedback-hints.spec.ts` | 1707 | chrome 974, worker 460, backend 273 | 2168 |
| `feedback-exit-one-place.spec.ts` | 1672 | chrome 983, worker 423, backend 266 | 2129 |
| `sample-note.spec.ts` | 1585 | chrome 942, worker 360, backend 283 | 2048 |
| `feedback-atoms.spec.ts` | 1582 | chrome 924, worker 400, backend 259 | 2038 |
| `feedback-atom-peek.spec.ts` | 1530 | chrome 864, worker 432, backend 234 | 1985 |
| `feedback-lines.spec.ts` | 1527 | chrome 861, worker 450, backend 216 | 1988 |
| `feedback-stretch.spec.ts` | 1511 | chrome 822, worker 475, backend 214 | 1973 |
| `feedback-groups.spec.ts` | 1450 | chrome 753, worker 470, backend 227 | 1909 |
| `feedback-verdicts.spec.ts` | 1422 | chrome 674, worker 479, backend 167, fixture 104 | 1885 |
| `feature-name-def.spec.ts` | 1368 | chrome 705, worker 397, backend 265 | 1821 |
| `feedback-deny-add.spec.ts` | 1364 | chrome 690, worker 406, backend 269 | 1821 |

全部 46 个文件：worker 子树峰值中位数 1203 MiB，最高 1915 MiB。

## 7. 启动开销单测（raw/startup.json）

| 项 | 次数 | 平均 s | 最长 s |
|---|---|---|---|
| 起临时后端（uv run python）到答 200 | 3 | 0.44 | 0.47 |
| 起临时后端（.venv/bin/python）到答 200 | 3 | 0.42 | 0.42 |
| 前端开发服务到答 200（依赖预构建缓存在） | 3 | 0.21 | 0.22 |
| 首次打开首页到股票输入框出现（缓存在） | 3 | 0.65 | 0.67 |
| 同一开发服务上再开一个页面（缓存在） | 3 | 0.17 | 0.18 |
| 前端开发服务到答 200（依赖预构建缓存不在） | 1 | 0.21 | 0.21 |
| 首次打开首页到股票输入框出现（缓存不在） | 1 | 0.93 | 0.93 |
| 同一开发服务上再开一个页面（缓存不在） | 1 | 0.2 | 0.2 |

