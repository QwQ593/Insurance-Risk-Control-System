<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { AlertCircle, ShieldCheck, Clock, User, ArrowRight, Search, ChevronLeft, ChevronRight, ArrowUpDown, Hash } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { getPendingReviews, type ClaimListItem } from '../../api/client'

const router = useRouter()
const searchQuery = ref('')
const pendingClaims = ref<ClaimListItem[]>([])
const allPendingClaims = ref<ClaimListItem[]>([])  // 全量数据，用于统计
const isLoading = ref(true)
const currentPage = ref(1)
const totalPages = ref(1)
const totalItems = ref(0)
const pageSize = 15

// ── 筛选与排序 ──
const filterRisk = ref<string>('')
const sortBy = ref<'time' | 'amount' | 'risk'>('time')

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

const loadPendingClaims = async () => {
  isLoading.value = true
  try {
    const response = await getPendingReviews({
      page: currentPage.value,
      page_size: pageSize,
      overall_level: filterRisk.value || undefined,
      query: searchQuery.value || undefined,
    })
    if (response.code === 0) {
      pendingClaims.value = response.data.items
      totalPages.value = response.data.page.total_pages
      totalItems.value = response.data.page.total
    }
  } catch (error) {
    console.error('Failed to load pending reviews:', error)
  } finally {
    isLoading.value = false
  }
}

watch([filterRisk, sortBy], () => {
  currentPage.value = 1
  loadPendingClaims()
})

let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(searchQuery, () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    currentPage.value = 1
    loadPendingClaims()
  }, 300)
})

onMounted(() => {
  loadStats()       // 全量统计（不受筛选影响）
  loadPendingClaims() // 分页列表
})

// ── 全量统计：加载所有待审核案件用于进度环 ──
const loadStats = async () => {
  try {
    const res = await getPendingReviews({ page: 1, page_size: 1000 })
    if (res.code === 0) {
      allPendingClaims.value = res.data.items
      totalItems.value = res.data.page.total
    }
  } catch (e) {
    console.error('Failed to load stats:', e)
  }
}

// ── 前端排序 ──
const sortedClaims = computed(() => {
  const list = [...pendingClaims.value]
  if (sortBy.value === 'amount') {
    list.sort((a, b) => (b.latest_submission.total_amount ?? 0) - (a.latest_submission.total_amount ?? 0))
  } else if (sortBy.value === 'risk') {
    const riskOrder: Record<string, number> = { '高': 3, '中': 2, '低': 1 }
    list.sort((a, b) => (riskOrder[b.latest_submission.overall_level] ?? 0) - (riskOrder[a.latest_submission.overall_level] ?? 0))
  }
  return list
})

const riskColors: Record<string, string> = {
  '低': 'bg-green-100 text-green-700',
  '中': 'bg-amber-100 text-amber-700',
  '高': 'bg-red-100 text-red-700'
}

const getTotalAmount = (claim: ClaimListItem): number => {
  return claim.latest_submission.total_amount ?? 0
}

const getRiskScore = (claim: ClaimListItem): number => {
  return claim.latest_submission.overall_score ?? 0
}

// ── 统计（基于全量数据） ──
const highRiskCount = computed(() => allPendingClaims.value.filter(c => c.latest_submission.overall_level === '高').length)
const mediumRiskCount = computed(() => allPendingClaims.value.filter(c => c.latest_submission.overall_level === '中').length)
const lowRiskCount = computed(() => allPendingClaims.value.filter(c => c.latest_submission.overall_level === '低').length)

// ── 环形图数据 ──
const ringData = computed(() => {
  const items = [
    { label: '高风险', count: highRiskCount.value, color: '#EF4444', colorLight: '#FEE2E2' },
    { label: '中风险', count: mediumRiskCount.value, color: '#F59E0B', colorLight: '#FEF3C7' },
    { label: '低风险', count: lowRiskCount.value, color: '#22C55E', colorLight: '#DCFCE7' },
  ]
  const total = items.reduce((s, i) => s + i.count, 0)
  // 计算每个段的起止角度（从12点钟方向开始，顺时针）
  let startAngle = -90
  return items.map(item => {
    const angle = total > 0 ? (item.count / total) * 360 : 0
    const endAngle = startAngle + angle
    const result = { ...item, startAngle, endAngle, pct: total > 0 ? (item.count / total * 100).toFixed(0) : '0' }
    startAngle = endAngle
    return result
  })
})

// SVG 弧线路径生成
function describeArc(x: number, y: number, r: number, startAngle: number, endAngle: number): string {
  const largeArc = endAngle - startAngle > 180 ? 1 : 0
  const rad1 = (startAngle * Math.PI) / 180
  const rad2 = (endAngle * Math.PI) / 180
  const x1 = x + r * Math.cos(rad1)
  const y1 = y + r * Math.sin(rad1)
  const x2 = x + r * Math.cos(rad2)
  const y2 = y + r * Math.sin(rad2)
  if (endAngle - startAngle < 0.5) return ''
  return `M ${x1} ${y1} A ${r} ${r} 0 ${largeArc} 1 ${x2} ${y2}`
}

