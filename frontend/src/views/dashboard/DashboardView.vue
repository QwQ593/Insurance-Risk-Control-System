<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { Activity, TrendingUp, CheckCircle, AlertCircle, Clock, DollarSign } from 'lucide-vue-next'
import { getDashboardSummary, getProcessStatusDistribution, getRiskLevelDistribution, type DashboardSummary, type DistributionItem } from '../../api/client'

const summary = ref<DashboardSummary | null>(null)
const processStatusData = ref<DistributionItem[]>([])
const riskLevelData = ref<DistributionItem[]>([])
const isLoading = ref(true)
const startDate = ref('')
const endDate = ref('')

const loadDashboardData = async () => {
  isLoading.value = true
  try {
    const [summaryRes, processRes, riskRes] = await Promise.all([
      getDashboardSummary(),
      getProcessStatusDistribution(),
      getRiskLevelDistribution()
    ])
    
    if (summaryRes.code === 0) summary.value = summaryRes.data
    if (processRes.code === 0) processStatusData.value = processRes.data.items
    if (riskRes.code === 0) riskLevelData.value = riskRes.data.items
  } catch (error) {
    console.error('Failed to load dashboard data:', error)
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  loadDashboardData()
})

const metrics = computed(() => {
  if (!summary.value) return []
  return [
    { 
      label: '案件总数', 
      value: summary.value.total_claims.toLocaleString(), 
      icon: Activity, 
      color: 'text-blue-600', 
      bg: 'bg-blue-50' 
    },
    { 
      label: '待审核案件', 
      value: summary.value.pending_review_claims.toString(), 
      icon: AlertCircle, 
      color: 'text-amber-600', 
      bg: 'bg-amber-50' 
    },
    { 
      label: '初次拒绝率', 
      value: `${(summary.value.first_reject_rate * 100).toFixed(1)}%`, 
      icon: TrendingUp, 
      color: 'text-red-600', 
      bg: 'bg-red-50' 
    },
    { 
      label: '总体通过率', 
      value: `${(summary.value.approval_rate * 100).toFixed(1)}%`, 
      icon: CheckCircle, 
      color: 'text-green-600', 
      bg: 'bg-green-50' 
    },
    { 
      label: '终结率', 
      value: `${(summary.value.terminated_rate * 100).toFixed(1)}%`, 
      icon: Clock, 
      color: 'text-gray-600', 
      bg: 'bg-gray-50' 
    },
    { 
      label: '支付成功率', 
      value: `${(summary.value.payment_success_rate * 100).toFixed(1)}%`, 
      icon: DollarSign, 
      color: 'text-purple-600', 
      bg: 'bg-purple-50' 
    }
  ]
})

const statusColors: Record<string, string> = {
  '待审核': '#3B82F6',
  '已通过': '#22C55E',
  '已退回': '#6B7280',
  '待补件': '#F59E0B',
  '终结': '#EF4444'
}

const riskColors: Record<string, string> = {
  '低': '#22C55E',
  '中': '#F59E0B',
  '高': '#EF4444'
}
</script>

<template>
  <div class="space-y-10">
    <header class="flex justify-between items-end">
      <div>
        <h2 class="text-3xl font-bold text-gray-900 tracking-tight">业务管理看板</h2>
        <p class="text-gray-500 mt-1">全局风控数据与理赔状态分布。</p>
      </div>
      <div class="flex items-center gap-4">
        <input 
          v-model="startDate"
          type="date" 
          class="px-4 py-2 bg-gray-50 border border-gray-100 rounded-xl text-sm outline-none text-gray-600 font-medium" 
        />
        <span class="text-gray-400">至</span>
        <input 
          v-model="endDate"
          type="date" 
          class="px-4 py-2 bg-gray-50 border border-gray-100 rounded-xl text-sm outline-none text-gray-600 font-medium" 
        />
        <button 
          @click="loadDashboardData"
          class="px-4 py-2 bg-blue-600 text-white rounded-xl text-sm font-medium hover:bg-blue-700 transition-colors"
        >
          查询
        </button>
      </div>
    </header>

    <!-- 加载状态 -->
    <div v-if="isLoading" class="py-20 text-center">
      <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
      <p class="text-gray-500 mt-4">加载中...</p>
    </div>

    <template v-else>
      <section class="grid grid-cols-6 gap-6">
        <div v-for="m in metrics" :key="m.label" class="p-6 bg-white border border-gray-100 rounded-3xl shadow-sm">
          <div :class="['w-10 h-10 rounded-xl flex items-center justify-center mb-4', m.bg, m.color]">
            <component :is="m.icon" class="w-5 h-5" />
          </div>
          <div class="text-sm font-bold text-gray-400 uppercase tracking-widest mb-1">{{ m.label }}</div>
          <div class="text-3xl font-black text-gray-900">{{ m.value }}</div>
        </div>
      </section>

      <section class="grid grid-cols-2 gap-8">
        <div class="p-6 bg-white border border-gray-100 rounded-3xl shadow-sm">
          <h3 class="font-bold text-gray-900 mb-6">流程状态分布</h3>
          <div class="space-y-4">
            <div v-for="item in processStatusData" :key="item.code" class="flex items-center gap-4">
              <div 
                class="w-3 h-3 rounded-full" 
                :style="{ backgroundColor: statusColors[item.label] || '#9CA3AF' }"
              ></div>
              <div class="flex-1 h-4 bg-gray-100 rounded-full overflow-hidden">
                <div 
                  class="h-full rounded-full transition-all duration-500"
                  :style="{ width: `${(item.ratio * 100).toFixed(0)}%`, backgroundColor: statusColors[item.label] || '#9CA3AF' }"
                ></div>
              </div>
              <span class="text-sm font-medium text-gray-700 w-16 text-right">{{ item.count }}</span>
              <span class="text-sm text-gray-500 w-16 text-right">{{ (item.ratio * 100).toFixed(1) }}%</span>
            </div>
            <div v-if="processStatusData.length === 0" class="py-8 text-center text-gray-400">
              暂无数据
            </div>
          </div>
        </div>

        <div class="p-6 bg-white border border-gray-100 rounded-3xl shadow-sm">
          <h3 class="font-bold text-gray-900 mb-6">风险等级分布</h3>
          <div class="space-y-4">
            <div v-for="item in riskLevelData" :key="item.code" class="flex items-center gap-4">
              <div 
                class="w-3 h-3 rounded-full" 
                :style="{ backgroundColor: riskColors[item.label] || '#9CA3AF' }"
              ></div>
              <div class="flex-1 h-4 bg-gray-100 rounded-full overflow-hidden">
                <div 
                  class="h-full rounded-full transition-all duration-500"
                  :style="{ width: `${(item.ratio * 100).toFixed(0)}%`, backgroundColor: riskColors[item.label] || '#9CA3AF' }"
                ></div>
              </div>
              <span class="text-sm font-medium text-gray-700 w-16 text-right">{{ item.count }}</span>
              <span class="text-sm text-gray-500 w-16 text-right">{{ (item.ratio * 100).toFixed(1) }}%</span>
            </div>
            <div v-if="riskLevelData.length === 0" class="py-8 text-center text-gray-400">
              暂无数据
            </div>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>
