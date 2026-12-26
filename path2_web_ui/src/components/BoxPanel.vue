<template>
  <div v-if="sel" class="box-panel" data-testid="box-panel">
    <div v-if="cur" class="ann-blk cur" data-testid="current-sample">
      <button type="button" class="ann-btn on" data-testid="current-sample-button"
              :title="tipText(CUR_SAMPLE_TIP)"
              @click="ann.selectSample(cur.sample.id)">{{ sampleTag(cur.sample, curLetter) }}</button>
      <MemberChain :sample="cur.sample" :chart="cur.chart" :editable="false" tid="current-sample-members" />
    </div>
    <div class="ann-hdr">
      <span class="ann-sym" data-testid="box-span" :title="tipText(SPAN_TIP)">{{ sel.box.start }} – {{ sel.box.end }}</span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="box-delete" :title="tipText(DELETE_TIP)" @click="ann.deleteBox(sel.box.id)">delete</button>
    </div>
    <div class="ann-kv">
      <!-- 名字加定义的那一块(FeatureNameDef.vue,和 features 页、定义面板同一块):占满两列,名字那一行前面写 feature,
           定义在它下面(同样两列) -->
      <FeatureNameDef v-if="feature && !picking" class="span2" :name="feature.name" :feature="feature" rename-by="id"
                      name-tid="box-feature">
        <template #lead><span class="ann-k fnd-key" :title="tipText(FEATURE_TIP)">feature</span></template>
        <button type="button" class="ann-btn" data-testid="box-change-feature" :title="tipText(CHANGE_FEATURE_TIP)"
                @click="ann.renaming = true">⇄</button>
      </FeatureNameDef>
      <template v-else>
      <span class="ann-k" :title="tipText(FEATURE_TIP)">feature</span>
      <div v-if="picking" class="picker">
        <div class="ann-row" data-testid="feature-suggestions">
          <button v-for="s in naming.list" :key="s.key" type="button"
                  :class="['ann-btn', 'word', { near: s.near }]"
                  :data-testid="`suggest-${s.text}`"
                  :title="tipText(defTip(s.definition))"
                  @click="useFeature(s)">{{ s.text }}</button>
        </div>
        <div class="ann-row">
          <input ref="nameInput" v-model="query" class="ann-input" data-testid="feature-input"
                 spellcheck="false" autocomplete="off" @keydown.enter.prevent="pickTyped" />
          <button type="button" class="ann-btn" data-testid="feature-use-typed" :disabled="!query.trim()"
                  :title="tipText(query.trim() ? USE_NAME_TIP : USE_NAME_OFF_TIP)" @click="pickTyped">+</button>
          <button v-if="sel.box.feature" type="button" class="ann-btn" data-testid="feature-cancel" @click="ann.renaming = false; query = ''">cancel</button>
        </div>
        <FeatureSeen :items="naming.seen" :reuse="reuseOf(hintPools.pool, query)" tid="feature-seen" @pick="useFeature" />
      </div>
      <div v-else class="ann-row">
        <b class="ann-biz" data-testid="box-feature">{{ feature?.name }}</b>
      </div>
      </template>

      <template v-if="read">
        <span class="ann-k" :title="tipText(boxWhere ? BOX_WHERE_ORIGIN : NODE_TIP)">node</span>
        <div class="ann-row" data-testid="box-node">
          <span class="ann-sym">{{ read.node }}{{ boxWhere ? ' where' : '' }}</span>
          <span v-if="cmp.notes[boxWhere ?? read.node]" class="ann-biz">{{ cmp.notes[boxWhere ?? read.node] }}</span>
        </div>
      </template>

      <span class="ann-k" :title="tipText(MEMBER_OF_KEY_TIP)">member_of</span>
      <div class="ann-row" data-testid="box-member-of">
        <button v-for="r in memberOf" :key="r.sample.id" type="button"
                :class="['ann-btn', { on: r.state === 'member' }]"
                :disabled="!r.editable" :data-testid="`member-of-${r.sample.id}`" :data-state="r.state"
                :title="tipText(MEMBER_OF_TIP[r.editable ? r.state : r.state === 'member' ? 'other' : r.state])"
                @click="ann.toggleMember(r.sample.id, sel.box.id)">
          {{ sampleTag(r.sample, letters.get(r.sample.id)) }}<span v-if="r.sample.pattern !== ann.currentPattern" :class="r.sample.pattern === null ? 'ann-sym pad' : 'ann-pat'">{{ r.sample.pattern ?? 'unsorted' }}</span>
        </button>
        <span v-if="!memberOf.length" class="ann-nil" :title="tipText(NO_SAMPLE_TIP)">—</span>
      </div>

      <template v-if="pRows.length">
        <span class="ann-k" :title="tipText(PARENT_RULE)">parent</span>
        <div class="parents" data-testid="box-parent">
          <div v-for="r in pRows" :key="r.other.id" class="ann-row">
            <button type="button" :class="['ann-btn', { on: r.on }]" data-testid="parent-toggle"
                    :title="tipText(parentTip(r))" @click="ann.toggleBoxParent(sel.box.id, r)"><span class="nest">∩</span></button>
            <span class="ann-sym" data-testid="parent-rel" :title="tipText(REL_TIP[r.rel])">{{ r.rel }}</span>
            <span :class="{ 'ann-off': !r.on }">
              <span v-if="r.other.feature" class="ann-biz">{{ ann.nameOf(r.other.feature) }}</span>
              <span v-else class="ann-sym">unnamed</span>
              <span class="ann-sym"> {{ r.other.start }} – {{ r.other.end }}</span>
            </span>
          </div>
        </div>
      </template>

      <template v-if="feature && !picking">
        <span class="ann-k" :title="tipText(ATTRS_TIP)">attrs</span>
        <div class="attrs" data-testid="box-attrs">
          <div v-for="w in kidWords" :key="`kid-${w}`" class="ann-row" :data-testid="`kid-${ann.nameOf(w)}`">
            <span class="ann-sym nest" :title="tipText(kidTip(w))">∪</span>
            <span class="ann-biz">{{ ann.nameOf(w) }}</span>
            <span v-if="hasChild(w)" class="ann-sym" :title="tipText(HAS_CHILD_TIP)">true</span>
            <template v-else>
              <button v-if="state(w) === 'true'" type="button" class="ann-btn on" :data-testid="`kid-true-${ann.nameOf(w)}`"
                      :title="tipText(OLD_TRUE_TIP)" @click="ann.setAttr(sel.box.id, w, true)">true</button>
              <button type="button" :class="['ann-btn', { on: state(w) === 'false' }]"
                      :title="tipText(LACKS_TIP)" @click="ann.setAttr(sel.box.id, w, false)">false</button>
              <span v-if="state(w) === 'null'" class="ann-nil" :title="tipText(NOT_JUDGED_TIP)">null</span>
            </template>
          </div>
          <div v-for="w in attrWords" :key="w" class="ann-row" :data-testid="`attr-${ann.nameOf(w)}`">
            <span class="ann-biz">{{ ann.nameOf(w) }}</span>
            <button type="button" :class="['ann-btn', { on: state(w) === 'true' }]" :data-testid="`attr-true-${ann.nameOf(w)}`"
                    :title="tipText(HAS_TIP)" @click="ann.setAttr(sel.box.id, w, true)">true</button>
            <button type="button" :class="['ann-btn', { on: state(w) === 'false' }]" :data-testid="`attr-false-${ann.nameOf(w)}`"
                    :title="tipText(LACKS_TIP)" @click="ann.setAttr(sel.box.id, w, false)">false</button>
            <span v-if="state(w) === 'null'" class="ann-nil" :data-testid="`attr-null-${ann.nameOf(w)}`" :title="tipText(NOT_JUDGED_TIP)">null</span>
          </div>
          <div class="ann-row">
            <input v-model="attrDraft" class="ann-input attr-input" list="ann-attr-words" data-testid="attr-input"
                   spellcheck="false" autocomplete="off" @keydown.enter.prevent="addAttr()" />
            <button type="button" class="ann-btn" data-testid="attr-add" :disabled="!attrDraft.trim() || !!attrDup"
                    :title="tipText(attrDup ?? (attrDraft.trim() ? ADD_ATTR_TIP : ADD_ATTR_OFF_TIP))" @click="addAttr()">+ attr</button>
            <datalist id="ann-attr-words">
              <option v-for="f in attrChoices" :key="f.key" :value="f.text" />
            </datalist>
          </div>
          <FeatureSeen :items="attrSeen" :reuse="reuseOf(hintPools.pool, attrDraft)" tid="attr-seen" :off="it => listedTip(it.text)"
                       @pick="it => addAttr(it.text)" />
        </div>
      </template>

      <span class="ann-k" :title="tipText(NOTE_TIP)">note</span>
      <input ref="noteInput" :key="sel.box.id" class="ann-input" data-testid="box-note" :value="sel.box.note ?? ''"
             @change="ann.setBoxNote(sel.box.id, ($event.target as HTMLInputElement).value)" />
      <template v-if="noteSegs.some(g => g.kind !== 'text')">
        <span />
        <div class="ann-biz note-marks" data-testid="box-note-marks" :title="tipText(NOTE_MARKS_TIP)"><template
          v-for="(g, k) in noteSegs" :key="k"><span v-if="g.kind !== 'text'" :class="['ann-feat', g.defined ? 'is-def' : 'is-nodef']"
          data-testid="box-note-feature" :data-feature="g.name ?? ''" :data-state="g.kind"
          :title="tipText(noteFeatTip(g))">{{ g.text }}</span><template v-else>{{ g.text }}</template></template></div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * selection 页里选中一个框时的内容:起止、特征(起名或换特征)、定义、member_of、parent(框套框的 ∩)、属性三态、note。
 * - 特征与定义:起好名的框是名字加定义的那一块(components/FeatureNameDef.vue,规格 `.scratch/feature-edit-complete/spec.md`
 *   第二节,和 features 页、原话里 `def` 打开的定义面板同一块):名字、`rename`、⇄、定义。`rename` 改的是这个特征在各处的
 *   名字(所有图上它的框、属性、主动引用它的字一起换,在名字下面开改名的确认,同 features 页);⇄ 是起名或换特征,换的是
 *   这个框属于哪个特征,不改任何特征的名字(D10;两个的悬停各写清自己改的是什么:防的是想给这个框换特征,却把特征在
 *   各处的名字改了)。
 * - 顶上:这张图上有当前样本时,一条它的成员链(只显示),点样本回到它;
 * - member_of:收了它的全部样本(别的 pattern 的灰、点不了,只读)和当前 pattern 里能收它的样本,点一下收进或拿掉;
 *   框跨过样本日的那个样本变灰、点不了。删框前在这里看得见会波及哪些样本;
 * - 起名(annotate/hints.ts 的 namingHints,规格 `.scratch/feature-unification/spec.md` 第 7 节、D4～D6、D32):列出全部
 *   特征(下次保存会补建的主动引用也算),和输入有共同字(名字或定义里)的排最前、加粗,其余先按这个 pattern 用到没有、
 *   用到的里只在反馈原话里用到的排后,再按框数、属性数加样本原话里的处数(反馈原话里的不算)、最近用过的排;
 *   输入框下面是看得见已有的(和输入同名、名字被输入包含的特征,各带框里、原话里用过几处,FeatureSeen.vue),点它是
 *   用这个特征;回车或 `+` 用输入的名字(有同名的特征就用它,没有就新起;输入框空着时 `+` 点不了);
 * - 定义:还空着时留一格写,写下后点 ✎ 随时能改(格与写之前的提示见 DefinitionField.vue);
 * - parent:它现在属于的框(∩ 亮,点掉 = detach 或拿掉 attach),以及能手动挂上的交叠、更长的框(∩ 灭,点上 = attach);
 *   每行 ∩ 后面写一个词说明两个框在日期上的关系:contains(那个框把它整个包住,只有这种才默认属于)、
 *   overlaps(只重合一部分,要手动点上才属于);规则全文在 parent 这个键的悬停里。只列它范围里的框:
 *   它被样本收着时,只列和它同被一个样本收着的框(别的样本各自的框不列);没被收着时列整张图上的;
 * - 属性:列出同一特征的框用过的属性(全部图),默认 null;再点一下已按下的那个回到 null(这一行留着);加属性的输入框
 *   下拉里的特征照起名的排法排,输入框下面同样是看得见已有的;输入框空着时 `+ attr` 点不了;上面已经列着的名字
 *   (还没判的、带 ∪ 的都算)不能再加:下拉里不列,`+ attr` 与下面那个名字点不了,悬停写该点哪里(listedTip);
 *   在这个特征下画成过子框的词写成「∪ 词」,不给 true 按钮(有就在框里画,画了这一行写 true);还是普通属性时点过的 true
 *   照样显示成按下的 true,点掉就没了;
 * - note:输入框照旧(离开或回车存)。存下的 note 里有和特征名一样的字时,下面另显示一行存下的 note、那几个字底下画线
 *   (自动匹配,有定义的实线、没定义的虚线;认法同原话编辑器与会话,annotate/textMentions.ts)。框的 note 里的引用只算
 *   提到、不进任何次数,也不提供逐处退出,所以这一行只读、点不了(规格 `.scratch/feature-unification/spec.md` 第 2 节、
 *   第 4 节末)。没有对上的字时不出这一行;
 * - compare 下特征 map 到 app 的某个 node 时多一行 node:app 用哪一部分认这个特征(node 名 + mapping 里的说明;由 node 上的一条 where 认的,名字后写 where)。
 *   不写 app 把这个框认到哪一档:那是找 app 错在哪一步用的,归会话看
 *   (stores/compare.ts 的 boxReads;框的左端不比)。
 */
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useCompareStore } from '../stores/compare'
import { useViewStore } from '../stores/view'
import { useUnsavedInput } from '../stores/unsaved'
import { useBoxDraftsStore } from '../stores/boxDrafts'
import { attrState, attrWordsOf, chartParents, kidWordsOf, parentRows, type ParentRow } from '../annotate/model'
import { namingHints, reuseOf, seenOf, type HintCtx, type HintItem } from '../annotate/hints'
import { useHintPoolStore } from '../stores/hintPool'
import { memberOfRows, sampleLetters, sampleTag } from '../annotate/samples'
import { boxNoteSegs, type TextSeg } from '../annotate/textMentions'
import FeatureNameDef from './FeatureNameDef.vue'
import FeatureSeen from './FeatureSeen.vue'
import { defTip } from './seenTips'
import MemberChain from './MemberChain.vue'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import {
  attrsOrigin, BOX_NODE_ORIGIN, BOX_WHERE_ORIGIN, BOX_NOTE_ORIGIN, FEATURE_ORIGIN, kidOrigin, memberOfOrigin, parentOrigin,
} from '../i18n/originTips'

