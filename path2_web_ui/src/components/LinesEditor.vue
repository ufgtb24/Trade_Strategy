<template>
  <div ref="root" class="ln-list" :data-testid="`${tid}-lines`">
    <div v-for="(line, i) in lines" :key="ids[i] ?? `x${i}`" :class="['ln', { cur: i === cur }]" :data-testid="`${tid}-line`"
         :data-line="i">
      <span v-if="lines.length > 1" class="ann-sym ln-no" :title="tipText(pageLineNo(line.text, i) ? LINE_NO_TIP : null)">{{ pageLineNo(line.text, i) }}</span>
      <div class="ln-body">
        <div v-if="line.nodes.length || line.stretch" class="ann-row ln-head" :data-testid="`${tid}-head`"
             :title="tipText(headHint(line))">
          <template v-for="(b, j) in line.nodes" :key="j">
            <span class="ann-sym ln-block" :data-testid="`${tid}-head-block`" :data-node="b.node"
                  :data-from="b.seen_from ?? ''" :data-show="String(b.show !== false)" :title="tipText(blockHint(b, headOf(i, j)))">
              <span>{{ b.node }}</span>
              <template v-if="b.show !== false">
              <span v-if="byApp(b, headOf(i, j))" class="ln-src" :data-testid="`${tid}-head-src`" :data-node="b.node"
                    :title="tipText(srcTitle(b))">app</span>
              <span v-if="headOf(i, j)?.start" :class="['ln-dates', { 'is-denied': headOf(i, j)!.deny }]">
                <template v-for="which in endsOf(i, j)" :key="which">
                  <span v-if="which === 'end'" class="ln-arrow">→</span>
                  <span class="ln-date" :class="`is-${headOf(i, j)![which]!.state}`" :tabindex="headOf(i, j)!.dialable ? 0 : -1"
                        :data-testid="`${tid}-head-date`" :data-node="b.node" :data-end="headOf(i, j)!.point ? 'day' : which"
                        :data-state="headOf(i, j)![which]!.state" :data-day="headOf(i, j)![which]!.day ?? ''"
                        :title="tipText(dateTitle(b, headOf(i, j)!, which))"
                        @focus="ops.focus(i)" @keydown="onDateKey(i, j, which, $event)" @wheel="onDateWheel(i, j, which, $event)"
                  >{{ dayText(headOf(i, j)![which]!.day) }}<span v-if="headOf(i, j)![which]!.state === 'agree'"
                                                                class="ln-agree">agree</span></span>
                </template>
              </span>
              <span v-else-if="blockDates(b.seen)" class="ln-dates">{{ blockDates(b.seen) }}</span>
              <span v-else class="ann-nil">none</span>
              <span v-if="b.seen_from === 'old'" class="ln-old" :data-testid="`${tid}-head-old`" :data-node="b.node"
                    :title="tipText(oldTitle(b))">old</span>
              <span v-else-if="headOf(i, j)?.recut && byApp(b, headOf(i, j))" class="ln-old" :data-testid="`${tid}-head-old`" :data-node="b.node"
                    :title="tipText(recutTitle(b))">old</span>
              </template>
              <button v-if="headOps?.show" type="button" class="ln-ctl" :data-testid="`${tid}-head-show`" :data-node="b.node"
                      :data-on="String(b.show !== false)" :title="tipText(b.show === false ? SHOW_OFF_HINT : SHOW_ON_HINT)"
                      @mousedown.prevent @click="headOps.show(i, j)">dates</button>
              <button v-if="(headOf(i, j)?.groups ?? 0) > 1" type="button" class="ln-ctl" :data-testid="`${tid}-head-groups`"
                      :data-node="b.node" :data-group="headOf(i, j)!.group" :title="tipText(groupsTitle(b.node, headOf(i, j)!))"
                      :disabled="!headOps" @mousedown.prevent @click="headOps?.cycle(i, j)">×{{ headOf(i, j)!.groups }}</button>
              <button v-if="typeof headOf(i, j)?.deny === 'boolean' && headOps" type="button"
                      :class="['ln-ctl', { on: headOf(i, j)!.deny }]" :data-testid="`${tid}-head-deny`" :data-node="b.node"
                      :data-on="String(headOf(i, j)!.deny)" :title="tipText(headOf(i, j)!.editable ? DENY_HINT : HEAD_OFF_HINT)" :disabled="!headOf(i, j)!.editable"
                      @mousedown.prevent @click="headOps.deny(i, j)">deny</button>
              <template v-if="headOps && addShown(headOf(i, j))">
                <button type="button" :class="['ln-ctl', { on: headOf(i, j)!.add!.on, waiting: headOf(i, j)!.add!.waiting }]"
                        :data-testid="`${tid}-head-add`" :data-node="b.node" :data-on="String(headOf(i, j)!.add!.on)"
                        :data-waiting="String(headOf(i, j)!.add!.waiting)" :title="tipText(headOf(i, j)!.editable ? addTitle(b.node, headOf(i, j)!.add!) : HEAD_OFF_HINT)"
                        :disabled="!headOf(i, j)!.editable" @mousedown.prevent @click="headOps.add(i, j)">add</button>
                <button v-if="headOf(i, j)!.add!.start && b.show !== false" type="button" class="ln-ctl ln-add-dates"
                        :data-testid="`${tid}-head-add-dates`" :data-node="b.node" :data-start="headOf(i, j)!.add!.start"
                        :data-end="headOf(i, j)!.add!.end" :title="tipText(headOf(i, j)!.editable ? ADD_DATES_HINT : HEAD_OFF_HINT)" :disabled="!headOf(i, j)!.editable"
                        @mousedown.prevent @click="headOps.addDates(i, j)">{{ spanText(headOf(i, j)!.add!.start!,
                                                                                         headOf(i, j)!.add!.end!) }}</button>
              </template>
            </span>
            <span v-if="headOf(i, j)?.tag" class="ann-sym ln-tag" :data-testid="`${tid}-head-tag`" :data-node="b.node"
                  :title="tipText(headOf(i, j)!.tag)">≠app</span>
          </template>
          <!-- 现象时段(每行至多一段):起止点了重拖,to_day 切换终点到当天 -->
          <span v-if="line.stretch" class="ann-sym ln-block" :data-testid="`${tid}-head-stretch`"
                :data-start="line.stretch.start" :data-end="line.stretch.toDay ? '' : line.stretch.end ?? line.stretch.start"
                :data-to-day="String(!!line.stretch.toDay)" :title="tipText(stretchTitle(line))">
            <span>stretch</span>
            <button type="button" :class="['ln-ctl', { waiting: stretchRedrag === i }]" :data-testid="`${tid}-stretch-dates`"
                    :data-waiting="String(stretchRedrag === i)"
                    :title="tipText(stretchRedrag === i ? STRETCH_WAIT_HINT : STRETCH_DATES_HINT)" :disabled="!headOps?.stretchDates"
                    @mousedown.prevent @click="headOps?.stretchDates?.(i)">{{ stretchText(line.stretch) }}</button>
            <button type="button" :class="['ln-ctl', { on: !!line.stretch.toDay }]" :data-testid="`${tid}-stretch-to-day`"
                    :data-on="String(!!line.stretch.toDay)" :title="tipText(line.stretch.toDay ? TO_DAY_ON_HINT : TO_DAY_OFF_HINT)"
                    :disabled="!headOps?.stretchToDay" @mousedown.prevent @click="headOps?.stretchToDay?.(i)">to_day</button>
          </span>
        </div>
        <!-- 原话:原生文本区叠在字底下的灰底高亮层上;两层的盒子与排版一模一样,原子的灰底才对得上字 -->
        <div class="ln-ed">
          <div :ref="(el) => setHl(i, el)" class="ann-area ln-text ln-hl" aria-hidden="true" :data-testid="`${tid}-atoms`"
          ><template v-for="(g, k) in segmentsOf(line, i)" :key="k"><span v-if="g.kind !== 'text'"
                :class="g.kind === 'atom' ? ['ln-atom', { 'is-former': g.parts.some(d => d.feat?.former) }] : 'ln-exit'"
                :data-testid="`${tid}-${g.kind}`"
                :data-atom="g.kind === 'atom' ? g.text : undefined" :data-exit="g.kind === 'exit' ? g.text : undefined"
                :data-prior="g.kind === 'exit' ? g.prior ?? '' : undefined"><template v-for="(d, m) in g.parts" :key="m"><span v-if="d.feat"
                :class="['ln-feat', d.feat.definition ? 'is-def' : 'is-nodef', { 'is-head': g.kind === 'atom' && m === 0 }]"
                :data-testid="`${tid}-feature`" :data-feature="d.feat.name" :data-defined="String(!!d.feat.definition)"
                :data-state="d.feat.state" :data-former="String(d.feat.former)"><span v-if="d.date" class="ln-date-mark"
                :data-testid="`${tid}-foreign-date`">{{ d.text }}</span><template v-else>{{ d.text }}</template></span
              ><span v-else-if="d.date" class="ln-date-mark"
                :data-testid="`${tid}-foreign-date`">{{ d.text }}</span><template v-else>{{ d.text }}</template></template></span
          ><template v-else><template v-for="(d, m) in g.parts" :key="m"><span v-if="d.feat"
                :class="['ln-feat', d.feat.definition ? 'is-def' : 'is-nodef']" :data-testid="`${tid}-feature`"
                :data-feature="d.feat.name" :data-defined="String(!!d.feat.definition)" :data-state="d.feat.state"
                data-former="false"><span v-if="d.date" class="ln-date-mark"
                :data-testid="`${tid}-foreign-date`">{{ d.text }}</span><template v-else>{{ d.text }}</template></span
              ><span v-else-if="d.date" class="ln-date-mark"
                :data-testid="`${tid}-foreign-date`">{{ d.text }}</span><template v-else>{{ d.text }}</template></template></template></template>{{ '\u200b' }}</div>
          <textarea :ref="(el) => setEl(i, el)" class="ann-area ln-text ln-in" :data-testid="`${tid}-note`" data-note-line rows="1"
                    spellcheck="false" :value="line.text" :placeholder="i === 0 && !anyText ? placeholder : ''"
                    @focus="onFocus(i)" @blur="onBlur(i)" @input="onInput(i, $event)" @keydown="onKey(i, $event)"
                    @beforeinput="onBeforeInput(i, $event)" @compositionstart="onCompStart(i)" @compositionend="onCompEnd(i)"
                    @keyup="onSelChange" @mousedown="onMouseDown" @mousemove="onHover(i, $event)" @scroll="syncHl(i)" />
          <!-- 提示列表:挂在这一行下面,浮在后面几行上(不挤动面板);按下不夺焦点,光标留在原话里 -->
          <div v-if="hint.line === i && hint.items.length" :class="['ln-hints', { up: hint.up, browse: hint.mode === 'trigger' }]"
               :data-testid="`${tid}-hints`" :data-mode="hint.mode" @mousedown.prevent>
            <div v-for="(it, k) in hint.items" :key="it.key"
                 :class="['ln-hint', { on: k === hint.active, seen: !!it.seen, shown: it === panelItem && k !== hint.active }]"
                 :data-testid="`${tid}-hint`" :data-kind="it.kind" :data-seen="it.seen ?? ''" :data-text="it.text"
                 :data-places="it.places" :data-count="it.count" :data-on="String(k === hint.active)"
                 :data-panel="String(it === panelItem)"
                 :title="tipText(hintTitle(it))" @click="pickHint(it)" @mousemove="onHintMove(it)">
              <span class="ann-sym ln-hint-kind">{{ it.seen ?? it.kind }}</span>
              <span :class="['ln-hint-text', 'ann-biz', featLine(it)]"
              ><template v-for="(part, m) in matchParts(it)" :key="m"><b v-if="part.bold">{{ part.text }}</b><template
                v-else>{{ part.text }}</template></template></span>
              <span class="ann-grow" />
              <SeenCounts v-if="it.seen" :item="it" :tid="`${tid}-hint`" />
              <button v-else-if="it.kind === 'feature' && it.places && places" type="button" class="ann-sym ln-hint-places ln-hint-peek"
                      :data-testid="`${tid}-hint-places`" :title="tipText(hintPlacesTip(it))"
                      @click.stop="places.open(it.text)">{{ it.count }}</button>
              <span v-else class="ann-sym ln-hint-places">{{ it.count }}</span>
            </div>
          </div>
        </div>
        <div v-if="foreignOf(line, i).length" class="ann-row ln-foreign" :data-testid="`${tid}-foreign`" :data-line="i"
             :title="tipText(foreignTitle(i))">
          <span class="ann-k">dates from</span>
          <span class="ann-biz" :data-testid="`${tid}-foreign-symbol`">{{ foreign?.[i]?.symbol }}</span>
          <span v-for="(d, m) in foreignOf(line, i)" :key="m" class="ann-biz">{{ d.text }}</span>
        </div>
      </div>
    </div>
    <div v-if="!single" class="ann-row ln-tools">
      <button type="button" class="ann-btn" :data-testid="`${tid}-add-line`" :disabled="hasEmptyLine"
              :title="tipText(hasEmptyLine ? ADD_LINE_OFF_HINT : ADD_LINE_HINT)"
              @mousedown.prevent @click="addLine">+line</button>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" :data-testid="`${tid}-mark`" :disabled="!markable" :title="tipText(markable ? MARK_HINT : MARK_OFF_HINT)"
              @mousedown.prevent @click="markCur">to feature</button>
      <button type="button" :class="['ann-btn', { on: toTextOn }]" :data-testid="`${tid}-unmark`" :disabled="!toTextEnabled"
              :data-on="String(toTextOn)" :data-target="curTarget?.kind ?? ''" :title="tipText(toTextTip)"
              @mousedown.prevent @click="toTextCur">to text</button>
      <button type="button" :class="['ann-btn', { on: defOn }]" :data-testid="`${tid}-def-btn`" :disabled="!defEnabled"
              :data-on="String(defOn)" :data-word="defWord ?? curMention ?? ''" :title="tipText(defTip)"
              @mousedown.prevent @click="toggleDef">def</button>
      <button v-if="places" type="button" class="ann-btn" :data-testid="`${tid}-places`" :disabled="!placesN"
              :data-word="curMention ?? ''" :title="tipText(curMention === null ? PLACES_OFF_HINT : placesN ? PLACES_HINT : PLACES_NONE_HINT)"
              @mousedown.prevent @click="openPlacesCur">places{{ curMention === null ? '' : ` ${placesN}` }}</button>
      <button v-if="locate" type="button" class="ann-btn" :data-testid="`${tid}-locate`" :disabled="!locatable"
              :data-word="curMention ?? ''" :title="tipText(curMention === null ? LOCATE_OFF_HINT : locatable ? LOCATE_HINT : LOCATE_NONE_HINT)"
              @mousedown.prevent @click="locateCur">locate</button>
    </div>
    <!-- 亲手标的字是某个特征以前的名字:先二选一再标(use 字换成现名,new 照字标、存时另起一个同名的新特征) -->
    <div v-if="choice" class="ann-row ln-former" :data-testid="`${tid}-former`" :data-word="choice.word" :data-now="choice.now"
         :title="tipText(FORMER_ROW_HINT)" @mousedown.prevent>
      <span class="ann-k">former_name</span>
      <span class="ann-biz">{{ choice.word }}</span><span class="ann-sym">→</span><span class="ann-biz">{{ choice.now }}</span>
      <span class="ln-former-acts"><button type="button" class="ann-btn" :data-testid="`${tid}-former-use`"
              :title="tipText(formerUseTip(choice))" @click="useCurrent">use</button><button type="button" class="ann-btn"
              :data-testid="`${tid}-former-new`" :title="tipText(formerNewTip(choice))" @click="useNew">new</button></span>
    </div>
    <!-- 选中一段能标成特征的字时:工具行下面列出看得见已有的(只是信息,不盖住 to feature) -->
    <FeatureSeen v-if="!single" :items="markSeen" :reuse="markReuse" :tid="`${tid}-mark-seen`" :pickable="false" @mousedown.prevent />
    <!-- def:光标挨着的那处引用指的特征的定义,在面板里看、写、改,可写时还能改名(浮在最上面,按下不夺焦点;列表的面板排在
         它后面,压在它上面) -->
    <DefinitionPanel v-if="defWord !== null && defAnchor" ref="defPanel" :name="defName" :feature="defTarget?.feature ?? null"
                     :features="hints?.pool.featureList ?? []" :anchor="defAnchor" :tid="`${tid}-mention-def`"
                     :writable="!!define && !!defTarget" :renamable="!!define && !!defTarget" @write="onDefWrite"
                     @close="closeDef" @renamed="onDefRenamed" />
    <!-- 触发字列出的特征:选中那一条的定义显示在列表旁的定义面板里(浮在最上面,按下不夺焦点) -->
    <DefinitionPanel v-if="panelItem && panelAnchor" :name="panelItem.text" :feature="panelFeature"
                     :features="hints?.pool.featureList ?? []" :anchor="panelAnchor" :tid="`${tid}-def`" />
  </div>
