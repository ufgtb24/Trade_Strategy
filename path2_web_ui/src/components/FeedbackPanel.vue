<template>
  <div v-if="p" ref="root" class="fb-panel" data-testid="feedback-panel" :data-target="p.target"
       :data-editing="p.editingId ?? ''" :style="{ left: `${pos.x}px`, top: `${pos.y}px` }" @keydown="onInsideKey">
    <div class="ann-hdr fb-drag" data-testid="feedback-drag" :title="tipText(DRAG_TIP)" @mousedown="onHdrDown">
      <span class="ann-biz" data-testid="feedback-symbol" :title="tipText(SYMBOL_TIP)">{{ p.symbol }}</span>
      <span class="ann-sym" data-testid="feedback-span" :title="tipText(SPAN_HINT)">{{ spanText }}</span>
      <span class="ann-sym" data-testid="feedback-target" :title="tipText(TARGET_HINT[p.target])">{{ p.target }}</span>
      <span class="ann-grow" />
      <button v-if="p.editingId" type="button" class="ann-btn" data-testid="feedback-delete" :title="tipText(DELETE_TIP)"
              @mousedown.prevent @click="fb.remove(p.editingId!)">delete</button>
    </div>
    <div v-if="p.editingId" class="fb-line" data-testid="feedback-status-line">
      <span class="ann-k" :title="tipText(STATUS_KEY_TIP)">status</span>
      <span :class="status ? 'ann-sym' : 'ann-nil'" data-testid="feedback-status"
            :title="tipText(statusTip)">{{ status?.status ?? 'null' }}</span>
      <span v-if="tag" class="ann-k ann-tag" data-testid="feedback-tag" :title="tipText(tagHint(tag))">{{ tag }}</span>
    </div>
    <div v-if="skillDays.length" class="fb-line fb-skill" data-testid="feedback-skill-days">
      <span class="ann-k" :title="tipText(SKILL_ROW_TIP)">skill</span>
      <span v-for="d in skillDays" :key="d.date" class="fb-skill-day" data-testid="feedback-skill-day"
            :data-date="d.date" :data-value="d.value">
        <span class="ann-sym">{{ d.date }}</span>
        <span class="ann-k" :title="tipText(SKILL_VALUE_TIP[d.value])">{{ d.value }}</span>
        <button v-for="v in DAY_CHOICES" :key="v" type="button" class="ann-btn" :data-testid="`feedback-say-${v}`"
                :title="tipText(SAY_TIP[v])" @mousedown.prevent @click="sayDay(d.date, v)">{{ v }}</button>
      </span>
    </div>
    <div v-if="lastYours" class="fb-line" data-testid="feedback-yours">
      <span class="ann-k" :title="tipText(YOURS_TIP)">you</span>
      <span class="ann-sym">{{ lastYours.date }}</span>
      <span class="ann-k">{{ lastYours.value }}</span>
      <button type="button" class="ann-btn" data-testid="feedback-yours-undo" :title="tipText(YOURS_UNDO_TIP)"
              @mousedown.prevent @click="undoYours">undo</button>
    </div>
    <div v-if="fb.panelPosInside" class="fb-line">
      <span class="ann-sym" data-testid="feedback-pos-inside"
            :title="tipText(POS_INSIDE_TIP)">pos sample inside</span>
    </div>
    <div class="ann-kv fb-kv">
      <template v-if="fb.panelIssues.length">
        <span class="ann-k" :title="tipText(ISSUES_TITLE)">issues</span>
        <div class="fb-issues" data-testid="feedback-issues">
          <button v-for="g in fb.panelIssues" :key="g.key" type="button"
                  :class="['fb-issue', { on: fb.panelIssue?.key === g.key }]"
                  data-testid="feedback-issue" :data-key="g.key" :data-places="g.rows.length" :title="tipText(ISSUE_HINT)"
                  @mousedown.prevent @click="fb.pickIssue(g.key)">
            <span v-for="n in g.nodes" :key="n" class="ann-sym fb-chip">{{ n }}</span>
            <span v-if="g.note" class="ann-biz fb-issue-note" :title="rawTip(g.note)">{{ g.note }}</span>
            <span class="ann-grow" />
            <span class="ann-sym fb-places" :title="tipText(PLACES_TIP)">places {{ g.rows.length }}</span>
          </button>
        </div>
      </template>

      <span class="ann-k" :title="tipText(NODES_TITLE)">nodes</span>
      <div class="ann-row" data-testid="feedback-nodes">
        <button v-for="n in fb.panelNodes" :key="n" type="button"
                :class="['ann-btn', 'fb-node', { on: fb.panelCurNodes.includes(n), gone: !known.has(n) }]"
                data-testid="feedback-node" :data-node="n"
                :title="tipText(!fb.canAttach && !fb.panelCurNodes.includes(n) ? NODE_OFF_TIP : nodeTitle(n))"
                :disabled="!fb.canAttach && !fb.panelCurNodes.includes(n)"
                @mousedown.prevent @click="toggleNode(n)"
                @mouseenter="emit('hover-node', n)" @mouseleave="emit('hover-node', null)">
          <span>{{ n }}</span><span v-if="featureOf(n)" class="ann-biz fb-feat">{{ featureOf(n) }}</span>
        </button>
        <span v-if="!fb.panelNodes.length" class="ann-nil">none</span>
      </div>

      <span class="ann-k" :title="tipText(STRETCH_ROW_TITLE)">stretch</span>
      <div class="ann-row" data-testid="feedback-stretch-row">
        <button type="button" :class="['ann-btn', { on: fb.panelCurStretch, waiting: fb.stretchWaiting }]"
                data-testid="feedback-stretch" :data-on="String(fb.panelCurStretch)" :data-waiting="String(fb.stretchWaiting)"
                :title="tipText(plusStretchTitle)" @mousedown.prevent @click="toggleStretch">+stretch</button>
      </div>

      <template v-if="p.legacy.length">
        <span class="ann-k" :title="tipText(LEGACY_TITLE)">old nodes</span>
        <div class="ann-row" data-testid="feedback-legacy">
          <button v-for="n in p.legacy" :key="n" type="button"
                  :class="['ann-btn', { on: fb.panelCurNodes.includes(n) }]" data-testid="feedback-legacy-node" :data-node="n"
                  :title="tipText(!fb.canAttach && !fb.panelCurNodes.includes(n) ? NODE_OFF_TIP : LEGACY_HINT)"
                  :disabled="!fb.canAttach && !fb.panelCurNodes.includes(n)"
                  @mousedown.prevent @click="toggleNode(n)">{{ n }}</button>
        </div>
      </template>

      <span class="ann-k" :title="tipText(LINES_TITLE)">lines</span>
      <LinesEditor ref="editor" :lines="p.lines" :cur="p.cur" :ops="fb.lineOps" tid="feedback"
                   :placeholder="fb.panelAsked ? 'optional' : 'required'"
                   :max-line-h="NOTE_MAX_H" :heads="fb.panelHeads" :head-ops="fb.headOps" :history-key="fb.opens"
                   :hints="fb.panelHints" :hold-esc="fb.holdEsc" :foreign="fb.panelForeign"
                   :stretch-redrag="fb.stretchRedrag" :places="places" :locate="locate" :fresh="p.fresh"
                   :define="ann.writeDefinition" />
    </div>
    <div v-if="fb.panelUnplaced.length" class="fb-line" data-testid="feedback-unplaced" :title="tipText(UNPLACED_HINT)">
      <span class="ann-k">dropped</span>
      <span v-for="n in fb.panelUnplaced" :key="n" class="ann-sym fb-chip" :data-node="n">{{ n }}</span>
    </div>
    <div v-if="fb.panelLeaves" class="fb-line" data-testid="feedback-leaves" :title="tipText(LEAVES_HINT)">
      <span class="ann-sym">issue</span>
      <span class="ann-sym">leaving</span>
      <span class="ann-sym" data-testid="feedback-leaves-count">others {{ fb.panelLeaves }}</span>
    </div>
    <div v-if="shownProblems.length || shownChoice" class="fb-line" data-testid="feedback-problems">
      <span class="ann-k" :title="tipText(NEED_TIP)">need</span>
      <span v-for="q in shownProblems" :key="q" class="ann-sym" :data-problem="q" :title="tipText(problemHint(q))">{{ PROBLEM_TEXT[q] }}</span>
      <span v-if="shownChoice" class="ann-sym" data-problem="choice"
            :title="tipText(CHOICE_TIP)">all | only this</span>
    </div>
    <div v-if="reason" class="fb-line">
      <span class="ann-sym" data-testid="feedback-blocked" :title="tipText(REASON_HINT[reason])">{{ reason }}</span>
    </div>
    <!-- 连着的 issue 还有别的处、内容又改了:save 换成二选一,点哪个就按哪个存 -->
    <div v-if="fb.panelNeedsChoice" class="ann-hdr fb-foot" data-testid="feedback-share">
      <span class="ann-sym" data-testid="feedback-share-count" :title="tipText(shareTitle)">shared by {{ fb.panelPlaces }} places</span>
      <span v-if="fb.dirty" class="ann-sym" data-testid="feedback-unsaved" :title="tipText(UNSAVED_TIP)">unsaved</span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="feedback-cancel" :title="tipText(CANCEL_TIP)"
              @mousedown.prevent @click="cancel">cancel</button>
      <button type="button" class="ann-btn" data-testid="feedback-share-all" :disabled="!!saveOff"
              :title="tipText(saveOff ?? (fb.panelNew ? SHARE_ALL_LINES : SHARE_ALL_ISSUE))"
              @mousedown.prevent @click="trySave('all')">all</button>
      <button type="button" class="ann-btn" data-testid="feedback-share-only" :disabled="!!saveOff"
              :title="tipText(saveOff ?? (fb.panelNew ? SHARE_ONLY_LINES : SHARE_ONLY_ISSUE))"
              @mousedown.prevent @click="trySave('only_this')">only this</button>
    </div>
    <div v-else class="ann-hdr fb-foot">
      <span v-if="fb.dirty" class="ann-sym" data-testid="feedback-unsaved" :title="tipText(UNSAVED_TIP)">unsaved</span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="feedback-cancel" :title="tipText(CANCEL_TIP)"
              @mousedown.prevent @click="cancel">cancel</button>
      <button type="button" class="ann-btn" data-testid="feedback-save" :disabled="!!saveOff" :title="tipText(saveOff ?? SAVE_TIP)"
              @mousedown.prevent @click="trySave(null)">save</button>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 反馈(spec 6.13)的作答面板:compare 下对选中的那一个按 Enter 或点显示栏的 feedback、用 feedback 工具拖一段、
 * 侧栏卡片点 edit 后打开。挂在 KlineChart.vue,状态全在 stores/feedback.ts 的 panel(这里只是它的样子)。
 *
 * - 位置:默认横向靠在它管的那段日期的竖带旁边(不压竖带)、底边贴住副图上方显示栏的上沿,显示栏和副图都露着
 *   (落点要用的竖带、显示栏的像素由 KlineChart.vue 量好给 anchor,算法见 ./feedbackPanel.ts 的 placePanel);
 *   面板变高时往上长。按住页头空白处可以把面板拖走(看被它盖住的成交量等),整块留在视口里;拖到哪只管这一次打开,
 *   下次打开回到默认位置。拖动不关面板、不夺焦点;
 * - 页头:股票、日期范围、target(point / family / range);改一条已有的反馈时多 delete。改起止不在面板里:
 *   点亮 feedback 工具、拖选中那条竖带的左右边(日期范围的悬停写着这句;stores/feedback.ts 的 resize);
 * - 改一条已有的反馈时页头下多一行 status:当前 app 在这段里还买不买(matched / unjudged / unmatched,还没取到
 *   写灰字 null,悬停写取不到的原因,取到了写按天拆开的来由,同记号悬停),接口给了会话原因标签的后面照着挂(同侧栏 feedback 页,悬停写这个取值的意思)。悬停提示
 *   有的内容面板里都有了,所以面板开着时副图不弹悬停提示(KlineChart.vue);
 * - 状态里有 skill 判的日子(按天拆开的 skill_upheld / skill_cleared:skill 拿你标的那天比着判过、你还没亲口评的)时
 *   多一行 skill:每天写日期与 skill 判的值,后面 upheld / cleared 两个按钮,点一下就是你对这一天说的(一条 question 为
 *   null 的回答记录,自带反馈编号与日期,annotate/questions.ts 的 dayVerdictReply),那天从这一行挪进你说的 upheld /
 *   cleared;刚点的那一下下面一行 said … undo 可撤回(删掉那条记录,回到 skill 判的),换一条反馈就收起;
 * - 范围里有当前 pattern 的正样本时多一行 pos sample inside(不拦);
 * - 一打开就是完整的面板,没有「先选答案」这一步。键值几行从上到下:
 *   · issues:当前 pattern 已有的旧形状 issue(几处反馈共享的同一份内容:note 与点出的 node;跨股票),最近用过的
 *     在前,多了在框里滚动(约五条,待验证);每条写点出的 node、note(用户写的,浅灰底,最多两行)与处数 places n。
 *     点一条 = 这一处和它共享:各行的字、原来点出的 node 填成它的,那条加黑边;再点一次不再共享(内容留着)。
 *     没有可挑的、草稿要存成新形状(挂了行首、标了原子或整行挑来了)时不出这一行。挑一行已有的话(新形状的整行)
 *     在原话编辑器的提示列表里(见下 lines);
 *   · nodes:node 按钮,拓扑里的全部 node、按 band 的顺序(按钮文字同 band 表头:node 名等宽 + 对到它的用户特征名
 *     浅灰底;悬停写 mapping 里这个 node 的原话、并让父组件把对应 band 加亮;记录里有、当前 app 已没有的排最后、
 *     虚线框)。点一个 = 挂到当前行的行首(写没写字都是当前行,不另起一行),按钮加黑边表示当前行挂着它,
 *     再点一下拿掉;这只股票的 app 还没跑出结果时点不了(块里的日期从它取)。没有可点的写灰字 none;
 *   · stretch:紧接 nodes 下面单独一行,只有 `+stretch` 一个按钮(不混在 node 按钮里,免得被当成又一个 node),给当前行
 *     挂现象时段(这一行说的事出在哪几天,不表态任何 node 怎么切):点了等你在主图上拖一段
 *     (按钮虚线框;点一根 = 一天;拖完落到当前行,写没写字都一样,光标落到那一行;
 *     Esc 只退出等待,再按才关面板;再点一下不再等);当前行已挂着时按钮亮着,再点拿掉。终点到当天、重拖在行首那一块上;
 *   · old nodes:改一条旧形状的反馈(一段 note + 点出的 node)时,原来点出的 node 单独摆在这里,界面不替用户挂:
 *     一个一个按钮,把光标放进哪一行、点哪个,就挂到那一行的行首(同上面的 node 按钮),再点拿掉;
 *     只改字时存回仍是旧形状、它们照旧;挂了行首或标了原子要存成新形状时,还没挂到任何一行的在下面 dropped 一行列出
 *     (悬停写明存了就不再记);原来连着还有别处的 issue 的,另有一行 issue leaving(存了就离开它,别处不动);
 *   · lines:一行一行写的原话(./LinesEditor.vue:每行上面是行首,一块一个挂的 node,写这一处 app 切的起止;下面是
 *     这一行的话)。至少一行有字(第一行占位字 required;改的是答题答 no 带出的那条时可以不写,占位字 optional);Shift+Enter 或工具行的 `+line` 另起一行;选中自己打的一段字点 `to feature`
 *     (Alt+M)标成原子,原子里的字改不了、只能整个删,Ctrl+Z 撤销走编辑器自己的快照栈(每打开一次清空)。
 *     提示列表(挂上 node、话还空着时,或敲字时弹出;候选是 stores/feedback.ts 的 panelHints):↑↓ 移、Enter 或点一下
 *     挑——原子插成原子、特征插入名字、整行把这一行换成写过的那一行(和那几处共享,行首照这一处现取);整行挑来、
 *     挑来的那一处在别的股票上时,话里那只股票的日期标出,行下写 dates from 那只股票。行首的日期能拨(先点日期,再滚轮或
 *     ↑↓;空格认可、Backspace 回到没动;`×n` 换绑哪一组;和 app 现在的切法不同时挂 `≠app`),拨的是切法记录,
 *     存的时候和反馈同一批写(stores/feedback.ts);拨到和同一个 node 上另一份相交时 need 一行写 cut、存不了;
 *     块上另有 `deny`(否认:这里根本不该有)与 `add`(补认:点了等你在主图上拖一段给它日期,Esc 只退出等待);
 *     买点 node 只能挂、不能拨,悬停指向正样本;这一处当前版已不买时块的日期退到候选、写这条反馈那一版存下的段
 *     (块上写 `old`)或空白;
 * - 以前存下的带 answer(可能还带 dag)的记录照样打得开:只预填它的 note 与 nodes,answer 与 dag 不显示;
 *   没写 note 的要先补一句才能存;
 * - 存成旧形状、连着的 issue 还有别的处、这里又改了字时,或存成新形状、有共享的一行别处还有、这里又改了它的原话时,
 *   页脚的 save 换成 `shared by n places`(n 含这一处;共享的一行取改了的各行里最多的,悬停写各是第几行)
 *   与 all / only this 两个按钮:all 各处一起改(共享的一行只换各处那一行的原话,行首各管各的),only this 只存
 *   这一处、另立。这时 Enter 不存,need 一行提示 all | only this;内容没变、或只有这一处时照常 save,不问;
 * - 不抢焦点:打开时不 focus 任何东西,按钮按下不夺焦点(@mousedown.prevent);同一天几个 hit 时 ←/→ 还要用来挑。
 *   点任一 node 按钮(挂上或拿掉)后把光标放进那一行的原话里(接着点别的 node 不受妨碍);挑 issue 不动焦点
 *   (挑完按 Enter 就能存);
 * - 按键:开着时在 window 捕获阶段截下 Enter(保存;焦点在面板按钮上、在原话里也是保存;提示列表开着时是挑提示,
 *   转给编辑器的 takeEnter)与 Esc,截下后不再往下传;
 *   Shift+Enter 不截(在原话里另起一行,LinesEditor 接);输入法组字中不截(判定见 ./feedbackPanel.ts 的 panelKeyAction)。
 *   Esc 逐层退:面板上叠着提示列表、「等你在图上拖一段」时先退它们(先后固定,登记在 stores/feedback.ts 的
 *   holdEsc),亮着的画图工具也算一层,都退完了才关面板(不存、不清选中);
 * - 焦点在面板里(原话、按钮)时,按键只作用于面板里的东西:面板里的元素先接到(自己有按键处理的照常处理),冒泡到
 *   面板根上就不再往页面的全局快捷键传(Delete 不删框和反馈、PageUp / PageDown 不换股、Shift+F / Shift+B 不点亮
 *   工具、←/→ 不走动……),只放修饰键本身;空格在不打字的地方(按钮)不做浏览器默认的「点一下」。在原话里
 *   Delete 照样删字、空格照样打空格(./feedbackPanel.ts 的 keepsKeyInPanel、typesText);
 * - 有没存的改动时点面板外不关,要关按 Esc 或点 cancel;会换走面板的动作先问一句(stores/leaveDraft.ts)。没有没存的改动时
 *   点面板外就关,拖动不关:面板外按下鼠标、在按下处 DRAG_PX 以内松开(同图表判点击的口径,
 *   annotate/boxGeometry.ts)才关,松开那一刻关,图上的手势在按下时看到的还是面板开着、竖带画着面板的范围
 *   (点图上别的东西也是关:点只选中,不开新的)。拖开再松(平移图窗、拖副图滚动条、拖选文字……)不关:
 *   写到一半去看图,草稿留着;按下时焦点在面板里、拖完焦点落到了不打字的地方(图上按下会让出输入框的焦点),
 *   还给面板里原来那一处,接着打字。滚轮缩放、副图滚动本来就没有按下,也不关。不算「点面板外」的按下:
 *   按在元素自己的滚动条上、按在带 data-feedback-keep 的控件上(副图 band 的缩放按钮),正等你在主图上拖一段时
 *   按在主图上(带 data-feedback-await;补认的日期,点一根 = 一天)、按在副图 band 上当前行横杠的端头上(./pressKeep.ts,
 *   KlineChart.vue 登记;拖它是拨那一头),它们也照上面还焦点;
 *   主图上按住 Shift 的按下被复制手势在更早一站截下(./shiftCopyGesture.ts),到不了这里。监听在每次打开后
 *   setTimeout(0) 才挂上,打开它的那次点击、拖选松手都碰不到它;显示栏的 feedback 按钮
 *   (data-feedback-opener)除外,它自己管开关;对照窗(data-feedback-aside,./AtomPeek.vue)里的按下也除外:
 *   不关面板,焦点也不还回面板(窗取得焦点时 ← / → 翻);
 * - 保存不了时标出缺什么(试过保存之后才标);app 还在跑(这只股票的现算结果还没回来)、没跑成等存不进去的原因
 *   随时写在面板里,免得按了 Enter 看不出为什么没存。条件都满足却没存成时兜底写 not saved,草稿一改就撤掉
 *   (否则补齐缺的东西之后它会一直挂着)。原话还没有一行有字、或面板里正写着存不进去的原因(not saved 除外)时,
 *   save(与 all / only this)是灰的、点不了,悬停写原因;Enter 照旧试存、标出缺什么(规格
 *   `.scratch/def-nearby-gray-disabled/spec.md` D14、D17);
 * - 没有没存的改动(fb.dirty 为假)时 save 也是灰的;有就写 `unsaved`(还缺字、save 灰着时也写:这时点面板外同样不关,
 *   要看得出为什么)。重新打开一条存过的,看这里就知道存没存上;
 * - 页脚的 cancel 一直点得了:关掉面板,这次打开后改的都不存。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useFeedbackStore, type PanelProblem } from '../stores/feedback'
