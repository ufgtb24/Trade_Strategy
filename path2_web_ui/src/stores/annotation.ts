/**
 * 标注的读写与 annotate 下的界面状态:框、词表、选中、侧栏页、合并记录、冲突提示。
 *
 * 读写:
 * - 读 GET /annotations(全部批次重放出的状态);写 POST /annotations/batch,每次一批操作,后端只新增文件。
 * - 界面上的每个动作是一个「意图」:拿到读结果,给出这一批操作(base 取读结果的 revs)。动作一发生,先把
 *   意图套在当前显示的状态上显示出来;真正保存时按顺序一个个送,每个都对着后端刚回来的读结果重算一遍,
 *   所以连着点几下,base 也都是最新的,不会自己和自己记成冲突。
 * - 新对象的编号在动作发生时就取定(显示与保存用同一个编号):机器名取 state.machine,序号从当前显示的
 *   next_seq 往上取。
 * - 保存没通过(后端校验拒绝、标注目录不在等):这一个意图丢掉,原因放进 saveError(界面上一直显示到点 ok;之后的
 *   保存不清掉它,再被拒就整份换成新的原因),并重读一次标注:被拒多半是另一台机器同步来的修改改变了前提,重读后显示的就是后端眼下的状态。
 *   他写的字不跟着丢(用户 2026-12-23 定):存字的那几处用 ifLost 登记怎么放回原处;放不回去的(人已经走开)用 keepWords 留在
 *   lostWords,和原因摆在一起,能复制,点 discard 才收起。新加存字的地方也要登记。
 *
 * 样本与成员框(成员框的规则见 annotate/membership.ts):
 * - point 工具点一根 K 线放样本,归当前 pattern、默认 pos,成员框按推断;同一 pattern 同一天已有样本就是选中它;
 *   放完工具熄灭(工具默认都不亮,点亮一个只用一次)。
 * - 当前样本:这张图上最后一次放下或选中的样本。画框、选中框都不换掉它;选中另一个样本换成它;点空白处、Esc、
 *   换图清掉。它是当前样本期间新画的框(含画完又改了起止的),推断会收的就并进它(只加不踢);换掉时它的成员框
 *   就此冻结,以后补画的框不会并进去。
 * - 手动点进点出(样本页的成员链与 others、框页的 member_of)永远算数:直接改存下的成员框并记 members_edited;
 *   本页还记住点过的,当前样本重算推断时不会把点掉的框又收回来。跨过样本日的框收不进。
 * - 当前 pattern(顶栏 pattern 一格)记在浏览器里,刷新后还在;null 为 unsorted。
 * - 按编号打开样本(openSample):打开它所在的图并选中它,不换当前 pattern。
 * - 样本的 note(saveSampleNote,编辑器在 stores/sampleNote.ts):整个换掉 note 与 lines,行首拨出的切法记录同一批写
 *   (同 saveFeedback 的 cuts);不要求 compare。
 * - 只写切法记录(saveCuts,副图 band 上起的切法记录,stores/bandCut.ts):同 saveFeedback 的 cuts,不碰反馈、样本。
 *
 * 归组与 pattern 页(派生量见 annotate/grouping.ts):
 * - unsorted 页整行 move:同一批改这一行全部样本的 pattern(名字是新的就同一批新建);
 * - pattern 页的 definition:写进这个 pattern(空着就拿掉定义);
 * - 点开的计数(openCount):pattern 页上同时只点开一个数,换当前 pattern 时收起。
 *
 * 合并与拆回(规格 `.scratch/feature-unification/spec.md` 第 6 节;一批改什么、怎么拆回见 annotate/featureMerge.ts):合并是
 * 一批操作(改写涉及的框、原话里主动引用被并特征的字换成留下那个的名字、删掉被并的特征)。还能拆回的合并由后端从标注
 * 文件里认出来(读结果的 merges),刷新、换机器后照样能拆回;拆回再写一批,把特征用原编号放回、框和原话改回去。合并也进
 * 「最近一次」(lastMerge,和删除、退回、改名共用一份,见下),页头撤销那一行 merge … undo 当场撤:被并的特征没有框和属性、
 * 主动引用只在盲看标记里时,后端认不出那一批,只有这一条路能撤。拆回、撤销时被并的特征原来的名字已被别的特征叫着
 * 就不做(unmergeBlocked)。
 *
 * 删空着的特征(deleteFeature,特征页的 delete):只有没有框、属性、定义、主动引用、也没对到 node 的特征能删,一批只删
 * 这一条记录;可撤,撤销放在「最近一次删除」里(见下「删样本与撤销删除」)。拦在页面这一层:对到 node 记在 app 的
 * mapping 里,存储读不到;合并也是一批删掉一个特征(连同定义,盲看标记里的主动引用照旧写着它的名字),存储分不出
 * 这一批是合并还是单独删。
 *
 * 反馈(spec 6.13,在 compare 里作答,侧栏 feedback 页 annotate 下也看得到;面板状态、状态接口在 stores/feedback.ts):
 * - saveFeedback:新建或改一条反馈(都写整条记录;一行一行写的带 lines,note、nodes 由它派生,见
 *   annotate/feedback.ts 的 draftToFeedback)。pattern 取当前 pattern;app_id、app_ver 取这只股票在
 *   compare 下现算的结果(view.linkedRun,app_ver 是单股预览带回的指纹),改的时候也刷新成当前值;
 *   source 恒为 picked。不在 compare、保存条件不满足(annotate/feedback.ts 的 saveProblems)、这只股票还没有
 *   现算结果、要改的那条不是用户的反馈(盲看标记不可改)或不属于当前 pattern(否则 pattern 与 app 出处会混)
 *   时不存,返回 null;
 * - saveFeedback 可带上行首拨出的切法记录(cuts),和反馈在同一批里写:新的一份此刻取编号,两头都回到没动的删掉;
 *   也可带上共享的一行在别处要跟着改的(lineShares,annotate/sharedLines.ts 的 LineShareWrite),同一批里写;
 * - setBlindExits:盲看标记上逐处退出与恢复,只换它的 note_exits(对照窗里点,components/AtomPeek.vue);
 * - toggleDefinitionExit:特征定义里自动匹配上的字逐处退出与恢复,只换这个特征的 definition_exits(定义的只读显示上点,
 *   components/DefinitionField.vue);
 * - deleteFeedback:删一条;盲看标记删不得,什么都不做;切法记录是另一种记录,不跟着删(删反馈不删切法记录),
 *   删的这条行首挂的 node 对得上切法记录时,撤销那一行多一句 annotated cut kept(lastDeletion.cutsKept);
 * - feedbackOf / feedbackOfPattern:取当前显示的(含还没存完的)反馈,图上与侧栏用。
 * - 答「不是」的题带出的作答(source asked)也是他的反馈(annotate/model.ts 的 isOwnFeedback):上面几样照常对它,
 *   saveFeedback 改它时附的话可以不写,来源、题号、答法原样带着;盲看标记另用 isBlindMark 认。
 *
 * 题的作答(答题那一块,stores/questions.ts):saveAnswer 写一条题带出的作答或回答记录,deleteAnswer 撤回它。
 *
 * 删样本与撤销删除(spec 6.14 G4):
 * - deleteSample 可以带上几个框一起删(样本页先问「只服务它的框」要不要一并删,见 annotate/samples.ts 的
 *   boxesOnlyFor);框的删法同 deleteBox,但同一批一起删的框之间不清 attach(对同一个框既删又改,后端按
 *   duplicate_op 整批拒收);
 * - 删框、删样本、删反馈、删特征后记下「最近一次删除」(lastDeletion:删前的值,以及这一批顺带从样本成员里拿掉的框、
 *   顺带拿掉的 attach),界面上一行 deleted … undo。undoDeletion 另写一批:被删的对象用原编号写回原值(base 取
 *   当前 rev,同拆回合并);顺带改过的对象只把拿掉的那一项加回它的当前值,不整值覆盖(删之后的修改不被冲掉)。
 *   再删一次就换成新的;撤过、这次删除没保存成(被拒或保存时已没什么可删)或刷新后消失。
 *
 * 一个特征的主动引用在所有地方一起退回普通文字(侧栏 feedback 页特征组的 `all to text`,原子反馈 spec 第 7 节、
 * `.scratch/feature-unification/spec.md` 第 4、8 节;改哪几处、怎么撤见 annotate/atomToText.ts),或特征改名一次改全
 * (同一 spec 第 6 节;改哪几处见 annotate/featureRename.ts):
 * - atomToText:一批改完用户写的反馈(不分 pattern)、样本与 pattern 定义里这个特征的主动引用(写着现在的名字、照名字历史认到
 *   它的旧名;没接上特征的组只有组上的字),盲看标记照原样;记下「最近一次退回」
 *   (lastToText:改了哪几条记录的哪几行、改前改后的原话),界面上一行 to text … undo;
 * - renameFeature(名字加定义的那一块与侧栏特征组组头的 `rename`,确认在 components/FeatureRename.vue):同一批改特征记录的名字,
 *   并把这几处主动引用它的字换成新名字(可选先把能标的没标旧名标上),盲看标记照原样;记在同一份 lastToText 里(记录带
 *   to、feature),界面上一行 rename … undo;
 * - undoToText 另写一批换回(只换现在还是退回或改名后那样的行;改名的连同特征名改回);
 * - 写着旧名的主动引用一键换成现名(toCurrentName,侧栏特征组组头、特征页的 `to current`;改哪几处见
 *   annotate/featureRename.ts 的 currentNameOps):同一批把能改的记录里照名字历史认到这个特征的旧名换成它现在的名字,
 *   盲看标记照原样;记在同一份 lastToText 里(记录带 to、former),界面上一行 to current … undo;
 * - 「最近一次」只有一份:删除(lastDeletion)、退回与改名(lastToText)、合并(lastMerge)三样里新的一样换掉另外两样;
 *   撤过、点 ok、这次动作没保存成或刷新后消失。
 *
 * 开着的草稿跟着改名(规格 `.scratch/feature-edit-complete/spec.md` 第一节;换哪几处见 annotate/draftRename.ts):
 * - 草稿的宿主(反馈面板 stores/feedback.ts、样本 note stores/sampleNote.ts、pattern 定义 stores/patternDefinition.ts)
 *   在各自的 store 里登记(registerDraftHost,DraftHost);这里不认得它们是谁。
 * - renameFeature 同一下把有没存的改动的草稿里主动引用它的字换成新名字(反馈面板开着就算;样本 note、pattern 定义看各自
 *   的 dirty),没有没存的改动的由宿主按存下的重开。改名立刻生效,之后取消那份草稿也不退(R2:改名改的是特征自己,
 *   不属于某一条反馈;要退用页头撤销那一行的 undo)。
 * - undoToText 撤的是改名时,草稿一起换回;撤别的(退回、换成现名)时没存改动的草稿同样按存下的重开。
 * - 改名这一批没保存成(被拒,或保存时已改不了):草稿换回,免得存草稿时按新名字另建一个特征。撤销那一批没保存成时
 *   草稿不再换过去(存下的原话里写着新名字的照名字历史认到这个特征)。
 * - 改名前报的数把这几份草稿算进去(renameCountsOf,D5);还没有特征记录的说法改名只换草稿里的字(renameUnrecorded,
 *   unrecordedRenameProblem;改名按钮灰不灰看 unrecordedRenameOff;D6、D6b)。
 * - 合并、拆回、`all to text`、换成现名不跟草稿(R1):草稿开着时由界面挡住(stores/openDrafts.ts)。
 *
 * 保存时补建特征记录(规格 `.scratch/feature-unification/spec.md` 第 5 节;哪些名字建、哪些不建见
 * annotate/featureRecords.ts):每次保存,被主动引用、却没有特征记录的说法各建一条只有名字的特征,和那次保存同一批。
 * 编号照「新对象的编号在动作发生时就取定」:commit 时按当前显示的状态算出这一批要补建几个、预留那么多序号(记在
 * reserved 里,不改意图本身,删除、退回的「最近一次」照旧按意图认);显示与保存都跑同一个意图,再在它的操作之后接上
 * 补建(opsOf)。保存时要补建的名字比预留的多(另一台机器同步来了新的),多出的留给下一次保存。
 * 原话编辑器的定义面板里给还没有特征记录的说法写下定义(writeDefinition),那一刻就建出带名字和定义的特征,不等记录保存;
 * 之后保存记录时补建看到已有这个名字,不再另建(规格 `.scratch/def-nearby-gray-disabled/spec.md` 第三节)。
 *
 * 自动匹配开关(同一 spec 第 4 节):`all to text`(atomToText)同一批把这个特征的自动匹配关掉(特征上存 auto_match:
 * false;那个说法还没有特征记录、也没有哪个特征叫过它时,连同关着的开关建一条),撤销时连同开关一起恢复(只重新打开
 * 那次关掉的);reopenAutoMatch 在特征页、侧栏组头上重新打开(同名的几条一起开)。
 *
 * 冲突提示一次:读结果里每条冲突以 later.ref 为准,看过的记在浏览器里,之后不再弹出。
 *
 * 升级时的同名(sameName,D34):这个浏览器第一次读到标注时,数一遍主动引用的字和已有特征同名的(规则见
 * annotate/featureRecords.ts 的 upgradeSameName);有就在页头通知区列出特征名和处数(same_name),点 ok 后记在浏览器里、不再数;一处
 * 都没有时当场记下。换一个浏览器会重新数一次。
 */
