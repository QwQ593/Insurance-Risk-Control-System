<script setup lang="ts">import type { User, Role } from '../types';
import { ref } from 'vue';
import { Search, Bell, ChevronDown, UserCircle, Settings, LogOut, X } from 'lucide-vue-next';
const props = defineProps<{
 user: User;
 originalRole: Role | null;
}>();
const emit = defineEmits<{
 (e: 'update:role', role: Role): void;
}>();
const isDropdownOpen = ref(false);
const isProfileModalOpen = ref(false);
const roles: Role[] = ['manager', 'entry_clerk', 'reviewer'];
const roleLabels: Record<Role, string> = {
 manager: '管理看板',
 entry_clerk: '案件录入',
 reviewer: '审核专家'
};
// 修改个人信息表单
const profileForm = ref({
 display_name: props.user.display_name,
 password: '',
 confirmPassword: ''
});
const errors = ref<Record<string, string>>({});
const successMsg = ref('');
const handleLogout = () => {
 localStorage.removeItem('user');
 window.location.href = '/login';
};
const toggleDropdown = () => {
 isDropdownOpen.value = !isDropdownOpen.value;
};
const openProfile = () => {
 isDropdownOpen.value = false;
 isProfileModalOpen.value = true;
 profileForm.value = {
 display_name: props.user.display_name,
 password: '',
 confirmPassword: ''
 };
 errors.value = {};
 successMsg.value = '';
};
const closeProfile = () => {
 isProfileModalOpen.value = false;
};
const saveProfile = () => {
 errors.value = {};
 // 验证
 if (!profileForm.value.display_name.trim()) {
 errors.value.display_name = '请输入显示姓名';
 }
 if (profileForm.value.password) {
 if (profileForm.value.password.length < 6) {
 errors.value.password = '密码至少6个字符';
 }
 if (profileForm.value.password !== profileForm.value.confirmPassword) {
 errors.value.confirmPassword = '两次输入的密码不一致';
 }
 }
 if (Object.keys(errors.value).length > 0)
 return;
 // 保存到本地存储
 const accounts = JSON.parse(localStorage.getItem('accounts') || '[]');
 const accountIndex = accounts.findIndex((acc: User) => acc.username === props.user.username);
 if (accountIndex !== -1) {
 accounts[accountIndex].display_name = profileForm.value.display_name;
 if (profileForm.value.password) {
 accounts[accountIndex].password = profileForm.value.password;
 }
 localStorage.setItem('accounts', JSON.stringify(accounts));
 }
 // 更新当前用户
 const user = { ...props.user, display_name: profileForm.value.display_name };
 localStorage.setItem('user', JSON.stringify(user));
 successMsg.value = '个人信息更新成功！';
 setTimeout(() => {
 closeProfile();
 window.location.reload();
 }, 1500);
};
</script>

