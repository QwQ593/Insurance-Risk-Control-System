<script setup lang="ts">
import { ref } from 'vue'
import { Plus, Trash2, UploadCloud, AlertCircle, FileSpreadsheet, CheckCircle, X } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { createClaim, batchImportClaims, type CreateClaimRequest } from '../../api/client'

const router = useRouter()
// ── Tab 切换 ──
const activeTab = ref<'manual' | 'excel'>('manual')

// ── 手动录入表单 ──
const form = ref({
  applicant_name: '',
  contact_phone: '',
  member_type: '',
  source_claim_no: '',
  incident_desc: ''
})
const lines = ref([{ sub_amt: '', diag_code: '', diag_desc: '', prov_code: '', prov_name: '', prov_level: '', prov_dept: '', ben_type: '', ben_head: '', ben_head_type: '', kind_code: '', scma_oid_prod_type: '', scma_oid_country_treatment: '', incur_date_from: '', incur_date_to: '', invoice_no: '' }])
const errors = ref<Record<string, string>>({})
const isLoading = ref(false)

const addLine = () => lines.value.push({ sub_amt: '', diag_code: '', diag_desc: '', prov_code: '', prov_name: '', prov_level: '', prov_dept: '', ben_type: '', ben_head: '', ben_head_type: '', kind_code: '', scma_oid_prod_type: '', scma_oid_country_treatment: '', incur_date_from: '', incur_date_to: '', invoice_no: '' })
const removeLine = (idx: number) => lines.value.splice(idx, 1)

const validate = () => {
  errors.value = {}
  
  if (!form.value.applicant_name.trim()) {
    errors.value.applicant_name = '请输入申请人姓名'
  }
  
  if (lines.value.length === 0) {
    errors.value.lines = '至少需要一条费用明细'
  } else {
    lines.value.forEach((line, idx) => {
      const amount = parseFloat(line.sub_amt)
      if (!line.sub_amt || isNaN(amount) || amount <= 0) {
        errors.value[`line_${idx}_sub_amt`] = '金额必须为正数'
      }
      if (!line.diag_desc.trim()) {
        errors.value[`line_${idx}_diag_desc`] = '请输入诊断名称'
      }
      if (!line.prov_name.trim()) {
        errors.value[`line_${idx}_prov_name`] = '请输入就诊医院'
      }
      if (!line.incur_date_from) {
        errors.value[`line_${idx}_incur_date_from`] = '请输入费用开始日期'
      }
    })
  }
  
  return Object.keys(errors.value).length === 0
}

