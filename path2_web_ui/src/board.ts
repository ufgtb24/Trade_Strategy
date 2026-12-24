import { createApp } from 'vue'
import { createPinia } from 'pinia'
import RepairBoard from './components/RepairBoard.vue'
import './shared/theme.css'

createApp(RepairBoard).use(createPinia()).mount('#app')
