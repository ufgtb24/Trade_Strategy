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
    <div v-else class="ann-hdr fb-bar" data-testid="feedback-bar">
      <span v-for="t in LEGEND" :key="t.tone" :class="['fb-swatch', t.tone]" data-testid="feedback-legend"
            :data-tone="t.tone" :title="tipText(t.tip)" />
      <span class="ann-k ann-tag" data-testid="feedback-tag-legend" :title="tipText(TAG_LEGEND_TIP)">tag</span>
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
            <button v-if="g.kind === 'feature'" type="button" class="ann-btn"
                    data-testid="feedback-group-peek" data-feedback-keep
                    :title="tipText(PEEK_TIP)" @click="peek.open(g.text, { focus: true })">places</button>
            <!-- rename:特征改名,同 features 页的 rename(见模块说明);组没接上特征、或同名的有几条时点不了。
                 data-feedback-keep:作答面板开着时也能改名,点它不算「点面板外」,面板不关 -->
            <button v-if="g.kind === 'feature'" type="button" :class="['ann-btn', { on: renaming === g.key }]"
                    data-testid="feedback-group-rename" data-feedback-keep :data-on="String(renaming === g.key)"
                    :disabled="g.fids.length !== 1" :title="tipText(renameTip(g))" @click="askRename(g)">rename</button>
            <!-- def:在组头旁打开这个特征的定义面板(同原话里 def 打开的那一块),能写能改;同样不关作答面板 -->
            <button v-if="g.kind === 'feature'" type="button" :class="['ann-btn', { on: defKey === g.key }]"
                    data-testid="feedback-group-def" data-feedback-keep :data-on="String(defKey === g.key)"
                    :disabled="defKey !== g.key && !defTargetOf(g)" :title="tipText(groupDefTip(g))"
                    @click="toggleDef(g, $event)">def</button>
            <button v-if="g.kind === 'feature'" type="button" :class="['ann-btn', { on: confirming === g.key }]"
                    data-testid="feedback-group-to-text" :data-on="String(confirming === g.key)" :disabled="held"
                    :title="tipText(heldTip ?? TO_TEXT_TIP)" @click="askToText(g.key)">all to text</button>
          </div>
          <!-- feedback、sample、pattern 定义里有写着这个特征旧名的主动引用时:一行 to current n,点了换成现名 -->
          <div v-if="g.kind === 'feature' && g.fids.length === 1 && hasFormer(g.fids[0])" class="ann-row">
            <ToCurrentName :fid="g.fids[0]" tid="feedback-group-to-current" />
          </div>
          <!-- 这个特征的自动匹配关着时(all to text 之后又亲手标了):一行 auto_match: false,点了重新打开 -->
          <div v-if="g.kind === 'feature' && autoOffOf(g).length" class="ann-row">
            <button type="button" class="ann-btn" data-testid="feedback-group-auto-match" :title="tipText(AUTO_MATCH_OFF_TIP)"
                    @click="reopen(g)">auto_match: false</button>
          </div>
          <!-- all to text 的确认:这个特征的主动引用在几处,分五类数;盲看标记改不了、照原样留下 -->
          <div v-if="g.kind === 'feature' && confirming === g.key" class="ann-row fb-confirm" data-testid="feedback-to-text-confirm">
            <span class="ann-k" data-testid="feedback-to-text-group" :title="tipText(GROUP_TIP)">group {{ placesOf(g).group.length }}</span>
            <span class="ann-k" data-testid="feedback-to-text-samples"
                  :title="tipText(SAMPLES_TIP)">samples {{ placesOf(g).samples.length }}</span>
            <span class="ann-k" data-testid="feedback-to-text-other"
                  :title="tipText(OTHER_TIP)">other_patterns {{ placesOf(g).other.length }}</span>
            <span class="ann-k" data-testid="feedback-to-text-pattern"
                  :title="tipText(PATTERN_TIP)">pattern_definition {{ placesOf(g).patterns.length }}</span>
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
          <!-- rename 的确认:同 features 页 rename 打开的那一块(components/FeatureRename.vue) -->
          <FeatureRename v-if="g.kind === 'feature' && renaming === g.key && g.fids.length === 1" :fid="g.fids[0]"
                         @close="renaming = null" @done="loc.locate($event)" />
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
        <template v-for="r in g.rows" :key="r.feedback.id">
        <div :class="['fb-row', 'ann-row', toneOf(r), { on: fb.selectedId === r.feedback.id }]"
             data-testid="feedback-row" :data-id="r.feedback.id" :data-tone="toneOf(r)" :data-mention="mentionOf(g, r)"
             :title="tipText(ROW_TIP)" @click="jump(r)">
          <span class="ann-sym" data-testid="feedback-row-symbol">{{ r.symbol }}</span>
          <span class="ann-sym" data-testid="feedback-row-range">{{ rangeText(r.feedback) }}</span>
          <span v-if="mentionOf(g, r) === 'auto_matched'" class="ann-k fb-auto" data-testid="feedback-row-auto"
                :title="tipText(ROW_AUTO_TIP)">auto</span>
          <span v-if="g.former.includes(r.feedback.id)" class="ann-k fb-auto" data-testid="feedback-row-former"
                :title="tipText(rowFormerTip(g.text))">former_name</span>
          <span v-if="r.feedback.source === 'asked'" class="ann-k fb-auto" data-testid="feedback-row-asked"
                :title="tipText(ROW_ASKED_TIP)">asked</span>
          <span class="ann-grow" />
          <span :class="statusOf(r) ? 'ann-k' : 'ann-nil'" data-testid="feedback-row-status"
                :title="tipText(statusTip(r))">{{ statusOf(r) ?? 'null' }}</span>
          <span v-if="tagOf(r)" class="ann-k ann-tag" data-testid="feedback-row-tag"
                :title="tipText(tagHint(tagOf(r)!))">{{ tagOf(r) }}</span>
          <button type="button" class="ann-btn"
                  data-testid="feedback-row-edit" :title="tipText(EDIT_TIP)"
                  @click.stop="edit(r)">edit</button>
          <button type="button" class="ann-btn"
                  data-testid="feedback-row-delete" :title="tipText(DELETE_TIP)"
                  @click.stop="fb.remove(r.feedback.id)">delete</button>
        </div>
        <!-- 贴在这条反馈旁的说明(annotation-round 改版时写的,读错了点 wrong) -->
        <RemarkItem v-for="x in remarksOnFeedback(rs.all, r.feedback.id)" :key="x.id" :remark="x"
                    :data-feedback="r.feedback.id" />
        </template>
        </template>
      </li>
    </ul>
    <!-- 组头 def 打开的定义面板(浮在最上面;data-feedback-keep:作答面板开着时在里面写、点不关作答面板) -->
    <DefinitionPanel v-if="defGroup && defAnchor" :key="defGroup.key" data-feedback-keep :name="defName"
                     :feature="defTarget?.feature ?? null" :features="ann.state?.features ?? []" :anchor="defAnchor"
                     tid="feedback-group-def-panel" writable @write="ann.writeDefinition" @close="defKey = null" />
  </div>
