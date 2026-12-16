/**
 * 副图竖直缩放控件(`−` 读数 `+` `↺`)的落点:显示设置弹层 `size` 一节里的那一格(DisplaySettings.vue 打开弹层时
 * 写进来、关上时清掉)。控件本身和缩放的状态都在 KlineChart.vue(上限要按图的高度算),用 Teleport 传到这里;
 * 弹层没开时为 null,控件不画。
 */
import { shallowRef } from 'vue'

export const bandZoomSlot = shallowRef<HTMLElement | null>(null)
