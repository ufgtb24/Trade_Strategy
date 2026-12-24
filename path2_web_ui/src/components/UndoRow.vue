<template>
  <!-- 撤销那一行:最近一次删除、退回 / 改名 / 换成现名、合并,同一时刻至多一种。各段一直在 DOM 里、按类名分三种:
       nm 名字、dt 名字之外的说明、kd 种类词;页头放不下时由 NoticeArea.vue 的样式照截法收起(名字先截短、再连说明收进悬停,
       最后种类词也收进悬停),undo、ok 不带这三种类名,永远露着。
       data-feedback-keep 只挂在 to text / rename / to current 的 undo、ok 上:点它们作答面板不关;deleted、merge 的照旧关(有没存的时不关) -->
  <div v-if="deleted" class="undo" data-testid="notice-undo" :data-kind="deleted.kind" :title="tipText(rowTip(UNDO_TIP))">
    <span class="key kd">deleted</span><span class="val kd">{{ deleted.kind }}</span>
    <span v-if="deleted.feature" class="biz nm">{{ deleted.feature }}</span>
    <span v-if="deleted.text" class="key nm">{{ deleted.text }}</span>
    <span v-if="deleted.boxes" class="key dt" :title="tipText(BOXES_TIP)">+{{ deleted.boxes }} {{ deleted.boxes === 1 ? 'box' : 'boxes' }}</span>
    <span v-if="ann.lastDeletion?.cutsKept" class="key dt" data-testid="notice-cuts-kept" :title="tipText(CUTS_KEPT_TIP)">annotated cut kept</span>
    <button type="button" class="ok" data-testid="notice-undo-btn" :disabled="deleted.nameTaken"
            :title="tipText(rowTip(deleted.nameTaken ? UNDO_NAME_TAKEN_TIP : UNDO_BTN_TIP))"
            @click="ann.undoDeletion()">undo</button>
    <button type="button" class="ok" data-testid="notice-undo-ok" :title="tipText(rowTip(UNDO_OK_TIP))"
            @click="ann.lastDeletion = null">ok</button>
  </div>
  <div v-else-if="ann.lastToText" class="undo" data-testid="notice-to-text" :title="tipText(rowTip(TO_TEXT_TIPS[toTextKind].row))">
    <span class="key kd" data-testid="notice-to-text-kind">{{ toTextKind }}</span><span
      class="biz nm" data-testid="notice-to-text-atom">{{ ann.lastToText.record.atom }}</span>
    <template v-if="renamedTo !== null">
      <span class="key nm">→</span><span class="biz nm" data-testid="notice-to-text-to">{{ renamedTo }}</span>
    </template>
    <span class="key dt" data-testid="notice-to-text-places"
          :title="tipText(TO_TEXT_TIPS[toTextKind].places)">places {{ placesN }}</span>
    <span v-if="ann.lastToText.record.auto?.length" class="key dt" data-testid="notice-to-text-auto-match"
          :title="tipText(TO_TEXT_AUTO_TIP)">auto_match: false</span>
    <button type="button" class="ok" data-testid="notice-to-text-undo" data-feedback-keep :disabled="!!undoHeld || renameUndoBlocked"
            :title="tipText(rowTip(renameUndoBlocked ? RENAME_UNDO_TAKEN_TIP : undoHeld ?? TO_TEXT_TIPS[toTextKind].undo))"
            @click="undoToText">undo</button>
    <button type="button" class="ok" data-testid="notice-to-text-ok" data-feedback-keep
            :title="tipText(rowTip(TO_TEXT_TIPS[toTextKind].ok))" @click="ann.lastToText = null">ok</button>
  </div>
  <div v-else-if="merged" class="undo" data-testid="notice-merge" :title="tipText(rowTip(MERGE_TIP))">
    <span class="key kd">merge</span><span class="biz nm" data-testid="notice-merge-from">{{ merged.from }}</span>
    <span class="key nm">→</span><span class="biz nm" data-testid="notice-merge-into">{{ merged.into }}</span>
    <span class="key dt" data-testid="notice-merge-boxes" :title="tipText(MERGE_BOXES_TIP)">box×{{ merged.box }} · attr×{{ merged.attr }}</span>
    <span class="key dt" data-testid="notice-merge-places" :title="tipText(MERGE_PLACES_TIP)">places {{ merged.marked }}</span>
    <button type="button" class="ok" data-testid="notice-merge-undo" :disabled="openDrafts.length > 0 || merged.blocked"
            :title="tipText(rowTip(merged.blocked ? MERGE_UNDO_TAKEN_TIP : openDraftsTip(openDrafts) ?? MERGE_UNDO_TIP))"
            @click="undoMerge">undo</button>
    <button type="button" class="ok" data-testid="notice-merge-ok" :title="tipText(rowTip(MERGE_OK_TIP))"
            @click="ann.lastMerge = null">ok</button>
  </div>