</template>

<script setup lang="ts">
/**
 * 侧栏 feedback 页(spec 6.13,annotate、compare 下都有,不看开着哪只股票):当前 pattern 里用户的反馈(isOwnFeedback),跨股票,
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
 *   主动引用写着这个特征旧名的那几处(特征改过名,规格 `.scratch/feature-unification/spec.md` 第 6 节「写着旧名的残留
 *   主动引用照改名记录认」)多一个 former_name,悬停写明现名;这时组头下多一行 `to current n`(components/ToCurrentName.vue,同特征页),
 *   点了把 feedback、sample、pattern 定义里这些旧名的字换成现名,可撤;
 *   以前存下的记录上的 answer、dag 不显示;
 * - 排序(annotate/feedback.ts 的 sortFeedbackGroups):有朱红的组在前、其次有 unjudged 或不买了却还挂着原因标签的,其余在后;
 *   同档的组、组内各处都按这三档,再按股票、日期;
 * - 每处一行:股票、日期范围、状态(后端状态接口给的 matched / unjudged / unmatched;还没取到或读不到行情为 null,
 *   悬停写原因;取到了悬停写按天拆开的来由,同图上记号的悬停);行底分四档(annotate/feedback.ts 的 feedbackTone):朱红 = app 还在买你说不该买的日子(接口给的 red)、
 *   浅黄 = 还没评(unjudged:同一次形状上还在买你没评过的日子,等你逐天判)、浅蓝 = 改好了(不买了且没挂原因标签,或
 *   定义改过)、中灰 = 没有定论(不买了却挂着原因标签、状态没取到),一律黑字;
 *   接口给了会话原因标签 tag 的行照着挂(深灰底白字,annotationPanel.css 的 .ann-tag;挂不挂由后端判,悬停逐个取值写意思)——
 *   含 redefined:定义改过的那条 matched 了也不红,标签说明为什么不红;unmatched 而挂着标签的,是那一处
 *   不买了、但会话说原来的毛病还在;
 * - 列表上面一行(.fb-bar,滚动时停在页签下面):左边四个小色块,各一档行底,不写字,悬停写这一档的含义(LEGEND;四块
 *   始终都在,不看列表里有没有那一档;照判的先后排:红、黄、灰、蓝),接着一个和行上标签同样子的小格子 tag,悬停列出会话
 *   原因标签各个取值的意思(annotate/feedback.ts 的 TAG_LEGEND_TIP),右边 collapse all;
 * - 页头:mapping 会话段有形状问题时一行 session ledger: <原因>(悬停写全);状态正在取时 loading;
 * - 点一行(annotate 下也一样,先切进 compare;当前 pattern 没有能用的 app 时只在 annotate 里打开那只股票):在 compare 里打开那只股票,图窗包住那段日期,当前日竖线停在范围起点,选中那条(图上记号描黑粗边、
 *   另有一条贯穿主副图的竖带;落点见 stores/landing.ts);行上 edit 同样落过去,落下后在那条记号旁打开作答面板
 *   并预填(等同在图上点了那条记号:面板的锚点要图表算,所以落下后向 stores/feedback.ts 提 requestEdit,
 *   由 KlineChart.vue 接下);行上 delete 只删这一处(它在几组里就从几组里消失),别的处不动。共享的一行在组内照样
 *   能「各处一起改」:点 edit 打开面板改字,面板问 all / only this(stores/feedback.ts)。
 * - 特征组的组头另有 `places`(规格 `.scratch/feature-unification/spec.md` 第 8 节「对照窗、`places`、`locate`」):按
 *   特征名打开这个特征的对照窗(components/AtomPeek.vue,翻原话引用了它的每一条记录:所有 pattern 的反馈、盲看标记、
 *   样本,主动引用和自动匹配都算),窗取得焦点(← / → 就能翻);作答面板开着时点它不关面板。只靠自动匹配成的组也有。
 * - 特征组的组头另有 `all to text`(原子反馈 spec 第 7 节、规格同上第 4 节;改哪几处、怎么撤见 annotate/atomToText.ts):点了
 *   先在组头下出一行确认,写这个特征的主动引用在几处(现在的名字、照名字历史认到它的旧名都算;没接上特征的组按组上
 *   的字),分开数:这一组里的(group)、样本里的(samples)、别的 pattern 里的(other_patterns)、pattern 定义里的
 *   (pattern_definition,一个 pattern 的定义算一处)、盲看标记里的(blind_kept,改不了,照原样留下);confirm 一批存完(stores/annotation.ts 的 atomToText),各处的这些主动引用都变回
 *   普通文字、这个特征的自动匹配关掉,这一组随之没了,页头撤销那一行出 to text … undo(components/UndoRow.vue);
 *   cancel 收起。只靠自动匹配成的组 group 等都是 0,confirm 只关自动匹配。
 *   同时只开一行确认。有面板开着没存时(stores/openDrafts.ts:反馈面板、副图 band 上起的 cut 面板、样本 note 与 pattern
 *   定义有没存的改动)
 *   按钮和 confirm 都点不了,悬停写先存或关掉哪一样;选中的样本 note 没改动时,存完按存下的重开(它的草稿不再带这个原子)。
 * - 确认行多写 `auto_match → false`(已经关着时不写),撤销时一起重新打开。这个特征的自动匹配关着时(all to text 之后
 *   又亲手标了它),组头下多一行 `auto_match: false`,点了重新打开(同名的几条一起开)。只靠自动匹配成的组在关掉之后
 *   就没了,`auto_match: false` 只在特征页上看得到、点得开,开了组回来。
 * - 特征组组头的 `rename`(`all to text` 左边)就是特征改名(同一 spec 第 6 节「上一份 spec 侧栏组头的 `rename` 并进特征
 *   改名」):在组头下开改名的确认(components/FeatureRename.vue,和 features 页的 `rename` 同一块、同一个动作、同一批),确认后定位到
 *   新名字的那一组(组名按特征现在的名字取,改名后是新的一组)。同时只开一行(和 all to text 的确认行互相收起)。组没接上
 *   特征(没有特征现在叫、也没有特征以前叫过这些字)、同名的特征有几条(两台机器各建了一条)时点不了,悬停写明;有面板
 *   开着没存时照样能改名(规格 `.scratch/feature-edit-complete/spec.md` 第一节:开着的草稿跟着换),按钮带
 *   data-feedback-keep,作答面板开着时点它面板不关。
 * - 特征组组头的 `def`(`rename` 右边;规格 `.scratch/feature-edit-complete/spec.md` D11):在这一组的组头旁打开这个特征的
 *   定义面板(components/DefinitionPanel.vue,同原话里 `def` 打开的那一块,里面是名字加定义的那一块),能写能改(离开那一格
 *   就存,components/DefinitionPanel.vue);写到哪个特征照 annotate/featureRecords.ts 的 definitionTarget(同原话里的 def:同名的
 *   取写了定义的那条;没接上特征的组写下定义就建出这个名字的特征;认不准的点不了,悬停写原因)。改名照旧是组头的
 *   `rename`,面板里不放。同时只开一块;再点 `def`、面板上的 × 关,那一组没了(改名后组换成新名字的一组)也关。按钮和面板
 *   都带 data-feedback-keep,作答面板开着时在这里点、写不关作答面板。
 * - 定位(stores/atomLocate.ts;反馈面板原话编辑器工具行的 `locate` 发起):把那处引用指的特征的组展开(收起着的话)、滚到
 *   看得见、描一圈虚线粗边闪一下(LOCATE_FLASH_MS 毫秒)。
 * - 收起与展开(stores/itemCollapse.ts,记在本浏览器里,各 pattern 分开记;按原子分组时记下的不读,从全部展开起):
 *   组头开头的小三角收起这一组,只留组头
 *   (照原样全文,三个计数、places、all to text 与它的确认行照常),组里各处的行藏起来;页头 collapse all / expand all
 *   一次全收、全展,之后新出现的组跟它走。选中的那一处(图上点记号选的也算)在一个收起的组里时,这一组不自动展开,
 *   整组描黑粗边(同选中的行);一处在几组里,几组都描。
 * - 一处下面贴着 annotation-round 写在这条反馈旁的说明(components/RemarkItem.vue,stores/remarks.ts:「读成 X，所以改成
 *   Y」或其余说明),读错了点 wrong。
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
import { atomPlaces, type AtomPlaces } from '../annotate/atomToText'
import { definitionTarget, toTextWords } from '../annotate/featureRecords'
import { formerPlaces } from '../annotate/featureRename'
import type { AnnFeature } from '../annotate/model'
import {
  feedbackStatusTip, feedbackTone, groupCount, groupRefsOf, sortFeedbackGroups, tagHint, TAG_LEGEND_TIP,
  type FeedbackGroup, type FeedbackRow,
} from '../annotate/feedback'
import { rangeLinkWindow } from '../annotate/directLinks'
import FeatureRename from './FeatureRename.vue'
import RemarkItem from './RemarkItem.vue'
import { remarksOnFeedback } from '../annotate/remarks'
import { useRemarksStore } from '../stores/remarks'
import ToCurrentName from './ToCurrentName.vue'
import DefinitionPanel from './DefinitionPanel.vue'
import type { DefAnchor } from './definitionPanel'
import { RENAME_TIP, RENAME_TWO_TIP } from './renameTips'
import { trimName } from '../annotate/mentions'
import { isOwnFeedback, type AnnFeedback } from '../annotate/model'
import { VERMILION } from '../render/annotateLanes'
import { mayClosePanel, mayLeave } from '../stores/leaveDraft'
import { bi, biJoin, rawTip, tipText, type Bi } from '../i18n/tipText'

const ann = useAnnotationStore()
const appLink = useAppLinkStore()
const fb = useFeedbackStore()
const landing = useLandingStore()
const sampleNote = useSampleNoteStore()
const peek = useAtomPeekStore()
const collapse = useItemCollapseStore()
const loc = useAtomLocateStore()
const rs = useRemarksStore()

// 样式里用的颜色(scoped style 的 v-bind)
const RED_BG = VERMILION
// 改好了的行底:冷色,和朱红冷暖相反;比白底深一档,和组头、理由的白 / 浅灰分得开,仍能放黑字(色值待验证)
const FIXED_BG = '#9DC8E8'
// 还没评的行底:中等深度的黄,和朱红同是暖色但亮得多,和浅蓝冷暖相反;不取更淡的奶油黄,那种和理由的
// 浅灰底深浅相近、分不出来(色值待验证)
const UNJUDGED_BG = '#F5D76E'
// 没有定论的行底:中灰,不冷不暖,比另外三种都深;不用白底(和组头、组的白底分不开),也不用名字底的浅灰
// (--chip-bg,铺在白底上看不出)。黑字照样清楚(色值待验证)
const UNSURE_BG = '#969696'

const rows = computed(() => ann.feedbackOfPattern().filter(r => isOwnFeedback(r.feedback)))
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
const rowFormerTip = (now: string): Bi => bi(`former_name: here this 特征 is marked by hand under an earlier name of it `
  + `(主动引用 written in an old name); it counts as this 特征, now called ${now}. to current under the group header changes `
  + 'such words to the current name',
                       `former_name：这一处亲手标这个特征时写的是它以前的名字（写着旧名的主动引用），算作这个特征，它现在叫 ${now}。`
  + '组头下的 to current 能把这些字换成现在的名字')
const ROW_ASKED_TIP = bi('asked: this one came from a question you answered no to in the questions page (it is your feedback like the others; edit it as usual)',
                        'asked：来自答题——你在 questions 页答了 no 的那道题（和别的 feedback 一样是你的 feedback，照常改）')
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
/** 列表上面的小色块:行底的四档与各自的含义,照判的先后排(先碰上哪条就是哪种;档怎么分见 feedbackTone;色值和行底是同一条样式)。 */
const LEGEND: readonly { tone: ReturnType<typeof feedbackTone>; tip: Bi }[] = [
  { tone: 'red', tip: bi('red (matched): the app still buys on at least one day inside the range of the feedback. Days outside the '
    + 'range of the feedback that you said still count (upheld) and the app still buys are red too',
                         '红（matched）：feedback 的范围里，app 还有至少一天在买。feedback 的范围外，你亲口说过「还算」（upheld）的日子还在买，也算红') },
  { tone: 'unjudged', tip: bi('yellow (unjudged): the app no longer buys inside the range of the feedback, but on the same shape it moved '
    + 'to a day outside the range of the feedback, and you have not judged that day yet',
                              '黄（unjudged）：feedback 的范围里不买了，但在同一次形状上挪到了 feedback 的范围外的某天买，而那天你没评过') },
  { tone: 'unsure', tip: bi('gray: the app buys neither inside the range of the feedback nor on that shape, but it no longer recognizes the '
    + 'shape you marked, and the tag from the session is still there: either really fixed, or only recognized differently now. '
    + 'Also gray when the status could not be read',
                            '灰：feedback 的范围里和那次形状上都不买了，但 app 已经认不出你当时标的那次形状，而且会话挂的标签还在。'
    + '这说不准是真改好了，还是认法变了。状态没读到时也是灰') },
  { tone: 'fixed', tip: bi('blue: everything else, taken as fixed', '蓝：其余情况，当作改好了') },
]
/** 行的颜色档:red 朱红、unjudged 浅黄、fixed 浅蓝、unsure 中灰(见 feedbackTone)。 */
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
/** feedback、sample、pattern 定义里有没有写着这个特征旧名、能换成现名的主动引用(组头下那一行 to current 显示不显示) */
const hasFormer = (fid: string): boolean => !!ann.view && formerPlaces(ann.view, fid).editable > 0
/** 组头的 auto_match: false:重新打开 */
function reopen(g: FeedbackGroup): void {
  for (const f of autoOffOf(g)) ann.reopenAutoMatch(f.id)
}
/** 一个特征组的主动引用写成的各种字:接上特征的照认引用的规则取(现在的名字、旧名);没接上的只有组上的字 */
const wordsOf = (g: FeedbackGroup): string[] => (ann.view ? toTextWords(ann.view, g.text, g.fids) : [g.text])
/** 一个特征组的主动引用在哪几处(五类) */
const placesOf = (g: FeedbackGroup): AtomPlaces =>
  (ann.state ? atomPlaces(ann.state, wordsOf(g), ann.currentPattern) : { group: [], samples: [], other: [], patterns: [], blind: [] })
