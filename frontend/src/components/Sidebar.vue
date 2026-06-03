<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import type { Role } from '../types'
import { Users, Plus, List, FileCheck, Activity, Home } from 'lucide-vue-next'

defineOptions({
  name: 'AppSidebar'
})

const props = defineProps<{ role: Role }>()
const route = useRoute()
const isActive = (path: string) => route.path === path

const menus = computed(() => {
  switch (props.role) {
    case 'manager':
      return [
        { name: '首页', icon: Home, path: '/' },
        { name: '管理看板', icon: Activity, path: '/dashboard' },
        { name: '账户管理', icon: Users, path: '/admin/accounts' },
        { name: '新建账户', icon: Plus, path: '/admin/accounts/new' },
        { name: '案件大厅', icon: List, path: '/claims' },
        { name: '新建案件', icon: Plus, path: '/claims/new' },
        { name: '待审核案件', icon: FileCheck, path: '/reviews/pending' }
      ]
    case 'entry_clerk':
      return [
        { name: '首页', icon: Home, path: '/' },
        { name: '新建案件', icon: Plus, path: '/claims/new' },
        { name: '案件列表', icon: List, path: '/claims' }
      ]
    case 'reviewer':
      return [
        { name: '首页', icon: Home, path: '/' },
        { name: '待审核案件', icon: FileCheck, path: '/reviews/pending' },    
        { name: '案件大厅', icon: List, path: '/claims' }
      ]
    default:
      return []
  }
})
</script>

<template>
  <aside class="w-64 bg-white border-r border-gray-100 shrink-0 flex flex-col py-6 sticky top-16 h-[calc(100vh-64px)] overflow-y-auto">
    <div class="px-7 mb-4"><span class="text-[11px] font-bold text-gray-400 uppercase tracking-[0.2em]">业务导航</span></div>

    <nav class="flex-1 px-3 space-y-1">
      <RouterLink 
        v-for="menu in menus" 
        :key="menu.path" 
        :to="menu.path"   
        class="flex items-center gap-3 px-4 py-3 text-sm font-medium rounded-xl transition-all relative"
        :class="isActive(menu.path) ? 'bg-gray-50 text-gray-900' : 'text-gray-400 hover:bg-gray-50 hover:text-gray-700'"
      >
        <div v-if="isActive(menu.path)" class="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-blue-500 rounded-r-full"></div>
        <component :is="menu.icon" :class="['w-5 h-5', isActive(menu.path) ? 'text-blue-500' : 'text-gray-400']" /> 
        <span :class="isActive(menu.path) ? 'font-semibold' : ''">{{ menu.name }}</span>
      </RouterLink>
    </nav>
  </aside>
</template>