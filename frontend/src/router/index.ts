import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: () => import('../views/auth/LoginView.vue'), meta: { requiresAuth: false } },
    {
      path: '/',
      redirect: () => {
        const user = JSON.parse(localStorage.getItem('user') || '{}')
        if (!user.role) return '/login'
        if (user.role === 'manager') return '/dashboard'
        if (user.role === 'entry_clerk') return '/claims/new'
        if (user.role === 'reviewer') return '/reviews/pending'
        return '/login'
      }
    },
    // 管理人员路由（管理员可访问所有页面）
    { path: '/dashboard', component: () => import('../views/dashboard/DashboardView.vue'), meta: { requiresAuth: true, roles: ['manager'] } },
    { path: '/admin/accounts', component: () => import('../views/admin/AccountManager.vue'), meta: { requiresAuth: true, roles: ['manager'] } },
    { path: '/admin/accounts/new', component: () => import('../views/admin/CreateAccount.vue'), meta: { requiresAuth: true, roles: ['manager'] } },
    
    // 案件录入人员路由（管理员和录入员可访问）
    { path: '/claims/new', component: () => import('../views/claims/ClaimEntry.vue'), meta: { requiresAuth: true, roles: ['manager', 'entry_clerk'] } },
    
    // 审批人员路由（管理员和审批员可访问）
    { path: '/reviews/pending', component: () => import('../views/reviews/PendingReviews.vue'), meta: { requiresAuth: true, roles: ['manager', 'reviewer'] } },
    
    // 案件相关路由（所有角色都可访问）
    { path: '/claims', component: () => import('../views/claims/ClaimList.vue'), meta: { requiresAuth: true, roles: ['manager', 'entry_clerk', 'reviewer'] } },
    { path: '/claims/:id', component: () => import('../views/claims/ClaimDetail.vue'), meta: { requiresAuth: true, roles: ['manager', 'entry_clerk', 'reviewer'] } },
    { path: '/claims/:id/resubmit', component: () => import('../views/claims/ClaimResubmit.vue'), meta: { requiresAuth: true, roles: ['manager', 'entry_clerk'] } }
  ]
})

router.beforeEach((to, from, next) => {
  const user = JSON.parse(localStorage.getItem('user') || 'null') as { role?: string } | null
  
  // 需要登录但未登录
  if (to.meta.requiresAuth !== false && !user) {
    return next('/login')
  }
  
  // 检查角色权限
  const roles = to.meta.roles as string[] | undefined
  if (roles && user && user.role && !roles.includes(user.role)) {
    // 根据用户角色重定向到对应首页
    if (user.role === 'manager') return next('/dashboard')
    if (user.role === 'entry_clerk') return next('/claims/new')
    if (user.role === 'reviewer') return next('/reviews/pending')
    return next('/login')
  }
  
  next()
})

export default router