<template>
  <header class="h-16 bg-white/60 backdrop-blur-xl border-b border-white/20 px-6 flex items-center justify-between sticky top-0 z-50 shadow-sm/5">
    <div class="flex items-center gap-8">
      <div class="flex items-center gap-2.5">
        <div class="w-8 h-8 bg-blue-600 rounded-xl flex items-center justify-center text-white font-bold text-xl shadow-lg shadow-blue-500/20">卫</div>
        <h1 class="text-lg font-bold tracking-tight text-gray-950">保险风控<span class="text-blue-600 font-medium">·卫士</span></h1>
      </div>
      
      <div class="relative group">
        <Search class="absolute left-3.5 top-1/2 -translate-y-1/2 w-4.5 h-4.5 text-gray-400 group-focus-within:text-blue-500 transition-colors" />
        <input 
          type="text" 
          placeholder="搜索案件编号、客户名..." 
          class="w-72 pl-11 pr-4 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm focus:bg-white focus:border-blue-200 focus:ring-4 focus:ring-blue-100 outline-none transition-all shadow-inner"
        />
      </div>
    </div>

    <div class="flex items-center gap-4">
      <!-- 只有原始角色是管理员的用户可以切换角色 -->
      <div v-if="props.originalRole === 'manager'" class="flex items-center gap-1.5 bg-gray-100 p-1 rounded-xl border border-gray-200/50 shadow-inner">
        <button
          v-for="role in roles"
          :key="role"
          @click="emit('update:role', role)"
          :class="[
            'px-4 py-2 text-xs font-semibold rounded-lg transition-all duration-300 ease-out uppercase tracking-wider',
            props.user.role === role 
              ? 'bg-white text-blue-700 shadow-md ring-1 ring-black/5' 
              : 'text-gray-500 hover:text-gray-900 hover:bg-gray-200/50'
          ]"
        >
          {{ roleLabels[role] }}
        </button>
      </div>

      <div class="flex items-center gap-2" :class="props.user.role === 'manager' ? 'pl-4 border-l border-gray-100' : ''">
        <button class="w-10 h-10 rounded-full flex items-center justify-center text-gray-400 hover:bg-gray-100 hover:text-gray-600 transition-colors">
          <Bell class="w-5 h-5" />
        </button>
        
        <!-- 用户下拉菜单 -->
        <div class="relative">
          <button 
            @click="toggleDropdown"
            class="flex items-center gap-2.5 cursor-pointer group p-1 pr-3 rounded-full hover:bg-gray-50 transition-colors"
          >
            <UserCircle class="w-9 h-9 text-gray-300 group-hover:text-blue-500 transition-colors" />
            <div class="text-left">
              <div class="text-sm font-semibold text-gray-950">{{ props.user.display_name || 'Admin' }}</div>
              <div class="text-xs text-gray-500">{{ roleLabels[props.user.role] }}</div>
            </div>
            <ChevronDown :class="['w-4 h-4 text-gray-400 mt-1 transition-transform', isDropdownOpen ? 'rotate-180' : '']" />
          </button>
          
          <!-- 下拉菜单内容 -->
          <div 
            v-if="isDropdownOpen"
            class="absolute right-0 top-full mt-2 w-48 bg-white rounded-xl shadow-lg border border-gray-100 py-2 z-50"
          >
            <button 
              @click="openProfile"
              class="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <UserCircle class="w-4 h-4" />
              <span>个人信息</span>
            </button>
            <button 
              class="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <Settings class="w-4 h-4" />
              <span>系统设置</span>
            </button>
            <div class="border-t border-gray-100 my-2"></div>
            <button 
              @click="handleLogout"
              class="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-red-500 hover:bg-red-50 transition-colors"
            >
              <LogOut class="w-4 h-4" />
              <span>退出登录</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </header>

  <!-- 个人信息弹窗 -->
  <div v-if="isProfileModalOpen" class="fixed inset-0 bg-black/50 flex items-center justify-center z-[100]">
    <div class="bg-white rounded-2xl w-full max-w-md mx-4 shadow-2xl">
      <!-- 弹窗头部 -->
      <div class="flex items-center justify-between px-6 py-4 border-b border-gray-100">
        <h3 class="text-lg font-bold text-gray-900">个人信息</h3>
        <button @click="closeProfile" class="w-8 h-8 rounded-full flex items-center justify-center hover:bg-gray-100 transition-colors">
          <X class="w-5 h-5 text-gray-500" />
        </button>
      </div>
      
      <!-- 弹窗内容 -->
      <div class="p-6 space-y-5">
        <!-- 用户头像和基本信息 -->
        <div class="flex flex-col items-center">
          <div class="w-20 h-20 bg-blue-100 rounded-full flex items-center justify-center mb-3">
            <UserCircle class="w-12 h-12 text-blue-500" />
          </div>
          <div class="text-center">
            <div class="font-bold text-gray-900">{{ props.user.username }}</div>
            <div class="text-sm text-gray-500">{{ roleLabels[props.user.role] }}</div>
          </div>
        </div>
        
        <!-- 表单 -->
        <div class="space-y-4">
          <!-- 显示姓名 -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">显示姓名</label>
            <input 
              v-model="profileForm.display_name"
              type="text"
              :class="[
                'w-full px-4 py-2.5 rounded-xl border text-sm outline-none transition-all',
                errors.display_name ? 'border-red-300 bg-red-50' : 'border-gray-200 focus:border-blue-300 focus:ring-4 focus:ring-blue-100'
              ]"
              placeholder="请输入显示姓名"
            />
            <p v-if="errors.display_name" class="mt-1 text-sm text-red-500">{{ errors.display_name }}</p>
          </div>
          
          <!-- 新密码 -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">新密码（留空则不修改）</label>
            <input 
              v-model="profileForm.password"
              type="password"
              :class="[
                'w-full px-4 py-2.5 rounded-xl border text-sm outline-none transition-all',
                errors.password ? 'border-red-300 bg-red-50' : 'border-gray-200 focus:border-blue-300 focus:ring-4 focus:ring-blue-100'
              ]"
              placeholder="请输入新密码"
            />
            <p v-if="errors.password" class="mt-1 text-sm text-red-500">{{ errors.password }}</p>
          </div>
          
          <!-- 确认密码 -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">确认密码</label>
            <input 
              v-model="profileForm.confirmPassword"
              type="password"
              :class="[
                'w-full px-4 py-2.5 rounded-xl border text-sm outline-none transition-all',
                errors.confirmPassword ? 'border-red-300 bg-red-50' : 'border-gray-200 focus:border-blue-300 focus:ring-4 focus:ring-blue-100'
              ]"
              placeholder="请再次输入密码"
            />
            <p v-if="errors.confirmPassword" class="mt-1 text-sm text-red-500">{{ errors.confirmPassword }}</p>
          </div>
        </div>
        
        <!-- 成功提示 -->
        <div v-if="successMsg" class="p-4 bg-green-50 rounded-xl text-green-700 text-sm font-medium">
          {{ successMsg }}
        </div>
      </div>
      
      <!-- 弹窗底部 -->
      <div class="flex gap-3 px-6 py-4 border-t border-gray-100">
        <button 
          @click="closeProfile"
          class="flex-1 px-4 py-2.5 bg-gray-100 text-gray-700 rounded-xl font-medium hover:bg-gray-200 transition-colors"
        >
          取消
        </button>
        <button 
          @click="saveProfile"
          class="flex-1 px-4 py-2.5 bg-blue-600 text-white rounded-xl font-medium hover:bg-blue-700 transition-colors"
        >
          保存
        </button>
      </div>
    </div>
  </div>
</template>