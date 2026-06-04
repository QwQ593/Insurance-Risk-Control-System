<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { Activity, TrendingUp, CheckCircle, AlertCircle, Clock, DollarSign, Ban, ArrowUpRight, ArrowDownRight } from 'lucide-vue-next'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { PieChart, BarChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent
} from 'echarts/components'
import {
  getDashboardSummary,
  getProcessStatusDistribution,
  getRiskLevelDistribution,
  getPaymentStatusDistribution,
  type DashboardSummary,
  type DistributionItem
} from '../../api/client'

use([
  CanvasRenderer,
  PieChart,
  BarChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent
])

const summary = ref<DashboardSummary | null>(null)
const prevSummary = ref<DashboardSummary | null>(null)
const processStatusData = ref<DistributionItem[]>([])
const riskLevelData = ref<DistributionItem[]>([])
const paymentStatusData = ref<DistributionItem[]>([])
const isLoading = ref(true)

// ── 时间范围 ──
type TimeRange = 'all' | 'today' | 'week' | 'month'
const timeRange = ref<TimeRange>('all')
const timeRangeLabels: Record<TimeRange, string> = {
  all: '全部',
  today: '今日',
  week: '本周',
  month: '本月'
}

const loadDashboardData = async () => {
  isLoading.value = true
  try {
    const [summaryRes, processRes, riskRes, paymentRes] = await Promise.all([
      getDashboardSummary(),
      getProcessStatusDistribution(),
      getRiskLevelDistribution(),
      getPaymentStatusDistribution()
    ])
    if (summaryRes.code === 0) {
      // 保存上一次数据用于趋势对比
      prevSummary.value = summary.value
      summary.value = summaryRes.data
    }
    if (processRes.code === 0) processStatusData.value = processRes.data.items
    if (riskRes.code === 0) riskLevelData.value = riskRes.data.items
    if (paymentRes.code === 0) paymentStatusData.value = paymentRes.data.items
  } catch (error) {
    console.error('Failed to load dashboard data:', error)
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  loadDashboardData()
})

// ── 趋势计算 ──
function calcTrend(current: number, previous: number | undefined): { direction: 'up' | 'down' | 'flat', pct: number } {
  if (previous === undefined || previous === 0) return { direction: 'flat', pct: 0 }
  const diff = current - previous
  const pct = Math.abs((diff / previous) * 100)
  if (diff > 0) return { direction: 'up', pct }
  if (diff < 0) return { direction: 'down', pct }
  return { direction: 'flat', pct: 0 }
}

// ── 指标卡片 ──
const metrics = computed(() => {
  if (!summary.value) return []
  const s = summary.value
  const p = prevSummary.value
  return [
    {
      label: '案件总数',
      value: s.total_claims.toLocaleString(),
      raw: s.total_claims,
      icon: Activity, color: '#3B82F6', bg: '#EFF6FF',
      trend: calcTrend(s.total_claims, p?.total_claims),
      positiveIsGood: true
    },
    {
      label: '待审核',
      value: s.pending_review_claims.toString(),
      raw: s.pending_review_claims,
      icon: AlertCircle, color: '#F59E0B', bg: '#FFFBEB',
      trend: calcTrend(s.pending_review_claims, p?.pending_review_claims),
      positiveIsGood: false
    },
    {
      label: '已终结',
      value: s.terminated_claims.toString(),
      raw: s.terminated_claims,
      icon: Ban, color: '#6B7280', bg: '#F9FAFB',
      trend: calcTrend(s.terminated_claims, p?.terminated_claims),
      positiveIsGood: false
    },
    {
      label: '高风险案件',
      value: s.high_risk_claims.toString(),
      raw: s.high_risk_claims,
      icon: TrendingUp, color: '#EF4444', bg: '#FEF2F2',
      trend: calcTrend(s.high_risk_claims, p?.high_risk_claims),
      positiveIsGood: false
    },
    {
      label: '通过率',
      value: `${(s.approval_rate * 100).toFixed(1)}%`,
      raw: s.approval_rate,
      icon: CheckCircle, color: '#22C55E', bg: '#F0FDF4',
      trend: calcTrend(s.approval_rate * 100, p ? p.approval_rate * 100 : undefined),
      positiveIsGood: true
    },
    {
      label: '支付成功率',
      value: `${(s.payment_success_rate * 100).toFixed(1)}%`,
      raw: s.payment_success_rate,
      icon: DollarSign, color: '#06B6D4', bg: '#ECFEFF',
      trend: calcTrend(s.payment_success_rate * 100, p ? p.payment_success_rate * 100 : undefined),
      positiveIsGood: true
    }
  ]
})

