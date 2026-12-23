/**
 * 通知区小块的悬停(两版):小块上(NoticeArea.vue)和下拉里那一节的头一行(NoticeDetail.vue)用同一句。
 * 标注读不到的悬停是后端的原话(数据,rawTip),不在这里。
 */
import { computed, type ComputedRef } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useDirectLinkStore } from '../stores/directLinks'
import { bi, biJoin, type Bi } from '../i18n/tipText'
import type { ChipKind } from './noticeLayout'

export const SAVE_REJECTED_TIP = bi('save rejected: this change was not saved. Each reason names the box or sample it is about '
  + '(hover a reason for the full message); words that could not be put back where you wrote them are listed too; stays until ok',
                           'save rejected：这次改动没有保存。每条原因写出说的是哪个框、哪个 sample（悬停看原话）；写的字放不回原处的也列在这里；点 ok 才收起')
export const CONFLICT_TIP = bi('both machines changed the same object before syncing; the later change is in effect',
  '两台机器在同步前改了同一个对象；后改的那次生效')
export const SAME_NAME_TIP = bi('same_name: in these places words you marked by hand (主动引用) have the same name as a 特征 you '
  + 'already had, so they count as that 特征 (same name, same 特征). Nothing was changed; if they are not the same thing, '
  + 'take those places out with to text',
                                'same_name：这几处你亲手标的字（主动引用）和你已有的一个特征同名，所以算到了那个特征上（同名就是同一个'
  + '特征）。什么都没改；不是同一样东西的话，用 to text 把这几处退掉')
export const DORMANT_TIP = bi('dormant_drafts: Working Copy drafts left from an earlier session and never scanned; they are not '
  + 'in effect. restore puts one back, discard drops it; you can also keep one with Save As in the params drawer',
                              'dormant_drafts：上次会话遗留、还没扫描过的 Working Copy 草稿，没有生效。restore 装回，discard 丢掉；'
  + '也可以在参数抽屉里 Save As 存盘')

export const PAGE_TIP = bi('page outdated: the tool was changed after this page was opened; refresh the page to get the '
  + 'new version. If the browser asks first, something here is not saved yet: press Cancel and look for the box you left '
  + 'half-written',
                           'page outdated：这个页面打开以后，工具又换过新的；刷新页面就是新的。要是浏览器先问一句，就是还有东西没存：'
  + '点取消，回去找写到一半的那格')
export const OTHER_TIP = bi('other: another pattern has a round going (its name and the step it is at); the round and steps on '
  + 'the left are only about the current pattern. Click to list them; this does not switch pattern',
                            'other：别的 pattern 有轮在走（写它的名字和走到哪一步）；左边的 round 和各步只说当前 pattern。'
  + '点开列出来；不会切 pattern')

const URL_FORMS = bi('url forms: #symbol=<code>&date=<YYYY-MM-DD>, '
  + '#symbol=<code>&date=<YYYY-MM-DD>&pattern=<pattern>&mode=compare, or #sample=<sample id>',
                     '链接的写法：#symbol=<code>&date=<YYYY-MM-DD>，'
  + '#symbol=<code>&date=<YYYY-MM-DD>&pattern=<pattern>&mode=compare，或 #sample=<sample id>')
const FINGERPRINT_HEAD = bi('annotations were made on another training snapshot; the chart is shown as usual',
                            '标注是在另一份训练数据快照上做的；图照常显示')

const short = (s: string | null) => (s ? `${s.slice(0, 12)}…` : 'none')

/** 直达链接没跟成、数据指纹对不上这两种悬停要读眼下的状态;其余是固定的一句。 */
export function useNoticeTips(): { urlTip: ComputedRef<Bi | null>; fingerprintTip: ComputedRef<Bi | null>;
                                   chipTip: (kind: ChipKind) => Bi | null } {
  const ann = useAnnotationStore()
  const links = useDirectLinkStore()

  /** 直达链接没跟成时的悬停;raw 是链接里 # 后面的原文,按数据原样 */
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

  /** 指纹对不上的悬停:一句说明,下面是 local / recorded 两行键值(指纹与批数是数据;本机读不到的原因读后端的
   *  local_error_bi,老接口没有时按原话) */
  const fingerprintTip = computed<Bi | null>(() => {
    const f = ann.fingerprint
    if (!f) return null
    const rec = f.recorded.length
      ? biJoin(f.recorded.map(r => bi(`${short(r.fingerprint)} (${r.batches} batches)`, `${short(r.fingerprint)}（${r.batches} 批）`)), ', ')
      : 'none'
    const why = f.local_error ? biJoin([bi(' (', '（'), f.local_error_bi ?? f.local_error, bi(')', '）')]) : null
    return biJoin([FINGERPRINT_HEAD, `\nlocal: ${short(f.local)}`, why, '\nrecorded: ', rec])
  })

  function chipTip(kind: ChipKind): Bi | null {
    switch (kind) {
      case 'save': return SAVE_REJECTED_TIP
      case 'page': return PAGE_TIP
      case 'fingerprint': return fingerprintTip.value
      case 'conflict': return CONFLICT_TIP
      case 'same_name': return SAME_NAME_TIP
      case 'url': return urlTip.value
      case 'dormant_drafts': return DORMANT_TIP
      case 'other': return OTHER_TIP
      default: return null
    }
  }

  return { urlTip, fingerprintTip, chipTip }
}
