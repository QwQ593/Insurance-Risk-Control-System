<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { CheckCircle, RotateCcw, ArrowLeft, AlertTriangle, FileText, User, Calendar, ChevronDown, ChevronUp, ShieldCheck, Zap } from 'lucide-vue-next'
import { getClaimDetail, submitReview, type ClaimDetail as ClaimDetailType } from '../../api/client'

const route = useRoute()
const router = useRouter()
const user = JSON.parse(localStorage.getItem('user') || '{}')
const isReviewer = computed(() => user.role === 'reviewer')
const isEntryClerk = computed(() => user.role === 'entry_clerk')

const claimId = route.params.id as string
const claim = ref<ClaimDetailType | null>(null)
const isLoading = ref(true)
const showSuccess = ref(false)
const successMessage = ref('')
const expandedReview = ref<string | null>(null)
const lineDecisions = ref<Record<string, 'AC' | 'RJ' | null>>({})
const rejectReasons = ref<Record<string, string>>({})
const allLinesSelected = ref(false)
const reviewNote = ref('')

const loadClaimDetail = async () => {
  isLoading.value = true
  try {
    const response = await getClaimDetail(claimId)
    if (response.code === 0) {
      claim.value = response.data
      response.data.latest_submission.lines?.forEach(line => {
        lineDecisions.value[line.line_id] = null
      })
    }
  } catch (error) {
    console.error('Failed to load claim detail:', error)
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  loadClaimDetail()
  window.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown)
})

// ── 键盘快捷键 ──
const shortcutHint = ref('')

function showShortcutHint(text: string) {
  shortcutHint.value = text
  setTimeout(() => { shortcutHint.value = '' }, 1500)
}

function handleKeydown(e: KeyboardEvent) {
  // 如果焦点在输入框内，不拦截
  const tag = (e.target as HTMLElement)?.tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return

  if (!isReviewer.value || claim.value?.process_status !== '待审核') return

  if (e.key === 'a' || e.key === 'A') {
    e.preventDefault()
    selectAllLines('AC')
    showShortcutHint('全部通过')
  } else if (e.key === 'r' || e.key === 'R') {
    e.preventDefault()
    selectAllLines('RJ')
    showShortcutHint('全部拒付')
  } else if (e.key === 'Enter') {
    e.preventDefault()
    if (allLinesSelected.value) {
      handleSubmitReview()
      showShortcutHint('提交裁决')
    }
  } else if (e.key === 'Escape') {
    e.preventDefault()
    router.back()
  }
}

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

const priorityColors: Record<string, string> = {
  '立即处理': 'bg-red-100 text-red-700',
  '优先复核': 'bg-orange-100 text-orange-700',
  '普通': 'bg-gray-100 text-gray-600'
}

const toggleReviewExpand = (reviewId: string) => {
  expandedReview.value = expandedReview.value === reviewId ? null : reviewId
}

const selectAllLines = (decision: 'AC' | 'RJ') => {
  const lines = claim.value?.latest_submission.lines || []
  lines.forEach(line => {
    lineDecisions.value[line.line_id] = decision
    if (decision === 'RJ' && !rejectReasons.value[line.line_id]) {
      rejectReasons.value[line.line_id] = ''
    }
  })
  allLinesSelected.value = lines.length > 0 && lines.every(line => lineDecisions.value[line.line_id] !== null)
}

const setLineDecision = (lineId: string, decision: 'AC' | 'RJ') => {
  lineDecisions.value[lineId] = decision
  if (decision === 'RJ' && !rejectReasons.value[lineId]) {
    rejectReasons.value[lineId] = ''
  }
  const lines = claim.value?.latest_submission.lines || []
  allLinesSelected.value = lines.every(line => lineDecisions.value[line.line_id] !== null)
}