// 各格的悬停(两版;特征名、定义原文是用户的字,两版原样);字段名的悬停先说它是什么、怎么来的、和谁对应(i18n/originTips.ts)
const CUR_SAMPLE_TIP = bi('current sample: boxes drawn now join it by default; click to return to it',
                          '当前 sample：现在画的框默认并进它；点一下回到它')
const SPAN_TIP = bi('start – end; drag the box edges on its lane to change', '起 – 止；在它的 lane 上拖框的边来改')
const DELETE_TIP = bi('delete this box now (key: Delete)', '立刻删掉这个框（按键：Delete）')
const FEATURE_TIP = FEATURE_ORIGIN
const USE_NAME_TIP = bi('use this name (an existing 特征 with the same name is reused)', '用这个名字（已有同名的特征就沿用它）')
const USE_NAME_OFF_TIP = bi('type a name in the input first', '先在输入框里打一个名字')
const CHANGE_FEATURE_TIP = bi('⇄: give this box another 特征 (pick one, or type a new name); this changes only which 特征 the box '
  + 'marks, and no 特征名 changes (rename does that)',
                               '⇄：给这个框换一个特征（挑一个，或打一个新名字）；只改这个框属于哪个特征，不改任何特征名'
  + '（改特征名用 rename）')
const NODE_TIP = BOX_NODE_ORIGIN
/** 认这个框的特征的那条 where(它说的是那一段的性质);node 本身就是它的为 null */
const boxWhere = computed(() => cmp.whereOfFeature(sel.value?.box.feature ?? null))
const MEMBER_OF_KEY_TIP = memberOfOrigin(bi('Samples of other patterns are read-only', '别的 pattern 的 sample 只读'))
const NO_SAMPLE_TIP = bi('no sample on or after its start yet', '它的起点当天及之后还没有 sample')
const ATTRS_TIP = attrsOrigin(bi('true: has · false: lacks · null: not judged yet. Judge only by what is visible on or before the sample date',
                     'true：有 · false：没有 · null：还没判。只按 sample date 当天及之前看得到的来判'))
