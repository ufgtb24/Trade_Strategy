<template>
  <div ref="root" class="feedback-page" data-testid="feedback-page">
    <div v-if="sessionProblem" class="fb-head" data-testid="feedback-session-problem" :title="tipText(sessionProblemTip)">
      <span class="ann-k">session ledger:</span> <span class="ann-k">{{ sessionProblem }}</span>
    </div>
    <div v-if="fb.loading" class="fb-head" data-testid="feedback-loading">
      <span class="ann-k" :title="tipText(LOADING_TIP)">loading</span>
    </div>
    <div v-else-if="fb.error" class="fb-head" data-testid="feedback-status-error" :title="rawTip(fb.error)">
      <span class="ann-k">status</span> <span class="ann-k">load_failed</span>
    </div>
    <div v-else-if="fb.reason" class="fb-head" data-testid="feedback-no-app" :title="tipText(fb.reasonBi)">
      <span class="ann-k">app</span> <span class="ann-k">null</span>
    </div>
    <span v-if="!rows.length" class="ann-nil" data-testid="feedback-empty">empty</span>
    <!-- data-feedback-keep(页头按钮、各组的小三角):作答面板开着时收起、展开不算「点面板外」,面板不关 -->
    <div v-else class="ann-hdr">
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="feedback-collapse-all" data-feedback-keep
              :data-all-collapsed="String(allCollapsed)" :title="tipText(allCollapsed ? EXPAND_ALL_TIP : COLLAPSE_ALL_TIP)"
              @click="collapse.setAll('feedback', scope, !allCollapsed)">{{ allCollapsed ? 'expand all' : 'collapse all' }}</button>
    </div>
    <ul v-if="rows.length" class="fb-list">
      <li v-for="g in groups" :key="g.key" :class="['fb-group', { on: holdsSelected(g), located: located === g.key }]" data-testid="feedback-group"
          :data-key="g.key" :data-kind="g.kind" :data-places="g.rows.length" :data-collapsed="String(isCollapsed(g))"
          :data-located="String(located === g.key)"
          :data-selected="String(holdsSelected(g))">
        <div class="fb-ghead">
          <div class="ann-row">
            <button type="button" class="ann-btn fb-tri" data-testid="feedback-group-collapse" data-feedback-keep
                    :title="tipText(collapseTip(g))"
                    @click="collapse.toggle('feedback', scope, g.key)">{{ isCollapsed(g) ? '▸' : '▾' }}</button>
            <template v-if="g.kind === 'issue'">
              <span v-for="n in g.nodes" :key="n" class="ann-sym fb-node"
                    data-testid="feedback-row-node">{{ n }}</span>
              <span v-if="!g.nodes.length" class="ann-nil" data-testid="feedback-row-nodes-none"
                    :title="tipText(NODES_NONE_TIP)">none</span>
            </template>
            <span v-else class="ann-k" data-testid="feedback-group-kind" :title="tipText(KIND_TIP[g.kind as 'feature' | 'line'])">{{ g.kind }}</span>
            <span v-if="g.kind === 'feature'" class="ann-biz" data-testid="feedback-group-text">{{ g.text }}</span>
            <span class="ann-grow" />
            <span class="fb-counts">
              <span class="ann-k" data-testid="feedback-group-places"
                    :title="tipText(PLACES_TIP[g.kind])">places {{ g.rows.length }}</span>
              <span class="ann-k" data-testid="feedback-group-matched"
                    :title="tipText(MATCHED_TIP)">matched {{ countOf(g, 'matched') }}</span>
              <span class="ann-k" data-testid="feedback-group-unjudged"
                    :title="tipText(UNJUDGED_TIP)">unjudged {{ countOf(g, 'unjudged') }}</span>
            </span>
            <!-- data-feedback-keep:作答面板开着时点它不算「点面板外」,面板不关 -->
            <!-- 对照窗按写下的字翻主动引用,只靠自动匹配成的组没有可翻的,不给 places -->
            <button v-if="g.kind === 'feature' && g.autoOnly.length < g.rows.length" type="button" class="ann-btn"
                    data-testid="feedback-group-peek" data-feedback-keep
                    :title="tipText(PEEK_TIP)" @click="peek.open(peekWord(g), { focus: true })">places</button>
            <!-- rename 眼下点不了(见模块说明);改字那一行留着、没有入口 -->
            <button v-if="g.kind === 'feature'" type="button" :class="['ann-btn', { on: renaming === g.key }]"
                    data-testid="feedback-group-rename" :data-on="String(renaming === g.key)" disabled
                    :title="tipText(RENAME_OFF_TIP)">rename</button>
            <button v-if="g.kind === 'feature'" type="button" :class="['ann-btn', { on: confirming === g.key }]"
                    data-testid="feedback-group-to-text" :data-on="String(confirming === g.key)" :disabled="held"
                    :title="tipText(heldTip ?? TO_TEXT_TIP)" @click="askToText(g.key)">all to text</button>
          </div>
          <!-- 这个特征的自动匹配关着时(all to text 之后又亲手标了):一行 auto_match: false,点了重新打开 -->
          <div v-if="g.kind === 'feature' && autoOffOf(g).length" class="ann-row">
            <button type="button" class="ann-btn" data-testid="feedback-group-auto-match" :title="tipText(AUTO_MATCH_OFF_TIP)"
                    @click="reopen(g)">auto_match: false</button>
          </div>
          <!-- all to text 的确认:这个特征的主动引用在几处,分四类数;盲看标记改不了、照原样留下 -->
          <div v-if="g.kind === 'feature' && confirming === g.key" class="ann-row fb-confirm" data-testid="feedback-to-text-confirm">
            <span class="ann-k" data-testid="feedback-to-text-group" :title="tipText(GROUP_TIP)">group {{ placesOf(g).group.length }}</span>
            <span class="ann-k" data-testid="feedback-to-text-samples"
                  :title="tipText(SAMPLES_TIP)">samples {{ placesOf(g).samples.length }}</span>
            <span class="ann-k" data-testid="feedback-to-text-other"
                  :title="tipText(OTHER_TIP)">other_patterns {{ placesOf(g).other.length }}</span>
            <span class="ann-k" data-testid="feedback-to-text-blind"
                  :title="tipText(BLIND_TIP)">blind_kept {{ placesOf(g).blind.length }}</span>
            <span v-if="!autoOffOf(g).length" class="ann-k" data-testid="feedback-to-text-auto-match"
                  :title="tipText(AUTO_MATCH_TO_OFF_TIP)">auto_match → false</span>
            <span class="ann-grow" />
            <button type="button" class="ann-btn" data-testid="feedback-to-text-confirm-btn" :disabled="held"
                    :title="tipText(heldTip ?? CONFIRM_TIP)" @click="toText(g)">confirm</button>
            <button type="button" class="ann-btn" data-testid="feedback-to-text-cancel" :title="tipText(CANCEL_TIP)"
                    @click="confirming = null">cancel</button>
          </div>
          <!-- rename:打新字,下面同样列这个原子用在几处;新字已经是另一个原子时写 merge(两个并成一个) -->
          <div v-if="g.kind === 'feature' && renaming === g.key" class="fb-confirm fb-rename" data-testid="feedback-rename">
            <div class="ann-row">
              <span class="ann-k" :title="tipText(RENAME_TO_TIP)">to</span>
              <input v-model="renameTyped" class="ann-input fb-rename-input" data-testid="feedback-rename-input"
                     spellcheck="false" autocomplete="off" @keydown.enter.prevent.stop="rename(g.text)" @keydown.esc.prevent.stop="renaming = null">
            </div>
            <div class="ann-row">
              <span class="ann-k" data-testid="feedback-rename-group" :title="tipText(GROUP_TIP)">group {{ placesOf(g).group.length }}</span>
              <span class="ann-k" data-testid="feedback-rename-samples"
                    :title="tipText(SAMPLES_TIP)">samples {{ placesOf(g).samples.length }}</span>
              <span class="ann-k" data-testid="feedback-rename-other"
                    :title="tipText(OTHER_TIP)">other_patterns {{ placesOf(g).other.length }}</span>
              <span class="ann-k" data-testid="feedback-rename-blind"
                    :title="tipText(RENAME_BLIND_TIP)">blind_kept {{ placesOf(g).blind.length }}</span>
              <span v-if="mergeN" class="ann-k" data-testid="feedback-rename-merge" :title="tipText(MERGE_TIP)">merge {{ mergeN }}</span>
              <span class="ann-grow" />
              <button type="button" class="ann-btn" data-testid="feedback-rename-confirm" :disabled="held || !renameOk(g.text)"
                      :title="tipText(heldTip ?? (renameOk(g.text) ? RENAME_CONFIRM_TIP : RENAME_BAD_TIP))"
                      @click="rename(g.text)">confirm</button>
              <button type="button" class="ann-btn" data-testid="feedback-rename-cancel" :title="tipText(CANCEL_TIP)"
                      @click="renaming = null">cancel</button>
            </div>
          </div>
          <div v-if="g.kind === 'issue' && g.text" class="ann-row">
            <span class="ann-biz" data-testid="feedback-row-note">{{ g.text }}</span>
          </div>
          <div v-else-if="g.kind === 'line'" class="ann-row">
            <span v-if="g.text" class="ann-biz" data-testid="feedback-group-text">{{ g.text }}</span>
            <span v-else class="ann-nil" data-testid="feedback-group-text-none"
                  :title="tipText(LINE_EMPTY_TIP)">none</span>
          </div>
        </div>
        <template v-if="!isCollapsed(g)">
        <div v-for="r in g.rows" :key="r.feedback.id"
             :class="['fb-row', 'ann-row', toneOf(r), { on: fb.selectedId === r.feedback.id }]"
             data-testid="feedback-row" :data-id="r.feedback.id" :data-tone="toneOf(r)" :data-mention="mentionOf(g, r)"
             :title="tipText(ROW_TIP)" @click="jump(r)">
          <span class="ann-sym" data-testid="feedback-row-symbol">{{ r.symbol }}</span>
          <span class="ann-sym" data-testid="feedback-row-range">{{ rangeText(r.feedback) }}</span>
          <span v-if="mentionOf(g, r) === 'auto_matched'" class="ann-k fb-auto" data-testid="feedback-row-auto"
                :title="tipText(ROW_AUTO_TIP)">auto</span>
          <span class="ann-grow" />
          <span :class="statusOf(r) ? 'ann-k' : 'ann-nil'" data-testid="feedback-row-status"
                :title="tipText(statusTip(r))">{{ statusOf(r) ?? 'null' }}</span>
          <span v-if="tagOf(r)" class="ann-k fb-tag" data-testid="feedback-row-tag"
                :title="tipText(tagHint(tagOf(r)!))">{{ tagOf(r) }}</span>
          <button type="button" class="ann-btn"
                  data-testid="feedback-row-edit" :title="tipText(EDIT_TIP)"
                  @click.stop="edit(r)">edit</button>
          <button type="button" class="ann-btn"
                  data-testid="feedback-row-delete" :title="tipText(DELETE_TIP)"
                  @click.stop="fb.remove(r.feedback.id)">delete</button>
        </div>
        </template>
      </li>
    </ul>
  </div>
