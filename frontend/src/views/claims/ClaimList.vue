<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { FileText, Search, ChevronRight, Clock, User, AlertCircle } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { getClaims, type ClaimListItem } from '../../api/client'

const router = useRouter()
const searchQuery = ref('')
const claims = ref<ClaimListItem[]>([])
const isLoading = ref(true)
const currentPage = ref(1)
const totalPages = ref(1)

const loadClaims = async () => {
  isLoading.value = true
  try {
    const response = await getClaims({
      page: currentPage.value,
      page_size: 1000
    })
    if (response.code === 0) {
      claims.value = response.data.items
      totalPages.value = response.data.page.total_pages
    }
  } catch (error) {
    console.error('Failed to load claims:', error)
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  loadClaims()
})

const filteredClaims = computed(() => {
  if (!searchQuery.value) return claims.value
  const query = searchQuery.value.toLowerCase()
  return claims.value.filter(
    c => c.claim_id.toLowerCase().includes(query) || 
         c.applicant.applicant_name.toLowerCase().includes(query) ||
         (c.source_claim_no && c.source_claim_no.toLowerCase().includes(query))
  )
})

const riskColors: Record<string, string> = {
  '低': 'bg-green-100 text-green-700',
  '中': 'bg-amber-100 text-amber-700',
  '高': 'bg-red-100 text-red-700'
}

const statusColors: Record<string, string> = {
  '待审核': 'bg-blue-100 text-blue-700',
  '已通过': 'bg-green-100 text-green-700',
  '待补件': 'bg-amber-100 text-amber-700',
  '已完成': 'bg-gray-100 text-gray-600',
  '已终结': 'bg-gray-100 text-gray-600'
}

const getTotalAmount = (claim: ClaimListItem): number => {
  return claim.latest_submission.total_amount ?? 0
}
</script>

<template>
  <div class="space-y-8">
    <!-- 顶部 -->
    <header class="flex justify-between items-center">
      <div>
        <h2 class="text-3xl font-bold text-gray-900 tracking-tight">案件大厅</h2>
        <p class="text-gray-500 mt-1">系统全量案件查询与追踪</p>
      </div>
      <div class="relative">
        <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <input 
          v-model="searchQuery"
          type="text" 
          placeholder="搜索案件编号、申请人..." 
          class="pl-9 pr-4 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm focus:bg-white focus:border-blue-200 outline-none w-72" 
        />
      </div>
    </header>

    <!-- 统计卡片 -->
    <div class="grid grid-cols-4 gap-4">
      <div class="p-5 bg-gray-50 rounded-xl border border-gray-100">
        <div class="text-2xl font-bold text-gray-900">{{ claims.length }}</div>
        <div class="text-sm text-gray-500">总案件数</div>
      </div>
      <div class="p-5 bg-blue-50 rounded-xl border border-blue-100">
        <div class="text-2xl font-bold text-blue-600">{{ claims.filter(c => c.process_status === '待审核').length }}</div>
        <div class="text-sm text-blue-500">待审核</div>
      </div>
      <div class="p-5 bg-green-50 rounded-xl border border-green-100">
        <div class="text-2xl font-bold text-green-600">{{ claims.filter(c => c.process_status === '已通过' || c.process_status === '已完成').length }}</div>
        <div class="text-sm text-green-500">已通过</div>
      </div>
      <div class="p-5 bg-gray-50 rounded-xl border border-gray-100">
        <div class="text-2xl font-bold text-gray-600">{{ claims.filter(c => c.process_status === '已终结').length }}</div>
        <div class="text-sm text-gray-500">已终结</div>
      </div>
    </div>

    <!-- 案件列表 -->
    <div v-if="isLoading" class="py-16 text-center">
      <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
      <p class="text-gray-500 mt-4">加载中...</p>
    </div>

    <div v-else class="space-y-3">
      <div 
        v-for="claim in filteredClaims" 
        :key="claim.claim_id" 
        @click="router.push(`/claims/${claim.claim_id}`)"
        class="p-5 bg-white border border-gray-100 rounded-xl shadow-sm hover:shadow-md cursor-pointer transition-all group"
      >
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-4">
            <div class="w-12 h-12 bg-blue-50 rounded-xl flex items-center justify-center">
              <FileText class="w-6 h-6 text-blue-600" />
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
              <span :class="['px-3 py-1 text-xs font-medium rounded-full', statusColors[claim.process_status] || 'bg-gray-100 text-gray-600']">
                {{ claim.process_status }}
              </span>
            </div>
            <ChevronRight class="w-5 h-5 text-gray-300 group-hover:text-blue-500 transition-colors" />
          </div>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="filteredClaims.length === 0" class="py-16 text-center">
        <div class="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <AlertCircle class="w-8 h-8 text-gray-400" />
        </div>
        <p class="text-gray-500">未找到匹配的案件</p>
      </div>
    </div>
  </div>
</template>