</template>

<script setup lang="ts">
/**
 * 页头通知区最右、tip 左边的撤销那一行(通知区与其余小块见 NoticeArea.vue)。它是这几种操作唯一的撤销入口,又没有时限,
 * 所以永远摊开、不收进下拉、不自己消失;页头放不下时只截说明(parts,截法见 noticeLayout.ts 的 undoParts),收起的
 * 部分连同整行说明进悬停,undo、ok 永远露在外面。三种「最近一次」共用一份,同一时刻至多一种:
 * - deleted … undo:最近一次删框、删样本(连同一并删的框数)、删反馈、删特征(特征页删空着的特征,写 deleted feature
 *   与特征名),点 undo 放回(规则见 stores/annotation.ts 的模块说明);再删一次换成新的,撤过、点 ok(放弃撤销)或刷新后
 *   消失。删的反馈行首上拨过切法时多一句 annotated cut kept:切法记录是另一种记录,删反馈不删它(悬停写几份)。删的特征
 *   的名字眼下已被别的特征用了(删后又标了同样的字、保存时补建了一条,或别的特征改成了这个名字)时 undo 点不了,
 *   悬停写明:放回去就有两个同名的。
 * - to text … undo(特征改名时写 rename <原来的名字> → <新名字> … undo,同一行、同一份记录):最近一次在侧栏 feedback 页
 *   把一个特征的主动引用在所有地方一起退回普通文字(`all to text`),写组上的名字与改了几条记录(同一批关掉了它的自动匹配
 *   时多写 auto_match: false,undo 一起重新打开);或最近一次特征改名(各处的 `rename`),写原来与新的
 *   名字、换了几处引用的字(一处 = 一处引用)。点 undo 另写一批换回(规则见 annotate/atomToText.ts;改名的特征名一起
 *   改回,annotate/featureRename.ts);和 deleted … undo 同一份「最近一次」:再删、再退回、再改名就换成新的,撤过、点 ok
 *   或刷新后消失。有面板开着没存时(stores/openDrafts.ts)to text、to current 的 undo 点不了,悬停写先存或关掉哪一样;
 *   改名的 undo 不挡,开着的草稿里还写着新名字的那几处一起换回(stores/annotation.ts 的 undoToText);undo、ok 带
 *   data-feedback-keep,作答面板开着时点它们面板不关。改名之后原来的名字已被别的特征叫着时 undo 也点不了(撤了就有两个
 *   同名的特征)。撤完选中的样本 note 没改动的按存下的重开,开着的对照窗跟上换回的名字。写着旧名的主动引用一键换成
 *   现名(侧栏组头、特征页的 `to current`)也是这一行,写 to current <旧名> → <现名> 与换了几处(一处 = 一条记录),undo
 *   换回原来的字。
 * - merge … undo:最近一次合并(特征页的 merge、改名时打了已有的名字),写被并的与留下的名字、改了几个框(当特征、当属性)、
 *   原话里换了字的处数(places n,一处 = 一条记录)。点 undo 拆回(同特征页的 unmerge,规则见 annotate/featureMerge.ts):被并的
 *   特征没有框和属性、主动引用只在盲看标记里时,特征页列不出这次合并,只有这里能撤。同一份「最近一次」;有面板开着没存、
 *   被并的那个原来的名字已被别的特征叫着时点不了,悬停写明。撤完选中的样本 note 没改动的按存下的重开。deleted、merge 的
 *   undo、ok 不带 data-feedback-keep,点它们照旧关掉开着的作答面板(有没存的时不关)。
 */
import { computed } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { nameTakenByOther } from '../annotate/featureRecords'
import { undoBlocked } from '../annotate/featureRename'
import { unmergeBlocked } from '../annotate/featureMerge'
import { triOf } from '../annotate/samples'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import { undoParts, undoTruncated, type UndoParts } from './noticeLayout'
import { openDraftsTip, useOpenDrafts } from '../stores/openDrafts'
import { useSampleNoteStore } from '../stores/sampleNote'
import { useAtomPeekStore } from '../stores/atomPeek'