/** all to text:在这一组下开 / 收确认行(同时只开一行,rename 的确认也收起);有面板开着没存时不做事。 */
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
// ── rename:特征改名(确认在 components/FeatureRename.vue) ──
/** 开着改名确认的那一组(组的 key);没开为 null */
const renaming = ref<string | null>(null)
watch(groups, (gs) => { if (renaming.value && !gs.some(g => g.key === renaming.value)) renaming.value = null })
/** rename:在这一组下开 / 收改名的确认(同时只开一行,all to text 的确认行也收起);组没接上特征或同名的有几条时不做事。
 *  有面板开着没存时照样开(草稿跟着换,见 components/FeatureRename.vue)。 */
function askRename(g: FeedbackGroup): void {
  if (g.fids.length !== 1) return
  confirming.value = null
  renaming.value = renaming.value === g.key ? null : g.key
}
const RENAME_UNLINKED_TIP = bi('rename: off — these words are not connected to any 特征 (no 特征 has this name now or had it '
  + 'before), so there is no 特征 to rename',
                               'rename：点不了——这几个字没接上任何特征（没有特征现在叫、也没有特征以前叫过这个名字），没有可改名的特征')
/** rename 按钮的悬停(同 features 页、框面板、定义面板的 rename):组没接上特征、同名的有几条时写为什么点不了 */
const renameTip = (g: FeedbackGroup): Bi =>
  (g.fids.length === 0 ? RENAME_UNLINKED_TIP : g.fids.length > 1 ? RENAME_TWO_TIP : RENAME_TIP)

