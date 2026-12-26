/**
 * 「这是什么、怎么来的、和谁对应」的悬停说明:标注页上各样东西(特征、框、sample、node、事件、hit)各是谁建的、怎么建的,
 * 彼此怎么对应。右栏框页、样本页的字段名,副图的行名都从这里取,同一层关系在两头各说一遍、说法一致。
 *
 * 固定三行(originTip):what 是什么 / origin 怎么来的(从怎么建出来讲起,再讲怎么赋值;skill 写的要说明是取他的原话改写,
 * 还是 app 对着 K 线算的)/ link 和谁对应(class 与实例:特征与框、node 与事件、pattern 与 sample 和 hit)。
 * 原有的操作说明接在三行后面(more)。各行用 \n 分开;ECharts 的悬停框由 render/rowTip.ts 换成 <br>。
 */
import { bi, biJoin, type Bi } from './tipText'

const WHAT = bi('what: ', '是什么：')
const ORIGIN = bi('origin: ', '怎么来的：')
const LINK = bi('link: ', '对应：')

export function originTip(what: Bi, origin: Bi, link: Bi, more: Bi | null = null): Bi {
  return biJoin([biJoin([WHAT, what]), biJoin([ORIGIN, origin]), biJoin([LINK, link]), more], '\n')
}

// ── 右栏框页 ──

export const FEATURE_ORIGIN = originTip(
  bi('the 特征 this box marks', '这个框标的特征'),
  bi('you made it: after drawing a box, type a new name or pick an existing one; the features page and a note can make one too. '
     + 'The skill can add one only if you press approve',
     '你建的：画完框打一个新名字，或选一个已有的；在 features 页、note 里也能建。skill 要代建，得你点 approve'),
  bi('a 特征 is a class; this box is one instance of it', '特征是 class，这个框是它的一个实例'))

/** 定义那一格:框页、features 页、定义面板共用,操作说明(定义的锁)接在后面 */
export const definitionOrigin = (more: Bi): Bi => originTip(
  bi('what counts as this 特征 and what does not', '这个特征什么算、什么不算'),
  bi('you write it here; or the skill drafts it from your own words and it goes in only after you press approve (those lines '
     + 'are then marked drafted, only to show where they came from)',
     '你在这一格写；或 skill 照你的原话起草，你点 approve 才写进来（之后那几行标 drafted，只记来历）'),
  bi('belongs to the 特征 (the class): all boxes with this name share it', '跟着特征（class）走，同名的框共用一份'),
  more)

export const attrsOrigin = (more: Bi): Bi => originTip(
  bi('whether this box has each thing listed below (each is itself a 特征)', '这个框上有没有下面这几样（每样自己也是一个特征）'),
  bi('you added them: type a name on any box with the same name and press + attr, and every such box lists it. Then you press '
     + 'true / false on each box; not pressed = null. One with ∪ comes from a smaller box you drew inside such a box: one on a '
     + 'single stock is enough for every such box on every stock to list it. It has no true button (a true you pressed before is still shown, until you click it off): if this box has it, draw it inside',
     '你加的：在任一同名的框上打名字、点 + attr，同名的框就都列出它；再由你在每个框上点 true / false，没点是 null。'
     + '带 ∪ 的来自你在同名的框里画的小框：只要一只股票上有一个，所有股票上同名的框就都列出它。它没有 true 按钮（以前点过的 true 还显示着，点掉就没了）：有，就在这个框里面画出来'),
  bi('what is listed goes with the 特征 of this box (class); what you pressed belongs to this box only (instance)',
     '列哪几样，跟着这个框的特征（class）走；点了什么，只属于这个框（实例）'),
  more)

/**
 * attrs 里「∪ 词」一行的 ∪(开口向上:别的框在这个框里面;parent 一行的 ∩ 开口向下:这个框在别的框里面)。kid:那个词;parent:这个框标的特征;symbols:哪几只股票上有 kid 的框属于 parent 的框(annotate/model.ts 的
 * kidWordsOf)。源头是实例(那几只股票上的框),泛化到 class 的只是「列出这一行」;有没有,每个框各判各的。
 */