import { defineStore } from 'pinia'
import { computed, nextTick, ref, shallowRef } from 'vue'
import { AnnotationSaveError, getAnnotations, postAnnotationBatch } from '../api'
import {
  applyOps, baseOf, boxValue, chartOf, copyAnnLine, copyNoteExits, cutValue, featureByName, featureValue, feedbackValue, findBox,
  findCut, findFeedback, findSample, linesNodes, linesNote, newId, patternValue, sameSampleNote, sampleValue,
  toggleAttr, withDefinitionLines, withSampleNote,
  toggleParent, isAtomPart, isBlindMark, isOwnFeedback, type AnnBodyPart, type AnnBox, type AnnConflict, type AnnCut, type AnnLine,
  type AnnFeature, type AnnFeedback, type AnnKind, type AnnOp, type AnnRead, type AnnSample, type AnnState,
  type NoteContent, type NoteExit, type ParentRow,
} from '../annotate/model'
import { draftToFeedback, saveProblems, type FeedbackDraft } from '../annotate/feedback'
import type { LineShareWrite } from '../annotate/sharedLines'
import type { SharedEscLayer } from '../annotate/escLayers'
import { cutsOfLines } from '../annotate/headCuts'
import { sampleMembers } from '../annotate/membership'
import { bi, type Bi } from '../i18n/tipText'
import { memberIds, precedence } from '../annotate/samples'
import { sampleWindow } from '../annotate/grouping'
import { toTextOps, toTextRecord, undoToTextOps, type ToTextRecord } from '../annotate/atomToText'
import {
  currentNameOps, currentNameRecord, renameBackOps, renameCounts, renameOps, renameProblem, renameRecord, undoBlocked, unlinkedStored,
  type RenameCounts,
} from '../annotate/featureRename'
import {
  draftCounts, renameDraft, renameUnrecordedDraft, revertDraft, unrecordedOff, unrecordedProblem,
  type DraftChange, type DraftText, type UnrecordedProblem,
} from '../annotate/draftRename'
import { mergeOps, mergeRecordOf, mergeRecords, unmergeBlocked, unmergeOps, type MergeRecord } from '../annotate/featureMerge'
import { trimName } from '../annotate/mentions'
import { sameDefinition } from '../annotate/patternDefinition'
import { definitionExitsToggled, type TextSeg } from '../annotate/textMentions'
import {
  autoMatchOps, backfillNames, backfillOps, canDelete, featuresOfWord, nameTakenByOther, toTextWords, upgradeSameName, usedBy,
  wordIsNew, type SameName,
} from '../annotate/featureRecords'
import { useViewStore } from './view'

/** 一个动作:拿到读结果,给出要保存的这一批操作(没什么要改时给空数组)。 */
export type Intent = (r: AnnRead) => AnnOp[]

export type LoadStatus = 'idle' | 'loading' | 'ready' | 'unavailable' | 'load_failed'
/** 侧栏页签;四页 annotate、compare 下都有(components/AnnotationSidebar.vue)。 */
export type SidebarTab = 'selection' | 'features' | 'pattern' | 'feedback'
/** 顶栏的工具;feedback 只在 compare 出现(拖一段日期,对这段里 app 的买点作答,spec 6.13)。 */
export type Tool = 'box' | 'point' | 'feedback'
/** 存反馈、样本的 note 时一起写的一份切法记录(stores/lineDraft.ts 的 cutWrites):id 为 null 是新的一份(编号存时取);
 *  value 为 null 是删掉 id 那份(两头都回到没动)。value 不带编号与股票(股票取这条记录的)。 */
export interface CutWrite { id: string | null; value: Omit<AnnCut, 'id'> | null }

/**
 * 一份开着的草稿的宿主(反馈面板、样本 note、pattern 定义;各自在自己的 store 里经 registerDraftHost 登记),改名时跟着换
 * (见模块说明「开着的草稿跟着改名」):
 * - draft:开着的那份草稿(annotate/draftRename.ts 的 DraftText);没开为 null;
 * - unsaved:有没有没存的改动(反馈面板开着就算;样本 note、pattern 定义看各自的 dirty)。没有的不在这里换:存下的一变,
 *   宿主按存下的重开(给了 reopen 的由这里调它,没给的宿主自己跟);
 * - apply:草稿换成改好的样子(各行、fresh;别的键照旧)。
 */
export interface DraftHost {
  draft: () => DraftText | null
  unsaved: () => boolean
  apply: (change: DraftChange) => void
  reopen?: () => void
}

/** 一条保存被拒的原因:code、后端的原话(message_bi 是它的悬停说明两版;页面自己造的是 unreachable(连不上后端)、gone(写在的那一处不在了)和 save_failed(只有原话)),
 *  以及涉及的样本、框编号(有就带)。 */
export interface SaveProblem { code: string; message: string; message_bi?: Bi | null; sample?: string; box?: string }

/** 没存成、又放不回原处的字:field 是它写在哪一格(界面上照写);at 是哪一处的(股票与日期、题号、特征或 pattern 的名字)。 */
export interface LostWords { field: 'feedback' | 'cut' | 'note' | 'question' | 'definition' | 'feature' | 'attr'; at: string; text: string }
/** 股票与起止写成 at。 */
export const placeOf = (symbol: string, start: string, end = start): string =>
  `${symbol} ${start}${end === start ? '' : ` – ${end}`}`

const UNREACHABLE_TIP = bi('could not reach the backend: check that it is running, then save again', '连不上后端：看看它还开着没有，再存一次')
const GONE_TIP = bi('what this was written on is not there any more: deleted elsewhere, or its own save failed',
  '写在的那一处已经不在了：在别处删掉了，或者它自己那次就没存成')

const ACK_KEY = 'path2_web_ui.annotation.ack_conflicts.v1'
const SAME_NAME_KEY = 'path2_web_ui.annotation.upgrade_same_name_seen.v1'
const PATTERN_KEY = 'path2_web_ui.annotation.current_pattern.v1'

function loadPattern(): string | null {
  try {
    const v = JSON.parse(localStorage.getItem(PATTERN_KEY) ?? 'null')
    return typeof v === 'string' ? v : null
  } catch { return null }
}

function savePattern(p: string | null): void {
  try { localStorage.setItem(PATTERN_KEY, JSON.stringify(p)) } catch { /* 存不了就只在本页记住 */ }
}

function loadAck(): Set<string> {
  try {
    const raw = localStorage.getItem(ACK_KEY)
    const arr = raw ? JSON.parse(raw) : []
    return new Set(Array.isArray(arr) ? arr.filter((x: unknown) => typeof x === 'string') : [])
  } catch { return new Set() }
}

function saveAck(s: Set<string>): void {
  try { localStorage.setItem(ACK_KEY, JSON.stringify([...s])) } catch { /* 存不了就只在本页记住 */ }
}

/** 这个浏览器数过升级时的同名没有(见模块说明)。 */
function sameNameSeen(): boolean {
  try { return localStorage.getItem(SAME_NAME_KEY) === '1' } catch { return false }
}

function markSameNameSeen(): void {
  try { localStorage.setItem(SAME_NAME_KEY, '1') } catch { /* 存不了就只在本页记住 */ }
}

const sameSet = (a: readonly string[], b: readonly string[]) =>
  a.length === b.length && new Set([...a, ...b]).size === a.length

/** 一个样本的改写:找到它就给出这一条操作,找不到(已被删)就什么都不做。 */
function sampleIntent(id: string, change: (s: AnnSample) => AnnSample): Intent {
  return (r) => {
    const hit = findSample(r.state, id)
    if (!hit) return []
    return [{ kind: 'sample', id, base: baseOf(r, 'sample', id), value: sampleValue(hit.chart.symbol, change(hit.sample)) }]
  }
}

/** 当前样本:编号、它当前期间新画的框、本页记住的手动点进点出、这张图的交易日。 */
interface Current { id: string; fresh: ReadonlySet<string>; manual: Record<string, boolean>; days: readonly string[] }

/** 当前样本按推断重算成员框(只加不踢);变了就给出这一条样本操作。r 是已套上这次框改动的读结果。 */
function growCurrent(r: AnnRead, cur: Current): AnnOp[] {
  const hit = findSample(r.state, cur.id)
  if (!hit) return []
  const next = sampleMembers(hit.sample.date, hit.chart.boxes, cur.days,
                             { stored: hit.sample.members, newBoxes: cur.fresh, manual: cur.manual, gap: r.membership.gap })
  if (sameSet(next, hit.sample.members)) return []
  return [{ kind: 'sample', id: cur.id, base: baseOf(r, 'sample', cur.id),
            value: sampleValue(hit.chart.symbol, { ...hit.sample, members: next }) }]
}

/** 一个框的改写:找到它就给出这一条操作,找不到(已被删)就什么都不做。 */
function boxIntent(id: string, change: (b: AnnBox) => AnnBox): Intent {
  return (r) => {
    const hit = findBox(r.state, id)
    if (!hit) return []
    return [{ kind: 'box', id, base: baseOf(r, 'box', id), value: boxValue(hit.chart.symbol, change(hit.box)) }]
  }
}

// ── 删除与撤销 ──

/**
 * 删一个样本和 / 或几个框的那一批操作(在 r 上算;找不到的对象跳过):
 * - 样本(给了的话):删掉;它自己的成员不用清;
 * - 框:删掉;别的样本存下的成员里有它们的,每个样本一条拿掉它们;挂在它们上面、本批不删的框拿掉 attach。
 *   本批一起删的框之间不清 attach:否则对同一个框既删又改,后端按 duplicate_op 整批拒收。
 * 顺序:样本、被删的框、改成员的样本、拿掉 attach 的框。
 */
function deletionOps(r: AnnRead, sampleId: string | null, boxIds: readonly string[]): AnnOp[] {
  const ops: AnnOp[] = []
  if (sampleId && findSample(r.state, sampleId)) {
    ops.push({ kind: 'sample', id: sampleId, base: baseOf(r, 'sample', sampleId), value: null })
  }
  const gone = new Set(boxIds.filter(id => findBox(r.state, id)))
  if (!gone.size) return ops
  for (const c of r.state.charts) {
    if (!c.boxes.some(b => gone.has(b.id))) continue
    for (const b of c.boxes) if (gone.has(b.id)) ops.push({ kind: 'box', id: b.id, base: baseOf(r, 'box', b.id), value: null })
    for (const smp of c.samples) if (smp.id !== sampleId && smp.members.some(m => gone.has(m))) {
      ops.push({ kind: 'sample', id: smp.id, base: baseOf(r, 'sample', smp.id),
                 value: sampleValue(c.symbol, { ...smp, members: smp.members.filter(m => !gone.has(m)) }) })
    }
    for (const o of c.boxes) if (!gone.has(o.id) && o.attach && gone.has(o.attach)) {
      const { attach: _a, ...rest } = o
      ops.push({ kind: 'box', id: o.id, base: baseOf(r, 'box', o.id), value: boxValue(c.symbol, rest) })
    }
  }
  return ops
}