import { useBandCutStore } from '../stores/bandCut'
import { useAnnotationStore } from '../stores/annotation'
import { useViewStore } from '../stores/view'
import { useAppLinkStore } from '../stores/appLink'
import { useAtomPeekStore } from '../stores/atomPeek'
import { useAtomLocateStore } from '../stores/atomLocate'
import type { DayReply, FeedbackTarget } from '../annotate/model'
import { DAY_CHOICES, dayVerdictReply } from '../annotate/questions'
import { feedbackStatusTip, tagHint, type IssueChoice } from '../annotate/feedback'
import { bi, biJoin, rawTip, tipText, type Bi } from '../i18n/tipText'
import { isDrag } from '../annotate/boxGeometry'
import {
  cannotSaveYet, clampToViewport, isOnScrollbar, keepsKeyInPanel, NOTE_MAX_H, OWN_KEYS, panelKeyAction, placePanel, typesText,
  type PanelAnchor, type Pt, type Size,
} from './feedbackPanel'
import LinesEditor from './LinesEditor.vue'
import { pressKept } from './pressKeep'

const props = defineProps<{
  /** node 对到的用户特征名(同 band 表头里写的);没有为 null */
  featureOf: (node: string) => string | null
  /** 默认落点要用的竖带与显示栏(视口坐标);量不出来时为 null,面板落在视口底部正中 */
  anchor: PanelAnchor | null
}>()
const emit = defineEmits<{
  /** 鼠标移到某个 node 按钮上(给出 node),或移开(null):父组件把对应 band 加亮 */
  (e: 'hover-node', node: string | null): void
}>()