const props = withDefaults(defineProps<{
  /** 这一步露出哪几段(页头放不下时由 NoticeArea.vue 给,只用来写悬停;收起靠它的样式);不给是全露 */
  parts?: UndoParts
}>(), { parts: () => undoParts(0) })

const ann = useAnnotationStore()
const sampleNote = useSampleNoteStore()
const peek = useAtomPeekStore()
const openDrafts = useOpenDrafts()

const UNDO_TIP = bi('undo the last delete: puts the deleted objects back under their old ids; '
  + 'changes made since then are kept',
                    '撤销最近一次删除：把删掉的对象按原来的编号放回；之后做的修改都保留')
const BOXES_TIP = bi('boxes deleted with it', '跟它一起删掉的框')
const TO_TEXT_TIP = bi('the last all to text: the 主动引用 with these words were turned back into plain words in every place '
  + '(blind marks kept them), and the 自动匹配 of their 特征 was turned off',
                       '最近一次 all to text：这几个字的主动引用在所有地方退回了普通文字（盲看标记照原样留着），它们那个特征的'
  + '自动匹配关掉了')
const TO_TEXT_AUTO_TIP = bi('auto_match: false — the 特征 now counts only where marked by hand; undo turns its 自动匹配 back on',
                            'auto_match: false：这个特征现在只有亲手标的才算；undo 会把自动匹配一起重新打开')
const TO_TEXT_PLACES_TIP = bi('places changed (feedback, samples and pattern 定义)', '改了的处数（feedback、sample 与 pattern 定义）')
const TO_TEXT_UNDO_TIP = bi('bring the 主动引用 back in those places (lines changed since then are left as they are) and turn '
  + 'the 自动匹配 of their 特征 back on',
                            '在那几处恢复主动引用（之后又改过的行不动），并重新打开它们那个特征的自动匹配')
const TO_TEXT_OK_TIP = bi('hide; this all to text can no longer be undone', '收起；这次 all to text 就不能再撤销了')
/** 最近一次是特征改名、换成现名时的新名字;是退回普通文字(或没有)时为 null */
const renamedTo = computed<string | null>(() => ann.lastToText?.record.to ?? null)
/** 这一行是哪一种:退回普通文字、特征改名、旧名换成现名 */
const toTextKind = computed<'to text' | 'rename' | 'to current'>(() => {
  const rec = ann.lastToText?.record
  return rec?.former ? 'to current' : rec?.to !== undefined ? 'rename' : 'to text'
})
/** 改了几处:退回、换成现名是改了几条记录,改名是换了几处引用的字 */
const placesN = computed(() => {
  const rec = ann.lastToText?.record
  return rec ? (toTextKind.value === 'rename' ? rec.n ?? 0 : rec.places.length) : 0
})
/** 撤销这次改名会弄出两个同名的特征(原来的名字眼下已被别的特征叫着):undo 点不了 */
const renameUndoBlocked = computed(() => !!ann.lastToText && !!ann.state && undoBlocked(ann.state, ann.lastToText.record))
/** to text、to current 的 undo 被开着的草稿挡住时的悬停(先存或关掉哪一样);改名的 undo 不挡(草稿跟着换回),为 null */
const undoHeld = computed<Bi | null>(() => (toTextKind.value === 'rename' ? null : openDraftsTip(openDrafts.value)))
const RENAME_TIP = bi('the last rename: this 特征 got a new name, and its 主动引用 in feedback, samples and pattern 定义 changed '
  + 'with it (blind marks kept the old name)',
                      '最近一次 rename：这个特征改了名，feedback、sample、pattern 定义里主动引用它的字一起换了（盲看标记照原样'
  + '留着旧名）')
const RENAME_PLACES_TIP = bi('places whose words were changed (feedback, samples and pattern 定义; each 引用 counts once)',
                             '换了字的处数（feedback、sample 与 pattern 定义；一处引用算一处）')
const RENAME_UNDO_TIP = bi('change the 特征名 back to the old one and put the old words back in those places (lines changed '
  + 'since then are left as they are)',
                           '把特征名改回原来的，并在那几处换回原来的字（之后又改过的行不动）')
const RENAME_UNDO_TAKEN_TIP = bi('undo: off — another 特征 now has the old name; undoing would make two 特征 with the same name',
                                 'undo：点不了——现在已有别的特征叫原来的名字，撤了就有两个同名的特征')
