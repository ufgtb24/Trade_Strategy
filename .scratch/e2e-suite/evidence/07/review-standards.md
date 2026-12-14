# 代码审查：规范一侧（code-review skill，固定点 3019bd4d9ea8d64539288df4d3a1c52306ca26f4，审查到 bf7e820a）

**结论：没有硬性违规。** 这次改的方向符合 test-suite SKILL.md「慢清单」里「按测试查的行为写盯着的路径」那条。after.txt 里的试验也对得上：改 `mapping.yaml`、`configs/path2_web.yaml`、`api.py` 时 56 个单元全挑中，改引擎和 `params.yaml` 时一个都不挑。下面都是可以商量的判断，不是错。

**scripts/e2e_suite_manifest.py**
1. `'path2_apps/*/mapping.yaml'` 把通配写进了 `command` 盯着的路径。SKILL.md「清单格式」只说 `unread` 可以写通配，没说 `command` 可以，现在能用是借了 `glob_re` 没写进文档的行为。现在只有一个 `mapping.yaml`，生成时按实有文件逐个列也行；新加 app 时同步检查会报，重跑脚本就好，和新加 spec 的流程一样。所以这是取舍，不是错。
2. 存在检查 `check()` 用的是 `glob.glob`，挑测试用的是 `glob_re`，同一字段有两套匹配规则：`[...]` 在一边是字符类、在另一边是普通字符，以点开头的目录两边处理也不同。注释却写「git glob 口径」。路径里出现 `[` 时，检查会误报「不存在」。
3. 股票名称表、数据错误登记、app 的 `params.yaml` 都由接口层直接读（`stock_pool.py`、`api.py`）。照 SKILL.md 的字面，「接口层直接读的配置」应该盯。模块说明第 5 条给了理由，算有理由的例外。
4. 「要等下一张碰到……」里的「下一张」是票的行话，脱离票的语境读不懂。「写的是对照与基准 node」里的「对照」，在词表 `path2/GLOSSARY.md:114` 另有所指（同日对照），在 `path2_web/GLOSSARY.md:138` 又指对照窗，容易读错，算 Mysterious Name。

**CLAUDE.md**
「后端盯哪些」现在写在五处：`BACKEND` 常量、模块说明、CLAUDE.md、测试里的字面量、清单注释。以后改一处要跟着改五处，算 Shotgun Surgery。`docs/agents/implementation-tickets.md`「Completion artifacts」规定 CLAUDE.md 只写「行动前需要的规则」。
- 「只改引擎……不挑页面测试，交给全量」该留。没有这句，挑测试脚本退出码为 4 时，会照 skill 的指引去补测试。
- 逐项列路径的那半句可以缩成「改接口层或前端公共部分会挑中全部，见脚本说明第 5 条」。

**tests/test_e2e_suite_manifest.py**
- `UNWATCHED` 只被放进临时目录，没有一条断言用到它。生成器不遍历那些目录，放不放结果都一样。反向断言查的是另一组字面量（`'path2'`、`'configs'` 等）。
- 正向断言 `backend = {...}` 又抄了一份 `mod.BACKEND`，而且是子集检查：`BACKEND` 被改宽了测试照样能过。

**.scratch/e2e-suite/evidence/07/README.md**
- 用的是短哈希 `3019bd4d`、`a8520ad9`。「Completion artifacts」要求「Record identity — a full-length hash or a verification command」。
- 试验依赖 home 目录下 test-suite skill 的 `select_tests.py`，它属于外部输入，没记版本（skill 仓库目前 HEAD 是 `dce5558872b9c730289fb280ff80ea00148a682e`）。
- `trials.sh` 没发现问题，里面没有带变量的 rm。
