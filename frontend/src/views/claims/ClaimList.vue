<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { FileText, Search, ChevronRight, Clock, User, AlertCircle, ChevronLeft, ArrowUpDown, Hash, ShieldCheck } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { getClaims, type ClaimListItem } from '../../api/client'

const router = useRouter()
const searchQuery = ref('')
const claims = ref<ClaimListItem[]>([])
const isLoading = ref(true)
const currentPage = ref(1)
const totalPages = ref(1)
const totalItems = ref(0)
const pageSize = 15

// ── 筛选与排序 ──
const filterStatus = ref<string>('')
const filterRisk = ref<string>('')
const sortBy = ref<'time' | 'amount' | 'risk'>('time')

const statusOptions = [
  { value: '', label: '全部状态' },
  { value: '待审核', label: '待审核' },
  { value: '已完成', label: '已完成' },
  { value: '已终结', label: '已终结' },
]

const riskOptions = [
  { value: '', label: '全部风险' },
  { value: '高', label: '高风险' },
  { value: '中', label: '中风险' },
  { value: '低', label: '低风险' },
]

const sortOptions = [
  { value: 'time', label: '按时间' },
  { value: 'amount', label: '按金额' },
  { value: 'risk', label: '按风险' },
]

const loadClaims = async () => {
  isLoading.value = true
  try {
    const response = await getClaims({
      page: currentPage.value,
      page_size: pageSize,
      process_status: filterStatus.value || undefined,
      overall_level: filterRisk.value || undefined,
      query: searchQuery.value || undefined,
    })
    if (response.code === 0) {
      claims.value = response.data.items
      totalPages.value = response.data.page.total_pages
      totalItems.value = response.data.page.total
    }
  } catch (error) {
    console.error('Failed to load claims:', error)
  } finally {
    isLoading.value = false
  }
}

// 筛选/排序/搜索变化时重置到第一页并重新加载
watch([filterStatus, filterRisk, sortBy], () => {
  currentPage.value = 1
  loadClaims()
})

let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(searchQuery, () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    currentPage.value = 1
    loadClaims()
  }, 300)
})

onMounted(() => {
  loadClaims()
})

