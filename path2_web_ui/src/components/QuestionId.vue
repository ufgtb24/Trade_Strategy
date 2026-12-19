<template>
  <button type="button" class="ann-btn qid" :title="tipText(TIP)" @click.stop="copyText(id)">{{ id }}</button>
</template>

<script setup lang="ts">
/**
 * 一道题的题号(会话摆题时给的,固定不变):用户和会话用它指同一道题。点一下复制题号,底部提示条显示复制了什么
 * (copyText.ts);画在能点的行头里时只复制,不带动行头。data-testid 由用它的地方给。
 */
import { bi, tipText } from '../i18n/tipText'
import { copyText } from './copyText'

defineProps<{ id: string }>()

const TIP = bi('the number of this question; it never changes. Click to copy it and paste it in the session to point at this question',
               '这道题的编号，一直不变；点一下复制，贴到会话里就知道指的是哪道题')
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.qid { flex: none; cursor: copy; }
</style>