const fb = useFeedbackStore()
const bandCut = useBandCutStore()
const ann = useAnnotationStore()
const view = useViewStore()
const appLink = useAppLinkStore()
const peek = useAtomPeekStore()
/** 编辑器的 places n、提示列表里特征的处数:一处引用的字或特征名指的特征被引用几处、打开它的对照窗(先翻到别处:
 *  正在改的这一条就在主图上) */
const places = { count: (word: string) => peek.countOf(word),
                 open: (word: string) => { peek.open(word, { from: fb.panelHints?.selfId ?? null }) } }
/** 工具行的 locate:去侧栏 feedback 页里光标挨着的那处引用指的特征的那一组(面板不关、草稿不动) */
const atomLocate = useAtomLocateStore()
const locate = { can: (word: string) => atomLocate.canLocate(word), go: (word: string) => { atomLocate.locate(word) } }

const DRAG_TIP = bi('drag to move the panel', '拖动挪开面板')
const SYMBOL_TIP = bi('symbol', '股票代码')
const DELETE_TIP = bi('delete this feedback now (key: Delete)', '立刻删掉这条 feedback（按键：Delete）')
const STATUS_KEY_TIP = bi('does the current app still buy in this range', '当前 app 在这段里还买不买')
const POS_INSIDE_TIP = bi('a positive sample of the current pattern on this symbol falls in this range; saving is still allowed',
  '这只股票上当前 pattern 的一个 positive sample 落在这段里；照样可以存')