// ── def:组头打开这个特征的定义面板(components/DefinitionPanel.vue,同原话里 def 打开的那一块) ──
/** 侧栏上没有草稿:没有「这份草稿里选了另起新特征的名字」 */
const NO_FRESH: ReadonlySet<string> = new Set()
/** 开着定义面板的那一组(组的 key);没开为 null */
const defKey = ref<string | null>(null)
/** 面板默认贴着放的那一块:那一组的组头(打开时量;拖过的面板不跟) */
const defAnchor = ref<DefAnchor | null>(null)
const defGroup = computed(() => (defKey.value === null ? null : groups.value.find(g => g.key === defKey.value) ?? null))
/** 一组的字写定义时写到哪(annotate/featureRecords.ts 的 definitionTarget,同原话里的 def;认不准为 null) */
const defTargetOf = (g: FeedbackGroup) =>
  definitionTarget(ann.state?.features ?? [], g.text, NO_FRESH, ann.view?.name_history?.by_name)
const defTarget = computed(() => (defGroup.value ? defTargetOf(defGroup.value) : null))
/** 面板页头写的名字:特征现在的名字;还没接上特征的写组上的字 */
const defName = computed(() => {
  const f = defTarget.value?.feature
  return f ? trimName(f.name) : defGroup.value?.text ?? ''
})
/** def:开 / 关这一组的定义面板(同时只开一块);认不准写到哪时不开 */
function toggleDef(g: FeedbackGroup, e: MouseEvent): void {
  if (defKey.value === g.key) { defKey.value = null; return }
  if (!defTargetOf(g)) return
  const head = (e.currentTarget as HTMLElement | null)?.closest('.fb-ghead')?.getBoundingClientRect()
  defAnchor.value = head ? { left: head.left, right: head.right, top: head.top } : null
  defKey.value = g.key
}
// 那一组没了(改名后组换成新名字的一组、退回之后、别处删掉了)就关面板
watch(defGroup, (g) => { if (defKey.value !== null && !g) defKey.value = null })
const DEF_TIP = bi('def: open the 定义 of this 特征 in a panel beside the group, to read, write or edit it (saved when you '
  + 'leave the box); rename stays on this header',
'def：在这一组旁边的面板里打开这个特征的定义，可看、可写、可改（离开那一格就存）；改名照旧用组头的 rename')
const DEF_ON_TIP = bi('def (on): close the panel', 'def（按下）：关掉面板')
const DEF_UNSURE_TIP = bi('def: off — it is unclear which 特征 these words mean (an earlier name of more than one 特征)',
                          'def：点不了——认不准这几个字指的是哪个特征（以前是不止一个特征的名字）')
