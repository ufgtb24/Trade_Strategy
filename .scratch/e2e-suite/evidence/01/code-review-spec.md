# 票 01 独立审查：规格轴

审查对象：`impl/01-isolation` 相对分叉点 `326ab55839ec300aa89cb50328ca76d66b3bdc2a` 的改动（提交 ece284c0、a5f28668、4419aecf）。
由 code-review skill 派出的子代理给出，原文如下。

---

**审查结论（只看是否忠实实现了票和规格）**

整体实现是忠实的。验收里要靠运行证明的那些条，我没有判断。

已核对、没问题的：
- 默认的 `--list` 是 183 例、46 个文件；设 `PATH2_E2E_ALL=1` 后是 229 例、56 个文件，多出来的正好是 B 类 31 例加 D 类 15 例。
- 默认跑的 46 个文件都经 `routeTo` 或 `useBackend` 转到自己的临时后端。e2e 代码里已经找不到 `path2_web.yaml` 或用户端口的残留。`path2_web/`、`src/` 没有改动。
- 我查了 Playwright 1.60 的源码：命令行的 `--grep` / `--grep-invert` 是在配置的 `grepInvert` 之上再叠一层过滤，所以配置注释里「命令行打不开 B、D 类」的说法成立。

**(a) 缺失或只做了一部分**
- 票要求「`ports.ts`、`playwright.config.ts`、`annotateHelpers.ts` 的模块说明写清……B、D 类为什么默认不跑、怎么显式打开」。实际只有 `playwright.config.ts` 写了，另两个文件没提，问题轻微。
- 完成记录还没写。票要求「命令原样写进完成记录」，换了做法也要写明。

**(b) 范围蔓延**
没有实质性的。几处看起来多出来的改动都对应 I6「跑完不留痕……临时目录删掉」：
- 后端改成整个进程组一起关；
- 运行结束后的收尾脚本；
- 浏览器的临时目录放进本次运行的临时目录；
- `miss-detection-walkthrough` 的截图改写进测试结果目录。原来的 `docs/superpowers/e2e_screenshots/` 既没入库也没被忽略，不改的话 git status 会变。

**(c) 看起来做错了的**
- HTML 报告目录放在测试输出目录里面（`test-results/<运行编号>/report`）。用 `--reporter=html` 时，Playwright 1.60 会打印红字 `Configuration Error: HTML reporter output folder clashes with the tests output folder`。实际不会丢测试产物，只是误报；改成与输出目录并列即可。这关系到 I5。
- B 类头注释仍写着「前置 = 后端 + BTMWW fixture 存在」，但显式打开时页面请求只会落到没有服务的地址，又没转给任何后端，注释的前提已经不成立。这与票里「已不成立的前提改掉」那条不符，问题轻微。