</template>

<script setup lang="ts">
/**
 * 侧栏 feedback 页(spec 6.13,annotate、compare 下都有,不看开着哪只股票):当前 pattern 里用户自己挑的反馈(source = picked),跨股票,
 * 取自标注(含还没存完的)。盲看标记状态接口不算,不列(以后盲看进这一页时按来源分组另列)。
 *
 * - 按特征分组(规格 `.scratch/feature-unification/spec.md` 第 8 节;分法见 annotate/feedback.ts 的 groupsOf,和会话侧
 *   同一种分法):一个特征一组,一处的原话里引用了几个特征(主动引用和自动匹配都算,退出的不算)就同时在几组;一行
 *   一行写的反馈里没有引用的一行按这一行成组(共享的一行各处一组);旧形状照旧一个 issue 一组(只有一处的也是一组)。
 *   字面不同的特征仍分两组显示,不替用户合并(想并就用特征合并)。还没接上特征的主动引用(新版第一次保存补建之前)按
 *   它的字成组,保存后就是那个特征的组。
 *   组头:特征组一行,写 feature 与特征名(用户写的,浅灰底),后面是三个计数(名字长时计数折到下一行);按行成的组
 *   第一行写 line、第二行写那一行的字(只有行首、没写字的一行写灰字 none);旧形状的组照旧第一行写点出的 node(一个
 *   都没点写灰字 none)、第二行写 note(没写的没有这一行)。三个计数:处数 places n、其中 app 还在买的处数 matched k
 *   (状态为 matched 的)、同一次形状上还在买你没评过的日子的处数 unjudged k(分开数:只剩 unjudged 的组不会显示成
 *   0 处还在买、像是清了),读作「这些处里还在买几处」:颜色按处算、不按特征分,一处还在买,它所在的每一组都算它。
 *   组头不写行首挂的 node(行首各处各管各的);组里每处一行。特征组里只靠自动匹配引用它的那几处(一处里有一个
 *   主动引用就不算),日期后面多一个 auto(侧栏窄,不写全 auto_matched;行上 data-mention 照写 auto_matched / marked);
 *   以前存下的记录上的 answer、dag 不显示;
 * - 排序(annotate/feedback.ts 的 sortFeedbackGroups):有朱红的组在前、其次有 unjudged 或不买了却还挂着原因标签的,其余在后;
 *   同档的组、组内各处都按这三档,再按股票、日期;
 * - 每处一行:股票、日期范围、状态(后端状态接口给的 matched / unjudged / unmatched;还没取到或读不到行情为 null,
 *   悬停写原因;取到了悬停写按天拆开的来由,同图上记号的悬停);行底分三档(annotate/feedback.ts 的 feedbackTone):朱红 = app 还在买你说不该买的日子(接口给的 red)、
 *   浅蓝 = 改好了(不买了且没挂原因标签,或定义改过)、浅黄 = 还没评(unjudged:同一次形状上还在买你没评过的日子,
 *   等你逐天判)或说不准(不买了却挂着原因标签、状态没取到;两者状态文字分开写),一律黑字;
 *   接口给了会话原因标签 tag 的行照着挂(白底蓝描边,同 unmapped;挂不挂由后端判,悬停逐个取值写意思)——
 *   含 redefined:定义改过的那条 matched 了也不红,标签说明为什么不红;unmatched 而挂着标签的,是那一处
 *   不买了、但会话说原来的毛病还在;
 * - 页头:mapping 会话段有形状问题时一行 session ledger: <原因>(悬停写全);状态正在取时 loading;
 * - 点一行(annotate 下也一样,先切进 compare;当前 pattern 没有能用的 app 时只在 annotate 里打开那只股票):在 compare 里打开那只股票,图窗包住那段日期,当前日竖线停在范围起点,选中那条(图上记号描黑粗边、
 *   另有一条贯穿主副图的竖带;落点见 stores/landing.ts);行上 edit 同样落过去,落下后在那条记号旁打开作答面板
 *   并预填(等同在图上点了那条记号:面板的锚点要图表算,所以落下后向 stores/feedback.ts 提 requestEdit,
 *   由 KlineChart.vue 接下);行上 delete 只删这一处(它在几组里就从几组里消失),别的处不动。共享的一行在组内照样
 *   能「各处一起改」:点 edit 打开面板改字,面板问 all / only this(stores/feedback.ts)。
 * - 特征组的组头另有 `places`(原子反馈 spec 第 7 节、第 1 节「对照窗」):打开对照窗(components/AtomPeek.vue,
 *   翻所有写着这个字的主动引用:所有 pattern 的反馈、盲看标记、样本),窗取得焦点(← / → 就能翻);作答面板开着时点它
 *   不关面板。对照窗按写下的字翻:用特征名,主动引用都写着旧名时用第一个旧名(两种字都有时只翻写着现在名字的);
 *   只靠自动匹配成的组没有可翻的,不给这个按钮。
 * - 特征组的组头另有 `all to text`(原子反馈 spec 第 7 节、规格同上第 4 节;改哪几处、怎么撤见 annotate/atomToText.ts):点了
 *   先在组头下出一行确认,写这个特征的主动引用在几处(现在的名字、照名字历史认到它的旧名都算;没接上特征的组按组上
 *   的字),分开数:这一组里的(group)、样本里的(samples)、别的 pattern 里的(other_patterns)、盲看标记里的
 *   (blind_kept,改不了,照原样留下);confirm 一批存完(stores/annotation.ts 的 atomToText),各处的这些主动引用都变回
 *   普通文字、这个特征的自动匹配关掉,这一组随之没了,图上方出一行 to text … undo(components/AnnotationNotices.vue);
 *   cancel 收起。只靠自动匹配成的组 group 等都是 0,confirm 只关自动匹配。
 *   同时只开一行确认。有面板开着没存时(stores/openDrafts.ts:反馈面板、副图 band 上起的 cut 面板、样本 note 有没存的改动)
 *   按钮和 confirm 都点不了,悬停写先存或关掉哪一样;选中的样本 note 没改动时,存完按存下的重开(它的草稿不再带这个原子)。
 * - 确认行多写 `auto_match → false`(已经关着时不写),撤销时一起重新打开。这个特征的自动匹配关着时(all to text 之后
 *   又亲手标了它),组头下多一行 `auto_match: false`,点了重新打开(同名的几条一起开)。只靠自动匹配成的组在关掉之后
 *   就没了,`auto_match: false` 只在特征页上看得到、点得开,开了组回来。
 * - 特征组组头的 `rename`(`all to text` 左边)眼下点不了,悬停写明原因:它只换原话里的字、不动特征记录,保存时补建会按
 *   新字另建一个特征,一样东西被分成两个(同一 spec 第 6 节)。改字那一行(打新字、四类处数、`merge n`,confirm 交给
 *   stores/annotation.ts 的 atomRename)的代码保留着,眼下没有入口。
 * - 定位(stores/atomLocate.ts;反馈面板原话编辑器工具行的 `locate` 发起):把那个原子指的特征的组展开(收起着的话)、滚到
 *   看得见、描一圈虚线粗边闪一下(LOCATE_FLASH_MS 毫秒)。
 * - 收起与展开(stores/itemCollapse.ts,记在本浏览器里,各 pattern 分开记;按原子分组时记下的不读,从全部展开起):
 *   组头开头的小三角收起这一组,只留组头
 *   (照原样全文,三个计数、places、all to text 与它的确认行照常),组里各处的行藏起来;页头 collapse all / expand all
 *   一次全收、全展,之后新出现的组跟它走。选中的那一处(图上点记号选的也算)在一个收起的组里时,这一组不自动展开,
 *   整组描黑粗边(同选中的行);一处在几组里,几组都描。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useAppLinkStore } from '../stores/appLink'
import { useFeedbackStore } from '../stores/feedback'
import { useLandingStore } from '../stores/landing'
import { useSampleNoteStore } from '../stores/sampleNote'
import { useAtomPeekStore } from '../stores/atomPeek'
import { useItemCollapseStore } from '../stores/itemCollapse'
import { useAtomLocateStore } from '../stores/atomLocate'
import { openDraftsTip, useOpenDrafts } from '../stores/openDrafts'
import { atomPlaces, renameText, validRename, type AtomPlaces } from '../annotate/atomToText'
import { toTextWords } from '../annotate/featureRecords'
import type { AnnFeature } from '../annotate/model'
import {
  feedbackStatusTip, feedbackTone, groupCount, groupRefsOf, sortFeedbackGroups, tagHint, wordGroupKey, type FeedbackGroup,
  type FeedbackRow,
} from '../annotate/feedback'
import { rangeLinkWindow } from '../annotate/directLinks'
import type { AnnFeedback } from '../annotate/model'
import { UNMAPPED_EDGE, VERMILION } from '../render/annotateLanes'
import { bi, biJoin, rawTip, tipText, type Bi } from '../i18n/tipText'

const ann = useAnnotationStore()
const appLink = useAppLinkStore()
const fb = useFeedbackStore()
const landing = useLandingStore()
const sampleNote = useSampleNoteStore()
const peek = useAtomPeekStore()
const collapse = useItemCollapseStore()
const loc = useAtomLocateStore()

// 样式里用的颜色(scoped style 的 v-bind)
const RED_BG = VERMILION
// 改好了的行底:冷色,和朱红冷暖相反;比白底深一档,和组头、理由的白 / 浅灰分得开,仍能放黑字(色值待验证)
const FIXED_BG = '#9DC8E8'
// 说不准、还没评的行底:中等深度的黄,和朱红同是暖色但亮得多,和浅蓝冷暖相反;不取更淡的奶油黄,那种和理由的
// 浅灰底深浅相近、分不出来(色值待验证)。两者同一种底色,靠状态文字(unjudged / unmatched、null)分开
const UNSURE_BG = '#F5D76E'
const TAG_EDGE = UNMAPPED_EDGE

const rows = computed(() => ann.feedbackOfPattern().filter(r => r.feedback.source === 'picked'))
/** 认引用要的特征清单与名字历史(当前显示的,含还没存完的) */
const refs = computed(() => groupRefsOf(ann.view))
const groups = computed(() => sortFeedbackGroups(rows.value, fb.statusById, refs.value))
// ── 收起与展开:各 pattern 各记各的(unsorted 没有反馈,用空串占位) ──
const scope = computed(() => ann.currentPattern ?? '')
const isCollapsed = (g: FeedbackGroup) => collapse.isCollapsed('feedback', scope.value, g.key)
/** 这一页的组是不是都收起了(页头按钮写 expand all 还是 collapse all) */
const allCollapsed = computed(() => groups.value.every(isCollapsed))
/** 收起的组里有选中的那一处:整组描黑粗边(展开时由那一行自己描) */
const holdsSelected = (g: FeedbackGroup) =>
  isCollapsed(g) && fb.selectedId !== null && g.rows.some(r => r.feedback.id === fb.selectedId)
