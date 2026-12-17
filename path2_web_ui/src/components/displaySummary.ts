/**
 * 图头 `display` 按钮上常显的显示设置摘要(按钮与弹层见 DisplaySettings.vue)。依次是:
 * - peaks:开着时写,它的状态 loading / load_failed / empty 跟在后面;
 * - 当前显示档位:这种看法下档位用得上时(annotate 不画 app 的输出,用不上);
 * - nodes k/n:藏了 node 时(看得见 k 个、一共 n 个;同样只在用得上时)。
 *
 * 摘要分成两段:head 是 peaks 及其状态,永远不截;tail 是其余各项,按上面的先后排,放不下时由按钮的样式从后往前
 * 截成省略号(先截 nodes,再截档位)。完整的摘要进悬停。peaks 不截:它默认关、换股票自动关,是为了防参照层常开、
 * 把眼睛往算出来的东西上带;它开着时外面必须一眼看得出。
 */
import type { Level } from '../types'
import type { PeaksStatus } from '../stores/refLayers'
import { bi, type Bi } from '../i18n/tipText'

export interface DisplayState {
  peaks: boolean
  peaksStatus: PeaksStatus | null
  /** 当前显示档位;这种看法下用不上时为 null */
  level: Level | null
  /** 看得见几个 node、一共几个;这种看法下用不上(或没有 node)时为 null */
  nodes: { shown: number; total: number } | null
}

export interface DisplaySummary {
  /** 永远不截的一段:peaks 及其状态;peaks 关着时为空串 */
  head: string
  /** 放不下时从后往前截的一段:档位、nodes k/n;head 不空时以「· 」开头接在它后面 */
  tail: string
  /** 悬停:完整的摘要与这个按钮做什么 */
  tip: Bi
}

const SEP = ' · '

export function displaySummary(s: DisplayState): DisplaySummary {
  const head = s.peaks ? (s.peaksStatus ? `peaks ${s.peaksStatus}` : 'peaks') : ''
  const rest: string[] = []
  if (s.level) rest.push(s.level)
  if (s.nodes && s.nodes.shown < s.nodes.total) rest.push(`nodes ${s.nodes.shown}/${s.nodes.total}`)
  const tail = rest.length ? (head ? '· ' : '') + rest.join(SEP) : ''
  const full = [head, ...rest].filter(Boolean).join(SEP)
  const tip = full
    ? bi(`display: ${full}. Click to open the display settings; click again or press Esc to close`,
         `display：${full}。点开显示设置；再点一下或按 Esc 关上`)
    : bi('display: click to open the display settings; click again or press Esc to close',
         'display：点开显示设置；再点一下或按 Esc 关上')
  return { head, tail, tip }
}