const HAS_CHILD_TIP = bi('a child box with this 特征 is drawn inside', '里面画了这个特征的子框')
const OLD_TRUE_TIP = bi('has: pressed when this was an ordinary attribute, no box is drawn inside for it; click again = back to null, and then there is no true here to click',
                        '有：还是普通属性时点的，框里面没画它的框；再点一次 = 回到 null，之后这里就没有 true 可点了')
const HAS_TIP = bi('has; click again = back to null', '有；再点一次 = 回到 null')
const LACKS_TIP = bi('lacks; click again = back to null', '没有；再点一次 = 回到 null')
const NOT_JUDGED_TIP = bi('not judged yet', '还没判')
const ADD_ATTR_TIP = bi('add an attribute (an existing 特征, or a new one); starts as true',
                        '加一个属性（已有的特征，或新起一个）；起始为 true')
const ADD_ATTR_OFF_TIP = bi('type the name of an attribute in the input first', '先在输入框里打属性的名字')
const NOTE_TIP = BOX_NOTE_ORIGIN
const NOTE_MARKS_TIP = bi('the saved note again, with the words equal to a 特征名 underlined (自动匹配): a box note only '
  + 'mentions them, they are not counted anywhere, and they cannot be taken out one place at a time here',
'再显示一遍存下的 note，和特征名一样的字画了线（自动匹配）：框的 note 只算提到了它们，不进任何次数，这里也不能逐处退出')
/** 框的 note 里画线的字的悬停 */
function noteFeatTip(g: TextSeg): Bi {
  return bi(`these words equal the name of the 特征 ${g.name} (自动匹配); in a box note they only count as mentioning it, not `
    + 'in any count, and cannot be taken out here',
  `这几个字和特征「${g.name}」的名字一样（自动匹配）；框的 note 里只算提到了它，不进任何次数，这里也不能退出`)
}
/** 「∪ 词」一行的悬停 */
const kidTip = (w: string): Bi =>
  kidOrigin(ann.nameOf(w) ?? '', ann.nameOf(feature.value?.id ?? '') ?? '', kidSources.value.get(w) ?? [])