</template>

<script setup lang="ts">
/**
 * 一行一行写的原话编辑器(原子反馈 spec 第 1 节「面板的一行」):每行上面是行首(挂的 node,一块一块的表单式
 * 小块:等宽、黑字、白底细框,写 node 名和这一处 app 切的起止,见 annotate/lineHeads.ts 的 blockDates;这一处
 * 没有它的事件写灰字 none;悬停写全每一段),下面是这一行的原话(正常字体,一个多行文本区、不含换行,随内容
 * 长高)。现在装它的是反馈面板;它不认反馈面板(spec 第 1 节「一个组件三处用」),状态由装它的一方管,
 * 这里只是样子、按键和撤销栈。
 *
 * 状态不在这里:lines、cur(当前行)由装它的一方给,改动经 ops 回调(规则见 annotate/draftLines.ts)。
 * 按键(都在这一行自己的文本区上接,先于面板的守卫;输入法组字中一概不接,组字时 Enter 上屏、Esc 取消组字):
 * - Shift+Enter:在光标处另起一行(选中了字时先删掉选中的),光标落到新一行开头;工具行最左的 `+line`(`<tid>-add-line`)
 *   在当前行下面加一行空的(不管光标在哪、不拆当前行的字),光标落进去;已经有一行空着(没字、行首也没挂东西)时
 *   `+line` 点不了,悬停写原因(规格 `.scratch/def-nearby-gray-disabled/spec.md` D16;Shift+Enter 不受它管);
 *   single 时没有。另起一行只有这两种,点 node、点 `+stretch` 都只作用在当前行;
 * - Backspace 在行首(没选中字):这一行没有行首就接到上一行末尾;有行首的不并(先在 nodes 里点掉);
 * - Delete 在行末(没选中字):下一行没有行首就把它接上来;
 * - ↑ 在一行开头、↓ 在一行末尾:换到上一行末尾、下一行开头。
 * 粘贴带换行的字按换行拆成几行(光标落在粘贴的字之后;粘进来的都是普通字,原子不随剪贴板走)。
 * Enter、Esc 归装它的一方(反馈面板在 window 捕获阶段截下)。
 * 行号只是显示、不存,只有一行时不显示,这一行自己开头打了同一个序号时也不显示(annotate/draftLines.ts 的 pageLineNo)。focusLine(i, caret) 把光标放进第 i 行(caret 不给为行末)。
 * single(副图上起的切法记录那句话):只有一行、只写字——Shift+Enter 不另起行,粘贴、拖进来的换行换成空格,
 * 没有 `to feature`、`to text`,Alt+M 不标原子。
 *
 * 原子(spec 第 1 节「原话编辑器的做法」「标原子」;纯函数在 annotate/atomText.ts):每行的原话是原生文本区,
 * 原子画在字底下的灰底高亮层上(两层字体、字号、行高、内边距、边框宽、折行规则一样;原子不加粗、不换字体、
 * 不加边距,相邻两个原子靠左边一道深色竖条分开;文本区在框里滚动时高亮层跟着滚,出了滚动条时高亮层右边让出
 * 同样宽,折行才一样)。
 * - 标原子:在一行里选中自己打的一段字,点 `to feature`(或 Alt+M);首尾空白不算,碰到已有原子的不标。不问要不要
 *   入库,标了就是原子,也就是对叫这个名字的特征的主动引用(还没有这个特征时,保存时补建一条只有名字的,见
 *   stores/annotation.ts;在 `def` 打开的面板里给它写了定义的,写下时就建,见下「看、写、改定义」);
 * - 标的是旧名(规格 `.scratch/feature-unification/spec.md` 第 6 节「用户此刻亲手标一个旧名时」;认法同认引用的规则:没有
 *   特征现在叫它、名字历史里它恰好指向一个还在的特征,annotate/hints.ts 的 formerFeature):点 `to feature` 先不标,工具行
 *   下面出一行 `former_name <字> → <现名>` 二选一:`use` 把这几个字换成现名再标成它(一步撤销),`new` 照字标上、存的时候
 *   另起一个叫这个名字的新特征(ops.fresh,装它的一方记在草稿上;stores/lineDraft.ts 的 freshName)。选区一变这一行就收起、
 *   什么都不标。标的字是别的特征以前叫过、却认不到恰好一个还在的特征的名字(只被已删的特征叫过,或名字历史里说不准)时
 *   不问,照标,存的时候同样另起新特征;
 * - 逐处退出(`.scratch/feature-unification/spec.md` 第 4 节「`to text` 管这一处」;区间的规矩见 annotate/atomText.ts):
 *   光标挨着或落在一处引用上(或选区整个在它里面)时 `to text` 点得了——一个原子(主动引用),或一处自动匹配上的字
 *   (和某个特征现在的名字一字不差、画着线的;要装它的一方给了 hints 才认得出)。点了这一处变成退出:字和光标都不动,
 *   原子的灰底、特征名的线没了,换成退出的样子(字中间一道黑横线),记一步撤销(Ctrl+Z 恢复);从此这一处不算,
 *   也不会被自动匹配认回去,别处同样的字照认。光标挨着一处退出时 `to text` 是按下的样子,再点恢复成退出前的状态
 *   (原来是原子的变回原子,原来是自动匹配的去掉标记、照认),同样记一步撤销。挨着几处时取法同 atomText.ts 的
 *   spanAt(先取光标在它后面的,再取在它前面的)。退出的字是普通的字:光标不吸边、字照样能改;改了它旁边的字仍然
 *   退着,改到它里面的字只去掉这一处退出的标记。这一行和别处共享时,存的时候照共享的规矩问 all / only this
 *   (退出算内容变了,装它的一方管);
 * - 对照窗(装它的一方给了 places 时;规格 `.scratch/feature-unification/spec.md` 第 8 节「对照窗、`places`、`locate`」):
 *   `to text` 右边 `places n`,光标挨着或落在一处引用上时(主动引用,或自动匹配上的特征名;取法同 spanAt,退出的不算)
 *   可点,n 是这处引用指的特征被引用的处数(places.count,和对照窗翻的是同一批);点了经 places.open 按这几个字打开
 *   那个特征的对照窗(stores/atomPeek.ts),焦点、光标、草稿都不动。没挨着引用时写 `places`、是灰的;这个特征还没在
 *   哪一处存下的原话里被引用过(n 为 0)时也是灰的;
 * - 看、写、改定义(`def`,`to text` 右边;规格 `.scratch/def-nearby-gray-disabled/spec.md` 第三节,D9～D13;single 时没有):
 *   光标挨着或落在一处引用上(取法同 `places`)时可点,点了打开定义面板(./DefinitionPanel.vue,和「[」列表用的同一块),
 *   显示这处引用指的特征,写到哪个特征照 annotate/featureRecords.ts 的 definitionTarget(写着旧名的显示现在那个;这份草稿里
 *   选了另起新特征的名字、还没有特征记录的说法算新的;认不准的——以前叫过它的还在的特征不止一个,或字首尾带空白——
 *   不开,悬停写原因)。面板默认贴在编辑器旁、上沿对齐那处引用
 *   所在的那一行,能拖开;开着时光标挨到另一处(认得准的)引用就换成它,光标离开引用、焦点进了面板里那一格都留着上一个。
 *   装它的一方给了 define 时面板可写(离开那一格经 define 存,和这份草稿存不存无关),页头还有 `rename`(改名,规格
 *   `.scratch/feature-edit-complete/spec.md` 第二节;改完面板跟上新名字),没给时只读。再点 `def`、面板上的 ×、
 *   Esc 关:装它的一方给了 holdEsc 时开着就叠一层 def,由它的 Esc 逐层退来关;没给时光标在原话里按 Esc 由编辑器自己关。
 *   换一份草稿(historyKey 变了)、编辑器卸载时关;没挨着引用、面板也没开时是灰的,悬停写原因;
 * - 原子里的字改不了,只能整个删:光标、选区落进原子就吸到边上(按方向键的那一头按方向吸,鼠标拖的时候不吸、
 *   松手再吸、往外包住整个原子);光标紧贴原子时 Backspace / Delete 整个删掉它,←/→ 一下跨过它;别的碰到原子的改动
 *   (拖放、Ctrl+Backspace……)也整个删掉这个原子。认改了哪一段时参照改动前的选区(beforeinput 时记下)和删的方向,
 *   紧挨着的两段同样的字也认得准删的是哪一段。Backspace / Delete 整删走浏览器的编辑命令(document.execCommand),
 *   浏览器自己的撤销记录还在,右键菜单的「撤销」不变灰;别处程序改值会清掉它(这时右键菜单的撤销可能是灰的,
 *   Ctrl+Z 照用)。浏览器自己撤销了、又没发能截下的 beforeinput 时,input 里退回原值、换成自己的快照栈。输入法组字中不改文本区的值(会打断组字),碰坏的原子当场去掉标记,剩下的字等组字结束再删;
 * - 撤销用自己的快照栈(annotate/editHistory.ts):截下 Ctrl+Z、Ctrl+Y / Ctrl+Shift+Z 与右键菜单的撤销、重做;
 *   撤销只换回原话(字与原子、退出),行首照现在的;连着打字并成一步,输入法一次上屏自成一步(组字中的改动不记)。
 *   historyKey 变了(面板关旧开新)就清空重来;
 * - 改名(装它的一方在编辑器之外把主动引用里的字换成新名字,或撤销改名时换回):各行的光标、选区照主动引用长短的变化挪好,
 *   留在原来那个字的同一个位置上(keepCarets);撤销栈清空重来,Ctrl+Z 不会把旧名字带回来;
 * - 悬停在原子上:写这是原子、怎么删,和该往原子里放什么(D6);悬停在退出上:写这几个字不算引用、怎么恢复。
 * 原子的身份就是它的字;存成字串与原子交替的 body 由装它的一方经 annotate/draftLines.ts 的 toStoredLines 做。
 *
 * 提示列表(装它的一方给了 hints 时;候选与排法见 annotate/hints.ts):一列,每条前面写种类(`feature`、`line`;看得见
 * 已有的写 `same_name`、`contained`)。
 * - 何时弹:光标在一行里、这一行挂着 node、话还空着(列这些 node 下用过的特征);或刚在这一行里敲了字(先看得见已有的,
 *   再整行、特征,拿正在打的那一段就地筛、筛中的加粗;整行拿这一行的全部字筛)。组字中不弹(上屏后再算),选中了字、
 *   光标挪走、焦点离开、筛不中时收起;
 * - 选中了一段能标成特征的字时:工具行下面列出看得见已有的(FeatureSeen.vue,只是信息;不用浮着的列表,免得盖住
 *   `to feature`),标不标由用户;选中的字是别的特征以前叫过的名字、还有主动引用写着它时,另列一行 `reuse`(名字被再用:
 *   用它另起新特征,那几处就算到新的上面,annotate/hints.ts 的 reuseOf);
 * - 触发字:在一行里打 `[` 或 `【`(行里有没有字都行),一列列出全部特征,每条一行(种类、名字、处数;名字底下的线只
 *   回答有没有定义:有定义的实线,没定义的不画线——别的提示、原话里照旧是没定义的虚线);不限条数,比框高时在框里滚,
 *   移到的那条滚进框里;接着打的字拿来筛;挑了连触发字一起换成那个特征的主动引用。筛不中、也没有看得见已有的时收起。
 *   选中的那一条的定义显示在列表旁的定义面板里(./DefinitionPanel.vue,规格 `.scratch/def-nearby-gray-disabled/spec.md`
 *   第二节):「选中」是最后一次 ↑↓ 移到的那条,或之后鼠标真移到的那一行(坐标没变的 mousemove 不算,免得 ↑↓ 滚动
 *   列表时停着不动的鼠标把面板抢走);鼠标那一路不改 ↑↓ 移到的那条,Enter 挑的照旧是它;面板显示的不是 ↑↓ 移到的那条时,
 *   它那一行描一圈黑虚线(同悬停)。面板默认在那一行右侧(放不下到左侧;列表或外面滚动、窗口缩放后重新贴上),鼠标从
 *   那一行移进面板不关、不换;按住页头能拖开,拖开后留在那里只换内容;只读,不抢焦点,接着打字照旧筛;
 *   看得见已有的那几条不出面板;列表收起(挑了、Esc、筛到零条、焦点离开)面板跟着关;
 * - 看得见已有的(`same_name` 和敲的字同名、`contained` 名字被敲的字包含):右边写 `box×n · attr×m`(框里)与 `words×n`
 *   (原话里),在列表最上面,和下面能挑的隔一道线。只是信息:点了不做事,↑↓ 不移到,Enter 不挑(只列着它们时 Enter
 *   照常归装它的一方,存就是存);
 * - 原话里的特征名:这一行引用了特征的各处(annotate/hints.ts 的 featureMarks,即 annotate/mentions.ts 认引用的规则,
 *   和会话认「被引用的特征」同一条:字是某个特征现在的名字的主动引用整个算,主动引用之外的字每处取能对上的最长名字,
 *   主动引用里面套着的短名字不另算)在字底下画一道黑线,有定义的实线、没定义的虚线(主动引用的那几个字另换成白底,
 *   免得线和它的下边框叠在一起);写着旧名、照名字历史认到现在那个特征的主动引用,原子的框换成虚线框(规格
 *   `.scratch/feature-unification/spec.md` 第 6 节「写着旧名的残留主动引用照改名记录认」);悬停写这个特征的名字与定义全文
 *   (没有就写还没有定义),写着旧名的另写旧名、现名和换成现名的地方;没接上特征的主动引用不画线(只有灰底);
 * - 挑:↑↓ 在能挑的那几条里移(第一条能挑的默认移到)、Enter 或点一下挑。特征插成对它的主动引用,替换正在打的那一段;
 *   整行经 ops.pickLine 交给装它的一方,把这一行整个换掉(ops 没给 pickLine 时不列整行)。都记一步撤销;挑完收起;
 * - 悬停只写信息(特征:释义、写在哪一边就写那一边用过几处(样本一边拆成框、属性、样本原话),附这一边最近用过的那一处
 *   的股票与日期;整行:用过几处、最近那一处,另写挑来是共享还是复制;看得见已有的:为什么列出它、它不插入),点能挑的
 *   那几条就是挑它,不跳去别处;
 * - 特征那几条右边的数:排序用的这一边的处数(annotate/hints.ts 的 count;写 pattern 定义时是全部原话里的处数)。装它的
 *   一方给了 places、原话里引用过它(不分哪一边)时可点,点了按特征名打开这个特征的对照窗(翻全部各处,悬停写明有几处),
 *   不挑这一条(点这一条别的地方照旧是挑),列表照旧开着、之后照常能挑;
 * - Esc:装它的一方给了 holdEsc 时列表弹着就叠一层 hints,由它的 Esc 逐层退来收起;没给时自己接 Esc。Esc 收起后,
 *   正在打的那一段打完(打了标点、空白,或换了行)之前不再弹;
 * - 列表浮在这一行下面(不挤动面板;下面放不下、上面放得下时开在上面),按下不夺焦点,光标一直留在原话里。
 * 别的股票的日期(装它的一方给了 foreign 时):这一行是从别的股票整行挑来的,话里和挑来那一处原话写法一样的日期在
 * 高亮层里画一道波浪下划线,行下写 `dates from` 那只股票和这几个日期(悬停写改法);用户改过的日期不再标。
 *
 * 行首的日期能拨(装它的一方给了 heads 与 headOps 时;规则见 annotate/headCuts.ts,状态在装它的 store):
 * - 每一头的日期是一个能取得焦点的小块(点事件 node 只有一个日子,起止一起挪);先点它取得焦点,再滚轮或 ↑↓
 *   挪一格一根 K 线(往上、↑ 是往后),按住 Shift 一格 SHIFT_STEP 根;没取得焦点时滚轮不动它;←/→ 不走动;
 *   空格认可这一头(写 agree),Backspace 回到没动。拨过的那一头加粗;开口又没动的那一头写 `…`;
 * - 这一处这个 node 有几组事件时块上多一个 `×n`,点它换绑下一组;
 * - 拨过(含认可)的那一头和 app 现在的切法不同时,块后面挂 `≠app`,悬停写差几根;
 * - 拨不动(这只股票的 app 还没跑完、买点 node、否认着)时日期照样显示,不取焦点;买点 node 的悬停指向正样本;
 * - `deny`(有事件的块,买点 node 没有):否认这一块,日期划掉,再点就点掉;悬停写明「不该单独算一次」怎么说;
 * - `add`(heads 里这一块的 add 不为 null 时:装它的一方能补认的 none 块,或这一块已对着一份补认;买点 node 没有):补认,
 *   点了等你在主图上拖一段(按钮虚线框),拖了日期写在它后面(点日期重新拖),再点就点掉;
 * - 两头都没拨过(也没认可)的日期是 app 切的、不是用户写的:前面写 `app`(byApp),悬停写是哪一版切的。日期随这一行存下,
 *   不按当前版重取:app 换了版、已经切不出存下的段时(HeadView 的 recut)后面再写 `old`;
 * - 见到的段是写反馈那一版存下的(seen_from old)时块上也写 `old`(悬停不同);候选来的只在悬停里写;
 * - `dates`(装它的一方给了 headOps.show 时):只显示 / 收起这一块的日期(块上的 show),别的都不变;收起时日期、`none`、
 *   `app`、`old`、补认的日期都不画,悬停写明只是没显示、切法还在。
 * 现象时段(这一行的 stretch;只有反馈的行有,存储不许正样本带):行首最后一块写 `stretch` 和起止(单日只写一个日子;
 * 终点到当天写成 `MM-DD→`,后面的 `to_day` 按下)。点起止重新在主图上拖一段(stretchRedrag 是正在重拖的那一行,
 * 起止虚线框),点 `to_day` 切换终点到当天。一行既挂 node 又挂现象时段时,行首的悬停写引用按哪段读(D7)。
 * 焦点一直留在同一个日期元素上(拨的时候只换里面的字),所以连着滚不会落空。
 * data-testid(前缀 tid):每行 `<tid>-line`(data-line 是行号,从 0 起)、行首 `<tid>-head`、一块 `<tid>-head-block`
 * (data-node)、一头的日期 `<tid>-head-date`(data-node、data-end 为 start / end,点事件为 day;data-state 为
 * app / agree / moved;data-day 是这一头写的日子,开口又没动为空)、`<tid>-head-groups`(×n,data-group 是绑的第几组)、
 * `<tid>-head-tag`(≠app)、`<tid>-head-deny`(data-on)、`<tid>-head-add`(data-on、data-waiting)、
 * `<tid>-head-add-dates`(data-start、data-end)、`<tid>-head-src`(app)、`<tid>-head-old`、`<tid>-head-show`(dates,data-on 是日期显示着);
 * 块上 data-from 是见到的段从哪来(空白为空)、data-show 是日期显示着;现象时段 `<tid>-head-stretch`
 * (data-start;data-end,到当天时为空;data-to-day)、它的起止 `<tid>-stretch-dates`(data-waiting)、`<tid>-stretch-to-day`
 * (data-on);
 * 原话的文本区 `<tid>-note`(写字的地方;带 data-note-line,焦点还回原话时认它,./noteFocus.ts)、它底下的高亮层 `<tid>-atoms`,层里每个原子 `<tid>-atom`(data-atom 是
 * 原子的字)、每处退出 `<tid>-exit`(data-exit 是退出的字,data-prior 是 atom(原来是原子)或空)、标出的别的股票的日期
 * `<tid>-foreign-date`、标原子的按钮 `<tid>-mark`、逐处退出的按钮 `<tid>-unmark`(data-target 是光标挨着的那一处:
 * atom / auto_matched / exit,没有为空;data-on 为 true 时光标挨着退出、点了是恢复)、
 * 打开对照窗的 `<tid>-places`(data-word 是光标挨着的那处引用的字,没有为空)、定位到侧栏那一组的 `<tid>-locate`(同样带
 * data-word)、`def` 按钮 `<tid>-def-btn`(data-on 是面板开着;data-word 是面板显示的那处引用的字,没开时是光标挨着的那处的,
 * 都没有为空)与它打开的定义面板 `<tid>-mention-def`(里面的见 ./DefinitionPanel.vue);提示列表 `<tid>-hints`(data-mode 为
 * node / typed / trigger),每条 `<tid>-hint`(data-kind 为 feature / line、data-seen 为 same_name / contained 或空、data-text、
 * data-places 全部原话里的处数、data-count 显示的数、
 * data-on 是不是移到的那一条、data-panel 是不是定义面板显示的那一条);定义面板 `<tid>-def`(里面的见 ./DefinitionPanel.vue);特征那几条右边能点的处数 `<tid>-hint-places`;看得见已有的那几条右边的
 * `<tid>-hint-boxes`(box×n · attr×m)与 `<tid>-hint-words`(words×n);选中能标的字时工具行下面的 `<tid>-mark-seen`
 * (每条 `<tid>-mark-seen-row`,FeatureSeen.vue);原话里的特征名 `<tid>-feature`(data-feature 是名字、data-defined
 * 是有没有定义、data-state 是主动引用 marked 还是自动匹配 auto_matched、data-former 是不是写着旧名);标旧名时的二选一
 * `<tid>-former`(data-word 是选中的字、data-now 是现名)与它的 `<tid>-former-use`、`<tid>-former-new`;
 * 行下的 `<tid>-foreign`(data-line)与里面的股票 `<tid>-foreign-symbol`。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { pageLineNo, type DraftLine, type DraftStretch } from '../annotate/draftLines'
import {
  featureMarks, foreignDates, formerFeature, glossOf, hintQuery, matchParts, nodeHints, reuseOf, seenOf, triggerHints,
  triggerQuery, typedHints,
  type FeatureMark, type ForeignSource, type HintCtx, type HintItem, type HintSource,
  type LinePick,
} from '../annotate/hints'
import type { EscLayer } from '../annotate/escLayers'
import { definitionTarget } from '../annotate/featureRecords'
import { trimName } from '../annotate/mentions'
import {
  applyEdit, atomEndingAt, atomStartingAt, bodyOf, canMark, dropExits, exitAtom, exitAuto, findEdit, markAtom,
  moveExits, removeRanges, restoreExit, snapCaret, snapSelection, spanAt,
  type AtomSpan, type Edit, type EditHint, type ExitSpan,
} from '../annotate/atomText'
import {
  captureRows, clampCaret, createHistory, followExternal, pushSnap, rebaseTop, redo, restoreRows, undo,
  type Caret, type History, type Snapshot,
} from '../annotate/editHistory'
import { caretMap } from '../annotate/draftRename'
import { blockDates, blockTitle, stretchDates } from '../annotate/lineHeads'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import DefinitionPanel from './DefinitionPanel.vue'
import FeatureSeen from './FeatureSeen.vue'
import SeenCounts from './SeenCounts.vue'
import type { DefAnchor } from './definitionPanel'
import { SEEN_KIND_TIP } from './seenTips'
import { zoomOf } from './textScale'
import { isOpen, SHIFT_STEP, type AddView, type HeadEnd, type HeadView } from '../annotate/headCuts'
import { isAtomPart, isExitPart, partText, type AnnLineNode } from '../annotate/model'
import { isComposingKey, NOTE_MAX_H, noteHeight } from './feedbackPanel'

export interface LinesOps {
  /** 光标进了第 i 行 */
  focus: (i: number) => void
  /** 第 i 行的字与原子、退出改成 text、atoms、exits(text 可能带换行;atoms、exits 是 text 里的区间);返回之后的当前行 */
  setText: (i: number, text: string, atoms: readonly AtomSpan[], exits?: readonly ExitSpan[]) => number
  /** 第 i 行在第 at 个字处另起一行 */
  split: (i: number, at: number) => void
  /** 第 i 行接到上一行末尾;返回接缝处的光标位置,并不了返回 null */
  mergeUp: (i: number) => number | null
  /** 各行整个换成 lines、当前行换成 cur(撤销 / 重做;各行的行首已由编辑器照现在的带上) */
  restore: (lines: DraftLine[], cur: number) => void
  /** 第 i 行换成从提示里整行挑来的那一行(字、原子、挑来的那一条,行首由装它的一方照这一处现取);不给时提示里不列整行 */
  pickLine?: (i: number, pick: LinePick) => number
  /** 亲手标的这几个字存时要另起一个同名的新特征(标旧名时选了 new,或它是别的特征以前叫过、认不到恰好一个还在的特征的
   *  名字;stores/lineDraft.ts 记在草稿上,存时同一批建);不给时不记 */
  fresh?: (name: string) => void
}