const submit = async () => {
  if (!validate()) return
  
  isLoading.value = true
  
  try {
    const requestData: CreateClaimRequest = {
      applicant_name: form.value.applicant_name,
      contact_phone: form.value.contact_phone || undefined,
      member_type: form.value.member_type || undefined,
      source_claim_no: form.value.source_claim_no || undefined,
      incident_desc: form.value.incident_desc || undefined,
      lines: lines.value.map(line => ({
        sub_amt: parseFloat(line.sub_amt),
        invoice_no: line.invoice_no || undefined,
        diag_code: line.diag_code || undefined,
        diag_desc: line.diag_desc || undefined,
        prov_code: line.prov_code || undefined,
        prov_name: line.prov_name || undefined,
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
    
    const response = await createClaim(requestData)
    
    if (response.code === 0) {
      router.push(`/claims/${response.data.claim_id}`)
    } else {
      errors.value.submit = response.message || '提交失败'
    }
  } catch (error) {
    errors.value.submit = error instanceof Error ? error.message : '提交失败，请稍后重试'
  } finally {
    isLoading.value = false
  }
}

// ── Excel 批量导入 ──
const excelFile = ref<File | null>(null)
const isImporting = ref(false)
const importResult = ref<{ success: number; failed: number; errors: string[] } | null>(null)

const handleFileSelect = (e: Event) => {
  const target = e.target as HTMLInputElement
  if (target.files && target.files[0]) {
    excelFile.value = target.files[0]
    importResult.value = null
  }
}

const handleDrop = (e: DragEvent) => {
  e.preventDefault()
  if (e.dataTransfer?.files && e.dataTransfer.files[0]) {
    const file = e.dataTransfer.files[0]
    if (file.name.endsWith('.xlsx') || file.name.endsWith('.xls')) {
      excelFile.value = file
      importResult.value = null
    }
  }
}

const handleDragOver = (e: DragEvent) => {
  e.preventDefault()
}

const removeFile = () => {
  excelFile.value = null
  importResult.value = null
}

const submitImport = async () => {
  if (!excelFile.value) return
  isImporting.value = true
  importResult.value = null
  try {
    const res = await batchImportClaims(excelFile.value)
    importResult.value = res.data
  } catch (error) {
    errors.value.submit = error instanceof Error ? error.message : '导入失败'
  } finally {
    isImporting.value = false
  }
}
</script>

<template>
  <div class="max-w-4xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
    <header>
      <h2 class="text-3xl font-bold text-gray-900 tracking-tight">新建案件录入</h2>
      <p class="text-gray-500 mt-1">手动录入或通过 Excel 批量导入案件数据。</p>
    </header>

    <!-- Tab 切换 -->
    <div class="flex gap-1 p-1 bg-gray-100 rounded-xl w-fit">
      <button
        @click="activeTab = 'manual'"
        :class="[
          'px-5 py-2 rounded-lg text-sm font-medium transition-all',
          activeTab === 'manual' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'
        ]"
      >
        手动录入
      </button>
      <button
        @click="activeTab = 'excel'"
        :class="[
          'px-5 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-1.5',
          activeTab === 'excel' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'
        ]"
      >
        <FileSpreadsheet class="w-4 h-4" /> Excel 批量导入
      </button>
    </div>

    <!-- ═══ 手动录入 Tab ═══ -->
    <form v-if="activeTab === 'manual'" @submit.prevent="submit" class="space-y-6">
      <section class="p-8 bg-white border border-gray-100 rounded-3xl shadow-sm">
        <h3 class="text-lg font-bold text-gray-900 mb-6 flex items-center gap-2"><span class="w-2 h-6 bg-blue-500 rounded-full"></span>申请人信息</h3>
        <div class="grid grid-cols-2 gap-6">
          <div>
            <label class="block text-xs font-bold text-gray-400 uppercase mb-2">申请人姓名 <span class="text-red-500">*</span></label>
            <input 
              v-model="form.applicant_name" 
              type="text" 
              required 
              :class="[
                'w-full p-3 rounded-xl text-sm',
                errors.applicant_name ? 'bg-red-50/50 border-red-200' : 'bg-gray-50 border border-gray-100'
              ]"
              placeholder="请输入申请人姓名"
            />
            <p v-if="errors.applicant_name" class="text-red-500 text-xs mt-1 flex items-center gap-1">
              <AlertCircle class="w-3 h-3" /> {{ errors.applicant_name }}
            </p>
          </div>
          <div>
            <label class="block text-xs font-bold text-gray-400 uppercase mb-2">联系电话</label>
            <input 
              v-model="form.contact_phone" 
              type="text" 
              class="w-full p-3 bg-gray-50 border border-gray-100 rounded-xl text-sm"
              placeholder="请输入联系电话"
            />
          </div>
          <div>
            <label class="block text-xs font-bold text-gray-400 uppercase mb-2">人员类别</label>
            <select v-model="form.member_type" class="w-full p-3 bg-gray-50 border border-gray-100 rounded-xl text-sm">
              <option value="">请选择人员类别</option>
              <option value="Applicant">投保人</option>
              <option value="Spouse">配偶</option>
              <option value="Child">子女</option>
              <option value="Parents">父母</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold text-gray-400 uppercase mb-2">来源赔案号</label>
            <input 
              v-model="form.source_claim_no" 
              type="text" 
              class="w-full p-3 bg-gray-50 border border-gray-100 rounded-xl text-sm"
              placeholder="请输入来源赔案号"
            />
          </div>
          <div class="col-span-2">
            <label class="block text-xs font-bold text-gray-400 uppercase mb-2">事故描述</label>
            <textarea 
              v-model="form.incident_desc"
              rows="3" 
              class="w-full p-3 bg-gray-50 border border-gray-100 rounded-xl text-sm"
              placeholder="请描述事故详情"
            ></textarea>
          </div>
        </div>
      </section>

      <section class="p-8 bg-white border border-gray-100 rounded-3xl shadow-sm">
        <div class="flex justify-between items-center mb-6">
          <h3 class="text-lg font-bold text-gray-900 flex items-center gap-2"><span class="w-2 h-6 bg-green-500 rounded-full"></span>费用明细</h3>
          <button type="button" @click="addLine" class="text-sm font-bold text-blue-600 hover:text-blue-700 flex items-center gap-1">
            <Plus class="w-4 h-4"/>添加一行
          </button>
        </div>
        
        <p v-if="errors.lines" class="text-red-500 text-xs mb-3 flex items-center gap-1">
          <AlertCircle class="w-3 h-3" /> {{ errors.lines }}
        </p>
        
        <div class="space-y-3">
          <div v-for="(line, idx) in lines" :key="idx" class="p-4 bg-gray-50 rounded-2xl border border-gray-100/50">
            <div class="grid grid-cols-6 gap-3">
              <div>
                <label class="block text-xs text-gray-400 mb-1">金额 (元) <span class="text-red-500">*</span></label>
                <input 
                  v-model="line.sub_amt" 
                  type="number" 
                  placeholder="金额" 
                  :class="[
                    'w-full p-2 rounded-lg text-sm',
                    errors[`line_${idx}_sub_amt`] ? 'bg-red-50/50 border-red-200' : 'bg-white border border-gray-100'
                  ]"
                />
                <p v-if="errors[`line_${idx}_sub_amt`]" class="text-red-500 text-xs mt-1">{{ errors[`line_${idx}_sub_amt`] }}</p>
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">诊断名称 <span class="text-red-500">*</span></label>
                <input 
                  v-model="line.diag_desc" 
                  type="text" 
                  placeholder="诊断名称" 
                  :class="[
                    'w-full p-2 rounded-lg text-sm',
                    errors[`line_${idx}_diag_desc`] ? 'bg-red-50/50 border-red-200' : 'bg-white border border-gray-100'
                  ]"
                />
                <p v-if="errors[`line_${idx}_diag_desc`]" class="text-red-500 text-xs mt-1">{{ errors[`line_${idx}_diag_desc`] }}</p>
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">就诊医院 <span class="text-red-500">*</span></label>
                <input 
                  v-model="line.prov_name" 
                  type="text" 
                  placeholder="就诊医院" 
                  :class="[
                    'w-full p-2 rounded-lg text-sm',
                    errors[`line_${idx}_prov_name`] ? 'bg-red-50/50 border-red-200' : 'bg-white border border-gray-100'
                  ]"
                />
                <p v-if="errors[`line_${idx}_prov_name`]" class="text-red-500 text-xs mt-1">{{ errors[`line_${idx}_prov_name`] }}</p>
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
              <div>
                <label class="block text-xs text-gray-400 mb-1">费用开始日期 <span class="text-red-500">*</span></label>
                <input 
                  v-model="line.incur_date_from" 
                  type="date" 
                  :class="[
                    'w-full p-2 rounded-lg text-sm',
                    errors[`line_${idx}_incur_date_from`] ? 'bg-red-50/50 border-red-200' : 'bg-white border border-gray-100'
                  ]"
                />
                <p v-if="errors[`line_${idx}_incur_date_from`]" class="text-red-500 text-xs mt-1">{{ errors[`line_${idx}_incur_date_from`] }}</p>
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
            <div class="grid grid-cols-6 gap-3 mt-3">
              <div>
                <label class="block text-xs text-gray-400 mb-1">诊断编码</label>
                <input v-model="line.diag_code" type="text" placeholder="如 J06.900" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm" />
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">医院代码</label>
                <input v-model="line.prov_code" type="text" placeholder="如 11322" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm" />
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">医院科室</label>
                <input v-model="line.prov_dept" type="text" placeholder="如 心血管内科" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm" />
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">责任类型</label>
                <select v-model="line.ben_type" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm">
                  <option value="">选择类型</option>
                  <option value="OP">门诊(OP)</option>
                  <option value="IP">住院(IP)</option>
                </select>
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">费用结束日期</label>
                <input v-model="line.incur_date_to" type="date" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm" />
              </div>
              <div></div>
            </div>
            <div class="grid grid-cols-5 gap-3 mt-3">
              <div>
                <label class="block text-xs text-gray-400 mb-1">福利项目</label>
                <input v-model="line.ben_head" type="text" placeholder="如 F-YPF" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm" />
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">福利类型</label>
                <select v-model="line.ben_head_type" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm">
                  <option value="">选择类型</option>
                  <option value="CWF">CWF</option>
                  <option value="JCF">JCF</option>
                  <option value="YPF">YPF</option>
                </select>
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">险种代码</label>
                <input v-model="line.kind_code" type="text" placeholder="如 员工" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm" />
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">产品类型</label>
                <select v-model="line.scma_oid_prod_type" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm">
                  <option value="">选择产品</option>
                  <option value="PRODUCT_MD">PRODUCT_MD</option>
                  <option value="PRODUCT_PA">PRODUCT_PA</option>
                </select>
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">治疗国家</label>
                <input v-model="line.scma_oid_country_treatment" type="text" placeholder="如 COUNTRY_086" class="w-full p-2 bg-white border border-gray-100 rounded-lg text-sm" />
              </div>
            </div>
          </div>
        </div>
      </section>

      <p v-if="errors.submit" class="text-red-500 text-sm flex items-center gap-1">
        <AlertCircle class="w-4 h-4" /> {{ errors.submit }}
      </p>

      <div class="flex justify-end gap-4 pt-4">
        <button type="button" @click="router.back()" class="px-6 py-3 font-bold text-gray-500 bg-gray-100 rounded-xl hover:bg-gray-200">取消</button>
        <button 
          type="submit" 
          :disabled="isLoading"
          class="px-8 py-3 font-bold text-white bg-blue-600 rounded-xl hover:bg-blue-700 shadow-lg shadow-blue-500/30 flex items-center gap-2 disabled:opacity-50"
        >
          <UploadCloud class="w-5 h-5"/> 
          <span v-if="!isLoading">提交系统风控</span>
          <span v-else>提交中...</span>
        </button>
      </div>
    </form>

    <!-- ═══ Excel 批量导入 Tab ═══ -->
    <div v-if="activeTab === 'excel'" class="space-y-6">
      <!-- 上传区域 -->
      <section
        class="p-8 bg-white border border-gray-100 rounded-3xl shadow-sm"
        @drop="handleDrop"
        @dragover="handleDragOver"
      >
        <h3 class="text-lg font-bold text-gray-900 mb-2 flex items-center gap-2">
          <span class="w-2 h-6 bg-green-500 rounded-full"></span>上传 Excel 文件
        </h3>
        <p class="text-xs text-gray-400 mb-6 ml-4">支持 .xlsx / .xls 格式，拖拽或点击选择文件</p>

        <!-- 未选文件时的拖拽区域 -->
        <div v-if="!excelFile"
          class="border-2 border-dashed border-gray-200 rounded-2xl p-10 text-center hover:border-blue-300 hover:bg-blue-50/30 transition-all cursor-pointer"
          @click="(document.getElementById('excel-file-input') as HTMLInputElement)?.click()"
        >
          <UploadCloud class="w-12 h-12 text-gray-300 mx-auto mb-4" />
          <p class="text-sm font-medium text-gray-600 mb-1">点击选择文件或将 Excel 拖拽到此处</p>
          <p class="text-xs text-gray-400">支持 .xlsx、.xls 格式</p>
          <input
            id="excel-file-input"
            type="file"
            accept=".xlsx,.xls"
            class="hidden"
            @change="handleFileSelect"
          />
        </div>

        <!-- 已选文件的展示 -->
        <div v-else class="flex items-center justify-between p-4 bg-blue-50/50 border border-blue-100 rounded-xl">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
              <FileSpreadsheet class="w-5 h-5 text-blue-600" />
            </div>
            <div>
              <p class="text-sm font-medium text-gray-900">{{ excelFile.name }}</p>
              <p class="text-xs text-gray-400">{{ (excelFile.size / 1024).toFixed(1) }} KB</p>
            </div>
          </div>
          <button @click="removeFile" class="p-1.5 text-gray-400 hover:text-red-500 transition-colors">
            <X class="w-5 h-5" />
          </button>
        </div>

        <!-- Excel 格式说明 -->
        <div class="mt-6 p-4 bg-gray-50 rounded-xl">
          <p class="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Excel 格式要求</p>
          <div class="grid grid-cols-2 gap-x-8 gap-y-1 text-xs text-gray-500">
            <div><span class="font-medium text-red-500">*</span> SUB_AMT — 申报金额（必填）</div>
            <div>DIAG_CODE — 诊断编码</div>
            <div><span class="font-medium text-red-500">*</span> DIAG_DESC — 诊断描述（必填之一）</div>
            <div>PROV_CODE — 医疗机构编码</div>
            <div><span class="font-medium text-red-500">*</span> PROV_NAME — 医疗机构名称（必填之一）</div>
            <div>PROV_LEVEL — 医院等级</div>
            <div>申请人 / APPLICANT — 申请人姓名（按此列分组合并案件）</div>
            <div>INCUR_DATE_FROM / INCUR_DATE_TO — 费用发生日期</div>
          </div>
        </div>
      </section>

      <!-- 导入结果 -->
      <section v-if="importResult" class="p-6 bg-white border border-gray-100 rounded-2xl shadow-sm">
        <div class="flex items-center gap-2 mb-4">
          <CheckCircle :class="['w-5 h-5', importResult.failed === 0 ? 'text-green-500' : 'text-amber-500']" />
          <h3 class="font-bold text-gray-900">导入结果</h3>
        </div>
        <div class="flex gap-6 mb-4">
          <div class="text-center">
            <div class="text-2xl font-black text-green-600">{{ importResult.success }}</div>
            <div class="text-xs text-gray-400">成功导入</div>
          </div>
          <div class="text-center" v-if="importResult.failed > 0">
            <div class="text-2xl font-black text-red-500">{{ importResult.failed }}</div>
            <div class="text-xs text-gray-400">导入失败</div>
          </div>
        </div>
        <div v-if="importResult.errors.length > 0" class="max-h-40 overflow-y-auto space-y-1">
          <div v-for="(err, idx) in importResult.errors" :key="idx" class="text-xs text-red-500 bg-red-50 px-3 py-1.5 rounded-lg">
            {{ err }}
          </div>
        </div>
      </section>

      <!-- 操作按钮 -->
      <div class="flex justify-end gap-4 pt-2">
        <button type="button" @click="router.back()" class="px-6 py-3 font-bold text-gray-500 bg-gray-100 rounded-xl hover:bg-gray-200">返回</button>
        <button
          @click="submitImport"
          :disabled="!excelFile || isImporting"
          class="px-8 py-3 font-bold text-white bg-green-600 rounded-xl hover:bg-green-700 shadow-lg shadow-green-500/30 flex items-center gap-2 disabled:opacity-50"
        >
          <UploadCloud class="w-5 h-5"/>
          <span v-if="!isImporting">开始导入</span>
          <span v-else>导入中...</span>
        </button>
      </div>

      <!-- 错误提示 -->
      <p v-if="errors.submit" class="text-red-500 text-sm flex items-center gap-1">
        <AlertCircle class="w-4 h-4" /> {{ errors.submit }}
      </p>
    </div>
  </div>
</template>
