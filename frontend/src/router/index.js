import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Chat',
    component: () => import('../views/ChatView.vue'),
  },
  {
    path: '/eval',
    name: 'Eval',
    component: () => import('../views/EvalView.vue'),
  },
  {
    path: '/eval/:id',
    name: 'EvalReport',
    component: () => import('../views/EvalReportView.vue'),
  },
  {
    path: '/datasets',
    name: 'Datasets',
    component: () => import('../views/DatasetView.vue'),
  },
  {
    path: '/history',
    name: 'History',
    component: () => import('../views/HistoryView.vue'),
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('../views/SettingsView.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