const EXPAND_TIP = bi('expand: show the places of this group', '展开：显示这一组的各处')
const EXPAND_SELECTED_TIP = bi('expand: show the places of this group; the selected feedback is in it (thick outline)',
                               '展开：显示这一组的各处；选中的 feedback 在这一组里（粗黑边）')
const COLLAPSE_TIP = bi('collapse: keep only the head of this group (remembered in this browser, per pattern)',
                        '收起：只留这一组的组头（记在这个浏览器里，各 pattern 分开记）')
const COLLAPSE_ALL_TIP = bi('collapse all: collapse every group of this pattern; groups that appear later start collapsed too',
                            'collapse all：把这个 pattern 的每一组都收起；以后新出现的组也先收起')
const EXPAND_ALL_TIP = bi('expand all: expand every group of this pattern; groups that appear later start expanded too',
                          'expand all：把这个 pattern 的每一组都展开；以后新出现的组也先展开')
const collapseTip = (g: FeedbackGroup): Bi =>
  (!isCollapsed(g) ? COLLAPSE_TIP : holdsSelected(g) ? EXPAND_SELECTED_TIP : EXPAND_TIP)
/** 这一组的各处里状态为 status 的有几处(matched:app 还在买;unjudged:还没评);一处在几组里,几组都算它。 */
const countOf = (g: FeedbackGroup, status: 'matched' | 'unjudged') => groupCount(g, status, fb.statusById)
/** 组头种类标记(特征组、按行成的组;旧形状的组不写标记,照旧写点出的 node)的悬停。 */
const KIND_TIP: Record<'feature' | 'line', Bi> = {
  feature: bi('feature: every place whose lines have a 引用 of this 特征 (主动引用 or 自动匹配), whatever node or days each '
    + 'line is on', 'feature：原话里引用了这个特征的每一处（主动引用和自动匹配都算），不管每一行说的是哪个 node、哪几天'),
  line: bi('line: a line with no 引用, grouped as a whole (the places sharing it)',
           'line：没有引用的一行，整行成一组（共享它的几处）'),
}
/** places 的悬停,按组的种类。 */
const PLACES_TIP: Record<FeedbackGroup['kind'], Bi> = {
  feature: bi('places with a 引用 of this 特征', '引用了这个特征的处数'),
  line: bi('places sharing this line', '共享这一行的处数'),
  issue: bi('places sharing this issue (same note and nodes)', '共享这条 issue 的处数（note 和 node 相同）'),
}
const LOADING_TIP = bi("reading each feedback's status under the current app", '正在读每条 feedback 在当前 app 下的状态')
const NODES_NONE_TIP = bi('not on any one node, or not said', '不在某一个 node 上，或没说')
const MATCHED_TIP = bi('of these places, the ones the app still buys (status matched); a place counts in every group it is in',
                       '这些处里 app 还在买的处数（status 为 matched）；一处在几组里，几组都算它')
