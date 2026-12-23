// 名字加定义的那一块(src/components/FeatureNameDef.vue;规格 `.scratch/feature-edit-complete/spec.md` 第二节,D8～D13),四处:
// - features 页:名字后面是 rename(悬停两版),✎ 只在定义上;点 rename 在名字下开改名的确认;
// - 框面板:rename 与 ⇄ 的悬停各说清自己改的是什么;⇄ 换特征不改任何特征的名字,rename 改的是特征在各处的名字;
// - 定义面板(原话里 def 打开的,renamable):页头有 rename,✎ 只管改定义;只读的、不 renamable 的没有;同名的有几条、早先存下
//   却没建上记录的(D6b)灰着,悬停说原因;还没有特征记录的说法只换草稿里的字(draft_only、existing);定义正写着时点
//   rename(D12b):定义先写给原来那个(还没有记录的这时建出),改的是它,定义跟着走、没有旧名的特征;Enter、Esc 只管改名,
//   焦点还回原话那一行;
// - 侧栏组头的 def:打开同一块面板,能写能改,面板里没有 rename(改名照旧是组头的),点它、在面板里点不关作答面板。
// 后端换成内存里的假实现;别的读请求一律挂起。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import { computed, defineComponent, h } from 'vue'
import { bodyOf } from '../src/annotate/atomText'
import { lineText, type AnnLine, type AnnOp, type AnnRead } from '../src/annotate/model'
import type { DraftLine } from '../src/annotate/draftLines'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[] }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      fake.batches.push(structuredClone(ops))
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { (revs[op.kind] ??= {})[op.id] = `pc-batch-${fake.batches.length}#${i}` })
      fake.read = { ...next, revs }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
    getFeedbackStatus: async () => ({ app: 'app1', app_ver: 'v1', items: [], reason: null }),
    getMappings: async () => [],
  }
})

import FeaturesPanel from '../src/components/FeaturesPanel.vue'
import BoxPanel from '../src/components/BoxPanel.vue'
import DefinitionPanel from '../src/components/DefinitionPanel.vue'
import FeedbackPage from '../src/components/FeedbackPage.vue'
import { useAnnotationStore } from '../src/stores/annotation'
import { useFeedbackStore } from '../src/stores/feedback'
import { trimName } from '../src/annotate/mentions'
import { tipLang } from '../src/i18n/tipText'

const X = '派发', Y = '缩量企稳', H = '横盘', OLD = '旧说法'
const noteOf = (ls: AnnLine[]) => ls.map(l => lineText(l)).join('\n')
const fbRec = (id: string, lines: AnnLine[]) =>
  ({ id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked',
     note: noteOf(lines), lines }) as any

/** 特征 X(有定义)、Y(没定义)、两条同名的 H(一条有定义);框 b-pc-1 标 X;反馈 f-pc-1「{X}后{H}」、f-pc-2 里存着没建上
 *  记录的「{OLD}」(D6b)。 */
function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-1', name: X, definition: '高位卖出' }, { id: 'w-pc-2', name: Y },
                 { id: 'w-pc-3', name: H, definition: '价格走平' }, { id: 'w-pc-4', name: H }],
      patterns: [{ name: 'p' }],
      charts: [{ symbol: 'AAA',
        boxes: [{ id: 'b-pc-1', feature: 'w-pc-1', start: '2025-01-06', end: '2025-01-10' }],
        samples: [],
        feedback: [fbRec('f-pc-1', [{ body: [{ atom: X }, '后', { atom: H }] }]),
                   fbRec('f-pc-2', [{ body: ['又', { atom: OLD }] }])] }],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, feedback: {}, sample: {}, box: {} }, next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 },
    match: { pos: 3, neg: 1, sub: 2 },
  } as any
}

async function settle() {
  for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0))
  await flushPromises()
}
let ws: VueWrapper[] = []
afterEach(() => { ws.forEach(w => w.unmount()); ws = []; document.body.innerHTML = ''; tipLang.value = 'en' })
beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  tipLang.value = 'en'
  fake.read = annRead()
  fake.batches = []
})

