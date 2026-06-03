import type { 
  User
} from '../types'
import type {
  ClaimListItem,
  ClaimDetail,
  Account,
  DashboardSummary,
  DistributionItem,
  ApiResponse,
  PageResponse,
  CreateClaimRequest,
  ResubmitClaimRequest,
  SubmitReviewRequest,
  CreateAccountRequest,
  LatestSubmission,
  Applicant,
  Submission,
  ClaimLine,
  RiskResult,
  ReviewRecord,
  SubmitReviewResponse,
  ResubmitClaimResponse
} from './client'

// 模拟延迟
const delay = (ms: number = 300) => new Promise(resolve => setTimeout(resolve, ms))

// 生成随机request_id
const generateRequestId = () => `req_${Math.random().toString(16).substring(2, 14)}`

// 模拟用户数据
const mockUsers: User[] = [
  {
    account_id: 'U001',
    username: 'admin',
    display_name: '系统管理员',
    role: 'manager',
    status: '启用'
  },
  {
    account_id: 'U002',
    username: 'entry',
    display_name: '张录入',
    role: 'entry_clerk',
    status: '启用'
  },
  {
    account_id: 'U003',
    username: 'review',
    display_name: '李审核',
    role: 'reviewer',
    status: '启用'
  }
]

// 创建模拟applicant对象
const createApplicant = (name: string): Applicant => ({
  applicant_id: `A${Math.random().toString(16).substring(2, 6).toUpperCase()}`,
  applicant_name: name,
  contact_phone: '138****1234',
  member_type: '职工'
})

// 创建模拟latest_submission对象
const createLatestSubmission = (level: string): LatestSubmission => ({
  submission_id: `S${Math.random().toString(16).substring(2, 6).toUpperCase()}`,
  submission_no: 1,
  created_at: new Date().toISOString(),
  created_by: 'U002',
  created_by_name: '张录入',
  line_count: 3,
  overall_score: level === '高' ? 82.0 : level === '中' ? 65.0 : 42.0,
  overall_level: level,
  summary: level === '高' ? '规则命中较多，且部分明细金额异常' : 
           level === '中' ? '单条明细金额偏高' : '整体风险较低',
  decision_summary: null
})

// 模拟案件数据
const mockClaims: ClaimListItem[] = [
  {
    claim_id: 'C001',
    claim_no: 'C001',
    source_claim_no: 'CL20260330001',
    applicant: createApplicant('王小明'),
    created_by: 'U002',
    created_by_name: '张录入',
    process_status: '待审核',
    decision_summary: '未决',
    payment_status: '不适用',
    appeal_count: 0,
    latest_submission: createLatestSubmission('高')
  },
  {
    claim_id: 'C002',
    claim_no: 'C002',
    source_claim_no: 'CL20260330002',
    applicant: createApplicant('李小红'),
    created_by: 'U002',
    created_by_name: '张录入',
    process_status: '已通过',
    decision_summary: '全部通过',
    payment_status: '已支付',
    appeal_count: 0,
    latest_submission: createLatestSubmission('低')
  },
  {
    claim_id: 'C003',
    claim_no: 'C003',
    source_claim_no: 'CL20260330003',
    applicant: createApplicant('赵大伟'),
    created_by: 'U002',
    created_by_name: '张录入',
    process_status: '待补件',
    decision_summary: '全部拒付',
    payment_status: '不适用',
    appeal_count: 1,
    latest_submission: createLatestSubmission('中')
  },
  {
    claim_id: 'C004',
    claim_no: 'C004',
    source_claim_no: 'CL20260330004',
    applicant: createApplicant('陈丽华'),
    created_by: 'U002',
    created_by_name: '张录入',
    process_status: '已终结',
    decision_summary: '全部拒付',
    payment_status: '不适用',
    appeal_count: 2,
    latest_submission: createLatestSubmission('高')
  },
  {
    claim_id: 'C005',
    claim_no: 'C005',
    source_claim_no: 'CL20260330005',
    applicant: createApplicant('刘建国'),
    created_by: 'U002',
    created_by_name: '张录入',
    process_status: '已完成',
    decision_summary: '全部通过',
    payment_status: '已支付',
    appeal_count: 0,
    latest_submission: createLatestSubmission('低')
  },
  {
    claim_id: 'C006',
    claim_no: 'C006',
    source_claim_no: 'CL20260330006',
    applicant: createApplicant('孙伟'),
    created_by: 'U002',
    created_by_name: '张录入',
    process_status: '待审核',
    decision_summary: '未决',
    payment_status: '不适用',
    appeal_count: 0,
    latest_submission: createLatestSubmission('中')
  },
  {
    claim_id: 'C007',
    claim_no: 'C007',
    source_claim_no: 'CL20260330007',
    applicant: createApplicant('周芳'),
    created_by: 'U002',
    created_by_name: '张录入',
    process_status: '待审核',
    decision_summary: '未决',
    payment_status: '不适用',
    appeal_count: 0,
    latest_submission: createLatestSubmission('高')
  }
]