const UNJUDGED_TIP = bi('of these places, the ones the app still buys on days of the same shape you have not judged yet (status unjudged)',
                        '这些处里，app 在同一次形状上还在买你没评过的日子的处数（status 为 unjudged）')
const LINE_EMPTY_TIP = bi('this line has no words, only its 行首', '这一行没写字，只有行首')
const ROW_TIP = bi('open this range in compare', '在 compare 里打开这段日期')
const EDIT_TIP = bi("open this feedback's panel on the chart", '在图上打开这条 feedback 的面板')
const DELETE_TIP = bi('delete this place (from every group it is in); the other places stay',
                      '删掉这一处（从它所在的每一组里删）；别的处不动')
const ROW_AUTO_TIP = bi('auto: this place has this 特征 only by 自动匹配 (words equal to its name, not marked by hand)',
                        'auto：这一处只是自动匹配上了这个特征（字和它的名字一样，没亲手标）')
/** 一处在一组里怎么引用的:特征组里 marked(有主动引用)或 auto_matched(只靠自动匹配);别的组为 undefined。 */
const mentionOf = (g: FeedbackGroup, r: FeedbackRow): 'marked' | 'auto_matched' | undefined =>
  (g.kind !== 'feature' ? undefined : g.autoOnly.includes(r.feedback.id) ? 'auto_matched' : 'marked')