const RENAME_OK_TIP = bi('hide; this rename can no longer be undone', '收起；这次 rename 就不能再撤销了')
const CURRENT_TIP = bi('the last to current: the 主动引用 written in earlier names of this 特征 in feedback, samples and '
  + 'pattern 定义 were changed to its current name (blind marks kept the old name)',
                       '最近一次 to current：feedback、sample、pattern 定义里写着这个特征以前名字的主动引用换成了它现在的名字'
  + '（盲看标记照原样留着旧名）')
const CURRENT_PLACES_TIP = bi('places changed (feedback, samples and pattern 定义)', '改了的处数（feedback、sample 与 pattern 定义）')
const CURRENT_UNDO_TIP = bi('put the earlier names back in those places (lines changed since then are left as they are)',
                            '在那几处换回原来的旧名（之后又改过的行不动）')
const CURRENT_OK_TIP = bi('hide; this to current can no longer be undone', '收起；这次 to current 就不能再撤销了')
/** 三种各自的悬停:整行、places、undo、ok */
const TO_TEXT_TIPS: Record<'to text' | 'rename' | 'to current', { row: Bi; places: Bi; undo: Bi; ok: Bi }> = {
  'to text': { row: TO_TEXT_TIP, places: TO_TEXT_PLACES_TIP, undo: TO_TEXT_UNDO_TIP, ok: TO_TEXT_OK_TIP },
  rename: { row: RENAME_TIP, places: RENAME_PLACES_TIP, undo: RENAME_UNDO_TIP, ok: RENAME_OK_TIP },
  'to current': { row: CURRENT_TIP, places: CURRENT_PLACES_TIP, undo: CURRENT_UNDO_TIP, ok: CURRENT_OK_TIP },
}
/** undo:另写一批换回(开着的草稿跟着换回、没改动的样本 note 按存下的重开,都在 stores/annotation.ts 的 undoToText 里);
 *  撤的是改名时开着的对照窗跟上原来的名字。 */
function undoToText(): void {
  const rec = ann.lastToText?.record
  if (undoHeld.value || !rec || renameUndoBlocked.value) return
  ann.undoToText()
  if (rec.to !== undefined && !rec.former) peek.renamed(rec.to, rec.atom)
}
/** 最近一次合并写成一行:被并的与留下的名字、框数、原话换了字的处数;blocked 是拆回会弄出两个同名的特征(undo 点不了)。 */
const merged = computed(() => {
  const rec = ann.lastMerge?.record
  if (!rec) return null
  return { from: rec.from.name, into: ann.nameOf(rec.into) ?? rec.into, box: rec.box, attr: rec.attr, marked: rec.places.length,
           blocked: !!ann.state && unmergeBlocked(ann.state, rec) }
})
const MERGE_TIP = bi('the last merge: the first 特征 went into the second; its boxes and attributes switched to the second, its '
  + '主动引用 in feedback, samples and pattern 定义 changed to the name of the second (blind marks kept the old name), and it '
  + 'was removed with its 定义',
                     '最近一次 merge：前一个特征并进了后一个；它的框和属性改指后一个，feedback、sample、pattern 定义里主动引用它的字'
  + '换成了后一个的名字（盲看标记照原样留着），它连同定义拿掉了')
const MERGE_BOXES_TIP = bi('boxes changed by the merge: as feature / as attr', '这次 merge 改动的框：as feature / as attr')
const MERGE_PLACES_TIP = bi('places n: places (feedback, samples and pattern 定义) whose 主动引用 changed to the name of the '
  + 'second 特征', 'places n：主动引用的字换成后一个特征名字的处数（feedback、sample 与 pattern 定义）')
const MERGE_UNDO_TIP = bi('split back: the first 特征 returns with its 定义, the changed boxes revert, and the changed words get '
  + 'their old 主动引用 back (lines edited since then are left as they are)',
                          '拆回去：前一个特征连同定义回来，改过的框复原，换掉的字换回原来的主动引用（之后又改过的行不动）')
const MERGE_UNDO_TAKEN_TIP = bi('undo: off — another 特征 now has the name of the merged one; splitting back would make two 特征 '
  + 'with the same name', 'undo：点不了——现在已有别的特征叫被并掉的那个名字，拆回去就有两个同名的特征')
const MERGE_OK_TIP = bi('hide; this merge can no longer be undone here (unmerge on the features page still can, when it is '
  + 'listed there)', '收起；这次 merge 就不能在这里撤了（features 页列着它时，那里的 unmerge 照样能拆回）')