// 创建模拟风险结果
const createRiskResult = (level: string): RiskResult => ({
  overall_score: level === '高' ? 82.0 : level === '中' ? 65.0 : 42.0,
  overall_level: level,
  review_priority: level === '高' ? '立即处理' : '普通',
  summary: level === '高' ? '规则命中较多，且部分明细金额异常' : 
           level === '中' ? '单条明细金额偏高' : '整体风险较低',
  model_results: [
    {
      model_code: 'classifier_v1',
      model_name: '行级分类模型',
      model_version: null,
      result_type: '分类模型',
      target_level: 'line',
      score: level === '高' ? 0.85 : level === '中' ? 0.72 : 0.35,
      risk_level: level,
      confidence: 0.85,
      summary: '基于金额和诊断特征的综合判断',
      result_time: null
    }
  ],
  hit_rules: level !== '低' ? [{
    rule_code: 'R001',
    rule_name: '单条金额异常',
    severity: '高风险',
    target_level: 'line',
    matched_line_ids: ['L001'],
    message: '该明细金额超过同类诊断均值的 2 倍'
  }] : [],
  focus_lines: level !== '低' ? [{
    line_id: 'L001',
    reason: '金额异常',
    score: 78.0,
    related_rule_codes: ['R001']
  }] : []
})

// 创建模拟费用明细
const createClaimLines = (riskLevel: string): ClaimLine[] => [
  {
    line_id: 'L001',
    submission_id: 'S001',
    sub_amt: riskLevel === '高' ? 3200.0 : 1600.0,
    line_status: 'PD',
    line_status_text: null,
    invoice_no: 'INV-001',
    diag_code: 'J18.900',
    diag_desc: '肺炎',
    prov_code: 'P001',
    prov_name: '市第一人民医院',
    prov_level: '三甲',
    ben_type: '住院医疗',
    incur_date_from: '2026-04-01',
    incur_date_to: '2026-04-07',
    owner_pay_amt: 800.0,
    social_pay_amt: 1200.0,
    third_party_pay_amt: 0.0,
    rule_codes: riskLevel !== '低' ? ['R001', 'R005'] : [],
    is_focus_line: riskLevel !== '低',
    focus_reason: riskLevel !== '低' ? '金额超过同类诊断均值 2 倍' : null,
    line_risk_result: riskLevel !== '低' ? {
      line_score: 78.0,
      line_level: riskLevel,
      reason_summary: '金额偏高 + 规则码 R001 命中',
      classifier_score: 0.72,
      classifier_level: riskLevel,
      hit_rules: [{
        rule_code: 'R001',
        rule_name: '单条金额异常',
        severity: '高风险',
        target_level: 'line',
        matched_line_ids: [],
        message: '该明细金额超过同类诊断均值的 2 倍'
      }]
    } : undefined
  },
  {
    line_id: 'L002',
    submission_id: 'S001',
    sub_amt: 1500.0,
    line_status: 'PD',
    line_status_text: null,
    invoice_no: 'INV-002',
    diag_code: 'J18.900',
    diag_desc: '肺炎',
    prov_code: 'P001',
    prov_name: '市第一人民医院',
    prov_level: '三甲',
    ben_type: '住院医疗',
    incur_date_from: '2026-04-01',
    incur_date_to: '2026-04-07',
    owner_pay_amt: 300.0,
    social_pay_amt: 800.0,
    third_party_pay_amt: 0.0,
    rule_codes: [],
    is_focus_line: false,
    focus_reason: null,
    line_risk_result: undefined
  },
  {
    line_id: 'L003',
    submission_id: 'S001',
    sub_amt: 800.0,
    line_status: 'PD',
    line_status_text: null,
    invoice_no: 'INV-003',
    diag_code: 'Z79.000',
    diag_desc: '术后康复治疗',
    prov_code: 'P002',
    prov_name: '康复中心',
    prov_level: '二级',
    ben_type: '康复治疗',
    incur_date_from: '2026-04-08',
    incur_date_to: '2026-04-15',
    owner_pay_amt: 200.0,
    social_pay_amt: 400.0,
    third_party_pay_amt: 0.0,
    rule_codes: [],
    is_focus_line: false,
    focus_reason: null,
    line_risk_result: undefined
  }
]