/** 行首日期的改动(都按第 i 行第 j 块): */
export interface HeadOps {
  /** 拨一头 steps 根(正数往后) */
  dial: (i: number, j: number, which: HeadEnd, steps: number) => void
  /** 认可一头(空格) */
  agree: (i: number, j: number, which: HeadEnd) => void
  /** 一头回到没动(Backspace) */
  reset: (i: number, j: number, which: HeadEnd) => void
  /** ×n:换绑下一组 */
  cycle: (i: number, j: number) => void
  /** deny:否认这一块 / 点掉否认 */
  deny: (i: number, j: number) => void
  /** add:补认 / 点掉补认 */
  add: (i: number, j: number) => void
  /** 点补认的日期:重新等你在主图上拖一段 */
  addDates: (i: number, j: number) => void
  /** dates:显示 / 收起这一块的日期(只管显示);不给时块上没有 `dates` */
  show?: (i: number, j: number) => void
  /** 点第 i 行现象时段的起止:重新等你在主图上拖一段 */
  stretchDates?: (i: number) => void
  /** to_day:第 i 行现象时段的终点切换「到当天」 */
  stretchToDay?: (i: number) => void
}

const props = withDefaults(defineProps<{
  lines: readonly DraftLine[]
  cur: number
  ops: LinesOps
  /** 行首各块的样子(按行、按块);不给时日期只显示、不能拨 */
  heads?: readonly (readonly HeadView[])[]
  headOps?: HeadOps
  /** data-testid 的前缀 */
  tid?: string
  /** 一个字都没写时第一行的占位字 */
  placeholder?: string
  /** 一行文本区最高多高(像素),再多在框里滚动 */
  maxLineH?: number
  /** 变了就清空撤销栈重来(装它的一方换了一份草稿时给个新值,如反馈面板每打开一次) */
  historyKey?: number
  /** 提示列表的来源;不给时不弹提示 */
  hints?: HintSource | null
  /** 这份草稿里亲手标时选了另起新特征的名字(装它的一方记在草稿上的 fresh,经 ops.fresh 记进去):存之前它们还认不到
   *  新特征,也不当旧名画线;换一份草稿就跟着换 */
  fresh?: readonly string[]
  /** 提示列表叠上时登记一层 Esc(装它的一方的 Esc 逐层退;返回撤下它的函数);不给时编辑器自己接 Esc */
  holdEsc?: (layer: EscLayer, exit: () => void) => () => void
  /** 各行里别的股票的日期从哪来(按行;null 为没有) */
  foreign?: readonly (ForeignSource | null)[]
  /** 正在重拖哪一行的现象时段(那一行的起止虚线框);没有为 null */
  stretchRedrag?: number | null
  /** 只有一行、只写字(副图上起的切法记录的那句话):Shift+Enter 不另起行,粘贴、拖进来的换行换成空格,没有 `to feature`
   *  (Alt+M 也不标) */
  single?: boolean
  /** 存下的只有字、不带标记(题的附话):标成特征的字存的时候只用来建特征。退出没处存,所以 `to text` 只管刚标的:去掉标记,
   *  不划线;照名字认上的点不了 */
  textOnly?: boolean
  /** 对照窗(stores/atomPeek.ts;装它的一方给):count 是一处引用的字(主动引用的字或自动匹配上的特征名)或特征名指的
   *  特征被引用的处数,open 打开那个特征的对照窗;不给时工具行没有 `places`、提示列表里特征的处数不能点 */
  places?: { count: (word: string) => number; open: (word: string) => void }
  /** 定位到侧栏 feedback 页里一处引用指的特征的那一组(stores/atomLocate.ts;装它的一方给):can 说它有没有组,go 去
   *  那一组;收的是那处引用的字。不给时工具行没有 `locate` */
  locate?: { can: (word: string) => boolean; go: (word: string) => void }
  /** 写定义(装它的一方给,stores/annotation.ts 的 writeDefinition):`def` 打开的面板里写下、改下的定义经它存——name 是
   *  特征名,fid 是它的编号(还没有特征记录为 null),text 是写下的字。不给时那块面板只读 */
  define?: (name: string, fid: string | null, text: string) => void
}>(), { tid: 'lines', placeholder: '', maxLineH: NOTE_MAX_H, historyKey: 0, hints: null, foreign: () => [],
        stretchRedrag: null, single: false, textOnly: false })

const LINE_NO_TIP = bi('line number (added by the page, not saved)', '行号（页面加的，不存）')
/** 主动引用的悬停(该往里放什么) */
const ATOM_WHAT = bi("Mark as a 特征 what can be seen on the chart; write why it is bad in this place's own words",
  '标成特征的是图上看得见的东西；为什么不好，用这一处自己的话写')
const ATOM_HINT = biJoin([bi('主动引用: these words are marked by hand as the 特征 with this name, to pick again at other '
  + 'places. Its words cannot be edited, only deleted whole (Backspace / Delete next to it; Ctrl+Z brings it back).\n',
  '主动引用：这几个字亲手标成了叫这个名字的特征，可以在别处再挑来用。里面的字改不了，只能整个删（在它旁边按 '
  + 'Backspace / Delete；Ctrl+Z 恢复）。\n'),
  ATOM_WHAT])
const MARK_HINT = biJoin([bi('to feature (Alt+M): mark the words you selected in a line as the 特征 with this name (a 主动引用), '
  + 'to pick again at other places; if there is no such 特征 yet, saving makes one with only the name (writing its 定义 '
  + 'in the def panel makes it at once). Its words cannot be edited afterwards, only deleted whole.\n',
  'to feature（Alt+M）：把你在一行里选中的字标成叫这个名字的特征（主动引用），可以在别处再挑来用；还没有这个特征的，'
  + '保存时就建一个只有名字的（在 def 打开的面板里写了定义的，写下时就建）。标完里面的字就改不了，只能整个删。\n'),
  ATOM_WHAT])
const PLACES_HINT = bi('places n: open the 对照窗 of the 特征 that the 引用 the cursor is next to points at: the n places '
  + 'whose own words have a 引用 of it (主动引用 or 自动匹配; feedback, blind marks and samples of every pattern), one at a '
  + 'time beside the chart, read-only (on a blind mark, a 引用 can be taken out or brought back one place at a time); this '
  + 'panel stays as it is',
  'places n：打开光标挨着的那处引用指的特征的对照窗：原话里引用了它的 n 处（主动引用和自动匹配都算；所有 pattern 的 '
  + 'feedback、盲看标记和 sample），在图旁边一处一处翻着看，只读（盲看标记上的引用可以逐处退出、恢复）；这个面板原样不动')
/** `to feature` 点不了时的悬停(规格 `.scratch/def-nearby-gray-disabled/spec.md` D14:灰的悬停说原因) */
const MARK_OFF_HINT = bi('to feature (Alt+M): select some words you typed in one line first (not only spaces, '
  + 'not overlapping a 主动引用)',
  'to feature（Alt+M）：先在一行里选中你自己打的字（不能只有空白，不能碰到已经标过的主动引用）')
const ADD_LINE_HINT = bi('+line: add an empty line below the current one and put the cursor in it; the words of the current '
  + 'line stay whole (Shift+Enter splits it at the cursor instead)',
  '+line：在当前这一行下面加一行空的，光标落进去；当前行的字不拆（Shift+Enter 是在光标处拆开）')
const ADD_LINE_OFF_HINT = bi('+line: a line is still empty (no words, nothing on its 行首); write in that one first',
  '+line：还有一行空着（没写字，行首也没挂东西），先用那一行')
const LOCATE_HINT = bi('locate: show the group of the 特征 that the 引用 the cursor is next to points at on the feedback '
  + 'page of the 标注侧栏 (expanded and scrolled into view), where the whole group can be handled (all to text); this panel '
  + 'stays as it is',
  'locate：在标注侧栏的 feedback 页找到光标挨着的那处引用指的特征的那一组（展开、滚到看得见），整组的处理（all to text）'
  + '在那里；这个面板原样不动')
const LOCATE_OFF_HINT = bi('locate: with the cursor next to a 引用, find the group of its 特征 on the feedback page of the 标注侧栏',
  'locate：光标挨着一处引用时，在标注侧栏的 feedback 页找到它指的特征的那一组')
const LOCATE_NONE_HINT = bi('locate: this 特征 has no group on the 标注侧栏: it groups the feedback of the current pattern '
  + 'that you picked, and none of those saved has a 引用 of it yet',
  'locate：这个特征在标注侧栏没有组：标注侧栏只按当前 pattern 里你自己挑的 feedback 成组，存下的那些里还没有引用它的')
const PLACES_OFF_HINT = bi('places: with the cursor next to a 引用, look through the places with a 引用 of its 特征',
  'places：光标挨着一处引用时，翻看引用了它指的特征的各处')
const PLACES_NONE_HINT = bi('places 0: no saved place has a 引用 of this 特征 in its own words yet',
  'places 0：这个特征还没在哪一处存下的原话里被引用过')
const TO_TEXT_UNMARK_HINT = bi('to text: take off the mark you just put on these words; the words stay', 'to text：去掉刚给这几个字标的记号；字不动')
const TO_TEXT_UNMARK_OFF_HINT = bi('to text: with the cursor next to words you just marked with to feature, take the mark off. Here '
  + 'only the words are saved, so underlined words equal to a 特征名 always count',
  'to text：光标挨着刚用 to feature 标的字时，去掉那个记号。这里存下的只有字，所以画着线、和特征名一样的字总是算')
