<template>
  <div class="panel">
    <div class="topbar">
      <button :disabled="scan.running" :title="tipText(scan.running ? RUNNING_TIP : null)" @click="scanDialogOpen = true">扫描 ⚙</button>
      <button @click="historyDialogOpen = true">打开历史 …</button>
    </div>

    <div v-if="scan.running" class="prog">
      {{ progress?.scanned ?? 0 }}/{{ progress?.total ?? 0 }} · <span class="sym" :title="tipText(HIT_STOCKS_TIP)">hit_stocks</span> {{ progress?.hit_stocks ?? 0 }}
      <button class="btn-stop" @click="onStopClick">停止扫描 ✕</button>
    </div>
    <div v-else-if="lastDone" class="done">
      <template v-if="lastDone.cancelled">扫描已取消</template>
      <template v-else-if="lastDone.error">扫描失败: {{ lastDone.error }}</template>
      <span v-else class="sym" :title="tipText(DONE_HIT_STOCKS_TIP)">done: hit_stocks {{ lastDone.hit_stocks }} / errors {{ lastDone.errors }}</span>
    </div>

    <!-- 弹窗盖在整页上,不算栏里的字:左栏的字放大着时反过来缩回 1(textScale.ts),在弹窗上滚轮也不改栏里的字 -->
    <div class="dialogs" @wheel.stop>
    <ScanConfigDialog v-if="scanDialogOpen" @close="scanDialogOpen = false" />
    <ScanResultDialog v-if="historyDialogOpen" @close="historyDialogOpen = false" />
    <StopScanDialog v-if="stopDialogOpen"
                    :hit-stocks="progress?.hit_stocks ?? 0"
                    @save="onStopSave" @discard="onStopDiscard" @continue="onStopContinue" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useScanStore } from '../stores/scan'
import ScanConfigDialog from './ScanConfigDialog.vue'
import ScanResultDialog from './ScanResultDialog.vue'
import StopScanDialog from './StopScanDialog.vue'
import { bi, tipText } from '../i18n/tipText'

const HIT_STOCKS_TIP = bi('number of symbols with a hit', '有 hit 的股票数')
const DONE_HIT_STOCKS_TIP = bi('hit_stocks: number of symbols with a hit', 'hit_stocks：有 hit 的股票数')
/** 扫描 ⚙ 点不了时的悬停 */
const RUNNING_TIP = bi('a 扫描 is running; wait for it to finish, or stop it below', '正在扫描；等它跑完，或在下面停止')

const scan = useScanStore()
const { progress, lastDone } = storeToRefs(scan)

const scanDialogOpen = ref(false)
const historyDialogOpen = ref(false)
const stopDialogOpen = ref(false)

async function onStopClick() {
  if ((progress.value?.hit_stocks ?? 0) > 0) {
    stopDialogOpen.value = true
  } else {
    await scan.cancel(false)
  }
}
async function onStopSave()    { stopDialogOpen.value = false; await scan.cancel(true) }
async function onStopDiscard() { stopDialogOpen.value = false; await scan.cancel(false) }
function onStopContinue()      { stopDialogOpen.value = false }

// dialog 开着时,扫描若自然跑完 → 自动关 dialog
watch(() => scan.running, (r) => { if (!r && stopDialogOpen.value) stopDialogOpen.value = false })
</script>

<style scoped>
.dialogs { zoom: calc(1 / var(--text-scale, 1)); }
.panel { padding: 8px calc(10px + var(--fit-gap, 0px)) 8px 10px; border-bottom: 1px solid #e5e7eb; background: #f8fafc; }
.topbar { display: flex; flex-wrap: wrap; gap: 6px; }   /* --fit-gap 见 LeftPanel.vue */
.topbar button { padding: 4px 10px; font-size: 12px; border: 1px solid #cbd5e1;
                 background: #fff; cursor: pointer; }
/* 点不了(灰)的样子全界面一种,见 shared/theme.css 的 button:disabled */
.prog, .done { font-size: 11px; margin-top: 6px; display: flex; align-items: center; gap: 8px; }
.sym { font-family: var(--mono); }
.btn-stop { padding: 2px 8px; font-size: 11px; border: 1px solid #ef4444;
            background: #ef4444; color: #fff; cursor: pointer; margin-left: auto; }
</style>
