<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { Activity, TrendingUp, CheckCircle, AlertCircle, Ban, DollarSign, ArrowUpRight, ArrowDownRight, AlertTriangle, ShieldAlert } from 'lucide-vue-next'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { PieChart, BarChart, LineChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  MarkLineComponent
} from 'echarts/components'
import {
  getDashboardSummary,
  getProcessStatusDistribution,
  getRiskLevelDistribution,
  getClaimRateTrend,
  getRuleHitTop5,
  getRiskAlerts,
  type DashboardSummary,
  type DistributionItem,
  type ClaimRateTrendItem,
  type RuleHitItem,
  type RiskAlertItem
} from '../../api/client'

use([
  CanvasRenderer,
  PieChart,
  BarChart,
  LineChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  MarkLineComponent
])

const router = useRouter()
const summary = ref<DashboardSummary | null>(null)
const prevSummary = ref<DashboardSummary | null>(null)
const processStatusData = ref<DistributionItem[]>([])
const riskLevelData = ref<DistributionItem[]>([])
const claimRateTrendData = ref<ClaimRateTrendItem[]>([])
const ruleHitData = ref<RuleHitItem[]>([])
const riskAlertData = ref<RiskAlertItem[]>([])
const isLoading = ref(true)

const loadDashboardData = async () => {
  isLoading.value = true
  try {
    const [summaryRes, processRes, riskRes, trendRes, ruleRes, alertRes] = await Promise.all([
      getDashboardSummary(),
      getProcessStatusDistribution(),
      getRiskLevelDistribution(),
      getClaimRateTrend(7),
      getRuleHitTop5(),
      getRiskAlerts(5)
    ])
    if (summaryRes.code === 0) {
      prevSummary.value = summary.value
      summary.value = summaryRes.data
    }
    if (processRes.code === 0) processStatusData.value = processRes.data.items
    if (riskRes.code === 0) riskLevelData.value = riskRes.data.items
    if (trendRes.code === 0) claimRateTrendData.value = trendRes.data.items
    if (ruleRes.code === 0) ruleHitData.value = ruleRes.data.items
    if (alertRes.code === 0) riskAlertData.value = alertRes.data.items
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

// ── 理赔率趋势折线面积图 ──
const claimRateTrendOption = computed(() => {
  const data = claimRateTrendData.value
  const maxRate = data.length > 0 ? Math.max(...data.map(d => d.claim_rate), 60) : 100
  return {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255,255,255,0.96)',
      borderColor: '#E5E7EB',
      borderWidth: 1,
      textStyle: { color: '#374151', fontSize: 13 },
      formatter: (params: any) => {
        const p = params[0]
        const d = data[p.dataIndex]
        return `<div style="font-weight:700;margin-bottom:4px">${d.date}</div>
          <div>理赔率: <strong style="color:#3B82F6">${d.claim_rate}%</strong></div>
          <div>新增: ${d.total} 件 / 完成: ${d.completed} 件</div>
          <div>支付金额: ¥${d.paid_amount.toLocaleString()}</div>`
      }
    },
    grid: { left: '3%', right: '4%', bottom: '8%', top: '10%', containLabel: true },
    xAxis: {
      type: 'category',
      data: data.map(d => d.date),
      axisLabel: { color: '#9CA3AF', fontSize: 12 },
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#E5E7EB' } },
      boundaryGap: false
    },
    yAxis: {
      type: 'value',
      name: '理赔率(%)',
      nameTextStyle: { color: '#9CA3AF', fontSize: 11 },
      max: Math.ceil(maxRate * 1.2),
      axisLabel: { color: '#9CA3AF', fontSize: 12, formatter: '{value}%' },
      splitLine: { lineStyle: { color: '#F3F4F6' } }
    },
    series: [
      {
        name: '理赔率',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { color: '#3B82F6', width: 3 },
        itemStyle: { color: '#3B82F6', borderWidth: 2, borderColor: '#fff' },
        areaStyle: {
          color: {
            type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(59,130,246,0.25)' },
              { offset: 1, color: 'rgba(59,130,246,0.02)' }
            ]
          }
        },
        data: data.map(d => d.claim_rate),
        markLine: {
          silent: true,
          symbol: 'none',
          lineStyle: { color: '#EF4444', type: 'dashed', width: 2 },
          data: [{ yAxis: 60, label: { formatter: '预警线 60%', color: '#EF4444', fontSize: 11, position: 'insideEndTop' } }]
        }
      },
      {
        name: '新增案件',
        type: 'bar',
        barWidth: 16,
        itemStyle: { color: 'rgba(148,163,184,0.25)', borderRadius: [4, 4, 0, 0] },
        yAxisIndex: 0,
        data: data.map(d => d.total > 0 ? (d.total / Math.max(...data.map(x => x.total), 1)) * maxRate * 0.6 : 0),
        tooltip: { show: false },
        z: -1
      }
    ]
  }
})

