import { createRouter, createWebHistory } from 'vue-router'
import Hello from './components/Hello.vue'
import Warriors from './views/Warriors.vue'
import WarriorDetail from './views/WarriorDetail.vue'

export default createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/warriors' },
    { path: '/hi', component: Hello },
    { path: '/warriors', component: Warriors },
    { path: '/warriors/:id', name: 'warrior', component: WarriorDetail },
  ],
})