async function loaded() {
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  return ann
}
/** 一行草稿:字与原子(按字给出,依次在 text 里找第一个没用过的位置) */
function line(text: string, atoms: string[] = []): DraftLine {
  let from = 0
  const spans = atoms.map((a) => { const s = text.indexOf(a, from); from = s + a.length; return { s, e: s + a.length } })
  return { text, nodes: [], ...(spans.length ? { atoms: spans } : {}) }
}
/** 反馈面板开着(新写一条),草稿就是这几行 */
function openPanel(lines: DraftLine[]) {
  useFeedbackStore().panel = { symbol: 'AAA', start: '2025-01-06', end: '2025-01-06', target: 'point', lines, cur: 0,
                               legacy: [], cuts: [] } as any
}
/** 原话里的一行(焦点还回的地方) */
function noteLine(): HTMLTextAreaElement {
  const note = document.createElement('textarea')
  note.setAttribute('data-note-line', '')
  document.body.appendChild(note)
  note.focus()
  return note
}
/** 两版悬停:先 en 再 zh */
async function bothTips(el: () => { attributes: (k: string) => string | undefined }): Promise<[string, string]> {
  const en = el().attributes('title')!
  tipLang.value = 'zh'
  await flushPromises()
  const zh = el().attributes('title')!
  tipLang.value = 'en'
  await flushPromises()
  return [en, zh]
}
const RENAME_EN = 'rename: change the 特征名 of this 特征 everywhere: its boxes and attributes on every chart, and the 主动引用 '
  + 'of it in feedback, samples and pattern 定义, change together; shows the counts first and asks; can be undone'
const RENAME_ZH = 'rename：在各处改这个特征的特征名：所有图上它的框、属性，以及 feedback、sample、pattern 定义里主动引用它的字一起换；'
  + '先报处数再确认；可撤'
/** 特征名(OLD 不算:任何一次保存都会照规矩给存下却没建上记录的主动引用补建它) */
const names = () => useAnnotationStore().state!.features.map(f => f.name).filter(n => n !== OLD)

/** 定义面板,照原话编辑器那样装:显示 word 指的特征(同名的取写了定义的那条,同 definitionTarget),写下的经 writeDefinition 存 */
function mountPanel(word: string, opts: { writable?: boolean; renamable?: boolean } = {}) {
  const ann = useAnnotationStore()
  const renamed: string[] = []
  let shown = word
  const Host = defineComponent(() => {
    const feature = computed(() => {
      const same = (ann.state?.features ?? []).filter(f => trimName(f.name) === shown)
      return same.find(f => f.definition?.trim()) ?? same[0] ?? null
    })
    return () => h(DefinitionPanel, {
      name: feature.value ? trimName(feature.value.name) : shown, feature: feature.value, features: ann.state?.features ?? [],
      anchor: { left: 0, right: 100, top: 10 }, tid: 'd', writable: opts.writable ?? true, renamable: opts.renamable ?? true,
      onWrite: (n: string, f: string | null, t: string) => ann.writeDefinition(n, f, t),
      onRenamed: (to: string) => { renamed.push(to); shown = to },
    })
  })
  const w = mount(Host, { attachTo: document.body })
  ws.push(w)
  return { w, renamed }
}

describe('features 页', () => {
  it('名字后面是 rename(悬停两版),✎ 只在定义上;点 rename 在名字下开改名的确认,改完名字换了', async () => {
    await loaded()
    const w = mount(FeaturesPanel, { attachTo: document.body })
    ws.push(w)
    await settle()
    const blk = () => w.get(`[data-testid="feature-${X}"]`)
    const row = blk().get('.fnd-row')
    expect(row.get('[data-testid="feature-name"]').text()).toBe(X)
    expect(row.findAll('button').map(b => b.text())).not.toContain('✎')
    const btn = () => blk().get('[data-testid="rename"]')
    expect(btn().text()).toBe('rename')
    expect(btn().attributes('data-feedback-keep')).toBeDefined()
    expect(await bothTips(btn)).toEqual([RENAME_EN, RENAME_ZH])
    expect(blk().get('[data-testid="definition-edit"]').text()).toBe('✎')         // ✎ 是改定义
    await btn().trigger('click')
    await settle()
    expect(blk().get('[data-testid="rename-row"]').attributes('data-unrecorded')).toBe('false')
    await blk().get('[data-testid="rename-input"]').setValue('派发2')
    await blk().get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(names()).toEqual(['派发2', Y, H, H])
  })
})

