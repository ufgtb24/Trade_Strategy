# 演练前的基线（验收第 3 条）

演练开始前（2026-12-15T09:58:42Z）在主目录记下：

- 真账本 `path2_apps/new_step/mapping.yaml`：sha256 见 `baseline-mapping.sha256`（`048f6651…f41c`，与 11 演练时同值）。
- 真标注 `annotations/`：346 个批次文件的 sha256 见 `baseline-annotations.sha256`；重放出的 `machines` 为 pc 到第 323 批、upc 到第 23 批。
- 演练用的副本（会话临时目录，不进 git）由同一刻拷出：标注副本逐文件哈希与基线一致，账本副本哈希与基线一致。

收尾时比：基线里每个文件都还在、哈希没变；多出来的批次只能是演练期间他在页面上存的（或 26 在主目录轮次里的实测），逐个列出来源。

## 收尾比对（2026-12-15T14:11:44Z，全量测试与页面测试跑完之后）

- 真账本 `path2_apps/new_step/mapping.yaml`：`sha256sum -c baseline-mapping.sha256` → OK（仍是 `048f6651…f41c`）。
- 真标注 `annotations/`：基线里 346 个批次文件全部还在，`sha256sum -c baseline-annotations.sha256` 全过；没有多出来的批次（演练期间他没在页面上存东西）。
- 演练写的只有会话临时目录里的拷贝（run1～run8、探针 probe2、probe2f、probe3）；主目录的轮次目录、真账本、真标注没写过。主目录里本票只改过票文件与问题文件（认领行、Q03、Q04 起草）。