// 创建模拟提交记录
const createSubmission = (riskLevel: string): Submission => ({
  submission_id: 'S001',
  submission_no: 1,
  created_at: new Date().toISOString(),
  created_by: 'U002',
  created_by_name: '张录入',
  line_count: 3,
  overall_score: riskLevel === '高' ? 82.0 : riskLevel === '中' ? 65.0 : 42.0,
  overall_level: riskLevel,
  summary: riskLevel === '高' ? '规则命中较多，且部分明细金额异常' : 
           riskLevel === '中' ? '单条明细金额偏高' : '整体风险较低',
  decision_summary: null,
  lines: createClaimLines(riskLevel),
  risk_result: createRiskResult(riskLevel)
})

// 创建模拟案件详情
const createClaimDetail = (claim: ClaimListItem): ClaimDetail => ({
  claim_id: claim.claim_id,
  claim_no: claim.claim_no,
  source_claim_no: claim.source_claim_no,
  applicant: claim.applicant,
  created_by: claim.created_by,
  created_by_name: claim.created_by_name,
  process_status: claim.process_status,
  decision_summary: claim.decision_summary,
  payment_status: claim.payment_status,
  appeal_count: claim.appeal_count,
  latest_submission: createSubmission(claim.latest_submission.overall_level),
  submission_history: [createSubmission(claim.latest_submission.overall_level)],
  reviews: claim.process_status !== '待审核' ? [{
    review_id: `R${Math.random().toString(16).substring(2, 6).toUpperCase()}`,
    claim_id: claim.claim_id,
    submission_id: 'S001',
    reviewer_id: 'U003',
    reviewer_name: '李审核',
    review_result: claim.decision_summary,
    review_reason: claim.decision_summary === '全部通过' ? '所有明细均通过' : 
                   claim.decision_summary === '部分通过' ? '部分明细拒付' : '全部拒付',
    review_time: new Date(Date.now() - 86400000).toISOString(),
    evidence: null,
    line_reviews: [{
      line_id: 'L001',
      line_decision: claim.decision_summary === '全部拒付' ? 'RJ' : 'AC',
      reject_reason: claim.decision_summary === '全部拒付' ? '金额偏高且发票不完整' : undefined,
      evidence_note: undefined
    }]
  }] as ReviewRecord[] : undefined
})

// 模拟账户数据
const mockAccounts: Account[] = [
  {
    account_id: 'U001',
    username: 'admin',
    display_name: '系统管理员',
    role: 'manager',
    status: '启用',
    created_at: '2026-01-01T00:00:00'
  },
  {
    account_id: 'U002',
    username: 'entry',
    display_name: '张录入',
    role: 'entry_clerk',
    status: '启用',
    created_at: '2026-01-05T10:00:00'
  },
  {
    account_id: 'U003',
    username: 'review',
    display_name: '李审核',
    role: 'reviewer',
    status: '启用',
    created_at: '2026-01-05T11:00:00'
  },
  {
    account_id: 'U004',
    username: 'entry2',
    display_name: '王录入',
    role: 'entry_clerk',
    status: '禁用',
    created_at: '2026-01-10T09:00:00'
  }
]