const TO_TEXT_OFF_HINT = bi('to text: with the cursor next to a 引用 (words marked by hand, or underlined words equal to a '
  + '特征名), make that one place plain words that do not count',
  'to text：光标挨着一处引用（亲手标的字，或画着线、和特征名一样的字）时，让这一处退成普通的字、不算')
const TO_TEXT_ATOM_HINT = bi('to text: this 主动引用 no longer counts here; its words stay as they are and are not picked up '
  + 'again by a 特征名; the same words elsewhere still count (Ctrl+Z, or to text again, brings it back)',
  'to text：这处主动引用在这一处不算了；字不动，也不会再被特征名认回去；别处同样的字照算（Ctrl+Z 或再点 to text 恢复）')
const TO_TEXT_AUTO_HINT = bi('to text: these underlined words (a 特征名) no longer count here; the words stay as they '
  + 'are; the same words elsewhere still count (Ctrl+Z, or to text again, brings it back)',
  'to text：这几个画着线的字（特征名）在这一处不算了；字不动；别处同样的字照算（Ctrl+Z 或再点 to text 恢复）')
const TO_TEXT_ON_HINT = bi('to text (on): these words were taken out here and do not count; click to bring them back as they '
  + 'were (a 主动引用 becomes a 主动引用 again, a 特征名 counts again)',
  'to text（按下）：这几个字在这一处退出了、不算；点一下恢复成退出之前的样子（主动引用变回主动引用，特征名照算）')
/** 退出的字的悬停 */
const EXIT_HINT = bi('taken out here: these words do not count as the 特征 here (the same words elsewhere still count). '
  + 'Put the cursor next to them and click to text to bring them back',
  '在这一处退出了：这几个字在这里不算那个特征（别处同样的字照算）。把光标放在它旁边点 to text 恢复')

const HEAD_HINT = bi("this line's 行首: the nodes this line is about, each with the dates the app cuts it at here, "
  + 'and its 现象时段 (the days the thing happened)',
  '这一行的行首：这一行说的 node，各带 app 在这里切的日期；还有它的现象时段（事情出在哪几天）')
/** D7:一行既挂 node 又挂现象时段时,引用按哪段读 */
const MENTIONS_READ_HINT = bi('引用 are read against the 现象时段; whole-span 引用 against the node (like how long it took)',
  '引用按现象时段读；说整段的引用按 node 读（如耗时多久）')
/** 行首的悬停:一行既挂 node 又挂现象时段时另写引用按哪段读(D7) */
function headHint(line: DraftLine): Bi {
  return line.nodes.length && line.stretch ? biJoin([HEAD_HINT, MENTIONS_READ_HINT], '\n') : HEAD_HINT
}
const STRETCH_WHAT = bi('stretch: the thing this line describes happened on these days; it says nothing about how any node is cut',
  'stretch：这一行讲的事出在这几天；不表态任何 node 怎么切')
const STRETCH_DATES_HINT = bi('the days of this 现象时段; click, then drag a new span on the 主图 (a click is one day)',
  '这个现象时段的日子；点一下，再在主图上重新拖一段（点一下算一天）')
const STRETCH_WAIT_HINT = bi('waiting for a drag on the 主图 (a click is one day) for this 现象时段; '
  + 'Esc stops waiting and keeps it as it was',
  '正等你在主图上拖一段（点一下算一天），给这个现象时段；Esc 停止等待，保持原样')
const TO_DAY_ON_HINT = bi('to_day: this 现象时段 runs up to each buy point here, its end follows the day. '
  + 'Click to end it on a fixed day',
  'to_day：这个现象时段一直延到这里的每个 buy point，终点跟着当天走。点一下改成在固定的某一天结束')
const TO_DAY_OFF_HINT = bi('to_day: the trouble goes on until the day of buying: let this 现象时段 run up to each buy point here '
  + 'instead of ending on a fixed day',
  'to_day：毛病一直延续到买的那天时用：让这个现象时段一直延到这里的每个 buy point，而不是在固定的某一天结束')
/** 现象时段一块的悬停:它是什么(连同起止),一行既挂 node 又挂现象时段时另写引用按哪段读(D7) */
function stretchTitle(line: DraftLine): Bi {
  const st = line.stretch!
  const to = st.end ?? st.start
  const days = st.toDay ? bi(` (${st.start} → each buy point)`, `（${st.start} → 每个 buy point）`)
    : bi(` (${st.start} → ${to})`, `（${st.start} → ${to}）`)
  const both = line.nodes.length > 0
  return biJoin([STRETCH_WHAT, days, both ? '\n' : null, both ? MENTIONS_READ_HINT : null])
}
/** 现象时段的起止:单日写一个日子;终点到当天写成 `MM-DD→` */
function stretchText(st: DraftStretch): string {
  return stretchDates(st.start, st.toDay ? null : st.end ?? st.start)
}
const SHOW_ON_HINT = bi("dates: hide this block's dates (only on screen: nothing this line says changes, a 切法 on it is kept)",
  'dates：收起这一块的日期（只是屏幕上不显示：这一行说的什么都不变，它上面的切法照样留着）')
const SHOW_OFF_HINT = bi("dates: show this block's dates again (they are only hidden on screen: nothing this line says changed)",
  'dates：重新显示这一块的日期（只是屏幕上没显示：这一行说的什么都没变）')
/** 拨一头日期是在说什么(feedback、positive sample、cut 面板共用) */
const DIAL_SAYS = bi('moved: the app cut this end wrong, it should be on your day; left alone: nothing said about it (no need to agree on purpose)',
  '拨了：说 app 把这一头切错了，该在你拨到的那天；不动：没表态（也不用特意 agree）')
const DIAL_KEYS = bi(`click a date, then wheel or ↑ / ↓ to move it one bar (Shift: ${SHIFT_STEP}); `,
  `点一下日期，再滚轮或 ↑ / ↓ 拨一根（Shift：一次 ${SHIFT_STEP} 根）；`)
const DIAL_HOW = biJoin([DIAL_KEYS, bi("Space: the app cuts this end right (agree); Backspace: take it back to the app's day",
  'Space：app 这一头切得对（agree）；Backspace：撤回，回到 app 的那天')])
/** 开口的那一头(见到的各段在这一头不同天)怎么拨:拨到哪天都算数,回到没动只有 Backspace,空格认可不了 */
const DIAL_HOW_OPEN = biJoin([DIAL_KEYS, bi('Backspace: take it back to …; Space (agree) does nothing here: the hits differ, '
  + 'so there is no one day to agree with',
  'Backspace：撤回，回到 …；Space（agree）在这里不起作用：几个 hit 不同天，没有哪一天可认')])

const BUY_HINT = bi('the buy point node can be put on a line but not moved: to say which days it should buy, '
  + 'put a positive sample on them',
  'buy point node 只能挂到一行上，不能拨：要说它该在哪几天买，就在那几天放 positive sample')
const DENY_HINT = bi('deny: this 事件 should not be here at all: the app took something else for it. Click again to take the deny back\n'
  + 'Not for these: it is there and only looks bad → no deny, say so in words; it is there and only starts or ends on the wrong '
  + 'day → move that date; it should not count on its own but belong to the one before → move the end of the block before it '
  + 'over this one instead (the same node, one time earlier)',
  'deny：这个事件根本不该出现在这里，是 app 把别的走势认成了它。再点一次撤回 deny\n'
  + '下面几种不要点它：有它、只是走势不好 → 写在话里就行；有它、只是开头或结尾不对 → 拨那个日期；'
  + '不该单独算、该并进前一次 → 把前一次那块（同一个 node，更早的那一次）的结束那一头拨过来盖住它')
/** 行首块上 deny、add、add 的日期点不了时的悬停(块拨不动:没有这一次的现算结果,或不在 compare、不是当前 pattern) */
const HEAD_OFF_HINT = bi('not now: changing a 行首 needs the app of the current pattern run on this symbol (in compare)',
  '现在点不了：改行首要有当前 pattern 的 app 在这只股票上现算的结果（在 compare 下）')
const ADD_DATES_HINT = bi('the dates of this add; click, then drag a new span on the 主图 (a click is one day)',
  '这次 add 的日期；点一下，再在主图上重新拖一段（点一下算一天）')
const ADD_WAIT_HINT = bi('waiting for a drag on the 主图 (a click is one day) for the dates of this add; '
  + 'Esc stops waiting and keeps the add without dates. Click add again to take it back',
  '正等你在主图上拖一段（点一下算一天），作为这次 add 的日期；Esc 停止等待，留下不带日期的 add。再点一次 add 撤回')
const ADD_ON_HINT = bi('Click again to take it back', '再点一次撤回')
const ADD_OFF_HINT = bi('Click, then drag a span on the 主图 for its dates (a click is one day), or press Esc to leave it '
  + 'without dates',
  '点一下，再在主图上拖一段给它日期（点一下算一天），或按 Esc 让它不带日期')
/** 块上画不画 `add`(装它的一方给了这一块的补认样子、也给了行首改动);块的悬停据此写不写怎么补认 */
const addShown = (h: HeadView | null): boolean => !!h?.add && !!props.headOps
/** add 按钮的悬停:补认是什么、怎么给日期;正在等时写等什么 */
function addTitle(node: string, a: AddView): Bi {
  if (a.waiting) return ADD_WAIT_HINT
  const what = bi(`add: one ${node} should be here. `, `add：这里该有一个 ${node}。`)
  return biJoin([what, a.on ? ADD_ON_HINT : ADD_OFF_HINT])
}
const HIDDEN_HINT = bi('dates hidden on screen only; a 切法 on it is kept', '日期只是屏幕上收起了；它上面的切法照样留着')
/** 这一块现在的样子是在说什么:否认、拨过、认可过一头,或只是挂着。买点 node、没有事件的块(none)和 cut 面板(single,不是
 *  写在一行上的)不写,为 null */
function saysTitle(b: AnnLineNode, h: HeadView | null): Bi | null {
  if (props.single || !h || h.buy || !b.seen.length) return null
  const states = [h.start?.state, h.end?.state]
  return h.deny ? bi(`you say: no ${b.node} should be here`, `你在说：这里不该有 ${b.node}`)
    : states.includes('moved') ? bi(`you say: ${b.node} should run over the dates you moved it to`,
                                    `你在说：${b.node} 的起止该按你拨的来`)
      : states.includes('agree') ? bi('you say: the app cuts the end marked agree right', '你在说：标了 agree 的那一头 app 切对了')
        : bi(`you say: this line is about the chart in ${b.node}; nothing about whether the app cut it right`,
             `你在说：这一行讲的是 ${b.node} 这里的走势；没说 app 切得对不对`)
}
/** 块的悬停:先写现在的样子是在说什么(saysTitle),再写各段与从哪来(./lineHeads.ts 的 blockTitle;none 块上有 `add` 时写
 *  怎么补认);买点 node 另写只能挂;日期收起着时写明只是没显示 */
function blockHint(b: AnnLineNode, h: HeadView | null): Bi {
  const says = saysTitle(b, h)
  const t = blockTitle(b.node, b.seen, b.seen_from, addShown(h))
  const hid = b.show === false
  return biJoin([says, says ? '\n' : null, t, h?.buy ? '\n' : null, h?.buy ? BUY_HINT : null,
                 hid ? '\n' : null, hid ? HIDDEN_HINT : null])
}
/** `old` 的悬停:这些段从哪来(版本号是数据) */
function oldTitle(b: AnnLineNode): Bi {
  return bi(`old: the current app does not buy here and has no candidate with ${b.node}; `
    + `these are the segments saved with this feedback (app ${b.ver})`,
    `old：当前 app 在这里不买，也没有带 ${b.node} 的候选；这些是这条 feedback 存下的各段（app ${b.ver}）`)
}
/** 块上的日期全是 app 切的(两头都没拨过、没认可;装它的一方没给样子时照存下的段显示,也算)。 */
const byApp = (b: AnnLineNode, h: HeadView | null): boolean =>
  b.seen.length > 0 && (!h?.start || (h.start.state === 'app' && (h.point || h.end?.state === 'app')))
/** `app` 的悬停:日期是谁写的(版本号是数据) */
function srcTitle(b: AnnLineNode): Bi {
  return bi(`app: the app cut these dates, you did not write them; saved with this line as app ${b.ver} cut them`,
            `app：这里的日期是 app 切的，不是你写的；随这一行存下的是 app ${b.ver} 的切分`)
}
/** 换了切分之后那个 `old` 的悬停 */
function recutTitle(b: AnnLineNode): Bi {
  return bi(`old: the app cut it this way when this line was written (app ${b.ver}); the current app no longer cuts ${b.node} this way`,
            `old：写这一行时 app 是这样切的（app ${b.ver}）；当前 app 已经不这样切 ${b.node}`)
}
const spanText = (a: string, b: string): string => (a === b ? a.slice(5) : `${a.slice(5)}→${b.slice(5)}`)

const headOf = (i: number, j: number): HeadView | null => props.heads?.[i]?.[j] ?? null
/** 一块要画的头:点事件只有一个日子 */
const endsOf = (i: number, j: number): HeadEnd[] => (headOf(i, j)?.point ? ['start'] : ['start', 'end'])
const dayText = (d: string | null): string => (d ? d.slice(5) : '…')
/** 一头日期的悬停:这一头现在怎样、app 那天(没拨过的写是哪一版切的),和怎么拨 */
const DENIED_HINT = bi('denied: take the deny back to move it', '已 deny：撤回 deny 才能拨')
const NOT_RUN_HINT = bi('can be moved once the app has run on this symbol', '等 app 在这只股票上跑完才能拨')
function dateTitle(b: AnnLineNode, h: HeadView, which: HeadEnd): Bi {
  const e = h[which]!
  const name = h.point ? 'day' : which
  const open = isOpen(b.seen, h.point ? 'start' : which)
  // 拨过却和 app 那天相同:那份切法是从几次买入不同天的地方拨的,不说「app 的那天」是同一天
  const now = e.state === 'moved' && (open || e.day === e.app) ? bi(`${name}: yours ${e.day}; the app's own day differs from hit to hit here`,
                                               `${name}：你的 ${e.day}；app 自己切的日子，这里每个 hit 不同`)
    : e.state === 'moved' ? bi(`${name}: yours ${e.day}; the app's day here ${e.app}`,
                                       `${name}：你的 ${e.day}；app 在这里的那天 ${e.app}`)
    : e.state === 'agree' ? bi(`${name}: agree, the app cuts it right here (${e.app})`,
                               `${name}：agree，app 这里切得对（${e.app}）`)
      : e.day === null ? bi(`${name}: the app cuts this end differently across the hits here; the first move goes one bar before or after ${e.app}, where the first buy here has it`,
                            `${name}：这里几个 hit 里 app 对这一头切得不一样；第一次拨到 ${e.app} 的前一根或后一根（这里最早那次买入切在 ${e.app}）`)
        : bi(`${name}: ${e.app}, cut by app ${b.ver}`, `${name}：${e.app}，app ${b.ver} 切的`)
  if (h.buy) return biJoin([now, BUY_HINT], '\n')
  if (h.deny || !h.dialable) return biJoin([now, h.deny ? DENIED_HINT : NOT_RUN_HINT], '\n')
  return biJoin([now, DIAL_SAYS, open && e.state !== 'agree' ? DIAL_HOW_OPEN : DIAL_HOW], '\n')
}
/** ×n 的悬停 */
function groupsTitle(node: string, h: HeadView): Bi {
  const on = h.group >= 0 ? bi(`bound to group ${h.group + 1}`, `绑在第 ${h.group + 1} 组`)
    : bi('bound to none of them (taken from an earlier app)', '哪一组都没绑（取自更早的 app）')
  return biJoin([bi(`${h.groups} 事件 groups of ${node} here; `, `这里有 ${h.groups} 组 ${node} 的事件；`), on,
                 bi('. Click to bind the next one', '。点一下换绑下一组')])
}

/** 日期上的按键:↑↓ 拨(Shift 加速)、空格认可(开口的那一头不起作用)、Backspace 回到没动、←/→ 什么都不做;别的照常(Enter 存、Esc 归面板)。 */
function onDateKey(i: number, j: number, which: HeadEnd, e: KeyboardEvent) {
  if (isComposingKey(e) || e.ctrlKey || e.metaKey || e.altKey || !props.headOps) return
  if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
    e.preventDefault()
    props.headOps.dial(i, j, which, (e.key === 'ArrowUp' ? 1 : -1) * (e.shiftKey ? SHIFT_STEP : 1))
  } else if (e.key === ' ') {
    e.preventDefault()
    props.headOps.agree(i, j, which)
  } else if (e.key === 'Backspace') {
    e.preventDefault()
    props.headOps.reset(i, j, which)
  } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault()
  }
}
/** 日期上的滚轮:只在它取得焦点时拨(往上滚是往后);按住 Shift 时有的浏览器把它当横向滚动,取 deltaX。 */
function onDateWheel(i: number, j: number, which: HeadEnd, e: WheelEvent) {
  if (e.ctrlKey) return   // Ctrl+滚轮是放大栏里的字(./textScale.ts),不拨日期
  if (!props.headOps || document.activeElement !== e.currentTarget) return
  const d = e.deltaY !== 0 ? e.deltaY : e.deltaX
  if (!d) return
  e.preventDefault()
  props.headOps.dial(i, j, which, (d < 0 ? 1 : -1) * (e.shiftKey ? SHIFT_STEP : 1))
}