const PLACES_TIP = bi('places sharing this issue', '共享这条 issue 的处数')
const NEED_TIP = bi('missing before it can be saved', '存之前还缺这一项')
const CHOICE_TIP = bi('this issue is shared and you changed it: pick all or only this',
  '这条 issue 是共享的，你改了它：在 all 和 only this 里选一个')
const UNSAVED_TIP = bi('what is here is not saved yet: clicking outside keeps the panel open; Esc or cancel drops it',
  '这里的内容还没存：点面板外面不会关；按 Esc 或点 cancel 就不要了')
const NOTHING_NEW_TIP = bi('no changes to save; Esc closes', '没有要存的改动；Esc 关面板')
const CANCEL_TIP = bi('cancel: close and drop what is not saved here (Esc closes too). What was saved on the spot stays: a finished 定义, '
  + 'a renamed 特征, upheld / cleared', 'cancel：关掉面板，这里没存的改动都不要（按 Esc 也能关）。当场就存下的照留：写完的定义、特征改名、upheld / cleared')
const SAVE_TIP = bi('save (Enter); Shift+Enter starts a new line; Esc closes without saving',
  '保存（Enter）；Shift+Enter 另起一行；Esc 不保存直接关')
/** 打开面板先要选的那件事:想说的是哪一种,就用哪个操作(写在 nodes 的悬停里)。括号里是这种话多半落到哪;最后改哪里由
 *  annotation-round 看图定(怎么读见它的 references/line-heads.md)。前端不认走势,不写具体 node。 */
const WHICH_TIP = bi('Which of these do you want to say? Do what its line says:\n'
  + '- the app found this segment right, it just looks bad (too long, too messy) → click its node; leave the dates that show up '
  + 'alone (mostly a where)\n'
  + '- two segments do not fit together → click both nodes onto one line (mostly the relation between them)\n'
  + '- the segment is there, but the app starts or ends it on the wrong day → click its node, then move the date that shows up '
  + '(the detector)\n'
  + '- there is no such segment here, the app took something else for it → click its node, then deny (the detector)\n'
  + '- what your reason is about happened only on certain days → +stretch, then drag those days; '
  + 'if they all lie in one segment you may put its node on too\n'
  + '- your words already say which segment → node or no node, both fine; you cannot tell which → no node\n'
  + 'Which days are wrong to buy on is not said here: that is the date range at the top',
  '你想说的是哪一种，就照哪一行做：\n'
  + '- 这一段 app 没认错，只是走势不好（如太久、太乱）→ 点它的 node，点上后出现的日期不动（多半是 where 的问题）\n'
  + '- 两段比起来不对 → 两段的 node 都点、挂在同一行（多半是两段之间关系的问题）\n'
  + '- 有这一段，但 app 把它的开头或结尾切错了 → 点它的 node，再拨点上后出现的日期（detector 的问题）\n'
  + '- 这里没有这一段，app 把别的走势认成了它 → 点它的 node，再点 deny（detector 的问题）\n'
  + '- 理由讲的走势只出在某几天 → 点 +stretch，再在主图上拖出那几天；这几天都在某一段里的，它的 node 也可以一起挂\n'
  + '- 话里已经说清是哪一段 → 挂不挂 node 都行；说不清是哪一段 → 不挂\n'
  + '哪几天不该买不在这里说，看最上面的日期')
