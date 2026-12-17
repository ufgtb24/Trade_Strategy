<template>
  <!-- 种类词、用户起的名字(浅灰底,超出页头名字的最长宽度截短)、其余,各空一格 -->
  <span>{{ p.key }}<template v-if="p.name !== null">{{ ' ' }}<span class="nm-user">{{ p.name }}</span></template>{{
    p.rest ? ` ${p.rest}` : '' }}</span>
</template>

<script setup lang="ts">
/**
 * 通知区一块的字(小块上、合成的 notices N 下拉里那一节的头一行):noticeLayout.ts 的 chipPieces 拆好的三段。名字是
 * 用户起的(other 写的 pattern 名),自然字体、浅灰底;其余是程序固定文字,随外层的等宽字体。caret:有下拉的末尾带 ▾。
 */
import { computed } from 'vue'
import { chipPieces, type NoticeChip } from './noticeLayout'

const props = defineProps<{ chip: NoticeChip; caret: boolean }>()
const p = computed(() => chipPieces(props.chip, props.caret))
</script>

<style scoped>
.nm-user {
  display: inline-block; max-width: var(--name-max); overflow: hidden; text-overflow: ellipsis; vertical-align: bottom;
  font-family: system-ui, sans-serif; font-size: 12px; font-weight: normal; background: var(--chip-bg); padding: 0 4px;
  border-radius: 3px; white-space: nowrap;
}
</style>