/** undo:拆回;选中的样本 note 没改动时按存下的重开(开着的对照窗不动:留下的那个还在)。 */
function undoMerge(): void {
  const m = merged.value
  if (openDrafts.value.length || !m || m.blocked) return
  ann.undoMerge()
  if (sampleNote.draft) sampleNote.discard()
}
const UNDO_BTN_TIP = bi('put back what this delete removed', '放回这次删掉的东西')
const UNDO_OK_TIP = bi('hide; this delete can no longer be undone', '收起；这次删除就不能再撤销了')
const UNDO_NAME_TAKEN_TIP = bi('undo: off — another 特征 now has this name; putting this one back would make two 特征 with '
  + 'the same name', 'undo：点不了——现在已有别的特征叫这个名字，放回去就有两个同名的特征')
/** annotated cut kept 的悬停:删的反馈行首上拨过的切法记录还在,几份 */
const CUTS_KEPT_TIP = computed<Bi>(() => {
  const n = ann.lastDeletion?.cutsKept ?? 0
  return bi(`the 切法记录 dialed on this feedback's 行首 ${n === 1 ? 'is' : 'are'} kept (${n}): `
    + 'a 切法记录 is a record of its own, deleting the feedback does not delete it',
            `这条 feedback 的行首上拨过的切法记录还留着（${n}）：切法记录是单独的一种记录，删 feedback 不会删它`)
})
/** 最近一次删除写成一行:删的是什么(框带特征名,特征写它的名字)、股票与日期、一并删了几个框;nameTaken 是删的特征的
 *  名字眼下已被别的特征用了(undo 点不了)。 */
const deleted = computed(() => {
  const rec = ann.lastDeletion
  const head = rec?.removed[0]
  if (!rec || !head) return null
  const v = head.value
  if (head.kind === 'feature') {
    const nameTaken = !!ann.state && nameTakenByOther(ann.state, v.id, v.name)
    return { kind: 'feature', feature: v.name as string, text: '', boxes: 0, nameTaken }
  }
  const boxes = head.kind === 'sample' ? rec.removed.filter(x => x.kind === 'box').length : 0
  if (head.kind === 'sample') {
    return { kind: 'sample', feature: null, text: `${v.symbol} ${triOf(v.judgment)} ${v.date}`, boxes, nameTaken: false }
  }
  const feature = head.kind === 'box' && v.feature ? ann.nameOf(v.feature) : null
  return { kind: head.kind, feature, text: `${v.symbol} ${v.start} – ${v.end}`, boxes, nameTaken: false }
})

/** 整行的说明(数据与标签,两版相同):页头放不下、有几段收进了悬停时,写在悬停的第一行 */
const rowDesc = computed<string>(() => {
  const d = deleted.value
  if (d) {
    return ['deleted', d.kind, d.feature, d.text, d.boxes ? `+${d.boxes} ${d.boxes === 1 ? 'box' : 'boxes'}` : null,
      ann.lastDeletion?.cutsKept ? 'annotated cut kept' : null].filter(Boolean).join(' ')
  }
  const t = ann.lastToText
  if (t) {
    return [toTextKind.value, t.record.atom, renamedTo.value !== null ? `→ ${renamedTo.value}` : null, `places ${placesN.value}`,
      t.record.auto?.length ? 'auto_match: false' : null].filter(Boolean).join(' ')
  }
  const m = merged.value
  return m ? `merge ${m.from} → ${m.into} box×${m.box} · attr×${m.attr} places ${m.marked}` : ''
})
/** 整行与 undo、ok 的悬停:有几段收进了悬停时,先写整行说明(压到底只剩 undo、ok 时也悬停得到),再写原来那句 */
function rowTip(tip: Bi): Bi {
  return undoTruncated(props.parts) ? biJoin([rowDesc.value, '\n', tip]) : tip
}
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量。不带框,前面一道竖线和通知小块隔开;排成一行不折(页头的高度不随它变)。
   特征名是用户的内容,加浅灰底;页头放不下时怎么截见 NoticeArea.vue 的样式 */
.undo {
  display: flex; align-items: center; gap: 6px; flex-wrap: nowrap; white-space: nowrap;
  padding-left: 10px; border-left: 2px solid var(--ink); cursor: help;
}
.key, .val, .ok { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.val { font-weight: 700; }
.biz { font-size: 13px; color: var(--ink); background: var(--chip-bg); padding: 0 4px; border-radius: 3px; }
.ok { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; background: #fff; cursor: pointer; }
</style>
