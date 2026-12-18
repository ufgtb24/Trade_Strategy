# 05 skill 正文审视 A：票务规则（customize-issue-tracker）

审的是 `~/.claude/skills/customize-issue-tracker/` 的 `SKILL.md` 和 `references/` 七份。只读，没改任何 skill 和项目文件。判法照 `~/.claude/skills/CONVENTIONS.md`（12-18 版）和 `03_现有规则审视.md`「判据与记号」一节。

## 白话结论

**做了什么。** 七份文件逐段读完，对照 CONVENTIONS 判每段：删掉后模型照样会做吗、是不是替模型定了做法、禁止句有没有推力、能不能交给工具、有没有重复、读者收不收得到。逐条查了 git 提交说明，看是谁定的。还核了下面这些情况：

- 五个装了副本的项目现在什么状态；
- 看板脚本实际报哪些错；
- parallel-tickets 的快照读看板的哪些字段；
- Claude Code 的提问工具自带哪些说明；
- 会话转录里有没有调用过 triage。

**说明什么。**

1. 这批文件大部分是模型当场看不到的事实，或者是用户定过的方向，比上一轮审的常驻文件「实」得多。能省的不多：
   - 执行者每张票读入口约 1.4–1.8k，加实施票规则六节约 5.3–7.1k，合计约 7–9k，能省约 0.25–0.3k，约 3–4%；
   - 拆票会话读全文一次，能省约 0.8–1.0k，约 5%；
   - `SKILL.md` 与 `boards.md` 只在手动调起或改看板时付，能省约 0.8–1.0k。
2. 真正值得动的是三处**两条规则说法相反、又没写谁优先**的地方：
   - 看板说明里用 `pkill -f` 关决策看板。它和记忆「只按进程号关」、实施票规则、同一文件里实施看板那段都相反，而且会误关别的项目的看板。
   - 拆票呈审的每道人审题都固定带一个「以后再定」选项。它和用户级「选项只列真有人会选的路」相碰，文件里也没定义选了它之后怎么办。（逐张列票那一半，用户级原文已经点名「拆票后的审阅只报一句摘要」，算有指向，不单列。）
   - worktree 缺准备说明时，模板说「提议写进项目说明」，用户级说「用 worktree-prep」。核下来只在 Tiger 一个项目上会碰到。
3. 一批 9 月「草稿迁移」时期留下的句子（9 处），根因已经消失：
   - 五个项目都没有 drafts 目录；
   - 上游 to-tickets 也没有草稿流程；
   - 唯一的迁移记录是 vqsf 在 09-22 做的那次。
4. 几样东西可以交给工具：
   - 两节「测量运行」规则的同步检查；
   - 安装后的核对清单；
   - 看板与快照之间的字段约定。

**不说明什么。**

- `boards.md` 的界面呈现细节（颜色、像素、刷新行为）只粗看，那是用户定的界面，没逐句判。
- `issue-tracker-local.base.md` 是上游原文快照，和插件 1.3.1 的 `issue-tracker-local.md` 逐字相同，不判。
- 上一轮看过的「Keep direction…」「Claim, complete, fail and hand off」两节只补了重复类的漏，没重判否定句。
- 没跑任何会改状态的脚本，转录只搜了一处（triage 有没有用过）。
- 「拆票呈审和用户级相碰」只比对了条文，没查转录里真实发生过几次。
- 下文的行号范围里如果夹着要留的句子，建议栏会引出要动的那句的原文。按行号动手前，先对一下引文。

## 谁定的：口径

| 提交说明的写法 | 归为 | 建议怎么写 |
|---|---|---|
| 写「用户…定」或引了用户原话（`84134ac` 12-11、`4aea321`/`958de7e` 12-14、`2e73f9e`、`355ad6b`「按此措辞写入」） | 用户定 | 只能「建议问用户」 |
| 写「用户批准」「按你的建议/推荐来」（`fe4c059`、`1d51c94`、`17321b2`、`2a18eb2`） | 代理总结，用户点了头（CONVENTIONS 第 10 行） | 按三条件判，可直接建议 |
| 提交说明里写了出过的事（`6d647b1` retro、`2a87a88` 两个会话的反馈、`55ac34f` retro） | 代理总结 | 按三条件判 |
| 只写「（用户 日期）」，或什么都没说（`72bce40` 09-22「实施看板」一次加了约 1500 行、`67ec035`、`30537b1` 之前的无记录、`22f1899`、`d92c609`、`794398f`、`09089e7`、`ef3e56d` 等） | 未查到，按用户定 | 判定照写，动作写「建议问用户」 |

## 读者与频次

| 文件（装进项目后的名字） | 谁读、读哪部分 | 频次 | 大小 |
|---|---|---|---|
| `issue-tracker.md`（← `ours.md`） | 所有票务流程的入口，执行者开工必读 | 每个执行者、每次拆票或解票 | 1.4–1.8k |
| `implementation-tickets.md` | 执行者读六节：Keep、Triage、Claim、Measuring、Completion、Worktree（`ticket-agent.md` L13）。调度读 Prerequisites 与 Worktree，问题代理读 Keep、User questions、Triage，拆票会话读全文 | 执行者每张票读这六节约 5.3–7.1k，加上入口合计约 7–9k，TS 窗口内有 98 个执行者；拆票会话读全文 10–13k | 39.6k 字符 |
| `decision-tickets.md` | wayfinder 解票会话 | 每次解票 | 4.8–6.3k |
| `review-planning.md` | 拆票、加票或加依赖的会话 | 每次拆票 | 2.8–3.7k |
| `spec-synthesis.md` | to-spec 会话 | 每个 effort 一次 | 2.1–2.7k |
| `SKILL.md`、`boards.md` | 用户手动调 `/customize-issue-tracker`、改看板时 | 很少 | 3.9–5.1k、2.5–3.4k |

装副本的五个项目现状（`source_stamp.py check`，只读）：

- TS、ulab：有两份落后。这是 12-17 改了来源造成的，本来就要重装。
- Tiger、ShapeFormer、ShapeFormer-vqsf：全部「未记版本」，还留着旧的看板测试。

所以凡是要改模板的建议，并进一轮重装，边际成本低。ulab 有别人参与，按用户级规则重装前先问用户。

---

## 逐文件表