// parent 一行的规则(键的悬停)、每行那个词的意思、∩ 点下去会怎样
const PARENT_RULE = parentOrigin(bi('∩ on = belongs, off = does not. '
  + 'scope: a box held by samples (member_of) only looks among boxes held by one of the same samples; a box held by no sample looks among all boxes on the chart. '
  + 'contains: the other box covers it entirely; it belongs to the shortest such box by default, click ∩ off to say it just happens to lie inside. '
  + 'overlaps: the other box is longer and shares only some days with it; never automatic, click ∩ on to attach by hand.',
'∩ 亮 = 属于，灭 = 不属于。'
  + '范围：被 sample 收着（member_of）的框，只在同被其中某个 sample 收着的框里找；没被任何 sample 收着的框，在整张图的框里找。'
  + 'contains：那个框把它整个包住；默认属于包住它的最短那个框，点灭 ∩ 表示它只是碰巧落在里面。'
  + 'overlaps：那个框更长，只和它重合一部分日子；从不自动属于，点亮 ∩ 才手动挂上'))
const REL_TIP: Record<ParentRow['rel'], Bi> = {
  contains: bi('this box lies entirely inside that one; belongs by default to the shortest box that contains it',
               '这个框整个落在那个框里；默认属于包住它的最短那个框'),
  overlaps: bi('that box is longer and shares only some days with this one; belongs only if you click ∩ on',
               '那个框更长，只和这个框重合一部分日子；点亮 ∩ 才属于'),
}
const PARENT_TIP: Record<ParentRow['via'], Bi> = {
  default: bi('belongs by default (contained); click off = it just happens to lie inside', '默认属于（被包住）；点灭 = 它只是碰巧落在里面'),
  attach: bi('attached by hand; click off = back to the default', '手动挂上的；点灭 = 回到默认'),
  detached: bi('contained, but marked as not belonging; click on = belongs again', '被包住，但标成了不属于；点亮 = 重新属于'),
  candidate: bi('not attached; click on = it belongs to this box', '没挂上；点亮 = 它属于这个框'),
}
const ALSO_CONTAINS_TIP = bi('also contains it, but the default is the shortest containing box; click on = it belongs to this box instead',
                             '也包住了它，但默认属于包住它的最短那个框；点亮 = 改为属于这个框')
