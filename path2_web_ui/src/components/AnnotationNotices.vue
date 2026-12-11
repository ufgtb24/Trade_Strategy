<template>
  <div v-if="shown" class="ann-notices" data-testid="annotation-notices">
    <div v-if="ann.status === 'unavailable' || ann.status === 'load_failed'" class="notice"
         data-testid="notice-annotations" :title="rawTip(ann.loadError)">
      <span class="key">annotations</span><span class="val">{{ ann.status }}</span>
    </div>
    <div v-if="mismatch" class="notice" data-testid="notice-fingerprint" :title="tipText(fingerprintTip)">
      <span class="key">data_fingerprint</span><span class="val">mismatched</span>
    </div>
    <div v-if="ann.newConflicts.length" class="notice block" data-testid="notice-conflict"
         :title="tipText(CONFLICT_TIP)">
      <div class="line">
        <span class="key">conflict</span><span class="val">×{{ ann.newConflicts.length }}</span>
        <button type="button" class="ok" data-testid="notice-conflict-ok" :title="tipText(CONFLICT_OK_TIP)" @click="ann.ackConflicts()">ok</button>
      </div>
      <div v-for="c in ann.newConflicts" :key="c.later.ref" class="line">
        <span class="key">{{ c.kind }}</span>
        <span v-if="label(c)" class="biz">{{ label(c) }}</span>
        <span v-else-if="feedbackLabel(c)" class="val">{{ feedbackLabel(c) }}</span>
        <span class="key" :title="tipText(LATER_TIP)">later</span><span class="val">{{ c.later.machine }} {{ when(c.later.ts) }}</span>
        <span class="key" :title="tipText(EARLIER_TIP)">earlier</span><span class="val">{{ c.earlier ? `${c.earlier.machine} ${when(c.earlier.ts)}` : '—' }}</span>
      </div>
    </div>
    <div v-if="ann.sameName" class="notice block" data-testid="notice-same-name" :title="tipText(SAME_NAME_TIP)">
      <div class="line">
        <span class="key">same_name</span><span class="val">×{{ ann.sameName.length }}</span>
        <button type="button" class="ok" data-testid="notice-same-name-ok" :title="tipText(SAME_NAME_OK_TIP)"
                @click="ann.ackSameName()">ok</button>
      </div>
      <div v-for="x in ann.sameName" :key="x.fid" class="line" data-testid="notice-same-name-row">
        <span class="biz" data-testid="notice-same-name-feature">{{ x.name }}</span>
        <span class="key" data-testid="notice-same-name-places" :title="tipText(SAME_NAME_PLACES_TIP)">places {{ x.places }}</span>
      </div>
    </div>
    <div v-if="links.problem" class="notice" data-testid="notice-url" :title="tipText(urlTip)">
      <span class="key">url</span>
      <template v-if="links.problem.code === 'not_found'">
        <span class="key">{{ links.problem.kind }}</span>
        <span v-if="links.problem.kind === 'pattern'" class="biz">{{ links.problem.id }}</span>
        <span v-else class="key">{{ links.problem.id }}</span>
      </template>
      <template v-else-if="links.problem.code === 'compare_unavailable'">
        <span class="key">pattern</span><span class="biz">{{ links.problem.pattern }}</span>
      </template>
      <span class="val">{{ links.problem.code }}</span>
      <button type="button" class="ok" data-testid="notice-url-ok" @click="links.problem = null">ok</button>
    </div>
    <div v-if="deleted" class="notice" data-testid="notice-undo" :data-kind="deleted.kind" :title="tipText(UNDO_TIP)">
      <span class="key">deleted</span><span class="val">{{ deleted.kind }}</span>
      <span v-if="deleted.feature" class="biz">{{ deleted.feature }}</span>
      <span v-if="deleted.text" class="key">{{ deleted.text }}</span>
      <span v-if="deleted.boxes" class="key" :title="tipText(BOXES_TIP)">+{{ deleted.boxes }} {{ deleted.boxes === 1 ? 'box' : 'boxes' }}</span>
      <span v-if="ann.lastDeletion?.cutsKept" class="key" data-testid="notice-cuts-kept" :title="tipText(CUTS_KEPT_TIP)">annotated cut kept</span>
      <button type="button" class="ok" data-testid="notice-undo-btn" :disabled="deleted.nameTaken"
              :title="tipText(deleted.nameTaken ? UNDO_NAME_TAKEN_TIP : UNDO_BTN_TIP)"
              @click="ann.undoDeletion()">undo</button>
      <button type="button" class="ok" data-testid="notice-undo-ok" :title="tipText(UNDO_OK_TIP)"
              @click="ann.lastDeletion = null">ok</button>
    </div>
    <div v-if="ann.lastToText" class="notice" data-testid="notice-to-text" :title="tipText(TO_TEXT_TIPS[toTextKind].row)">
      <span class="key" data-testid="notice-to-text-kind">{{ toTextKind }}</span><span
        class="biz" data-testid="notice-to-text-atom">{{ ann.lastToText.record.atom }}</span>
      <template v-if="renamedTo !== null">
        <span class="key">→</span><span class="biz" data-testid="notice-to-text-to">{{ renamedTo }}</span>
      </template>
      <span class="key" data-testid="notice-to-text-places"
            :title="tipText(TO_TEXT_TIPS[toTextKind].places)">places {{ placesN }}</span>
      <span v-if="ann.lastToText.record.auto?.length" class="key" data-testid="notice-to-text-auto-match"
            :title="tipText(TO_TEXT_AUTO_TIP)">auto_match: false</span>
      <!-- data-feedback-keep:改名的 undo 在反馈面板开着时也点得了,点它和 ok 不算点面板外,面板不关 -->
      <button type="button" class="ok" data-testid="notice-to-text-undo" data-feedback-keep :disabled="!!undoHeld || renameUndoBlocked"
              :title="tipText(renameUndoBlocked ? RENAME_UNDO_TAKEN_TIP : undoHeld ?? TO_TEXT_TIPS[toTextKind].undo)"
              @click="undoToText">undo</button>
      <button type="button" class="ok" data-testid="notice-to-text-ok" data-feedback-keep
              :title="tipText(TO_TEXT_TIPS[toTextKind].ok)" @click="ann.lastToText = null">ok</button>
    </div>
    <div v-if="merged" class="notice" data-testid="notice-merge" :title="tipText(MERGE_TIP)">
      <span class="key">merge</span><span class="biz" data-testid="notice-merge-from">{{ merged.from }}</span>
      <span class="key">→</span><span class="biz" data-testid="notice-merge-into">{{ merged.into }}</span>
      <span class="key" data-testid="notice-merge-boxes" :title="tipText(MERGE_BOXES_TIP)">box×{{ merged.box }} · attr×{{ merged.attr }}</span>
      <span class="key" data-testid="notice-merge-places" :title="tipText(MERGE_PLACES_TIP)">places {{ merged.marked }}</span>
      <button type="button" class="ok" data-testid="notice-merge-undo" :disabled="openDrafts.length > 0 || merged.blocked"
              :title="tipText(merged.blocked ? MERGE_UNDO_TAKEN_TIP : openDraftsTip(openDrafts) ?? MERGE_UNDO_TIP)"
              @click="undoMerge">undo</button>
      <button type="button" class="ok" data-testid="notice-merge-ok" :title="tipText(MERGE_OK_TIP)"
              @click="ann.lastMerge = null">ok</button>
    </div>
    <div v-if="ann.saveError" class="notice block" data-testid="notice-save">
      <div class="line">
        <span class="key">save</span><span class="val">rejected</span>
        <button type="button" class="ok" @click="ann.saveError = null">ok</button>
      </div>
      <div v-for="(r, i) in ann.saveError" :key="i" class="line" data-testid="notice-save-reason"
           :title="r.message_bi ? tipText(r.message_bi) : rawTip(r.message)">
        <span class="val">{{ r.code }}</span>
        <template v-if="boxOf(r)">
          <span class="key">box</span>
          <span v-if="boxOf(r)!.feature" class="biz">{{ ann.nameOf(boxOf(r)!.feature) }}</span>
          <span class="key">{{ boxOf(r)!.start }} – {{ boxOf(r)!.end }}</span>
        </template>
        <template v-if="sampleOf(r)">
          <span class="key">sample</span><span class="key">{{ sampleOf(r) }}</span>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * annotate 下图上方的提示条:
 * - 标注读不到(标注目录不在 / 读失败);
 * - data_fingerprint mismatched:标注是对着另一份训练段副本做的(或本机副本没有指纹)。只报出来,图照常显示;
 * - conflict:两台机器同步前改了同一个对象,后改的那次生效。每条冲突只提示一次,点 ok 后不再出现;
 * - same_name:这个浏览器第一次读到标注时,主动引用的字和已有特征(有框、属性或定义的)同名的,列出特征名和处数:这几处
 *   算到了那个特征上(升级时的同名,规格 `.scratch/feature-unification/spec.md` 第 5 节;规则见
 *   annotate/featureRecords.ts 的 upgradeSameName)。不拦,点 ok 后不再出现;
 * - url:直达链接没跟成(股票代码、样本编号或 pattern 不存在,认不出的写法,或要落在 compare 却用不了),
 *   一直显示到点 ok;
 * - save rejected:这次保存没通过后端的校验(比如另一台机器同步来的修改让这个框成了某个样本的成员框,
 *   改起止就越过了那个样本日)。每条原因写出 code 和它说的是哪个框、哪个样本(按重读后的状态),悬停看后端的原话;
 *   这次改动没有保存,一直显示到点 ok。
 * - deleted … undo:最近一次删框、删样本(连同一并删的框数)、删反馈、删特征(特征页删空着的特征,写 deleted feature
 *   与特征名),点 undo 放回(规则见 stores/annotation.ts 的模块说明);再删一次换成新的,撤过、点 ok(放弃撤销)或刷新后
 *   消失。删的反馈行首上拨过切法时多一句 annotated cut kept:切法记录是另一种记录,删反馈不删它(悬停写几份)。删的特征
 *   的名字眼下已被别的特征用了(删后又标了同样的字、保存时补建了一条,或别的特征改成了这个名字)时 undo 点不了,
 *   悬停写明:放回去就有两个同名的。
 * - to text … undo(特征改名时写 rename <原来的名字> → <新名字> … undo,同一行、同一份记录):最近一次在侧栏 feedback 页
 *   把一个特征的主动引用在所有地方一起退回普通文字(`all to text`),写组上的名字与改了几条记录(同一批关掉了它的自动匹配
 *   时多写 auto_match: false,undo 一起重新打开);或最近一次特征改名(特征页的 ✎、侧栏组头的 `rename`),写原来与新的
 *   名字、换了几处引用的字(一处 = 一处引用)。点 undo 另写一批换回(规则见 annotate/atomToText.ts;改名的特征名一起
 *   改回,annotate/featureRename.ts);和 deleted … undo 同一份「最近一次」:再删、再退回、再改名就换成新的,撤过、点 ok
 *   或刷新后消失。有面板开着没存时(stores/openDrafts.ts)to text、to current 的 undo 点不了,悬停写先存或关掉哪一样;
 *   改名的 undo 不挡,开着的草稿里还写着新名字的那几处一起换回(规格 `.scratch/feature-edit-complete/spec.md` D4,
 *   stores/annotation.ts 的 undoToText);undo、ok 带 data-feedback-keep,反馈面板开着时点它们面板不关。改名之后原来的名字
 *   已被别的特征叫着时 undo 也点不了(撤了就有两个同名的特征)。撤完选中的样本 note 没改动的按存下的重开,开着的对照窗
 *   跟上换回的名字。写着旧名的主动引用一键换成现名(侧栏组头、特征页的 `to current`)也是这一行,写 to current <旧名> → <现名>
 *   与换了几处(一处 = 一条记录),undo 换回原来的字。
 * - merge … undo:最近一次合并(特征页的 merge、改名时打了已有的名字),写被并的与留下的名字、改了几个框(当特征、当属性)、
 *   原话里换了字的处数(marked×n,一处 = 一条记录)。点 undo 拆回(同特征页的 unmerge,规则见 annotate/featureMerge.ts):被并的
 *   特征没有框和属性、主动引用只在盲看标记里时,特征页列不出这次合并,只有这里能撤。同一份「最近一次」;有面板开着没存、
 *   被并的那个原来的名字已被别的特征叫着时点不了,悬停写明。撤完选中的样本 note 没改动的按存下的重开。
 */
