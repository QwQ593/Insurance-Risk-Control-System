<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { AlertCircle, ShieldCheck, Clock, User, ArrowRight, Search } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { getPendingReviews, type ClaimListItem } from '../../api/client'

const router = useRouter()
const searchQuery = ref('')
const pendingClaims = ref<ClaimListItem[]>([])
const isLoading = ref(true)

const loadPendingClaims = async () => {
  isLoading.value = true
  try {
    const response = await getPendingReviews({
      page: 1,
      page_size: 20
    })
    if (response.code === 0) {
      pendingClaims.value = response.data.items
    }
  } catch (error) {
    console.error('Failed to load pending reviews:', error)
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  loadPendingClaims()
})

const filteredClaims = computed(() => {
  if (!searchQuery.value) return pendingClaims.value
  const query = searchQuery.value.toLowerCase()
  return pendingClaims.value.filter(
    c => c.claim_id.toLowerCase().includes(query) || c.applicant.applicant_name.toLowerCase().includes(query)
  )
})

const riskColors: Record<string, string> = {
  '低': 'bg-green-100 text-green-700',
  '中': 'bg-amber-100 text-amber-700',
  '高': 'bg-red-100 text-red-700'
}

const getTotalAmount = (claim: ClaimListItem): number => {
  return claim.latest_submission.line_count * 1000
}
</script>

<template>
  <div class="space-y-8">
    <!-- 顶部 -->
    <header class="flex justify-between items-center">
      <div>
        <h2 class="text-3xl font-bold text-gray-900 tracking-tight">待审核任务队列</h2>
        <p class="text-gray-500 mt-1">当前有 <span class="text-blue-600 font-bold">{{ pendingClaims.length }}</span> 个案件需要您的专业裁决</p>
      </div>
      <div class="relative">
        <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <input 
          v-model="searchQuery"
          type="text" 
          placeholder="搜索案件编号..." 
          class="pl-9 pr-4 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm focus:bg-white focus:border-blue-200 outline-none w-64" 
        />
      </div>
    </header>

    <!-- 统计卡片 -->
    <div class="grid grid-cols-3 gap-4">
      <div class="p-5 bg-blue-50 rounded-xl border border-blue-100">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
            <AlertCircle class="w-5 h-5 text-blue-600" />
          </div>
          <div>
            <div class="text-2xl font-bold text-blue-600">{{ pendingClaims.length }}</div>
            <div class="text-sm text-blue-500">待审核案件</div>
          </div>
        </div>
      </div>
      <div class="p-5 bg-red-50 rounded-xl border border-red-100">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
            <AlertCircle class="w-5 h-5 text-red-600" />
          </div>
          <div>
            <div class="text-2xl font-bold text-red-600">{{ pendingClaims.filter(c => c.latest_submission.overall_level === '高').length }}</div>
            <div class="text-sm text-red-500">高风险案件</div>
          </div>
        </div>
      </div>
      <div class="p-5 bg-amber-50 rounded-xl border border-amber-100">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 bg-amber-100 rounded-lg flex items-center justify-center">
            <Clock class="w-5 h-5 text-amber-600" />
          </div>
          <div>
            <div class="text-2xl font-bold text-amber-600">12</div>
            <div class="text-sm text-amber-500">平均处理时长(小时)</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="isLoading" class="py-16 text-center">
      <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
      <p class="text-gray-500 mt-4">加载中...</p>
    </div>

    <!-- 待审核列表 -->
    <div v-else class="space-y-3">
      <div 
        v-for="claim in filteredClaims" 
        :key="claim.claim_id" 
        :class="[
          'p-5 bg-white border rounded-xl shadow-sm hover:shadow-md cursor-pointer transition-all',
          claim.latest_submission.overall_level === '高' ? 'border-red-200' : 'border-gray-100'
        ]"
      >
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-4">
            <div :class="[
              'w-12 h-12 rounded-xl flex items-center justify-center',
              claim.latest_submission.overall_level === '高' ? 'bg-red-50' : 'bg-blue-50'
            ]">
              <AlertCircle v-if="claim.latest_submission.overall_level === '高'" class="w-6 h-6 text-red-500" />
              <ShieldCheck v-else class="w-6 h-6 text-blue-500" />
            </div>
            <div>
              <div class="flex items-center gap-3">
                <h3 class="font-bold text-gray-900">{{ claim.claim_id }}</h3>
                <span :class="['px-2.5 py-1 text-xs font-medium rounded-full', riskColors[claim.latest_submission.overall_level] || 'bg-gray-100 text-gray-600']">
                  {{ claim.latest_submission.overall_level }}风险
                </span>
              </div>
              <div class="flex items-center gap-4 mt-2 text-sm text-gray-500">
                <span class="flex items-center gap-1">
                  <User class="w-3.5 h-3.5" /> {{ claim.applicant.applicant_name }}
                </span>
                <span class="flex items-center gap-1">
                  <Clock class="w-3.5 h-3.5" /> {{ new Date(claim.latest_submission.created_at).toLocaleString('zh-CN') }}
                </span>
              </div>
            </div>
          </div>
          <div class="flex items-center gap-4">
            <div class="text-right">
              <div class="font-bold text-gray-900">¥{{ getTotalAmount(claim).toLocaleString() }}</div>
            </div>
            <button 
              @click="router.push(`/claims/${claim.claim_id}`)"
              class="flex items-center gap-2 px-5 py-2.5 bg-blue-600 text-white font-semibold rounded-xl hover:bg-blue-700 transition-colors"
            >
              进入审核
              <ArrowRight class="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="filteredClaims.length === 0" class="py-16 text-center">
        <div class="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <ShieldCheck class="w-8 h-8 text-green-500" />
        </div>
        <p class="text-gray-500">暂无待审核案件</p>
      </div>
    </div>
  </div>
</template>
