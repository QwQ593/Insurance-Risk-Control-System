import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './assets/main.css' // ⬅️ 必须有这一行！它是样式的灵魂

const app = createApp(App)
app.use(router)
app.mount('#app')