const NODES_TITLE = biJoin([WHICH_TIP, bi("nodes: every node of the app, in band order; click one to put it on the current "
  + "line's 行首 (whether or not it already has text; for a new line use Shift+Enter or +line), click again to take it off; "
  + 'a line may carry several nodes',
  'nodes：app 的全部 node，按 band 的顺序；点一个挂到当前这一行的行首上（写没写字都挂这一行；要另起一行用 Shift+Enter 或 +line），'
  + '再点一次拿掉；一行可以挂几个 node')], '\n')
const STRETCH_ROW_TITLE = bi('stretch: for when what your reason is about happened only on certain days, however the app cuts its '
    + 'segments (not which days are wrong to buy on: that is the date range at the top). It puts a 现象时段 on the line, not a node, '
    + 'without saying how any node is cut. For anything else see nodes above',
  'stretch：理由讲的走势只出在某几天、和 app 怎么分段无关时用它（不是说哪几天不该买，那个看最上面的日期）；'
    + '挂上的是现象时段，不是 node，不表态任何 node 怎么切。想说别的，看上面 nodes 的说明')
const LINES_TITLE = bi('what is wrong with buying here, in your own words, one line per point; at least one line needs text. '
  + 'Points about different segments go on different lines, each with its own node or stretch; a comparison of two segments is '
  + 'one line with both nodes. '
  + 'Enter saves; Shift+Enter or +line starts a new line',
  '这里买有什么不对，用你自己的话写，一点一行；至少一行要有字。各讲各的段就分行写，每一行挂自己的 node 或 stretch；拿两段来比的写在一行，两个 node 都挂。'
  + 'Enter 保存；Shift+Enter 或 +line 另起一行')
const LEGACY_TITLE = bi('nodes this feedback pointed at before it had lines; they are not put on any line for you',
  '这条 feedback 还没分行时点出的 node；不会替你挂到任何一行上')
const LEGACY_HINT = bi('put this node on the 行首 of the line the cursor is in (even if the line has text); '
  + 'click again to take it off',
  '把这个 node 挂到光标所在那一行的行首上（这一行写了字也挂）；再点一次拿掉')
const UNPLACED_HINT = bi('these old nodes are on no line; saving with 行首 or 主动引用 drops them. Put them on a line to keep them',
  '这些旧 node 不在任何一行上；带着行首或主动引用存，就会丢掉它们。要留着就把它们挂到某一行上')
const LEAVES_HINT = bi('this place shares an issue with other places; saved with 行首 or 主动引用 it leaves that issue '
  + '(like only this): the other places keep theirs',
  '这一处和别的几处共享一条 issue；带着行首或主动引用存，它就离开那条 issue（同 only this）：别的几处保留各自的')
const ISSUES_TITLE = bi('issues already written under this pattern, across symbols, latest first; '
  + 'pick one to share it here: its nodes and note fill in',
  '这个 pattern 下已经写过的 issue，跨股票，最近的在前；挑一条在这里共享它：它的 node 和 note 会填进来')
const ISSUE_HINT = bi('share this issue here; click again to stop sharing', '在这里共享这条 issue；再点一次不再共享')
const SHARE_HINT = bi('places using this issue, this one included; the note or nodes here differ from the other places',
  '用着这条 issue 的处数，含这一处；这里的 note 或 node 和别的几处不同')
const SHARE_ALL_LINES = bi('change the shared line at every place using it to the words written here; '
  + 'each place keeps its own 行首',
  '把用着这一行的每一处的那一行都改成这里写的字；行首各处各管各的')
const SHARE_ONLY_LINES = bi('save the changed line only here, as a line of its own; the other places keep theirs',
  '改了的这一行只存到这一处，另立成单独的一行；别的几处保留各自的')
const SHARE_ALL_ISSUE = bi('change every place of this issue to the note and nodes written here',
  '把这条 issue 的每一处都改成这里写的 note 和 node')
const SHARE_ONLY_ISSUE = bi('save only this place, as a new issue of its own; the other places keep what they have',
  '只存这一处，另立成一条新的 issue；别的几处保留原样')
/** shared by n places 的悬停:旧形状是连着的 issue;共享的一行写是第几行、各有几处 */
const shareTitle = computed<Bi>(() => (fb.panelNew
  ? bi(`${fb.panelShareLines.map(c => `line ${c.line + 1}: ${c.places} places`).join('; ')}, this one included; `
       + 'you changed the words of a line other places share',
       `${fb.panelShareLines.map(c => `第 ${c.line + 1} 行：${c.places} 处`).join('；')}，含这一处；`
       + '你改了别处也共享的一行的字')
  : SHARE_HINT))
const TARGET_HINT: Record<FeedbackTarget, Bi> = {
  point: bi('one buy point', '一个 buy point'),
  family: bi('one family of hits: from its first to its last buy point', '一族 hit：从它的第一个 buy point 到最后一个'),
  range: bi('a range dragged on the chart', '在图上拖出的一段日期'),
}
const PROBLEM_TEXT: Record<PanelProblem, string> = {
  note: 'text', nodes: 'nodes',
  range: 'range', after_train_end: 'range', point: 'range', family_start: 'family_start', reference: 'reference',
  cut: 'cut',
}
const PROBLEM_HINT: Record<PanelProblem, Bi> = {
  note: bi('write something on at least one line first', '先在至少一行里写点字'),
  nodes: bi('nodes must be distinct', 'node 不能重复'),
  range: bi('start must not be after end', '起点不能晚于终点'),
  after_train_end: bi('end must not be after the end of the 训练段', '终点不能晚于训练段的末尾'),
  point: bi('a point is a single day', 'point 只能是一天'),
  family_start: bi('a family needs its start date', 'family 要有起始日期'),
  reference: bi('needs the 基准 event 起止 of the hits buying here; none found',
    '要用这里在买的 hit 的基准 event 起止；一个都没找到'),
  cut: bi('a 切法 on a 行首 now overlaps another 切法记录 of the same node on this symbol; '
    + 'only one may cover a span of days: move it back, or press Backspace on its dates',
    '行首上的一个切法现在和这只股票上同一 node 的另一份切法记录重叠；同一段日子只能有一份：拨回去，或在它的日期上按 Backspace'),
}
type Reason = 'app running' | 'app failed' | 'no app_ver' | 'no pattern' | 'not saved'
const REASON_HINT: Record<Reason, Bi> = {
  'app running': bi('the app is still running on this symbol; save after it finishes', 'app 还在这只股票上跑；跑完再存'),
  'app failed': bi('could not run the app on this symbol, so this feedback cannot be saved',
    '没能在这只股票上跑 app，所以这条 feedback 存不了'),
  'no app_ver': bi('the app run did not report its version, so this feedback cannot be saved',
    '这次跑 app 没报出它的版本，所以这条 feedback 存不了'),
  'no pattern': bi('pick a current pattern first', '先选一个当前 pattern'),
  'not saved': bi('not saved; reload the page and try again', '没存上；刷新页面再试'),
}