const root = ref<HTMLElement | null>(null)
const els: (HTMLTextAreaElement | null)[] = []
const hls: (HTMLElement | null)[] = []
function setEl(i: number, el: unknown) { els[i] = el instanceof HTMLTextAreaElement ? el : null }
function setHl(i: number, el: unknown) { hls[i] = el instanceof HTMLElement ? el : null }
const anyText = computed(() => props.lines.some(l => l.text !== ''))
/** 有没有一行空着(没字、行首没挂 node 也没挂现象时段;只有空白也算没字)。有时 `+line` 点不了(D16) */
const hasEmptyLine = computed(() => props.lines.some(l => !l.text.trim() && !l.nodes.length && !l.stretch))

/** 第 i 行里别的股票的日期(整行挑来、挑来的那一处在别的股票上,和那一处原话里写法一样的日期) */
function foreignOf(line: DraftLine, i: number): { s: number; e: number; text: string }[] {
  const f = props.foreign?.[i]
  return f ? foreignDates(line.text, f.source) : []
}
/** 第 i 行 `dates from` 一格的悬停:这些日期是哪只股票的、怎么改 */
function foreignTitle(i: number): Bi {
  const sym = props.foreign?.[i]?.symbol ?? ''
  return bi(`this line was picked from ${sym}: these dates are that chart's, not this place's. Change them here; `
    + 'if the line is shared with other places, save with only this',
    `这一行是从 ${sym} 挑来的：这些日期是那张图的，不是这一处的。在这里改掉它们；这一行如果和别处共享，用 only this 存`)
}
/** 高亮层里一段字里的一小截:是不是别的股票的日期(标出)、是不是特征名的一部分(画线;不是为 null) */
interface HlPart { text: string; date: boolean; feat: FeatureMark | null }
/** 高亮层里的一段:普通字、原子或退出(prior 见 ExitSpan),连起来就是这一行的字;parts 是它切开的各小截 */
interface HlSeg { text: string; kind: 'text' | 'atom' | 'exit'; prior?: 'atom'; parts: HlPart[] }
/** 这一行原话里引用了特征的各处(annotate/hints.ts 的 featureMarks,即认引用的规则,退出的不算;装它的一方没给 hints
 *  时不认) */
const featsOf = (line: DraftLine): FeatureMark[] => (props.hints
  ? featureMarks(bodyOf(line.text, line.atoms, line.exits), props.hints.pool.featureList, props.hints.kind,
                 props.hints.pool.history).filter(f => !(f.former && freshHere.value.has(f.text))) : [])
/** 这份草稿里选了另起新特征的名字(props.fresh) */
const freshHere = computed<ReadonlySet<string>>(() => new Set(props.fresh ?? []))
/** 高亮层里的各段:原子、退出或普通字,连起来就是这一行的字(同存储的 body);每段再按别的股票的日期(标出)和特征名
 *  (画线:接上了特征的原子整个画,原子里面套着的短名字不画)切开 */
function segmentsOf(line: DraftLine, i: number): HlSeg[] {
  const dates = foreignOf(line, i)
  const feats = featsOf(line)
  let at = 0
  return bodyOf(line.text, line.atoms, line.exits).map((e) => {
    const text = partText(e)
    const s0 = at
    at += text.length
    // 这一段里日期、特征名的各个边界切出的小截
    const cuts = new Set<number>([s0, at])
    for (const r of [...dates, ...feats]) for (const x of [r.s, r.e]) if (x > s0 && x < at) cuts.add(x)
    const xs = [...cuts].sort((a, b) => a - b)
    const parts: HlPart[] = []
    for (let k = 0; k + 1 < xs.length; k++) {
      const a = xs[k], b = xs[k + 1]
      parts.push({ text: line.text.slice(a, b), date: dates.some(d => d.s <= a && b <= d.e),
                   feat: feats.find(f => f.s <= a && b <= f.e) ?? null })
    }
    if (isExitPart(e)) return e.prior ? { text, kind: 'exit', prior: e.prior, parts } : { text, kind: 'exit', parts }
    return { text, kind: isAtomPart(e) ? 'atom' : 'text', parts }
  })
}
const atomsOf = (i: number): readonly AtomSpan[] => props.lines[i]?.atoms ?? []
const exitsOf = (i: number): readonly ExitSpan[] => props.lines[i]?.exits ?? []

/** 高亮层跟上文本区:文本区出了竖滚动条时右边让出同样宽(折行才一样),滚动位置跟着文本区。 */
function syncHl(i: number) {
  const ta = els[i], hl = hls[i]
  if (!ta || !hl) return
  const cs = getComputedStyle(ta)
  const px = (v: string) => parseFloat(v) || 0
  const bar = Math.max(0, ta.offsetWidth - ta.clientWidth - px(cs.borderLeftWidth) - px(cs.borderRightWidth))
  hl.style.paddingRight = bar ? `${px(cs.paddingRight) + bar}px` : ''
  hl.scrollTop = ta.scrollTop
}
/** 文本区随内容长高(到上限为止);量不出内容高(还没排版)时不动 */
function grow(i: number) {
  const el = els[i]
  if (!el) return
  el.style.height = 'auto'
  if (el.scrollHeight > 0) el.style.height = `${noteHeight(el.scrollHeight, el.offsetHeight - el.clientHeight, props.maxLineH)}px`
  syncHl(i)
}
function growAll() { for (let i = 0; i < props.lines.length; i++) grow(i) }

// ── 行的编号与撤销栈(annotate/editHistory.ts):编号和各行一一对应,只在这里用(v-for 的 key、快照认行) ──
let seq = 0
const newId = () => ++seq
const ids = ref<number[]>(props.lines.map(newId))
let prevLines: readonly DraftLine[] = props.lines
/** 一下改动怎么改了行的结构:第 i 行另起一行、第 i 行并回上一行、第 i 行粘贴拆出 n 行。 */
type RowChange = { kind: 'split'; i: number } | { kind: 'merge'; i: number } | { kind: 'paste'; i: number; n: number }
/** 这一下改动是编辑器自己做的(经 ops 改了各行):它怎么改了行的结构、改完光标在哪、算哪一种快照。
 *  装它的一方改完各行后,下面的 watch 按它跟上行的编号、记快照;没有它的改动是编辑器之外改的。 */
interface Pending { kind: 'type' | 'edit' | 'compose' | 'restore'; struct: RowChange[]; caret: Caret; ids?: number[] }
let pending: Pending | null = null
function expectChange(p: Pending) {
  pending = p
  // ops 没改出东西(watch 没来)就作废;等到下一个任务:ops 改完各行后的那一轮渲染(watch 在里面)是微任务
  setTimeout(() => { if (pending === p) pending = null }, 0)
}
/** 现在的光标(焦点在哪一行的文本区里;不在任何一行时取当前行末尾) */
function caretNow(): Caret {
  const i = els.findIndex(el => !!el && el === document.activeElement)
  const el = i >= 0 ? els[i] : null
  if (el) return { line: i, s: el.selectionStart, e: el.selectionEnd }
  const n = props.lines[props.cur]?.text.length ?? 0
  return { line: props.cur, s: n, e: n }
}
const snapOf = (kind: Snapshot['kind'], caret: Caret): Snapshot =>
  ({ rows: captureRows(props.lines, ids.value), caret, kind, t: Date.now() })
let history: History = createHistory(snapOf('edit', caretNow()))
/** 清空撤销栈重来;行数没变时各行编号照旧(不重建文本区,焦点和光标留着)。 */
function resetHistory() {
  if (ids.value.length !== props.lines.length) ids.value = props.lines.map(newId)
  history = createHistory(snapOf('edit', caretNow()))
}
/** 各行的编号跟上编辑器自己改的行结构:另起、粘贴拆出的行给新编号(插在原来那行后面),并掉的行去掉它的编号。 */
function followRows(list: number[], changes: readonly RowChange[]): number[] {
  const out = [...list]
  for (const c of changes) {
    if (c.kind === 'split') out.splice(c.i + 1, 0, newId())
    else if (c.kind === 'merge') out.splice(c.i, 1)
    else out.splice(c.i + 1, 0, ...Array.from({ length: c.n }, newId))
  }
  return out
}
watch([() => props.historyKey, () => props.lines], ([key, lines], [oldKey]) => {
  const p = pending
  pending = null
  if (key !== oldKey) {
    // 换了一份草稿(面板关旧开新,编辑器不卸载):撤销栈清空,提示列表收起,上一份草稿上的「Esc 收起过」「刚敲过字」作废
    resetHistory()
    dismissed = null
    typedAt = null
    closeHint()
    closeDef()
  } else if (!p) {
    const next = followExternal(prevLines, ids.value, lines, newId)
    if (next) { ids.value = next; rebaseTop(history, captureRows(lines, next)) } else {
      keepCarets(prevLines, lines)
      resetHistory()
    }
  } else if (p.kind === 'restore') ids.value = p.ids!
  else {
    ids.value = followRows(ids.value, p.struct)
    if (ids.value.length !== lines.length) resetHistory()
    else if (p.kind !== 'compose') pushSnap(history, snapOf(p.kind, p.caret))
  }
  prevLines = lines
  void nextTick(() => { growAll(); refreshHint() })
})

/**
 * 编辑器之外只把主动引用里的字换了(改名、撤销改名时开着的草稿跟着换,stores/annotation.ts 的「开着的草稿跟着改名」):文本区的
 * 值一换,浏览器把选区挪到末尾;这里在换之前(这个 watch 先于重画)读下各行的选区,按 annotate/draftRename.ts 的 caretMap
 * 挪好,重画后放回(焦点不在这一行也放:焦点还回来时光标就在原处,见 ./noteFocus.ts)。别的外部改动不管。
 */
function keepCarets(prev: readonly DraftLine[], next: readonly DraftLine[]) {
  if (prev.length !== next.length) return
  const keep: { el: HTMLTextAreaElement; s: number; e: number }[] = []
  next.forEach((l, i) => {
    const el = els[i]
    const map = el && prev[i] !== l && prev[i].text !== l.text ? caretMap(prev[i], l) : null
    if (el && map) keep.push({ el, s: map(el.selectionStart), e: map(el.selectionEnd) })
  })
  if (!keep.length) return
  void nextTick(() => {
    for (const k of keep) {
      if (!k.el.isConnected) continue
      k.el.setSelectionRange(k.s, k.e)
      if (k.el === document.activeElement) prevSel = { line: els.indexOf(k.el), s: k.s, e: k.e }
    }
  })
}

/** 换回一份快照(撤销 / 重做):只换原话,行首照现在的;光标放回那时的地方。 */
function applySnap(snap: Snapshot | null) {
  if (!snap) return
  const r = restoreRows(snap.rows, props.lines, ids.value)
  const c = clampCaret(snap.caret, r.lines)
  expectChange({ kind: 'restore', struct: [], caret: c, ids: r.ids })
  props.ops.restore(r.lines, c.line)
  void nextTick(() => {
    const el = els[c.line]
    if (!el) return
    el.focus({ preventScroll: true })
    el.setSelectionRange(c.s, c.e)
    prevSel = { line: c.line, s: c.s, e: c.e }
  })
}
const doUndo = () => applySnap(undo(history))
const doRedo = () => applySnap(redo(history))

// ── 光标与选区:落进原子就吸到边上 ──
/** 上一次的选区(吸附之前看它判断哪一头动了;鼠标新拖出来的为 null,两头都往外扩) */
let prevSel: Caret | null = null
/** 这一下改动之前的选区与删的方向(beforeinput 时记下,认改了哪一段用) */
let preEdit: { line: number; hint: EditHint } | null = null
/** 刚按的方向键往哪边(1 右、-1 左、0 没按) */
let arrowDir: -1 | 0 | 1 = 0
/** 鼠标按着在拖(拖的时候不吸,改选区会打断浏览器的拖选;松手再吸) */
let dragging = false
let composing = false
/** 焦点所在那一行的选区(`to feature` 按钮灰不灰用);焦点不在任何一行时为 null */
const sel = ref<Caret | null>(null)
const markable = computed(() => {
  const x = sel.value
  const line = x ? props.lines[x.line] : null
  return !!x && !!line && canMark(line.text, line.atoms ?? [], x.s, x.e)
})
/** 一行里的各处引用:主动引用(atom)与自动匹配上的特征名(auto_matched),不排序。自动匹配要装它的一方给了 hints
 *  才认得出。 */
const mentionSpans = (line: DraftLine): { kind: 'atom' | 'auto_matched'; s: number; e: number }[] => [
  ...(line.atoms ?? []).map(a => ({ kind: 'atom' as const, s: a.s, e: a.e })),
  ...featsOf(line).filter(f => f.state === 'auto_matched').map(f => ({ kind: 'auto_matched' as const, s: f.s, e: f.e })),
]
/** `to text` 对着的那一处:光标挨着、落在的原子(atom)、自动匹配上的字(auto_matched)或退出(exit)(取法同 spanAt);
 *  没有为 null。自动匹配要装它的一方给了 hints 才认得出。 */
const curTarget = computed<{ kind: 'atom' | 'auto_matched' | 'exit'; s: number; e: number; prior?: 'atom' } | null>(() => {
  const x = sel.value
  const line = x ? props.lines[x.line] : null
  if (!x || !line) return null
  if (props.textOnly) return spanAt((line.atoms ?? []).map(a => ({ kind: 'atom' as const, s: a.s, e: a.e })), x.s, x.e)
  const exits = (line.exits ?? []).map(a => ({ kind: 'exit' as const, s: a.s, e: a.e, prior: a.prior }))
  return spanAt([...mentionSpans(line), ...exits].sort((a, b) => a.s - b.s), x.s, x.e)
})
const toTextEnabled = computed(() => curTarget.value !== null)
/** `to text` 按下的样子:光标挨着一处退出(再点是恢复) */
const toTextOn = computed(() => curTarget.value?.kind === 'exit')
const toTextTip = computed<Bi>(() => {
  const k = curTarget.value?.kind
  if (props.textOnly) return k ? TO_TEXT_UNMARK_HINT : TO_TEXT_UNMARK_OFF_HINT
  return k === 'exit' ? TO_TEXT_ON_HINT : k === 'atom' ? TO_TEXT_ATOM_HINT : k === 'auto_matched' ? TO_TEXT_AUTO_HINT : TO_TEXT_OFF_HINT
})
/** 焦点所在那一行里光标挨着、落在的那处引用(主动引用,或自动匹配上的特征名;取法同 spanAt,退出的不算)的字
 *  (`places`、`locate` 用);没有为 null。自动匹配要装它的一方给了 hints 才认得出。 */
const curMention = computed<string | null>(() => {
  const x = sel.value
  const line = x ? props.lines[x.line] : null
  if (!x || !line) return null
  const hit = spanAt(mentionSpans(line).sort((a, b) => a.s - b.s), x.s, x.e)
  return hit ? line.text.slice(hit.s, hit.e) : null
})
/** 光标挨着的那处引用指的特征被引用的处数(和对照窗翻的是同一批;还没在哪一处存下的原话里被引用过为 0) */
const placesN = computed(() => (curMention.value === null ? 0 : props.places?.count(curMention.value) ?? 0))
/** locate 点不点得了:光标挨着一处引用,而且它指的特征在侧栏有组 */
const locatable = computed(() => curMention.value !== null && !!props.locate?.can(curMention.value))
/** locate:去侧栏 feedback 页里光标挨着的那处引用指的特征的那一组 */
function locateCur() { if (curMention.value !== null && locatable.value) props.locate?.go(curMention.value) }
/** places n:打开光标挨着的那处引用指的特征的对照窗(还没在哪一处存下时不做事) */
function openPlacesCur() { if (curMention.value !== null && placesN.value) props.places?.open(curMention.value) }

// ── def:原话里的引用看、写、改定义(规格 `.scratch/def-nearby-gray-disabled/spec.md` 第三节,D9～D13;面板 ./DefinitionPanel.vue) ──
/** 一处引用的字写定义时写到哪(annotate/featureRecords.ts 的 definitionTarget;这份草稿里选了另起新特征的名字算新的) */
const defTargetOf = (word: string) =>
  definitionTarget(props.hints?.pool.featureList ?? [], word, freshHere.value, props.hints?.pool.history)