/** 一个特征、框、样本、反馈或切法记录眼下存进文件的值(特征以外的带 symbol);不在(已删、从没有过)为 null。 */
function storedValue(s: AnnState, kind: AnnKind, id: string): Record<string, unknown> | null {
  if (kind === 'feature') { const f = s.features.find(x => x.id === id); return f ? featureValue(f) : null }
  if (kind === 'box') { const h = findBox(s, id); return h ? boxValue(h.chart.symbol, h.box) : null }
  if (kind === 'sample') { const h = findSample(s, id); return h ? sampleValue(h.chart.symbol, h.sample) : null }
  if (kind === 'feedback') { const h = findFeedback(s, id); return h ? feedbackValue(h.chart.symbol, h.feedback) : null }
  if (kind === 'annotated_cut') { const h = findCut(s, id); return h ? cutValue(h.chart.symbol, h.cut) : null }
  return null
}

/** 同一批里一起写的切法记录(CutWrite)换成要写的值:新的一份按 seqs 依次取编号(取走的序号从 seqs 里拿掉),
 *  值带上股票;要删的 value 为 null。 */
function cutOpsFor(symbol: string, cuts: readonly CutWrite[], machine: string,
                   seqs: number[]): { id: string; value: Record<string, unknown> | null }[] {
  return cuts.map((c) => {
    const cid = c.id ?? newId('c', machine, seqs.shift()!)
    return { id: cid, value: c.value ? cutValue(symbol, { ...c.value, id: cid }) : null }
  })
}

/** 切法记录的操作:和眼下存下的一样的不写,要删的已不在的跳过;base 各取各的修改记录。 */
function cutWriteOps(r: AnnRead, cutOps: readonly { id: string; value: Record<string, unknown> | null }[]): AnnOp[] {
  const ops: AnnOp[] = []
  for (const c of cutOps) {
    const now = storedValue(r.state, 'annotated_cut', c.id)
    if (c.value === null ? !now : JSON.stringify(now) === JSON.stringify(c.value)) continue
    ops.push({ kind: 'annotated_cut', id: c.id, base: baseOf(r, 'annotated_cut', c.id), value: c.value })
  }
  return ops
}

/**
 * 最近一次删除(界面上一行 deleted … undo):
 * - removed:被删对象删前的值(带 symbol),第一个是用户点删的那个(样本、框或反馈),其后是一并删的框;
 * - members:这一批顺带从别的样本成员里拿掉的框;attach:顺带拿掉 attach 的框和它原来挂的框;
 * - intent:这次删除的动作本身(保存没成时据它把记录撤掉);
 * - cutsKept:删的是反馈时,它行首挂的 node 对得上的切法记录有几份(删反馈不删它们,撤销那一行写 annotated cut kept)。
 */
export interface LastDeletion {
  removed: { kind: AnnKind; id: string; value: Record<string, any> }[]
  members: { sample: string; box: string }[]
  attach: { box: string; parent: string }[]
  intent: Intent
  cutsKept?: number
}

/**
 * 最近一次原子退回(界面上一行 to text … undo):哪个原子、改了哪几条记录的哪几行(record,撤销照它换回)、这次退回的
 * 动作本身(保存没成时据它把记录撤掉)。
 */
export interface LastToText { record: ToTextRecord; intent: Intent }

/** 最近一次合并(可撤):那次合并的记录(annotate/featureMerge.ts 的 MergeRecord,点的那一刻算的)与保存它的意图。 */
export interface LastMerge { record: MergeRecord; intent: Intent }

/** 由删除那一批操作(在 r 上算出的)和删前的状态,记下删前的值与顺带拿掉的那几项;什么都没删为 null。 */
function deletionRecord(r: AnnRead, ops: readonly AnnOp[], intent: Intent): LastDeletion | null {
  const rec: LastDeletion = { removed: [], members: [], attach: [], intent }
  for (const op of ops) {
    if (op.value === null) {
      const before = storedValue(r.state, op.kind, op.id)
      if (before) rec.removed.push({ kind: op.kind, id: op.id, value: before })
    } else if (op.kind === 'sample') {
      const hit = findSample(r.state, op.id)
      for (const m of hit?.sample.members ?? []) if (!op.value.members.includes(m)) rec.members.push({ sample: op.id, box: m })
    } else if (op.kind === 'box') {
      const hit = findBox(r.state, op.id)
      if (hit?.box.attach && !op.value.attach) rec.attach.push({ box: op.id, parent: hit.box.attach })
    }
  }
  return rec.removed.length ? rec : null
}

/**
 * 亲手标时选了另起新特征的名字(草稿的 fresh,原话编辑器标旧名时选 new 等)里,要存的这份原话里还标着的那些(按 fresh 的
 * 先后;撤销掉的标记不算)。
 */
function freshIn(fresh: readonly string[], lines: readonly { body: readonly AnnBodyPart[] }[] | undefined): string[] {
  const marked = new Set((lines ?? []).flatMap(l => l.body.filter(isAtomPart).map(a => a.atom)))
  return fresh.filter(n => marked.has(n))
}

/**
 * 另起的新特征的写操作(在 r 上算,存反馈、样本 note 时接在那一批前面):made 里每个名字建一条只有名字的特征(编号在动作
 * 发生时取定);保存时已有特征叫这个名字的不建(同名就是同一个特征)。规格 `.scratch/feature-unification/spec.md` 第 6 节
 * 「用户此刻亲手标一个旧名时」选另起:建出来之后写着这个名字的主动引用都按现在的名字算它。
 */
function freshOps(r: AnnRead, made: readonly { name: string; id: string }[]): AnnOp[] {
  return made.filter(m => !r.state.features.some(f => trimName(f.name) === m.name))
    .map(m => ({ kind: 'feature' as const, id: m.id, base: null, value: featureValue({ id: m.id, name: m.name }) }))
}

/** 答一道题的一条记录(题带出的作答或回答记录)。 */
type AnswerRef = { kind: 'feedback' | 'reply'; id: string }

/** 题带出的作答改写时要原样带着的几样:来源、答法、题号、「别的毛病」(后端 store.py「题带出的作答」)。 */
function askedKeys(f: AnnFeedback): Pick<AnnFeedback, 'source' | 'answer' | 'question' | 'other'> {
  const out: Pick<AnnFeedback, 'source' | 'answer' | 'question' | 'other'> = { source: 'asked', answer: f.answer,
                                                                             question: f.question }
  if (f.other) out.other = true
  return out
}

/**
 * 共享的一行在别处跟着改的那几条(在 r 上算,saveFeedback 用):join 给了的改那一处那一行(原话换成 body、带上 issue),
 * 没给的改带这个 issue 的各行(fid 那条除外);一条记录里改了几行合成一条操作,note、nodes 照 lines 重新派生。
 * 已不在、不是用户的反馈(isOwnFeedback)、没有 lines 或没有那一行的跳过;改完和原来一样的不写。
 */
function lineShareOps(r: AnnRead, fid: string, writes: readonly LineShareWrite[]): AnnOp[] {
  const touched = new Map<string, { symbol: string; fb: AnnFeedback }>()
  const take = (id: string) => {
    if (touched.has(id)) return touched.get(id)!
    const hit = id === fid ? null : findFeedback(r.state, id)
    if (!hit || !isOwnFeedback(hit.feedback) || !hit.feedback.lines) return null
    const t = { symbol: hit.chart.symbol, fb: { ...hit.feedback, lines: hit.feedback.lines.map(copyAnnLine) } }
    touched.set(id, t)
    return t
  }
  const put = (t: { fb: AnnFeedback }, k: number, w: LineShareWrite) => {
    const line = t.fb.lines![k]
    if (!line) return
    t.fb.lines![k] = copyAnnLine({ ...line, body: w.body, issue: w.issue })
  }
  for (const w of writes) {
    if (w.join) {
      const t = take(w.join.id)
      if (t) put(t, w.join.line, w)
      continue
    }
    for (const c of r.state.charts) for (const f of c.feedback ?? []) {
      if (f.id === fid || !(f.lines ?? []).some(l => l.issue === w.issue)) continue
      const t = take(f.id)
      if (t) t.fb.lines!.forEach((l, k) => { if (l.issue === w.issue) put(t, k, w) })
    }
  }
  const ops: AnnOp[] = []
  for (const [id, t] of touched) {
    const lines = t.fb.lines!
    const next: AnnFeedback = { ...t.fb, note: linesNote(lines) }
    const nodes = linesNodes(lines)
    if (nodes.length) next.nodes = nodes; else delete next.nodes
    const value = feedbackValue(t.symbol, next)
    const was = findFeedback(r.state, id)!
    if (JSON.stringify(feedbackValue(was.chart.symbol, was.feedback)) === JSON.stringify(value)) continue
    ops.push({ kind: 'feedback', id, base: baseOf(r, 'feedback', id), value })
  }
  return ops
}

/**
 * 撤销一次删除的那一批操作(在 r 上算):
 * - 被删的对象眼下不在就用原编号写回原值,base 取当前 rev(还在的不动:删除没保存成,或别处已放回);删掉的特征,
 *   眼下已有别的特征叫它的名字(删后又标了同样的字、保存时补建了一条,或别的特征改成了这个名字)就不放回,免得两条同名;
 *   写回的样本,成员里眼下已不在这只股票上或越过样本日的框不收回(否则后端拒收整批);
 *   写回的反馈属于某个 issue 且这个 issue 眼下还有别的处时,内容照那些处现在的写;行上带着共享标识的一行同样:
 *   那个共享眼下还有别的处时,那一行的原话照它们现在的写(行首不动);
 * - 顺带拿掉的成员:样本和框都还在、框没越过样本日、眼下不是成员时,加回样本的当前值(一个样本一条,
 *   成员按框的先后排);
 * - 顺带拿掉的 attach:框和原来挂的框都还在、这个框眼下既没 attach 也没 detach 时,加回框的当前值。
 * 删之后对这些对象的别的修改都留着。
 */
function undoOps(r: AnnRead, rec: LastDeletion): AnnOp[] {
  const back: AnnOp[] = rec.removed.filter(x => !storedValue(r.state, x.kind, x.id)
    && !(x.kind === 'feature' && nameTakenByOther(r.state, x.id, x.value.name)))
    .map(x => ({ kind: x.kind, id: x.id, base: baseOf(r, x.kind, x.id), value: structuredClone(x.value) }))
  // 写回的反馈若属于某个 issue:这个 issue 眼下还有别的处时,内容照它们现在的写(删之后可能被 all 改过,
  // 照原值写回会和各处不一致、后端拒收整批);没有别的处就照原值。
  // 四个键(answer、note、nodes、dag)整个照抄、那一处没有的键就删掉:它们正是「带不带 answer」两种形状各自的
  // 规则管的全部键,所以写回的那条和照抄的那处形状一致,那处合规写回的就合规。只抄 note、nodes 不行:
  // 那一处若是以前存下的「带 answer、点了 node、没写 note」,写回的会成「不带 answer 又没有 note」而被拒。
  // 写回的反馈的行上带着共享标识:那个共享眼下还有别的处时,那一行的原话照它们现在的写(同上,删之后可能被
  // all 改过),note 照 lines 重新派生;行首是这一处自己的,不动。
  for (const op of back) if (op.kind === 'feedback' && op.value.lines) {
    const lines: AnnLine[] = op.value.lines
    let changed = false
    lines.forEach((l, k) => {
      if (!l.issue) return
      const now = r.state.charts.flatMap(c => c.feedback ?? []).filter(f => f.id !== op.id && isOwnFeedback(f))
        .flatMap(f => f.lines ?? []).find(x => x.issue === l.issue)
      if (now && JSON.stringify(now.body) !== JSON.stringify(l.body)) {
        lines[k] = copyAnnLine({ ...l, body: now.body })
        changed = true
      }
    })
    if (changed) op.value.note = linesNote(lines)
  }
  for (const op of back) if (op.kind === 'feedback' && op.value.issue) {
    const now = r.state.charts.flatMap(c => c.feedback ?? []).find(f => f.issue === op.value.issue)
    if (!now) continue
    for (const k of ['answer', 'note', 'nodes', 'dag'] as const) {
      if (now[k] === undefined) delete op.value[k]
      else op.value[k] = structuredClone(now[k])
    }
  }
  const after = applyOps(r, back).state
  const boxOn =(symbol: string, id: string) => chartOf(after, symbol)?.boxes.find(b => b.id === id) ?? null
  for (const op of back) if (op.kind === 'sample') {
    op.value.members = op.value.members.filter((m: string) => {
      const b = boxOn(op.value.symbol, m)
      return b && b.end <= op.value.date
    })
  }
  const ops = [...back]
  const adds = new Map<string, string[]>()
  for (const { sample, box } of rec.members) adds.set(sample, [...(adds.get(sample) ?? []), box])
  for (const [sid, ids] of adds) {
    const hit = findSample(after, sid)
    if (!hit) continue
    const put = ids.filter((id, i) => ids.indexOf(id) === i && !hit.sample.members.includes(id)
      && (boxOn(hit.chart.symbol, id)?.end ?? '￿') <= hit.sample.date)
    if (put.length) {
      // 存下的成员按框的先后排(同 sampleMembers):加回的插回它原来的位置
      const byId = new Map(hit.chart.boxes.map(b => [b.id, b]))
      const members = [...hit.sample.members, ...put].sort((a, b) => {
        const x = byId.get(a), y = byId.get(b)
        return x && y ? precedence(x, y) : x ? -1 : y ? 1 : 0
      })
      ops.push({ kind: 'sample', id: sid, base: baseOf(r, 'sample', sid),
                 value: sampleValue(hit.chart.symbol, { ...hit.sample, members }) })
    }
  }
  for (const { box, parent } of rec.attach) {
    const hit = findBox(after, box)
    if (!hit || hit.box.attach || hit.box.detach || !boxOn(hit.chart.symbol, parent)) continue
    ops.push({ kind: 'box', id: box, base: baseOf(r, 'box', box), value: boxValue(hit.chart.symbol, { ...hit.box, attach: parent }) })
  }
  return ops
}