import { computed } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useDirectLinkStore } from '../stores/directLinks'
import { findBox, findFeedback, findSample, type AnnConflict } from '../annotate/model'
import { nameTakenByOther } from '../annotate/featureRecords'
import { undoBlocked } from '../annotate/featureRename'
import { unmergeBlocked } from '../annotate/featureMerge'
import { sampleLetters, sampleTag, triOf } from '../annotate/samples'
import type { SaveProblem } from '../stores/annotation'
import { bi, biJoin, rawTip, tipText, type Bi } from '../i18n/tipText'
import { openDraftsTip, useOpenDrafts } from '../stores/openDrafts'
import { useSampleNoteStore } from '../stores/sampleNote'
import { useAtomPeekStore } from '../stores/atomPeek'

const ann = useAnnotationStore()
const links = useDirectLinkStore()
const sampleNote = useSampleNoteStore()
const peek = useAtomPeekStore()
const openDrafts = useOpenDrafts()
const fp = computed(() => ann.fingerprint)
const mismatch = computed(() => !!fp.value && !fp.value.consistent)
const shown = computed(() => mismatch.value || ann.newConflicts.length > 0 || !!ann.saveError || !!links.problem
  || !!deleted.value || !!ann.lastToText || !!ann.lastMerge || !!ann.sameName || ann.status === 'unavailable' || ann.status === 'load_failed')