// 模拟看板数据
const mockDashboardSummary: DashboardSummary = {
  total_claims: 128,
  pending_review_claims: 23,
  pending_resubmission_claims: 5,
  high_risk_claims: 18,
  first_reject_rate: 0.28,
  approval_rate: 0.72,
  terminated_rate: 0.05,
  payment_success_rate: 0.98,
  paid_claims: 85,
  payment_failed_claims: 2
}

const mockProcessStatusDistribution: DistributionItem[] = [
  { code: '待审核', label: '待审核', count: 23, ratio: 0.18 },
  { code: '待补件', label: '待补件', count: 5, ratio: 0.04 },
  { code: '已通过', label: '已通过', count: 5, ratio: 0.04 },
  { code: '已完成', label: '已完成', count: 85, ratio: 0.66 },
  { code: '已终结', label: '已终结', count: 10, ratio: 0.08 }
]

const mockRiskLevelDistribution: DistributionItem[] = [
  { code: '低', label: '低', count: 72, ratio: 0.56 },
  { code: '中', label: '中', count: 38, ratio: 0.30 },
  { code: '高', label: '高', count: 18, ratio: 0.14 }
]

// Mock API 服务
export const mockApi = {
  async login(username: string, _password: string): Promise<ApiResponse<User>> {
    await delay(500)
    const user = mockUsers.find(u => u.username === username)
    if (user) {
      return {
        code: 0,
        message: 'success',
        request_id: generateRequestId(),
        data: user
      }
    }
    throw new Error('用户名或密码错误')
  },

  async logout(): Promise<ApiResponse<void>> {
    await delay(200)
    return { 
      code: 0, 
      message: 'success', 
      request_id: generateRequestId(),
      data: undefined 
    }
  },

  async getClaims(params?: Record<string, string | number | undefined>): Promise<ApiResponse<PageResponse<ClaimListItem>>> {
    await delay(300)
    let filtered = [...mockClaims]
    
    if (params?.claim_id) {
      filtered = filtered.filter(c => c.claim_id.includes(String(params.claim_id)))
    }
    if (params?.process_status) {
      filtered = filtered.filter(c => c.process_status === params.process_status)
    }
    if (params?.overall_level) {
      filtered = filtered.filter(c => c.latest_submission.overall_level === params.overall_level)
    }
    if (params?.payment_status) {
      filtered = filtered.filter(c => c.payment_status === params.payment_status)
    }
    if (params?.query) {
      const query = String(params.query).toLowerCase()
      filtered = filtered.filter(c => 
        c.claim_id.toLowerCase().includes(query) || 
        (c.source_claim_no && c.source_claim_no.toLowerCase().includes(query))
      )
    }
    
    const page = Number(params?.page) || 1
    const pageSize = Number(params?.page_size) || 20
    const start = (page - 1) * pageSize
    const end = start + pageSize
    const items = filtered.slice(start, end)
    
    return {
      code: 0,
      message: 'success',
      request_id: generateRequestId(),
      data: {
        items,
        page: {
          page,
          page_size: pageSize,
          total: filtered.length,
          total_pages: Math.ceil(filtered.length / pageSize)
        }
      }
    }
  },

  async getClaimDetail(claimId: string): Promise<ApiResponse<ClaimDetail>> {
    await delay(400)
    const claim = mockClaims.find(c => c.claim_id === claimId)
    if (claim) {
      return {
        code: 0,
        message: 'success',
        request_id: generateRequestId(),
        data: createClaimDetail(claim)
      }
    }
    throw new Error('案件不存在')
  },

  async createClaim(data: CreateClaimRequest): Promise<ApiResponse<{ 
    claim_id: string; 
    claim_no: string; 
    source_claim_no?: string;
    applicant: Applicant;
    created_by: string;
    created_by_name: string;
    process_status: string;
    decision_summary: string;
    payment_status: string;
    appeal_count: number;
    latest_submission: LatestSubmission;
  }>> {
    await delay(600)
    const newClaimId = `C${String(mockClaims.length + 1).padStart(3, '0')}`
    const newApplicant = createApplicant(data.applicant_name)
    const newSubmission: LatestSubmission = {
      submission_id: `S${Math.random().toString(16).substring(2, 6).toUpperCase()}`,
      submission_no: 1,
      created_at: new Date().toISOString(),
      created_by: 'U002',
      created_by_name: '张录入',
      line_count: data.lines.length,
      overall_score: 65.0,
      overall_level: '中',
      summary: '单条明细金额偏高',
      decision_summary: null
    }
    
    const newClaim: ClaimListItem = {
      claim_id: newClaimId,
      claim_no: newClaimId,
      source_claim_no: data.source_claim_no,
      applicant: newApplicant,
      created_by: 'U002',
      created_by_name: '张录入',
      process_status: '待审核',
      decision_summary: '未决',
      payment_status: '不适用',
      appeal_count: 0,
      latest_submission: newSubmission
    }
    
    mockClaims.unshift(newClaim)
    
    return {
      code: 0,
      message: '案件已创建',
      request_id: generateRequestId(),
      data: {
        claim_id: newClaimId,
        claim_no: newClaimId,
        source_claim_no: data.source_claim_no,
        applicant: newApplicant,
        created_by: 'U002',
        created_by_name: '张录入',
        process_status: '待审核',
        decision_summary: '未决',
        payment_status: '不适用',
        appeal_count: 0,
        latest_submission: newSubmission
      }
    }
  },

  async resubmitClaim(claimId: string, _data: ResubmitClaimRequest): Promise<ApiResponse<ResubmitClaimResponse>> {
    await delay(600)
    const claim = mockClaims.find(c => c.claim_id === claimId)
    if (claim) {
      claim.process_status = '待审核'
      claim.decision_summary = '未决'
      claim.appeal_count += 1
    }
    
    return {
      code: 0,
      message: '补件已提交',
      request_id: generateRequestId(),
      data: {
        submission_id: `S${Math.random().toString(16).substring(2, 6).toUpperCase()}`,
        claim_id: claimId,
        submission_no: 2,
        created_at: new Date().toISOString(),
        created_by: 'U002',
        created_by_name: '张录入',
        line_count: 3,
        overall_score: 42.0,
        overall_level: '低',
        decision_summary: null,
        summary: '整体风险较低'
      }
    }
  },

  async getPendingReviews(_params?: Record<string, string | number | undefined>): Promise<ApiResponse<PageResponse<ClaimListItem>>> {
    await delay(300)
    const pendingClaims = mockClaims.filter(c => c.process_status === '待审核')
    return {
      code: 0,
      message: 'success',
      request_id: generateRequestId(),
      data: {
        items: pendingClaims,
        page: {
          page: 1,
          page_size: 20,
          total: pendingClaims.length,
          total_pages: 1
        }
      }
    }
  },

  async submitReview(data: SubmitReviewRequest): Promise<ApiResponse<SubmitReviewResponse>> {
    await delay(500)
    const claim = mockClaims.find(c => c.claim_id === data.claim_id)
    
    const allAC = data.line_reviews.every(l => l.line_decision === 'AC')
    const allRJ = data.line_reviews.every(l => l.line_decision === 'RJ')
    
    let reviewResult: string
    let processStatus: string
    let decisionSummary: string
    
    if (allAC) {
      reviewResult = '全部通过'
      processStatus = '已通过'
      decisionSummary = '全部通过'
    } else if (allRJ) {
      reviewResult = '全部拒付'
      if ((claim?.appeal_count || 0) >= 2) {
        processStatus = '已终结'
      } else {
        processStatus = '待补件'
      }
      decisionSummary = '全部拒付'
    } else {
      reviewResult = '部分通过'
      processStatus = '已通过'
      decisionSummary = '部分通过'
    }
    
    if (claim) {
      claim.process_status = processStatus
      claim.decision_summary = decisionSummary
      if (allRJ) {
        claim.appeal_count += 1
      }
    }
    
    return {
      code: 0,
      message: '审核已提交',
      request_id: generateRequestId(),
      data: {
        review_id: `R${Math.random().toString(16).substring(2, 6).toUpperCase()}`,
        claim_id: data.claim_id,
        submission_id: data.submission_id || 'S001',
        reviewer_id: 'U003',
        reviewer_name: '李审核',
        review_result: reviewResult,
        review_reason: data.review_note || reviewResult,
        review_time: new Date().toISOString(),
        evidence: null,
        line_reviews: data.line_reviews
      }
    }
  },

  async getAccounts(params?: Record<string, string | number | undefined>): Promise<ApiResponse<PageResponse<Account>>> {
    await delay(300)
    let filtered = [...mockAccounts]
    
    if (params?.username) {
      filtered = filtered.filter(a => a.username.includes(String(params.username)))
    }
    if (params?.role) {
      filtered = filtered.filter(a => a.role === params.role)
    }
    if (params?.status) {
      filtered = filtered.filter(a => a.status === params.status)
    }
    if (params?.query) {
      const query = String(params.query).toLowerCase()
      filtered = filtered.filter(a => 
        a.username.toLowerCase().includes(query) || 
        a.display_name.toLowerCase().includes(query)
      )
    }
    
    const page = Number(params?.page) || 1
    const pageSize = Number(params?.page_size) || 20
    const start = (page - 1) * pageSize
    const end = start + pageSize
    const items = filtered.slice(start, end)
    
    return {
      code: 0,
      message: 'success',
      request_id: generateRequestId(),
      data: {
        items,
        page: {
          page,
          page_size: pageSize,
          total: filtered.length,
          total_pages: Math.ceil(filtered.length / pageSize)
        }
      }
    }
  },

  async createAccount(data: CreateAccountRequest): Promise<ApiResponse<Account>> {
    await delay(500)
    if (data.role === 'manager' && mockAccounts.some(a => a.role === 'manager')) {
      throw new Error('系统中已存在管理员账户，不允许创建第二个')
    }
    if (mockAccounts.some(a => a.username === data.username)) {
      throw new Error('用户名已存在')
    }
    const newAccount: Account = {
      account_id: `U${String(mockAccounts.length + 1).padStart(3, '0')}`,
      username: data.username,
      display_name: data.display_name,
      role: data.role,
      status: '启用',
      created_at: new Date().toISOString()
    }
    mockAccounts.push(newAccount)
    return {
      code: 0,
      message: '账户已创建',
      request_id: generateRequestId(),
      data: newAccount
    }
  },

  async deleteAccount(accountId: string): Promise<ApiResponse<void>> {
    await delay(300)
    const account = mockAccounts.find(a => a.account_id === accountId)
    if (account) {
      if (account.username === 'admin') {
        throw new Error('不可删除当前登录的管理员账户')
      }
      const index = mockAccounts.indexOf(account)
      mockAccounts.splice(index, 1)
      return { 
        code: 0, 
        message: '账户已删除', 
        request_id: generateRequestId(),
        data: undefined 
      }
    }
    throw new Error('账户不存在')
  },

  async updateAccountStatus(accountId: string, status: string): Promise<ApiResponse<void>> {
    await delay(300)
    const account = mockAccounts.find(a => a.account_id === accountId)
    if (account) {
      if (account.username === 'admin') {
        throw new Error('管理员账户不可禁用')
      }
      account.status = status
      return { 
        code: 0, 
        message: 'success', 
        request_id: generateRequestId(),
        data: undefined 
      }
    }
    throw new Error('账户不存在')
  },

  async getDashboardSummary(): Promise<ApiResponse<DashboardSummary>> {
    await delay(300)
    return {
      code: 0,
      message: 'success',
      request_id: generateRequestId(),
      data: mockDashboardSummary
    }
  },

  async getProcessStatusDistribution(): Promise<ApiResponse<{ items: DistributionItem[] }>> {
    await delay(300)
    return {
      code: 0,
      message: 'success',
      request_id: generateRequestId(),
      data: { items: mockProcessStatusDistribution }
    }
  },

  async getRiskLevelDistribution(): Promise<ApiResponse<{ items: DistributionItem[] }>> {
    await delay(300)
    return {
      code: 0,
      message: 'success',
      request_id: generateRequestId(),
      data: { items: mockRiskLevelDistribution }
    }
  },

  async getRoles(): Promise<ApiResponse<{ value: string; label: string }[]>> {
    await delay(200)
    return {
      code: 0,
      message: 'success',
      request_id: generateRequestId(),
      data: [
        { value: 'manager', label: '管理人员' },
        { value: 'entry_clerk', label: '案件录入' },
        { value: 'reviewer', label: '审批人员' }
      ]
    }
  }
}