记号：**符合** / **不符合**（写明哪条）/ **拿不准**。条款编号指 CONVENTIONS 的节，如「二·2」「四·3」。

### SKILL.md（只能手动调用，250 行，调起时付）

| 位置 | 内容摘要 | 来源 | 判定 | 建议 | 把握 |
|---|---|---|---|---|---|
| L1–5 | 描述；`disable-model-invocation: true` | — | 符合 五·5：落后时 parallel-tickets 快照会把名字告诉用户（`snapshot.py` L362–363「建议在这个项目重跑 /customize-issue-tracker」，L79、L109 同理） | 保留。漏洞见「拿不准」第 4 条 | 高 |
| L9–12、L18–43 | 用途、来源与去向表、维护原则 | 多次 | 符合（事实，如「Markdown 链接本身不加载内容」） | 保留 | 高 |
| L14–16 | 语言政策：机制英文，票与界面中文 | `72bce40` | 不符合 二·2：同一句在 `ours.md` L95–96、实施票规则 L10–12、`boards.md` L169–171 又各一份 | 删 `SKILL.md` 这处与 `boards.md` 那处（skill 内部，不用重装）。实施票规则那处见下 | 高 |
| L20–32 | 来源与去向表 | `61fe188` | 符合。但它和 `source_stamp.py` 的 `INSTALLED` 字典是两份，代码注释写着「与 SKILL.md 一致」，只靠人记 | 改工具：测试里核两者一致 | 中 |
| L45–47 | 「个人 skill 在指定位置」；不改插件缓存；不改本 skill 的只能手动调用 | `72bce40` 未查到 | 第一句：判据①空转（skill 知道自己在哪）。「不改插件缓存」有推力（上游 skill 看着像接入点），但没写原因（插件更新时缓存会被覆盖），属四·1。「不改调用方式」推力说不出，属四·2 | 建议问用户：删第一句；第二句补上原因；第三句删 | 中 |
| L51–58 | 要求项目已有 Local Markdown 入口；记下改前内容；不改用户级规则、票的内容和状态 | `72bce40` | 符合：「不改票的内容和状态」有推力，新规则加了字段时会想回填旧票。只有句末「or publish existing drafts」是草稿遗留 | 草稿半句并入「草稿包」 | 高 |
| L60–67 | 核对项目说明里的票务入口；「别指望每台机器都装了用户级规则」 | 多次 | 符合（看不到的事实：ulab 有别人参与） | 保留 | 高 |
| L71–92 | 三方合并命令与注意 | 多次 | 符合：`git merge-file` 参数顺序容易写反，推错代价大（四·1 例外） | 保留 | 高 |
| L94–98 | 姊妹目录要分清、规格只一份、新工作不走草稿、旧草稿要另行授权迁移、局部更新不改别的规则 | `72bce40` 未查到 | 不符合：前三句是实施票规则 L34–49 的复述，安装者两份都读（二·2）；中间两句是草稿遗留，根因已消失；最后一句与 L56–57「保留项目自己的增改」同义 | 建议问用户：整段删 | 高 |
| L113–114 | 「别把一个项目的参数和决定升格成共用规则」 | `72bce40` | 不符合 二·2：L241 又说一遍 | 并成一处（留 L241） | 中 |
| L116–118 | 不造空的采用表、不加循环审批、不把 triage 当进度、不发布旧草稿、不执行实施工作 | `72bce40` 未查到 | 不符合 四·2：安装这一步说不出有什么把人往这几件事上推。采用表是 to-spec 时才有的事，`spec-synthesis.md` L71 已经管着；「旧草稿」是遗留 | 建议问用户：删 | 中 |
| L128–132 | 两个看板的启动命令、默认端口、`--port`/`-o`/`--labels` | `72bce40` | 不符合 二·2、一·工具代劳：同一安装者读的 `ours.md` 看板表与 `boards.md` L66–68 各一份，参数 `--help` 里都有 | 删这几行，保留「装时跑 `--help`，不起服务」 | 高 |
| L133–136 | 看板回归测试归 skill，改了就跑；跳过 Chromium 要报「浏览器行为未验证」 | `61fe188` | 不符合：跑法已写在测试文件开头（`test_implementation_board.py` L12–14），改看板的人看得到，`SKILL.md` 这处只有安装者读到（三·表）。「跳过要报未验证」可以让工具说 | 改工具：`skipTest` 的提示改成「Chromium 不在，浏览器行为未验证」；本段缩成一句指向测试文件 | 中 |
| L137–142 | 清掉项目里早期装进去的看板测试，连同只为它们存在的清单行 | `61fe188` 12-17 | 符合：Tiger、SF、vqsf 三个项目还留着，仍有活目标 | 保留，三个项目都清完后再删 | 高 |
| L144–147 | 实施看板只读正式票；没有正式票时是空视图，不会自动发布草稿；装时不起服务 | `72bce40` | 不符合 二·2：前两句（「The implementation board reads only formal…」「Missing formal tickets produce an empty view, not automatic draft publication.」）与 `boards.md` L88–91、`ours.md` L89–90 重复，第二句是草稿遗留；末句与 L214 重复 | 删前两句；末句与 L214 合一 | 中 |
| L149–163 | 记来源版本 | `61fe188` | 符合：工具代劳的好例子，也兑现了五·5 | 保留 | 高 |
| L165–185 | 上游兼容：入口标题照抄、检查调用方、有意覆盖清单（含「不用 tdd」） | `72bce40`、`e279dbb`（用户 10-17） | 符合：上游的行为是看不到的事实；「不用 tdd」是用户定的 | 保留 | 高 |
| L187–190 | triage 映射可选；在用 triage 时保留它的语义 | `72bce40` | 符合。但 triage 未查到调用过（见「拿不准」第 2 条） | 保留（这里是安装侧的兼容核对，留一处就够） | 中 |
| L194–219 | 安装后的核对清单（入口标题在不在、链接只出现一次且能解析、没有合并冲突标记、证据目录没被忽略、`--help`、版本戳、重跑无变化） | 多次 | 不符合 一·工具代劳：大半是机械检查 | 改工具：给 `source_stamp.py` 加 `verify` 子命令。机械项（标题在不在、链接只出现一次且能解析、合并冲突标记、`git check-ignore`、`--help`、版本戳、重跑无变化）挪进工具，一项不少，正文这几条换成一句「跑 verify，按输出处理」。要判断的项（一份权威规格、triage 与 Progress 语义、保留的差异说明理由）留在正文。L205 句尾「and absence of conflicting draft rules」并入「草稿包」 | 中（调起时付，好处是不漏项） |
| L221–223 | 汇报内容；「别把装好文件等同于新会话加载了规则」 | 多次 | 拿不准：后一句可以改写成三·表的事实（装进的文件是用时现读的，已经读过旧版的会话手里还是旧版） | 可不动 | 低 |
| L227–238 | 各类内容去哪个源文件改；上游模板更新时怎么三方合并 | 多次 | 符合 | 保留 | 高 |
| L240–245 | 规则放在用到它那一步会读的地方；指针只在漏读会停下时用、旁边不附摘要；项目只差取值，取值放空位或 `Project extension:` | `fe4c059`（用户 12-11 批准，代理总结） | 部分不符合 二·2：「项目只差取值」那句与 CONVENTIONS 二·2、五·1 同义，维护者改规则前照用户级规则要先读 CONVENTIONS，同一读者读两份。「指针旁不附摘要」「只在漏读会停下时用指针」有真事（12-10 指针旁的摘要漏了被违反的几条），CONVENTIONS 里没有 | 改写：留这两句，其余换成一句指向 CONVENTIONS | 中 |
| L246–249 | 实施票规则的 Measuring runs 复述决策票规则的 Targeted evidence，对应条目写明，「两处一起改」 | `fe4c059` | 符合：为送达而有意复述，背后有真事。已核过，现在两节逐字一致，差别只在声明里写明的那两处 | 改工具：把这份对应关系写成测试（核对脚本见附录），本段缩成测试失败时会打印的那一句 | 高 |