describe('features 页顶上新建一个', () => {
  it('填名字按 Enter 就建,光标落进它自己那一块的定义;连定义一起写的带上;名字空着、已有同名的点不了(悬停两版说原因)', async () => {
    await loaded()
    const w = mount(FeaturesPanel, { attachTo: document.body })
    ws.push(w)
    await settle()
    const input = () => w.get('[data-testid="feature-new-name"]')
    const create = () => w.get('[data-testid="feature-new-create"]')
    expect([create().attributes('disabled') !== undefined, w.find('[data-testid="feature-new-definition"]').exists()]).toEqual([true, false])
    await input().setValue(' 高点出货 ')
    await input().trigger('keydown', { key: 'Enter' })
    await settle()
    expect(names()).toContain('高点出货')
    expect((input().element as HTMLInputElement).value).toBe('')
    const def = w.get('[data-testid="feature-高点出货"]').get('[data-testid="definition-input"]')
    expect(document.activeElement).toBe(def.element)

    await input().setValue('缩量回踩')
    await w.get('[data-testid="feature-new-definition"]').setValue('回踩时量比前几天小')
    await create().trigger('click')
    await settle()
    expect(useAnnotationStore().state!.features.find(f => f.name === '缩量回踩')).toMatchObject({ definition: '回踩时量比前几天小' })

    const n = names().length
    await input().setValue(X)
    expect(create().attributes('disabled')).toBeDefined()
    expect((await bothTips(create)).map(t => t.slice(0, 11))).toEqual(['create: off', 'create：点不了—'])
    await input().trigger('keydown', { key: 'Enter' })
    await settle()
    expect(names()).toHaveLength(n)
  })
})

describe('改名的确认同时只开一个', () => {
  it('features 页开着一个,再开另一块的:前一个收起', async () => {
    await loaded()
    const w = mount(FeaturesPanel, { attachTo: document.body })
    ws.push(w)
    await settle()
    await w.get(`[data-testid="feature-${X}"]`).get('[data-testid="rename"]').trigger('click')
    await settle()
    await w.get(`[data-testid="feature-${Y}"]`).get('[data-testid="rename"]').trigger('click')
    await settle()
    expect(w.findAll('[data-testid="rename-row"]').length).toBe(1)
    expect(w.get(`[data-testid="feature-${Y}"]`).find('[data-testid="rename-row"]').exists()).toBe(true)
    expect(w.get(`[data-testid="feature-${X}"]`).get('[data-testid="rename"]').attributes('data-on')).toBe('false')
  })
})

describe('框面板', () => {
  async function setup() {
    const ann = await loaded()
    ann.selectBox('b-pc-1')
    const w = mount(BoxPanel, { attachTo: document.body })
    ws.push(w)
    await settle()
    return { ann, w }
  }
  it('rename 与 ⇄ 的悬停各说清自己改的是什么(两版)', async () => {
    const { w } = await setup()
    expect(w.get('[data-testid="box-feature"]').text()).toBe(X)
    expect(await bothTips(() => w.get('[data-testid="rename"]'))).toEqual([RENAME_EN, RENAME_ZH])
    expect(await bothTips(() => w.get('[data-testid="box-change-feature"]'))).toEqual([
      '⇄: give this box another 特征 (pick one, or type a new name); this changes only which 特征 the box marks, and no 特征名 '
        + 'changes (rename does that)',
      '⇄：给这个框换一个特征（挑一个，或打一个新名字）；只改这个框属于哪个特征，不改任何特征名（改特征名用 rename）',
    ])
    expect(w.get('[data-testid="definition-text"]').text()).toBe('高位卖出')       // 定义在同一块里
  })
  it('⇄ 换特征:框换成另一个特征,哪个特征的名字都不改;rename:改的是特征的名字,框还是它', async () => {
    const { ann, w } = await setup()
    await w.get('[data-testid="box-change-feature"]').trigger('click')
    await settle()
    await w.get(`[data-testid="suggest-${Y}"]`).trigger('click')
    await settle()
    expect(ann.selectedBox!.box.feature).toBe('w-pc-2')
    expect(names()).toEqual([X, Y, H, H])
    await w.get('[data-testid="rename"]').trigger('click')
    await settle()
    await w.get('[data-testid="rename-input"]').setValue('缩量止跌')
    await w.get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(names()).toEqual([X, '缩量止跌', H, H])
    expect(ann.selectedBox!.box.feature).toBe('w-pc-2')
    expect(w.get('[data-testid="box-feature"]').text()).toBe('缩量止跌')
  })
})