/** def 按钮的悬停:开着时说关;认不准写到哪时说为什么点不了 */
const groupDefTip = (g: FeedbackGroup): Bi =>
  (defKey.value === g.key ? DEF_ON_TIP : defTargetOf(g) ? DEF_TIP : DEF_UNSURE_TIP)
const AUTO_MATCH_OFF_TIP = bi('auto_match: false — words equal to the name of this 特征 count only where you marked them by '
  + 'hand. Click to turn its 自动匹配 back on: such words count again without marking',
                              'auto_match: false：和这个特征名字一样的字，只有你亲手标的才算。点一下重新打开自动匹配：没标的同样的字'
  + '又照算')
const AUTO_MATCH_TO_OFF_TIP = bi('auto_match → false: confirming also turns off the 自动匹配 of this 特征: the same words left '
  + 'unmarked no longer count; words you mark by hand later still count. The features page shows auto_match: false and can '
  + 'turn it back on; undo turns it back on too',
                                 'auto_match → false：确认后这个特征的自动匹配也关掉：留下的同样的字不再算它；以后亲手标的照算。'
  + 'features 页上显示 auto_match: false，点它能重新打开；undo 也会一起打开')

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

const PEEK_TIP = bi('places: look through the places whose own words have a 引用 of this 特征 (主动引用 or 自动匹配; '
  + 'feedback, blind marks and samples of every pattern) one at a time, in a window beside the chart; read-only (on a blind '
  + 'mark, a 引用 can be taken out or brought back one place at a time); the 主图 and an open panel stay as they are',
                    'places：在图旁边的小窗里一处一处翻看原话引用了这个特征的各处（主动引用和自动匹配都算；所有 pattern 的 '
  + 'feedback、盲看标记和 sample）；只读（盲看标记上的引用可以逐处退出、恢复），主图和开着的面板都不动')