### issue-tracker-local.ours.md（装成 `docs/agents/issue-tracker.md`，所有票务读者都读）

| 位置 | 内容摘要 | 来源 | 判定 | 建议 | 把握 |
|---|---|---|---|---|---|
| L3–4 | 不用 GitHub Issues、别碰 `gh` | `72bce40` | 符合：上游默认用 `gh`，有推力，正面做法写在前一句 | 保留 | 高 |
| L6–17 | 目录与编号约定 | 多次 | 符合 | 保留 | 高 |
| L21–27 | 规格只一份；已关的票、已结的问题与收拢记录不改；还在进行的文档原地改 | `02b6bef`（用户 10-14） | 「不改已关的」又出现在实施票规则 L238–239 和决策票规则 L230–232。执行者入口和实施票规则都读，同一读者两份（二·2） | 并成一处，内容不变：实施票规则那句多出的「连 Comments 也不改、后续另开票或问题」并进入口这句，实施票规则删掉 | 中（每个执行者约省 0.04k） |
| L29–36 | 做完的 effort 只是当时的记录 | `84134ac`（用户 12-11 定） | 符合 | 保留 | 高 |
| L38–54 | 上游要求的两个入口标题 | 多次 | 符合：上游 skill 按标题找 | 保留 | 高 |
| L56–77 | 三个专项规则的入口与触发条件 | 多次 | 符合：每个入口都写了触发条件，指针在读者的必经路径上 | 保留 | 高 |
| L79–93 | 看板表与边界 | 多次 | 符合（项目里的读者只有这一份）。只有 L90 的「Empty formal stores do not trigger draft publication.」是草稿遗留 | 这一句并入「草稿包」 | 高 |
| L95–96 | 语言政策 | `72bce40` | 符合：留这一份，因为所有读者都读入口 | 保留 | 高 |

### issue-tracker-local.base.md

上游原文快照，与插件 `mattpocock-skills/1.3.1/.../issue-tracker-local.md` 逐字相同（已 diff）。只当三方合并的基底用，不判。

### decision-tickets.md（wayfinder 解票会话读）

| 位置 | 内容摘要 | 来源 | 判定 | 建议 | 把握 |
|---|---|---|---|---|---|
| L1–10 | 何时读本文件；指向另外三份 | 多次 | 符合，轻度空转：开头复述了入口的触发条件，读者已经在读了 | 不动（约 0.05k） | 低 |
| L12–22 | 本地后端覆盖上游的默认做法 | `72bce40` | 符合：上游 skill 有默认做法往那边推，旁边写了该怎么做 | 保留 | 高 |
| L24–108 | 决策分流：高代价资源、两问、四类、停点、原型、新词、何时离开地图 | `22f1899` 未查到措辞，按用户定 | 符合：方向层面的偏好与看不到的事实。L76–79「数值给默认、标待验证」与用户级 CLAUDE.md 同义，但模板要送到别人的机器（`SKILL.md` L66–67），读者不同，不按重复判 | 保留 | 高 |
| L110–164 | 地图与票的格式、认领日期的理由、按名称称呼 | `72bce40`、`30537b1` 之前 | 符合：格式由看板解析，解析不了的会在页面上显示为缺失（`boards.md` L24–26），工具已经代劳报错 | 保留 | 高 |
| L166–196 | 票的定位：Purpose、硬要求附理由、方向先定 | `fda88a3`、多次 | 符合 | 保留 | 高 |
| L197–198 | 行业标准、研究结论、现有代码默认只是软先验 | `30537b1` 之前，未查到 | 符合：针对把文献和现有代码当需求的系统性偏差 | 保留 | 中 |
| L199–200 | 「完美解决它会实质改善交付物吗？不会就降级或删」 | 同上 | 不符合 二·2：11-02 加的决策分流（`detail`/`owned` 不开票、没有 `direction` 题就收拢）是同一意思更具体的版本 | 建议问用户：删 | 中 |
| L202–237 | 资产位置；签字前什么都不出票 | 多次 | 符合：覆盖上游的分支默认做法；签字是用户定的核心规则 | 保留 | 高 |
| L239–269 | 画完地图、解完票之后给下一步命令 | `958de7e`、`65b1f7f`、`4aea321` 用户定 | 符合 | 保留 | 高 |
| L271–293 | 实施期验证项的交接 | 多次 | 符合 | 保留 | 高 |
| L295–328 | Targeted evidence 八条 | `1d51c94`（用户 12-10 批准从 ShapeFormer 提为通用） | 符合：有真事，`fe4c059` 还记了只写指针时没被顺着读的事 | 保留；与 Measuring runs 的同步交给测试（见 `SKILL.md` L246–249 一行） | 高 |

