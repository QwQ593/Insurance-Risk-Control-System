<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, UserPlus, Save, AlertCircle } from 'lucide-vue-next'
import { createAccount, getRoles, type Role } from '../../api/client'

const router = useRouter()
const form = ref({
  username: '',
  display_name: '',
  role: 'entry_clerk' as Role,
  password: '',
  confirmPassword: ''
})
const errors = ref<Record<string, string>>({})
const showSuccess = ref(false)
const roleOptions = ref<{ value: string; label: string; desc: string }[]>([])

onMounted(() => {
  loadRoles()
})

const loadRoles = async () => {
  try {
    const response = await getRoles()
    if (response.code === 0) {
      roleOptions.value = response.data.map(r => ({
        value: r.value,
        label: r.label,
        desc: getRoleDesc(r.value)
      }))
    }
  } catch {
    roleOptions.value = [
      { value: 'manager', label: '管理人员', desc: '系统管理、账户维护、业务看板' },
      { value: 'entry_clerk', label: '案件录入', desc: '录入新案件信息' },
      { value: 'reviewer', label: '审批人员', desc: '审核案件、通过/退回审批' }
    ]
  }
}

const getRoleDesc = (role: string): string => {
  const descMap: Record<string, string> = {
    manager: '系统管理、账户维护、业务看板',
    entry_clerk: '录入新案件信息',
    reviewer: '审核案件、通过/退回审批'
  }
  return descMap[role] || ''
}

const validate = () => {
  errors.value = {}
  
  if (!form.value.username.trim()) {
    errors.value.username = '请输入用户名'
  } else if (form.value.username.length < 3) {
    errors.value.username = '用户名至少3个字符'
  }
  
  if (!form.value.display_name.trim()) {
    errors.value.display_name = '请输入显示姓名'
  }
  
  if (!form.value.password) {
    errors.value.password = '请设置初始密码'
  } else if (form.value.password.length < 6) {
    errors.value.password = '密码至少6个字符'
  }
  
  if (form.value.password !== form.value.confirmPassword) {
    errors.value.confirmPassword = '两次输入的密码不一致'
  }
  
  return Object.keys(errors.value).length === 0
}

const handleSubmit = async () => {
  if (!validate()) return
  
  try {
    const response = await createAccount({
      username: form.value.username,
      display_name: form.value.display_name,
      role: form.value.role,
      password: form.value.password
    })
    
    if (response.code === 0) {
      showSuccess.value = true
      setTimeout(() => {
        router.push('/admin/accounts')
      }, 1500)
    } else {
      errors.value.submit = response.message || '创建失败'
    }
  } catch (error) {
    const errMsg = error instanceof Error ? error.message : '创建失败'
    if (errMsg.includes('422') || errMsg.includes('管理员')) {
      errors.value.role = '不允许创建第二个管理员账户'
    } else if (errMsg.includes('用户名')) {
      errors.value.username = '用户名已存在'
    } else {
      errors.value.submit = errMsg
    }
  }
}
</script>