const TO_TEXT_TIP = bi('all to text: turn every 主动引用 of this 特征 back into plain words '
  + '(feedback of every pattern, sample notes, pattern 定义); the words stay as they are. Blind marks cannot be changed and keep them. '
  + 'Also turns off the 自动匹配 of its 特征, so the words left do not count again by themselves. '
  + 'Shows the counts first and asks; the last one can be undone',
                       'all to text：把这个特征的主动引用在所有地方（所有 pattern 的 feedback、sample 的 note、pattern 定义）一起退回普通文字，'
  + '字不动；盲看标记改不了，照原样留着。同时关掉它那个特征的自动匹配，留下的字不会再被自己认回去。'
  + '先列出各处的数、问一下；最近这一次可以撤销')
const GROUP_TIP = bi('places in this group with a 主动引用 of this 特征 (feedback of the current pattern); places with it only by '
  + '自动匹配 are not counted', '这一组里主动引用了这个特征的处数（当前 pattern 的 feedback）；只是自动匹配上的不算')
const SAMPLES_TIP = bi('samples whose note has a 主动引用 of this 特征 (every pattern)', 'note 里主动引用了这个特征的 sample 数（不分 pattern）')
const OTHER_TIP = bi('feedback of other patterns with a 主动引用 of this 特征', '别的 pattern 里主动引用了这个特征的 feedback 数')
const PATTERN_TIP = bi('pattern 定义 with a 主动引用 of this 特征 (every pattern; one 定义 counts once); the plain text of '
  + 'the 定义 stays as it is', '主动引用了这个特征的 pattern 定义数（不分 pattern，一个定义算一处）；定义的纯文字不变')