// ── 风险等级饼图（环形） ──
const riskPieOption = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  legend: { orient: 'vertical', right: '5%', top: 'center', textStyle: { fontSize: 13, color: '#6B7280' } },
  series: [{
    type: 'pie',
    radius: ['50%', '72%'],
    center: ['38%', '50%'],
    avoidLabelOverlap: true,
    itemStyle: { borderRadius: 8, borderColor: '#fff', borderWidth: 3 },
    label: { show: false },
    emphasis: { label: { show: true, fontSize: 16, fontWeight: 'bold' } },
    data: riskLevelData.value.map(item => ({
      name: item.label,
      value: item.count,
      itemStyle: {
        color:
          item.label === '高' ? '#EF4444' :
          item.label === '中' ? '#F59E0B' :
          item.label === '低' ? '#22C55E' : '#9CA3AF'
      }
    }))
  }]
}))

// ── 流程状态横向柱状图 ──
const statusColorMap: Record<string, string> = {
  '待审核': '#3B82F6',
  '已通过': '#22C55E',
  '已退回': '#6B7280',
  '待补件': '#F59E0B',
  '已完成': '#10B981',
  '已终结': '#9CA3AF'
}

const processBarOption = computed(() => ({
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, formatter: '{b}: <strong>{c}</strong> 件' },
  grid: { left: '3%', right: '12%', bottom: '3%', containLabel: true },
  xAxis: { type: 'value', max: (value: any) => value.max * 1.15, axisLabel: { color: '#9CA3AF', fontSize: 12 }, splitLine: { lineStyle: { color: '#F3F4F6' } } },
  yAxis: {
    type: 'category',
    data: [...processStatusData.value].reverse().map(d => d.label),
    axisLabel: { color: '#374151', fontSize: 13 },
    axisTick: { show: false },
    axisLine: { show: false }
  },
  series: [{
    type: 'bar',
    barWidth: 24,
    data: [...processStatusData.value].reverse().map(d => ({
      value: d.count,
      itemStyle: {
        borderRadius: [0, 6, 6, 0],
        color: statusColorMap[d.label] || '#9CA3AF'
      }
    })),
    label: { show: true, position: 'right', color: '#6B7280', fontSize: 12, formatter: (p: any) => `${p.value}` }
  }]
}))

// ── 支付状态柱状图 ──
const paymentBarOption = computed(() => ({
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  grid: { left: '3%', right: '12%', bottom: '8%', containLabel: true },
  xAxis: {
    type: 'category',
    data: paymentStatusData.value.map(d => d.label),
    axisLabel: { color: '#6B7280', fontSize: 12, rotate: paymentStatusData.value.length > 4 ? 20 : 0 },
    axisTick: { show: false },
    axisLine: { lineStyle: { color: '#E5E7EB' } }
  },
  yAxis: { type: 'value', axisLabel: { color: '#9CA3AF', fontSize: 12 }, splitLine: { lineStyle: { color: '#F3F4F6' } } },
  series: [{
    type: 'bar',
    barWidth: 40,
    itemStyle: {
      borderRadius: [8, 8, 0, 0],
      color: (params: any) => {
        const colors = ['#3B82F6', '#22C55E', '#EF4444', '#F59E0B']
        return colors[params.dataIndex % colors.length]
      }
    },
    data: paymentStatusData.value.map(d => d.count),
    label: { show: true, position: 'top', color: '#6B7280', fontSize: 11 }
  }]
}))
</script>

