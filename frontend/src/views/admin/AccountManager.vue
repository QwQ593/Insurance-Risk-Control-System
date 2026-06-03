<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { UserPlus, Trash2, Power, Search } from 'lucide-vue-next'
import { getAccounts, deleteAccount, updateAccountStatus, type Account } from '../../api/client'

const router = useRouter()
const searchQuery = ref('')
const accounts = ref<Account[]>([])
const isLoading = ref(true)

const loadAccounts = async () => {
  isLoading.value = true
  try {
    const response = await getAccounts({
      page: 1,
      page_size: 50
    })
    if (response.code === 0) {
      accounts.value = response.data.items
    }
  } catch (error) {
    console.error('Failed to load accounts:', error)
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  loadAccounts()
})

const filteredAccounts = () => {
  if (!searchQuery.value) return accounts.value
  const query = searchQuery.value.toLowerCase()
  return accounts.value.filter(
    acc => acc.username.toLowerCase().includes(query) || 
           acc.display_name.toLowerCase().includes(query)
  )
}

const roleLabels: Record<string, string> = {
  manager: '管理人员',
  entry_clerk: '录入人员',
  reviewer: '审批人员'
}

const statusColors: Record<string, string> = {
  '启用': 'bg-green-100 text-green-700',
  '禁用': 'bg-gray-100 text-gray-600'
}

const statusLabels: Record<string, string> = {
  '启用': '启用',
  '禁用': '禁用'
}

const handleDelete = async (accountId: string, username: string) => {
  if (username === 'admin') {
    alert('管理员账户不可删除')
    return
  }
  
  if (!confirm('确定要删除该账户吗？')) return
  
  try {
    const response = await deleteAccount(accountId)
    if (response.code === 0) {
      loadAccounts()
    }
  } catch (error) {
    alert(error instanceof Error ? error.message : '删除失败')
  }
}

const toggleStatus = async (account: Account) => {
  if (account.username === 'admin') {
    alert('管理员账户不可禁用')
    return
  }
  
  const newStatus = account.status === '启用' ? '禁用' : '启用'
  
  try {
    const response = await updateAccountStatus(account.account_id, newStatus)
    if (response.code === 0) {
      loadAccounts()
    }
  } catch (error) {
    alert(error instanceof Error ? error.message : '操作失败')
  }
}
</script>

<template>
  <div class="space-y-8">
    <!-- 顶部 -->
    <header class="flex justify-between items-end">
      <div>
        <h2 class="text-3xl font-bold text-gray-900">账户管理</h2>
        <p class="text-gray-500 mt-1">管理系统所有操作员账户</p>
      </div>
      <button 
        @click="router.push('/admin/accounts/new')"
        class="px-5 py-2.5 bg-blue-600 text-white rounded-xl flex items-center gap-2 hover:bg-blue-700 transition-colors"
      >
        <UserPlus class="w-4 h-4" />
        新建账户
      </button>
    </header>

    <!-- 搜索栏 -->
    <div class="relative">
      <Search class="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
      <input 
        v-model="searchQuery"
        type="text" 
        placeholder="搜索用户名或姓名..."
        class="w-full pl-12 pr-4 py-3 bg-gray-50 border border-gray-100 rounded-xl focus:bg-white focus:border-blue-200 outline-none"
      />
    </div>

    <!-- 加载状态 -->
    <div v-if="isLoading" class="py-16 text-center">
      <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
      <p class="text-gray-500 mt-4">加载中...</p>
    </div>

    <!-- 账户列表 -->
    <div v-else class="bg-gray-50/50 rounded-[1.5rem] border border-gray-100 overflow-hidden">
      <table class="w-full">
        <thead>
          <tr class="border-b border-gray-100 bg-white/50">
            <th class="text-left px-6 py-4 text-sm font-semibold text-gray-500">账户信息</th>
            <th class="text-left px-6 py-4 text-sm font-semibold text-gray-500">角色</th>
            <th class="text-left px-6 py-4 text-sm font-semibold text-gray-500">状态</th>
            <th class="text-left px-6 py-4 text-sm font-semibold text-gray-500">创建时间</th>
            <th class="text-left px-6 py-4 text-sm font-semibold text-gray-500">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="account in filteredAccounts()" :key="account.account_id" class="border-b border-gray-100/50 hover:bg-white/50">
            <td class="px-6 py-4">
              <div>
                <div class="font-semibold text-gray-900">{{ account.display_name }}</div>
                <div class="text-sm text-gray-500">{{ account.username }}</div>
              </div>
            </td>
            <td class="px-6 py-4">
              <span class="px-3 py-1 bg-blue-50 text-blue-700 rounded-full text-sm font-medium">
                {{ roleLabels[account.role] }}
              </span>
            </td>
            <td class="px-6 py-4">
              <span :class="['px-3 py-1 rounded-full text-sm font-medium', statusColors[account.status]]">
                {{ statusLabels[account.status] }}
              </span>
            </td>
            <td class="px-6 py-4">
              <span class="text-sm text-gray-500">{{ new Date(account.created_at).toLocaleString('zh-CN') }}</span>
            </td>
            <td class="px-6 py-4">
              <div class="flex items-center gap-2">
                <button 
                  @click="toggleStatus(account)"
                  :disabled="account.username === 'admin'"
                  :class="[
                    'p-2 rounded-lg transition-colors',
                    account.status === '启用' ? 'hover:bg-gray-100 text-gray-600' : 'hover:bg-green-50 text-green-600',
                    account.username === 'admin' ? 'opacity-30 cursor-not-allowed' : ''
                  ]"
                  :title="account.username === 'admin' ? '管理员不可禁用' : (account.status === '启用' ? '禁用账户' : '启用账户')"
                >
                  <Power class="w-4 h-4" />
                </button>
                <button 
                  @click="handleDelete(account.account_id, account.username)"
                  :disabled="account.username === 'admin'"
                  :class="[
                    'p-2 rounded-lg transition-colors',
                    account.username === 'admin' ? 'opacity-30 cursor-not-allowed' : 'hover:bg-red-50 text-red-500'
                  ]"
                  :title="account.username === 'admin' ? '管理员不可删除' : '删除账户'"
                >
                  <Trash2 class="w-4 h-4" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
      
      <!-- 空状态 -->
      <div v-if="filteredAccounts().length === 0" class="py-16 text-center">
        <div class="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <UserPlus class="w-8 h-8 text-gray-400" />
        </div>
        <p class="text-gray-500">暂无账户记录</p>
        <button 
          @click="router.push('/admin/accounts/new')"
          class="mt-4 text-blue-600 font-medium hover:text-blue-700"
        >
          创建第一个账户
        </button>
      </div>
    </div>
  </div>
</template>