/** 面板显示的那处引用的字:打开时、开着时光标挨到另一处引用时记下;光标离开引用、焦点进了面板里那一格都留着。没开为 null */
const defWord = ref<string | null>(null)
/** 那处引用在第几行(面板默认贴在这一行旁边) */
const defLine = ref(0)
const defTarget = computed(() => (defWord.value === null ? null : defTargetOf(defWord.value)))
/** 面板页头写的名字:特征现在的名字(写着旧名的引用写现名);还没有特征记录的写那几个字 */
const defName = computed(() => {
  const f = defTarget.value?.feature
  return f ? trimName(f.name) : defWord.value ?? ''
})
const defOn = computed(() => defWord.value !== null)
/** 光标挨着一处认得出写到哪的引用,或面板开着(再点是关) */
const defEnabled = computed(() => defOn.value || (curMention.value !== null && !!defTargetOf(curMention.value)))
const DEF_HINT = bi('def: show the 定义 of the 特征 that the 引用 the cursor is next to points at, in a panel you can drag '
  + 'aside; write or edit it there (saved when you leave the box, whether or not this record is saved). While it is open, '
  + 'it follows the cursor to another 引用',
'def：在一块能拖开的面板里显示光标挨着的那处引用指的特征的定义，在那里写、改（离开那一格就存，和这条记录存不存无关）。'
  + '开着时光标挨到另一处引用，面板跟着换')
const DEF_ON_HINT = bi('def (on): close the panel (Esc too)', 'def（按下）：关掉面板（Esc 也行）')
const DEF_OFF_HINT = bi('def: with the cursor next to a 引用, show the 定义 of its 特征 in a panel, to read, write or edit it',
  'def：光标挨着一处引用时，在面板里显示它指的特征的定义，可看、可写、可改')
const DEF_UNSURE_HINT = bi('def: it is unclear which 特征 these words mean (an earlier name of more than one 特征, or spaces '
  + 'at either end)', 'def：认不准这几个字指的是哪个特征（以前是不止一个特征的名字，或首尾带空白）')
const defTip = computed<Bi>(() => (defOn.value ? DEF_ON_HINT : curMention.value === null ? DEF_OFF_HINT
  : defEnabled.value ? DEF_HINT : DEF_UNSURE_HINT))
/** 面板默认贴着放的那一块:左右取编辑器的两边、上沿取那处引用所在的那一行(不盖住原话);渲染后量。换了一处引用、任何
 *  地方滚动、窗口缩放后重量(拖过的面板不跟) */
const defAnchor = ref<DefAnchor | null>(null)
function anchorDef() {
  const box = root.value?.getBoundingClientRect()
  const line = root.value?.querySelectorAll<HTMLElement>('.ln')[defLine.value]
  defAnchor.value = box && line ? { left: box.left, right: box.right, top: line.getBoundingClientRect().top } : null
}
let releaseDefEsc: (() => void) | null = null
function openDef(word: string, line: number) {
  defWord.value = word
  defLine.value = line
  anchorDef()
  if (!releaseDefEsc && props.holdEsc) releaseDefEsc = props.holdEsc('def', () => { releaseDefEsc = null; defWord.value = null })
}
const defPanel = ref<InstanceType<typeof DefinitionPanel> | null>(null)
/** 定义面板里正写着的这次改动不要了(装它的面板 cancel、随后就关) */
function dropDef() { defPanel.value?.drop() }
/** 关面板,撤下叠着的 Esc 层(面板里正写着的,面板卸载时先存) */
function closeDef() {
  defWord.value = null
  releaseDefEsc?.()
  releaseDefEsc = null
}
/** def:没开时打开光标挨着的那处引用的,开着时关 */
function toggleDef() {
  if (defWord.value !== null) { closeDef(); return }
  const w = curMention.value
  if (w !== null && sel.value && defTargetOf(w)) openDef(w, sel.value.line)
}
// 开着时光标挨到另一处(认得出写到哪的)引用:面板换成那一个(D10;面板里正写着的,换之前先存)
watch(curMention, (w) => {
  if (defWord.value === null || w === null || w === defWord.value || !sel.value || !defTargetOf(w)) return
  defWord.value = w
  defLine.value = sel.value.line
  anchorDef()
})
/** 面板里离开写定义的那一格:交给装它的一方存 */
function onDefWrite(name: string, fid: string | null, text: string) { props.define?.(name, fid, text) }
/** 面板页头的 `rename` 改完名:面板跟上新名字(原话里那几处已换成它;光标不挨着那处引用、还没有特征记录的说法也照样跟上,
 *  不留在已没人用的旧字上) */
function onDefRenamed(name: string) { defWord.value = name }

/** 选区变了(document 的 selectionchange、文本区上松开按键):焦点在哪一行,就把落进原子的光标、选区吸到边上,
 *  记下这一次的选区。组字中、鼠标按着拖的时候不吸。 */
function onSelChange() {
  const i = els.findIndex(el => !!el && el === document.activeElement)
  if (i < 0) return
  const el = els[i]!
  if (composing || dragging) return
  const atoms = atomsOf(i)
  const s = el.selectionStart, e = el.selectionEnd
  if (atoms.length) {
    if (s === e) {
      const to = snapCaret(atoms, s, arrowDir)
      if (to !== s) el.setSelectionRange(to, to)
    } else {
      const [ns, ne] = snapSelection(atoms, s, e, prevSel && prevSel.line === i ? prevSel : null)
      if (ns !== s || ne !== e) el.setSelectionRange(ns, ne, el.selectionDirection)
    }
  }
  arrowDir = 0
  prevSel = { line: i, s: el.selectionStart, e: el.selectionEnd }
  sel.value = { ...prevSel }
  refreshHint()
}
function onMouseDown(e: MouseEvent) { if (e.button === 0) dragging = true }
function onMouseUp() {
  if (!dragging) return
  dragging = false
  prevSel = null
  setTimeout(onSelChange, 0)
}
function onFocus(i: number) {
  props.ops.focus(i)
  const el = els[i]
  if (el) { prevSel = { line: i, s: el.selectionStart, e: el.selectionEnd }; sel.value = { ...prevSel } }
  refreshHint()
}
function onBlur(i: number) {
  if (sel.value?.line === i) sel.value = null
  if (hint.line === i) closeHint()
}
/** 悬停在原子、特征名上时文本区的悬停提示换成它们的(高亮层不接鼠标,按那几个字的位置认):特征名写它的定义全文
 *  (没写定义的写还没有定义);又在原子里的,两样都写;退出写它不算、怎么恢复。 */
function onHover(i: number, e: MouseEvent) {
  const el = els[i], hl = hls[i]
  if (!el || !hl) return
  const under = (a: Element) => [...a.getClientRects()]
    .some(r => e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom)
  const overAtom = [...hl.querySelectorAll('.ln-atom')].some(under)
  const overExit = [...hl.querySelectorAll('.ln-exit')].some(under)
  const feat = [...hl.querySelectorAll<HTMLElement>('.ln-feat')].find(under)
  const name = feat?.dataset.feature
  const former = feat?.dataset.former === 'true'
  const mark = name ? featsOf(props.lines[i]).find(f => f.name === name && f.former === former) : null
  const featTip = mark ? biJoin([HINT_FEATURE, mark.name, '\n', mark.definition ?? HINT_NO_DEF,
                                  ...(mark.former ? ['\n\n', formerTip(mark.text, mark.name)] : [])]) : null
  const want = overExit ? EXIT_HINT
    : featTip && overAtom ? biJoin([featTip, '\n\n', ATOM_HINT]) : featTip ?? (overAtom ? ATOM_HINT : null)
  if (el.title !== tipText(want)) el.title = tipText(want)
}

/** 把光标放进第 i 行(caret 不给为行末),等这一轮的重新渲染之后。 */
async function focusLine(i: number, caret?: number) {
  await nextTick()
  const el = els[i]
  if (!el) return
  el.focus({ preventScroll: true })
  const at = Math.min(caret ?? el.value.length, el.value.length)
  el.setSelectionRange(at, at)
  prevSel = { line: i, s: at, e: at }
}

// ── 改字:认出改了哪一段,原子跟着挪;碰到原子的整个删 ──
/** 组字的起点(认改动用)与组字中碰坏的原子剩下的字(组字结束再删) */
let compStart = 0
let compCuts: AtomSpan[] = []
/** 组字中又改了一下:还没删的残字跟着挪,被这一下碰到的残字剩下的部分照样等着删 */
function carryCompCuts(ed: Edit, fresh: AtomSpan[]) {
  const r = applyEdit(compCuts, ed)
  compCuts = [...r.atoms, ...r.cuts, ...fresh]
}

/** 程序改第 i 行的值:文本区的值与光标先改好(装它的一方改完各行后不用再改),再经 ops 改各行,记一步快照。 */
function commitLine(i: number, el: HTMLTextAreaElement, r: { text: string; atoms: AtomSpan[]; exits: ExitSpan[]; caret: number }) {
  el.value = r.text
  el.setSelectionRange(r.caret, r.caret)
  prevSel = { line: i, s: r.caret, e: r.caret }
  expectChange({ kind: 'edit', struct: [], caret: { ...prevSel } })
  props.ops.setText(i, r.text, r.atoms, r.exits)
}

/** 改动之前:记下选区与删的方向(这时文本区还没改);右键菜单的撤销、重做走自己的快照栈。 */
function onBeforeInput(i: number, e: InputEvent) {
  if (e.inputType === 'historyUndo') { e.preventDefault(); doUndo(); return }
  if (e.inputType === 'historyRedo') { e.preventDefault(); doRedo(); return }
  const el = els[i]
  if (el) preEdit = { line: i, hint: { s: el.selectionStart, e: el.selectionEnd, backward: e.inputType.endsWith('Backward') } }
}

function onInput(i: number, e: Event) {
  const el = e.target as HTMLTextAreaElement
  const line = props.lines[i]
  if (!line) return
  if (props.single && el.value.includes('\n')) {
    // 只有一行:换行换成空格(字数不变,光标不用挪)
    const at = el.selectionStart
    el.value = el.value.replace(/\n/g, ' ')
    el.setSelectionRange(at, at)
  }
  const nv = el.value
  if (nv === line.text) return
  const it = (e as InputEvent).inputType
  if (it === 'historyUndo' || it === 'historyRedo') {
    // 浏览器自己撤销了(有的入口不发能截下的 beforeinput,如编辑命令):退回它改之前的值,换成自己的快照栈
    el.value = line.text
    if (it === 'historyUndo') doUndo(); else doRedo()
    return
  }
  const atoms = line.atoms ?? []
  const hint: EditHint = composing ? compStart
    : preEdit?.line === i ? preEdit.hint : prevSel?.line === i ? prevSel.s : el.selectionStart
  preEdit = null
  const ed = findEdit(line.text, nv, hint, atoms)
  const moved = applyEdit(atoms, ed)
  let text = nv, next = moved.atoms, exits = moveExits(line.exits ?? [], ed), caret = el.selectionStart
  if (composing) carryCompCuts(ed, moved.cuts)
  else if (moved.cuts.length) {
    const r = removeRanges(text, next, moved.cuts, caret, exits)
    text = r.text; next = r.atoms; exits = r.exits; caret = r.caret
    el.value = text
    el.setSelectionRange(caret, caret)
  }
  const k = text.split('\n').length - 1
  // 删掉了原子(整个删、碰坏)、粘贴拆了行的,自成一步;别的是打字,连着的并成一步
  const touched = moved.cuts.length > 0 || moved.atoms.length + moved.cuts.length < atoms.length
  const kind = composing ? 'compose' : k > 0 || touched ? 'edit' : 'type'
  const before = text.slice(0, caret)
  const at = k > 0 ? { line: i + (before.split('\n').length - 1), s: before.length - before.lastIndexOf('\n') - 1 } : null
  expectChange({ kind, struct: k > 0 ? [{ kind: 'paste', i, n: k }] : [], caret: at ? { ...at, e: at.s } : { line: i, s: caret, e: caret } })
  props.ops.setText(i, text, next, exits)
  prevSel = { line: i, s: caret, e: caret }
  if (at) void focusLine(at.line, at.s)
  else grow(i)
  // 敲字才弹提示(组字中不弹,组字结束再算);粘贴拆了行的不弹
  typedAt = composing || at ? null : { line: i, caret }
  if (!composing) void nextTick(refreshHint)
}

/** 开始组字:记下组字的起点(组字中认改动用),清掉上一次留下的残字。 */
function onCompStart(i: number) {
  composing = true
  compCuts = []
  compStart = els[i]?.selectionStart ?? 0
  closeHint()
}
/**
 * 组字结束:删掉组字中碰坏的原子剩下的字,记一步快照(组字中的改动不记)。推到这一轮渲染之后做:组字的最后一下
 * 改动(和有的浏览器在组字结束后补的那一下 input)这时才都进了各行。
 */
function onCompEnd(i: number) {
  composing = false
  const cuts = compCuts
  compCuts = []
  void nextTick(() => {
    const el = els[i]
    const line = props.lines[i]
    if (el && line && cuts.length && el.value === line.text) {
      commitLine(i, el, removeRanges(line.text, line.atoms ?? [], cuts, el.selectionStart, line.exits ?? []))
      return
    }
    pushSnap(history, snapOf('edit', caretNow()))               // 一次上屏自成一步
    if (el) prevSel = { line: i, s: el.selectionStart, e: el.selectionEnd }
    // 上屏之后算提示(组字中不弹)
    if (el && el === document.activeElement) { typedAt = { line: i, caret: el.selectionStart }; refreshHint() }
  })
}

/**
 * 整个删掉第 i 行的原子 a(Backspace / Delete 紧贴着它时):选中它、让浏览器删(走 beforeinput / input,和用户
 * 选中后删一样认;浏览器自己的撤销记录还在,右键菜单的撤销不变灰);浏览器不接这个命令时程序改值。
 */
function dropAtom(i: number, a: AtomSpan) {
  const el = els[i]
  const line = props.lines[i]
  if (!el || !line) return
  el.setSelectionRange(a.s, a.e)
  let done = false
  try { done = typeof document.execCommand === 'function' && document.execCommand('delete') } catch { done = false }
  if (!done || el.value === line.text) commitLine(i, el, removeRanges(line.text, line.atoms ?? [], [a], a.s, line.exits ?? []))
  grow(i)
}

/** 第 i 行选中的字标成原子(标不了时不做事);它盖住的退出标记作废。选中的字是某个还在的特征以前的名字时先不标,
 *  出二选一(choice);是别的特征以前叫过、却认不到恰好一个还在的特征的名字时照标,并告诉装它的一方存时另起一个同名的
 *  新特征(ops.fresh)。 */
function mark(i: number) {
  const el = els[i]
  const line = props.lines[i]
  if (!el || !line) return
  const r = markAtom(line.text, line.atoms ?? [], el.selectionStart, el.selectionEnd)
  if (typeof r === 'string') return
  const word = line.text.slice(r.span.s, r.span.e)
  const pool = props.hints?.pool
  const was = pool ? formerFeature(pool, word) : null
  if (was) {
    choice.value = { line: i, s: r.span.s, e: r.span.e, word, now: was.text, places: pool?.reuse?.get(word) ?? 0 }
    return
  }
  setMarks(i, el, r.atoms, dropExits(line.exits ?? [], r.span), r.span.e, r.span.e)
  if (pool?.reuse?.has(word)) markFresh(word)    // 别的特征以前叫过、眼下没人叫的名字(处数为 0 的也在 reuse 里)
}
/** 存时另起一个叫 word 的新特征:交给装它的一方记进草稿(再经 props.fresh 回来,不当旧名画线) */
function markFresh(word: string) {
  props.ops.fresh?.(word)
}

