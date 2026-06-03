<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, RotateCcw, Plus, Trash2, AlertCircle, FileText } from 'lucide-vue-next'
import { getClaimDetail, resubmitClaim, type ClaimDetail as ClaimDetailType, type ResubmitClaimRequest } from '../../api/client'

const route = useRoute()
const router = useRouter()
const user = JSON.parse(localStorage.getItem('user') || '{}')
const isEntryClerk = computed(() => user.role === 'entry_clerk' || user.role === 'manager')

const claimId = route.params.id as string
const claim = ref<ClaimDetailType | null>(null)
const isLoading = ref(true)
const errors = ref<Record<string, string>>({})
const showSuccess = ref(false)

const lines = ref<{ sub_amt: string; diag_code: string; diag_desc: string; prov_code: string; prov_name: string; prov_level: string; prov_dept: string; ben_type: string; ben_head: string; ben_head_type: string; kind_code: string; scma_oid_prod_type: string; scma_oid_country_treatment: string; incur_date_from: string; incur_date_to: string; invoice_no: string }[]>([])

const loadClaimDetail = async () => {
  isLoading.value = true
  try {
    const response = await getClaimDetail(claimId)
    if (response.code === 0) {
      claim.value = response.data
      const oldLines = response.data.latest_submission.lines || []
      lines.value = oldLines.map(line => ({
        sub_amt: line.sub_amt.toString(),
        diag_code: line.diag_code || '',
        diag_desc: line.diag_desc || '',
        prov_code: line.prov_code || '',
        prov_name: line.prov_name || '',
        prov_level: line.prov_level || '',
        prov_dept: line.prov_dept || '',
        ben_type: line.ben_type || '',
        ben_head: line.ben_head || '',
        ben_head_type: line.ben_head_type || '',
        kind_code: line.kind_code || '',
        scma_oid_prod_type: line.scma_oid_prod_type || '',
        scma_oid_country_treatment: line.scma_oid_country_treatment || '',
        incur_date_from: line.incur_date_from || '',
        incur_date_to: line.incur_date_to || '',
        invoice_no: line.invoice_no || ''
      }))
    }
  } catch (error) {
    console.error('Failed to load claim detail:', error)
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  loadClaimDetail()
})

const addLine = () => lines.value.push({ sub_amt: '', diag_code: '', diag_desc: '', prov_code: '', prov_name: '', prov_level: '', prov_dept: '', ben_type: '', ben_head: '', ben_head_type: '', kind_code: '', scma_oid_prod_type: '', scma_oid_country_treatment: '', incur_date_from: '', incur_date_to: '', invoice_no: '' })
const removeLine = (idx: number) => lines.value.splice(idx, 1)

const validate = () => {
  errors.value = {}
  
  if (lines.value.length === 0) {
    errors.value.lines = '至少需要一条费用明细'
  } else {
    lines.value.forEach((line, idx) => {
      if (!line.sub_amt || parseFloat(line.sub_amt) <= 0) {
        errors.value[`line_${idx}_sub_amt`] = '金额必须为正数'
      }
      if (!line.diag_desc.trim()) {
        errors.value[`line_${idx}_diag_desc`] = '请输入诊断名称'
      }
      if (!line.prov_name.trim()) {
        errors.value[`line_${idx}_prov_name`] = '请输入就诊医院'
      }
    })
  }
  
  return Object.keys(errors.value).length === 0
}

const submit = async () => {
  if (!validate()) return
  
  isLoading.value = true
  
  try {
    const requestData: ResubmitClaimRequest = {
      lines: lines.value.map(line => ({
        sub_amt: parseFloat(line.sub_amt),
        invoice_no: line.invoice_no || undefined,
        diag_code: line.diag_code || undefined,
        diag_desc: line.diag_desc,
        prov_code: line.prov_code || undefined,
        prov_name: line.prov_name,
        prov_level: line.prov_level || undefined,
        prov_dept: line.prov_dept || undefined,
        ben_type: line.ben_type || undefined,
        ben_head: line.ben_head || undefined,
        ben_head_type: line.ben_head_type || undefined,
        kind_code: line.kind_code || undefined,
        scma_oid_prod_type: line.scma_oid_prod_type || undefined,
        scma_oid_country_treatment: line.scma_oid_country_treatment || undefined,
        incur_date_from: line.incur_date_from || undefined,
        incur_date_to: line.incur_date_to || undefined
      }))
    }
    
    const response = await resubmitClaim(claimId, requestData)
    
    if (response.code === 0) {
      showSuccess.value = true
      setTimeout(() => {
        router.push(`/claims/${claimId}`)
      }, 2000)
    } else {
      errors.value.submit = response.message || '提交失败'
    }
  } catch (error) {
    const errMsg = error instanceof Error ? error.message : '提交失败'
    if (errMsg.includes('409')) {
      errors.value.submit = '当前状态不可补件，请刷新页面重试'
    } else {
      errors.value.submit = errMsg
    }
  } finally {
    isLoading.value = false
  }
}