function parentTip(r: ParentRow): Bi {
  // 被两个以上的框包住时,默认只属于最短的那个,其余的也列成可挂的
  return r.via === 'candidate' && r.rel === 'contains' ? ALSO_CONTAINS_TIP : PARENT_TIP[r.via]
}

const MEMBER_OF_TIP = {
  member: bi('member box of this sample; click to remove', '这个 sample 的 member box；点一下移出'),
  open: bi('not a member box of this sample; click to add', '不是这个 sample 的 member box；点一下加进来'),
  crosses: bi('crosses sample date: this box ends after the sample date, so it cannot be a member box',
              '跨过 sample date：这个框在 sample date 之后才结束，不能当 member box'),
  other: bi('member box of a sample of another pattern; read-only (switch the pattern to edit)',
            '别的 pattern 的 sample 的 member box；只读（切换 pattern 才能改）'),
} as const

const ann = useAnnotationStore()
const sel = computed(() => ann.selectedBox)
const cmp = useCompareStore()
const view = useViewStore()
const read = computed(() => (sel.value ? cmp.boxReads.get(sel.value.box.id) ?? null : null))
// 这张图上的当前样本:画框时顶上一条它的成员链,看得见新画的框收没收进去
const cur = computed(() => (ann.currentSample && sel.value && ann.currentSample.chart.symbol === sel.value.chart.symbol
  ? ann.currentSample : null))