const sessionProblem = computed(() => appLink.mapping?.session_problem ?? null)
/** 会话段形状问题的悬停:后端的 session_problem_bi;老接口只有 session_problem 时按原话 */
const sessionProblemTip = computed<Bi | null>(() =>
  appLink.mapping?.session_problem_bi ?? (sessionProblem.value ? biJoin([sessionProblem.value]) : null))

const st = (r: FeedbackRow) => fb.statusById[r.feedback.id]
/** 行的颜色档:red 朱红、fixed 浅蓝、unjudged 与 unsure 浅黄(见 feedbackTone)。 */
const toneOf = (r: FeedbackRow) => feedbackTone(st(r))
const statusOf = (r: FeedbackRow) => st(r)?.status ?? null
/** 状态的悬停:没取到、读不到行情的原因,或按天拆开的来由(同图上记号的悬停)。 */
const statusTip = (r: FeedbackRow): Bi => feedbackStatusTip(st(r))
/** 会话原因标签:接口给了就挂(挂不挂后端已判过)。 */
const tagOf = (r: FeedbackRow): string | null => st(r)?.tag ?? null
const rangeText = (f: AnnFeedback) => (f.start === f.end ? f.start : `${f.start} – ${f.end}`)

// ── all to text:特征组的主动引用整个退回普通文字,并关掉它的自动匹配 ──
/** 开着确认行的那一组(组的 key);没开为 null */
const confirming = ref<string | null>(null)
const openDrafts = useOpenDrafts()
/** 有面板开着没存:all to text 与 confirm 都点不了 */
const held = computed(() => openDrafts.value.length > 0)
const heldTip = computed<Bi | null>(() => openDraftsTip(openDrafts.value))
/** 那一组没了(退回之后、别处删掉了)就收起确认行 */
watch(groups, (gs) => { if (confirming.value && !gs.some(g => g.key === confirming.value)) confirming.value = null })
/** 这个特征组指的特征里自动匹配关着的(一般至多一个;两台机器各建了一条同名的可能两个);没接上特征的组为空 */
const autoOffOf = (g: FeedbackGroup): AnnFeature[] =>
  (ann.state?.features ?? []).filter(f => g.fids.includes(f.id) && f.auto_match === false)