// ── 亲手标一个旧名时的二选一(规格 `.scratch/feature-unification/spec.md` 第 6 节「用户此刻亲手标一个旧名时」) ──
/** 等着选的那一处:第几行、选中的 [s, e)、字、它指的特征现在的名字、别处写着这几个字的主动引用的处数;没有为 null */
const choice = ref<{ line: number; s: number; e: number; word: string; now: string; places: number } | null>(null)
watch(sel, (x) => {
  const c = choice.value
  if (c && (!x || x.line !== c.line || Math.min(x.s, x.e) !== c.s || Math.max(x.s, x.e) !== c.e)) choice.value = null
})
/** use:这几个字换成那个特征现在的名字,再标成它(一步撤销) */
function useCurrent() {
  const c = choice.value
  const el = c ? els[c.line] : null
  const line = c ? props.lines[c.line] : null
  choice.value = null
  if (!c || !el || !line || line.text.slice(c.s, c.e) !== c.word) return
  const ins = c.now
  const d = ins.length - (c.e - c.s)
  const atoms = (line.atoms ?? []).map(a => (a.s >= c.e ? { s: a.s + d, e: a.e + d } : { ...a }))
  atoms.push({ s: c.s, e: c.s + ins.length })
  atoms.sort((a, b) => a.s - b.s)
  const exits = moveExits(line.exits ?? [], { start: c.s, remEnd: c.e, ins })
  commitLine(c.line, el, { text: line.text.slice(0, c.s) + ins + line.text.slice(c.e), atoms, exits, caret: c.s + ins.length })
  grow(c.line)
}
/** new:照这几个字标上,存时另起一个叫这个名字的新特征(ops.fresh) */
function useNew() {
  const c = choice.value
  const el = c ? els[c.line] : null
  const line = c ? props.lines[c.line] : null
  choice.value = null
  if (!c || !el || !line) return
  const r = markAtom(line.text, line.atoms ?? [], c.s, c.e)
  if (typeof r === 'string') return
  setMarks(c.line, el, r.atoms, dropExits(line.exits ?? [], r.span), r.span.e, r.span.e)
  markFresh(c.word)
}
const FORMER_ROW_HINT = bi('former_name: the words you are marking are an earlier name of a 特征 that was renamed. Choose '
  + 'whether they mean that 特征 (use) or a new 特征 with these words as its name (new); nothing is marked until you choose',
  'former_name：你要标的字是一个改过名的特征以前的名字。选一下：说的就是那个特征（use），还是另起一个叫这几个字的新特征'
  + '（new）；选之前什么都不标')
const formerUseTip = (c: { word: string; now: string }): Bi => bi(`use: these words mean ${c.now}; they change to ${c.now} and `
  + 'are marked as it', `use：说的就是 ${c.now}；这几个字换成 ${c.now} 并标成它`)
const formerNewTip = (c: { word: string; now: string; places: number }): Bi => bi(`new: keep ${c.word} and mark it as a new 特征 `
  + `with this name, made when you save${c.places ? `; then the ${c.places} ${c.places === 1 ? 'place' : 'places'} elsewhere `
  + `written ${c.word} (now counted as ${c.now}) count as the new one (the current name wins)` : ''}`,
  `new：照写 ${c.word}，标成一个叫这个名字的新特征，存的时候建${c.places ? `；之后别处写着 ${c.word} 的 ${c.places} 处`
  + `（现在算 ${c.now}）改算新的那个（现在的名字优先）` : ''}`)
/** 第 i 行只换原子、退出区间(字不动),记一步撤销,光标、选区放到 [s, e)(标原子、逐处退出与恢复用)。 */
function setMarks(i: number, el: HTMLTextAreaElement, atoms: AtomSpan[], exits: ExitSpan[], s: number, e: number) {
  expectChange({ kind: 'edit', struct: [], caret: { line: i, s, e } })
  props.ops.setText(i, props.lines[i].text, atoms, exits)
  el.setSelectionRange(s, e)
  prevSel = { line: i, s, e }
  sel.value = { ...prevSel }
}
function markCur() { if (sel.value) mark(sel.value.line) }

/** `to text`:第 i 行光标挨着、落在的那一处(curTarget)——原子、自动匹配上的字变成退出,退出恢复成退出前的状态;
 *  字与光标不动,记一步撤销。没有就不做事。 */
function toggleExit(i: number) {
  const el = els[i]
  const line = props.lines[i]
  const t = curTarget.value
  if (!el || !line || !t || sel.value?.line !== i) return
  const s = el.selectionStart, e = el.selectionEnd
  const atoms = line.atoms ?? [], exits = line.exits ?? []
  if (t.kind === 'exit') {
    const r = restoreExit(atoms, exits, t)
    setMarks(i, el, r.atoms, r.exits, s, e)
  } else if (props.textOnly) setMarks(i, el, atoms.filter(a => a.s !== t.s), exits, s, e)
  else if (t.kind === 'atom') {
    const r = exitAtom(atoms, exits, t)
    setMarks(i, el, r.atoms, r.exits, s, e)
  } else setMarks(i, el, [...atoms], exitAuto(exits, t), s, e)
}
function toTextCur() { if (sel.value) toggleExit(sel.value.line) }
/** `+line`:在当前行下面加一行空的(当前行的字不拆、行首留在原行),光标落进去;撤销栈里记成一步,同 Shift+Enter */
function addLine() {
  if (props.single || !props.lines.length || hasEmptyLine.value) return
  const i = Math.min(Math.max(props.cur, 0), props.lines.length - 1)
  expectChange({ kind: 'edit', struct: [{ kind: 'split', i }], caret: { line: i + 1, s: 0, e: 0 } })
  props.ops.split(i, props.lines[i].text.length)
  void focusLine(i + 1, 0)
}

// ── 提示列表(annotate/hints.ts):挂上 node、话还空着时,在一行里敲字时,或打了触发字 `[` / `【` 时弹出 ──
/** 列表开在哪一行(-1 为没开)、列着哪几条、↑↓ 移到第几条(-1 为没有能挑的:只列着看得见已有的)、挑了替换这一行从哪
 *  到光标(正在打的那一段的起点;话还空着时为 0;打了触发字时是触发字的位置)、哪一种(node:挂着 node、话还空着;
 *  typed:敲字;trigger:打了触发字 `[` / `【`,列全部特征) */
type HintMode = 'node' | 'typed' | 'trigger'
const hint = reactive({ line: -1, items: [] as HintItem[], active: 0, start: 0, mode: 'node' as HintMode, up: false })
/** 能挑的那几条在 hint.items 里的位置(看得见已有的那几条只是信息,↑↓ 不移到、Enter 不挑) */
const pickableAt = (items: readonly HintItem[]): number[] => items.flatMap((it, k) => (it.seen ? [] : [k]))
/** 列表最高多高(像素,.ln-hints 的 max-height 用它;再多在框里滚动):这一行下面放不下、上面放得下时列表开在上面 */
const HINTS_MAX_H = 240
const HINTS_MAX_CSS = `${HINTS_MAX_H}px`
/** 上一次敲字之后光标在哪(敲字才弹;光标挪走了就收起) */
let typedAt: { line: number; caret: number } | null = null
/** Esc 收起的那一处(第几行、正在打的那一段的起点):这一段打完(打了标点、空白,或换了行)之前不再弹 */
let dismissed: { line: number; start: number } | null = null
let releaseEsc: (() => void) | null = null

/** 收起列表(不记「Esc 收起过」),撤下叠着的 Esc 层;定义面板随列表关。 */
function closeHint() {
  hint.line = -1
  hint.items = []
  panelHover.value = null
  releaseEsc?.()
  releaseEsc = null
}
/** Esc:收起,这一段打完之前不再弹 */
function dismissHint() {
  if (hint.line >= 0) dismissed = { line: hint.line, start: hint.start }
  closeHint()
}
// ── 定义面板(./DefinitionPanel.vue;规格 `.scratch/def-nearby-gray-disabled/spec.md` 第二节,D5～D8):只在触发字列出的
//    那一列上出,跟着「选中」的那一条——最后一次 ↑↓ 移到的(hint.active),或之后鼠标真移到的那一行(panelHover)。鼠标那一路
//    不改 hint.active:Enter 挑的照旧是 ↑↓ 移到的那条。看得见已有的那几条不出面板 ──
/** 鼠标最后移到的那一行(候选的键);↑↓、列表收起时清掉,回到跟着 hint.active */
const panelHover = ref<string | null>(null)
/** 鼠标上一次、这一次 mousemove 的位置(window 捕获阶段记):坐标没变的 mousemove(列表滚动、换了内容后浏览器补发的)
 *  不算鼠标移到了哪一行,免得 ↑↓ 滚动列表时停着不动的鼠标底下换了一行、把面板抢走 */
let mousePrev: string | null = null
let mouseNow: string | null = null
function onWinMove(e: MouseEvent) {
  mousePrev = mouseNow
  mouseNow = `${e.clientX},${e.clientY}`
}
/** 定义面板显示的那一条(没有为 null:不是触发字那一列、选中的是看得见已有的、没有能挑的) */
const panelItem = computed<HintItem | null>(() => {
  if (hint.line < 0 || hint.mode !== 'trigger') return null
  const hov = panelHover.value === null ? undefined : hint.items.find(x => x.key === panelHover.value)
  const it = hov ?? hint.items[hint.active]
  return it && !it.seen && it.kind === 'feature' ? it : null
})
/** 那一条的特征记录:同名几条里写了定义的那条(同 annotate/hints.ts 的候选);还没有特征记录的说法为 null */
const panelFeature = computed(() => {
  const it = panelItem.value
  const fs = it ? (props.hints?.pool.featureList ?? []).filter(f => it.fids?.includes(f.id)) : []
  return fs.find(f => f.definition?.trim()) ?? fs[0] ?? null
})
/** 面板默认贴着放的那一块:选中的那一行(左右取列表的两边,上沿取那一行的);渲染后量。换了一条、任何地方滚动(列表、
 *  作答面板、侧栏)、窗口缩放后重量 */
const panelAnchor = ref<DefAnchor | null>(null)
function anchorPanel() {
  const it = panelItem.value
  const box = it ? root.value?.querySelector<HTMLElement>('.ln-hints') : null
  const row = box?.querySelectorAll<HTMLElement>('.ln-hint')[hint.items.indexOf(it!)]
  if (!box || !row) { panelAnchor.value = null; return }
  const b = box.getBoundingClientRect(), r = row.getBoundingClientRect()
  panelAnchor.value = { left: b.left, right: b.right, top: r.top }
}
watch(panelItem, () => { void nextTick(anchorPanel) })
/** 滚动(捕获阶段,哪里滚都算)、窗口缩放:面板开着时重新贴上 */
function onLayoutShift() {
  if (panelItem.value) anchorPanel()
  if (defWord.value !== null) anchorDef()
}
/** 窗口缩放、侧栏里的字放大(./textScale.ts 也发 resize):折行变了,文本区先重新长高,再贴面板 */
function onResize() {
  growAll()
  onLayoutShift()
}
/** 鼠标真移到一行上(触发字那一列、能挑的那几条):面板换成这一条 */
function onHintMove(it: HintItem) {
  if (hint.mode !== 'trigger' || it.seen || mouseNow === mousePrev) return
  panelHover.value = it.key
}
/** 名字下的线:触发字那一列只回答有没有定义(有定义实线、没定义不画);别的提示照原话里的画法(有定义实线、没定义虚线) */
function featLine(it: HintItem): string {
  if (it.kind !== 'feature') return ''
  if (it.definition?.trim()) return 'ln-feat is-def'
  return hint.mode === 'trigger' ? '' : 'ln-feat is-nodef'
}
/** 提示的上下文:来源给的 pattern 等,加上这一行挂的 node */
const ctxOf = ({ pool: _pool, ...scope }: HintSource, line: DraftLine): HintCtx =>
  ({ ...scope, nodes: line.nodes.map(b => b.node) })
/** 选中了一段能标成特征的字时:那一行、选中的字与提示来源;别的时候为 null(下面两项共用) */
const markSel = computed(() => {
  const x = sel.value, src = props.hints
  const line = x ? props.lines[x.line] : null
  if (!x || !src || !line || x.s === x.e || !canMark(line.text, line.atoms ?? [], x.s, x.e)) return null
  return { line, src, word: line.text.slice(Math.min(x.s, x.e), Math.max(x.s, x.e)) }
})
/** 选中了一段能标成特征的字时看得见已有的(和它同名、它是以前的名字、名字被它包含的特征;工具行下面列出,标不标由用户);
 *  别的时候为空 */
const markSeen = computed<HintItem[]>(() => {
  const m = markSel.value
  return m ? seenOf(m.src.pool, ctxOf(m.src, m.line), m.word) : []
})
/** 选中的字是别的特征以前叫过的名字、还有主动引用写着它时:名字与处数(名字被再用的告知);否则 null */
const markReuse = computed(() => (markSel.value ? reuseOf(markSel.value.src.pool, markSel.value.word) : null))
/** 按光标所在的那一行与光标重新算提示列表(焦点不在原话里、组字中、选中了字、没有候选时收起)。 */
function refreshHint() {
  const src = props.hints
  const i = els.findIndex(el => !!el && el === document.activeElement)
  const el = i >= 0 ? els[i] : null
  const line = i >= 0 ? props.lines[i] : null
  if (!src || !el || !line || composing || el.selectionStart !== el.selectionEnd) { closeHint(); return }
  const caret = el.selectionStart
  const ctx = ctxOf(src, line)
  let items: HintItem[] = []
  let start = 0
  let mode: HintMode = 'node'
  if (line.text === '') items = nodeHints(src.pool, ctx)
  else if (typedAt?.line === i && typedAt.caret === caret) {
    // 打了触发字 `[` / `【`:一列列出全部特征(后面接着打的字拿来筛;都筛不中就收起)
    const t = triggerQuery(line.text, line.atoms ?? [], caret)
    if (t) {
      start = t.start
      mode = 'trigger'
      items = triggerHints(src.pool, ctx, t.q)
    } else {
      const q = hintQuery(line.text, line.atoms ?? [], caret)
      start = q.start
      mode = 'typed'
      items = typedHints(src.pool, ctx, props.ops.pickLine ? line.text : null, q.q)
    }
  }
  if (dismissed && (dismissed.line !== i || dismissed.start !== start)) dismissed = null
  if (dismissed || !items.length) { closeHint(); return }
  const was = hint.items[hint.active]?.key
  if (hint.line !== i) {
    const r = el.getBoundingClientRect()
    const need = (HINTS_MAX_H + 4) * zoomOf(el)
    hint.up = r.bottom + need > window.innerHeight && r.top > need
  }
  hint.line = i
  hint.start = start
  hint.mode = mode
  hint.items = items
  const ks = pickableAt(items)
  hint.active = ks.find(k => items[k].key === was) ?? ks[0] ?? -1
  if (!releaseEsc && props.holdEsc) releaseEsc = props.holdEsc('hints', () => { releaseEsc = null; dismissHint() })
}
/** 悬停:特征写释义、用过几处与最近用过的那一处的股票与日期;整行写用过几处、最近那一处、挑来是共享还是复制;
 *  看得见已有的那几条写为什么列出它、它不插入。只显示信息,点能挑的那几条就是挑它。 */
/** 特征右边那个数能点时的悬停:显示的是这一边的数,对照窗翻的是全部原话里的各处,写明有几处 */
const hintPlacesTip = (it: HintItem): Bi => bi(`click to open the 对照窗 of this 特征: all ${it.places} `
  + `place${it.places === 1 ? '' : 's'} whose own words have a 引用 of it (主动引用 or 自动匹配; feedback, blind marks and `
  + 'samples of every pattern); it is not put in',
  `点一下打开这个特征的对照窗：原话里引用了它的全部 ${it.places} 处（主动引用和自动匹配都算；所有 pattern 的 feedback、`
  + '盲看标记和 sample）；不把它放进来')
/** 特征用过几处(悬停):写在哪一边就写那一边的,样本一边拆成框、属性、样本原话 */
function featureUsedTip(it: HintItem): Bi {
  const n = it.count
  if (it.side === 'feedback') {
    return bi(`\nused at ${n} place${n === 1 ? '' : 's'} in feedback words (feedback and blind marks of every pattern)`,
              `\nfeedback 原话里用过 ${n} 处（所有 pattern 的 feedback 和盲看标记）`)
  }
  if (it.side === 'sample') {
    const box = it.box ?? 0, attr = it.attr ?? 0, words = n - box - attr
    return bi(`\nused ${n} time${n === 1 ? '' : 's'} in boxes and sample words (boxes ${box}, attributes ${attr}, `
              + `sample words ${words}; all charts and patterns)`,
              `\n框和 sample 原话里用过 ${n} 次（框 ${box}、属性 ${attr}、sample 原话 ${words} 处；全部图、全部 pattern）`)
  }
  return bi(`\nused at ${n} place${n === 1 ? '' : 's'}`, `\n用过 ${n} 处`)
}
const HINT_FEATURE = bi('feature: ', 'feature：')
const HINT_NO_DEF = bi('no 定义 yet', '还没有定义')
/** 写着旧名的主动引用的悬停(旧名、现在的名字都是用户起的字) */
const formerTip = (old: string, now: string): Bi => bi(`old name: these words are an earlier name of this 特征 (${old}); it is `
  + `now called ${now}, and they count as it. to current on its group in the feedback page, or on the features page, changes `
  + 'them to the current name',
  `旧名：这几个字是这个特征以前的名字（${old}）；它现在叫 ${now}，这几个字照样算它。feedback 页它那一组、或 features 页上的 `
  + 'to current 能把它们换成现在的名字')
const HINT_PICK_FEATURE = bi('\nclick to put it here as a 主动引用 (marked by hand)', '\n点一下把它作为主动引用（亲手标的）放到这里')
const HINT_LINE_SHARED = bi('line: the whole line, shared with the places using it (each place keeps its own 行首)',
  'line：整行，和用着它的几处共享（行首各处各管各的）')
const HINT_LINE_COPIED = bi('line: the whole line, copied here (written in a positive sample, a blind review or another '
  + 'pattern: not shared)',
  'line：整行，复制到这里（写在 positive sample、盲看作答或别的 pattern 里：不共享）')