### implementation-tickets.md

| 位置 | 内容摘要 | 来源 | 判定 | 建议 | 把握 |
|---|---|---|---|---|---|
| L1–12 | 何时读；语言政策 | `72bce40` | L10–12 与入口 L95–96 重复，执行者两份都读（二·2） | 删 L10–12 | 中（≤0.05k/执行者） |
| L34–45 | 实施目录、编号、拆分总览；不用 README | 多次 | 符合：用 README 是常见习惯，有推力 | 保留 | 高 |
| L46–49 | 呈审后发布；「新工作不走草稿流程」；规划材料不进 research | `72bce40` | 「New work does not require a separate draft lifecycle or drafts directory.」一句是草稿遗留，其余符合 | 这一句并入「草稿包」 | 高 |
| L50–55 | 呈审时标出疑似要人在环的票，同一轮确认角色 | `631b81c` | 符合。与用户级「拆票只报一句摘要」的关系见 review-planning 冲突一行 | 保留 | 高 |
| L56–63 | 任何途径加票或加依赖，都先读 review-planning | `e279dbb`（用户 10-17） | 符合，指针在必经路径上。但附了一句摘要（「including its upstream check for older results that gain a new consumer」），违反本 skill 自己的维护规则「指针旁不附摘要」（`SKILL.md` L243–244）；review-planning L3–10 又把触发途径整段复述一遍，读者正是顺着这个指针过去的（二·2） | 删括号里的摘要；review-planning 开头缩成一句 | 中 |
| L64–69 | 发布后默认 `ready-for-agent`（除非用户在这一轮选了 `ready-for-human`）；不留可编辑的草稿副本；已有的批准即覆盖发布；旧草稿另行迁移 | `72bce40` | 默认角色一句与 L192–193 意思相近，但读者不同：执行者只读 L192–193，拆票会话读这里，且这里多了「用户可在这一轮改成人工票」，不算重复。「Update overview links without retaining duplicate editable drafts.」中的草稿半句，以及「Inspect existing drafts before any authorized migration; installing these rules neither approves nor publishes them.」是草稿遗留；夹在中间的「Existing approval covers publication.」要留 | 两处草稿句并入「草稿包」，其余不动 | 中 |
| L70–76 | 必有验收与 `Blocked by`，决策顺序不是开发顺序 | 多次 | 符合。「决策顺序不是开发顺序」在 L124 表格行末（「do not copy decision-solving order」）和 spec-synthesis L51–54 又各一份，拆票会话读到两份 | 删 L124 行末那半句，留 L72–74 | 低 |
| L77–83 | 呈审前对照现仓库核规格前提 | `6d647b1`（retro：8 个待决问题里 7 个的起因在拆票时就看得到） | 符合：代理总结，三条件都满足 | 保留 | 高 |
| L87–91 | 发布期的一致性检查在实施开始后退场 | `2a87a88`（两个会话的反馈） | 拿不准：真发生过，但只有 vqsf 做过这种检查脚本（`check_tickets.py`），之后没再见到 | 暂留 | 低 |
| L93–102 | 发布后给看板与 parallel-tickets 命令 | `958de7e` 用户定 | 符合 | 保留 | 高 |
| L104–110 | 旧 effort 先看现状、规则变了不等于要搬旧产物；保留上游的竖切与扩展-收缩要求；迁移旧元数据前先看内容 | `72bce40` | 符合，不归草稿包：首尾两句说的不是草稿，而是「规则更新后不顺手搬旧产物、不机械地给旧票补状态」。Tiger、SF、vqsf 正等着重装，vqsf 的实施目录里还有 `manifest.json`、`check_tickets.py`、`verification.json` 这类旧格式产物，这两句正对着这种情况 | 保留 | 中 |
| L112–138 | Purpose 表；票上只钉下游依赖的东西 | 多次、`631b81c` | 符合 | 保留 | 高 |
| L140–175 | Keep direction | 上一轮已看 | — | 不重判 | — |
| L179–213 | Status 映射、角色表、Progress 表 | `355ad6b` 用户确认措辞、多次 | 符合 | 保留 | 高 |
| L214–217、L225–226、L248–250 中的四句 | 兼容旧格式，只给解析器用：<br>①「For compatibility, an official ticket without it and without a structured claim/completion record defaults to not started.」<br>②「If such records exist without a progress value, report ambiguity instead of guessing from prose or checked boxes.」<br>③「A legacy `Completed:` field signals that progress cannot safely be assumed absent, but does not replace the completion explanation.」<br>④「Accept both `Status: ...` and official `**Status:** ...` syntax, and similarly for the other metadata fields.」，连同句尾「fenced code and quoted examples are not metadata」 | `72bce40` 未查到 | 不符合 一·工具代劳、三·送达：这是看板解析器的规格，看板已经实现并报错（`implementation_board.py` L87–95「有认领/完成记录但缺少Progress」「完成记录与未完成阶段冲突」等），快照把 `errors`/`warnings` 交给调度。执行者每张票都读这一节，照着这几句却没有要做的事。<br>同一段里**要留**的：「New tickets record `Progress` explicitly.」「Do not write lifecycle values in `Status`.」（有推力：上游 base 模板 L26、L29–30 就把 claimed/resolved 写进 `Status`）、完成记录的四个标题名、「Fields must be unique and explicit in the preamble」 | 建议问用户：只把这四句挪进 skill 内部的 `boards.md`，其余不动。备选是收窄 `ticket-agent.md` L13 的必读范围、不动模板，但按句收窄做不到，不推荐 | 中（每个执行者约省 0.13–0.17k） |
| L219–223、L227–236 | 认领格式；交接时历史挪进 Comments；needs-info 的用法 | 多次 | 符合：写票、交接的人要照做 | 保留 | 高 |
| L238–239 | 已关的票不改，连 Comments 也不改 | `02b6bef` 用户 | 与入口 L24–25 重复 | 并进入口（见入口一行） | 中 |
| L241–246 | 票上不记规格版本；共享代码改动收尾时复核 | `02b6bef` 用户 | 符合 | 保留 | 高 |
| L252–262 | External-request triage 另走流程 | `72bce40` 未查到 | 不符合：判据①，内容是让人保留 triage skill 自己的要求，而那个 skill 运行时自己会说；也很久没用上，转录里未查到 triage 调用（只搜了两种写法）。安装侧的兼容核对 `SKILL.md` L187–190 已经有 | 建议问用户：删整节。拆票会话每次读，约 0.19–0.25k | 中 |
| L266–291 | 前沿的定义、依赖写法、并行投放 | 多次、`ef3e56d` 未查到 | 符合 | 保留 | 高 |
| L292–299 | 依赖数据错要显示、看板不得悄悄回滚、被未结问题列着的票不上前沿 | `72bce40` 等 | 部分不符合 一·工具代劳：「Active/done tickets with unfinished prerequisites need an anomaly warning; the board must not silently roll them back…」与「The board also keeps a ready, not-started ticket off the frontier…」两句是看板的规格，调度从快照里看得到警告。L292–294 的「…are visible errors, not grounds to drop tickets or guess eligibility. Retain original values and stages.」是写票、调度的人要照做的 | 只把那两句看板规格挪进 `boards.md` | 低（调度每轮约省 0.08–0.1k） |
| L301–368 | 用户问题：何时开、格式、待验证分流、长作业批准不是人审、决策修订 | `d92c609`、`e279dbb` 用户、多次 | 符合。送达核过：执行者必读清单（`ticket-agent.md` L13）没有这一节，但其中「待验证自核」那条在 `ticket-agent.md` L86 有中文复述，调度派出的执行者收得到；不经调度的执行者读整份规则，也收得到 | 保留 | 高 |
| L322–327 | 编号取最大值加一，要拿锁；先写临时名再改名 | 多次 | 拿不准 一·工具代劳：能做成 parallel-tickets 里的建问题脚本，编号、加锁、原子改名都由它包了 | 见「拿不准」第 6 条 | 低 |
| L370–432 | Claim / complete / release | 上一轮已看 | 补漏：第 2 步里「A human review gate at the end of the ticket comes after these fixes and any regeneration they require (review-planning.md, Where and when the review sits).」与 Worktree 第 4 步 L539–541「If the ticket ends with a human review gate, stop for it now, on the fixed version.」同一内容，同一执行者读两遍（二·2）。review-planning L89–95 是第三份，但读者是拆票会话，读者不同 | 只删第 2 步那一句。同段的「Do not review again after the fixes.」「Keep the review reports under `evidence/<NN>/`.」「All of these remain in-progress…」都要留 | 低（约 0.04k/执行者） |
| L434–461 | Measuring runs 六条 | `fe4c059` 代理总结，用户批准 | 符合：为送达有意复述。小缺口：第 6 条说「names the pilot samples」，但定义 pilot samples 的那条（Targeted evidence 第 3 条）没复述过来，执行者读到的是一个没定义的词 | 见「拿不准」第 3 条 | 中 |
| L463–491 | 完成产物：留什么、放哪、写在哪、临时的不引用、完成前 `git status --ignored` | `2a87a88` 代理总结（有真事） | 符合。L473–476 没写「大」的阈值：在这位用户的会话里由常驻的用户级 1 MB 那条补上，不矛盾（`ticket-agent.md` L62 现已写作 1 MB，已核） | 保留 | 高 |
| L495–516 | 每张票都在自己的 worktree 里做；分支名、位置、起点要显式 | `09089e7` | 符合：L509–510 写了原因（不显式就从当前 HEAD 切出） | 保留 | 高 |
| L517–520 | Provisioning：照项目的 worktree 准备说明补齐；没有说明时自己找，再「提议把清单写进项目说明」 | `09089e7` 10-05 未查到，早于 worktree-prep skill | 不符合 四·3：用户级 CLAUDE.md L21 说没有准备说明时用 worktree-prep（写到清单 `.worktree-prep`），两处去向不同、没写谁优先，执行者两处都收得到。五个项目里会走到这个分支的只有 Tiger：TS、ulab 有 `.worktree-prep`；SF、vqsf 的 `AGENTS.md`「在 git worktree 里开发」一节写了准备说明（`scripts/worktree_setup.sh`）；Tiger 的 `CLAUDE.md` 里没有任何 worktree 说明 | 建议问用户：模板句尾「then propose recording the list in the project instruction file」改成中性说法（如「提议记下来，让后来的运行找得到」），去向交给用户级那条。备选改用户级，但那会增加每个会话的常驻量，不推荐 | 中 |
| L522–577 | 认领、工作、收尾、审查、合回、跑全量、删 worktree、批末汇报、共用目录守则 | `08b286b`、`b80066d`、`74d1cc5`、`260f8d0`、`8444e78`（多为「（用户 日期）」） | 符合：L522–529 指向 parallel-tickets 时带了事实条件（五·1）；L575「只按记下的进程号停进程」与记忆一致 | 保留 | 高 |
| L582–592 | 看板与分发边界：票的状态只在票文件里、看板只读、靠 customize-issue-tracker 分发、安装不碰插件缓存 | `72bce40` 未查到 | 不符合：前半与入口 L81–82、L89–90 以及本文件 L280–281 重复（二·2）；后半是写给安装者的，装进项目后没有读者用得上（三·送达），来源也已经由文件末尾的版本戳写明 | 建议问用户：删整节 | 中（拆票会话约省 0.17–0.22k） |