export function kidOrigin(kid: string, parent: string, symbols: readonly string[]): Bi {
  const few = symbols.slice(0, 3), more = symbols.length - few.length
  const one = symbols.length === 1
  return originTip(
    bi(`∪: whether a “${kid}” box belongs to this box (∩ in the parent row is the other way round: which box this one belongs to)`,
       `∪：有没有「${kid}」的框属于这个框（parent 那行的 ∩ 反过来，是这个框属于谁）`),
    bi(`from an instance: on ${few.join(', ')}${more ? ` and ${more} more` : ''} a “${kid}” box belongs to a “${parent}” box `
       + '(its dates lie entirely inside, or you clicked ∩ on in its parent row to attach it). '
       + `Generalized to the 特征 (class): the “${parent}” boxes on every stock list this row, which does not mean they have one`,
       `源自实例：${few.join('、')}${more ? ` 等 ${symbols.length} 只股票` : ' '}上有「${kid}」的框属于「${parent}」的框`
       + '（日期整个落在它里面，或你在它的 parent 里点亮 ∩ 挂上的）。'
       + `泛化到特征（class）：所有股票上「${parent}」的框都列出这一行，不表示它们已经有`),
    bi('each box (instance) has its own value; judging it here changes no other box',
       '有没有，每个框（实例）各判各的，在这里判不改别的框'),
    biJoin([
      bi(`has: draw a “${kid}” box inside this box, and it turns true; if it does not, the new box went to another box: select the new box and, in its parent row, click ∩ on for the present box · `
         + 'lacks: press false · null: not judged yet',
         `有：在这个框里面画一个「${kid}」的框，变成 true；没变，是新画的归了别的框：选中新画的，在它的 parent 里点亮现在这个框的 ∩ · `
         + '没有：点 false · null：还没判'),
      bi(`to remove ∪: not here; on ${one ? few[0] : 'those stocks'}, select each such “${kid}” box and click ∩ off in its parent row (or delete it), and ∪ leaves every box; `
         + 'if any of these boxes has true / false pressed, only ∪ goes: the row stays on all of them as an ordinary attribute',
         `去掉 ∪：这里点不了；到${one ? ` ${few[0]} ` : '那几只股票'}上把这样的「${kid}」框逐个选中，在它的 parent 里点灭 ∩（或删掉它），所有框上的 ∪ 就都没了；`
         + '同名的框里有一个点过 true / false 的，就只去掉 ∪，这一行还留在所有框上，当普通属性'),
    ], '\n'))
}

/** 框页 node 一行,这个特征由一条 where 认时 */
export const BOX_WHERE_ORIGIN = originTip(
  bi('the part of the app your 特征 is about, and the where that checks it (from the mapping)',
     '你的特征说的是 app 的哪一段，和查它的那条 where（取自 mapping）'),
  bi('decided by the skill when writing the app, following your 定义 and samples. The line on gray is also by the skill: your own '
     + 'words, or what the where checks now',
     'skill 写 app 时照你的定义和 sample 定的。灰底那句也是 skill 写的：取你的原话，或描述这条 where 现在查什么'),
  bi('the node finds that part; your 特征 is a condition on it. An 事件 that fails it still belongs to the node, but the app does not buy on it',
     'node 找的是那一段，你的特征是对它的要求；没过的也还是这个 node 的事件，只是 app 不靠它买'))
export const BOX_NODE_ORIGIN = originTip(
  bi('the part of the app that recognizes this 特征 (from the mapping)', 'app 里认这个特征的那一部分（取自 mapping）'),
  bi('the skill made it when writing the app: it split the shape into parts following your 定义 and samples, then decided which '
     + 'node recognizes which 特征. The line on gray is also by the skill: your own words, or what the app does now',
     'skill 写 app 时建的：照你的定义和 sample 把走势拆成几段，再定哪个特征由哪个 node 认。'
     + '灰底那句也是 skill 写的：取你的原话，或描述 app 现在的做法'),
  bi('a node is a class; its instances are 事件, the marks in its row of the 副图. Your 特征 pairs with a node, your box with an 事件',
     'node 是 class，它的实例是事件，即副图上它那一行的记号。你的特征对 node，你的框对事件'))

export const memberOfOrigin = (more: Bi): Bi => originTip(
  bi('the samples that take this box as evidence', '收了这个框当依据的 sample'),
  bi('the page adds boxes near the sample date by itself, except one that ends on the day of another sample; you click to add or remove',
     '离 sample date 近的框，页面自动收进，正好画到另一个 sample 那天为止的除外；你点一下加进或移出'),
  bi('one box can be evidence for several samples; it must end on or before the sample date',
     '一个框可以给几个 sample 当依据；它要在 sample date 当天或之前结束'),
  more)

export const parentOrigin = (more: Bi): Bi => originTip(
  bi('which box this one belongs to', '这个框属于哪个框'),
  bi('the page picks the shortest box that contains it; you click ∩ to change that', '页面按日期先定：属于包住它的最短那个框；你点 ∩ 可改'),
  bi('between two boxes (instance and instance): the outer box then shows this 特征 as true in its attrs',
     '框和框（实例和实例）之间的关系；属于哪个框，那个框的 attrs 里这个特征就是 true'),
  more)

export const BOX_NOTE_ORIGIN = originTip(
  bi('anything to add about this box', '对这个框的补充'),
  bi('you write it, saved when you leave the field; the skill never writes it', '你写的，离开这一格就存；skill 不写'),
  bi('belongs to this box only (instance); why to buy or not goes in the note of the sample',
     '只属于这个框（实例）；为什么该买、不该买，写在 sample 的 note 里'))