function hintTitle(it: HintItem): Bi {
  const gloss = it.kind === 'feature' ? biJoin([HINT_FEATURE, glossOf(it.definition) ?? HINT_NO_DEF]) : null
  if (it.seen) return biJoin([SEEN_KIND_TIP[it.seen], '\n', gloss!])
  const p = it.latest
  const at = p ? (p.start === p.end ? p.start : `${p.start} – ${p.end}`) : ''
  const where = p ? bi(`; latest ${p.symbol} ${at}`, `；最近一次 ${p.symbol} ${at}`) : null
  if (it.kind === 'feature') return biJoin([gloss!, featureUsedTip(it), where, HINT_PICK_FEATURE])
  const used = bi(`\nused at ${it.places} place${it.places === 1 ? '' : 's'}`, `\n用过 ${it.places} 处`)
  return biJoin([it.line?.share ? HINT_LINE_SHARED : HINT_LINE_COPIED, used, where])
}
/**
 * 挑一条:特征插成对它的主动引用(字是它的名字),替换正在打的那一段(话还空着时插在光标处;打了触发字时连触发字
 * 一起换);整行把这一行换成挑来的那一行(经 ops.pickLine,行首由装它的一方现取)。都经编辑器改、记一步撤销;挑完
 * 收起。看得见已有的那几条只是信息,点了不做事。
 */
function pickHint(it: HintItem) {
  if (it.seen) return
  const i = hint.line
  const el = els[i]
  const line = props.lines[i]
  if (!el || !line) return
  closeHint()
  typedAt = null
  if (it.kind === 'line') {
    if (!it.line || !props.ops.pickLine) return
    const n = it.text.length
    expectChange({ kind: 'edit', struct: [], caret: { line: i, s: n, e: n } })
    props.ops.pickLine(i, it.line)
    void focusLine(i)
    return
  }
  const caret = el.selectionStart
  const from = Math.min(hint.start, caret)
  const ins = it.text
  const d = ins.length - (caret - from)
  const atoms = (line.atoms ?? []).map(a => (a.s >= caret ? { s: a.s + d, e: a.e + d } : { ...a }))
  atoms.push({ s: from, e: from + ins.length })
  atoms.sort((a, b) => a.s - b.s)
  const exits = moveExits(line.exits ?? [], { start: from, remEnd: caret, ins })
  commitLine(i, el, { text: line.text.slice(0, from) + ins + line.text.slice(caret), atoms, exits, caret: from + ins.length })
  grow(i)
}
/** 提示开着时的 Enter(装它的一方在更早一站截下 Enter 时转过来):挑 ↑↓ 移到的那一条;没开着、或只列着看得见已有的
 *  (没有能挑的)返回 false,Enter 照常归装它的一方。 */
function takeEnter(): boolean {
  const it = hint.items[hint.active]
  if (hint.line < 0 || !it || it.seen) return false
  pickHint(it)
  return true
}


function onKey(i: number, e: KeyboardEvent) {
  if (isComposingKey(e)) return
  if (composing) onCompEnd(i)          // 没等到 compositionend 就来了不在组字的按键(取消组字的有的不发它):组字已经结束
  const mod = e.ctrlKey || e.metaKey
  if (mod && !e.altKey && (e.code === 'KeyZ' || e.key === 'z' || e.key === 'Z')) {
    e.preventDefault()
    if (e.shiftKey) doRedo(); else doUndo()
    return
  }
  if (mod && !e.altKey && !e.shiftKey && (e.code === 'KeyY' || e.key === 'y')) { e.preventDefault(); doRedo(); return }
  if (e.altKey && !mod && !e.shiftKey && e.code === 'KeyM') { e.preventDefault(); if (!props.single) mark(i); return }
  if (mod || e.altKey) return
  if (hint.line === i && hint.items.length) {
    // 提示开着:↑↓ 在能挑的那几条里移(到头绕回;只列着看得见已有的时不拦)、Enter 挑、Esc 收起(装它的一方接 Esc
    // 时由它的逐层退来收)
    const ks = pickableAt(hint.items)
    if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && ks.length) {
      e.preventDefault()
      const at = ks.indexOf(hint.active)
      hint.active = at < 0 ? ks[0] : ks[(at + (e.key === 'ArrowDown' ? 1 : ks.length - 1)) % ks.length]
      panelHover.value = null
      // 列表比框高(触发字列出的全部特征)时,移到的那一条滚进框里
      const box = (e.target as HTMLElement).parentElement
      void nextTick(() => box?.querySelector<HTMLElement>('.ln-hint.on')?.scrollIntoView?.({ block: 'nearest' }))
      return
    }
    if (e.key === 'Enter' && !e.shiftKey && takeEnter()) { e.preventDefault(); return }
    if (e.key === 'Escape' && !props.holdEsc) { e.preventDefault(); e.stopPropagation(); dismissHint(); return }
  }
  // def 打开的面板开着、装它的一方不接 Esc 时:Esc 关面板(提示列表开着时先收列表)
  if (e.key === 'Escape' && !props.holdEsc && defWord.value !== null) { e.preventDefault(); e.stopPropagation(); closeDef(); return }
  const el = e.target as HTMLTextAreaElement
  const s = el.selectionStart, t = el.selectionEnd, n = el.value.length
  const atoms = atomsOf(i)
  if (e.key === 'Enter' && e.shiftKey) {
    e.preventDefault()
    if (props.single) return
    let at = s
    if (s !== t) {
      // 先删掉选中的(选区已吸到原子边上,碰到的原子整个删)
      const line = props.lines[i]
      const ed: Edit = { start: s, remEnd: t, ins: '' }
      const moved = applyEdit(atoms, ed)
      const r = removeRanges(line.text.slice(0, s) + line.text.slice(t), moved.atoms, moved.cuts, s, moveExits(exitsOf(i), ed))
      at = r.caret
      props.ops.setText(i, r.text, r.atoms, r.exits)
    }
    expectChange({ kind: 'edit', struct: [{ kind: 'split', i }], caret: { line: i + 1, s: 0, e: 0 } })
    props.ops.split(i, at)
    void focusLine(i + 1, 0)
  } else if (e.key === 'Backspace' && s === t && atomEndingAt(atoms, s)) {
    e.preventDefault()
    dropAtom(i, atomEndingAt(atoms, s)!)
  } else if (e.key === 'Delete' && s === t && atomStartingAt(atoms, s)) {
    e.preventDefault()
    dropAtom(i, atomStartingAt(atoms, s)!)
  } else if (e.key === 'Backspace' && s === 0 && t === 0 && i > 0) {
    const caret = props.lines[i - 1]?.text.length ?? 0
    expectChange({ kind: 'edit', struct: [{ kind: 'merge', i }], caret: { line: i - 1, s: caret, e: caret } })
    const at = props.ops.mergeUp(i)
    if (at !== null) { e.preventDefault(); void focusLine(i - 1, at) } else pending = null
  } else if (e.key === 'Delete' && s === n && t === n && i < props.lines.length - 1) {
    expectChange({ kind: 'edit', struct: [{ kind: 'merge', i: i + 1 }], caret: { line: i, s: n, e: n } })
    const at = props.ops.mergeUp(i + 1)
    if (at !== null) { e.preventDefault(); void focusLine(i, at) } else pending = null
  } else if (e.key === 'ArrowUp' && !e.shiftKey && s === 0 && t === 0 && i > 0) {
    e.preventDefault()
    void focusLine(i - 1)
  } else if (e.key === 'ArrowDown' && !e.shiftKey && s === n && t === n && i < props.lines.length - 1) {
    e.preventDefault()
    void focusLine(i + 1, 0)
  } else if (e.key === 'ArrowRight' && !e.shiftKey && s === t && atomStartingAt(atoms, s)) {
    e.preventDefault()                                     // 一下跨过原子
    const a = atomStartingAt(atoms, s)!
    el.setSelectionRange(a.e, a.e)
  } else if (e.key === 'ArrowLeft' && !e.shiftKey && s === t && atomEndingAt(atoms, s)) {
    e.preventDefault()
    const a = atomEndingAt(atoms, s)!
    el.setSelectionRange(a.s, a.s)
  } else if (e.key === 'ArrowRight' || e.key === 'End') arrowDir = 1
  else if (e.key === 'ArrowLeft' || e.key === 'Home') arrowDir = -1
}

onMounted(() => {
  growAll()
  document.addEventListener('selectionchange', onSelChange)
  window.addEventListener('mouseup', onMouseUp)
  window.addEventListener('mousemove', onWinMove, true)
  window.addEventListener('scroll', onLayoutShift, true)
  window.addEventListener('resize', onResize)
})
onBeforeUnmount(() => {
  document.removeEventListener('selectionchange', onSelChange)
  window.removeEventListener('mouseup', onMouseUp)
  window.removeEventListener('mousemove', onWinMove, true)
  window.removeEventListener('scroll', onLayoutShift, true)
  window.removeEventListener('resize', onResize)
  closeHint()
  closeDef()
})

defineExpose({ focusLine, growAll, takeEnter, dropDef })
</script>

<style scoped>
.ln-list { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.ln { display: flex; align-items: flex-start; gap: 4px; min-width: 0; }
.ln-no { padding-top: 3px; min-width: 1.4em; text-align: right; }
.ln-body { flex: 1; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.ln-head { gap: 3px; }
/* 行首的块:表单式小块,等宽黑字、白底细框(不靠颜色) */
.ln-block {
  display: inline-flex; align-items: center; gap: 4px; padding: 0 4px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: help;
}
/* 一头的日期:能取得焦点的小块;拨过的加粗,取得焦点时黑框(不靠颜色) */
.ln-dates { display: inline-flex; align-items: center; gap: 1px; }
.ln-date { padding: 0 1px; border-radius: 2px; outline: none; }
.ln-date[tabindex="0"] { cursor: ns-resize; }
.ln-date:focus { box-shadow: 0 0 0 1.5px var(--ink); }
/* 状态类名带前缀:裸的 app 会撞上页面根的 .app 布局 */
.ln-date.is-moved { font-weight: 700; }
.ln-agree { margin-left: 3px; font-size: 0.85em; text-decoration: underline; }
/* ×n / deny / add / 补认的日期:白底细框小按钮;点上的加粗、框加粗(不靠颜色),等你拖一段时虚线框 */
.ln-ctl {
  padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; color: var(--ink);
  font: inherit; cursor: pointer;
}
.ln-ctl.on { font-weight: 700; border: 1.5px solid var(--ink); }
.ln-ctl.waiting { border: 1.5px dashed var(--ink); }
/* 否认着:日期划掉 */
.ln-dates.is-denied { text-decoration: line-through; }
/* app:日期是 app 切的;old:见到的段是写反馈那一版存下的,或当前 app 已经不这样切 */
.ln-src { font-size: 0.85em; cursor: help; }
.ln-old { font-size: 0.85em; text-decoration: underline dotted; cursor: help; }
/* ≠app:和 app 现在的切法不同,白底黑框的小标签(悬停写差几根) */
.ln-tag { padding: 0 3px; border: 1.5px solid var(--ink); border-radius: 3px; background: #fff; cursor: help; }
/* 原话:宽度占满这一格(不随文字变宽),高度由脚本随内容调,到上限后滚动 */
.ln-text {
  display: block; box-sizing: border-box; width: 100%; resize: none; overflow-y: auto;
  min-height: 0; white-space: pre-wrap; overflow-wrap: anywhere;
}
.ln.cur .ln-text { border-color: var(--ink); }
/* 原话的两层:高亮层垫在下面(白底、透明的字、原子的灰底),文本区叠在上面(透明底、黑字);两层共用 .ann-area
   与 .ln-text 的字体、内边距、边框宽与折行,高亮层的边框透明、不接鼠标、只跟着文本区滚 */
.ln-ed { position: relative; min-width: 0; }
.ln-ed .ln-hl {
  position: absolute; inset: 0; overflow: hidden; color: transparent; border-color: transparent;
  pointer-events: none; user-select: none;
  letter-spacing: normal; word-spacing: normal; text-transform: none; text-indent: 0; text-align: start;
}
.ln-in { position: relative; background: transparent; }
/* 原子:中灰底加深色细框,左边一道深色竖条分开相邻的两个原子;不加粗、不换字体、不加边距(会和字错开) */
.ln-atom { background: #d6d6d6; border-radius: 2px; box-shadow: 0 0 0 1px #555, inset 2px 0 0 #555; }
.ln-tools { justify-content: flex-end; }
/* 特征名:字底下一道黑线——有定义的实线,还没写定义的虚线(靠线形认,不靠颜色;高亮层里的字是透明的,线色另给) */
.ln-feat { text-decoration-line: underline; text-decoration-color: var(--ink); text-decoration-thickness: 1.5px; text-underline-offset: 3px; }
.ln-feat.is-def { text-decoration-style: solid; }
.ln-feat.is-nodef { text-decoration-style: dashed; }
/* 原子里的特征名:线会和原子的下边框叠在一起看不出,所以这几个字换成白底(灰底上开一个白窗)、线往上提;
   正好在原子开头时补回原子左边那道深色竖条(白底会盖住它) */
.ln-atom .ln-feat { background: #fff; text-underline-offset: 1px; }
.ln-atom .ln-feat.is-head { box-shadow: inset 2px 0 0 #555; }
/* 写着旧名的主动引用:原子的框换成虚线框(左边深色竖条照留)。不再动字底下的线——线型已经在说有没有定义、别的股票的
   日期是波浪线,原子框里也没地方再画一种线;框的上边空着,虚线一眼看得出(不靠颜色) */
/* 亲手标旧名的二选一:use、new 两个按钮放不下时一起换行 */
.ln-former-acts { display: inline-flex; gap: 4px; }
.ln-atom.is-former { box-shadow: inset 2px 0 0 #555; outline: 1px dashed var(--ink); outline-offset: 0; }
/* 退出:字中间一道黑横线(和否认的日期划掉同一种画法;不靠颜色,高亮层里的字是透明的,线色另给);不加底色、不加边距
   (会和字错开)。和特征名的下划线(实线、虚线)、别的股票的日期(波浪线)、原子(灰底)都分得开 */
.ln-exit { text-decoration-line: line-through; text-decoration-color: var(--ink); text-decoration-thickness: 1.5px; }
/* 别的股票的日期:高亮层里的字是透明的,只画一道黑色波浪下划线(不靠颜色) */
.ln-date-mark { text-decoration: underline wavy var(--ink); text-decoration-thickness: 1.5px; text-underline-offset: 3px; }
.ln-foreign { gap: 4px; }
/* 提示列表:浮在这一行下面,白底黑框;↑↓ 移到的那一条黑框加左侧黑条(靠框认,不靠颜色) */
.ln-hints {
  position: absolute; left: 0; right: 0; top: 100%; z-index: 3; margin-top: 2px; max-height: v-bind(HINTS_MAX_CSS); overflow-y: auto;
  background: #fff; border: 1px solid var(--ink); border-radius: 3px; box-shadow: 0 2px 6px rgba(0, 0, 0, 0.18);
}
.ln-hints.up { top: auto; bottom: 100%; margin: 0 0 2px; }
.ln-hint { display: flex; align-items: center; gap: 6px; padding: 2px 6px 2px 8px; cursor: pointer; }
.ln-hint:hover { outline: 1px dashed var(--ink); outline-offset: -1px; }
.ln-hint.on { outline: 1.5px solid var(--ink); outline-offset: -1.5px; box-shadow: inset 4px 0 0 var(--ink); }
/* 定义面板显示的那一条(鼠标移到的,不是 ↑↓ 移到的):同悬停,黑虚线框 */
.ln-hint.shown { outline: 1px dashed var(--ink); outline-offset: -1px; }
.ln-hint-kind { min-width: 5.6em; }
/* 看得见已有的:只是信息,点不了、↑↓ 不移到;和下面能挑的那几条隔一道线;窄的时候两个数折到下一行、名字不挤 */
.ln-hint.seen { cursor: default; flex-wrap: wrap; }
.ln-hint.seen .ln-hint-text { flex-shrink: 0; }
.ln-hint.seen:hover { outline: none; }
.ln-hint.seen + .ln-hint:not(.seen) { border-top: 1px solid var(--line-strong); }
.ln-hint-text {
  min-width: 0; overflow-wrap: anywhere;
  display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden;
}
.ln-hint-text b { font-weight: 700; }
/* 触发字列出的全部特征:每条一行,名字放不下截断(定义在旁边的定义面板里) */
.ln-hints.browse .ln-hint-text { display: block; white-space: nowrap; text-overflow: ellipsis; }
.ln-hint-places { white-space: nowrap; }
/* 能点的处数(打开对照窗):白底细框的小按钮,和这一条别处(点了是挑)分得开 */
.ln-hint-peek { padding: 0 4px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer; }
.ln-hint-peek:hover { border-color: var(--ink); }
</style>