/** 组头的 auto_match: false:重新打开 */
function reopen(g: FeedbackGroup): void {
  for (const f of autoOffOf(g)) ann.reopenAutoMatch(f.id)
}
/** 一个特征组的主动引用写成的各种字:接上特征的照认引用的规则取(现在的名字、旧名);没接上的只有组上的字 */
const wordsOf = (g: FeedbackGroup): string[] => (ann.view ? toTextWords(ann.view, g.text, g.fids) : [g.text])
/** 组头 places 按哪个字打开对照窗(对照窗按写下的字翻):有写着现在名字的就用它,不然用写着旧名的第一个 */
const peekWord = (g: FeedbackGroup): string => {
  const ws = wordsOf(g)
  return ws.includes(g.text) ? g.text : ws[0] ?? g.text
}
/** 一个特征组的主动引用在哪几处(四类) */
const placesOf = (g: FeedbackGroup): AtomPlaces =>
  (ann.state ? atomPlaces(ann.state, wordsOf(g), ann.currentPattern) : { group: [], samples: [], other: [], blind: [] })
/** all to text:在这一组下开 / 收确认行(同时只开一行,rename 那一行也收起);有面板开着没存时不做事。 */
function askToText(key: string): void {
  if (held.value) return
  renaming.value = null
  confirming.value = confirming.value === key ? null : key
}
/** confirm:一批存完;选中的样本 note 没改动时按存下的重开(草稿里不再带这些主动引用)。 */
function toText(g: FeedbackGroup): void {
  if (held.value) return
  confirming.value = null
  ann.atomToText(g.text, g.fids)
  if (sampleNote.draft) sampleNote.discard()
}
// ── rename:改原子的字,所有用到它的地方一起换 ──
/** 开着改字那一行的那一组(组的 key);没开为 null。renameTyped 是输入框里的字 */
const renaming = ref<string | null>(null)
const renameTyped = ref('')
watch(groups, (gs) => { if (renaming.value && !gs.some(g => g.key === renaming.value)) renaming.value = null })
/** rename:在这一组下开 / 收改字那一行(同时只开一行,all to text 的确认行也收起);有面板开着没存时不做事。 */
function askRename(g: FeedbackGroup): void {
  if (held.value) return
  confirming.value = null
  renaming.value = renaming.value === g.key ? null : g.key
  renameTyped.value = g.text
  // 输入框挂上后取得焦点、全选(先填着原来的字)
  if (renaming.value) void nextTick(() => {
    const el = root.value?.querySelector<HTMLInputElement>('[data-testid="feedback-rename-input"]')
    el?.focus()
    el?.select()
  })
}
/** 输入框里的字(去掉首尾空白)能不能当新字:不为空、不含换行、和原来的不一样 */
const renameOk = (atom: string) => validRename(atom, renameText(renameTyped.value))
/** 新字已经是另一个原子的字时,那个原子用在几处(四类合计;存了两个并成一个);不是为 0 */
const mergeN = computed(() => {
  const to = renameText(renameTyped.value)
  if (!ann.state || renaming.value === null || wordGroupKey(refs.value, to) === renaming.value) return 0
  const p = atomPlaces(ann.state, [to], ann.currentPattern)
  return p.group.length + p.samples.length + p.other.length + p.blind.length
})
/** confirm:一批存完,定位到新字的那一组;选中的样本 note 没改动时按存下的重开(草稿跟上新字)。 */
function rename(atom: string): void {
  const to = renameText(renameTyped.value)
  if (held.value || !validRename(atom, to)) return
  renaming.value = null
  if (!ann.atomRename(atom, to)) return
  if (sampleNote.draft) sampleNote.discard()
  loc.locate(to)
}
const RENAME_OFF_TIP = bi('rename: off for now. It would only change the words you wrote, not the 特征 record, so the next save '
  + 'would make a new 特征 from the new words and split one thing into two. A rename has to change the 特征 together; it '
  + 'comes back when renaming a 特征 is done (ticket 15)',
                          'rename：暂时点不了。它只换原话里的字、不改特征记录，下次保存就会按新字另建一个特征，一样东西被分成'
  + '两个。改名要连特征记录一起改，等特征改名做好（票 15）再开')