export const useAnnotationStore = defineStore('annotation', () => {
  const server = shallowRef<AnnRead | null>(null)
  const queue = shallowRef<Intent[]>([])
  const status = ref<LoadStatus>('idle')
  const loadError = ref<string | null>(null)
  const saveError = ref<SaveProblem[] | null>(null)
  const lostWords = ref<LostWords[]>([])
  const saving = ref(false)

  const selectedBoxId = ref<string | null>(null)
  const selectedSampleId = ref<string | null>(null)
  const currentSampleId = ref<string | null>(null)                  // 当前样本
  const freshBoxes = ref<ReadonlySet<string>>(new Set())             // 当前样本期间新画的框
  const manual = ref<Record<string, Record<string, boolean>>>({})    // 本页记住的手动点进点出:样本 → 框 → 进 / 出
  const currentPattern = ref<string | null>(loadPattern())           // 顶栏的当前 pattern;null = unsorted
  const openCount = ref<string | null>(null)                         // pattern 页上点开的计数(grouping.ts 的 countId)
  const tab = ref<SidebarTab>('selection')
  // 顶栏的工具:默认都不亮(图上拖动是平移),点亮一个只用一次,见 components/annotateGestures.ts
  const tool = ref<Tool | null>(null)
  /** 各个面板的 Esc 逐层退里「亮着的工具」那一层(annotate/escLayers.ts) */
  const toolEscLayer: SharedEscLayer = { layer: 'tool', held: () => tool.value !== null, exit: () => { tool.value = null } }
  const renaming = ref(false)                      // 选中框的 feature 一行处在「换特征」状态
  const nameFocus = ref(0)                         // 每加一次,侧栏把光标放进起名框
  const pendingMerge = ref<{ from: string; into: string } | null>(null)
  const daysBySymbol = shallowRef<Record<string, string[]>>({})   // 打开过的图的交易日(算框套框的长短)
  const ack = ref<Set<string>>(loadAck())
  const lastDeletion = shallowRef<LastDeletion | null>(null)       // 最近一次删除(可撤),见模块说明
  const lastToText = shallowRef<LastToText | null>(null)           // 最近一次退回或特征改名(可撤),见模块说明
  const lastMerge = shallowRef<LastMerge | null>(null)             // 最近一次合并(可撤),见模块说明
  const sameName = shallowRef<SameName[] | null>(null)               // 升级时的同名(没有或看过为 null),见模块说明
  /** 每个意图预留的补建序号(commit 时取定;保存完拿掉),见模块说明「保存时补建特征记录」 */
  const reserved = new Map<Intent, number[]>()
  /** 存字的动作没存成时怎么把字放回去(ifLost 登记;存成了、放回了就拿掉) */
  const putBacks = new Map<Intent, { key: string; kept: () => boolean; back: () => void }>()
  /** 登记了的草稿宿主(见 DraftHost) */
  const draftHosts: DraftHost[] = []
  /** 还没保存完的改名:意图 → 那次改名的记录(这一批没保存成时草稿换回,见模块说明「开着的草稿跟着改名」) */
  const pendingRenames = new Map<Intent, ToTextRecord>()

  /** 一个意图在读结果 r 上的这一批:意图给的操作,后面接上补建(用它预留的序号);意图没什么要改时为空。 */
  function opsOf(it: Intent, r: AnnRead): AnnOp[] {
    const ops = it(r)
    return ops.length ? [...ops, ...backfillOps(r, ops, reserved.get(it) ?? [])] : ops
  }

  /** 当前显示的读结果:后端的读结果,再套上还没保存完的动作。 */
  const view = computed<AnnRead | null>(() => {
    if (!server.value) return null
    let r = server.value
    for (const it of queue.value) r = applyOps(r, opsOf(it, r))
    return r
  })
  const state = computed(() => view.value?.state ?? null)
  /** 还能拆回的合并(后端从标注文件里认出的),按合并的先后。 */
  const merges = computed<MergeRecord[]>(() => (server.value ? mergeRecords(server.value) : []))
  const machine = computed(() => server.value?.state.machine ?? null)

  const featureById = computed(() => new Map((state.value?.features ?? []).map(f => [f.id, f])))
  function nameOf(fid: string | null): string | null {
    return fid ? featureById.value.get(fid)?.name ?? fid : null
  }
  /** 词的定义(还没写为空串):特征名、属性名的悬停只放它。 */
  function definitionOf(fid: string): string {
    return featureById.value.get(fid)?.definition ?? ''
  }

  const selectedBox = computed(() => (selectedBoxId.value && state.value ? findBox(state.value, selectedBoxId.value) : null))
  const selectedSample = computed(() =>
    (selectedSampleId.value && state.value ? findSample(state.value, selectedSampleId.value) : null))
  const currentSample = computed(() =>
    (currentSampleId.value && state.value ? findSample(state.value, currentSampleId.value) : null))
  /** 成员框推断的默认值(后端读路由带出,和参照实现同一处设定)。 */
  const membership = computed(() => server.value?.membership ?? null)
  /** compare 对照的容差(后端 path2_web/annotation/match.py 唯一设定,读路由带出)。 */
  const match = computed(() => server.value?.match ?? null)

  /** 还没看过的冲突(每条以 later.ref 为准)。 */
  const newConflicts = computed<AnnConflict[]>(() =>
    (server.value?.conflicts ?? []).filter(c => !ack.value.has(c.later.ref)))
  const fingerprint = computed(() => server.value?.fingerprint ?? null)

  async function load(): Promise<void> {
    status.value = 'loading'
    try {
      server.value = await getAnnotations()
      status.value = 'ready'
      loadError.value = null
      if (sameName.value === null && !sameNameSeen()) {
        const list = upgradeSameName(server.value.state)
        if (list.length) sameName.value = list
        else markSameNameSeen()
      }
      if (currentPattern.value !== null && !server.value.state.patterns.some(p => p.name === currentPattern.value)) {
        setCurrentPattern(null)
      }
    } catch (e: any) {
      status.value = e?.status === 503 ? 'unavailable' : 'load_failed'
      loadError.value = String(e?.message ?? e)
    }
  }

  async function pump(): Promise<void> {
    if (saving.value) return
    saving.value = true
    try {
      while (queue.value.length && server.value) {
        const it = queue.value[0]
        const ops = opsOf(it, server.value)
        // 这次删除、退回保存时已没什么可改(别处已删掉、改掉):不留可撤的记录
        if (!ops.length && lastDeletion.value?.intent === it) lastDeletion.value = null
        if (!ops.length && lastToText.value?.intent === it) lastToText.value = null
        if (!ops.length && lastMerge.value?.intent === it) lastMerge.value = null
        const renamed = pendingRenames.get(it)
        pendingRenames.delete(it)
        let failed = !ops.length                                                    // 改名保存时已改不了也算没保存成
        try {
          if (ops.length) {
            server.value = await postAnnotationBatch(ops)
            if (status.value === 'unavailable') { status.value = 'ready'; loadError.value = null }
          }
        } catch (e: any) {
          failed = true
          if (lastDeletion.value?.intent === it) lastDeletion.value = null     // 删除没保存成:没什么可撤
          if (lastToText.value?.intent === it) lastToText.value = null         // 退回没保存成:没什么可撤
          if (lastMerge.value?.intent === it) lastMerge.value = null           // 合并没保存成:没什么可撤
          saveError.value = e instanceof AnnotationSaveError ? e.reasons
            : e instanceof TypeError ? [{ code: 'unreachable', message: e.message, message_bi: UNREACHABLE_TIP }]      // fetch 送不到时抛它
            : [{ code: 'save_failed', message: String(e?.message ?? e) }]
          if (e?.status === 503) status.value = 'unavailable'
          else if (e?.status === 400) await reread()
        }
        reserved.delete(it)
        queue.value = queue.value.slice(1)
        // 改名没保存成:草稿换回(这一批拿出队列之后再换,没存改动的草稿才按真正存下的重开)
        if (renamed && failed) followDrafts(d => revertDraft(d, renamed))
        const lost = putBacks.get(it)
        putBacks.delete(it)
        if (lost && failed && !queue.value.some(x => putBacks.get(x)?.key === lost.key)) {
          if (ops.length) lost.back()
          else if (!lost.kept()) {
            saveError.value ??= [{ code: 'gone', message: GONE_TIP.zh, message_bi: GONE_TIP }]
            lost.back()
          }
        }
      }
    } finally {
      saving.value = false
    }
  }

  /** 保存被拒后重读一次:显示后端眼下的状态(比如另一台机器同步来的修改)。读不到就留着原来的。 */
  async function reread(): Promise<void> {
    try { server.value = await getAnnotations() } catch { /* 读不到:留着原来的读结果 */ }
  }

  /** 记下一个动作:马上显示,按顺序保存。这一批要补建特征记录的,此刻按当前显示的状态预留序号(接在这一批自己的编号
   *  之后)。 */
  function commit(it: Intent): void {
    const r = view.value
    if (!server.value || !r) return
    const ops = it(r)
    const n = backfillNames(r, ops).length
    if (n) {
      const start = applyOps(r, ops).next_seq
      reserved.set(it, Array.from({ length: n }, (_, i) => start + i))
    }
    queue.value = [...queue.value, it]
    void pump()
  }

  /**
   * 刚提交的那个动作没存成时照 back 把字放回去(放不回的给 keepWords)。紧跟在提交它的那一句后面调。
   * - key:写的是哪一处。后面还排着同一处更新的一次时,这一次的不放回:新的那次是接着它写的,放回来会盖掉。
   * - kept:轮到保存时没什么可改的,字是不是已经在存下的里面;不在(那一处在别处被删了之类)也算没存成。
   */
  function ifLost(key: string, kept: () => boolean, back: () => void): void {
    const it = queue.value.at(-1)
    if (it) putBacks.set(it, { key, kept, back })
  }
  /** 放不回原处的字留在 lostWords;没写字的不留,cut 只拨了日期的也留一条,好知道是哪一处要重拨。 */
  function keepWords(field: LostWords['field'], at: string, text: string): void {
    if (text.trim() || field === 'cut') lostWords.value = [...lostWords.value, { field, at, text }]
  }
  /** 看过没存成的原因:连同留着的字一起收起。 */
  function ackSaveError(): void {
    saveError.value = null
    lostWords.value = []
  }

  /** 看过升级时的同名提示:收起,记在浏览器里不再数。 */
  function ackSameName(): void {
    sameName.value = null
    markSameNameSeen()
  }

  /** 等全部动作保存完(测试与换图前用)。 */
  async function flushed(): Promise<void> {
    while (saving.value || queue.value.length) await new Promise(r => setTimeout(r, 10))
  }

  /** 从当前显示的 next_seq 往上取 n 个新序号。 */
  function takeSeqs(n: number): number[] {
    const start = view.value?.next_seq ?? 1
    return Array.from({ length: n }, (_, i) => start + i)
  }

  /** 按名字找词;没有就新起一个(编号此刻取定)。返回词编号和要新建的词(已有时为 null)。 */
  function wordFor(name: string): { id: string; create: AnnFeature | null } {
    const hit = state.value ? featureByName(state.value, name) : null
    if (hit) return { id: hit.id, create: null }
    const id = newId('w', machine.value!, takeSeqs(1)[0])
    return { id, create: { id, name: name.trim() } }
  }

  /** 新词还不在读结果里时,给出新建它的操作(同一批里先建词、再让框用它)。 */
  function createIfMissing(r: AnnRead, create: AnnFeature | null): AnnOp[] {
    return create && !r.state.features.some(f => f.id === create.id)
      ? [{ kind: 'feature', id: create.id, base: null, value: featureValue(create) }] : []
  }

  /** 改框的同一批里先建它要用的新词;框已经不在了就什么都不做,不留下一个没人用的词。 */
  const withWord = (create: AnnFeature | null, box: Intent): Intent => (r) => {
    const ops = box(r)
    return ops.length ? [...createIfMissing(r, create), ...ops] : []
  }

  // ── 框 ──

  /**
   * 这张图上的当前样本(没有为 null)。drawn:这次新画的框,记进「当前样本期间新画的框」;改起止时不给。
   * 返回的是此刻的快照,意图保存时照它重算。
   */
  function currentOn(symbol: string, drawn: string | null): Current | null {
    const cur = currentSample.value
    if (!cur || cur.chart.symbol !== symbol) return null
    if (drawn) freshBoxes.value = new Set([...freshBoxes.value, drawn])
    return { id: cur.sample.id, fresh: freshBoxes.value, manual: { ...(manual.value[cur.sample.id] ?? {}) },
             days: daysBySymbol.value[symbol] ?? [] }
  }

  /** 一次框的改写,连同当前样本按推断重算出的成员框(同一批)。 */
  function withCurrent(ops: (r: AnnRead) => AnnOp[], cur: Current | null): Intent {
    return (r) => {
      const first = ops(r)
      return cur && first.length ? [...first, ...growCurrent(applyOps(r, first), cur)] : first
    }
  }

  /** 画一个新框;feature 给了就直接带这个特征(在特征轨上拖出来的)。新框被选中;推断会收它的话并进当前样本。 */
  function createBox(symbol: string, start: string, end: string, feature: string | null): string | null {
    if (!machine.value) return null
    const [seq] = takeSeqs(1)
    const id = newId('b', machine.value, seq)
    const box: AnnBox = { id, feature, start, end }
    commit(withCurrent(() => [{ kind: 'box', id, base: null, value: boxValue(symbol, box) }], currentOn(symbol, id)))
    selectBox(id)
    renaming.value = false
    if (!feature) nameFocus.value++
    return id
  }

  /**
   * 改框的起止。当前样本期间新画的框改完进了推断范围,也并进当前样本;别的框不并(只有新画的框会自动并进,
   * 手动点掉的旧框不会因为拖了一下又被收回来)。越过样本日的限制由拖动时的界面守,保存时后端再查。
   */
  function resizeBox(id: string, start: string, end: string): void {
    const hit = state.value ? findBox(state.value, id) : null
    const cur = hit ? currentOn(hit.chart.symbol, null) : null
    commit(withCurrent(boxIntent(id, b => ({ ...b, start, end })), cur))
  }

  /** 删框:同一批把它从样本的成员里拿掉,把挂在它上面的 attach 也拿掉(后端不许成员框指向不存在的框)。可撤。 */
  function deleteBox(id: string): void {
    commitDeletion((r) => deletionOps(r, null, [id]))
    if (selectedBoxId.value === id) selectBox(null)
  }

  const boxNow = (id: string): AnnBox | null => (state.value ? findBox(state.value, id)?.box ?? null : null)
  /** 这个框在哪(股票与起止),没存成的字照它写是哪一处的。 */
  function boxPlace(id: string): string {
    const hit = state.value ? findBox(state.value, id) : null
    return hit ? placeOf(hit.chart.symbol, hit.box.start, hit.box.end) : ''
  }

  /** 给框定特征:选已有的词(给编号),或输入一个名字(有同名的就用它,没有就新起)。 */
  function setBoxFeature(boxId: string, pick: { id: string } | { name: string }): void {
    if ('name' in pick && !pick.name.trim()) return
    const { id: fid, create } = 'id' in pick ? { id: pick.id, create: null } : wordFor(pick.name)
    const at = boxPlace(boxId)
    commit(withWord(create, boxIntent(boxId, b => ({ ...b, feature: fid }))))
    if ('name' in pick) ifLost(`box-feature:${boxId}`, () => boxNow(boxId)?.feature === fid, () => keepWords('feature', at, pick.name))
    renaming.value = false
  }

  function setBoxNote(boxId: string, note: string): void {
    commit(boxIntent(boxId, b => {
      const next = { ...b }
      if (note.trim()) next.note = note
      else delete next.note
      return next
    }))
    const at = boxPlace(boxId)
    ifLost(`box:${boxId}`, () => !!boxNow(boxId), () => keepWords('note', at, note))
  }

  /** 属性三态:点 true / false;已按下的再点一下回到 null。 */
  function setAttr(boxId: string, fid: string, clicked: boolean): void {
    commit(boxIntent(boxId, b => ({ ...b, attrs: toggleAttr(b.attrs, fid, clicked) })))
  }

  /** 挂一条新属性(词表里的词;没有就新起),先判成 true。 */
  function addAttr(boxId: string, name: string): void {
    if (!name.trim()) return
    const w = wordFor(name), at = boxPlace(boxId)
    commit(withWord(w.create, boxIntent(boxId, b => (b.attrs && w.id in b.attrs ? b : { ...b, attrs: { ...(b.attrs ?? {}), [w.id]: true } }))))
    ifLost(`box-attr:${boxId}:${w.id}`, () => w.id in (boxNow(boxId)?.attrs ?? {}), () => keepWords('attr', at, name))
  }

  /** 点 parent 一行的 ∩(detach / attach,规则见 annotate/model.ts 的 parentRow)。 */
  function toggleBoxParent(boxId: string, row: ParentRow): void {
    commit(boxIntent(boxId, b => toggleParent(b, row)))
  }

  // ── 样本与成员框 ──

  /**
   * point 工具点在某天:同一张图上当前 pattern 这天已有样本就选中它,否则放一个新样本(pos,成员框按推断)。
   * 两种都会让它成为当前样本,并熄灭工具(point 只用一次)。返回样本编号。
   */
  function placeSample(symbol: string, date: string): string | null {
    tool.value = null
    if (!machine.value || !state.value) return null
    const pattern = currentPattern.value
    const same = chartOf(state.value, symbol)?.samples.find(x => x.date === date && x.pattern === pattern)
    if (same) { selectSample(same.id); return same.id }
    const id = newId('s', machine.value, takeSeqs(1)[0])
    const days = daysBySymbol.value[symbol] ?? []
    commit((r) => {
      const chart = chartOf(r.state, symbol)
      const otherDates = (chart?.samples ?? []).filter(x => x.pattern === pattern).map(x => x.date)
      const members = sampleMembers(date, chart?.boxes ?? [], days, { otherDates, gap: r.membership.gap })
      return [{ kind: 'sample', id, base: null,
                value: sampleValue(symbol, { id, date, pattern, judgment: 'pos', members }) }]
    })
    selectSample(id)
    return id
  }

  /** 手动把框收进样本或拿掉(永远算数,记 members_edited);跨过样本日的框收不进。 */
  function toggleMember(sampleId: string, boxId: string): void {
    const hit = state.value ? findSample(state.value, sampleId) : null
    const box = hit?.chart.boxes.find(b => b.id === boxId)
    if (!hit || !box) return
    const on = memberIds(hit.sample, hit.chart).has(boxId)
    if (!on && box.end > hit.sample.date) return
    manual.value = { ...manual.value, [sampleId]: { ...(manual.value[sampleId] ?? {}), [boxId]: !on } }
    const days = daysBySymbol.value[hit.chart.symbol] ?? []
    commit((r) => {
      const h = findSample(r.state, sampleId)
      if (!h) return []
      const members = sampleMembers(h.sample.date, h.chart.boxes, days,
                                    { stored: h.sample.members, manual: { [boxId]: !on }, gap: r.membership.gap })
      return sampleIntent(sampleId, x => ({ ...x, members, members_edited: true }))(r)
    })
  }

  function setJudgment(sampleId: string, judgment: AnnSample['judgment']): void {
    commit(sampleIntent(sampleId, x => ({ ...x, judgment })))
  }

  /**
   * 存一个样本的 note(正样本 note 的编辑器,stores/sampleNote.ts;负样本同一格):整个换掉 note 与 lines 两个键。
   * 换法见 annotate/model.ts 的 withSampleNote(新写法 note 由 lines 派生)。cuts 是同一批里一起写的切法记录(见 CutWrite,同 saveFeedback 的 cuts:新的一份
   * 编号此刻取定,和存下的一样的不写,要删的已不在的跳过)。和存下的一样、又没有切法记录要写时不写。
   * 不要求 compare:只改字、标原子、整行挑来在 annotate 下照样存得了;切法记录只在有这只股票的现算结果时才会有。
   * 返回存没存(样本找不到、还没读到标注时不存)。
   */
  function saveSampleNote(sampleId: string, content: NoteContent, cuts: readonly CutWrite[] = [],
                          fresh: readonly string[] = []): boolean {
    const hit = state.value ? findSample(state.value, sampleId) : null
    if (!machine.value || !hit) return false
    const symbol = hit.chart.symbol
    const names = freshIn(fresh, content.lines)
    const seqs = takeSeqs(cuts.filter(c => c.id === null && c.value).length + names.length)
    const made = names.map((name, k) => ({ name, id: newId('w', machine.value!, seqs[seqs.length - names.length + k]) }))
    const cutOps = cutOpsFor(symbol, cuts, machine.value, seqs.slice(0, seqs.length - names.length))
    const write = sampleIntent(sampleId, x => withSampleNote(x, content))
    commit((r) => {
      const h = findSample(r.state, sampleId)
      if (!h) return []
      const ops = [...(sameSampleNote(h.chart.symbol, h.sample, content) ? [] : write(r)), ...cutWriteOps(r, cutOps)]
      return ops.length ? [...freshOps(r, made), ...ops] : []
    })
    return true
  }

  /**
   * 只写切法记录(副图 band 上起的切法记录,stores/bandCut.ts):cuts 同 saveFeedback 的 cuts(新的一份编号此刻取定,
   * 和存下的一样的不写,要删的已不在的跳过),不碰反馈、样本。返回存没存(还没读到标注时不存)。
   */
  function saveCuts(symbol: string, cuts: readonly CutWrite[]): boolean {
    if (!machine.value || !state.value) return false
    const cutOps = cutOpsFor(symbol, cuts, machine.value, takeSeqs(cuts.filter(c => c.id === null && c.value).length))
    commit(r => cutWriteOps(r, cutOps))
    return true
  }

  /** pattern 名还不在读结果里时,给出新建它的操作(同一批里先建 pattern、再让样本用它)。 */
  function patternIfMissing(r: AnnRead, name: string | null): AnnOp[] {
    return name !== null && !r.state.patterns.some(p => p.name === name)
      ? [{ kind: 'pattern', id: name, base: null, value: { name } }] : []
  }

  /** 改样本的 pattern(null = unsorted);名字是新的就同一批新建这个 pattern。 */
  function setSamplePattern(sampleId: string, name: string | null): void {
    moveSamples([sampleId], name)
  }

  /** 把几个样本(unsorted 页的一整行)挪进一个 pattern(null = unsorted):同一批改它们的 pattern;
   *  名字是新的就同一批新建这个 pattern。 */
  function moveSamples(ids: readonly string[], name: string | null): void {
    const p = name === null ? null : name.trim()
    if (p === '' || !ids.length) return
    commit((r) => {
      const ops: AnnOp[] = []
      for (const id of ids) ops.push(...sampleIntent(id, x => ({ ...x, pattern: p }))(r))
      return ops.length ? [...patternIfMissing(r, p), ...ops] : []
    })
  }

  /**
   * pattern 的定义(pattern 页的 definition,stores/patternDefinition.ts;规格 `.scratch/feature-unification/spec.md` 第 3 节):
   * 这几行换进这个 pattern(annotate/model.ts 的 withDefinitionLines:纯文字由各行连出,有原子或退出才另存 definition_lines,
   * 连出空串就拿掉定义),其余字段(flags)照旧;和存下的一样时不写。行里标了一个还没有特征的说法时,同一批补建(commit 的
   * 补建读 definition_lines)。fresh 是亲手标旧名时选了另起新特征的名字,同一批先建(只建那时还标着、又没有特征叫它的)。
   * pattern 不在时不写。
   */
  function savePatternDefinition(name: string, lines: readonly { body: readonly AnnBodyPart[] }[],
                                 fresh: readonly string[] = []): void {
    if (!machine.value) return
    const names = freshIn(fresh, lines)
    const seqs = takeSeqs(names.length)
    const made = names.map((n, k) => ({ name: n, id: newId('w', machine.value!, seqs[k]) }))
    commit((r) => {
      const p = r.state.patterns.find(x => x.name === name)
      if (!p || sameDefinition(p, lines)) return []
      return [...freshOps(r, made),
              { kind: 'pattern', id: name, base: baseOf(r, 'pattern', name), value: patternValue(withDefinitionLines(p, lines)) }]
    })
  }

  /**
   * 删样本;boxIds 给了就同一批把这几个框也删掉(样本页问过「只服务它的框」要不要一并删),删法同 deleteBox,
   * 一起删的框之间不清 attach。没给的框留在图上。可撤。
   */
  function deleteSample(sampleId: string, boxIds: readonly string[] = []): void {
    const ids = [...boxIds]
    commitDeletion((r) => deletionOps(r, sampleId, ids))
    if (selectedBoxId.value && ids.includes(selectedBoxId.value)) selectBox(null)
    if (selectedSampleId.value === sampleId) selectedSampleId.value = null
    if (currentSampleId.value === sampleId) makeCurrent(null)
  }

  /** 顶栏换当前 pattern(新放的样本归它);名字是新的就新建这个 pattern。 */
  function setCurrentPattern(name: string | null): void {
    const p = name === null ? null : name.trim()
    if (p === '') return
    if (p !== null && state.value && !state.value.patterns.some(x => x.name === p)) commit(r => patternIfMissing(r, p))
    if (currentPattern.value !== p) openCount.value = null
    currentPattern.value = p
    savePattern(p)
  }

  // ── 反馈 ──

  /**
   * 存一条反馈:draft.id 给了是改那一条(整条重写,同编号),没给是新建(编号此刻取定)。返回编号;不存时返回 null
   * (不在 compare、保存条件不满足、这只股票还没有现算结果、要改的那条找不到 / 不是用户的反馈 / 不属于当前
   * pattern、还没有当前 pattern)。
   * 拖竖带的边改起止时(stores/feedback.ts 的 resize)draft 的 target 是 range、不带 family_start、带按当前版重取的
   * reference,整条重写后原来的 family_start 与 reference 随之换掉。改反馈的 note、nodes、issue 时 draft 带着它存下的
   * reference(原样,不重算;没存过的不补)。
   * 记录和原来一模一样(连 app_ver 也没变)时不写。
   * draft.issue 是这一处要带的 issue 值(没有即不带)。others 是同一批里一起改的别的处(同一个 issue 的其余成员,
   * 可在别的股票上):它们的 note、nodes、issue、note_exits(旧形状 note 上的退出)换成这一处的,记录上以前存下的 answer、dag 一并拿掉(和这一处
   * 一样改写成不带这两个键的形状),其余字段(日期、app_ver 等)保持原值,各用各的
   * 修改记录作 base。后端要求带同一个 issue 值的各处内容相同,所以必须和这一处放在同一批里;保存时已不在、
   * 不是用户的反馈、不属于当前 pattern 的成员跳过。
   * cuts 是同一批里一起写的切法记录(见 CutWrite):新的一份编号此刻取定;保存时已和存下的一样的不写,要删的
   * 已不在的跳过;base 各取各的修改记录。
   * lineShares 是共享的一行在别处要跟着改的(行一级的共享,规则见 annotate/sharedLines.ts):只换那几行的原话与共享标识,
   * note、nodes 照 lines 重新派生,行首与其余键不动;别处可在别的股票、别的 pattern 上(后端按 issue 值校验、不分
   * pattern)。保存时已不在、不是用户的反馈、没有那一行的跳过。
   */
  function saveFeedback(draft: FeedbackDraft & { id?: string }, others: readonly string[] = [],
                        cuts: readonly CutWrite[] = [], lineShares: readonly LineShareWrite[] = [],
                        fresh: readonly string[] = []): string | null {
    // 改的是题带出的作答(答「不是」的那条):附的话可以不写,来源、题号、答法原样带着(后端 store.py「题带出的作答」)
    const asked = draft.id && state.value ? findFeedback(state.value, draft.id)?.feedback ?? null : null
    const keepAsked = asked?.source === 'asked' ? asked : null
    if (!machine.value || !state.value || saveProblems(draft, !!draft.id, !!keepAsked).length) return null
    const v = useViewStore()
    const run = v.comparing && v.symbol === draft.symbol && v.linkedRun?.symbol === draft.symbol ? v.linkedRun : null
    const appVer = run?.scan.app_ver
    if (!run || !appVer) return null
    let id = draft.id ?? null
    const pattern = currentPattern.value
    if (pattern === null) return null
    if (id) {
      const old = findFeedback(state.value, id)
      if (!old || old.chart.symbol !== draft.symbol || !isOwnFeedback(old.feedback)
          || old.feedback.pattern !== pattern) return null
    }
    const names = freshIn(fresh, draft.lines)
    const seqs = takeSeqs((id ? 0 : 1) + cuts.filter(c => c.id === null && c.value).length + names.length)
    const made = names.map((name, k) => ({ name, id: newId('w', machine.value!, seqs[seqs.length - names.length + k]) }))
    seqs.splice(seqs.length - names.length)
    if (!id) id = newId('f', machine.value, seqs.shift()!)
    const fid = id
    const cutOps = cutOpsFor(draft.symbol, cuts, machine.value, seqs)
    const fb = draftToFeedback(draft, { id: fid, pattern, app_id: run.app, app_ver: appVer })
    if (keepAsked) Object.assign(fb, askedKeys(keepAsked))
    const value = feedbackValue(draft.symbol, fb)
    const editing = !!draft.id
    commit((r) => {
      const hit = findFeedback(r.state, fid)
      if (editing && (!hit || !isOwnFeedback(hit.feedback))) return []      // 保存前已被删(或换成了盲看标记)
      const ops: AnnOp[] = []
      if (!hit || JSON.stringify(feedbackValue(hit.chart.symbol, hit.feedback)) !== JSON.stringify(value)) {
        ops.push({ kind: 'feedback', id: fid, base: baseOf(r, 'feedback', fid), value })
      }
      for (const oid of others) {
        const o = oid === fid ? null : findFeedback(r.state, oid)
        // 一行一行写的(新形状)不带顶层 issue,不跟着旧 issue 一起改
        if (!o || !isOwnFeedback(o.feedback) || o.feedback.pattern !== pattern || o.feedback.lines) continue
        const { note: _n, nodes: _s, dag: _d, issue: _i, answer: _a, note_exits: _x, ...rest } = o.feedback
        const next: AnnFeedback = { ...rest, ...(o.feedback.source === 'asked' ? askedKeys(o.feedback) : {}) }
        if (fb.note) next.note = fb.note
        if (fb.nodes?.length) next.nodes = [...fb.nodes]
        if (fb.issue) next.issue = fb.issue
        if (fb.note_exits?.length) next.note_exits = fb.note_exits
        const v2 = feedbackValue(o.chart.symbol, next)
        if (JSON.stringify(feedbackValue(o.chart.symbol, o.feedback)) !== JSON.stringify(v2)) {
          ops.push({ kind: 'feedback', id: oid, base: baseOf(r, 'feedback', oid), value: v2 })
        }
      }
      ops.push(...lineShareOps(r, fid, lineShares))
      ops.push(...cutWriteOps(r, cutOps))
      return ops.length ? [...freshOps(r, made), ...ops] : []
    })
    return fid
  }

  /**
   * 盲看标记 id 上文字之外的退出换成 exits(规格 `.scratch/feature-unification/spec.md` 第 3 节:盲看标记创建后不能改,
   * 只有 note_exits 能增删,原话 note、lines 和其余各键一个字不动;后端 blind_immutable 只放行它)。exits 为空就去掉这个
   * 键(不写空清单)。不是盲看标记、找不到、和现在一样时不写。对照窗里逐处退出与恢复用(components/AtomPeek.vue)。
   */
  function setBlindExits(id: string, exits: readonly NoteExit[]): void {
    commit((r) => {
      const hit = findFeedback(r.state, id)
      if (!hit || !isBlindMark(hit.feedback)) return []
      const { note_exits: _x, ...rest } = hit.feedback
      const next: AnnFeedback = exits.length ? { ...rest, note_exits: copyNoteExits(exits) } : rest
      const value = feedbackValue(hit.chart.symbol, next)
      if (JSON.stringify(feedbackValue(hit.chart.symbol, hit.feedback)) === JSON.stringify(value)) return []
      return [{ kind: 'feedback', id, base: baseOf(r, 'feedback', id), value }]
    })
  }

  /**
   * 写一道题的作答(答题那一块,stores/questions.ts;格式见后端 store.py「题带出的作答」「回答记录」):题带出的作答
   * (kind feedback,source 为 asked)或回答记录(kind reply)。值由调用方照编号拼好(make 给出存进操作的值,反馈带
   * symbol);返回编号,没读到标注、没有机器名时为 null。一道题只留一个作答由后端把关(question_answered):另一台机器先答了
   * 的,这一批被拒,原因进 saveError、重读标注。
   * marked 是附的话里亲手标成特征的字:还没有特征叫它的,同一批先建一个只有名字的(附的话只存字,标记不存,之后照名字认)。
   * 改答案时 old 是这道题现有的记录:同一种的第一条原地改(编号不变),其余的同一批删掉;没有同一种的才新取编号。
   */
  function saveAnswer(kind: 'feedback' | 'reply', make: (id: string) => Record<string, unknown>,
                      old: readonly AnswerRef[] = [], marked: readonly string[] = []): string | null {
    if (!machine.value || !state.value) return null
    const [seq, ...rest] = takeSeqs(1 + marked.length)
    const id = old.find(x => x.kind === kind)?.id ?? newId(kind === 'feedback' ? 'f' : 'r', machine.value, seq)
    swapAnswers(old, [{ kind, id, value: make(id) }], namesWithIds(marked, rest))
    return id
  }
  const namesWithIds = (names: readonly string[], seqs: readonly number[]) =>
    names.map((name, k) => ({ name, id: newId('w', machine.value!, seqs[k]) }))

  /** 几道题一起答:一批里写几条回答记录(值由 makes 各自照编号拼好;marked 同 saveAnswer),返回各条编号;没读到标注、没有机器名时为 null。 */
  function saveReplies(makes: readonly ((id: string) => Record<string, unknown>)[], marked: readonly string[] = []): string[] | null {
    if (!machine.value || !state.value || !makes.length) return null
    const seqs = takeSeqs(makes.length + marked.length)
    const put = makes.map((make, i) => {
      const id = newId('r', machine.value!, seqs[i])
      return { kind: 'reply' as const, id, value: make(id) }
    })
    swapAnswers([], put, namesWithIds(marked, seqs.slice(makes.length)))
    return put.map(x => x.id)
  }

  /** 一批里把作答 drop 换成 put:put 里的照值写下(编号已在的原地改、删过的写回来),drop 里其余还在的删掉。made 是同一批先建的
   *  特征(已有特征叫这个名字的不建)。 */
  function swapAnswers(drop: readonly AnswerRef[], put: readonly (AnswerRef & { value: Record<string, unknown> })[],
                       made: readonly { name: string; id: string }[] = []): void {
    commit((r) => {
      const there = (x: AnswerRef) => (x.kind === 'feedback' ? !!findFeedback(r.state, x.id)
        : (r.state.replies ?? []).some(y => y.id === x.id))
      const gone = drop.filter(x => !put.some(p => p.kind === x.kind && p.id === x.id) && there(x))
      return [...freshOps(r, made), ...gone.map(x => ({ kind: x.kind, id: x.id, base: baseOf(r, x.kind, x.id), value: null })),
              ...put.map(x => ({ kind: x.kind, id: x.id, base: baseOf(r, x.kind, x.id), value: x.value }))]
    })
  }

  /** 删掉一道题的作答(一条记录);已经不在了就什么都不做。 */
  function deleteAnswer(kind: 'feedback' | 'reply', id: string): void { swapAnswers([{ kind, id }], []) }

  /** 删一条反馈;不是用户的反馈的(盲看标记、答「是」的作答)删不得,什么都不做。可撤。切法记录不跟着删:这条行首挂的 node
   *  对得上的(同一只股票、这条反馈的 app,annotate/headCuts.ts 的 cutsOfLines;反馈这一处不是一天)有几份记进
   *  lastDeletion.cutsKept。 */
  function deleteFeedback(id: string): void {
    const hit = state.value ? findFeedback(state.value, id) : null
    const kept = hit?.feedback.lines
      ? cutsOfLines((hit.chart.annotated_cuts ?? []).filter(c => c.app_id === hit.feedback.app_id), hit.feedback.lines,
                    null).length : 0
    commitDeletion((r) => {
      const h = findFeedback(r.state, id)
      return h && isOwnFeedback(h.feedback)
        ? [{ kind: 'feedback', id, base: baseOf(r, 'feedback', id), value: null }] : []
    })
    const rec = lastDeletion.value
    if (kept && rec?.removed[0]?.kind === 'feedback' && rec.removed[0].id === id) lastDeletion.value = { ...rec, cutsKept: kept }
  }

  // ── 删除的撤销 ──

  /** 记下一次删除:按当前显示的状态记下删前的值(换掉上一次的记录),再照常保存。显示的状态里没什么可删就不记。 */
  function commitDeletion(it: Intent): void {
    const r = view.value
    if (!r) return
    const rec = deletionRecord(r, it(r), it)
    if (rec) { lastDeletion.value = rec; lastToText.value = null; lastMerge.value = null }
    commit(it)
  }

  /** 撤销最近一次删除(规则见 undoOps);撤过就不能再撤。 */
  function undoDeletion(): void {
    const rec = lastDeletion.value
    if (!rec) return
    lastDeletion.value = null
    commit((r) => undoOps(r, rec))
  }

  // ── 一个特征的主动引用在所有地方一起退回普通文字;特征改名 ──

  /**
   * 侧栏一个特征组的 `all to text`(规格 `.scratch/feature-unification/spec.md` 第 4、8 节):这个特征的主动引用在用户自己
   * 挑的反馈(不分 pattern)、样本与 pattern 定义里一起退回普通文字,同一批把它的自动匹配关掉,一批存完;盲看标记照原样。
   * @param atom 组上的名字(撤销那一行显示它);组没接上特征(fids 为空)时也是要退回的主动引用的字
   * @param fids 组指的特征(同名的几条);给了时退回的是主动引用了它们的各种字(现在的名字、照名字历史认到的旧名,
   *   annotate/featureRecords.ts 的 toTextWords),关的是它们的开关;没给时按 atom 这个字认(featuresOfWord)。
   * 只有自动匹配、没有主动引用的特征,这一批只关开关。没接上特征、也没有哪个特征叫过这个字时(新版第一次保存之前),
   * 连同关着的开关建一条(编号此刻取定)。记下这次关掉的特征(本来开着的、新建的),撤销时只重新打开它们。可撤
   * (lastToText,换掉上一次删除的记录)。既没有可退的、也没有可关的时不做事。
   */
  function atomToText(atom: string, fids: readonly string[] = []): void {
    const r = view.value
    if (!r || !machine.value) return
    const words = toTextWords(r, atom, fids)
    const done = toTextRecord(r.state, atom, words)
    const linkedIn = (rr: AnnRead) => (fids.length ? rr.state.features.filter(f => fids.includes(f.id)) : featuresOfWord(rr, atom))
    const linked = linkedIn(r)
    const turnOff = linked.filter(f => f.auto_match !== false).map(f => f.id)
    if (!done.places.length && !turnOff.length) return
    const created = done.places.length && !linked.length && wordIsNew(r, atom) ? newId('w', machine.value, takeSeqs(1)[0]) : null
    const record: ToTextRecord = { ...done, auto: created ? [created] : turnOff }
    const it: Intent = (rr) => {
      const ops = toTextOps(rr, words)
      if (!ops.length && !fids.length) return []
      const now = linkedIn(rr)
      if (now.length) return [...ops, ...autoMatchOps(rr, now.map(f => f.id), false)]
      if (!ops.length || !created || !wordIsNew(rr, atom)) return ops
      return [...ops, { kind: 'feature', id: created, base: null,
                        value: featureValue({ id: created, name: atom, auto_match: false }) }]
    }
    lastToText.value = { record, intent: it }
    lastDeletion.value = null
    lastMerge.value = null
    commit(it)
  }

  /** 重新打开特征 fid 的自动匹配,同名的几条一起开(annotate/featureRecords.ts 的 autoMatchOps)。特征页、侧栏组头的
   *  `auto_match: false` 点了走这里。已经开着时不写。 */
  function reopenAutoMatch(fid: string): void {
    commit(r => autoMatchOps(r, [fid], true))
  }

  /** 撤销最近一次退回或改名(规则见 annotate/atomToText.ts 的 undoToTextOps),退回时关掉的自动匹配一起重新打开,改名的
   *  特征名一起改回(annotate/featureRename.ts 的 renameBackOps);撤过就不能再撤。改名之后原来的名字已被别的特征叫着时
   *  (undoBlocked:撤了就有两个同名的特征)不撤,保存时再判一次。开着的草稿跟着换回(撤的是改名时;见模块说明
   *  「开着的草稿跟着改名」)。 */
  function undoToText(): void {
    const rec = lastToText.value
    if (!rec || (state.value && undoBlocked(state.value, rec.record))) return
    lastToText.value = null
    const renamed = rec.record.to !== undefined && !rec.record.former
    followDrafts(renamed ? d => revertDraft(d, rec.record) : null, () => commit(r =>
      (undoBlocked(r.state, rec.record) ? []
        : [...undoToTextOps(r, rec.record), ...autoMatchOps(r, rec.record.auto ?? [], true), ...renameBackOps(r, rec.record)])))
  }

  /** 这只股票上某个 pattern(缺省为当前 pattern)的反馈,按(start、end、编号);含盲看标记,看 source 分。 */
  function feedbackOf(symbol: string | null, pattern: string | null = currentPattern.value): AnnFeedback[] {
    if (!state.value || pattern === null) return []
    return (chartOf(state.value, symbol)?.feedback ?? []).filter(f => f.pattern === pattern)
  }

  /** 某个 pattern(缺省为当前 pattern)跨股票的全部反馈,按股票、再按(start、end、编号);含盲看标记。 */
  function feedbackOfPattern(pattern: string | null = currentPattern.value): { symbol: string; feedback: AnnFeedback }[] {
    if (!state.value || pattern === null) return []
    return state.value.charts.flatMap(c => (c.feedback ?? []).filter(f => f.pattern === pattern)
      .map(feedback => ({ symbol: c.symbol, feedback })))
  }

  // ── 词表 ──

  /**
   * 特征改名一次改全(规格 `.scratch/feature-unification/spec.md` 第 6 节;改哪几处见 annotate/featureRename.ts):同一批改特征
   * 记录的名字(框和属性按编号指着它,跟着显示新名),并把用户写的反馈(不分 pattern)、样本与 pattern 定义里主动引用它的
   * 字换成新名字(pattern 定义的纯文字跟着变);markFirst 为真时同一批先把那里没标、写着现在名字的几处标上,跟着换。盲看标记、
   * 特征定义、框的 note 不动。
   * 可撤,和退回、删除共用同一份「最近一次」(lastToText,记录里带 to、feature)。开着的草稿同一下跟着换(见模块说明
   * 「开着的草稿跟着改名」)。
   * 返回 ok(改了,或和原来一样什么都不做)、empty(去掉首尾空白后为空)、name_taken(别的特征现在叫它:改成已有的名字是
   * 合并,这里拦住)。保存时按当时的读结果再判一次,那时不能改了就整批不写、不留可撤的记录。
   */
  function renameFeature(fid: string, name: string, markFirst = false): 'ok' | 'empty' | 'name_taken' {
    const r = view.value
    if (!r) return 'ok'
    const problem = renameProblem(r.state, fid, name)
    if (problem === 'empty' || problem === 'name_taken') return problem
    const record = renameRecord(r, fid, name, markFirst)
    if (!record) return 'ok'
    const it: Intent = rr => renameOps(rr, fid, name, markFirst)
    lastToText.value = { record, intent: it }
    lastDeletion.value = null
    lastMerge.value = null
    pendingRenames.set(it, record)
    followDrafts(d => renameDraft(d, r, fid, record), () => commit(it))
    return 'ok'
  }

  // ── 开着的草稿跟着改名(见模块说明) ──

  /** 登记一份草稿的宿主(见 DraftHost);返回撤下它的函数。 */
  function registerDraftHost(h: DraftHost): () => void {
    draftHosts.push(h)
    return () => { const i = draftHosts.indexOf(h); if (i >= 0) draftHosts.splice(i, 1) }
  }
  /** 开着的各份草稿(登记了的宿主交来的;不含切法记录面板,它没有主动引用);unsaved 为真时只要有没存的改动的。 */
  function draftTexts(unsaved = false): DraftText[] {
    return draftHosts.flatMap((h) => {
      const d = h.draft()
      return d && (!unsaved || h.unsaved()) ? [d] : []
    })
  }
  /**
   * 开着的各份草稿跟着换:有没存的改动的照 change 换成的样子换(change 为 null 时不换),没有的由宿主按存下的重开(reopen)。
   * 先记下谁有没存的改动、算好换成什么,再 commitFirst(commit 这一批:重开要看它之后存下的),再换。
   */
  function followDrafts(change: ((d: DraftText) => DraftChange) | null, commitFirst?: () => void): void {
    const plan = draftHosts.map((h) => {
      const d = h.draft()
      const unsaved = !!d && h.unsaved()
      return { h, open: !!d, unsaved, change: d && unsaved && change ? change(d) : null }
    })
    commitFirst?.()
    for (const p of plan) {
      if (!p.open) continue
      if (!p.unsaved) p.h.reopen?.()
      else if (p.change?.changed) p.h.apply(p.change)
    }
  }

  /**
   * 改名前报的数(annotate/featureRename.ts 的 renameCounts),把开着、有没存的改动的草稿算进去(规格
   * `.scratch/feature-edit-complete/spec.md` D5;草稿里怎么数见 annotate/draftRename.ts 的 draftCounts):草稿对着一条存下的
   * 记录时,那条记录整个按草稿里的数(不两头都算)。
   */
  function renameCountsOf(fid: string, markFirst: boolean): RenameCounts {
    const r = view.value
    if (!r) return { feedback: 0, samples: 0, pattern_definition: 0, blind_kept: 0, unmarked: 0, fixed: 0, markable: 0 }
    const open = draftTexts(true)
    const drafted = new Set(open.flatMap(d => (d.record ? [`${d.record.kind}:${d.record.id}`] : [])))
    const out = renameCounts(r, fid, markFirst, drafted)
    const add = draftCounts(open, r, fid, markFirst)
    return { ...out, feedback: out.feedback + add.feedback, samples: out.samples + add.samples,
             pattern_definition: out.pattern_definition + add.pattern_definition, unmarked: out.unmarked + add.unmarked,
             markable: out.markable + add.markable }
  }

  /** 给还没有特征记录的说法 name 改名成 typed 行不行(annotate/draftRename.ts 的 UnrecordedProblem);行为 null。 */
  function unrecordedRenameProblem(name: string, typed: string): UnrecordedProblem | null {
    const r = view.value
    return r ? unrecordedProblem(r, draftTexts(), name, typed, unlinkedStored(r, name)) : 'absent'
  }
  /** 不看新名字就知道给还没有特征记录的说法 name 改不了名的原因(annotate/draftRename.ts 的 unrecordedOff;改名按钮据此
   *  灰不灰);能改为 null。 */
  function unrecordedRenameOff(name: string): Exclude<UnrecordedProblem, 'empty' | 'same'> | null {
    const r = view.value
    return r ? unrecordedOff(r, draftTexts(), name, unlinkedStored(r, name)) : 'absent'
  }
  /**
   * 给还没有特征记录的说法改名(规格 `.scratch/feature-edit-complete/spec.md` D6):只换开着的草稿里写着 name、又没接上
   * 任何特征的主动引用(annotate/draftRename.ts 的 renameUnrecordedDraft),不写标注、不建特征记录,不进「最近一次」
   * (没有可撤的;要改回就再改一次)。新名字是别的特征现在的名字时,这几处就算到那个特征上。存那份草稿时照常补建
   * 新名字的特征。返回 ok,或改不了的原因(unrecordedRenameProblem)。
   */
  function renameUnrecorded(name: string, typed: string): UnrecordedProblem | 'ok' {
    const problem = unrecordedRenameProblem(name, typed)
    const r = view.value
    if (problem || !r) return problem ?? 'absent'
    const to = trimName(typed)
    for (const h of draftHosts) {
      const d = h.draft()
      const c = d ? renameUnrecordedDraft(d, r, name, to) : null
      if (c?.changed) h.apply(c)
    }
    return 'ok'
  }

  /**
   * 写着旧名的主动引用一键换成现名(侧栏特征组组头、特征页的 `to current`;规格 `.scratch/feature-unification/spec.md` 第 6 节、
   * D14;换哪几处见 annotate/featureRename.ts 的 currentNameOps):同一批把能改的记录里照名字历史认到 fid 的旧名换成它现在的
   * 名字,盲看标记照原样。可撤,和退回、改名同一份「最近一次」(lastToText,记录带 to、former)。一处可换的都没有时不做事。
   */
  function toCurrentName(fid: string): void {
    const r = view.value
    const record = r ? currentNameRecord(r, fid) : null
    if (!record) return
    const it: Intent = rr => currentNameOps(rr, fid)
    lastToText.value = { record, intent: it }
    lastDeletion.value = null
    lastMerge.value = null
    commit(it)
  }

  /**
   * 删一个空着的特征(规格 `.scratch/feature-unification/spec.md` 第 5 节;空着的判法见 annotate/featureRecords.ts 的
   * canDelete,mapped 是 mapping 里写了的特征编号,mappedFeatures 的结果,用点的那一刻的)。框、属性、定义、主动引用
   * 在动作时和保存时各按当时的读结果判一次:保存时已不空(重读后另一台机器同步来了框、属性、定义或主动引用)就什么都
   * 不写,也不留可撤的记录。可撤,和别的删除、退回共用同一份「最近一次」(lastDeletion)。选好的合并(pendingMerge)
   * 用到它时一起清掉。
   */
  function deleteFeature(fid: string, mapped: ReadonlySet<string> | null): void {
    const pm = pendingMerge.value
    if (pm && (pm.from === fid || pm.into === fid)) pendingMerge.value = null
    commitDeletion((r) => {
      const u = usedBy(r, mapped).get(fid)
      return u && canDelete(u) ? [{ kind: 'feature', id: fid, base: baseOf(r, 'feature', fid), value: null }] : []
    })
  }

  /**
   * 把 from 并进 into(一批改什么见 annotate/featureMerge.ts 的 mergeOps):同一批改写涉及的框、把原话里主动引用 from 的字
   * 换成 into 的名字、删掉 from(后端据这一批认出合并,拆回时用)。记进「最近一次」(lastMerge,换掉上一次删除、退回或
   * 改名的记录),页头撤销那一行可撤。两个不都在、或是同一个时不做事。
   */
  function applyMerge(from: string, into: string): void {
    const r = view.value
    const record = r ? mergeRecordOf(r, from, into) : null
    if (!r || !record) return
    pendingMerge.value = null
    const it: Intent = rr => mergeOps(rr, from, into)
    lastMerge.value = { record, intent: it }
    lastDeletion.value = null
    lastToText.value = null
    commit(it)
  }

  /** 拆回读结果里的第 i 条合并(annotate/featureMerge.ts 的 unmergeOps:特征放回、框和原话改回)。被并的特征原来的名字
   *  已被别的特征叫着时不做(unmergeBlocked),保存时再判一次。最近一次合并就是它时,那一行一起收掉。 */
  function unmerge(i: number): void {
    const rec = merges.value[i]
    if (!rec || (state.value && unmergeBlocked(state.value, rec))) return
    if (lastMerge.value?.record.from.id === rec.from.id) lastMerge.value = null
    commit(r => unmergeOps(r, rec))
  }

  /** 撤销最近一次合并(同拆回,用点 merge 那一刻记下的记录);撤过就不能再撤。unmergeBlocked 时不撤。 */
  function undoMerge(): void {
    const rec = lastMerge.value
    if (!rec || (state.value && unmergeBlocked(state.value, rec.record))) return
    lastMerge.value = null
    commit(r => unmergeOps(r, rec.record))
  }

  // ── 选中、提示 ──

  /** 选中一个框(null:只取消选中框)。当前样本不换。 */
  function selectBox(id: string | null): void {
    selectedBoxId.value = id
    renaming.value = false
    if (id) {
      selectedSampleId.value = null
      tab.value = 'selection'
    }
  }

  /** 换当前样本:旧的就此冻结(以后新画的框不再并进它),新的从此刻起记「期间新画的框」。 */
  function makeCurrent(id: string | null): void {
    if (currentSampleId.value === id) return
    currentSampleId.value = id
    freshBoxes.value = new Set()
  }

  /** 选中一个样本,它成为当前样本。keepTab:侧栏留在当前页(从 pattern 页打开样本时),否则翻到 selection。 */
  function selectSample(id: string | null, opts: { keepTab?: boolean } = {}): void {
    selectedSampleId.value = id
    selectedBoxId.value = null
    renaming.value = false
    if (id) {
      if (!opts.keepTab) tab.value = 'selection'
      makeCurrent(id)
    }
  }

  /**
   * 按编号找样本,打开它所在的图(图窗停在样本的跨度上)并选中它;找不到返回 false。
   * 样本链接(stores/directLinks.ts)和 pattern 页的样本卡都走这一处。keepTab 同 selectSample。
   */
  async function openSample(id: string, opts: { keepTab?: boolean } = {}): Promise<boolean> {
    const hit = state.value ? findSample(state.value, id) : null
    if (!hit) return false
    useViewStore().openSymbol(hit.chart.symbol, sampleWindow(hit))
    await nextTick()               // 换图会清掉选中(KlineChart 的 symbol 监听),等它跑完再选中
    selectSample(id, opts)
    return true
  }

  /** 点空白处、Esc、换图:什么都不选,当前样本也清掉(冻结)。 */
  function clearSelection(): void {
    selectBox(null)
    selectedSampleId.value = null
    makeCurrent(null)
  }

  function ackConflicts(): void {
    const next = new Set(ack.value)
    for (const c of server.value?.conflicts ?? []) next.add(c.later.ref)
    ack.value = next
    saveAck(next)
  }

  /** 点工具按钮(或按快捷键):亮着就熄,没亮就点亮它(另一个随之熄灭)。 */
  function toggleTool(t: Tool): void {
    tool.value = tool.value === t ? null : t
  }

  function setDays(symbol: string, days: string[]): void {
    daysBySymbol.value = { ...daysBySymbol.value, [symbol]: days }
  }

  /** 改特征定义(随时能改,页面不拦释义意思不改、单条不改字,由会话下一轮的变化求差报出):去掉首尾空白后
   *  和现在的一样就不写;空着就拿掉定义;其余字段照旧。 */
  function editDefinition(fid: string, text: string): void {
    const t = text.trim()
    commit((r) => {
      const f = r.state.features.find(x => x.id === fid)
      if (!f || (f.definition ?? '') === t) return []
      return [{ kind: 'feature', id: fid, base: baseOf(r, 'feature', fid), value: featureValue({ ...f, definition: t || undefined }) }]
    })
    const name = nameOf(fid) ?? ''
    ifLost(`feature:${fid}`, () => featureById.value.has(fid), () => keepWords('definition', name, t))
  }

  /**
   * 原话编辑器的定义面板里写下、改下一处引用的定义(components/DefinitionPanel.vue;规格
   * `.scratch/def-nearby-gray-disabled/spec.md` 第三节),和这条记录存不存无关:
   * - fid 给了:改这个特征的定义,同 editDefinition;
   * - fid 为 null(这几个字 name 还没有特征记录,annotate/featureRecords.ts 的 definitionTarget):去掉首尾空白后不空,就建一个
   *   叫 name、带这份定义的特征(编号此刻取定);空着什么都不做(只标了名字的照旧等保存时补建)。保存时已有特征现在叫这个
   *   名字(这期间保存记录时补建了它,或别处同步来了)就不另建,写到其中没写定义的那条上;都写了定义的不改,这次不写。
   */
  function writeDefinition(name: string, fid: string | null, text: string): void {
    if (fid) { editDefinition(fid, text); return }
    const t = text.trim()
    if (!t || !machine.value) return
    const id = newId('w', machine.value, takeSeqs(1)[0])
    commit((r) => {
      const same = r.state.features.filter(f => trimName(f.name) === name)
      if (!same.length) return [{ kind: 'feature', id, base: null, value: featureValue({ id, name, definition: t }) }]
      const f = same.find(x => !x.definition?.trim())
      return f ? [{ kind: 'feature', id: f.id, base: baseOf(r, 'feature', f.id), value: featureValue({ ...f, definition: t }) }] : []
    })
    ifLost(`feature:${id}`, () => !!state.value?.features.some(f => trimName(f.name) === name && f.definition === t),
           () => keepWords('definition', name, t))
  }

  /** features 页新建一个特征(components/FeatureNew.vue):name 去掉首尾空白,只有名字。返回编号;名字空着、已有特征
   *  叫它、没读到标注时什么都不做,返回 null(保存时才发现别处先建了同名的,不另建)。 */
  function createFeature(name: string): string | null {
    const n = trimName(name)
    if (!n || !machine.value || !state.value || featureByName(state.value, n)) return null
    const id = newId('w', machine.value, takeSeqs(1)[0])
    commit(r => (featureByName(r.state, n) ? []
      : [{ kind: 'feature', id, base: null, value: featureValue({ id, name: n }) }]))
    return id
  }

  /**
   * 特征定义的只读显示上点了一段(规格 `.scratch/feature-unification/spec.md` 第 4 节末、D35):自动匹配上的字退出这一处,
   * 退出的恢复。只换这个特征的 definition_exits(定义的字一个不动,别的字段照旧),清单空了就拿掉这个键;没有定义的
   * 特征什么都不做。seg 的位置对的是这个特征现在的定义。
   */
  function toggleDefinitionExit(fid: string, seg: Pick<TextSeg, 'kind' | 's' | 'e'>): void {
    commit((r) => {
      const f = r.state.features.find(x => x.id === fid)
      if (!f?.definition) return []
      const exits = definitionExitsToggled(f, seg)
      const { definition_exits: _x, ...rest } = f
      const value = featureValue(exits.length ? { ...rest, definition_exits: exits } : rest)
      if (JSON.stringify(featureValue(f)) === JSON.stringify(value)) return []
      return [{ kind: 'feature', id: fid, base: baseOf(r, 'feature', fid), value }]
    })
  }

  return {
    server, view, state, status, loadError, saveError, lostWords, ifLost, keepWords, ackSaveError, saving, machine, membership, match,
    selectedBoxId, selectedBox, selectedSampleId, selectedSample, currentSampleId, currentSample, currentPattern, openCount,
    tab, tool, toolEscLayer, toggleTool, renaming, nameFocus, merges, pendingMerge, daysBySymbol,
    newConflicts, fingerprint, featureById, nameOf, definitionOf,
    load, commit, flushed, createBox, resizeBox, deleteBox, setBoxFeature, setBoxNote, setAttr, addAttr,
    toggleBoxParent, renameFeature, renameCountsOf, renameUnrecorded, unrecordedRenameProblem, unrecordedRenameOff,
    registerDraftHost,
    applyMerge, unmerge, selectBox,
    placeSample, toggleMember, setJudgment, saveSampleNote, saveCuts, setSamplePattern, moveSamples, savePatternDefinition,
    deleteSample, setCurrentPattern, saveFeedback, deleteFeedback, setBlindExits, feedbackOf, feedbackOfPattern,
    saveAnswer, saveReplies, swapAnswers, deleteAnswer,
    lastDeletion, undoDeletion, deleteFeature, lastToText, atomToText, undoToText, lastMerge, undoMerge, toCurrentName, selectSample, openSample, clearSelection, ackConflicts, setDays,
    editDefinition, writeDefinition, createFeature, toggleDefinitionExit, reopenAutoMatch, sameName, ackSameName,
  }
})