// ── 前端排序（后端不支持的排序维度） ──
const sortedClaims = computed(() => {
  const list = [...claims.value]
  if (sortBy.value === 'amount') {
    list.sort((a, b) => (b.latest_submission.total_amount ?? 0) - (a.latest_submission.total_amount ?? 0))
  } else if (sortBy.value === 'risk') {
    const riskOrder: Record<string, number> = { '高': 3, '中': 2, '低': 1 }
    list.sort((a, b) => (riskOrder[b.latest_submission.overall_level] ?? 0) - (riskOrder[a.latest_submission.overall_level] ?? 0))
  }
  // 'time' 保持后端返回顺序
  return list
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

const getRiskScore = (claim: ClaimListItem): number => {
  return claim.latest_submission.overall_score ?? 0
}

// ── 分页 ──
const goToPage = (page: number) => {
  if (page < 1 || page > totalPages.value) return
  currentPage.value = page
  loadClaims()
}

const pageNumbers = computed(() => {
  const total = totalPages.value
  const current = currentPage.value
  const pages: number[] = []
  const maxVisible = 7
  let start = Math.max(1, current - Math.floor(maxVisible / 2))
  let end = Math.min(total, start + maxVisible - 1)
  if (end - start + 1 < maxVisible) {
    start = Math.max(1, end - maxVisible + 1)
  }
  for (let i = start; i <= end; i++) {
    pages.push(i)
  }
  return pages
})
</script>

<template>
  <div class="space-y-6">
    <!-- 顶部 -->
    <header class="flex justify-between items-center">
      <div>
        <h2 class="text-3xl font-bold text-gray-900 tracking-tight">案件大厅</h2>
        <p class="text-gray-500 mt-1">系统全量案件查询与追踪 · 共 <span class="font-bold text-gray-700">{{ totalItems }}</span> 条</p>
      </div>
    </header>

    <!-- 筛选栏 -->
    <div class="flex items-center gap-3 flex-wrap">
      <!-- 搜索 -->
      <div class="relative flex-1 min-w-[200px] max-w-xs">
        <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <input 
          v-model="searchQuery"
          type="text" 
          placeholder="搜索案件编号、申请人..." 
          class="w-full pl-9 pr-4 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm focus:bg-white focus:border-blue-200 outline-none" 
        />
      </div>

      <!-- 状态筛选 -->
      <div class="flex gap-1 p-1 bg-gray-100 rounded-xl">
        <button
          v-for="opt in statusOptions" :key="opt.value"
          @click="filterStatus = opt.value"
          :class="[
            'px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
            filterStatus === opt.value ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'
          ]"
        >
          {{ opt.label }}
        </button>
      </div>

      <!-- 风险筛选 -->
      <div class="flex gap-1 p-1 bg-gray-100 rounded-xl">
        <button
          v-for="opt in riskOptions" :key="opt.value"
          @click="filterRisk = opt.value"
          :class="[
            'px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
            filterRisk === opt.value ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'
          ]"
        >
          {{ opt.label }}
        </button>
      </div>

      <!-- 排序 -->
      <div class="flex items-center gap-1.5 text-sm text-gray-500">
        <ArrowUpDown class="w-4 h-4" />
        <select v-model="sortBy" class="bg-gray-50 border border-gray-100 rounded-lg px-2 py-1.5 text-xs font-medium outline-none focus:border-blue-200">
          <option v-for="opt in sortOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
        </select>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="isLoading" class="py-16 text-center">
      <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
      <p class="text-gray-500 mt-4">加载中...</p>
    </div>

    <!-- 案件列表 -->
    <div v-else class="space-y-3">
      <div 
        v-for="claim in sortedClaims" 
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
                <span v-if="claim.source_claim_no" class="text-xs text-gray-400 font-mono">{{ claim.source_claim_no }}</span>
              </div>
              <div class="flex items-center gap-4 mt-2 text-sm text-gray-500">
                <span class="flex items-center gap-1">
                  <User class="w-3.5 h-3.5" /> {{ claim.applicant.applicant_name }}
                </span>
                <span class="flex items-center gap-1">
                  <Clock class="w-3.5 h-3.5" /> {{ new Date(claim.latest_submission.created_at).toLocaleString('zh-CN') }}
                </span>
                <span class="flex items-center gap-1">
                  <Hash class="w-3.5 h-3.5" /> {{ claim.latest_submission.line_count }} 条明细
                </span>
                <span class="flex items-center gap-1">
                  <ShieldCheck class="w-3.5 h-3.5" /> 风险分 {{ getRiskScore(claim).toFixed(0) }}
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
      <div v-if="sortedClaims.length === 0" class="py-16 text-center">
        <div class="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <AlertCircle class="w-8 h-8 text-gray-400" />
        </div>
        <p class="text-gray-500">未找到匹配的案件</p>
      </div>
    </div>

    <!-- 分页控件 -->
    <div v-if="totalPages > 1" class="flex items-center justify-between pt-2">
      <p class="text-sm text-gray-500">
        第 {{ (currentPage - 1) * pageSize + 1 }}-{{ Math.min(currentPage * pageSize, totalItems) }} 条，共 {{ totalItems }} 条
      </p>
      <div class="flex items-center gap-1">
        <button 
          @click="goToPage(currentPage - 1)" 
          :disabled="currentPage <= 1"
          class="w-9 h-9 flex items-center justify-center rounded-lg text-sm hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
        >
          <ChevronLeft class="w-4 h-4" />
        </button>
        <button 
          v-for="page in pageNumbers" :key="page"
          @click="goToPage(page)"
          :class="[
            'w-9 h-9 flex items-center justify-center rounded-lg text-sm font-medium transition-colors',
            page === currentPage ? 'bg-blue-600 text-white' : 'hover:bg-gray-100 text-gray-600'
          ]"
        >
          {{ page }}
        </button>
        <button 
          @click="goToPage(currentPage + 1)" 
          :disabled="currentPage >= totalPages"
          class="w-9 h-9 flex items-center justify-center rounded-lg text-sm hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
        >
          <ChevronRight class="w-4 h-4" />
        </button>
      </div>
    </div>
  </div>
</template>