const CONFLICT_TIP = bi('both machines changed the same object before syncing; the later change is in effect',
  '两台机器在同步前改了同一个对象；后改的那次生效')
const CONFLICT_OK_TIP = bi('seen; do not show these again', '看过了；不再显示这些')
const LATER_TIP = bi('the change in effect', '生效的那次修改')
const EARLIER_TIP = bi('the change it did not see', '它没看到的那次修改')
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
const SAME_NAME_TIP = bi('same_name: in these places words you marked by hand (主动引用) have the same name as a 特征 you '
  + 'already had, so they count as that 特征 (same name, same 特征). Nothing was changed; if they are not the same thing, '
  + 'take those places out with to text',
                         'same_name：这几处你亲手标的字（主动引用）和你已有的一个特征同名，所以算到了那个特征上（同名就是同一个'
  + '特征）。什么都没改；不是同一样东西的话，用 to text 把这几处退掉')
const SAME_NAME_PLACES_TIP = bi('places that count as this 特征 this way (feedback, samples, blind marks)',
                                '这样算到这个特征上的处数（feedback、sample、盲看标记）')
const SAME_NAME_OK_TIP = bi('seen; do not show this again in this browser', '看过了；这个浏览器里不再显示')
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

const URL_FORMS = bi('url forms: #symbol=<code>&date=<YYYY-MM-DD>, '
  + '#symbol=<code>&date=<YYYY-MM-DD>&pattern=<pattern>&mode=compare, or #sample=<sample id>',
                     '链接的写法：#symbol=<code>&date=<YYYY-MM-DD>，'
  + '#symbol=<code>&date=<YYYY-MM-DD>&pattern=<pattern>&mode=compare，或 #sample=<sample id>')