const letters = computed(() => sampleLetters(sel.value?.chart ?? null, ann.currentPattern))
const curLetter = computed(() => (cur.value ? letters.value.get(cur.value.sample.id) ?? null : null))
const memberOf = computed(() => (sel.value ? memberOfRows(sel.value.box, sel.value.chart, ann.currentPattern) : []))
const feature = computed(() => (sel.value?.box.feature ? ann.featureById.get(sel.value.box.feature) ?? null : null))
const picking = computed(() => !!sel.value && (!sel.value.box.feature || ann.renaming))
const days = computed(() => (sel.value ? ann.daysBySymbol[sel.value.chart.symbol] ?? [] : []))
/** 存下的 note 切成的各段:普通字、自动匹配上的特征名 */
const noteSegs = computed(() => boxNoteSegs(sel.value?.box.note ?? '', ann.state?.features ?? []))

const query = ref('')
const nameInput = ref<HTMLInputElement | null>(null)
const attrDraft = ref('')
const noteInput = ref<HTMLInputElement | null>(null)
// 打了还没确认的名字、属性,离开那一格才存的 note(单行输入框里换行会被去掉,比的时候一样去掉)
// 属性名上面已经列着的不算:它加不进去,没有可存的
useUnsavedInput(() => !!sel.value && (!!query.value.trim() || !attrDup.value && !!attrDraft.value.trim()
  || (!!noteInput.value && noteInput.value.value !== (sel.value.box.note ?? '').replace(/[\r\n]/g, ''))))

