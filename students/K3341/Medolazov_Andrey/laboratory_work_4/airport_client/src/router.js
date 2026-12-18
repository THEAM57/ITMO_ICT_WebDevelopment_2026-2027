import { h } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { restoreSession, session } from './api'
import Access from './views/Access.vue'

const staff = { staff: true }
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', component: Access },
    { path: '/login', name: 'login', component: Access, meta: { guest: true } },
    { path: '/register', name: 'register', component: Access, meta: { guest: true } },
    { path: '/profile', component: () => import('./views/Profile.vue') },
    { path: '/flights', component: () => import('./views/Flights.vue'), meta: staff },
    { path: '/flights/:id(\\d+)', component: () => import('./views/Flight.vue'), meta: staff },
    { path: '/crews', component: () => import('./views/People.vue'), props: { section: 'crews' }, meta: staff },
    { path: '/crews/:id(\\d+)', component: () => import('./views/Crew.vue'), meta: staff },
    { path: '/employees', component: () => import('./views/People.vue'), props: { section: 'employees' }, meta: staff },
    { path: '/employees/:id(\\d+)', component: () => import('./views/Employee.vue'), meta: staff },
    { path: '/catalog/:resource?', component: () => import('./views/Catalog.vue') },
    { path: '/analytics', component: () => import('./views/Analytics.vue') },
    { path: '/fleet', component: () => import('./views/Fleet.vue') },
    { path: '/:pathMatch(.*)*', component: { render: () => h('h1', 'Страница не найдена') } },
  ],
})

router.beforeEach(async (to) => {
  await restoreSession()
  const defaultPage = session.user?.is_staff ? '/flights' : '/analytics'
  if (to.name === 'home') return session.user ? defaultPage : '/login'
  if (!session.user && !to.meta.guest) return { name: 'login', query: { next: to.fullPath } }
  if (session.user && to.meta.guest) return defaultPage
  if (to.meta.staff && !session.user?.is_staff) return '/analytics'
})

export default router