### spec-synthesis.md（to-spec 会话读）

| 位置 | 内容摘要 | 来源 | 判定 | 建议 | 把握 |
|---|---|---|---|---|---|
| L1–6 | 何时适用 | `67ec035` | 符合，轻度空转（入口 L74–77 已有） | 不动 | 低 |
| L10–11 | 「别把别的项目的票号、决定、阈值抄进采用记录」 | `67ec035` 未查到 | 不符合 四·2：to-spec 会话眼前没有别的项目的记录，推力说不出（安装者那句在 `SKILL.md` 里，另当别论） | 建议问用户：删 | 中 |
| L13–37 | 先读全来源集；旧规格的决定进采用表；先遍历建索引，再搜关键词 | `67ec035`、`6d647b1` | 符合：L28–31 有真事（漏了 3 组批过的决定）；L33–37 针对「只靠搜关键词、读不全」的系统性偏差 | 保留 | 高 |
| L39–110 | 条款级处理重叠；采用表；照采用表写规格；验证项与默认值标注 | 多次、`d92c609` | 符合 | 保留 | 高 |
| L112–126 | 收尾核对清单 | 多次、`6d647b1` | 拿不准：多数条目复述正文（如 L122 复述 L106–110），一个意思两处；但收尾清单的作用不同，删了可能漏核 | 不动 | 低 |
| L128–145 | 发布后原地改；给 to-tickets 命令 | `02b6bef`、`4aea321` 用户 | 符合 | 保留 | 高 |

