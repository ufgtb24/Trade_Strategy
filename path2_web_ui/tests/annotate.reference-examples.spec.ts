// 三种反馈按基准 node 认「同一次形状」(并上用户对基准 node 的切法记录)、按用户的逐天判断(还算 / 不算)和正样本日
// (按不算算)定颜色:前端
// annotate/feedback.ts 的 feedbackHits(选中一条反馈时牵出的 hit,连同逐天判断与正样本日)、referenceSpans
// (新建整族反馈时存下的基准 event 起止)与 referenceSpansIn(新建一天、一段的反馈和拖边改起止时存下的)
// 逐例通过与后端 path2_web/annotation/match.py(feedback_hits)、path2_web/app_run.py(app_buys)共用的例子文件
// (唯一的事实来源,不另抄答案;后端那一半见 tests/path2_web/test_annotation_match.py)。状态只由后端判,前端不判,
// 这里只比收进来的 hit 与存下的起止;收进来的 hit 就是让它朱红或 unjudged 的那些,所以状态是 unmatched / lost 的
// 例子收进来的必为空、matched / unjudged 的必不空(两边对同一组数据给出同一档的前提)。
import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { feedbackHits, referenceSpans, referenceSpansIn } from '../src/annotate/feedback'
import type { EventDict, HitDict } from '../src/types'

const FILE = resolve(__dirname, '../../tests/path2_web/fixtures/reference_examples.json')
const doc = JSON.parse(readFileSync(FILE, 'utf8'))
const days: string[] = doc.days
const events = doc.analysis.events as EventDict[]
const hits = doc.analysis.hits as HitDict[]

describe('reference_examples.json:一条反馈收进来的 hit', () => {
  for (const c of doc.cases as any[]) {
    it(`${c.name}`, () => {
      const got = feedbackHits(hits, events, doc.end_node, days, c.feedback, c.declared, c.verdict ?? null,
                               c.pos_days ?? [], c.cuts ?? [])
        .map(h => h.hit_id)
      expect(got, c.why).toEqual(c.expect.hits)
      expect(got.length > 0, c.why).toBe(c.expect.status === 'matched' || c.expect.status === 'unjudged')
    })
  }
})

describe('reference_examples.json:新建整族反馈存下的基准 event 起止', () => {
  for (const f of doc.families as any[]) {
    it(`起点 ${f.start} 的那一族`, () => {
      const fam = hits.filter(h => h.start_idx === f.start)
      expect(fam.length).toBeGreaterThan(0)
      expect(referenceSpans(fam, events, doc.reference, days)).toEqual(f.spans)
    })
  }
})

describe('reference_examples.json:新建一天、一段的反馈存下的基准 event 起止', () => {
  for (const r of doc.ranges as any[]) {
    it(`${r.start}~${r.end}:${r.why}`, () => {
      expect(referenceSpansIn(hits, events, doc.end_node, days, r.start, r.end, doc.reference)).toEqual(r.spans)
    })
  }
})