<template>
  <div class="space-y-8">
    <!-- 顶部导航 -->
    <header class="flex items-center gap-4">
      <button @click="router.back()" class="p-2 hover:bg-gray-100 rounded-xl transition-colors">
        <ArrowLeft class="w-5 h-5 text-gray-600" />
      </button>
      <div>
        <h2 class="text-2xl font-bold text-gray-900">创建新账户</h2>
        <p class="text-gray-500 text-sm mt-1">为系统添加新的操作员账号</p>
      </div>
    </header>

    <!-- 成功提示 -->
    <div v-if="showSuccess" class="bg-green-50 border border-green-100 rounded-2xl p-6 flex items-center gap-4">
      <div class="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center">
        <Save class="w-6 h-6 text-green-600" />
      </div>
      <div>
        <h3 class="font-bold text-green-800">账户创建成功</h3>
        <p class="text-green-600 text-sm">即将返回账户列表...</p>
      </div>
    </div>

    <!-- 表单 -->
    <div class="bg-gray-50/50 rounded-[1.5rem] p-8 border border-gray-100">
      <form @submit.prevent="handleSubmit" class="space-y-6">
        <!-- 用户名 -->
        <div>
          <label class="block text-sm font-semibold text-gray-700 mb-2">用户名</label>
          <input 
            v-model="form.username" 
            type="text" 
            placeholder="输入用户名（3-20字符）"
            :class="[
              'w-full px-4 py-3 rounded-xl border transition-all outline-none',
              errors.username ? 'border-red-200 bg-red-50/50 focus:border-red-300' : 'border-gray-200 bg-white focus:border-blue-200'
            ]"
          />
          <p v-if="errors.username" class="text-red-500 text-xs mt-2 flex items-center gap-1">
            <AlertCircle class="w-3 h-3" /> {{ errors.username }}
          </p>
        </div>

        <!-- 显示姓名 -->
        <div>
          <label class="block text-sm font-semibold text-gray-700 mb-2">显示姓名</label>
          <input 
            v-model="form.display_name" 
            type="text" 
            placeholder="输入显示姓名"
            :class="[
              'w-full px-4 py-3 rounded-xl border transition-all outline-none',
              errors.display_name ? 'border-red-200 bg-red-50/50 focus:border-red-300' : 'border-gray-200 bg-white focus:border-blue-200'
            ]"
          />
          <p v-if="errors.display_name" class="text-red-500 text-xs mt-2 flex items-center gap-1">
            <AlertCircle class="w-3 h-3" /> {{ errors.display_name }}
          </p>
        </div>

        <!-- 角色选择 -->
        <div>
          <label class="block text-sm font-semibold text-gray-700 mb-3">角色分配</label>
          <div class="grid gap-3">
            <label 
              v-for="option in roleOptions" 
              :key="option.value"
              :class="[
                'flex items-center gap-4 p-4 rounded-xl border cursor-pointer transition-all',
                form.role === option.value 
                  ? 'border-blue-300 bg-blue-50/50 ring-2 ring-blue-100' 
                  : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
              ]"
            >
              <input 
                v-model="form.role" 
                type="radio" 
                :value="option.value" 
                class="w-5 h-5 text-blue-600"
              />
              <div>
                <div class="font-semibold text-gray-800">{{ option.label }}</div>
                <div class="text-sm text-gray-500">{{ option.desc }}</div>
              </div>
            </label>
          </div>
          <p v-if="errors.role" class="text-red-500 text-xs mt-2 flex items-center gap-1">
            <AlertCircle class="w-3 h-3" /> {{ errors.role }}
          </p>
        </div>

        <!-- 密码 -->
        <div>
          <label class="block text-sm font-semibold text-gray-700 mb-2">初始密码</label>
          <input 
            v-model="form.password" 
            type="password" 
            placeholder="设置初始密码（至少6位）"
            :class="[
              'w-full px-4 py-3 rounded-xl border transition-all outline-none',
              errors.password ? 'border-red-200 bg-red-50/50 focus:border-red-300' : 'border-gray-200 bg-white focus:border-blue-200'
            ]"
          />
          <p v-if="errors.password" class="text-red-500 text-xs mt-2 flex items-center gap-1">
            <AlertCircle class="w-3 h-3" /> {{ errors.password }}
          </p>
        </div>

        <!-- 确认密码 -->
        <div>
          <label class="block text-sm font-semibold text-gray-700 mb-2">确认密码</label>
          <input 
            v-model="form.confirmPassword" 
            type="password" 
            placeholder="再次输入密码"
            :class="[
              'w-full px-4 py-3 rounded-xl border transition-all outline-none',
              errors.confirmPassword ? 'border-red-200 bg-red-50/50 focus:border-red-300' : 'border-gray-200 bg-white focus:border-blue-200'
            ]"
          />
          <p v-if="errors.confirmPassword" class="text-red-500 text-xs mt-2 flex items-center gap-1">
            <AlertCircle class="w-3 h-3" /> {{ errors.confirmPassword }}
          </p>
        </div>

        <!-- 提交错误 -->
        <p v-if="errors.submit" class="text-red-500 text-sm flex items-center gap-1">
          <AlertCircle class="w-4 h-4" /> {{ errors.submit }}
        </p>

        <!-- 提交按钮 -->
        <div class="flex gap-4 pt-4">
          <button 
            type="button" 
            @click="router.back()"
            class="flex-1 py-3 border border-gray-200 text-gray-600 rounded-xl font-semibold hover:bg-gray-50 transition-colors"
          >
            取消
          </button>
          <button 
            type="submit"
            class="flex-1 py-3 bg-blue-600 text-white rounded-xl font-semibold hover:bg-blue-700 transition-colors flex items-center justify-center gap-2"
          >
            <UserPlus class="w-5 h-5" />
            创建账户
          </button>
        </div>
      </form>
    </div>
  </div>
</template>