const handleSubmitReview = async () => {
  const lines = claim.value?.latest_submission.lines || []
  const lineReviews = lines
    .filter(line => lineDecisions.value[line.line_id] !== null)
    .map(line => ({
      line_id: line.line_id,
      line_decision: lineDecisions.value[line.line_id]!,
      reject_reason: lineDecisions.value[line.line_id] === 'RJ' ? rejectReasons.value[line.line_id] : undefined
    }))

  if (lineReviews.length === 0) {
    alert('请至少选择一条明细进行裁决')
    return
  }

  const rjLinesWithoutReason = lineReviews.filter(l => l.line_decision === 'RJ' && !l.reject_reason)
  if (rjLinesWithoutReason.length > 0) {
    alert('请为所有拒付的明细填写拒付理由')
    return
  }

  try {
    const response = await submitReview({
      claim_id: claimId,
      submission_id: claim.value?.latest_submission.submission_id || '',
      review_note: reviewNote.value || undefined,
      line_reviews: lineReviews
    })
    
    if (response.code === 0) {
      successMessage.value = response.data.review_result || '裁决提交成功'
      showSuccess.value = true
      setTimeout(() => {
        loadClaimDetail()
        showSuccess.value = false
        reviewNote.value = ''
      }, 2000)
    }
  } catch (error) {
    alert(error instanceof Error ? error.message : '提交失败，请稍后重试')
  }
}

const canResubmit = computed(() => {
  return claim.value?.process_status === '待补件' && isEntryClerk.value && (claim.value?.appeal_count || 0) < 2
})
</script>

