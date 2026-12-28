import '@fontsource-variable/inter'
import { createPinia } from 'pinia'
import { createApp } from 'vue'
import App from './App.vue'
import { loadBrowserState } from './services/browserState'
import { i18nPlugin } from './i18n'
import router from './router'
import { useAuthStore } from './stores/auth'
import './style.css'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)

// Warenkorb, Adresse und Gast-Daten aus der Server-Session holen, bevor die Stores starten.
await loadBrowserState()

// Angemeldeten Benutzer wiederherstellen, bevor der Router geschützte Seiten prüft.
await useAuthStore(pinia).restore()

app.use(i18nPlugin).use(router).mount('#app')