describe('定义面板(原话里 def 打开的)', () => {
  it('页头:名字、rename、✎、×;只读的、不给 renamable 的没有 rename', async () => {
    await loaded()
    const { w } = mountPanel(X)
    await settle()
    expect(w.get('[data-testid="d-drag"]').findAll('button').map(b => b.text())).toEqual(['rename', '✎', '×'])
    expect(w.get('[data-testid="d-name"]').text()).toBe(X)
    const ro = mountPanel(X, { writable: false }).w
    const plain = mountPanel(X, { renamable: false }).w
    await settle()
    expect(ro.find('[data-testid="rename"]').exists()).toBe(false)
    expect(plain.find('[data-testid="rename"]').exists()).toBe(false)
    expect(plain.find('[data-testid="d-edit"]').exists()).toBe(true)
  })

  it('有记录的:改名确认开在页头下;Enter、Esc 不传到外面;Esc 什么都不改,焦点回原话;Enter 改名、发 renamed', async () => {
    await loaded()
    const note = noteLine()
    const { w, renamed } = mountPanel(X)
    await settle()
    await w.get('[data-testid="rename"]').trigger('mousedown')
    await w.get('[data-testid="rename"]').trigger('click')
    await settle()
    const row = w.get('[data-testid="rename-row"]')
    expect(row.attributes('data-unrecorded')).toBe('false')
    expect(document.activeElement).toBe(row.get('[data-testid="rename-input"]').element)
    const outer = vi.fn()
    window.addEventListener('keydown', outer)
    row.get('[data-testid="rename-input"]').element.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
    await settle()
    expect(outer).not.toHaveBeenCalled()
    expect(w.find('[data-testid="rename-row"]').exists()).toBe(false)
    expect(document.activeElement).toBe(note)
    expect(fake.batches).toEqual([])
    await w.get('[data-testid="rename"]').trigger('click')
    await settle()
    await w.get('[data-testid="rename-input"]').setValue('派发2')
    w.get('[data-testid="rename-input"]').element.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
    window.removeEventListener('keydown', outer)
    await settle()
    expect(outer).not.toHaveBeenCalled()
    expect(renamed).toEqual(['派发2'])
    expect(names()).toEqual(['派发2', Y, H, H])
    expect(document.activeElement).toBe(note)
  })

  it('同名的有几条:rename 灰着,悬停说原因(两版)', async () => {
    await loaded()
    const { w } = mountPanel(H)
    await settle()
    const btn = () => w.get('[data-testid="rename"]')
    expect(btn().attributes('disabled')).toBeDefined()
    expect(await bothTips(btn)).toEqual(['rename: off — more than one 特征 has this name; rename one of them on the features page',
                                         'rename：点不了——叫这个名字的特征不止一个；到 features 页给其中一个改名'])
  })

  it('早先存下却没建上记录的(D6b):rename 灰着,悬停说先存一次那条记录(两版)', async () => {
    await loaded()
    openPanel([line(`又${OLD}`, [OLD])])
    const { w } = mountPanel(OLD)
    await settle()
    const btn = () => w.get('[data-testid="rename"]')
    expect(btn().attributes('disabled')).toBeDefined()
    expect(await bothTips(btn)).toEqual([
      'rename: off — these words are marked in a saved record, but no 特征 was made for them; save that record once more to '
        + 'make the 特征, then rename it',
      'rename：点不了——存下的记录里标着这几个字，却还没建出特征；把那条记录再存一次、建出特征后再改名',
    ])
  })

  it('还没有特征记录的说法:只换草稿里的字(draft_only),不写标注、没有新特征;打已有的名字写 existing', async () => {
    const ann = await loaded()
    openPanel([line('出现新说法了', ['新说法'])])
    const { w, renamed } = mountPanel('新说法')
    await settle()
    const btn = () => w.get('[data-testid="rename"]')
    expect(btn().attributes('disabled')).toBeUndefined()
    expect(await bothTips(btn)).toEqual([
      'rename: no 特征 has these words yet (marked in an open draft, not saved): only these words in the open drafts change; '
        + 'no 特征 is made, and there is no undo. If you are writing its 定义 here, the 定义 is saved first, which makes the '
        + '特征, and that 特征 is renamed',
      'rename：还没有叫这几个字的特征（在开着的草稿里刚标、还没存）：只换开着的草稿里的这几处字，不建特征，也没有 undo。'
        + '正在这里写它的定义时，定义先存下、建出这个特征，改的是这个特征',
    ])
    await btn().trigger('click')
    await settle()
    const row = () => w.get('[data-testid="rename-row"]')
    expect(row().attributes('data-unrecorded')).toBe('true')
    expect(row().get('[data-testid="rename-draft-only"]').text()).toBe('draft_only')
    expect(row().find('[data-testid="rename-feedback"]').exists()).toBe(false)            // 不报处数
    await row().get('[data-testid="rename-input"]').setValue(Y)
    expect(row().get('[data-testid="rename-existing"]').text()).toBe('existing')
    await row().get('[data-testid="rename-input"]').setValue('新说法2')
    expect(row().find('[data-testid="rename-existing"]').exists()).toBe(false)
    await row().get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(renamed).toEqual(['新说法2'])
    const fb = useFeedbackStore()
    expect(fb.panel!.lines.map(l => bodyOf(l.text, l.atoms))).toEqual([['出现', { atom: '新说法2' }, '了']])
    expect(fake.batches).toEqual([])
    expect(names()).toEqual([X, Y, H, H])
    expect(ann.lastToText).toBeNull()                                                    // 没有 undo
  })

  it('定义正写着时点 rename(还没有记录的说法):定义先写给它、建出旧名的特征,改的是这个特征;改完只有新名字的,定义跟着走', async () => {
    await loaded()
    openPanel([line('出现新说法了', ['新说法'])])
    const note = noteLine()
    const { w, renamed } = mountPanel('新说法')
    await settle()
    const area = w.get('[data-testid="d-input"]')
    ;(area.element as HTMLTextAreaElement).focus()
    expect(document.activeElement).toBe(area.element)
    await area.setValue('新的定义')
    await w.get('[data-testid="rename"]').trigger('mousedown')
    await w.get('[data-testid="rename"]').trigger('click')
    await settle()
    expect(useAnnotationStore().state!.features.find(f => f.name === '新说法')?.definition).toBe('新的定义')
    const row = w.get('[data-testid="rename-row"]')
    expect(row.attributes('data-unrecorded')).toBe('false')                               // 刚建出的这条:走特征改名
    expect(document.activeElement).toBe(row.get('[data-testid="rename-input"]').element)
    await row.get('[data-testid="rename-input"]').setValue('新说法2')
    row.get('[data-testid="rename-input"]').element.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
    await settle()
    expect(renamed).toEqual(['新说法2'])
    expect(document.activeElement).toBe(note)                                             // 焦点还给进那一格之前的原话
    const feats = useAnnotationStore().state!.features
    expect(feats.map(f => f.name)).not.toContain('新说法')
    expect(feats.find(f => f.name === '新说法2')?.definition).toBe('新的定义')
    expect(useFeedbackStore().panel!.lines.map(l => bodyOf(l.text, l.atoms))).toEqual([['出现', { atom: '新说法2' }, '了']])
    expect(w.get('[data-testid="d-name"]').text()).toBe('新说法2')
  })

  it('改名的确认开着时点进定义那一格:确认先收起,之后写下的定义存给原来那个说法,不会改完名后按旧名另建', async () => {
    await loaded()
    openPanel([line('出现新说法了', ['新说法'])])
    const note = noteLine()
    const { w } = mountPanel('新说法')
    await settle()
    await w.get('[data-testid="rename"]').trigger('click')
    await settle()
    expect(w.get('[data-testid="rename-row"]').attributes('data-unrecorded')).toBe('true')
    const area = w.get('[data-testid="d-input"]')
    ;(area.element as HTMLTextAreaElement).focus()
    await settle()
    expect(w.find('[data-testid="rename-row"]').exists()).toBe(false)                     // 收起了
    await area.setValue('新的定义')
    await w.get('[data-testid="rename"]').trigger('click')                               // 写完再点 rename:走 D12b
    await settle()
    expect(w.get('[data-testid="rename-row"]').attributes('data-unrecorded')).toBe('false')
    await w.get('[data-testid="rename-input"]').setValue('新说法2')
    await w.get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(document.activeElement).toBe(note)                                             // 焦点仍还给原话那一行
    const feats = useAnnotationStore().state!.features
    expect(feats.map(f => f.name)).not.toContain('新说法')
    expect(feats.find(f => f.name === '新说法2')?.definition).toBe('新的定义')
  })

  it('定义正写着时点 rename(有记录、还没定义):定义先存给它,再改名,定义在新名字上', async () => {
    await loaded()
    const note = noteLine()
    const { w } = mountPanel(Y)
    await settle()
    const area = w.get('[data-testid="d-input"]')
    ;(area.element as HTMLTextAreaElement).focus()
    await area.setValue('跌势停下来')
    await w.get('[data-testid="rename"]').trigger('click')
    await settle()
    expect(document.activeElement).toBe(w.get('[data-testid="rename-input"]').element)
    await w.get('[data-testid="rename-input"]').setValue('止跌')
    await w.get('[data-testid="rename-confirm"]').trigger('click')
    await settle()
    expect(document.activeElement).toBe(note)
    const feats = useAnnotationStore().state!.features
    expect(feats.find(f => f.id === 'w-pc-2')).toMatchObject({ name: '止跌', definition: '跌势停下来' })
    expect(feats.map(f => f.name)).not.toContain(Y)
  })
})

