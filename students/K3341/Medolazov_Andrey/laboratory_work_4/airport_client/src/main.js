import { createApp } from 'vue'
import { createVuetify } from 'vuetify'
import { VAlert, VApp, VBtn, VChip, VDialog, VIcon, VProgressLinear, VTable } from 'vuetify/components'
import { aliases, mdi } from 'vuetify/iconsets/mdi-svg'
import 'vuetify/styles'
import App from './App.vue'
import router from './router'
import './style.css'

const vuetify = createVuetify({
  components: { VAlert, VApp, VBtn, VChip, VDialog, VIcon, VProgressLinear, VTable },
  icons: { defaultSet: 'mdi', aliases, sets: { mdi } },
  theme: { themes: { light: { colors: { primary: '#1754ad' } } } },
})

createApp(App).use(router).use(vuetify).mount('#app')
