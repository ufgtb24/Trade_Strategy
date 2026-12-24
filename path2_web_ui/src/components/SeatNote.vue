<template>
  <div class="seat-note" data-testid="seat-note">
    <span>{{ say }}</span>
    <span v-if="paste" class="line">
      <code data-testid="seat-paste">{{ paste }}</code>
      <button type="button" class="copy" data-testid="seat-copy" @click="copy">{{ state }}</button>
    </span>
  </div>
</template>

<script setup lang="ts">
/** 去不成那个窗口时要他做的一句,和给他粘贴的一行(annotate/repairs.ts 的 Seat;维修看板、页头单子共用)。用哪种语言由用它的一处定:
 *  页头随 tip 切换,看板通篇中文。 */
import { ref, watch } from 'vue'

const props = defineProps<{ say: string; paste: string | null }>()

const state = ref('copy')
watch(() => props.paste, () => { state.value = 'copy' })
async function copy() {
  try {
    await navigator.clipboard.writeText(props.paste ?? '')
    state.value = 'copied'
  } catch {
    state.value = 'copy failed'
  }
}
</script>

<style scoped>
.seat-note { display: flex; flex-direction: column; gap: 4px; font-family: var(--mono); font-size: 13px; line-height: 1.5; color: var(--ink); }
.line { display: flex; align-items: center; gap: 8px; }
code { font-family: inherit; font-size: 12px; padding: 2px 6px; background: var(--chip-bg); border-radius: 3px; overflow-wrap: anywhere; }
.copy {
  flex: none; font-family: inherit; font-size: 12px; line-height: 16px; color: var(--ink); padding: 1px 7px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
</style>
