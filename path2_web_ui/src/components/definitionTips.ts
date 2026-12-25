/**
 * 写定义那一格各处共用的固定文字与悬停两版:selection 页、features 页那一格(./DefinitionField.vue)和原话编辑器的定义面板
 * (./DefinitionPanel.vue)。定义的锁(头一句释义意思不改,条目可加可删、单条不改字)在写之前、改之前就提示。
 */
import { bi } from '../i18n/tipText'
import { definitionOrigin } from '../i18n/originTips'

/** 写定义那一格的悬停:它是什么、怎么来的、锁 */
export const DEF_TIP = definitionOrigin(bi('First line is the gloss: keep its meaning, or start a new 特征. '
  + 'Items can be added or deleted; to reword one, delete it and add it with a new number. '
  + 'The session sees every change next round',
'第一行是释义：意思不改，要改就另起一个特征。'
  + '条目可以加、可以删；要改某一条的字，就删掉它、用新编号再加一条。会话下一轮会看到每一处改动'))
/** 写定义那一格空着时的占位提示(程序固定文字) */
export const DEF_PLACEHOLDER = 'gloss fixed · items add / delete · no reword'
/** ✎ 的悬停 */
export const DEF_EDIT_TIP = bi("edit the 定义: keep the gloss's meaning; add or delete items, never reword one",
                              '改定义：释义的意思不变；条目可以加或删，不改某一条的字')
