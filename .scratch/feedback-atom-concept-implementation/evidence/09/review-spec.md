# 票 09 代码审查：需求轴（Spec）

固定点：e557d2a（本票分支与调度分支 annotation-path2 的分叉点）；spec 来源：票 09 与它引用的 `.scratch/feedback-atom-concept/spec.md` 条款。审查子代理的报告原文如下，后面附处理。

---

One genuine spec conflict, one paperwork gap that must be closed before merge, and a few minor unrequested behaviours. Otherwise the implementation matches. (Ran the new unit tests: 101 frontend + 2 backend example tests pass; did not run e2e.)

(c) Implemented but behaviour conflicts with spec

1. D11 「原 note 按换行拆成没有行首的行，往回连出的 `note` 与原来一字不差」 is not always true. On an old record every line already has text, so a regular node button always starts a new empty line — which adds a "\n" to the saved note. The executor's own e2e encodes this: `expect(...).toEqual([false, '追得太高\n', ['today']])` (feedback-lines.spec.ts:310). The only path to attach a node the user didn't originally point out is that new-line path, so converting with any such node always changes the note. The new 6.13 old-spec text and the manual still say unconditionally 「各行连起来的 `note` 与原来一字不差」, so docs and behaviour disagree. Needs a decision: either node buttons on an old record also attach to the cursor line, or D11/6.13 wording gets qualified.

2. Clicking a node already on the current line removes it, even when the line has text. Spec only says 「加到当前行的行首（当前行已写字就另起一行）」 and is silent on removal; some removal is needed, so acceptable, but it is an executor choice to record.

(a) Missing / partial

3. Completion record not yet written (no evidence/09, ticket has no record). Ticket requires 「新上的固定文字（D5）列进完成记录」, the new old-spec text, the D11 delivery note, and which shape a no-head feedback saves as. New fixed labels to list: `lines`, `old nodes`, `dropped`, `leaves shared issue`, `others n`, `text` (renamed from `note`), line numbers.

4. 事件组 is never defined by the spec; the executor's chaining rule (overlap-connected within the same shape) merges a sliding new_plat across a family into one both-open block (shows `…→…`). Ticket 22 must replicate this exactly — should be stated in the record.

(b) Not asked for (minor)

5. Line numbers shown when ≥2 lines.
6. Delete-at-line-end pulling the next line up, and ↑/↓ jumping between lines — editing conveniences not in spec (Backspace-at-start merge is the natural inverse of Shift+Enter, also unspecified).
7. Node buttons disabled until the stock's current app result is loaded. Spec fallback 「空白，自己设日期」 belongs to ticket 11, so this is a reasonable stopgap, but the user can't attach anything meanwhile.
8. Line head sits on a row above the text rather than to its left; still a fair reading of 「每行前面是行首」.

Checked and fine: node buttons list all topology nodes in topology order; block fields from one pure function plus a shared examples file next to the existing shared fixtures, frontend passes every case and backend test covers the adapter; e2e compares saved blocks to that function's output on backend hits and checks reload unchanged; Enter / Shift+Enter / IME handling; D11 text-only edit keeps old shape, `old nodes` row, `dropped` warning, shared-issue leave with others unchanged; GLOSSARY:78 first half matches the spec text verbatim; no `docs/research` in changed files.

---

## 处理

- 1 改了，两头一起：D11 的 e2e 改成照 D11 原意走——光标放进写了字的那一行、点 `old nodes` 里原来点出的 `today` 挂上，存下的 `note` 是 `追得太高`，一字不差（提交 cb2d0fd）。node 按钮照 spec「当前行已写字就另起一行」不改：另起的那一行是用户加的一行（只挂行首、不写字也是一行），各行连起来就是 note，四条不变量照守；D11 说的「一字不差」管的是原 note 拆成行这一步。旧 spec 6.13 与说明书的话改成「原 note 拆成的各行往回连出的 note 与原来一字不差（用户另起的行照加，含 node 按钮在写了字的行下面另起的、只有行首的空行）」。
  - 照 spec「起一行」规则的行为（照守，不另提问题）：一条已经写了字的行，只有「原来点出的」node 能挂到它自己的行首；别的 node 一律在下面另起一行。新写的反馈同样如此（先挂 node 再写字才在同一行；一行清空字后再点 node 就挂在这一行）。完成记录里作为行为写明，归在「未安排人审：行首用起来顺不顺手」之下。
- 2 照做，写进完成记录：再点一次当前行已挂的 node 就拿掉（写了字的行也是）。
- 3 完成记录在合回时写（本证据文件之后）。
- 4 写进完成记录（事件组的连法与默认绑哪组），并点名 22 要照同一份例子文件核。
- 5～8 写进完成记录的「本票自定」：行号、行末 Delete、行首行末 ↑↓ 是编辑一行一行的原话必需的操作（不加的话多行之间只能用鼠标点），行首 Backspace 是 Shift+Enter 的逆操作；按钮在本股 app 结果没到时灰，是 11 的退路上线前的过渡；行首在原话上面一排（窄面板里放左边会把原话挤得太窄）。