const AUTO_MATCH_OFF_TIP = bi('auto_match: false — words equal to the name of this 特征 count only where you marked them by '
  + 'hand. Click to turn its 自动匹配 back on: such words count again without marking',
                              'auto_match: false：和这个特征名字一样的字，只有你亲手标的才算。点一下重新打开自动匹配：没标的同样的字'
  + '又照算')
const AUTO_MATCH_TO_OFF_TIP = bi('auto_match → false: confirming also turns off the 自动匹配 of this 特征: the same words left '
  + 'unmarked no longer count; words you mark by hand later still count. The features page shows auto_match: false and can '
  + 'turn it back on; undo turns it back on too',
                                 'auto_match → false：确认后这个特征的自动匹配也关掉：留下的同样的字不再算它；以后亲手标的照算。'
  + 'features 页上显示 auto_match: false，点它能重新打开；undo 也会一起打开')
const RENAME_TO_TIP = bi('to: the new words of this 原子 (Enter confirms, Esc cancels)', 'to：这个原子的新字（Enter 确认，Esc 不改）')
const RENAME_BLIND_TIP = bi('blind marks that use this 原子: they cannot be changed once made, so they keep the old words '
  + '(as a separate 原子)', '用着这个原子的盲看标记数：盲看标记创建后不能改，照原样留着旧字（成了单独的一个原子）')
const MERGE_TIP = bi('merge: the new words are already a 原子, used at this many places; saved, the two become one 原子 '
  + 'and the next round reads them as one thing',
                     'merge：新字已经是另一个原子的字，它用在这么多处；存了两个就并成一个原子，下一轮当同一件事读')
const RENAME_CONFIRM_TIP = bi('change the words in all these places, saved in one batch (undo is at the top of the chart); '
  + 'the next round reads this group by the new words',
                              '在这些地方一起换成新字，一批存完（图上方有 undo）；下一轮会照新的字面重读这一组')
const RENAME_BAD_TIP = bi('the new words must not be empty or the same as before', '新字不能为空，也不能和原来一样')

// ── 定位:反馈面板的 locate 让这一页把某一组展开、滚到看得见、闪一下 ──
const root = ref<HTMLElement | null>(null)
/** 正闪着的那一组(组的 key);没有为 null */
const located = ref<string | null>(null)
const LOCATE_FLASH_MS = 1600
let flashTimer: ReturnType<typeof setTimeout> | null = null
function showLocated(): void {
  const key = loc.take()
  if (key === null || !groups.value.some(g => g.key === key)) return
  if (collapse.isCollapsed('feedback', scope.value, key)) collapse.toggle('feedback', scope.value, key)
  located.value = key
  void nextTick(() => {
    const el = [...(root.value?.querySelectorAll<HTMLElement>('[data-testid="feedback-group"]') ?? [])]
      .find(x => x.dataset.key === key)
    el?.scrollIntoView?.({ block: 'nearest' })
  })
  if (flashTimer) clearTimeout(flashTimer)
  flashTimer = setTimeout(() => { located.value = null; flashTimer = null }, LOCATE_FLASH_MS)
}
watch(() => loc.n, showLocated)
onMounted(showLocated)
onBeforeUnmount(() => { if (flashTimer) clearTimeout(flashTimer) })

const PEEK_TIP = bi('places: look through the places that use this 原子 (feedback, blind marks and samples of every pattern) '
  + 'one at a time, in a window beside the chart; read-only (on a blind mark, a 原子 or underlined words can be taken out or brought back one place at a time); the 主图 and an open panel stay as they are',
                    'places：在图旁边的小窗里一处一处翻看用到这个原子的各处（所有 pattern 的 feedback、盲看标记和 sample）；'
  + '只读（盲看标记上的原子、画线的字可以逐处退出、恢复），主图和开着的面板都不动')