/** 直达链接没跟成时的悬停(两版);raw 是链接里 # 后面的原文,按数据原样 */
const urlTip = computed<Bi | null>(() => {
  const p = links.problem
  if (!p) return null
  if (p.code === 'bad_url') return biJoin([bi('unrecognized url: #', '认不出的链接：#'), p.raw, '\n', URL_FORMS])
  if (p.code === 'compare_unavailable') return biJoin([p.reason, bi('; opened in annotate instead', '；改在 annotate 里打开')])
  if (p.kind === 'pattern') {
    return bi('no pattern with this name in the annotations; opened in annotate instead', '标注里没有叫这个名字的 pattern；改在 annotate 里打开')
  }
  return biJoin([p.kind === 'sample' ? bi('no sample with this id in the annotations', '标注里没有这个编号的 sample')
    : bi("not in the training snapshot's symbols; the chart is unchanged", '训练数据快照的股票里没有它；图不变'), '\n', URL_FORMS])
})

const short = (s: string | null) => (s ? `${s.slice(0, 12)}…` : 'none')
const FINGERPRINT_HEAD = bi('annotations were made on another training snapshot; the chart is shown as usual',
                            '标注是在另一份训练数据快照上做的；图照常显示')
/** 指纹对不上的悬停:一句说明(两版),下面是 local / recorded 两行键值(指纹与批数是数据;本机读不到的原因
 *  读后端的 local_error_bi,老接口没有时按原话) */