### review-planning.md（拆票、加票的会话读）

| 位置 | 内容摘要 | 来源 | 判定 | 建议 | 把握 |
|---|---|---|---|---|---|
| L3–12 | 何时读：整段复述各种加票途径 | `e279dbb` | 不符合 二·2：读者是顺着实施票规则 L56–63 或入口 L69–70 的指针过来的 | 缩成一句「本文件定人审放在哪；先拟好票和依赖再读」 | 中（约 0.1k/拆票） |
| L14–145 | 只人能判的部分、build-on point、何时何地审、新增时回看上游、闸要立得住、推荐怎么写 | `794398f`、`e279dbb`（用户 10-17） | 符合：L61–62「build-on point 不译」是为跨会话用同一个词 | 保留 | 高 |
| L149–153 | 用提问工具：推荐项放第一个并标推荐，最多两个备选加「以后再定」，自由回答走工具自带的 Other，一次最多四题 | `794398f` | 拿不准 判据①：在 Claude Code 里，提问工具的说明已经写了推荐项放第一并加「(Recommended)」、一次 1–4 题、用户总能选 Other（已在 CLI 2.1.352 里核过原文）。但模板原文说的是泛称的「interactive question tool」，在别的工具里未必成立 | 见「拿不准」第 1 条 | 中 |
| L150–151「and a "decide later" option」 | 每题固定带「以后再定」 | `794398f` | 不符合 四·3，而且没定义去向：用户级 CLAUDE.md（`79eb675`，12-02 用户定，比模板晚）说选项只列真有人会选的路。本文件也没说选了「以后再定」之后怎么办：执行者只在「人审闸」行前停，选了它的票既没有人审闸行、也没有「未安排人审」行，等于不审、也不记 | 问题 C | 高 |
| L155–161 | 每道人审闸单独一题：只有用户能判断的部分、它护着的 build-on point、推荐的审法与时机 | `794398f`、`e279dbb`（用户 10-17） | 符合：要不要在某个结果被拿去用之前花用户的注意力看一眼，是只有用户能定的取舍，属于用户级 CLAUDE.md 说的「方向问题」。审法与时机由推荐给出，用户不必定参数 | 保留 | 中 |
| L162–168 | 其余票：先逐张列一行，再整轮问一题「照列的办」 | `794398f`、`e279dbb` | 与用户级 CLAUDE.md（`493b87c`，12-11 用户定，比模板晚）说法不同。但用户级原文括号里点名了这一步：「拆票后的审阅只报一句摘要，我要看再给全文」。读者在常驻条文里就看得到它管的正是拆票审阅，算有指向，不按四·3 单列 | 不动；至多在用户级那句括号里补「（项目票务规则要逐张列的也照此）」半句 | 低 |
| L170–192 | 两个固定前缀；问到哪来的记进 Comments | `e279dbb` | 符合：前缀由工具读取（快照收集「未安排人审：改了」行，执行者只在人审闸行前停） | 保留 | 高 |

### boards.md（skill 内部，改看板时读；不装进项目）

| 位置 | 内容摘要 | 来源 | 判定 | 建议 | 把握 |
|---|---|---|---|---|---|
| L1–12 | 本文件不装进项目；看板只显示、不改状态 | `72bce40` | 符合 | 保留 | 高 |
| L18–24 | 决策看板怎么起；后台起的用 `pkill -f '^python3 scripts/wayfinder_board.py'` 停 | `30537b1` 之前，未查到 | 不符合 四·3：<br>① 记忆 `feedback_kill_by_pid_only`（10-18，真事：误关用户开着的网页，还把执行它的 shell 也关了，退出码 144）说只按进程号关；<br>② 实施票规则 L575 也是只按进程号；<br>③ 同一文件 L69–71 对实施看板说「先认出进程，别关不相干的看板」。<br>而且这个模式会匹配**任何项目里**用同一相对路径起的决策看板。改的是 skill 内部文件，不用重装 | 建议问用户：改成和 L69–71 一样的说法 | 高 |
| L28–52、L93–128、L130–158 | 依赖标记的颜色与像素、整行可点、分组、右栏、问题分支、实时刷新 | 多次用户定（如 `2e73f9e`、`950126e`） | 粗看，未逐句判：是用户定的界面，读者是改看板代码的人。红色标前置、蓝色标后续，冷暖相反，符合 `color-vision.md`。L153–158（换片段后要重新绑定、改脚本要重启服务）是好的事实 | 保留 | — |
| L54–60 | 决策看板读什么、不做什么 | `72bce40` | 符合 | 保留 | 高 |
| L66–71 | 实施看板的启动与参数 | `72bce40` | 与入口看板表、`SKILL.md` L128–132 重复，参数 `--help` 里都有 | 留这一处（维护者读），`SKILL.md` 那处删 | 中 |
| L73–86 | parallel-tickets 依赖的 `load()` 与字段清单，「要改就同改快照脚本」 | `589cbfe` | 符合，但文字已经漂移：清单里的 `counts` 键 `questions_open`、`questions_unresolved` 在 `snapshot.py` 里找不到（逐个 grep 过，0 处）。约定靠人记 | 改工具：在 parallel-tickets 里加一个约定测试，导入看板、跑样例、断言快照用到的键都在；本段缩成一句指向测试 | 中 |
| L88–91 | 只读正式票；空存储保持空，看板从不发布草稿 | `72bce40` | 「the board never publishes drafts」是遗留，测试里已经断言了（`test_implementation_board.py` 头注「空的存储不算草稿发布」） | 删这半句，留「or starts implementation work」的意思 | 中 |
| L160–171 | 维护与语言 | `72bce40` | 不符合 二·2：与 `SKILL.md` 维护一节、语言政策重复 | 删 L169–171 | 中 |