// ── 右栏样本页 ──

export const sampleOrigin = (more: Bi | null): Bi => originTip(
  bi('a sample: your judgment on this day (its sample date)', '一个 sample：你对这一天（sample date）的判断'),
  bi('you placed it: turn on point, then click a bar; the skill never places or changes one',
     '你放的：点亮 point，再点一根 K 线；skill 不放也不改'),
  bi('your sample pairs with a hit of the app', '你的 sample 对 app 的 hit'),
  more)

export const SAMPLE_PATTERN_ORIGIN = originTip(
  bi('the pattern this sample belongs to', '这个 sample 归属的 pattern'),
  bi('you made the pattern (+ new in the list); a new sample takes the one chosen in the page header, and you can change it here',
     'pattern 是你建的（下拉里的 + new）；放 sample 时自动用页头选着的那个，在这里可改'),
  bi('a pattern is a class: a sample is an instance you marked, a hit is an instance the app found',
     'pattern 是 class；sample 是你标的实例，hit 是 app 找到的实例'))

export const judgmentOrigin = (more: Bi): Bi => originTip(
  bi('whether to buy on this day', '这一天该不该买'),
  bi('pos when placed; you press neg to change it. The skill never changes it', '放下时是 pos，你点 neg 改；skill 不改'),
  bi('pos: the app should buy here, neg: it should not; compare marks ✓ or ✗ for whether it did as you judged, and the skill '
     + 'changes the app to follow you',
     'pos 是 app 该买，neg 是不该买；compare 下 ✓ / ✗ 写它照没照做，skill 照它改 app'),
  more)

export const membersOrigin = (more: Bi): Bi => originTip(
  bi('the evidence for this judgment (member boxes)', '这次判断的依据（member box）'),
  bi('you drew the boxes; the page adds those near the sample date that do not cross it, except one that ends on the day of another '
     + 'sample; you add or remove the rest',
     '框是你画的；离 sample date 近、又没跨过它的，页面自动收进，正好画到另一个 sample 那天为止的除外；其余由你加进或移出'),
  bi('boxes are for the skill to read when it writes the app; the app itself finds buy points from the bars only, never from boxes',
     '框是给 skill 写 app 时看的；app 自己算 buy point 只看 K 线，不读框'),
  more)

export const sampleNodesOrigin = (more: Bi): Bi => originTip(
  bi('which part of the app this line of the note is about', 'note 的这一行说的是 app 的哪一段'),
  bi('the skill made the nodes when writing the app; you click one to put it on the line', 'node 是 skill 写 app 时建的；你点一个，挂到这一行'),
  bi('a node is a class; what you put on the line is its 事件 at this place (instance)', 'node 是 class；挂上的是它在这一处的事件（实例）'),
  more)

export const sampleNoteOrigin = (more: Bi): Bi => originTip(
  bi('why you judged it this way', '你为什么这样判断'),
  bi('you write it, in your own words; the skill never writes it, and reads it when the next round starts',
     '你用自己的话写；skill 不写，下一轮开始时读它'),
  bi('belongs to this sample only', '只属于这个 sample'),
  more)

// ── 样本页的 diagnose:全是 app 算出来的 ──

const COMPUTED = bi('the app computed it from the bars', 'app 对着 K 线算出来的')

export const matchOrigin = (more: Bi): Bi => originTip(
  bi('whether the app buys near this sample date', 'app 在这个 sample date 附近买没买'),
  bi('the app computes its buy points from the bars, and the page compares them with your sample date',
     'app 对着 K 线算出 buy point，页面拿它和你的 sample date 比'),
  bi('a hit of the app against your sample', 'app 的 hit 对你的 sample'),
  more)

export const diagnoseNodeOrigin = (more: Bi): Bi => originTip(
  bi('the node of the app that the two groups below are about: its 事件 in a hit, and those in none', '下面两组说的都是 app 的这个 node：它成了 hit 的事件，和没成 hit 的'),
  bi('the skill made the node when writing the app; the 事件 are computed by the app from the bars',
     'node 是 skill 写 app 时建的；事件是 app 对着 K 线算出来的'),
  bi('a node is a class, an 事件 is one instance of it', 'node 是 class，事件是它的实例'),
  more)

export const hitsOrigin = (more: Bi): Bi => originTip(
  bi('the hits present on the sample date', 'sample date 那天在场的 hit'), COMPUTED,
  bi('a hit of the app pairs with your sample', 'app 的 hit 对你的 sample'), more)

export const notInHitOrigin = (more: Bi): Bi => originTip(
  bi('事件 present on the sample date that made no hit', 'sample date 那天在场、但没成 hit 的事件'), COMPUTED,
  bi('an 事件 is an instance of its node', '事件是它那个 node 的实例'), more)