const fingerprintTip = computed<Bi | null>(() => {
  const f = fp.value
  if (!f) return null
  const rec = f.recorded.length
    ? biJoin(f.recorded.map(r => bi(`${short(r.fingerprint)} (${r.batches} batches)`, `${short(r.fingerprint)}（${r.batches} 批）`)), ', ')
    : 'none'
  const why = f.local_error ? biJoin([bi(' (', '（'), f.local_error_bi ?? f.local_error, bi(')', '）')]) : null
  return biJoin([FINGERPRINT_HEAD, `\nlocal: ${short(f.local)}`, why, '\nrecorded: ', rec])
})

/** 时间戳 20261103T091000.000Z → 2026-11-03 09:10 */
function when(ts: string): string {
  const m = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})/.exec(ts)
  return m ? `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}` : ts
}

/** 被拒原因里提到的框(后端在 box 键里给框编号)。 */
function boxOf(r: SaveProblem) {
  const id = r.box
  return typeof id === 'string' && ann.state ? findBox(ann.state, id)?.box ?? null : null
}

/** 被拒原因里提到的样本(sample 键),写成「a ▲ 2025-02-28」。 */
function sampleOf(r: SaveProblem): string | null {
  const id = r.sample
  const hit = typeof id === 'string' && ann.state ? findSample(ann.state, id) : null
  return hit ? sampleTag(hit.sample, sampleLetters(hit.chart, ann.currentPattern).get(hit.sample.id)) : null
}

function label(c: AnnConflict): string | null {
  if (c.kind === 'feature') return ann.nameOf(c.id)
  if (c.kind === 'pattern') return c.id
  return null
}

/** 冲突的是一条反馈:写成「股票 起 – 止」(按眼下的状态;已被删为 null)。 */
function feedbackLabel(c: AnnConflict): string | null {
  if (c.kind !== 'feedback' || !ann.state) return null
  const hit = findFeedback(ann.state, c.id)
  return hit ? `${hit.chart.symbol} ${hit.feedback.start} – ${hit.feedback.end}` : null
}
</script>

<style scoped>
/* 字体与色值见 App.vue 的 :root 变量;提示靠黑色粗边框醒目,不用颜色;特征名是用户的内容,加浅灰底 */
.ann-notices { display: flex; flex-wrap: wrap; gap: 6px; padding: 4px 8px; border-bottom: 1px solid var(--line); background: #fff; }
.notice {
  display: flex; align-items: center; gap: 6px; padding: 2px 8px;
  border: 1.5px solid var(--ink); border-radius: 4px; background: #fff; cursor: help;
}
.notice.block { flex-direction: column; align-items: flex-start; gap: 2px; }
.line { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.key, .val, .ok { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.val { font-weight: 700; }
.biz { font-size: 13px; color: var(--ink); background: var(--chip-bg); padding: 0 4px; border-radius: 3px; }
.ok { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; background: #fff; cursor: pointer; }
</style>