const p = computed(() => fb.panel)
/** 日期范围的悬停:范围管什么、改起止怎么改(改已有的那条时才有后半句) */
const SPAN_HINT_BASE = bi('start – end: the app should not buy on any day in this range; if only some days are wrong, cover only '
  + 'those. If a later app stops buying on part of it, no need to shorten it. Which part of the chart your reason is about goes '
  + 'in nodes or stretch',
  '起 – 止：app 在这段日子里哪天买都不对；只有其中几天不对，就只圈那几天。以后的 app 在其中一部分日子不买了，也不用改短。'
  + '理由讲的是哪一段走势，在 nodes 或 stretch 里说')
const SPAN_HINT_EDIT = bi(". To change it: turn on feedback (Shift+F), then drag the left or right edge of this feedback's band",
  '。要改它：点亮 feedback（Shift+F），再拖这条 feedback 的竖带的左边或右边')
const SPAN_HINT = computed<Bi>(() => (p.value?.editingId ? biJoin([SPAN_HINT_BASE, SPAN_HINT_EDIT]) : SPAN_HINT_BASE))
/** 正在改的这条反馈在当前 app 下的状态(新拖的还没存,没有) */
const status = computed(() => (p.value?.editingId ? fb.statusById[p.value.editingId] ?? null : null))
const statusTip = computed(() => feedbackStatusTip(status.value))
/** 会话原因标签:接口给了就挂(挂不挂后端已判过) */
const tag = computed(() => status.value?.tag ?? null)
/** skill 判的日子(状态按天拆开的 skill_upheld / skill_cleared),按日期排 */
const skillDays = computed(() => {
  const d = status.value?.days
  if (!d) return []
  return [...(d.skill_upheld ?? []).map(date => ({ date, value: 'skill_upheld' as const })),
          ...(d.skill_cleared ?? []).map(date => ({ date, value: 'skill_cleared' as const }))]
    .sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0))
})
const SKILL_ROW_TIP = bi('skill: days annotation-round judged by comparing them with the day you marked, which you have not judged yourself; '
                         + 'they do not count as fixed. Click upheld or cleared to say it yourself',
                         'skill：annotation-round 拿你标的那天比着判过、你还没亲口评的日子；它们不算改好了。点 upheld 或 cleared 就是你自己说的')
const SKILL_VALUE_TIP = {
  skill_upheld: bi('skill_upheld: annotation-round judged this day still has the problem you wrote',
                   'skill_upheld：annotation-round 判这天还带着你说的毛病'),
  skill_cleared: bi('skill_cleared: annotation-round judged this day does not have the problem you wrote',
                    'skill_cleared：annotation-round 判这天不带你说的毛病'),
}
const SAY_TIP: Record<DayReply, Bi> = {
  upheld: bi('upheld: you say this day still has the problem (it still counts against this feedback)',
             'upheld：你说这天还带着这个毛病（还算这条 feedback 的错）'),
  cleared: bi('cleared: you say this day does not have the problem (it does not count against this feedback)',
              'cleared：你说这天不带这个毛病（不算这条 feedback 的错）'),
}
const YOURS_TIP = bi('you: what you just said about this day', 'you：你刚对这一天说的')
const YOURS_UNDO_TIP = bi('undo: take it back; the day goes back to what annotation-round judged', 'undo：撤回，这天回到 annotation-round 判的')
/** 刚在这一行点的那一下(撤回要删的那条记录);换一条反馈就收起 */
const lastYours = ref<{ id: string; date: string; value: DayReply } | null>(null)
watch(() => p.value?.editingId, () => { lastYours.value = null })
function sayDay(date: string, value: DayReply): void {
  const fid = p.value?.editingId
  const pattern = ann.currentPattern
  if (!fid || pattern === null) return
  const id = ann.saveAnswer('reply', rid => ({ ...dayVerdictReply(pattern, fid, date, value, rid) }))
  if (id) lastYours.value = { id, date, value }
}
function undoYours(): void {
  if (lastYours.value) ann.deleteAnswer('reply', lastYours.value.id)
  lastYours.value = null
}
const spanText = computed(() => (p.value ? (p.value.start === p.value.end ? p.value.start
                                                                          : `${p.value.start} – ${p.value.end}`) : ''))
/** 当前拓扑里有的 node(记录里留着、当前 app 已没有的 node 按钮另标) */
const known = computed(() => new Set((view.effectivePattern?.topology.nodes ?? []).map(n => n.node_id)))
const NOT_IN_APP_TIP = bi('not in the current app', '当前 app 里没有')
/** node 按钮挂不上(点不了)时的悬停:块里的日期要从这只股票的现算结果取 */
const NODE_OFF_TIP = bi('cannot put it on a 行首 yet: the app is still running on this symbol, or could not run',
  '还挂不上行首：app 还在这只股票上跑，或者跑不起来')
/** node 按钮的悬停:当前 app 已没有的写明;否则写点它是在说什么(当前行已挂着的写再点拿掉),下面是 mapping 里这个 node 的
 *  原话(数据,两版相同;没有就不写) */
function nodeTitle(n: string): Bi {
  if (!known.value.has(n)) return NOT_IN_APP_TIP
  const what = fb.panelCurNodes.includes(n)
    ? bi(`${n}: the current line is about it; click again to take it off`, `${n}：当前这一行讲的是它；再点一次拿掉`)
    : bi(`${n}: click to say the current line is about the chart in ${n}; this says nothing about whether the app cut it right`,
         `${n}：点上，就是说当前这一行讲的是 ${n} 这里的走势；不评 app 切得对不对`)
  const note = appLink.mapping?.notes?.[n]
  return note ? biJoin([what, note], '\n') : what
}

// 试过保存之后才标缺什么;每打开一次清掉
const tried = ref(false)
const failed = ref(false)
const shownProblems = computed<PanelProblem[]>(() => (tried.value ? fb.problems : []))
/** need 一行里各项的悬停:cut 另写出是哪几个 node */
function problemHint(q: PanelProblem): Bi {
  return q === 'cut' ? biJoin([fb.panelClash.join(', '), bi(': ', '：'), PROBLEM_HINT.cut]) : PROBLEM_HINT[q]
}
/** 试过保存、别的都不缺、只差在 all / only this 里选一个 */
const shownChoice = computed(() => tried.value && !fb.problems.length && fb.panelNeedsChoice)
/** 存不进去、又不是面板里缺东西的原因:随时写出来(app 还在跑等),试过保存仍没存时兜底写 not saved。 */
const reason = computed<Reason | null>(() => {
  const cur = p.value
  if (!cur) return null
  const run = view.linkedRun
  if (!run || run.symbol !== cur.symbol) return appLink.runStatus === 'load_failed' ? 'app failed' : 'app running'
  if (!run.scan?.app_ver) return 'no app_ver'
  if (ann.currentPattern === null) return 'no pattern'
  return failed.value && !fb.problems.length ? 'not saved' : null
})
/**
 * save(与 all / only this)此刻点不了的原因,点得了为 null。只看面板上此刻就看得见的:没有没存的改动,和点了一定存不进去的两样
 * (规格 `.scratch/def-nearby-gray-disabled/spec.md` D14):原话还没有一行有字(problems 的 note,和 save 用同一份判据),
 * 存不进去的原因正写在面板里(app 还在跑等;not saved 不算,它只说上次没存成)。别的缺项照旧试过保存才标出来,按钮不灰。
 * 灰着时 Enter 照旧试存、标出缺什么(D17)。
 */