<template>
  <div class="space-y-8">
    <!-- 标题 -->
    <header class="flex justify-between items-end">
      <div>
        <h2 class="text-3xl font-bold text-gray-900 tracking-tight">业务管理看板</h2>
        <p class="text-gray-500 mt-1">全局风控数据与理赔状态可视化分析</p>
      </div>
      <!-- 时间范围选择器 -->
      <div class="flex gap-1 p-1 bg-gray-100 rounded-xl">
        <button
          v-for="(label, key) in timeRangeLabels" :key="key"
          @click="timeRange = key as TimeRange"
          :class="[
            'px-4 py-2 rounded-lg text-sm font-medium transition-all',
            timeRange === key ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'
          ]"
        >
          {{ label }}
        </button>
      </div>
    </header>

    <!-- 加载状态 -->
    <div v-if="isLoading" class="py-24 text-center">
      <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
      <p class="text-gray-500 mt-4">数据加载中...</p>
    </div>

    <template v-else>
      <!-- ═══ 指标卡片区 ═══ -->
      <section class="grid grid-cols-6 gap-5">
        <div v-for="m in metrics" :key="m.label"
          class="group p-5 bg-white border border-gray-100 rounded-2xl shadow-sm hover:shadow-md transition-all cursor-default">
          <div class="flex items-center justify-between mb-3">
            <div class="w-10 h-10 rounded-xl flex items-center justify-center" :style="{ backgroundColor: m.bg }">
              <component :is="m.icon" class="w-5 h-5" :style="{ color: m.color }" />
            </div>
            <!-- 趋势箭头 -->
            <div v-if="m.trend.direction !== 'flat' && prevSummary"
              :class="[
                'flex items-center gap-0.5 px-2 py-0.5 rounded-full text-xs font-bold',
                (m.trend.direction === 'up' && m.positiveIsGood) || (m.trend.direction === 'down' && !m.positiveIsGood)
                  ? 'bg-green-50 text-green-600'
                  : 'bg-red-50 text-red-500'
              ]"
            >
              <ArrowUpRight v-if="m.trend.direction === 'up'" class="w-3 h-3" />
              <ArrowDownRight v-else class="w-3 h-3" />
              {{ m.trend.pct.toFixed(1) }}%
            </div>
          </div>
          <div class="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">{{ m.label }}</div>
          <div class="text-2xl font-black text-gray-900">{{ m.value }}</div>
        </div>
      </section>

      <!-- ═══ 图表区：上排（流程状态 + 风险等级） ═══ -->
      <section class="grid grid-cols-2 gap-6">
        <!-- 流程状态 - 横向柱状图 -->
        <div class="bg-white border border-gray-100 rounded-2xl shadow-sm p-6">
          <div class="flex items-center gap-2 mb-1">
            <div class="w-1.5 h-5 bg-blue-500 rounded-full"></div>
            <h3 class="font-bold text-gray-900 text-base">流程状态分布</h3>
          </div>
          <p class="text-xs text-gray-400 mb-4 ml-4">各阶段案件数量与占比</p>
          <VChart :option="processBarOption" autoresize style="height: 260px" />
        </div>

        <!-- 风险等级 - 环形饼图 -->
        <div class="bg-white border border-gray-100 rounded-2xl shadow-sm p-6">
          <div class="flex items-center gap-2 mb-1">
            <div class="w-1.5 h-5 bg-red-500 rounded-full"></div>
            <h3 class="font-bold text-gray-900 text-base">风险等级分布</h3>
          </div>
          <p class="text-xs text-gray-400 mb-4 ml-4">案件风险评估等级占比</p>
          <VChart :option="riskPieOption" autoresize style="height: 260px" />
        </div>
      </section>

      <!-- ═══ 图表区：下排（支付状态 + 关键指标摘要） ═══ -->
      <section class="grid grid-cols-5 gap-6">
        <!-- 支付状态柱状图 -->
        <div class="col-span-3 bg-white border border-gray-100 rounded-2xl shadow-sm p-6">
          <div class="flex items-center gap-2 mb-1">
            <div class="w-1.5 h-5 bg-cyan-500 rounded-full"></div>
            <h3 class="font-bold text-gray-900 text-base">支付状态分布</h3>
          </div>
          <p class="text-xs text-gray-400 mb-4 ml-4">案件支付结果统计</p>
          <VChart :option="paymentBarOption" autoresize style="height: 240px" />
        </div>

        <!-- 关键指标摘要面板 -->
        <div v-if="summary" class="col-span-2 bg-white border border-gray-100 rounded-2xl shadow-sm p-6">
          <h3 class="font-bold text-base mb-5 text-gray-900">关键指标摘要</h3>
          <div class="space-y-4">
            <div class="flex justify-between items-center pb-3 border-b border-gray-100">
              <span class="text-sm text-gray-500">初次拒绝率</span>
              <span class="text-lg font-bold" :class="(summary.first_reject_rate * 100) > 30 ? 'text-red-500' : 'text-green-600'">
                {{ (summary.first_reject_rate * 100).toFixed(1) }}%
              </span>
            </div>
            <div class="flex justify-between items-center pb-3 border-b border-gray-100">
              <span class="text-sm text-gray-500">总体通过率</span>
              <span class="text-lg font-bold text-green-600">{{ (summary.approval_rate * 100).toFixed(1) }}%</span>
            </div>
            <div class="flex justify-between items-center pb-3 border-b border-gray-100">
              <span class="text-sm text-gray-500">案件终结率</span>
              <span class="text-lg font-bold text-gray-900">{{ (summary.terminated_rate * 100).toFixed(1) }}%</span>
            </div>
            <div class="flex justify-between items-center pb-3 border-b border-gray-100">
              <span class="text-sm text-gray-500">已支付案件</span>
              <span class="text-lg font-bold text-emerald-600">{{ summary.paid_claims.toLocaleString() }}</span>
            </div>
            <div class="flex justify-between items-center">
              <span class="text-sm text-gray-500">支付失败案件</span>
              <span class="text-lg font-bold" :class="summary.payment_failed_claims > 0 ? 'text-orange-500' : 'text-green-600'">
                {{ summary.payment_failed_claims.toLocaleString() }}
              </span>
            </div>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>