const riskColors: Record<string, string> = {
  '低': 'bg-green-100 text-green-700',
  '中': 'bg-amber-100 text-amber-700',
  '高': 'bg-red-100 text-red-700'
}

const rejectReason = computed(() => {
  if (!claim.value?.reviews || claim.value.reviews.length === 0) return ''
  const lastReview = claim.value.reviews[0]
  return lastReview?.review_reason || '请根据审核意见补充完善材料'
})
</script>

<template>
  <div class="max-w-4xl mx-auto space-y-8">
    <!-- 成功提示 -->
    <div v-if="showSuccess" class="fixed top-20 right-8 z-50 bg-green-50 border border-green-100 rounded-2xl p-6 shadow-xl flex items-center gap-4 max-w-sm">
      <div class="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center">
        <RotateCcw class="w-6 h-6 text-green-600" />
      </div>
      <div>
        <h3 class="font-bold text-green-800">补件成功</h3>
        <p class="text-green-600 text-sm">案件已重新提交审核</p>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="isLoading && !showSuccess" class="py-20 text-center">
      <div class="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
      <p class="text-gray-500 mt-4">加载中...</p>
    </div>

    <template v-else-if="claim && isEntryClerk">
      <!-- 顶部导航 -->
      <header class="flex items-center gap-4">
        <button @click="router.back()" class="p-2 hover:bg-gray-100 rounded-xl transition-colors">
          <ArrowLeft class="w-5 h-5 text-gray-600" />
        </button>
        <div>
          <div class="flex items-center gap-3">
            <h2 class="text-2xl font-bold text-gray-900">补件重提</h2>
            <span :class="['px-3 py-1 rounded-full text-sm font-medium', riskColors[claim.latest_submission.overall_level]]">
              {{ claim.latest_submission.overall_level }}风险
            </span>
          </div>
          <p class="text-gray-500 text-sm mt-1">案件编号: {{ claim.claim_id }}</p>
        </div>
      </header>

      <!-- 拒付理由提示 -->
      <div class="bg-amber-50 border border-amber-200 rounded-2xl p-6">
        <div class="flex items-start gap-3">
          <div class="w-8 h-8 bg-amber-100 rounded-lg flex items-center justify-center flex-shrink-0">
            <AlertCircle class="w-4 h-4 text-amber-600" />
          </div>
          <div>
            <h3 class="font-semibold text-amber-800">审核意见（需补充）</h3>
            <p class="text-amber-700 mt-1">{{ rejectReason }}</p>
          </div>
        </div>
        <div class="mt-4 pt-4 border-t border-amber-200">
          <div class="flex items-center gap-2 text-sm text-amber-600">
            <FileText class="w-4 h-4" />
            <span>补件次数：{{ claim.appeal_count }} / 2</span>
          </div>
        </div>
      </div>

      <!-- 原提交版本信息 -->
      <div class="bg-gray-50/50 rounded-2xl p-6 border border-gray-100">
        <h3 class="font-semibold text-gray-700 mb-4">原提交版本 #{{ claim.latest_submission.submission_no }}</h3>
        <div class="space-y-2">
          <div v-for="(line, idx) in claim.latest_submission.lines" :key="line.line_id" class="p-3 bg-white rounded-xl border border-gray-100">
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-4">
                <span class="text-xs font-medium text-gray-400">原明细 {{ idx + 1 }}</span>
                <span class="font-semibold">¥{{ line.sub_amt.toLocaleString() }}</span>
                <span class="text-sm text-gray-500">{{ line.diag_desc }}</span>
                <span class="text-sm text-gray-400">{{ line.prov_name }}</span>
              </div>
              <span v-if="line.is_focus_line" class="text-xs text-red-500 font-medium">
                高风险
              </span>
            </div>
            <div v-if="line.focus_reason" class="mt-2 text-xs text-red-500">
              {{ line.focus_reason }}
            </div>
          </div>
        </div>
      </div>

      <!-- 新提交表单 -->
      <form @submit.prevent="submit" class="space-y-6">
        <section class="p-6 bg-white border border-gray-100 rounded-2xl">
          <div class="flex justify-between items-center mb-4">
            <h3 class="font-semibold text-gray-800">修改后的费用明细</h3>
            <button type="button" @click="addLine" class="text-sm font-bold text-blue-600 hover:text-blue-700 flex items-center gap-1">
              <Plus class="w-4 h-4"/>添加一行
            </button>
          </div>
          
          <p v-if="errors.lines" class="text-red-500 text-xs mb-3 flex items-center gap-1">
            <AlertCircle class="w-3 h-3" /> {{ errors.lines }}
          </p>
          
          <div class="space-y-3">
            <div v-for="(line, idx) in lines" :key="idx" class="p-3 bg-gray-50 rounded-xl border border-gray-100/50">
              <div class="grid grid-cols-5 gap-3">
                <div>
                  <label class="block text-xs text-gray-400 mb-1">金额 (元) <span class="text-red-500">*</span></label>
                  <input 
                    v-model="line.sub_amt" 
                    type="number" 
                    :class="[
                      'w-full p-2 rounded-lg text-sm',
                      errors[`line_${idx}_sub_amt`] ? 'bg-red-50/50 border-red-200' : 'bg-white border border-gray-100'
                    ]"
                  />
                </div>
                <div>
                  <label class="block text-xs text-gray-400 mb-1">诊断名称 <span class="text-red-500">*</span></label>
                  <input 
                    v-model="line.diag_desc" 
                    type="text" 
                    :class="[
                      'w-full p-2 rounded-lg text-sm',
                      errors[`line_${idx}_diag_desc`] ? 'bg-red-50/50 border-red-200' : 'bg-white border border-gray-100'
                    ]"
                  />
                </div>
                <div>
                  <label class="block text-xs text-gray-400 mb-1">就诊医院 <span class="text-red-500">*</span></label>
                  <input 
                    v-model="line.prov_name" 
                    type="text" 
                    :class="[
                      'w-full p-2 rounded-lg text-sm',
                      errors[`line_${idx}_prov_name`] ? 'bg-red-50/50 border-red-200' : 'bg-white border border-gray-100'
                    ]"
                  />
                </div>
                <div>
                  <label class="block text-xs text-gray-400 mb-1">医院级别</label>
                  <select v-model="line.prov_level" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm">
                    <option value="">选择级别</option>
                    <option value="一级">一级</option>
                    <option value="二级">二级</option>
                    <option value="三级">三级</option>
                    <option value="医保">医保</option>
                    <option value="非医保">非医保</option>
                    <option value="未评级">未评级</option>
                    <option value="未知">未知</option>
                  </select>
                </div>
                <div class="flex items-end">
                  <button 
                    type="button" 
                    @click="removeLine(idx)" 
                    :disabled="lines.length === 1" 
                    class="w-full p-2 text-gray-400 hover:text-red-500 disabled:opacity-30 border border-gray-100 rounded-lg"
                  >
                    <Trash2 class="w-5 h-5 mx-auto"/>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </section>

        <p v-if="errors.submit" class="text-red-500 text-sm flex items-center gap-1">
          <AlertCircle class="w-4 h-4" /> {{ errors.submit }}
        </p>

        <div class="flex justify-end gap-4">
          <button type="button" @click="router.back()" class="px-6 py-3 font-bold text-gray-500 bg-gray-100 rounded-xl hover:bg-gray-200">取消</button>
          <button 
            type="submit" 
            :disabled="isLoading"
            class="px-8 py-3 font-bold text-white bg-amber-600 rounded-xl hover:bg-amber-700 shadow-lg shadow-amber-500/30 flex items-center gap-2 disabled:opacity-50"
          >
            <RotateCcw class="w-5 h-5"/> 
            <span v-if="!isLoading">提交补件</span>
            <span v-else>提交中...</span>
          </button>
        </div>
      </form>
    </template>

    <!-- 无权限状态 -->
    <div v-else-if="!isEntryClerk" class="py-16 text-center">
      <div class="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
        <AlertCircle class="w-8 h-8 text-gray-400" />
      </div>
      <p class="text-gray-500">您没有权限进行补件操作</p>
      <button @click="router.back()" class="mt-4 text-blue-600 font-medium">返回</button>
    </div>
  </div>
</template>