const saveOff = computed<Bi | null>(() => {
  const why = fb.problems.includes('note') ? PROBLEM_HINT.note
    : reason.value && reason.value !== 'not saved' ? REASON_HINT[reason.value] : null
  return why ? cannotSaveYet(why) : fb.dirty || fb.panelNeedsChoice ? null : NOTHING_NEW_TIP
})

/** `+stretch` 的悬停:等着拖时写等什么;当前行挂着时写再点拿掉;否则写它是什么、怎么挂 */
const STRETCH_WAIT_TIP = bi('waiting for a drag on the 主图 (a click is one day) for a 现象时段 on the current line; '
    + 'Esc or a click here stops waiting',
  '正等你在主图上拖一段（点一下算一天），给当前这一行挂现象时段；按 Esc 或再点这里就停止等待')
const STRETCH_ON_TIP = bi('+stretch: the current line has a 现象时段; click to take it off',
  '+stretch：当前这一行挂着现象时段；点一下拿掉')
const STRETCH_OFF_TIP = bi('+stretch: say that what this line is about happened only on certain days, without saying how any node is cut. '
    + 'Click, then drag a span on the 主图 (a click is one day); it goes on the current line '
    + '(whether or not it already has text), together with its nodes if it has any',
  '+stretch：说这一行讲的走势只出在某几天，不表态任何 node 怎么切。点一下，再在主图上拖一段（点一下算一天）；'
    + '挂到当前这一行（写没写字都挂这一行），已经挂了 node 的可以一起挂')
const plusStretchTitle = computed<Bi>(() => (fb.stretchWaiting ? STRETCH_WAIT_TIP
  : fb.panelCurStretch ? STRETCH_ON_TIP : STRETCH_OFF_TIP))
/** 点 `+stretch`:拿掉当前行的现象时段时把光标放回那一行(按钮按下不夺焦点) */
function toggleStretch() {
  const i = fb.toggleStretch()
  if (i >= 0) void editor.value?.focusLine(i)
}
// 现象时段拖完、挂上了:光标落到挂上的那一行(当前行)
watch(() => fb.stretchLanded, () => { const p = fb.panel; if (p) void nextTick(() => editor.value?.focusLine(p.cur)) })

/** 点一个 node 按钮(挂到行首或拿掉),随后把光标放进挂到的那一行的原话里:按钮按下不夺焦点,
 *  光标在原话里不妨碍接着点别的 node。 */
function toggleNode(n: string) {
  const i = fb.toggleNode(n)
  if (i >= 0) void editor.value?.focusLine(i)
}

/** cancel:关掉不存,定义面板里正写着的也不要;不管上面叠着什么(提示列表、等你在图上拖一段)都直接关。 */
function cancel() {
  editor.value?.dropDef()
  fb.close()
}

/** 保存;choice 是点 all / only this 时给的。只差没选 all / only this 时不算「没存成」(need 一行已经说了)。 */
function trySave(choice: IssueChoice | null = null) {
  tried.value = true
  const waiting = !choice && !fb.problems.length && fb.panelNeedsChoice
  failed.value = !fb.save(choice) && !waiting
}


// ── 位置:默认靠在竖带旁、贴住显示栏上沿;拖过就停在拖到的地方 ──
const root = ref<HTMLElement | null>(null)
const editor = ref<InstanceType<typeof LinesEditor> | null>(null)
const viewport = (): Size => ({ w: window.innerWidth, h: window.innerHeight })
const anchorOr = (): PanelAnchor => props.anchor ?? { band: null, bottom: window.innerHeight, left: 0, right: window.innerWidth }
function size(): Size {
  const r = root.value?.getBoundingClientRect()
  return { w: r?.width ?? 0, h: r?.height ?? 0 }
}
/** 这一次打开里用户拖到的左上角;没拖过为 null(跟着默认位置走) */
const dragged = ref<Pt | null>(null)
const pos = ref<Pt>(placePanel(anchorOr(), { w: 0, h: 0 }))
function place() {
  pos.value = dragged.value ? clampToViewport(dragged.value, size(), viewport()) : placePanel(anchorOr(), size())
}

// 按住页头拖动:页头里的按钮(delete)照常点;按下时 preventDefault,不选中文字、不夺焦点(方向键照旧走)
let grab: { dx: number; dy: number } | null = null
function onHdrDown(e: MouseEvent) {
  if (e.button !== 0) return
  if (e.target instanceof Element && e.target.closest('button')) return
  e.preventDefault()
  grab = { dx: e.clientX - pos.value.x, dy: e.clientY - pos.value.y }
  window.addEventListener('mousemove', onDragMove)
  window.addEventListener('mouseup', endDrag)
}
function onDragMove(e: MouseEvent) {
  if (!grab) return
  dragged.value = clampToViewport({ x: e.clientX - grab.dx, y: e.clientY - grab.dy }, size(), viewport())
  pos.value = dragged.value
}
function endDrag() {
  grab = null
  window.removeEventListener('mousemove', onDragMove)
  window.removeEventListener('mouseup', endDrag)
}
/** 面板里的东西变了:各行原话先长到位,再重新定位(默认位置是底边贴住显示栏,变高就往上长) */
function fit() { editor.value?.growAll(); place() }

// ── 点面板外就关(点一下才关,拖动不关):每次打开后隔一轮才挂上 ──
let armTimer: ReturnType<typeof setTimeout> | null = null
/** 面板外的这一次按下:按在哪(视口坐标)、那时开着的是第几次打开的面板、焦点原来在面板里的哪一处(不在为 null)、
 *  是不是不算「点面板外」的按下(滚动条、带 data-feedback-keep 的控件:松手也不关) */
let press: { x: number; y: number; opens: number; focus: HTMLElement | null; keep: boolean } | null = null
function onDocDown(e: MouseEvent) {
  press = null
  const t = e.target as Node | null
  if (root.value && t && root.value.contains(t)) return
  // 显示栏的 feedback 按钮自己管开关;对照窗里的按下不关面板、焦点也不要回来(窗里要 ← / → 翻)
  if (t instanceof Element && t.closest('[data-feedback-opener], [data-feedback-aside]')) return
  const keep = (t instanceof Element
    && (!!t.closest('[data-feedback-keep]') || isOnScrollbar(t.getBoundingClientRect(), t, e.clientX, e.clientY)
        || (!!fb.awaiting && !!t.closest('[data-feedback-await]')))) || pressKept(e)
  const a = document.activeElement
  press = { x: e.clientX, y: e.clientY, opens: fb.opens, keep,
            focus: a instanceof HTMLElement && root.value?.contains(a) ? a : null }
}
/** 松手:没拖开(按下处 DRAG_PX 以内)就是点了面板外,没有没存的改动才关(有就留着,焦点归他点的地方);拖开了不关,焦点还回
 *  面板。期间又开了别的面板就不管。 */
