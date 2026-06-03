<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter, RouterView } from 'vue-router'
import TopNav from './components/TopNav.vue'
import Sidebar from './components/Sidebar.vue'
import type { User, Role } from './types'

const route = useRoute()
const router = useRouter()

// 判断当前是否是登录页，登录页不显示外层框架
const isAuthPage = computed(() => route.path === '/login')

// 从本地存储获取当前用户
const getUserFromStorage = (): User | null => {
  const userStr = localStorage.getItem('user')
  return userStr ? JSON.parse(userStr) : null
}

// 初始化用户数据
const userData = ref<User | null>(getUserFromStorage())

// 获取用户的原始角色（登录时的角色）
const getOriginalRole = (): Role | null => {
  const userStr = localStorage.getItem('user')
  if (userStr) {
    const user = JSON.parse(userStr)
    return user.original_role || user.role || null
  }
  return null
}

const currentUser = computed(() => userData.value)
const originalRole = computed(() => getOriginalRole())

// 监听路由变化，同步用户状态
watch(() => route.path, () => {
  userData.value = getUserFromStorage()
}, { immediate: true })

// 组件挂载时也检查一次
onMounted(() => {
  userData.value = getUserFromStorage()
})

// 处理角色切换
const handleRoleChange = (role: Role) => {
  if (userData.value) {
    userData.value = { 
      ...userData.value, 
      role,
      original_role: userData.value.original_role || userData.value.role  // 保存原始角色
    }
    localStorage.setItem('user', JSON.stringify(userData.value))
    
    // 根据新角色跳转
    if (role === 'manager') router.push('/dashboard')
    if (role === 'entry_clerk') router.push('/claims/new')
    if (role === 'reviewer') router.push('/reviews/pending')
  }
}
</script>

<template>
  <div class="h-screen bg-[#F8FAFC] flex flex-col font-sans overflow-hidden">
    <RouterView v-if="isAuthPage" />
    
    <template v-else>
      <TopNav v-if="currentUser" :user="currentUser" :original-role="originalRole" @update:role="handleRoleChange" />
      
      <div class="flex flex-1 overflow-hidden">
        <Sidebar v-if="currentUser" :role="currentUser.role" />
        
        <main class="flex-1 p-8 overflow-y-auto">
          <div class="max-w-7xl mx-auto bg-white rounded-[2.5rem] border border-gray-100 min-h-full p-10 shadow-sm relative">
            <RouterView />
          </div>
        </main>
      </div>
    </template>
  </div>
</template>