// ── 分页 ──
const goToPage = (page: number) => {
  if (page < 1 || page > totalPages.value) return
  currentPage.value = page
  loadPendingClaims()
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
  <div class="space-y-8">
    <!-- 顶部 -->
    <header class="flex justify-between items-center">
      <div>
        <h2 class="text-3xl font-bold text-gray-900 tracking-tight">待审核任务队列</h2>
        <p class="text-gray-500 mt-1">当前有 <span class="text-blue-600 font-bold">{{ totalItems }}</span> 个案件需要您的专业裁决</p>
      </div>
    </header>

    <!-- 迷你进度环 -->
    <div class="flex items-center gap-8 p-6 bg-gradient-to-br from-slate-50 to-gray-50 rounded-2xl border border-gray-100/80">
      <!-- 环形图 -->
      <div class="relative w-32 h-32 flex-shrink-0">
        <svg viewBox="0 0 120 120" class="w-full h-full -rotate-90">
          <!-- 底环 -->
          <circle cx="60" cy="60" r="50" fill="none" stroke="#E5E7EB" stroke-width="10" />
          <!-- 数据段 -->
          <g v-for="(seg, i) in ringData" :key="seg.label">
            <path
              v-if="seg.count > 0"
              :d="describeArc(60, 60, 50, seg.startAngle, seg.endAngle)"
              fill="none"
              :stroke="seg.color"
              stroke-width="10"
              stroke-linecap="round"
              class="transition-all duration-500"
            />
          </g>
        </svg>
        <!-- 中心数字 -->
        <div class="absolute inset-0 flex flex-col items-center justify-center">
          <span class="text-2xl font-black text-gray-900 leading-none">{{ totalItems }}</span>
          <span class="text-[10px] text-gray-400 mt-0.5 font-medium">待审核</span>
        </div>
      </div>

      <!-- 图例 + 数字 -->
      <div class="flex-1 grid grid-cols-3 gap-6">
        <div v-for="seg in ringData" :key="seg.label" class="flex items-center gap-3">
          <div class="w-3 h-3 rounded-full flex-shrink-0" :style="{ backgroundColor: seg.color }"></div>
          <div>
            <div class="text-lg font-bold text-gray-900">{{ seg.count }}<span class="text-xs font-normal text-gray-400 ml-1">件</span></div>
            <div class="text-xs text-gray-400">{{ seg.label }} · {{ seg.pct }}%</div>
          </div>
        </div>
      </div>
    </div>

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

    <!-- 待审核列表 -->
    <div v-else class="space-y-3">
      <div 
        v-for="claim in sortedClaims" 
        :key="claim.claim_id" 
        @click="router.push(`/claims/${claim.claim_id}`)"
        :class="[
          'p-5 bg-white border rounded-xl shadow-sm hover:shadow-md cursor-pointer transition-all group',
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
                <h3 class="font-bold text-gray-900 group-hover:text-blue-600 transition-colors">{{ claim.claim_id }}</h3>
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
              </div>
            </div>
          </div>
          <div class="flex items-center gap-4">
            <div class="text-right">
              <div class="font-bold text-gray-900">¥{{ getTotalAmount(claim).toLocaleString() }}</div>
              <!-- 风险评分进度条 -->
              <div class="flex items-center gap-2 mt-1.5">
                <div class="w-20 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                  <div 
                    class="h-full rounded-full transition-all duration-500"
                    :class="getRiskScore(claim) >= 70 ? 'bg-red-500' : getRiskScore(claim) >= 40 ? 'bg-amber-400' : 'bg-green-500'"
                    :style="{ width: Math.min(getRiskScore(claim), 100) + '%' }"
                  ></div>
                </div>
                <span class="text-xs font-mono font-semibold" :class="getRiskScore(claim) >= 70 ? 'text-red-500' : getRiskScore(claim) >= 40 ? 'text-amber-500' : 'text-green-500'">
                  {{ getRiskScore(claim).toFixed(0) }}
                </span>
              </div>
            </div>
            <div class="flex items-center gap-1 text-blue-600 opacity-0 group-hover:opacity-100 transition-opacity">
              <span class="text-sm font-medium">查看</span>
              <ArrowRight class="w-4 h-4" />
            </div>
          </div>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="sortedClaims.length === 0" class="py-16 text-center">
        <div class="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <ShieldCheck class="w-8 h-8 text-green-500" />
        </div>
        <p class="text-gray-500">暂无待审核案件</p>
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