function onDocUp(e: MouseEvent) {
  const pr = press
  press = null
  if (!pr || fb.opens !== pr.opens) return
  if (!pr.keep && !isDrag(pr.x, pr.y, e.clientX, e.clientY)) { if (!fb.dirty) fb.close(); return }
  const a = document.activeElement
  const away = !a || !(root.value?.contains(a) ?? false)
  if (pr.focus?.isConnected && away && !typesText(a as HTMLElement | null)) pr.focus.focus({ preventScroll: true })
}
function disarm() {
  if (armTimer) { clearTimeout(armTimer); armTimer = null }
  press = null
  document.removeEventListener('mousedown', onDocDown, true)
  document.removeEventListener('mouseup', onDocUp, true)
}
function arm() {
  disarm()
  armTimer = setTimeout(() => {
    armTimer = null
    document.addEventListener('mousedown', onDocDown, true)
    document.addEventListener('mouseup', onDocUp, true)
  }, 0)
}

// ── 按键:Enter 保存、Esc 退一层(没有叠着的层就关面板) ──
function editable(el: HTMLElement | null): boolean {
  return !!el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable)
}
function onKey(e: KeyboardEvent) {
  const t = e.target instanceof HTMLElement ? e.target : null
  // 原话编辑器里 def 打开的定义面板(./DefinitionPanel.vue,DOM 上在面板里)写定义的那一格同面板外的框:Enter 换行、Esc 放弃
  // 这次改动都归那一格
  const inDefPanel = !!t?.closest('[data-def-panel]')
  const outside = !!t && !(root.value?.contains(t) ?? false)
  const act = panelKeyAction(e, (editable(t) && (inDefPanel || outside)) || (outside && !!t.closest(OWN_KEYS)))
  if (!act) return
  // 有没存的、去选中了图上另一处:Enter 是对那一处打开(KlineChart.vue 接,换之前先问),不是把这里写了一半的存掉
  if (act === 'save' && (outside || !t) && fb.selMoved && (fb.selTarget || bandCut.target)) return
  e.preventDefault()
  e.stopPropagation()
  if (act === 'back') fb.escape()
  else if (act === 'save' && t?.dataset.testid === 'feedback-cancel') cancel()       // 焦点在 cancel 上时 Enter 是按它
  else if (act === 'save' && !editor.value?.takeEnter()) trySave(null)     // 提示列表开着时 Enter 是挑提示
}
/**
 * 焦点在面板里时的守卫(面板根上的冒泡监听):面板里的元素先接到这一下(note 打字;元素自己的按键处理照常),
 * 到这里就不再往页面的全局快捷键传;空格在不打字的地方不做浏览器默认的「点一下」。修饰键本身照常往下传。
 */
function onInsideKey(e: KeyboardEvent) {
  if (!keepsKeyInPanel(e)) return
  e.stopPropagation()
  if (e.key === ' ' && !typesText(e.target instanceof HTMLElement ? e.target : null)) e.preventDefault()
}

// 关旧开新(组件不卸载)时同步重挂外部点击的监听、清掉保存提示、回到默认位置
watch(() => fb.opens, () => {
  tried.value = false
  failed.value = false
  arm()
  endDrag()
  dragged.value = null
  void nextTick(fit)
}, { flush: 'sync' })
// 竖带、显示栏挪了(按键走动带出的平移、改尺寸):没拖过的面板跟着回到默认位置
watch(() => props.anchor, () => place(), { deep: true })
// 草稿改过了:上一次「试过保存没存成」的兜底提示(not saved)不再作数,等下一次保存再说
watch(() => [p.value?.lines, p.value?.legacy, p.value?.link, p.value?.cuts], () => { failed.value = false })
// node 按钮、issues 的条数变了,行数、行首、原话变了(换行长高),面板变高:重新定位
watch(() => [fb.panelNodes.length, p.value?.lines, fb.panelIssues.length, fb.panelNeedsChoice,
             fb.panelUnplaced.length, fb.panelLeaves],
      () => { void nextTick(fit) })

// 面板的尺寸不管因为什么变了(变宽、变高、字体加载),都重新定位:默认位置要按真实宽高贴住竖带与显示栏。
// 推到下一帧再摆:摆位改了 left,靠近视口右边时宽度会跟着变,同一帧里摆会触发 ResizeObserver 的循环警告
let ro: ResizeObserver | null = null
onMounted(() => {
  arm()
  fit()
  window.addEventListener('keydown', onKey, true)
  if (root.value && typeof ResizeObserver !== 'undefined') {
    ro = new ResizeObserver(() => requestAnimationFrame(() => { if (root.value) place() }))
    ro.observe(root.value)
  }
})
onBeforeUnmount(() => {
  ro?.disconnect()
  ro = null
  disarm()
  endDrag()
  window.removeEventListener('keydown', onKey, true)
  emit('hover-node', null)
})
</script>

<style src="./annotationPanel.css"></style>

<style scoped>
/* z-index 压过图上的悬停提示(ECharts 的 tooltip 挂在 body 上,z-index 9999999):点记号打开面板时鼠标还停在
   记号上,提示不压下去就盖住面板 */
.fb-panel {
  position: fixed; z-index: 10000000; min-width: 260px; max-width: 460px; padding: 8px 10px;
  background: #fff; border: 1px solid var(--line-strong); border-radius: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18); color: var(--ink);
}
.fb-drag { cursor: move; }
.fb-drag button { cursor: pointer; }
.fb-kv { grid-template-columns: 72px 1fr; }
.fb-line { display: flex; align-items: center; gap: 6px; margin: 0 0 6px; }
/* skill 判的日子:一天一组(日期、skill 判的值、两个改判按钮),多了折行,再多在这一行里滚动(高度待验证) */
.fb-skill { flex-wrap: wrap; max-height: 14em; overflow-y: auto; }
.fb-skill-day { display: inline-flex; align-items: center; gap: 4px; padding-right: 6px; }
.fb-foot { margin: 6px 0 0; }
.fb-node { display: inline-flex; align-items: center; gap: 4px; }
.fb-node.gone { border-style: dashed; }
/* +stretch 正等你在主图上拖一段:虚线黑框(同行首块上 add 的等待) */
.ann-btn.waiting { border: 1.5px dashed var(--ink); }
/* 可挑的 issue:一条一行,多了在框里滚动;连着的那条黑边加左侧黑条(同按下的按钮:靠黑边认,不靠颜色) */
.fb-issues { display: flex; flex-direction: column; gap: 3px; max-height: 138px; overflow-y: auto; min-width: 0; }
.fb-issue {
  display: flex; flex-wrap: wrap; align-items: center; gap: 4px; padding: 2px 6px; text-align: left; cursor: pointer;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; color: var(--ink); font: inherit;
}
.fb-issue.on { border-color: var(--ink); box-shadow: inset 4px 0 0 var(--ink); padding-left: 9px; }
.fb-chip { padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; }
.fb-issue-note {
  display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden;
  min-width: 0; white-space: pre-wrap;
}
.fb-places { white-space: nowrap; }
.fb-feat { font-family: system-ui, sans-serif; font-weight: 400; }
</style>