// ── 规则命中 Top5 横向柱状图 ──
const ruleHitOption = computed(() => {
  const data = [...ruleHitData.value].reverse()
  const maxCount = data.length > 0 ? Math.max(...data.map(d => d.hit_count)) : 1
  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params: any) => {
        const p = params[0]
        const d = ruleHitData.value[ruleHitData.value.length - 1 - p.dataIndex]
        return `<strong>${d.rule_name}</strong><br/>命中次数: ${d.hit_count}<br/>严重程度: ${d.severity}`
      }
    },
    grid: { left: '3%', right: '15%', bottom: '3%', top: '3%', containLabel: true },
    xAxis: {
      type: 'value',
      max: maxCount * 1.2,
      axisLabel: { color: '#9CA3AF', fontSize: 11 },
      splitLine: { lineStyle: { color: '#F3F4F6' } }
    },
    yAxis: {
      type: 'category',
      data: data.map(d => d.rule_name.length > 8 ? d.rule_name.slice(0, 8) + '...' : d.rule_name),
      axisLabel: { color: '#374151', fontSize: 12 },
      axisTick: { show: false },
      axisLine: { show: false }
    },
    series: [{
      type: 'bar',
      barWidth: 18,
      data: data.map(d => ({
        value: d.hit_count,
        itemStyle: {
          borderRadius: [0, 6, 6, 0],
          color: d.severity === '高风险' ? '#EF4444' : d.severity === '关注' ? '#F59E0B' : '#3B82F6'
        }
      })),
      label: { show: true, position: 'right', color: '#6B7280', fontSize: 12, formatter: (p: any) => `${p.value} 次` }
    }]
  }
})

// ── 风险预警严重程度样式 ──
function severityStyle(severity: string) {
  switch (severity) {
    case '高风险': return { bg: 'bg-red-50', text: 'text-red-700', border: 'border-red-200', dot: 'bg-red-500' }
    case '关注': return { bg: 'bg-amber-50', text: 'text-amber-700', border: 'border-amber-200', dot: 'bg-amber-500' }
    default: return { bg: 'bg-blue-50', text: 'text-blue-700', border: 'border-blue-200', dot: 'bg-blue-500' }
  }
}

function formatAlertTime(timeStr: string) {
  if (!timeStr) return ''
  const d = new Date(timeStr)
  const now = new Date()
  const diffMs = now.getTime() - d.getTime()
  const diffMin = Math.floor(diffMs / 60000)
  if (diffMin < 60) return `${diffMin} 分钟前`
  const diffH = Math.floor(diffMin / 60)
  if (diffH < 24) return `${diffH} 小时前`
  const diffD = Math.floor(diffH / 24)
  return `${diffD} 天前`
}

function goToClaim(claimId: string) {
  router.push(`/claims/${claimId}`)
}
</script>

