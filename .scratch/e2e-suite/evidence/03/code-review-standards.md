# 票 03 代码审查：Standards 轴

审查对象：`impl/03-e2e-manifest` 自 4fbe5591 以来（审查时分支尖 290d53f0 之前的 732aa244）。子代理原文如下。

I审了 Standards 这一轴：只有一处硬违规（`scripts/e2e_suite_manifest.py` 的函数说明不全），其余都是可商量的代码异味，另有三个文件没发现问题。

## scripts/e2e_suite_manifest.py

**硬违规**：CLAUDE.md「编码规范」要求每个类和函数都说明用途、参数和算法。下面这些带实际逻辑的函数没有 docstring：
- `_spec_testids`（215，把 `^` `*` `$` 换成占位的规则）
- `_src_classes`（243）
- `_src_data_attrs`（256，dataset 驼峰名转 `data-` 加连字符的写法）
- `_src_files`（262，跳过哪些目录）
- `Frontend.defining`（290）
- `specs`（347）
- `write`（471）

已有的 docstring 多数没写参数，例如 `watched` 只讲了 `entry_part`。`_read`、`_kept`、`_pascal`、`unit_name`、`main` 这类一行函数缺说明，算可商量。

**可商量的异味**（都不是硬违规）：
- **Speculative Generality**：
  - `_SRC_SET_ATTR`（86）和 `_SRC_CLASSLIST`（104）在 `path2_web_ui/src` 里一处都匹配不到。
  - `specs`、`generate`、`write`、`check` 的 `root=ROOT` 默认值没人用，所有调用方都显式传了 root。
  - 392 行 `if any(... .endswith('.py') ...): paths.update(BACKEND)` 现在 46 个单元全都命中，这个判断眼下分不出任何单元。不过模块自己定了「宁宽勿窄」，将来有不起后端的 spec 时它才起作用，所以只提一句。
- **Duplicated Code**：
  - `_reached(root, _src_seeds(root, f'{E2E}/{spec}', frontend))` 在 391 和 430 行各算一遍，每个 spec 都重复算。
  - 测试里的 `_units()` 又把 `command` 行解析了一遍（`line.split(None, 3)`），和 `check()` 494–496 行一样。
- **Data Clumps**：`classes, attrs, texts` 三个总是一起出现：232/240 行产出，364–373 行汇总，293 行消费。
- **Feature Envy**（轻微）：375 行 `frontend.hooks.get(h, set())` 直接读对象内部，而另外两种查找都走了 `defining` 和 `selecting` 方法。
- **Mysterious Name 和 Primitive Obsession**：
  - `_kept`（182）看名字不知道留下的是什么。
  - `run`（445）其实是一个 spec 文件名列表。
  - 测试里的 `m = _load()`（23）。
  - `_listed` 返回裸元组，344 行用 `listed[0]`、`listed[1]` 取值。
- **术语**（可商量）：27 和 425 行写「App.vue 按档位和状态渲染整页」。词表里「档位」指显示档位，也就是 detected、qualified、in_hit 这三档深浅（`path2_web/GLOSSARY.md:25`），而这里说的是页面模式，容易混。

**符合规范的地方**：
- 这是给人手动跑的入口脚本，没用 argparse，也没有运行参数需要写在 `main()` 开头。
- 注释和文档都是中文。
- 「训练段」用法对得上 `path2/GLOSSARY.md:124`。

## path2_web_ui/e2e/runSpec.sh

没有问题：没有 `rm`，`"$(dirname "$0")"` 和 `"e2e/$1"` 都加了引号。它和清单 `serial-command` 里都有一段「没装前端依赖就先装」的命令，算轻微重复，不必改。

## .test-suite-e2e

没有问题：所有指令都在 SKILL.md「清单格式」的表里，`weight` 和 `known` 按要求写成 `cmd:<名字>`。

## CLAUDE.md

没有问题：新增内容照 test-suite「慢清单」模板写，开发记录里写明了这样放是用户定的。

## tests/test_e2e_suite_manifest.py

除了上面提到的 `m` 这个名字和重复解析 `command` 行，没有别的问题。模块说明是中文，也写清了用途。

`.claude/rules/` 里按路径生效的规则都不管这次改的文件，没有适用的。