---

## 汇总建议清单

「省」按读者算：执行者为每张票，拆票会话为每次拆票，调起时指手动调 `/customize-issue-tracker` 或改看板时。「重装」指改的是装进项目的模板，改了要各项目重装副本。

### 修冲突（四·3，优先）

| # | 条目 | 改哪 | 省 | 把握 | 用户定？ |
|---|---|---|---|---|---|
| K1 | `boards.md` L22–24 的 `pkill -f` 改成按进程号，与同文件 L69–71 一致 | skill 内部，不用重装 | — | 高 | 来源未查到 → 问用户（问题 A） |
| K2 | review-planning L150–151 每道人审题固定带「以后再定」：与用户级「选项只列真有人会选的路」相碰，选了之后去向也没定义 | 推荐改模板：删掉固定的「以后再定」；要留就写明选了它等于记一行「未安排人审」，原因写「用户暂缓」。要重装。备选在用户级那条加一句谁优先，但去向没定义的问题照旧，所以不推荐 | — | 高 | 两边都是用户定 → 问用户（问题 C） |
| K3 | 实施票规则 L517–520 的 worktree 准备去向与用户级 worktree-prep 不一致（目前只有 Tiger 会走到） | 推荐：句尾改成中性说法，要重装 | — | 中 | 来源未查到 → 问用户（问题 D） |

### 删 / 并成一处

| # | 条目 | 省 | 重装 | 把握 | 用户定？ |
|---|---|---|---|---|---|
| D1 | **草稿包**，共 9 处一起删，只收带 draft 字样的句子：<br>`SKILL.md` L58「or publish existing drafts」、L96–97 两句（「New implementation work uses review then publication, without a mandatory draft lifecycle. Existing draft assets require…」）、L118「publish old drafts」、L146「Missing formal tickets produce an empty view, not automatic draft publication.」、L205「and absence of conflicting draft rules」；<br>`ours.md` L90「Empty formal stores do not trigger draft publication.」；<br>实施票规则 L48「New work does not require a separate draft lifecycle or drafts directory.」、L66–69 里的「without retaining duplicate editable drafts」和「Inspect existing drafts before any authorized migration; installing these rules neither approves nor publishes them.」；<br>`boards.md` L91「the board never publishes drafts」。<br>依据：五个项目都没有 drafts 目录，上游 to-tickets 没有草稿流程，唯一的迁移记录是 vqsf 09-22 那次。实施票规则 L104–105、L108–110 不是草稿句，不在包里（见逐文件表） | 拆票会话约 0.07–0.09k，入口每读约 0.02k；调起时约 0.15k | 是 | 高 | `72bce40` 未查到 → 问用户（问题 B） |
| D2 | 实施票规则删 External-request triage 一节（L252–262） | 拆票会话约 0.19–0.25k | 是 | 中 | 未查到 → 问用户（问题 B） |
| D3 | 实施票规则删 Board and distribution boundaries 一节（L582–592） | 拆票会话约 0.17–0.22k | 是 | 中 | 未查到 → 问用户（问题 B） |
| D4 | 实施票规则 Triage 一节里只给解析器用的四句（原文见逐文件表），以及 Prerequisites 末尾两句看板规格，挪进 `boards.md`。同段里写票人要照做的几句不动 | 执行者约 0.13–0.17k/张；调度约 0.08–0.1k/轮；TS 窗口 98 个执行者合计约 13–17k | 是 | 中 | 未查到 → 问用户（问题 B） |
| D5 | 内部重复（原文见逐文件表）：<br>实施票规则 L10–12 语言政策；L238–239「已关不改」并进入口；第 2 步「A human review gate at the end of the ticket comes after these fixes…」一句（留 worktree 第 4 步）；L124 行末「do not copy decision-solving order」；L60–61 那句附带的摘要。<br>review-planning L3–12 缩成一句 | 执行者约 0.1k/张；拆票会话约 0.2k | 是 | 中 | 只挪位置、不改内容，可直接做；涉及用户定的条文（`02b6bef`）时照原意挪 |
| D6 | `SKILL.md` 内部：<br>L14–16 语言政策、L94–98、L113–114（留 L241）、L116–118、L128–132、L144–147 前两句；<br>L45–47 第一、三句；<br>`boards.md` L169–171 | 调起时约 0.6–0.8k | 否 | 中 | 多数来自 `72bce40` → 问用户（问题 E） |
| D7 | 决策票规则 L199–200（与决策分流同义）；spec-synthesis L10–11（没有推力） | 解票会话约 0.05k；to-spec 约 0.03k | 是 | 中 | 未查到 → 问用户（问题 E） |
| D8 | `SKILL.md` L240–245：留「指针只在漏读会停下时用、旁边不附摘要」，其余换成一句指向 CONVENTIONS | 调起时约 0.1k | 否 | 中 | `fe4c059` 代理总结（用户批准），可直接做 |

### 改工具

| # | 条目 | 省 | 把握 | 用户定？ |
|---|---|---|---|---|
| T1 | Measuring runs 与 Targeted evidence 的对应关系写成测试；`SKILL.md` L246–249 缩成测试失败时打印的那句 | 调起时约 0.05k；主要好处是不再靠人记 | 高 | 代理总结，可直接做 |
| T2 | `source_stamp.py` 加 `verify` 子命令：第 5 步的机械核对项一项不少挪进工具，正文这几条换成一句；要判断的项留在正文 | 调起时约 0.2–0.3k；好处是不漏项 | 中 | 可直接做（核对项没少，只换了载体） |
| T3 | 看板测试跳过 Chromium 时，提示里写明「浏览器行为未验证」；`SKILL.md` L133–136 缩成一句指向测试文件 | 调起时约 0.1k | 中 | 可直接做 |
| T4 | parallel-tickets 加看板字段约定测试；`boards.md` L73–86 缩短，顺手改掉已漂移的两个键 | 改看板时约 0.2k | 中 | `589cbfe` 无用户字样，属工具改动，可直接做 |
| T5 | 测试里核 `SKILL.md` 来源表与 `source_stamp.py` 的 `INSTALLED` 一致 | — | 低 | 可直接做 |

