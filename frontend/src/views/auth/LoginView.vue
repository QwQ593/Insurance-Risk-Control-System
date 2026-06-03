<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ShieldCheck, ArrowRight, AlertCircle } from 'lucide-vue-next'
import { login } from '../../api/client'

const router = useRouter()
const username = ref('')
const password = ref('')
const errorMsg = ref('')
const isLoading = ref(false)

const handleLogin = async () => {
  isLoading.value = true
  errorMsg.value = ''
  
  try {
    const response = await login(username.value, password.value)
    
    if (response.code === 0 && response.data) {
      const user = {
        account_id: response.data.account_id,
        username: response.data.username,
        display_name: response.data.display_name,
        role: response.data.role,
        status: response.data.status
      }
      localStorage.setItem('user', JSON.stringify(user))
      router.push('/')
    } else {
      errorMsg.value = response.message || '登录失败，请检查用户名和密码'
    }
  } catch (error) {
    errorMsg.value = error instanceof Error ? error.message : '登录失败，请稍后重试'
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div class="h-screen w-screen flex items-center justify-center bg-gradient-to-br from-gray-50 to-blue-50/50">
    <div class="w-full max-w-md p-10 bg-white rounded-[2.5rem] shadow-[0_32px_64px_-12px_rgba(0,0,0,0.05)] border border-gray-100">
      
      <div class="flex items-center gap-3 mb-10 justify-center">
        <div class="w-10 h-10 bg-blue-600 rounded-2xl flex items-center justify-center text-white font-bold text-xl shadow-lg shadow-blue-500/20">卫</div>
        <h1 class="text-2xl font-bold tracking-tight text-gray-900">保险风控<span class="text-blue-600 font-medium">·卫士</span></h1>
      </div>

      <form @submit.prevent="handleLogin" class="space-y-6">
        <div>
          <label class="block text-xs font-bold text-gray-400 uppercase tracking-widest mb-2 ml-1">用户名</label>
          <input 
            v-model="username" 
            type="text" 
            required 
            placeholder="输入用户名" 
            :class="[
              'w-full px-5 py-3.5 rounded-2xl text-sm focus:outline-none transition-all',
              errorMsg ? 'bg-red-50/50 border-red-200 focus:border-red-300' : 'bg-gray-50 border border-gray-100 focus:bg-white focus:border-blue-300'
            ]"
          />
        </div>

        <div>
          <label class="block text-xs font-bold text-gray-400 uppercase tracking-widest mb-2 ml-1">密码</label>
          <input 
            v-model="password" 
            type="password" 
            required 
            placeholder="输入密码" 
            :class="[
              'w-full px-5 py-3.5 rounded-2xl text-sm focus:outline-none transition-all',
              errorMsg ? 'bg-red-50/50 border-red-200 focus:border-red-300' : 'bg-gray-50 border border-gray-100 focus:bg-white focus:border-blue-300'
            ]"
          />
        </div>

        <div v-if="errorMsg" class="flex items-center gap-2 text-red-500 text-sm font-medium px-1">
          <AlertCircle class="w-4 h-4" />
          {{ errorMsg }}
        </div>

        <button 
          type="submit" 
          :disabled="isLoading"
          class="w-full py-3.5 mt-4 bg-blue-600 text-white font-bold rounded-2xl shadow-lg shadow-blue-500/30 hover:bg-blue-700 hover:-translate-y-0.5 transition-all flex items-center justify-center gap-2 disabled:opacity-50"
        >
          <span v-if="!isLoading">安全登录</span>
          <span v-else>验证中...</span>
          <ArrowRight v-if="!isLoading" class="w-4 h-4" />
        </button>
      </form>

      <div class="mt-8 flex items-center justify-center gap-2 text-gray-400">
        <ShieldCheck class="w-4 h-4" />
        <span class="text-[10px] uppercase tracking-widest font-bold">全链路加密认证通道</span>
      </div>

      <!-- 测试提示 -->
      <div class="mt-6 p-4 bg-gray-50 rounded-xl">
        <p class="text-xs text-gray-500 font-medium mb-2">测试账户：</p>
        <div class="space-y-1 text-[11px] text-gray-400">
          <p><span class="font-semibold text-gray-600">admin</span> / 123456 - 管理人员</p>
          <p><span class="font-semibold text-gray-600">entry</span> / 123456 - 案件录入</p>
          <p><span class="font-semibold text-gray-600">review</span> / 123456 - 审批人员</p>
        </div>
      </div>
    </div>
  </div>
</template>
