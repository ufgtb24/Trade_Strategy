/**
 * 副图 band 上的横杠(原子反馈 spec 第 2 节「图上」「拨」):你给一个 node 的段画成那个 node 的 band 顶上一条黑色带端头
 * 的横杠,说过的端头(拨过、认可)加粗;compare 里存下的各份切法记录一直画在各自 node 的 band 上,虚线、细一号,表示
 * 不在编辑。这里只算要画哪几条、各条长什么样,纯函数;画法在 render/cutBars.ts,拖端头的手势在
 * components/annotateGestures.ts,用哪一份草稿在 components/KlineChart.vue。
 *
 * 两种来源:
 * - headBars:正在编辑的那一份草稿(反馈面板、样本的 note、副图上起的切法记录,stores/lineDraft.ts)各行行首的块:
 *   有事件的块一条(见到的段为空的不画;`dates` 收起块上的日期只管面板上的显示,横杠照画)。起止照块上两头的样子:说过的那一头
 *   取说过的日子,没动的那一头取见到的段的外包络那一头(同「用户那段」,model.ts 的 cutSpan;开口那一头因此画到一族
 *   最远的那一段)。否认着的照见到的段画、带 `deny`;补认带了日期的另画一条、带 `add`。当前行(光标在哪一行)拨得动的块
 *   能拖端头(drag)。几行、几块画出来一模一样的只画一条(拖得动的那条留下);
 * - storedBars:这只股票、当前 app 存下的切法记录里,不在编辑的那几份(held 之外):虚线,起止照用户那段,说过的那一头
 *   加粗;否认照见到的段画、带 `deny`;补认带了日期的照日期画、带 `add`,不带日期的没有段、不画。
 * 只读 node 名与日期,不认任何具体走势。
 */
import { cutSpan, type AnnCut, type AnnLineNode } from './model'
import { hullOf, type HeadView } from './headCuts'

/** 一条横杠。 */
export interface CutBar {
  node: string
  start: string
  end: string
  /** 两头是不是说过(拨过或认可):端头加粗 */
  startStated: boolean
  endStated: boolean
  /** deny:否认着(这里根本不该有);add:补认的日期 */
  mark: 'deny' | 'add' | null
  /** 存下的、不在编辑的切法记录:虚线、细一号 */
  dashed: boolean
  /** 拖得动:当前行第 line 行第 block 块(point 为点事件 node,两头一起挪);拖不动为 null */
  drag: { line: number; block: number; point: boolean } | null
}

/** 一条横杠画出来的样子(拖不拖得动不算):两条一样的只画一条 */
const keyOf = (b: CutBar): string => [b.node, b.start, b.end, b.startStated, b.endStated, b.mark, b.dashed].join('|')

/**
 * 正在编辑的草稿各行行首的块 → 横杠(规则见模块说明)。lines、heads 按行、按块对齐(heads 是 stores/lineDraft.ts 的
 * heads);cur 是当前行。
 */
export function headBars(lines: readonly { nodes: readonly AnnLineNode[] }[], heads: readonly (readonly HeadView[])[],
                         cur: number): CutBar[] {
  const out: CutBar[] = []
  const put = (b: CutBar) => {
    const k = keyOf(b)
    const at = out.findIndex(x => keyOf(x) === k)
    if (at < 0) out.push(b)
    else if (b.drag && !out[at].drag) out[at] = b
  }
  lines.forEach((l, i) => l.nodes.forEach((blk, j) => {
    const h = heads[i]?.[j]
    if (!h) return
    const hull = hullOf(blk.seen)
    if (hull && h.start && h.end) {
      const denied = !!h.deny
      const s = h.start, e = h.point ? h.start : h.end
      const start = s.state === 'app' ? hull[0] : s.day ?? hull[0]
      const end = e.state === 'app' ? (h.point ? hull[0] : hull[1]) : e.day ?? hull[1]
      put({ node: blk.node, start, end, startStated: !denied && s.state !== 'app', endStated: !denied && e.state !== 'app',
            mark: denied ? 'deny' : null, dashed: false,
            drag: i === cur && h.dialable ? { line: i, block: j, point: h.point } : null })
    }
    if (h.add?.on && h.add.start && h.add.end) {
      put({ node: blk.node, start: h.add.start, end: h.add.end, startStated: false, endStated: false, mark: 'add', dashed: false,
            drag: null })
    }
  }))
  return out
}

/** 存下的切法记录里不在编辑的那几份(held 之外)→ 虚线横杠(规则见模块说明)。cuts 已按股票、app 筛好。 */
export function storedBars(cuts: readonly AnnCut[], held: ReadonlySet<string>): CutBar[] {
  return cuts.flatMap((c): CutBar[] => {
    if (held.has(c.id)) return []
    const sp = cutSpan(c)
    if (!sp || sp[0] > sp[1]) return []
    const plain = !c.deny && !c.add
    return [{ node: c.node, start: sp[0], end: sp[1], startStated: plain && c.start !== undefined,
              endStated: plain && c.end !== undefined, mark: c.deny ? 'deny' : c.add ? 'add' : null, dashed: true, drag: null }]
  })
}