describe('侧栏 feedback 页组头的 def', () => {
  async function setup() {
    await loaded()
    const page = mount(FeedbackPage, { attachTo: document.body })
    ws.push(page)
    await settle()
    return page
  }
  const group = (w: VueWrapper, name: string) => w.get(`[data-testid="feedback-group"][data-key="feature:${name}"]`)

  it('打开同一块定义面板:能写能改,面板里没有 rename;按钮与面板带 data-feedback-keep;再点、× 关;悬停两版', async () => {
    const page = await setup()
    const btn = () => group(page, X).get('[data-testid="feedback-group-def"]')
    expect(btn().text()).toBe('def')
    expect(btn().attributes('data-feedback-keep')).toBeDefined()
    expect(await bothTips(btn)).toEqual([
      'def: open the 定义 of this 特征 in a panel beside the group, to read, write or edit it (saved when you leave the box); '
        + 'rename stays on this header',
      'def：在这一组旁边的面板里打开这个特征的定义，可看、可写、可改（离开那一格就存）；改名照旧用组头的 rename',
    ])
    await btn().trigger('click')
    await settle()
    const panel = () => page.get('[data-testid="feedback-group-def-panel"]')
    expect(panel().attributes('data-writable')).toBe('true')
    expect(panel().attributes('data-feedback-keep')).toBeDefined()
    expect(panel().find('[data-testid="rename"]').exists()).toBe(false)
    expect(panel().get('[data-testid="feedback-group-def-panel-name"]').text()).toBe(X)
    expect(btn().attributes('data-on')).toBe('true')
    // 改定义:✎ → 改 → 离开就存
    await panel().get('[data-testid="feedback-group-def-panel-edit"]').trigger('click')
    await settle()
    const area = panel().get('[data-testid="feedback-group-def-panel-input"]')
    await area.setValue('高位卖出\n1. 放量滞涨')
    await area.trigger('blur')
    await settle()
    expect(useAnnotationStore().state!.features.find(f => f.id === 'w-pc-1')?.definition).toBe('高位卖出\n1. 放量滞涨')
    await panel().get('[data-testid="feedback-group-def-panel-close"]').trigger('click')
    await settle()
    expect(page.find('[data-testid="feedback-group-def-panel"]').exists()).toBe(false)
    await btn().trigger('click')
    await settle()
    expect(page.find('[data-testid="feedback-group-def-panel"]').exists()).toBe(true)
    await btn().trigger('click')
    await settle()
    expect(page.find('[data-testid="feedback-group-def-panel"]').exists()).toBe(false)
  })

  it('同名的有几条:组头 rename 灰着、悬停说原因;def 照样打开(写了定义的那条)', async () => {
    const page = await setup()
    const rename = group(page, H).get('[data-testid="feedback-group-rename"]')
    expect(rename.attributes('disabled')).toBeDefined()
    expect(rename.attributes('title')).toBe('rename: off — more than one 特征 has this name; rename one of them on the features page')
    await group(page, H).get('[data-testid="feedback-group-def"]').trigger('click')
    await settle()
    expect(page.get('[data-testid="feedback-group-def-panel-text"]').text()).toBe('价格走平')
  })

  it('没接上特征的组(早先存下却没建上记录):def 打开可写的一格,写下就建出这个名字的特征', async () => {
    const page = await setup()
    await group(page, OLD).get('[data-testid="feedback-group-def"]').trigger('click')
    await settle()
    const area = page.get('[data-testid="feedback-group-def-panel-input"]')
    ;(area.element as HTMLTextAreaElement).focus()
    await area.setValue('以前的说法')
    await area.trigger('blur')
    await settle()
    expect(useAnnotationStore().state!.features.find(f => f.name === OLD)?.definition).toBe('以前的说法')
  })
})