<template>
  <div class="space-y-8">
    <!-- 标题 -->
    <header>
      <div>
        <h2 class="text-3xl font-bold text-gray-900 tracking-tight">业务管理看板</h2>
        <p class="text-gray-500 mt-1">全局风控数据与理赔状态可视化分析</p>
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

      <!-- ═══ 图表区：下排（理赔率趋势 + 规则命中 & 风险预警） ═══ -->
      <section class="grid grid-cols-5 gap-6">
        <!-- 理赔率趋势折线面积图 -->
        <div class="col-span-3 bg-white border border-gray-100 rounded-2xl shadow-sm p-6">
          <div class="flex items-center gap-2 mb-1">
            <div class="w-1.5 h-5 bg-blue-500 rounded-full"></div>
            <h3 class="font-bold text-gray-900 text-base">理赔率趋势</h3>
          </div>
          <p class="text-xs text-gray-400 mb-4 ml-4">近7日理赔率走势与预警线</p>
          <VChart :option="claimRateTrendOption" autoresize style="height: 280px" />
        </div>

        <!-- 规则命中 Top5 + 风险预警 -->
        <div class="col-span-2 bg-white border border-gray-100 rounded-2xl shadow-sm p-6 flex flex-col">
          <!-- 规则命中 Top5 -->
          <div class="mb-4">
            <div class="flex items-center gap-2 mb-1">
              <div class="w-1.5 h-5 bg-amber-500 rounded-full"></div>
              <h3 class="font-bold text-gray-900 text-base">规则命中 Top 5</h3>
            </div>
            <p class="text-xs text-gray-400 mb-3 ml-4">命中次数最多的风控规则</p>
            <VChart v-if="ruleHitData.length > 0" :option="ruleHitOption" autoresize style="height: 180px" />
            <div v-else class="h-[180px] flex items-center justify-center text-gray-400 text-sm">暂无规则命中数据</div>
          </div>

          <!-- 风险预警信号 -->
          <div class="flex-1 border-t border-gray-100 pt-4">
            <div class="flex items-center gap-2 mb-3">
              <div class="w-1.5 h-5 bg-red-500 rounded-full"></div>
              <h3 class="font-bold text-gray-900 text-base">风险预警</h3>
              <span v-if="riskAlertData.length > 0" class="ml-auto px-2 py-0.5 bg-red-50 text-red-600 text-xs font-bold rounded-full">
                {{ riskAlertData.length }} 条
              </span>
            </div>
            <div v-if="riskAlertData.length > 0" class="space-y-2 max-h-[200px] overflow-y-auto">
              <div v-for="alert in riskAlertData" :key="alert.claim_id + alert.alert_time"
                :class="['flex items-center gap-3 p-2.5 rounded-lg border cursor-pointer hover:shadow-sm transition-all', severityStyle(alert.severity).bg, severityStyle(alert.severity).border]"
                @click="goToClaim(alert.claim_id)">
                <div :class="['w-2 h-2 rounded-full flex-shrink-0', severityStyle(alert.severity).dot]"></div>
                <div class="flex-1 min-w-0">
                  <div class="flex items-center gap-2">
                    <span class="text-sm font-semibold text-gray-900 truncate">{{ alert.claim_no }}</span>
                    <span :class="['text-[10px] px-1.5 py-0.5 rounded font-bold', severityStyle(alert.severity).text, severityStyle(alert.severity).bg]">
                      {{ alert.severity }}
                    </span>
                  </div>
                  <div class="text-xs text-gray-500 truncate">{{ alert.rule_name }}</div>
                </div>
                <span class="text-[11px] text-gray-400 flex-shrink-0">{{ formatAlertTime(alert.alert_time) }}</span>
              </div>
            </div>
            <div v-else class="flex items-center justify-center h-20 text-gray-400 text-sm">
              <ShieldAlert class="w-4 h-4 mr-1" /> 暂无风险预警
            </div>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>