**合计。**

- 模板类（D1–D5、D7）要重装：执行者每张票约省 0.25–0.3k（约 7–9k 里的 3–4%，TS 窗口 98 个执行者累计约 25–30k）；拆票会话约省 0.8–1.0k（约 5%）。
- `SKILL.md` 与 `boards.md` 类只在调起或改看板时付，约省 0.8–1.0k。

这批文件「省 token」的空间不大。主要收益在两处：修掉三处相反的规则（K1–K3）；把三处「靠人记着同步」的地方交给测试（T1、T4、T5）。

---

## 拿不准

1. **review-planning L149–153 和提问工具的说明重复**：推荐项放第一个、一次最多四题、自由回答走 Other。在 Claude Code 里是空转（已核 CLI 原文）。但模板写的是泛称「interactive question tool」，可能有人用别的工具跑。删的前提是确认这些项目只用 Claude Code。约 0.05k。
2. **triage 兼容**（`SKILL.md` L187–190、实施票规则 L252–262）：转录里未查到 triage 调用，只搜了两种写法，命中的唯一一条是本次会话自己。这不等于从没用过。D2 删的是模板那节，安装侧的一处保留。
3. **Measuring runs 第 6 条的「pilot samples」没定义**：定义它的 Targeted evidence 第 3 条没复述过来。可以改成「the few samples named before the run」，要重装。没查到有执行者因此读偏。
4. **只有 parallel-tickets 会提示副本落后**：落后的项目里，wayfinder 或 to-spec 会话照旧读旧规则，没人提示。比如 Tiger、SF、vqsf 现在都未记版本，决策规则缺 12-10 之后加的 Targeted evidence 等。可以让决策看板启动时也调一下 `source_stamp`（与快照同法），但那是改装进项目的脚本，值不值得说不准。
5. **实施票规则 L87–91（发布期检查退场）**：真发生过（`2a87a88`），但之后只有 vqsf 用过这类检查脚本。暂留。
6. **建问题文件交给脚本**（实施票规则 L322–327、`ticket-agent.md` L96）：编号、加锁、原子改名都可以由 parallel-tickets 的一个小脚本包下来，但模板要照顾没装 parallel-tickets 的项目，文字留着仍有读者。
7. **spec-synthesis 收尾清单复述正文**（L112–126）、**`SKILL.md` L222–223 的汇报提醒**、**`SKILL.md` L47「别改本 skill 的调用方式」**：作用说不太清，都很小，倾向不动。
8. **拆票呈审逐张列票**（review-planning L162–168）：用户级原文已点名「拆票后的审阅只报一句摘要」，判为有指向、不单列。转录里没查过实际有没有照模板逐张列。

## 用户定的、建议问用户

按一句话能答的包来问：

- **问题 A**：`boards.md` 里用 `pkill -f` 关决策看板。这个写法会误关别的项目里的看板，和「只按进程号关」的规矩相反。改成「先认出是自己起的、再按进程号关」，和同一文件里实施看板那段一致？（skill 内部，不用重装）
- **问题 B**：票务规则里有几块是给看板程序或安装者看的，执行者和拆票的人读到它们，没有要照做的事。
  - 9 月草稿迁移留下的 9 句：现在五个项目都没有草稿，删掉。
  - 外部请求分诊一节：没查到用过，删掉。
  - 末节「看板与分发边界」：删掉。
  - 看板解析旧格式的四句、前置一节末尾两句看板规格：挪进 skill 内部的看板说明。

  这样执行者每张票约少读 0.15–0.2k，拆票每次约少读 0.6–0.8k。要随下一轮重装一起做，做不做？
- **问题 C**：拆票呈审时，每道「要不要在这个结果被拿去用之前看一眼」的题都固定带一个「以后再定」选项。它和「选项只列真有人会选的路」相碰，而且选了之后规则没说怎么办，等于不审、也不记。删掉这个固定选项？如果想保留「先不定」，就写明它等于记成「未安排人审」。要重装。
- **问题 D**：worktree 缺准备说明时，模板说「提议写进项目说明」，用户级说「用 worktree-prep」。目前只有 Tiger 会走到这里。把模板句尾改成中性的「提议记下来」，去向交给用户级那条？要重装。
- **问题 E**：`SKILL.md` 里约十处安装者用不上的重复和遗留，外加决策票规则一句与决策分流同义的话、规格收拢一句没有推力的禁止句，一并删？（只在调起时付，约 0.8k）

可直接做、不必问的：D5（只挪位置、不改内容）、D8、T1–T5。

---

## 附录：查证记录

- **版本状态**：对五个项目各跑一次 `source_stamp.py check`（只读）；用 `find` 查 drafts 目录（五个项目都没有）；用 `ls` 查旧看板测试（Tiger、SF、vqsf 还有）。
- **两节一致性**：用 Python 按条目切分 Targeted evidence 与 Measuring runs，第 1、2、4、5 条逐字相同；第 3、6 条的差别正是 `SKILL.md` L247–249 声明的那两处。T1 可以直接用这段逻辑。
- **提问工具的说明**：在 `~/.local/share/claude/versions/2.1.352` 里找到三处原文：「If you recommend a specific option, make that the first option in the list and add "(Recommended)"」「Questions to ask the user (1-4 questions)」「Users will always be able to select "Other"」。
- **快照读的字段**：逐个 grep `snapshot.py`，`questions_open`、`questions_unresolved` 都是 0 处，其余都在。
- **triage 调用**：在 `~/.claude/projects` 里按 `"skill":"mattpocock-skills:triage"` 与 `<command-name>/mattpocock-skills:triage` 两种写法搜，唯一命中的是本次审视的转录。
- **来源**：用 `git -C ~/.claude log --reverse -S` 逐句定位。`30537b1`（09-15，仓库根上移）之前没有记录。
- **worktree 准备说明**：grep 了 Tiger 的 `CLAUDE.md` 和 SF、vqsf 的 `AGENTS.md`。SF、vqsf 有「在 git worktree 里开发」一节（`scripts/worktree_setup.sh`），Tiger 没有任何 worktree 说明。
- **大文件线**：`ticket-agent.md` L62 现在写的是「单个不超过 1 MB（与用户级 CLAUDE.md 的大文件线一致）」。