// ── 副图的行名 ──

const LANE_ORIGIN = bi('you drew every box in this row', '这一行的框都是你画的')

/** 特征轨的行名。parent:子框轨(「缩量 ⊂ 横盘」);node / unmapped:compare 下行名后面写的那一样;where:认它的是 node 上的
 *  一条 where,不是 node 本身 */
export function featureLaneTip(o: { unnamed?: boolean; parent?: boolean; node?: string | null; where?: boolean; unmapped?: boolean }): Bi {
  if (o.unnamed) {
    return originTip(bi('boxes with no name yet', '还没起名的框'), LANE_ORIGIN,
                     bi('once named, a box becomes an instance of that 特征', '起了名，就成了那个特征的实例'))
  }
  return originTip(
    bi('one of your 特征 and its boxes', '你的一个特征，和它的框'), LANE_ORIGIN,
    bi('the row name is a class; each box in the row is one instance of it', '行名是 class，这一行的每个框是它的一个实例'),
    biNonEmpty([
      o.parent ? bi('A ⊂ B: the boxes of A in this row belong to boxes of B', 'A ⊂ B：这一行的框是 A，属于 B 的框') : null,
      o.node && o.where ? biJoin(['→ ', o.node, bi(' where: this 特征 is a condition on that part, recognized by a where of the app; '
                                                  + 'the skill decided it', ' where：这个特征是对这一段的要求，app 用一条 where 认它，由 skill 定')]) : null,
      o.node && !o.where ? biJoin(['→ ', o.node, bi(': the node of the app that recognizes this 特征; the skill decided it',
                                        '：app 里认这个特征的 node，由 skill 定')]) : null,
      o.unmapped ? bi('unmapped: no part of the app recognizes this 特征 yet', 'unmapped：app 还没有哪一部分认这个特征') : null,
    ]))
}

/** 由 where 认的特征:它是对这一段的要求。只说 app 怎么查、没过会怎样,不说「没做到就不买」:where 查的可能比他说的窄。 */
export function whereNote(ids: string): Bi {
  const by = ids ? ` (${ids})` : '', byZh = ids ? `（${ids}）` : ''
  return bi(`on gray after where: a 特征 of yours that this part must have (several are separated by /). The app checks it with a where${by}; `
            + 'an 事件 that fails it still belongs to this node, but the app does not buy on it',
            `where 后面灰底的字：你的这个特征是对这一段的要求（几个用 / 隔开）。app 用 where${byZh}查它；没过的也还是这个 node 的事件，`
            + '只是 app 不靠它买')
}

/** app 的 node 行(band)的行名。feature:行名后跟着这个 node 就是的那个特征;whereIds:where 后面跟着对这一段的要求,认它的是这几条
 *  where(node.where 名;可能挂在别的 node 上;不知道是哪条时为空串);more:如 app_only 的说明 */
export function nodeRowTip(o: { feature?: boolean; whereIds?: string | null; more?: Bi | null }): Bi {
  return originTip(
    bi('a node of the app: one part of the shape, plus the conditions (where) it must pass', 'app 的一个 node：走势里的一段，加上它要满足的条件（where）'),
    bi('the skill made the node when writing the app, following your 定义 and samples; the marks in this row are 事件 the app '
       + 'computed from the bars',
       'node 是 skill 写 app 时照你的定义和 sample 建的；这一行的记号是事件，由 app 对着 K 线算出来'),
    bi('a node is a class; each mark in the row is an 事件, one instance of it. An 事件 that fails a condition still belongs to the '
       + 'node (drawn only at 显示档位 detected), but the app does not buy on it',
       'node 是 class，这一行的每个记号是一个事件，即它的实例。条件没过的事件也归它（显示档位 detected 下才画），只是 app 不靠它买'),
    biNonEmpty([
      o.feature ? bi('on gray: the 特征 of yours that this node looks for', '灰底的字：这个 node 找的就是你的这个特征') : null,
      o.whereIds != null ? whereNote(o.whereIds) : null,
      o.more ?? null,
    ]))
}

export const HITS_ROW_TIP = originTip(
  bi('the hits of the app; ▼ marks its buy points', 'app 的 hit；▼ 是它的 buy point'),
  bi('computed by the app from the bars: when the nodes each have an 事件 that passes, they make one hit',
     'app 对着 K 线算出来的：各个 node 都有合格的事件，就成一次 hit'),
  bi('a hit of the app pairs with your sample (▲ / △)', 'app 的 hit 对你的 sample（▲ / △）'))

/** 几行拼成一段;一行都没有为 null */
function biNonEmpty(lines: readonly (Bi | null)[]): Bi | null {
  const kept = lines.filter((x): x is Bi => x !== null)
  return kept.length ? biJoin(kept, '\n') : null
}