<template>
  <div class="space-y-8 pb-24">
    <!-- 成功提示 -->
    <div v-if="showSuccess" class="fixed top-20 right-8 z-50 bg-green-50 border border-green-100 rounded-2xl p-6 shadow-xl flex items-center gap-4 max-w-sm">
      <div class="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center">
        <CheckCircle class="w-6 h-6 text-green-600" />
      </div>
      <div>
        <h3 class="font-bold text-green-800">操作成功</h3>
        <p class="text-green-600 text-sm">{{ successMessage }}</p>
      </div>
    </div>

    <!-- 快捷键提示浮层 -->
    <Transition name="fade">
      <div v-if="shortcutHint" class="fixed top-20 left-1/2 -translate-x-1/2 z-50 bg-gray-900/80 text-white px-6 py-3 rounded-xl text-sm font-medium shadow-lg backdrop-blur-sm">
        {{ shortcutHint }}
      </div>
    </Transition>

    <!-- 加载状态 -->
    <div v-if="isLoading" class="py-20 text-center">
      <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
      <p class="text-gray-500 mt-4">加载中...</p>
    </div>

    <template v-else-if="claim">
      <!-- 顶部导航 -->
      <header class="flex items-center justify-between">
        <div class="flex items-center gap-4">
          <button @click="router.back()" class="p-2 hover:bg-gray-100 rounded-xl transition-colors">
            <ArrowLeft class="w-5 h-5 text-gray-600" />
          </button>
          <div>
            <div class="flex items-center gap-3">
              <h2 class="text-2xl font-bold text-gray-900">案件详情</h2>
              <span :class="['px-3 py-1 rounded-full text-sm font-medium', riskColors[claim.latest_submission.overall_level] || 'bg-gray-100 text-gray-600']">
                {{ claim.latest_submission.overall_level }}风险
              </span>
            </div>
            <p class="text-gray-500 text-sm mt-1">案件编号: {{ claim.claim_id }}</p>
          </div>
        </div>
        
        <span :class="['px-4 py-2 rounded-xl font-semibold', statusColors[claim.process_status] || 'bg-gray-100 text-gray-600']">
          {{ claim.process_status }}
        </span>
      </header>

      <!-- 基本信息卡片 -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- 客户信息 -->
        <div class="bg-gray-50/50 rounded-[1.5rem] p-6 border border-gray-100">
          <div class="flex items-center gap-3 mb-4">
            <User class="w-5 h-5 text-gray-400" />
            <h3 class="font-semibold text-gray-800">申请人信息</h3>
          </div>
          <div class="space-y-3">
            <div class="flex justify-between">
              <span class="text-gray-500">申请人姓名</span>
              <span class="font-medium text-gray-900">{{ claim.applicant.applicant_name }}</span>
            </div>
            <div v-if="claim.applicant.contact_phone" class="flex justify-between">
              <span class="text-gray-500">联系电话</span>
              <span class="font-medium text-gray-900">{{ claim.applicant.contact_phone }}</span>
            </div>
            <div v-if="claim.applicant.member_type" class="flex justify-between">
              <span class="text-gray-500">人员类别</span>
              <span class="font-medium text-gray-900">{{ claim.applicant.member_type }}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">录入人</span>
              <span class="font-medium text-gray-900">{{ claim.created_by_name }}</span>
            </div>
          </div>
        </div>

        <!-- 案件信息 -->
        <div class="bg-gray-50/50 rounded-[1.5rem] p-6 border border-gray-100">
          <div class="flex items-center gap-3 mb-4">
            <FileText class="w-5 h-5 text-gray-400" />
            <h3 class="font-semibold text-gray-800">案件信息</h3>
          </div>
          <div class="space-y-3">
            <div class="flex justify-between">
              <span class="text-gray-500">提交时间</span>
              <span class="font-medium text-gray-900">{{ new Date(claim.latest_submission.created_at).toLocaleString('zh-CN') }}</span>
            </div>
            <div v-if="claim.source_claim_no" class="flex justify-between">
              <span class="text-gray-500">来源赔案号</span>
              <span class="font-medium text-gray-900">{{ claim.source_claim_no }}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">补件次数</span>
              <span class="font-medium text-gray-900">{{ claim.appeal_count }} / 2</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 当前提交版本信息 -->
      <div class="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-[1.5rem] p-6 border border-blue-100">
        <div class="flex items-center justify-between mb-4">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 bg-blue-100 rounded-xl flex items-center justify-center">
              <Zap class="w-5 h-5 text-blue-600" />
            </div>
            <div>
              <h3 class="font-semibold text-gray-800">提交 #{{ claim.latest_submission.submission_no }}</h3>
              <p class="text-sm text-gray-500">{{ claim.latest_submission.created_by_name }} 于 {{ new Date(claim.latest_submission.created_at).toLocaleString('zh-CN') }} 提交</p>
            </div>
          </div>
          <span :class="['px-3 py-1.5 rounded-full text-sm font-bold', claim.latest_submission.risk_result?.review_priority ? priorityColors[claim.latest_submission.risk_result.review_priority] : 'bg-gray-100 text-gray-600']">
            {{ claim.latest_submission.risk_result?.review_priority || '普通' }}
          </span>
        </div>
        
        <!-- 综合风险结果 -->
        <div class="mt-4 p-4 bg-white/70 rounded-xl border border-blue-100">
          <div class="flex items-center gap-2 mb-3">
            <ShieldCheck class="w-5 h-5 text-blue-600" />
            <span class="font-semibold text-gray-700">综合风险评估</span>
          </div>
          <!-- 风险评分仪表盘 -->
          <div class="flex items-center gap-6 mb-3">
            <div class="relative w-24 h-24 flex-shrink-0">
              <svg viewBox="0 0 100 100" class="w-full h-full">
                <!-- 底环 -->
                <circle cx="50" cy="50" r="42" fill="none" stroke="#E5E7EB" stroke-width="8" stroke-linecap="round"
                  :stroke-dasharray="264" :stroke-dashoffset="0"
                  transform="rotate(-90 50 50)" />
                <!-- 分数环 -->
                <circle cx="50" cy="50" r="42" fill="none" 
                  :stroke="claim.latest_submission.overall_score >= 70 ? '#EF4444' : claim.latest_submission.overall_score >= 40 ? '#F59E0B' : '#22C55E'"
                  stroke-width="8" stroke-linecap="round"
                  :stroke-dasharray="264"
                  :stroke-dashoffset="264 - (264 * Math.min(claim.latest_submission.overall_score ?? 0, 100) / 100)"
                  transform="rotate(-90 50 50)"
                  class="transition-all duration-700" />
              </svg>
              <div class="absolute inset-0 flex flex-col items-center justify-center">
                <span class="text-xl font-black leading-none" :class="claim.latest_submission.overall_score >= 70 ? 'text-red-500' : claim.latest_submission.overall_score >= 40 ? 'text-amber-500' : 'text-green-500'">
                  {{ (claim.latest_submission.overall_score ?? 0).toFixed(0) }}
                </span>
                <span class="text-[9px] text-gray-400 mt-0.5">风险分</span>
              </div>
            </div>
            <div class="flex-1">
              <p class="text-gray-600 text-sm">{{ claim.latest_submission.summary }}</p>
              <div class="mt-2 flex items-center gap-2">
                <span class="text-xs text-gray-400">风险等级</span>
                <span :class="['px-2 py-0.5 text-xs font-medium rounded-full', riskColors[claim.latest_submission.overall_level] || 'bg-gray-100 text-gray-600']">
                  {{ claim.latest_submission.overall_level }}风险
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 费用明细 -->
      <div class="bg-gray-50/50 rounded-[1.5rem] p-6 border border-gray-100">
        <div class="flex items-center gap-3 mb-4">
          <FileText class="w-5 h-5 text-gray-400" />
          <h3 class="font-semibold text-gray-800">费用明细（共 {{ claim.latest_submission.line_count }} 条）</h3>
        </div>
        
        <!-- 审核操作区（仅审核人员可见） -->
        <div v-if="isReviewer && claim.process_status === '待审核'" class="mb-4 p-4 bg-blue-50 rounded-xl">
          <div class="flex items-center gap-4">
            <span class="text-sm font-medium text-blue-700">批量操作：</span>
            <button 
              @click="selectAllLines('AC')" 
              class="px-4 py-2 bg-green-500 text-white rounded-lg text-sm font-medium hover:bg-green-600"
            >
              全部通过
            </button>
            <button 
              @click="selectAllLines('RJ')" 
              class="px-4 py-2 bg-amber-500 text-white rounded-lg text-sm font-medium hover:bg-amber-600"
            >
              全部拒付
            </button>
          </div>
        </div>

        <div class="space-y-3">
          <div 
            v-for="line in claim.latest_submission.lines" 
            :key="line.line_id"
            :class="[
              'p-4 rounded-xl border transition-all',
              line.is_focus_line ? 'bg-red-50/50 border-red-200' : 'bg-white border-gray-100'
            ]"
          >
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-4">
                <div>
                  <div class="flex items-center gap-2">
                    <span class="font-semibold text-gray-800">¥{{ line.sub_amt.toLocaleString() }}</span>
                    <span v-if="line.line_risk_result" :class="['px-2 py-0.5 rounded text-xs font-medium', riskColors[line.line_risk_result.line_level] || 'bg-gray-100 text-gray-600']">
                      {{ line.line_risk_result.line_level }}风险
                    </span>
                  </div>
                  <div class="text-sm text-gray-500 mt-1">
                    <span>{{ line.diag_desc }}</span>
                    <span class="mx-2">|</span>
                    <span>{{ line.prov_name }}</span>
                  </div>
                  <div v-if="line.focus_reason" class="text-xs text-red-500 mt-1">
                    {{ line.focus_reason }}
                  </div>
                </div>
              </div>
              
              <!-- 审核裁决按钮 -->
              <div v-if="isReviewer && claim.process_status === '待审核'" class="flex items-center gap-2">
                <button 
                  @click="setLineDecision(line.line_id, 'AC')"
                  :class="[
                    'px-4 py-2 rounded-lg text-sm font-medium transition-all',
                    lineDecisions[line.line_id] === 'AC' 
                      ? 'bg-green-500 text-white' 
                      : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                  ]"
                >
                  通过
                </button>
                <button 
                  @click="setLineDecision(line.line_id, 'RJ')"
                  :class="[
                    'px-4 py-2 rounded-lg text-sm font-medium transition-all',
                    lineDecisions[line.line_id] === 'RJ' 
                      ? 'bg-amber-500 text-white' 
                      : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                  ]"
                >
                  拒付
                </button>
              </div>
            </div>
            
            <!-- 拒付理由输入框 -->
            <div v-if="lineDecisions[line.line_id] === 'RJ'" class="mt-3 p-3 bg-amber-50 rounded-lg">
              <input 
                v-model="rejectReasons[line.line_id]"
                type="text" 
                placeholder="请输入拒付理由"
                class="w-full px-3 py-2 bg-white border border-amber-200 rounded-lg text-sm focus:outline-none focus:border-amber-400"
              />
            </div>
          </div>
        </div>
      </div>

      <!-- 审核历史 -->
      <div class="bg-gray-50/50 rounded-[1.5rem] p-6 border border-gray-100">
        <div class="flex items-center gap-3 mb-4">
          <Calendar class="w-5 h-5 text-gray-400" />
          <h3 class="font-semibold text-gray-800">审核历史</h3>
        </div>
        
        <div v-if="!claim.reviews || claim.reviews.length === 0" class="text-center py-8 text-gray-500">
          暂无审核记录
        </div>
        
        <div v-else class="space-y-4">
          <div 
            v-for="review in claim.reviews" 
            :key="review.review_id"
            class="bg-white rounded-xl border border-gray-100 overflow-hidden"
          >
            <button 
              @click="toggleReviewExpand(review.review_id)"
              class="w-full p-4 flex items-center justify-between hover:bg-gray-50 transition-colors"
            >
              <div class="flex items-center gap-4">
                <div class="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center">
                  <User class="w-5 h-5 text-gray-500" />
                </div>
                <div class="text-left">
                  <div class="font-semibold text-gray-800">{{ review.reviewer_name }}</div>
                  <div class="text-sm text-gray-500">{{ new Date(review.review_time).toLocaleString('zh-CN') }}</div>
                </div>
              </div>
              <div class="flex items-center gap-3">
                <span :class="[
                  'px-3 py-1 rounded-full text-sm font-medium',
                  review.review_result === '全部通过' ? 'bg-green-100 text-green-700' : 
                  review.review_result === '部分通过' ? 'bg-blue-100 text-blue-700' : 'bg-amber-100 text-amber-700'
                ]">
                  {{ review.review_result }}
                </span>
                <component :is="expandedReview === review.review_id ? ChevronUp : ChevronDown" class="w-5 h-5 text-gray-400" />
              </div>
            </button>
            
            <!-- 展开的审核详情 -->
            <div v-if="expandedReview === review.review_id" class="px-4 pb-4 border-t border-gray-100">
              <div class="pt-4">
                <p class="text-sm text-gray-600 mb-3">审核意见：{{ review.review_reason || '-' }}</p>
                <div class="space-y-2">
                  <div 
                    v-for="lineReview in review.line_reviews" 
                    :key="lineReview.line_id"
                    class="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                  >
                    <span class="text-sm text-gray-700">明细 #{{ lineReview.line_id.slice(-4) }}</span>
                    <div class="flex items-center gap-2">
                      <span :class="[
                        'px-2 py-0.5 rounded text-xs font-medium',
                        lineReview.line_decision === 'AC' ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'
                      ]">
                        {{ lineReview.line_decision === 'AC' ? '通过' : '拒付' }}
                      </span>
                      <span v-if="lineReview.reject_reason" class="text-xs text-gray-500">
                        {{ lineReview.reject_reason }}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 底部操作栏 -->
      <div v-if="isReviewer && claim.process_status === '待审核'" class="fixed bottom-10 left-1/2 -translate-x-1/2 bg-white/90 backdrop-blur-md border border-gray-200 p-4 rounded-3xl shadow-2xl flex items-center gap-4 z-40 px-8">
        <span class="text-sm font-bold text-gray-500 mr-2 pr-4 border-r border-gray-200">审核裁决</span>
        <button @click="selectAllLines('RJ')" class="flex items-center gap-2 px-5 py-3 bg-amber-50 text-amber-600 font-bold rounded-2xl hover:bg-amber-100 transition-colors">
          <RotateCcw class="w-5 h-5" />
          全部拒付
          <kbd class="ml-1 px-1.5 py-0.5 bg-amber-100 text-amber-700 text-[10px] rounded font-mono">R</kbd>
        </button>
        <button @click="selectAllLines('AC')" class="flex items-center gap-2 px-5 py-3 bg-green-50 text-green-600 font-bold rounded-2xl hover:bg-green-100 transition-colors">
          <CheckCircle class="w-5 h-5" />
          全部通过
          <kbd class="ml-1 px-1.5 py-0.5 bg-green-100 text-green-700 text-[10px] rounded font-mono">A</kbd>
        </button>
        <input 
          v-model="reviewNote"
          type="text"
          placeholder="审核意见（可选）"
          class="px-4 py-2 bg-gray-50 border border-gray-200 rounded-xl text-sm w-48"
        />
        <button 
          @click="handleSubmitReview"
          :disabled="!allLinesSelected"
          class="flex items-center gap-2 px-8 py-3 bg-blue-600 text-white font-bold rounded-2xl shadow-lg shadow-blue-500/30 hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <CheckCircle class="w-5 h-5" />
          提交裁决
          <kbd class="ml-1 px-1.5 py-0.5 bg-blue-500 text-blue-200 text-[10px] rounded font-mono">Enter</kbd>
        </button>
      </div>

      <!-- 补件入口 -->
      <div v-if="canResubmit" class="fixed bottom-10 left-1/2 -translate-x-1/2 bg-white/90 backdrop-blur-md border border-gray-200 p-4 rounded-3xl shadow-2xl z-40 px-8">
        <button 
          @click="router.push(`/claims/${claim.claim_id}/resubmit`)"
          class="flex items-center gap-2 px-8 py-3 bg-amber-600 text-white font-bold rounded-2xl shadow-lg shadow-amber-500/30 hover:bg-amber-700 transition-colors"
        >
          <RotateCcw class="w-5 h-5" />
          补件重提
        </button>
      </div>
    </template>
  </div>
</template>
