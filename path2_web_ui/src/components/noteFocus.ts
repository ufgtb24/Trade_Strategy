/**
 * 焦点还回原话里原来那一行(规格 `.scratch/feature-edit-complete/spec.md` D6c):写原话时去点了别处的一块(改名的确认,
 * ./FeatureRename.vue),那一块打开时记下焦点所在的那一行原话,做完或取消后把焦点还回去,光标照那一行现在的选区
 * (原话编辑器在字被程序换掉时已把选区挪好,见 ./LinesEditor.vue)。
 *
 * 原话编辑器(./LinesEditor.vue)每一行的文本区带 data-note-line(NOTE_ATTR),这里只认它。
 */

/** 原话编辑器每一行文本区带的属性(./LinesEditor.vue 的模板里照写)。 */
const NOTE_ATTR = 'data-note-line'

/** el 是原话编辑器某一行的文本区时给它,不是为 null。 */
export function noteLineOf(el: Element | null): HTMLTextAreaElement | null {
  return el instanceof HTMLTextAreaElement && el.hasAttribute(NOTE_ATTR) ? el : null
}

/** 焦点还回这一行原话(选区照它现在的,不挪);已不在页面上(面板关了、换了一份草稿)时不做事。 */
export function returnToNote(el: HTMLTextAreaElement | null): void {
  if (el?.isConnected) el.focus({ preventScroll: true })
}