const TO_TEXT_TIP = bi('all to text: turn every 主动引用 of this 特征 back into plain words '
  + '(feedback of every pattern, sample notes); the words stay as they are. Blind marks cannot be changed and keep them. '
  + 'Also turns off the 自动匹配 of its 特征, so the words left do not count again by themselves. '
  + 'Shows the counts first and asks; the last one can be undone',
                       'all to text：把这个特征的主动引用在所有地方（所有 pattern 的 feedback、sample 的 note）一起退回普通文字，'
  + '字不动；盲看标记改不了，照原样留着。同时关掉它那个特征的自动匹配，留下的字不会再被自己认回去。'
  + '先列出各处的数、问一下；最近这一次可以撤销')
const GROUP_TIP = bi('places in this group with a 主动引用 of this 特征 (feedback of the current pattern); places with it only by '
  + '自动匹配 are not counted', '这一组里主动引用了这个特征的处数（当前 pattern 的 feedback）；只是自动匹配上的不算')
const SAMPLES_TIP = bi('samples whose note has a 主动引用 of this 特征 (every pattern)', 'note 里主动引用了这个特征的 sample 数（不分 pattern）')
const OTHER_TIP = bi('feedback of other patterns with a 主动引用 of this 特征', '别的 pattern 里主动引用了这个特征的 feedback 数')
const BLIND_TIP = bi('blind marks with a 主动引用 of this 特征: they cannot be changed once made, so they keep it',
                     '主动引用了这个特征的盲看标记数：盲看标记创建后不能改，照原样留着')
const CONFIRM_TIP = bi('turn it back into plain words in all these places and turn off the 自动匹配 of its 特征, saved in one '
  + 'batch (undo is at the top of the chart)',
                       '在这些地方一起退回普通文字，并关掉它那个特征的自动匹配，一批存完（图上方有 undo）')
const CANCEL_TIP = bi('do nothing', '不改')

function jump(r: FeedbackRow): void {
  const f = r.feedback
  fb.select(f.id)
  landing.land(r.symbol, rangeLinkWindow(f.start, f.end), f.start, () => fb.select(f.id))
}

/** edit:同 jump 落过去,落下后请图表在那条记号旁打开面板。 */
function edit(r: FeedbackRow): void {
  const f = r.feedback
  fb.select(f.id)
  landing.land(r.symbol, rangeLinkWindow(f.start, f.end), f.start, () => { fb.select(f.id); fb.requestEdit(f.id) })
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 字体与色值见 App.vue 的 :root 变量;文字一律黑,颜色只在行底、描边与标签描边上 */
.fb-head { margin: 0 0 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: help; }
.fb-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }
/* 一组 = 一个特征、一行或一个旧 issue:深色细框圈住,组头在上(白底)、各处一行在下 */
.fb-group {
  display: flex; flex-direction: column; gap: 3px; padding: 4px;
  border: 1px solid var(--line-strong); border-radius: 5px; background: #fff;
}
/* 定位过来的那一组:描一圈虚线粗边,闪一下就没(和选中的实线粗边分得开) */
.fb-group.located { outline: 3px dashed var(--ink); outline-offset: -1.5px; }
.fb-rename { display: flex; flex-direction: column; gap: 3px; }
.fb-rename .ann-row { column-gap: 8px; }
.fb-rename-input { flex: 1; min-width: 0; }
/* 收起的组里有选中的那一处:整组描黑粗边,粗细同选中的行(.fb-row.on) */
.fb-group.on { outline: 3.5px solid var(--ink); outline-offset: -1.5px; }
.fb-tri { padding: 0 3px; }
.fb-ghead { display: flex; flex-direction: column; gap: 2px; padding: 0 2px 2px; }
.fb-counts { display: inline-flex; gap: 8px; white-space: nowrap; }
.fb-row {
  padding: 2px 6px; cursor: pointer;
  border: 1px solid var(--line); border-radius: 4px; background: #fff; color: var(--ink);
}
.fb-row.red { background: v-bind(RED_BG); border-color: v-bind(RED_BG); }
.fb-row.fixed { background: v-bind(FIXED_BG); border-color: v-bind(FIXED_BG); }
.fb-row.unsure, .fb-row.unjudged { background: v-bind(UNSURE_BG); border-color: v-bind(UNSURE_BG); }
/* 选中的那一处:黑粗边,粗细同图上选中的反馈记号(render/feedbackStrip.ts 的 FEEDBACK_SELECTED_STROKE_W);
   一半压在行里、一半在行外,不压字、不碰相邻的行 */
.fb-row.on { outline: 3.5px solid var(--ink); outline-offset: -1.5px; }
.fb-tag { padding: 0 4px; border: 1.5px solid v-bind(TAG_EDGE); border-radius: 3px; background: #fff; cursor: help; }
.fb-node { padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; }
/* all to text 的确认行:组头下一行,上边一道细线和组头分开;四个计数之间拉开些(同组头的计数) */
.fb-confirm { padding-top: 3px; border-top: 1px dashed var(--line-strong); column-gap: 8px; }
</style>