const drafts = useBoxDraftsStore()
const hintPools = useHintPoolStore()
/** 起名、加属性的排法看当前 pattern 用到没有(mapping 写了的也算) */
const namingCtx = computed<HintCtx>(() => ({ pattern: ann.currentPattern, nodes: [], selfId: null, naming: true,
                                            mapped: hintPools.mappedOf(ann.currentPattern) }))
const naming = computed(() => namingHints(hintPools.pool, namingCtx.value, query.value))
/** 加属性:下拉里的特征按起名的排法;输入框下面是看得见已有的 */
const attrChoices = computed(() => namingHints(hintPools.pool, namingCtx.value, '').list.filter(f => !listedTip(f.text)))
const attrSeen = computed(() => seenOf(hintPools.pool, namingCtx.value, attrDraft.value))

const pRows = computed(() => (sel.value
  ? parentRows(sel.value.box, sel.value.chart.boxes, sel.value.chart.samples, days.value) : []))
const parentsHere = computed(() => (sel.value
  ? chartParents(sel.value.chart.boxes, sel.value.chart.samples, days.value) : {}))
const kidSources = computed(() => (feature.value && ann.state
  ? kidWordsOf(feature.value.id, ann.state.charts, s => ann.daysBySymbol[s] ?? null) : new Map<string, string[]>()))
const kidWords = computed(() => [...kidSources.value.keys()])

// 选中这个框期间列出过的属性一直留着:点回 null 后,即使没有别的框用它,这一行也不消失
const seenAttrs = ref<{ key: string; words: string[] }>({ key: '', words: [] })
const seenKey = computed(() => `${sel.value?.box.id}|${feature.value?.id}`)
const attrWords = computed(() => {
  if (!feature.value || !ann.state || !sel.value) return []
  const ws = seenAttrs.value.key === seenKey.value ? [...seenAttrs.value.words] : []
  for (const k of [...attrWordsOf(feature.value.id, ann.state.charts), ...Object.keys(sel.value.box.attrs ?? {})]) {
    if (!ws.includes(k)) ws.push(k)
  }
  return ws.filter(w => !kidWords.value.includes(w) && ann.featureById.has(w))
})
watch(attrWords, (ws) => {
  const cur = seenAttrs.value
  if (cur.key !== seenKey.value || ws.some(w => !cur.words.includes(w))) seenAttrs.value = { key: seenKey.value, words: ws }
}, { immediate: true })

const state = (w: string) => attrState(sel.value!.box, w)
const hasChild = (w: string) =>
  !!sel.value && sel.value.chart.boxes.some(c => c.feature === w && parentsHere.value[c.id] === sel.value!.box.id)

function pickTyped() {
  if (!sel.value || !query.value.trim()) return
  ann.setBoxFeature(sel.value.box.id, { name: query.value })
  query.value = ''
}

/** 点一个候选或看得见已有的那一条:框用这个特征(还没有特征记录的按名字新起,同名就是它) */
function useFeature(it: HintItem) {
  if (!sel.value) return
  const id = it.fids?.[0]
  ann.setBoxFeature(sel.value.box.id, id ? { id } : { name: it.text })
  query.value = ''
}

/**
 * 这个名字上面 attrs 里已经列着(∪ 那几行、属性那几行,还没判的也算):不能再加一次,返回为什么、该点哪里;没列着为 null。
 * 照那一行现在的值说:已经按下的那个再点一次会回到 null,不能叫他去点。
 */
