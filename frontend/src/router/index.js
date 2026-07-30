import { createRouter, createWebHistory } from 'vue-router'
import { jwtDecode } from 'jwt-decode'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginView.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/',
    name: 'Chat',
    component: () => import('../views/ChatView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/eval',
    name: 'Eval',
    component: () => import('../views/EvalView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/eval/:id',
    name: 'EvalReport',
    component: () => import('../views/EvalReportView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/datasets',
    name: 'Datasets',
    component: () => import('../views/DatasetView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/history',
    name: 'History',
    component: () => import('../views/HistoryView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('../views/SettingsView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/users',
    name: 'Users',
    component: () => import('../views/UserManageView.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const requiresAuth = to.matched.some(record => record.meta.requiresAuth !== false)
  const requiresAdmin = to.matched.some(record => record.meta.requiresAdmin)
  const token = localStorage.getItem('token')

  if (requiresAuth && !token) {
    next('/login')
  } else if (token) {
    try {
      const decoded = jwtDecode(token)
      if (decoded.exp * 1000 < Date.now()) {
        localStorage.removeItem('token')
        next('/login')
      } else if (requiresAdmin && decoded.role !== 'admin') {
        next('/') // Non-admin trying to access admin page
      } else {
        if (to.path === '/login') {
          next('/')
        } else {
          next()
        }
      }
    } catch (e) {
      localStorage.removeItem('token')
      next('/login')
    }
  } else {
    next()
  }
})

export default router
