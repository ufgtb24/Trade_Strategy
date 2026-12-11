// 票 02 清点用的 Playwright reporter：不改测试代码，只记时间。
// 用法：PT02_TIMING_OUT=<文件> npx playwright test --reporter=<本文件绝对路径>,line
// 写 JSON 行：
//   begin     主进程起点（mainStart，按 process.uptime 倒推）、onBegin 时刻、配置的 worker 数、用例总数
//   testBegin 每次执行的开始：用例 id、文件、标题、workerIndex、parallelIndex、retry、startTime
//   step      hook 与 fixture 两类步骤（含 beforeAll/afterAll 起停临时后端、浏览器与页面 fixture）：开始、时长、层级
//   testEnd   每次执行的结束：状态、期望状态、duration、结束时刻、首条错误前 600 字
//   final     onEnd 时把每个用例的最终结果（outcome）和全部执行记录再列一遍：没跑到、被串行跳过的也在里面
//   end       onEnd 时刻与整体状态
// 只记标题与数字；错误信息截断，不含扫描或标注内容以外的东西（e2e 用的都是临时目录与测试数据）。
const fs = require('node:fs')
const path = require('node:path')

class TimingReporter {
  constructor() {
    this.out = process.env.PT02_TIMING_OUT
    if (!this.out) throw new Error('PT02_TIMING_OUT 未设')
    fs.mkdirSync(path.dirname(this.out), { recursive: true })
    this.fd = fs.openSync(this.out, 'w')
  }
  w(o) { fs.writeSync(this.fd, JSON.stringify(o) + '\n') }
  rel(t) { return path.relative(this.root, t.location.file) }
  onBegin(config, suite) {
    this.root = config.rootDir
    this.suite = suite
    this.w({ ev: 'begin', t: Date.now(), mainStart: Math.round(Date.now() - process.uptime() * 1000),
             workers: config.workers, tests: suite.allTests().length, pid: process.pid })
  }
  onTestBegin(test, result) {
    this.w({ ev: 'testBegin', id: test.id, file: this.rel(test), line: test.location.line,
             title: test.titlePath().slice(3).join(' › '), t: Date.now(), start: result.startTime.getTime(),
             worker: result.workerIndex, par: result.parallelIndex, retry: result.retry })
  }
  onStepEnd(test, result, step) {
    if (step.category !== 'hook' && step.category !== 'fixture') return
    let depth = 0
    for (let p = step.parent; p; p = p.parent) depth++
    this.w({ ev: 'step', id: test.id, cat: step.category, title: step.title, start: step.startTime.getTime(),
             dur: step.duration, depth, worker: result.workerIndex, err: step.error ? String(step.error.message || '').slice(0, 200) : undefined })
  }
  onTestEnd(test, result) {
    const e = result.errors?.[0]
    this.w({ ev: 'testEnd', id: test.id, file: this.rel(test), status: result.status, expected: test.expectedStatus,
             dur: result.duration, start: result.startTime.getTime(), t: Date.now(), worker: result.workerIndex,
             retry: result.retry, err: e ? String(e.message || e.value || '').replace(/\u001b\[[0-9;]*m/g, '').slice(0, 600) : undefined })
  }
  onEnd(res) {
    for (const t of this.suite.allTests()) {
      this.w({ ev: 'final', id: t.id, file: this.rel(t), line: t.location.line, title: t.titlePath().slice(3).join(' › '),
               outcome: t.outcome(), results: t.results.map(r => ({ status: r.status, dur: r.duration,
               start: r.startTime.getTime(), worker: r.workerIndex, retry: r.retry })) })
    }
    this.w({ ev: 'end', t: Date.now(), status: res.status, dur: res.duration, startTime: res.startTime.getTime() })
    fs.closeSync(this.fd)
  }
  printsToStdio() { return false }
}
module.exports = TimingReporter
