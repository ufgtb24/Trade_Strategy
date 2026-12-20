"""文字对脚本:逐条候选(只提议,不改正式文件)。每条给出要删 / 换的原文、换成什么,字数由本脚本照基准提交算。

    uv run python docs/research/2026-12-19_annotation-round-bloat-audit/repro/cuts_checks.py          # 核对 + 合计
    uv run python .../cuts_checks.py --table                                                          # 打印报告里的逐条表

old 写成「头⟦…⟧尾」表示从头到尾整段(头、尾各只出现一次,或头之后第一个尾)。字数 = rules.py 的 chars()(去空白),省 = 删掉的减去补回的。
类:1 已有检查 / 输出管着,两关都过;1b 只差打印里补一句;2 要新加检查或打印;3 讲脚本内部怎么做、参数怎么传、存成什么。
tried:「试过」只指「检查在、拒绝或打印时说的是这些话」(依据行读过代码,且列在 TESTS 里的测试跑过);「文字删了会话照样做对」一律是推的。
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".claude/skills/annotation-fix/scripts"))
import rules  # noqa: E402
BASE = "6086f01b"
SK = ".claude/skills/annotation-round/"
R = SK + "references/"
BK = "path2_web/annotation/backlog.py"
LG = "path2_web/annotation/ledger.py"
QS = "path2_web/annotation/questions.py"
QC = SK + "scripts/questions.py"
CK = SK + "scripts/check.py"
RS = "path2_web/annotation/round_step.py"
RC = "path2_web/annotation/round_checks.py"
MO = "path2_web/annotation/move_out.py"
RM = "path2_web/annotation/remarks.py"
FC = "path2_web/annotation/factcheck.py"
WD = SK + "scripts/write_definition.py"
DY = SK + "scripts/days.py"
AT = SK + "scripts/attach.py"

# (编号, 文件, 类, old, new, 依据, 检查触发在撤不回那步之前吗 / 打印说清怎么办吗 / 要补什么, 用户定的标记)
C = []


def c(i, f, k, old, new, basis, gate, user=""):
    C.append((i, f, k, old, new, basis, gate, user))


# ───────── questions.md
c("Q1", R + "questions.md", "1", "| 拦下的 | 你怎么做 |⟦…⟧补上，再跑（N、G） |", "",
  f"{BK}:641-742、793-882、630（12 项各自的话）", "交还前触发；除「轮次写法」那行外每项都写了怎么办，内容与表逐行相同。"
  "那一行检查说「重记一条」、表说用 move_out.py 重挪：把检查的话改成后者")
c("Q2", R + "questions.md", "1b", "- 「这一轮改了」按账本认：⟦…⟧检查认不出它改过。（O、B）", "", f"{BK}:794-798 _orphan_problems",
  "交还前触发；拦下时只说「这一轮没改」，改了没记账的看不懂：那句后面补「（按账本认：改了没记账的先补记）」")
c("Q3", R + "questions.md", "1", "- 只做一件事的一轮：定格时带 `--single-task cut`⟦…⟧不算进「连着两轮」。（K、F）", "",
  f"{BK}:1091 opening_lines（定格时打印）；参数在 freeze.py --help", "定格当场打印；正文「只做一件事的一轮」也写着")
c("Q4", R + "questions.md", "1", "- 「交还那几句里的数」照抄进交还那几句：⟦…⟧挪到下一轮的几处。（D、G）", "", f"{CK}:105-129",
  "交还前打印，标题就是「交还那几句里的数」，逐项列出")
c("Q5", R + "questions.md", "1", "- 认为是检查本身判错了：⟦…⟧不自己放行。（P、T）", "", f"{CK}:38-41 STOP_HANDBACK",
  "没通过时最后一行就打印这几句")
c("Q6", R + "questions.md", "1", "- 开轮定格时会列出到期的待办⟦…⟧检查列在「要做的」里。（B）", "", f"{BK}:1086-1099、923-927",
  "定格时逐条打印「这一轮开头做掉，或变成题」，交还前再列一次")
c("Q7", R + "questions.md", "1", "它用现在的 app 重跑一遍（一两分钟），先结束这一版不再买那天的逐天题，再核下表；拦下的照做后重跑，全过时带 `--text` 把交还那几句存下。",
  "拦下的照它打印的做、重跑；全过再带 `--text` 把交还那几句存下。", f"{CK}:94-139", "输出自己说明结束了哪几道、存没存下")
c("Q8", R + "questions.md", "1", "  - 逐天题（问某一天还带不带他说的毛病）那天这一版不再买：⟦…⟧这种结束你不手写。（F）", "",
  f"{BK}:481-496 close_unbought；{CK}:97-98；命令行没有手写它的入口", "交还前自动结束并打印哪几天")
c("Q9", R + "questions.md", "1b", "（交还前的检查列在「要做的」里），题照留，另摆一道接替它：⟦…⟧不因为 app 改了就让题消失。（B）",
  "，交还前的检查列在「要做的」里：照它说的另摆一道，再写旧题由新题接替：", f"{BK}:890-902 _chart_changes；{QS}:725 _end_fits",
  "交还前打印换法两种；缺「该不该买的题换成同一次形状新挪到的那天」半句，补进打印")
c("Q10", R + "questions.md", "1", "- **先核事实再摆**：带 `--hold` 写成稿⟦…⟧命令都不摆。（D）", "",
  f"{QC}:307-310；{FC} gate（没结果 / 对不上这一份 / 报了问题各一句）", "摆上页面之前拒，说清先 --hold、派核对员、再 --from")
c("Q11", R + "questions.md", "1", "逐天题（`day`，问某一天还带不带他说的毛病）只经 `days.py` 摆：⟦…⟧`place` 不收这种题型。（C）", "",
  f"{QC}:287-289；{QS}:369-370", "摆之前拒，说清用 days.py ask、不带推荐")
c("Q12", R + "questions.md", "1", "- **推荐必带**：`--recommendation` 写推荐的那个选项的键，页面上它排第一、标 `rec`。（C）", "",
  f"{QS}:373-376、434-436；参数写在上面命令块里", "摆之前拒（报「缺少 recommendation」）")
c("Q13", R + "questions.md", "2", "带 `--unannotated`，不带推荐（命令拒收），题面只给哪只、哪天、那一根，不讲 app 为什么买它（他 2026-11-17 定）。",
  "带 `--unannotated`。", f"推荐已有检查 {QS}:405-406；题面那半现在没人查", "摆题命令（不是读题的 problems：已有两道旧题带着 text，会读不出）"
  "在 --unannotated 时拒 --text / --about，说「只给哪只、哪天、那一根」，约 4 行", "他 2026-11-17 定（意思不变，换成检查）")
c("Q14", R + "questions.md", "2", "- 开轮那条消息里说的「一共几道」，数的是 `open` 列出的全部（新摆的连同以前没答的）。（F）", "",
  f"{SK}scripts/round_step.py asked 现在只打印 HIS_TURN、FIRST_READ", "asked 多打印一行「页面上摆着 N 道（新摆 M 道），大约 X 小时（每道 6 分钟，待验证）」，约 6 行")
c("Q15", R + "questions.md", "3", "`--type` 写这道题从哪来，页面上同一种画法，读的人靠它分来源：⟦…⟧表里没单列的",
  "`--type` 写这道题从哪来（`place --help` 列着各种）。\n\n那里没单列的", "同一张表在 questions.py 模块说明里已有；--help 现在只写「一种选择题的来源」",
  "把表挪进 --type 的 help（从代码里那份常量生成，一处改）；orphan、escalation、collision、deferral 各由检查点名")
c("Q16", R + "questions.md", "3", "；照先后给，键依次是 a、b、c", "", "place --help 的 --option 写着同一句", "—")
c("Q17", R + "questions.md", "3", "在标注副本、临时轮次目录上试跑时带 `--rounds-dir`、`--annotation-dir`（见 `--help`）。", "",
  "--help 两项都写着「试跑用」", "真的一轮用不上，只有改工具的会话用")

# ───────── SKILL.md
c("S1", SK + "SKILL.md", "1", "（细则见「题与回答」「交还前的检查」）：每道提过的题要么还摆着没答⟦…⟧只做一件事的一轮这项不查）。（B、K）",
  "：每道提过的题、每条还在买的反馈都要有着落（这一轮改了、挂着没答的题、有待办、挪出去了），拦下的照它打印的做。（B、K）", f"{BK}:641-882",
  "同 Q1；留一句「都要有着落」：全等到交还前才知道，缺的题要再过一遍事实核对，12-18 那轮为此多花约 17 分钟")
c("S2", SK + "SKILL.md", "1", "- 还剩几道题没答，其中几处等答了再改；⟦…⟧- 会话定的数值上限有没有新加或改了的；",
  "- 检查打印的「交还那几句里的数」逐条说：挪出去的不说原因（他 2026-12-18 定），你判的点得到是哪几天；这一轮补做了什么（若有，红线 10）；",
  f"{CK}:105-129", "交还前打印每一项的数与日子", "几处放到下一轮不说原因：他 2026-12-18 定（留着）")
c("S3", SK + "SKILL.md", "1", "打印「定格没做成：…」的，照它说的原因修好⟦…⟧只在开头判断说还没有 app 时加）。", "",
  "path2_web/annotation/revision.py:309-326；freeze.py --help 的 --no-app", "定格之前拒；「不要换文件名」「不要传 no_app」都写在拒绝的话里")
c("S4", SK + "SKILL.md", "1", "开着的轮断了就续跑，不重新定格：重新定格会把这一轮他改的标注漏掉。", "",
  "path2_web/annotation/revision.py:309-317", "写文件之前拒，话里就是这个理由；红线 2 留标题一句、编号不动")
c("S5", SK + "SKILL.md", "1", "问他没标过的买点的题、逐天读不出的日子的题不给推荐（他 2026-11-17 定）：⟦…⟧推荐等于替他挑。", "",
  f"{QS}:369-370、405-406", "摆之前拒，拒绝的话里就是这个理由", "他 2026-11-17 定（已经是检查，意思不变）")
c("S6", SK + "SKILL.md", "2", "- **问他没标过的买点的题**，题面只给哪只⟦…⟧那是请他按你的理解去读。（C）", "", "同 Q13", "同 Q13 那 4 行，理由写进拒绝的话",
  "他 2026-11-17 定（意思不变，换成检查）")
c("S7", SK + "SKILL.md", "2", "（估法：每道约 6 分钟，参照试过的一次 28 题约 2 小时 50 分，待验证）", "（照 `asked` 打印的说）", "同 Q14", "同 Q14 那 6 行")
c("S9", SK + "SKILL.md", "3", "在标注副本上试跑时带改指标注目录的参数（见 `--help`）。", "", "freeze.py --help", "真的一轮用不上")
c("S10", SK + "SKILL.md", "3", "每道题都能答「不问了」「先放着」。", "", "页面每道题都画着这两个按钮", "讲页面长什么样，会话不用做什么")
c("S11", SK + "SKILL.md", "3", "它跑这个 app 的测试、确认 app 注册上了且 mapping 与账本读得出（M）。", "（M）", f"{RC}:187-228 逐项打印", "—")

# ───────── ledger.md
c("L1", R + "ledger.md", "1", "- **账本还是旧格式**（会话段里没有 `format`）：⟦…⟧`convert` 列出旧账本逐句去了哪。", "",
  f"{LG}:1344-1346；唯一的账本 path2_apps/new_step/mapping.yaml 已是 format 2", "写之前拒，话里连「不是工具的毛病、告诉他还没迁移」都有；迁移 12-15 已做完")
c("L2", R + "ledger.md", "1", "- 打印写了什么、盖掉了什么：记好了。⟦…⟧照原因改输入重跑。", "", f"{SK}scripts/ledger.py:392；{LG}:1593",
  "命令自己说「没写：<原因>」「已经是…没改」")
c("L3", R + "ledger.md", "1", "- 读不出：改到读得出；⟦…⟧修坏的地方要到下一次写账本才暴露。（O、P）",
  "- 照命令打印的改（读不出的改到读得出；会话段的位置、注释照它说的挪），改完重跑原来那条命令；是开头判断让修的，重跑开头判断到结论不再是「先修」。（O、P）",
  f"{LG}:1339、1364、1368；{RC}:273-277、395-400", "写之前拒，三种情况各说了怎么改")
c("L4", R + "ledger.md", "1", "`say days` 照这条核凭据：⟦…⟧交还时数得出他改了你判的哪几天）。", "凭据不够它拒写、说缺哪样：别换凭据硬记，那是你判的。",
  f"{LG}:1473-1513 规则一、1609", "写之前拒，说缺哪样、只能记成 judge；拿掉你判的那条也打印")
c("L5", R + "ledger.md", "1", "原因标签挂 `redefined` 要他现在说着 `no`；⟦…⟧标签单挂着不作数。", "", f"{LG}:1931-1945 set_tag、1629-1636",
  "写之前拒，说先记哪条；show 里单挂着的会注明")
c("L6", R + "ledger.md", "1", "同一处按他说的时刻取晚的：⟦…⟧这句不盖它。", "", f"{LG}:1596-1597、1611-1622", "当场打印哪句更晚、以哪边为准")
c("L7", R + "ledger.md", "1", "（各处的编号 `f-…` / `s-…`，不是 issue 名：⟦…⟧等于没记）", "", f"{LG}:1727 _ids(_OBJ)", "写之前拒，写明要 f-… / s-…")
c("L8", R + "ledger.md", "1", "旧名还在 app 里的不是改名（是拆分或另起一个），命令拒写，照", "拒写的是拆分或另起一个，照", f"{LG}:1812-1815", "写之前拒、说这不是改名")
c("L9", R + "ledger.md", "1", "他亲口判过的那天（对话里记的、页面上点的）不判，命令拒写。", "", f"{LG}:1899-1902", "写之前拒、说以他为准")
c("L10", R + "ledger.md", "2", "- **当场告诉他盖掉了什么**：⟦…⟧他说不对就改回。（C、E）", "", f"{LG}:1601-1622 已打印盖掉了哪个",
  "say、todo add 写成后多打印一行「当场一句话告诉他记成了什么、盖掉了哪句；他说不对就 unsay」，约 2 行；另有 5 处写着同一句（见下）")
c("L11", R + "ledger.md", "2", "| 标签 | 用在 |⟦…⟧它说的是这条反馈本身，不随 app 变）。（G）", "各标签用在哪见 `tag --help`；漏挂、多挂的交还前的检查会列。（G）",
  f"{BK}:905-920 _tag_mismatch 已列漏挂、多挂", "六个标签的意思挪进 tag --help，_tag_mismatch 列漏挂时带上（约 8 行）")
c("L12", R + "ledger.md", "2", "## 定格⟦…⟧（原样已经存过的不带 `--save-before`）。（A）", "", f"{RC}:403-405 续跑时已打印整条命令",
  "「还没有 app 那一轮建好 app 之后」现在没人提醒：selfcheck 加一句「快照还没写：ledger.py … snapshot …」，约 4 行")
c("L13", R + "ledger.md", "3", "账本分两半：`by_session`（会话定的⟦…⟧他的话不记进 `by_session`。（C）",
  "你的推断不用 `say` 记，他的话不用 `cond`、`reading` 记。（C）", "哪一半由子命令定，会话选不错文件里的键", "—", "by_session 这个名字他 2026-11-18 认过（代码里照旧叫它）")
c("L14", R + "ledger.md", "3", "你只给内容（哪一处、什么值、他的原话、他说的时刻）；格式、次序、校验由它做，写后读回核对，过不了就不落盘。（O）", "", "—", "讲脚本怎么写文件")
c("L15", R + "ledger.md", "3", "- 给了的项换掉那一项，没给的照旧；要从头记加 `--replace`。条件从 app 里去掉了，`cond <where> --remove`。轮次里记账时给 `--round <R>`，按定格时的标注核特征、切法记录和行。", "",
  "cond --help 的 --replace、--remove、--round", "—")
c("L16", R + "ledger.md", "3", "几条就给几次，`--reads-feature`、`--item`、`--use` 按次序配对。", "", f"cond --help；{SK}scripts/ledger.py:344 次数不等就拒", "—")
c("L17", R + "ledger.md", "3", "账本连同那一条现在的字记一个指纹。", "", "—", "讲存成什么")
c("L18", R + "ledger.md", "3", "每行一个现在的读法，再记就换掉旧的。账本只记行号和那一行字的指纹⟦…⟧照现在的字重读、重记。（E）", "",
  "摘要「要重译」一节打印「照现在的字重译、重记」（revision.py:1758）", "—")
c("L19", R + "ledger.md", "3", "    # 种类是 days、sample 时另给凭据：⟦…⟧消息就不必写日子）\n", "", "say --help 的 --transcript、--question 写着同样的话；缺了拒写时再说一遍", "—")
c("L20", R + "ledger.md", "1", "——交还前的检查按这两项认「先放着的进了待办」「这条反馈有待办」", "", f"{BK}:656-662、786", "交还前拦，说「记一条带 --question <题号> 的待办」")

# ───────── between-rounds.md
c("B1", R + "between-rounds.md", "1", "脚本只认他点了 `approve` 的题、只写题里那一版；⟦…⟧再接着写剩下的。",
  "「没写」的照它打印的办；要重新起草的，摆新题。", f"{WD}:88-101、113-135、148-153；draft.py:386-403、421-437",
  "写之前拒，每种情况都说了怎么办（重新起草、摆新题 / 请他先在页面上处理冲突）")
c("B2", R + "between-rounds.md", "1", "（这次对话的自动带上），题记着它们，写的时候再核。摆之前脚本把每处过一遍规则二，不过不摆：照它说的改稿，不改他的原话。题里摆给他整个定义⟦…⟧它会动他的定义，`--rank` 给小的数。",
  "。不过不摆：照它说的改稿，不改他的原话。`--rank` 给小的数（它会动他的定义）。", f"{QC}:195-205", "摆之前拒，逐条说哪个字没出处")
c("B3", R + "between-rounds.md", "1", "脚本逐字核：出处找不到、他没说过的字没标会话加（连着两个字以上一起出现在原话里才算他说过），都拦。", "",
  "draft.py:267-300；feature_write.py:231-266（237 四种写法）", "摆之前、写之前各拒一次；写法错时打印四种出处写法")
c("B4", R + "between-rounds.md", "1", "- pattern 定义：他标过的引用、退出落在你改了的字上的会丢（预览里单列），摆题时告诉他会怎样。（Q）\n", "",
  f"{WD}:141-143；本文件第 1 步已写「在题干里说清」", "预览时打印丢了哪几处")
c("B5", R + "between-rounds.md", "1", "- 增删条目时，预览就报这是这个特征会话代写里第几次增删⟦…⟧起草时就看。（E）\n", "", f"{SK}scripts/write_feature_definition.py:103-114", "预览时打印「第 N 次增删条目」")
c("B6", R + "between-rounds.md", "1", "打印「没写：…」时文件一个字没动：照它说的原因改稿、重新摆题。", "", f"{WD}:88-153", "同 B1")
c("B7", R + "between-rounds.md", "1", "改已有的一条是删旧加新、编号不复用，出处常挂不删；", "", "feature_write.py:309-337 _lock_problems", "预览、摆题时拒，各说了怎么改")
c("B8", R + "between-rounds.md", "2", "；打印里写着盖掉了账本里哪个、页面上哪个，或页面上的更晚、仍以页面为准，照它一句话告诉他", "", "同 L10", "同 L10 那一行")
c("B9", R + "between-rounds.md", "3", "；页面上的定义会标出哪几行是你起草、他点了 `approve` 的", "", "—", "讲页面长什么样")

# ───────── tool-bugs.md
c("T1", R + "tool-bugs.md", "1", "- **又出毛病，不挪第二次。**⟦…⟧就不用再摆。（F）", "", f"{MO}:194-202 SecondTime；{SK}scripts/move_out.py:70-79、113-117",
  "拒挪时打印为什么、题里说哪三样、整条摆题命令（连 --hold），「上一轮那道还摆着就不用再摆」也在话里")
c("T2", R + "tool-bugs.md", "1", "- round 文件在时，命令先把这一轮的股票用现在的 app 跑一遍⟦…⟧只给真跑不了的。（P、A）", "", f"{MO}:258-281 _still_runs",
  "存成交还之前拒，说「照常走完交还前的检查，判错的那一处挪出去」")
c("T3", R + "tool-bugs.md", "1", "；为它改了的，交还前的检查拦，撤回照上一版。检查对它的判断先放下（不要它的待办、相撞题），其余照查", "", f"{BK}:709-713、656-660、850", "交还前拦，说撤回照上一版")
c("T4", R + "tool-bugs.md", "1b", "- 这一轮照常做它：反馈照常改或出题；⟦…⟧交还前的检查核每处回来的都有着落。（B）", "", f"{BK}:1095-1096、704",
  "交还前拦时说清了；开轮那一行只说「回来了」，补「：照常做，做了什么贴一条说明在那一处」")
c("T5", R + "tool-bugs.md", "3", "- 它一次做三样：记一条毛病、记一格旁注、报这一轮挪出去几处。（G、B）\n", "", f"{SK}scripts/move_out.py:118-127 逐样打印", "—")
c("T6", R + "tool-bugs.md", "3", "- 续跑重做这一步不会重记：同一处这一轮挪过的，它只补上缺的旁注。（O）\n", "", f"{SK}scripts/move_out.py:118", "打印「这一处这一轮已挪出去了」")
c("T7", R + "tool-bugs.md", "3", "- 记一条毛病；round 文件在时，`--say` 那一句存成⟦…⟧只记毛病。（O、P）\n", "", f"{SK}scripts/move_out.py:98-103", "打印存到哪、或只记了毛病")
c("T8", R + "tool-bugs.md", "3", "- 这一轮挪出去的、列回来却没做的，下一轮接着列回来。（B）\n", "", f"{BK}:994-1002 _carried", "脚本自己做，会话不用做什么")
c("T9", R + "tool-bugs.md", "3", "- 只做一件事的一轮不碰回来的那一处，下一轮接着列回来。（K）\n", "", f"{BK}:585-593、1000", "脚本自己做")
c("T10", R + "tool-bugs.md", "3", "旁注随下一轮定格撤下。", "", "remarks.py 的 expired", "脚本自己做")

# ───────── remarks.md
c("R1", R + "remarks.md", "2", "- **判「写」**：照改，账本记好⟦…⟧不为绕开它改写 `--read` 或少报碰到的东西。（E、C）",
  "- 判定后面打印着接着怎么做。判「改成题」的，不为绕开它改写 `--read` 或少报碰到的东西。（E、C）",
  f"{RM}:434-473、669-688；{SK}scripts/remarks.py:166-173", "check 现在只打印判定与理由；每种判定后加一行怎么做（写：照改、记账、write --hold；省：照改；"
  "改成题：这一处不改、摆 reading 题），约 5 行。写之前没记账、没核过的，命令已经拒")
c("R2", R + "remarks.md", "3", "  - `--reading` / `--condition`：这句记进账本的读法⟦…⟧脚本拿它和他标过的日子比。\n", "", "check --help 逐项写着；--reading 等指着不存在的键时拒",
  "「会话判的逐天另报一遍」「不给反馈编号说的是这天整体」两点 --help 里没有，补进 --day 的 help")
c("R3", R + "remarks.md", "1", "- 算内部词的：记录编号⟦…⟧不硬塞引号绕过。（N）\n", "- 查到的改写成他的话，不硬塞引号绕过。（N）\n", "internal_words.py:98-138 describe；SKILL.md:229 写着同一张单子",
  "摆题、贴说明、交还都在给他看之前拒，列出是哪个词、改成什么；「硬塞引号」命令查不出，留")
c("R4", R + "remarks.md", "1", "题面（摆题命令）、说明（`write`、`remark`）由命令自己查，查到拒写；⟦…⟧会话里成段的说明，发之前过一遍：",
  "题面、说明、交还那几句由命令自己查。会话里成段的说明，发之前过一遍：", f"{QC}:303-306；{RM}:685-688；{BK}:630-636", "「下一轮开头的说明」是已停用的后台维修那份")
c("R5", R + "remarks.md", "3", "不判写不写，只查形状、贴的地方在不在、有没有内部词。", "", "—", "讲脚本查什么")
c("R6", R + "remarks.md", "3", "他撤了「不对」（页面上再点一次 `wrong`）的不再列，照旧。（C）\n", "", "remarks.py to_revoke", "脚本自己做")
c("R7", R + "remarks.md", "3", "在标注副本、临时轮次目录上试跑带 `--rounds-dir`、`--annotation-dir`、`--mapping`（见 `--help`）。", "", "--help", "同 Q17")

# ───────── resume.md
c("E1", R + "resume.md", "1", "它照磁盘上记的步给结论：⟦…⟧（存下了交还那几句）就是新开。", "照它的结论办。", f"{RC}:324-340、419-539",
  "结论里写着从哪步接、接着跑哪条命令")
c("E2", R + "resume.md", "3", "定格时开轮记号自动去掉（这一轮开着，仍是第 2 步）；⟦…⟧拒了就照开头判断的结论走，不改记录文件。",
  "往回记它拒：照开头判断的结论走，不改记录文件。", f"{RS}:445-547", "—")
c("E3", R + "resume.md", "1", "- **还没到改版，app 却改过或建出来了**（结论末尾点出）：先弄清是谁改的，再往下，不当成这一轮的改版。（A）\n", "", f"{RC}:407-415",
  "结论末尾就打印「先弄清是谁改的」")
c("E4", R + "resume.md", "1", "- **账记了一半**：照脚本的输出补缺的，它说已经是这个值、已有同样一行的跳过：防同一件事记成两行。（O）\n", "", f"{LG}:1593、1679、1783",
  "重记同一样，命令说「已经是…没写」，不会成两行")
c("E5", R + "resume.md", "1", "；别的没有你要做的，等他说「答完了」「先改吧」", "", f"{RC}:332-335", "结论里同一句")
c("E6", R + "resume.md", "1", "已摆上页面的题不重摆（结论里写着这一轮已摆几道）；", "", f"{RC}:328-331", "结论里同一句")

# ───────── agents.md
c("A1", R + "agents.md", "3", "它把「带着」「不带着」记成你判的⟦…⟧交回了却不在要判日子里的。", "", f"{DY}:129-146 逐项打印", "—")
c("A2", R + "agents.md", "1b", "- 要判却没交回的：只为这几天的反馈再备一份材料重派。\n- 要你出读法题的⟦…⟧这几天再走一遍。\n", "", f"{DY}:139-144",
  "读法题那行已说问什么；「要判却没交回的」只列日子，补「：只为这几条反馈重备材料（--feedback）再派」")
c("A3", R + "agents.md", "1", "- 拒写（版本指纹对不上、有认不出的行、同一天交回两次）：一处都没写，重新备材料重派，不手改结果文件。\n", "- 拒写的重新备材料重派，不手改结果文件。\n", "path2_web/annotation/skill_days.py:336-339",
  "写之前拒，说了是哪种；「不手改」命令查不出，留")
c("A4", R + "agents.md", "1", "**交还**：`days.py count <R>`⟦…⟧照它说交还那几句里「你判了几天」那一条。", "", f"{CK}:125-129", "交还前的检查打印同一组数")
c("A5", R + "agents.md", "1", "**他说的为准**：他在页面上点了改判⟦…⟧你判的让位。", "", f"{LG}:1609、1899-1902", "脚本自己让位并打印")
c("A6", R + "agents.md", "1", "照它说的做。说核对员写走了样的，为这份稿重派（新文件名），不手改核对员的结论；这次重派不算重核。",
  "说核对员写走了样的重派，不手改核对员的结论；重派不算重核。", f"{FC} gate", "拒绝的话里有「写走了样，重派」「照它改了再核」；「不手改」命令查不出（critic 试过：手改就放行），留")
c("A7", R + "agents.md", "3", "跑：字段、内部词照样核，不上页面，打印这份稿的指纹。稿改了就重跑这一条写成新稿（同名覆盖），指纹跟着变。", "跑；稿改了就重跑（同名覆盖）。", "—", "讲指纹怎么算")
c("A8", R + "agents.md", "1", "结果放别处，摆题命令不认。", "", f"{FC} gate 第一句", "摆之前拒，说该放哪")
c("A9", R + "agents.md", "3", "它用现在的 app 重跑（一两分钟），打印每条反馈要判几天；没有要判的，这一步就完了。", "", f"{DY}:99-109", "—")

# ───────── digest.md 与事实核对代理
c("D1", R + "digest.md", "2", "- 反馈旁的「写反馈时存下的基准 …」是写反馈那天页面上的段，不是这一版的切法；这一版的切法看并排的「改之前那一版同一次形状的 …」或 `look.py`。（D）\n", "",
  "path2_web/annotation/revision.py:1185", "摘要在那几个字后面直接打印「（那天页面上的段，不是这一版的切法）」，1 行；前几轮同一类错反复出过")
c("D2", ".claude/agents/annotation-fact-check.md", "2", "摘要里「写反馈时存下的基准 …」是写反馈那天页面上的段；「改之前那一版同一次形状的 …」才是这一版的切法。", "", "同 D1", "同 D1：核对员读的是同一份摘要")
c("D3", R + "digest.md", "1", "- 「要重译」一节：⟦…⟧没有就不出这一节。（E2、E）\n", "", "revision.py:1752-1759", "出这一节时标题下就打印怎么办")
c("D4", R + "digest.md", "1", "- 逐行的行首、切法记录那几节只是⟦…⟧由你照 [line-heads.md](line-heads.md) 判。（E）\n", "", "revision.py:1533、1663、1716", "三处各打印「由你判」")
c("D5", R + "digest.md", "3", "它按定格时的标注一次给出定义⟦…⟧正样本冲突候选三节。", "", "摘要自己的各节标题", "—")

# ───────── sentence-landing.md
c("N1", R + "sentence-landing.md", "3", "它打印这句话点名了哪几个特征⟦…⟧某处切法、某条反馈时给）。", "", f"{AT}:31-54 各小节标题自带；--place 在 --help", "—")
c("N2", R + "sentence-landing.md", "1", "- **话里带特征名的，挂哪由它按⟦…⟧也防挂错。（C、F）\n", "", f"{AT}:197", "挂之前必跑，标题写着「按现在的名字逐字配，不用你判」")
c("N3", R + "sentence-landing.md", "1", "- **点名的特征有两处可挂**：⟦…⟧两处的句子都在里面。", "- ", f"{AT}:120", "每个特征标题下打印同一句")
c("N4", R + "sentence-landing.md", "1", "记过之后，`attach.py` 开头会提醒⟦…⟧不再自己判是改口还是补充。（C）\n", "", f"{AT}:193-196", "挂之前打印，写明一律出题问他")
c("N5", R + "sentence-landing.md", "1", "拒写就是凭据不够：不换凭据硬记，问他这天整个该不该买，或请他在页面上放样本。", "拒写就照它说的两条路走，不换凭据硬记。", f"{LG}:1519-1533", "写之前拒，话里就是这两条出路；「换凭据硬记」命令查不出，留")
c("N6", R + "sentence-landing.md", "1", "一样的不另记（打印写明是哪张）；不一样、这句更晚的照记⟦…⟧就以页面为准。", "照打印一句话告诉他。", f"{LG}:1584-1589、1612-1617", "当场打印盖掉了哪张、以哪边为准")
c("N7", R + "sentence-landing.md", "3", "（打印里有拿掉的值、原话、时刻、挂的特征）", "", f"{LG} unsay", "—")

# ───────── market-behavior.md
c("M1", R + "market-behavior.md", "2", "1. **用到它的 pattern 定义、别的特征的定义、mapping 与账本条件行**：⟦…⟧口径改了，跑一次例图考题。", "",
  "path2_web/annotation/feature_checks.py:683-691 现在只打印四节标题", "把每节要问的那句打印在标题下面（约 8 行）：看结果的那一刻就在眼前")

# ───────── writing-app.md(写法错了不报错的,改成写不出来或当场报)
c("W1", R + "writing-app.md", "2", "**除 `node_id` 和 detector 外，其余参数一律按名字传。**⟦…⟧where 却被悄悄丢掉。\n", "", "path2/dag/nodes.py:53-62",
  "NodeSpec 第三个字段起设成只能按名字传（kw_only），写错当场报；全仓没有一处按位置传（已扫）。约 2 行")
c("W2", R + "writing-app.md", "2", "**`min_gap`、`max_gap` 等一律按名字传。**⟦…⟧看不出原因的 `KeyError`。\n", "", "path2/dag/edges.py:53-58、114-116（实跑：TemporalEdge(\"a\",\"b\",1,20) 得到 gap 0～∞）",
  "基类四个内部字段设成只能按名字传，1, 20 就落进 min_gap、max_gap。约 4 行，一处测试按位置写、写法照样对")
c("W3", R + "writing-app.md", "2", "；间隔写反（下限大于上限）不报错，这条边就什么都不拦", "", "path2/dag/edges.py:118-121 TemporalEdge 有这道检查、NegationEdge 没有（实跑不报）", "NegationEdge 加同一道，2 行")
c("W4", R + "writing-app.md", "2", "- `PATTERN_DAG` 和不带参数的 `analyze(df)` 用的是⟦…⟧能在导入时构造成功。\n", "", f"{RC}:187-228 self_check 现在不比",
  "自查加一项：默认值与 yaml 读出来的不一样就报哪几个（约 5 行）")
c("W5", R + "writing-app.md", "2", "（两处的值要一致，见第 8 节）", "", "同 W4", "同 W4")
c("W6", R + "writing-app.md", "2", "**目录名和 `pattern_id` 取同一个词**；`pattern_id` 全仓唯一，撞名会悄悄盖掉另一个。", "", "path2_web/discovery.py:60 直接覆盖",
  "发现时撞名记进 errors（2 行），目录名不同由自查报（2 行）")
c("W7", R + "writing-app.md", "1b", "一条特征都还没对上时 `features` 也要写成空映射 `features: {}`；只写键名、后面留空会被判为有问题。", "", f"{RC}:206-207 自查报 mapping.yaml 有问题", "自查报得出，但自查是会话自己跑的、没人逼：先让交还前的检查带上自查那几项（新检查 K1）")
c("W8", R + "writing-app.md", "1b", "（键指向不存在的 where 时整个 mapping 判为有问题，`compare` 变灰）", "", f"{RC}:206-207", "同 W7")

# ───────── cutoff-chart.md
c("G1", R + "cutoff-chart.md", "3", "- 图里最晚一根就是当天，之后的 K 线一根不画；价格是对数刻度；窗口固定是当天往回同样多根，不随你给的段伸缩。当天不是交易日，它截到之前最近的交易日，输出里写明实际用的那天。（H、D）\n", "",
  "cutoff_chart.py 自己截、自己写明实际那天", "—")
c("G2", R + "cutoff-chart.md", "1", "有一段的终点晚于当天，它报错，整张图都不画。", "", "cutoff_chart.py", "当场报错")


def span(text: str, old: str) -> tuple[int, int]:
    if "⟦…⟧" in old:
        a, b = old.split("⟦…⟧")
        if text.count(a) != 1:
            raise ValueError(f"头出现 {text.count(a)} 次")
        i = text.index(a)
        j = text.find(b, i + len(a))
        if j < 0:
            raise ValueError("找不到尾")
        return i, j + len(b)
    if text.count(old) != 1:
        raise ValueError(f"出现 {text.count(old)} 次")
    i = text.index(old)
    return i, i + len(old)


def compute():
    src = rules.Source(ROOT, BASE)
    texts, rows, taken = {}, [], {}
    for i, f, k, old, new, basis, gate, user in C:
        t = texts.setdefault(f, src.read(f))
        try:
            a, b = span(t, old)
        except ValueError as e:
            print(f"!! {i} {f}: {e}")
            continue
        for x, y, other in taken.get(f, []):
            if a < y and x < b:
                print(f"!! {i} 与 {other} 重叠")
        taken.setdefault(f, []).append((a, b, i))
        line = t.count("\n", 0, a) + 1
        end = t.count("\n", 0, b - 1) + 1
        rows.append(dict(id=i, file=f, kind=k, line=line, end=end, text=t[a:b], saved=rules.chars(t[a:b]) - rules.chars(new),
                         new=new, basis=basis, gate=gate, user=user))
    return rows


if __name__ == "__main__":
    rows = compute()
    if "--table" in sys.argv:
        import phrase_tests
        proof = phrase_tests.proof()
        order = list(dict.fromkeys(r["file"] for r in rows))
        short = lambda x: x.replace(SK + "scripts/", "scripts/").replace("path2_web/annotation/", "").replace("|", "¦")
        for f in order:
            some = [r for r in rows if r["file"] == f]
            print(f"\n### {f.replace(SK, '').replace('references/', '').split('/')[-1]}（{len(some)} 条，省 {sum(r['saved'] for r in some)}）\n\n"
                  "| 编号 | 行 | 类 | 原句（摘） | 依据 | 两关 / 要补什么 | 换成 | 省 | 凭据 |\n|---|---|---|---|---|---|---|---|---|")
            for r in sorted(some, key=lambda r: r["line"]):
                head = " ".join(r["text"].split()).replace("|", "¦")
                head = head if len(head) <= 46 else head[:30] + " … " + head[-12:]
                n = " ".join(r["new"].split()).replace("|", "¦") or "删"
                ln = f"{r['line']}" + (f"-{r['end']}" if r["end"] != r["line"] else "")
                pr = "要新加" if r["kind"] == "2" else proof.get(r["id"], "读")
                u = f"<br>**用户定：{r['user']}**" if r["user"] else ""
                print(f"| {r['id']} | {ln} | {r['kind']} | {head} | {short(r['basis'])} | {short(r['gate'])}{u} | {n} | {r['saved']} | {pr} |")
    else:
        from collections import defaultdict
        by_kind, by_file = defaultdict(int), defaultdict(int)
        for r in rows:
            by_kind[r["kind"]] += r["saved"]; by_file[r["file"].split("/")[-1]] += r["saved"]
        print("条数", len(rows), "合计省", sum(r["saved"] for r in rows))
        print("按类", dict(by_kind)); print("按文件", dict(by_file))
        print("带用户定的标记", [r["id"] for r in rows if r["user"]])