const BLIND_TIP = bi('blind marks with a 主动引用 of this 特征: they cannot be changed once made, so they keep it',
                     '主动引用了这个特征的盲看标记数：盲看标记创建后不能改，照原样留着')
const CONFIRM_TIP = bi('turn it back into plain words in all these places and turn off the 自动匹配 of its 特征, saved in one '
  + 'batch (undo is in the page header)',
                       '在这些地方一起退回普通文字，并关掉它那个特征的自动匹配，一批存完（页头有 undo）')
const CANCEL_TIP = bi('do nothing', '不改')

function jump(r: FeedbackRow): void {
  if (!mayLeave(r)) return
  const f = r.feedback
  fb.select(f.id)
  landing.land(r.symbol, rangeLinkWindow(f.start, f.end), f.start, () => fb.select(f.id))
}

/** edit:同 jump 落过去,落下后请图表在那条记号旁打开面板。 */
function edit(r: FeedbackRow): void {
  if (!mayLeave(r) || (fb.panel?.editingId !== r.feedback.id && !mayClosePanel())) return      // 同一只股票上也要换掉开着的面板
  const f = r.feedback
  fb.select(f.id)
  landing.land(r.symbol, rangeLinkWindow(f.start, f.end), f.start, () => { fb.select(f.id); fb.requestEdit(f.id) })
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量;文字一律黑(会话原因标签除外),颜色只在行底与描边上 */
.fb-head { margin: 0 0 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: help; }
/* 色块与 collapse all 那一行:往下滚时停在页签下面(页签的高 --tabs-h 见 AnnotationSidebar.vue);白底盖住滚过去的行,
   左右各伸出 8px(侧栏内容的边距),选中行描在行外的粗边也盖住 */
.feedback-page { --fb-bar-h: 28px; }
.fb-bar {
  position: sticky; top: var(--tabs-h, 0px); z-index: 1; min-height: var(--fb-bar-h);   /* 栏窄、字又放大(textScale.ts)时折行 */
  margin: -4px -8px 2px; padding: 4px 8px; background: #fff;
}
.fb-swatch { width: 16px; height: 16px; border: 1px solid; border-radius: 3px; cursor: help; }
.fb-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }
/* 一组 = 一个特征、一行或一个旧 issue:深色细框圈住,组头在上(白底)、各处一行在下 */
.fb-group {
  display: flex; flex-direction: column; gap: 3px; padding: 4px;
  border: 1px solid var(--line-strong); border-radius: 5px; background: #fff;
  scroll-margin-top: calc(var(--tabs-h, 0px) + var(--fb-bar-h) + 4px);   /* 定位滚过来时,组头不被停在顶上的两行盖住 */
}
/* 定位过来的那一组:描一圈虚线粗边,闪一下就没(和选中的实线粗边分得开) */
.fb-group.located { outline: 3px dashed var(--ink); outline-offset: -1.5px; }
/* 收起的组里有选中的那一处:整组描黑粗边,粗细同选中的行(.fb-row.on) */
.fb-group.on { outline: 3.5px solid var(--ink); outline-offset: -1.5px; }
.fb-tri { padding: 0 3px; }
.fb-ghead { display: flex; flex-direction: column; gap: 2px; padding: 0 2px 2px; }
.fb-counts { display: inline-flex; flex-wrap: wrap; gap: 0 8px; white-space: nowrap; }
.fb-row {
  padding: 2px 6px; cursor: pointer;
  border: 1px solid var(--line); border-radius: 4px; background: #fff; color: var(--ink);
}
/* 四档行底;列表上面的小色块用同一条 */
.fb-row.red, .fb-swatch.red { background: v-bind(RED_BG); border-color: v-bind(RED_BG); }
.fb-row.unjudged, .fb-swatch.unjudged { background: v-bind(UNJUDGED_BG); border-color: v-bind(UNJUDGED_BG); }
.fb-row.fixed, .fb-swatch.fixed { background: v-bind(FIXED_BG); border-color: v-bind(FIXED_BG); }
.fb-row.unsure, .fb-swatch.unsure { background: v-bind(UNSURE_BG); border-color: v-bind(UNSURE_BG); }
/* 选中的那一处:黑粗边,粗细同图上选中的反馈记号(render/feedbackStrip.ts 的 FEEDBACK_SELECTED_STROKE_W);
   一半压在行里、一半在行外,不压字、不碰相邻的行 */
.fb-row.on { outline: 3.5px solid var(--ink); outline-offset: -1.5px; }
.fb-node { padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; }
/* all to text 的确认行:组头下一行,上边一道细线和组头分开;四个计数之间拉开些(同组头的计数) */
.fb-confirm { padding-top: 3px; border-top: 1px dashed var(--line-strong); column-gap: 8px; }
</style>