function listedTip(name: string): Bi | null {
  const n = name.trim()
  const w = [...kidWords.value, ...attrWords.value].find(x => ann.nameOf(x) === n)
  if (!w) return null
  const now = state(w)
  if (!kidWords.value.includes(w)) {
    return now === 'null' ? bi('already listed above: press true / false in its row', '上面已经有这一行：直接点那一行的 true / false')
      : now === 'true' ? bi('already listed above, now true; to change it to lacks, press false in its row', '上面已经有这一行，现在是 true；要改成没有，点那一行的 false')
        : bi('already listed above, now false; to change it to has, press true in its row', '上面已经有这一行，现在是 false；要改成有，点那一行的 true')
  }
  if (hasChild(w)) {
    return bi(`“∪ ${n}” is already listed above and shows true: a “${n}” box is already drawn inside`,
              `上面已经有「∪ ${n}」这一行，写着 true：框里面已经画了一个「${n}」的框`)
  }
  if (now === 'true') {
    return bi(`“∪ ${n}” is already listed above, now true; to change it to lacks, press false in that row`,
              `上面已经有「∪ ${n}」这一行，现在是 true；要改成没有，点那一行的 false`)
  }
  const draw = bi(`if this box has it, draw a “${n}” box inside (the row then shows true; if not, see the tip on ∪)`,
                  `这个框要是有它，就在框里面画一个「${n}」的框（画完那一行写 true，没变就看 ∪ 的说明）`)
  return now === 'false'
    ? biJoin([bi(`“∪ ${n}” is already listed above, now false; `, `上面已经有「∪ ${n}」这一行，现在是 false；`), draw])
    : biJoin([bi(`“∪ ${n}” is already listed above: `, `上面已经有「∪ ${n}」这一行：`), draw,
              bi('; if it lacks it, press false in that row', '；要是没有，点那一行的 false')])
}
const attrDup = computed(() => listedTip(attrDraft.value))

/** 加属性:name 不给时用输入框里的字;上面已经列着的不加,字留着 */
function addAttr(name: string = attrDraft.value) {
  if (!sel.value || !name.trim() || listedTip(name)) return
  ann.addAttr(sel.value.box.id, name)
  attrDraft.value = ''
}

// 走开时两个输入框里打了还没加的字按框留着,回到这个框再放回来(stores/boxDrafts.ts);正用 ⇄ 换特征、名字打了一半的,回来时
// 照样开着那一格。清掉选中时这块先被拆掉、看不到变化,所以自己记着现在是哪个框
let onBox: string | null = null
function moveTo(id: string | null) {
  if (onBox) drafts.park(onBox, { name: query.value, attr: attrDraft.value })
  onBox = id
  const d = drafts.take(id)
  query.value = d.name
  attrDraft.value = d.attr
  if (d.name && sel.value?.box.feature) ann.renaming = true
}
watch(() => sel.value?.box.id ?? null, moveTo, { immediate: true })
onBeforeUnmount(() => moveTo(null))
// 刚画的框(还没起名)把光标放进起名框
watch(() => [ann.nameFocus, picking.value], async () => {
  if (!picking.value) return
  await nextTick()
  nameInput.value?.focus()
}, { immediate: true })
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* ∪ ∩:等宽字体里 ∪ 和字母 u、U 分不出,换成界面字体的;粗细跟着按钮(亮着才粗);上下收回一点,不撑高这一行 */
.nest { font-family: system-ui, sans-serif; font-size: 15px; line-height: 1.2; margin-block: -2px; }
.ann-btn .nest { line-height: 0; }
.picker, .attrs, .parents { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
/* 名字加定义的那一块占满两列;feature 这个键和下面各键同宽,名字和下面各值对齐(两列网格的列距 8px,行里的间距 4px) */
.span2 { grid-column: 1 / -1; min-width: 0; }
.fnd-key { flex: 0 0 76px; margin-right: 4px; }
.cur { display: flex; flex-wrap: wrap; align-items: flex-start; gap: 6px; }
.pad { margin-left: 4px; }
.ann-pat { font-family: system-ui, sans-serif; font-size: 12px; margin-left: 4px; padding: 0 3px; background: var(--chip-bg); border-radius: 3px; }
.attr-input { width: 140px; }
/* 存下的 note 再显示一遍:照原样折行 */
.note-marks { white-space: pre-wrap; min-width: 0; }
</style>
