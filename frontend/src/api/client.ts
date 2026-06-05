import type { User, Role } from '../types'
import { mockApi } from './mock'

export type { Role }

// 使用模拟API的开关（后端未完成时设为true）
const USE_MOCK_API = false

const BASE_URL = '/api'

export interface ApiResponse<T> {
  code: number
  message: string
  request_id: string
  data: T
}

export interface PageResponse<T> {
  items: T[]
  page: {
    page: number
    page_size: number
    total: number
    total_pages: number
  }
}

export async function fetchApi<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  const user = JSON.parse(localStorage.getItem('user') || 'null')
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...options.headers as Record<string, string>
  }
  if (user?.token) {
    headers['Authorization'] = `Bearer ${user.token}`
  }

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    credentials: 'include',
    headers,
    ...options
  })

  if (response.status === 401) {
    localStorage.removeItem('user')
    throw new Error('Unauthorized')
  }

  const data = await response.json()
  
  if (data.code !== 0) {
    throw new Error(data.message || 'Request failed')
  }

  return data
}

export async function login(username: string, password: string): Promise<ApiResponse<User>> {
  if (USE_MOCK_API) {
    return mockApi.login(username, password)
  }
  return fetchApi<User>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password })
  })
}

export async function logout(): Promise<ApiResponse<void>> {
  if (USE_MOCK_API) {
    return mockApi.logout()
  }
  return fetchApi<void>('/auth/logout', {
    method: 'POST'
  })
}

export async function changePassword(oldPassword: string, newPassword: string): Promise<ApiResponse<void>> {
  if (USE_MOCK_API) {
    throw new Error('模拟API不支持修改密码')
  }
  return fetchApi<void>('/auth/password', {
    method: 'PUT',
    body: JSON.stringify({ old_password: oldPassword, new_password: newPassword })
  })
}

export interface Applicant {
  applicant_id: string
  applicant_name: string
  contact_phone?: string
  member_type?: string
}

export interface LatestSubmission {
  submission_id: string
  submission_no: number
  created_at: string
  created_by: string
  created_by_name: string
  line_count: number
  total_amount: number | null
  overall_score: number
  overall_level: string
  summary: string
  review_priority: string | null
  decision_summary: string | null
}

export interface ClaimListItem {
  claim_id: string
  claim_no: string
  source_claim_no?: string
  applicant: Applicant
  created_by: string
  created_by_name: string
  process_status: string
  decision_summary: string
  payment_status: string
  appeal_count: number
  latest_submission: LatestSubmission
}

export async function getClaims(params?: {
  page?: number
  page_size?: number
  process_status?: string
  overall_level?: string
  payment_status?: string
  query?: string
}): Promise<ApiResponse<PageResponse<ClaimListItem>>> {
  if (USE_MOCK_API) {
    return mockApi.getClaims(params)
  }
  const queryParams: Record<string, string> = {}
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined) {
        queryParams[key] = String(value)
      }
    })
  }
  const query = new URLSearchParams(queryParams).toString()
  return fetchApi<PageResponse<ClaimListItem>>(`/claims?${query}`)
}

export interface ClaimLine {
  line_id: string
  submission_id: string
  sub_amt: number
  line_status: string
  line_status_text: string | null
  invoice_no?: string
  diag_code?: string
  diag_desc?: string
  prov_code?: string
  prov_name?: string
  prov_level?: string
  prov_dept?: string
  ben_type?: string
  ben_head?: string
  ben_head_type?: string
  kind_code?: string
  scma_oid_prod_type?: string
  scma_oid_country_treatment?: string
  incur_date_from?: string
  incur_date_to?: string
  owner_pay_amt?: number
  social_pay_amt?: number
  third_party_pay_amt?: number
  rule_codes: string[]
  is_focus_line: boolean
  focus_reason: string | null
  line_risk_result?: {
    line_score: number
    line_level: string
    reason_summary: string
    classifier_score: number
    classifier_level: string
    hit_rules: {
      rule_code: string
      rule_name: string
      severity: string
      target_level: string
      matched_line_ids: string[]
      message: string
    }[]
  }
}

export interface RiskResult {
  overall_score: number
  overall_level: string
  review_priority: string
  summary: string
  model_results: {
    model_code: string
    model_name: string
    model_version: string | null
    result_type: string
    target_level: string
    score: number
    risk_level: string
    confidence: number
    summary: string
    result_time: string | null
  }[]
  hit_rules: {
    rule_code: string
    rule_name: string
    severity: string
    target_level: string
    matched_line_ids: string[]
    message: string
  }[]
  focus_lines: {
    line_id: string
    reason: string
    score: number
    related_rule_codes: string[]
  }[]
}

export interface Submission {
  submission_id: string
  submission_no: number
  created_at: string
  created_by: string
  created_by_name: string
  line_count: number
  overall_score: number
  overall_level: string
  summary: string
  decision_summary: string | null
  process_status_at_submission?: string
  review_result?: string | null
  review_reason?: string | null
  lines?: ClaimLine[]
  risk_result?: RiskResult
}

export interface ReviewRecord {
  review_id: string
  claim_id: string
  submission_id: string
  reviewer_id: string
  reviewer_name: string
  review_result: string
  review_reason: string
  review_time: string
  evidence: string | null
  line_reviews: {
    line_id: string
    line_decision: 'AC' | 'RJ'
    reject_reason?: string
    evidence_note?: string
  }[]
}

export interface ClaimDetail {
  claim_id: string
  claim_no: string
  source_claim_no?: string
  applicant: Applicant
  created_by: string
  created_by_name: string
  process_status: string
  decision_summary: string
  payment_status: string
  appeal_count: number
  latest_submission: Submission
  submission_history: Submission[]
  reviews?: ReviewRecord[]
}

export async function getClaimDetail(claimId: string): Promise<ApiResponse<ClaimDetail>> {
  if (USE_MOCK_API) {
    return mockApi.getClaimDetail(claimId)
  }
  
  const [detailRes, linesRes, reviewsRes] = await Promise.all([
    fetchApi<ClaimDetail>(`/claims/${claimId}`),
    fetchApi<{ submission_id: string; items: ClaimLine[] }>(`/claims/${claimId}/lines`),
    fetchApi<{ items: ReviewRecord[] }>(`/claims/${claimId}/reviews`)
  ])
  
  if (detailRes.data.latest_submission && linesRes.data.items) {
    detailRes.data.latest_submission.lines = linesRes.data.items
  }

  if (reviewsRes.data.items) {
    detailRes.data.reviews = reviewsRes.data.items
  }
  
  return detailRes
}

export interface CreateClaimRequest {
  applicant_name: string
  contact_phone?: string
  member_type?: string
  source_claim_no?: string
  incident_desc?: string
  lines: {
    sub_amt: number
    invoice_no?: string
    diag_code?: string
    diag_desc?: string
    prov_code?: string
    prov_name?: string
    prov_level?: string
    prov_dept?: string
    ben_type?: string
    ben_head?: string
    ben_head_type?: string
    kind_code?: string
    scma_oid_prod_type?: string
    scma_oid_country_treatment?: string
    incur_date_from?: string
    incur_date_to?: string
    owner_pay_amt?: number
    social_pay_amt?: number
    third_party_pay_amt?: number
    rule_codes?: string[]
    invoice_id?: string
  }[]
}

export interface CreateClaimResponse {
  claim_id: string
  claim_no: string
  source_claim_no?: string
  applicant: Applicant
  created_by: string
  created_by_name: string
  process_status: string
  decision_summary: string
  payment_status: string
  appeal_count: number
  latest_submission: LatestSubmission
}

export async function createClaim(data: CreateClaimRequest): Promise<ApiResponse<CreateClaimResponse>> {
  if (USE_MOCK_API) {
    return mockApi.createClaim(data)
  }
  return fetchApi<CreateClaimResponse>('/claims', {
    method: 'POST',
    body: JSON.stringify(data)
  })
}

export interface BatchImportResult {
  success: number
  failed: number
  errors: string[]
}

export async function batchImportClaims(file: File): Promise<ApiResponse<BatchImportResult>> {
  const user = JSON.parse(localStorage.getItem('user') || 'null')
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${BASE_URL}/claims/batch-import`, {
    method: 'POST',
    credentials: 'include',
    headers: user?.token ? { Authorization: `Bearer ${user.token}` } : {},
    body: formData,
  })

  if (response.status === 401) {
    localStorage.removeItem('user')
    throw new Error('Unauthorized')
  }

  const data = await response.json()
  if (data.code !== 0) {
    throw new Error(data.message || 'Request failed')
  }
  return data
}

export interface ResubmitClaimRequest {
  resubmission_reason?: string
  lines: {
    sub_amt: number
    invoice_no?: string
    diag_code?: string
    diag_desc?: string
    prov_code?: string
    prov_name?: string
    prov_level?: string
    prov_dept?: string
    ben_type?: string
    ben_head?: string
    ben_head_type?: string
    kind_code?: string
    scma_oid_prod_type?: string
    scma_oid_country_treatment?: string
    incur_date_from?: string
    incur_date_to?: string
    owner_pay_amt?: number
    social_pay_amt?: number
    third_party_pay_amt?: number
    rule_codes?: string[]
  }[]
}

export interface ResubmitClaimResponse {
  submission_id: string
  claim_id: string
  submission_no: number
  created_at: string
  created_by: string
  created_by_name: string
  line_count: number
  overall_score: number
  overall_level: string
  decision_summary: string | null
  summary: string
}

export async function resubmitClaim(claimId: string, data: ResubmitClaimRequest): Promise<ApiResponse<ResubmitClaimResponse>> {
  if (USE_MOCK_API) {
    return mockApi.resubmitClaim(claimId, data)
  }
  return fetchApi<ResubmitClaimResponse>(`/claims/${claimId}/resubmissions`, {
    method: 'POST',
    body: JSON.stringify(data)
  })
}

export async function getPendingReviews(params?: {
  page?: number
  page_size?: number
  overall_level?: string
  query?: string
}): Promise<ApiResponse<PageResponse<ClaimListItem>>> {
  if (USE_MOCK_API) {
    return mockApi.getPendingReviews(params)
  }
  const queryParams: Record<string, string> = {}
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined) {
        queryParams[key] = String(value)
      }
    })
  }
  const query = new URLSearchParams(queryParams).toString()
  return fetchApi<PageResponse<ClaimListItem>>(`/reviews/pending?${query}`)
}

export interface SubmitReviewRequest {
  claim_id: string
  submission_id: string
  review_note?: string
  line_reviews: {
    line_id: string
    line_decision: 'AC' | 'RJ'
    reject_reason?: string
    evidence_note?: string
  }[]
}

export interface SubmitReviewResponse {
  review_id: string
  claim_id: string
  submission_id: string
  reviewer_id: string
  reviewer_name: string
  review_result: string
  review_reason: string
  review_time: string
  evidence: string | null
  line_reviews: {
    line_id: string
    line_decision: 'AC' | 'RJ'
    reject_reason?: string
    evidence_note?: string
  }[]
}

export async function submitReview(data: SubmitReviewRequest): Promise<ApiResponse<SubmitReviewResponse>> {
  if (USE_MOCK_API) {
    return mockApi.submitReview(data)
  }
  return fetchApi<SubmitReviewResponse>('/reviews', {
    method: 'POST',
    body: JSON.stringify(data)
  })
}

export async function getClaimReviews(claimId: string): Promise<ApiResponse<{ items: ReviewRecord[] }>> {
  return fetchApi<{ items: ReviewRecord[] }>(`/claims/${claimId}/reviews`)
}

export interface PaymentResult {
  claim_id: string
  payment_status: string
  payment_amount: number
  payment_reference: string
  processed_at?: string
  failure_reason: string | null
}

export async function getClaimPayment(claimId: string): Promise<ApiResponse<PaymentResult>> {
  return fetchApi<PaymentResult>(`/claims/${claimId}/payment`)
}

export interface Notification {
  notification_id: string
  claim_id: string
  channel: string
  status: string
  content_summary: string
  created_at: string
  sent_at: string | null
}

export async function getClaimNotifications(claimId: string): Promise<ApiResponse<{ items: Notification[] }>> {
  return fetchApi<{ items: Notification[] }>(`/claims/${claimId}/notifications`)
}

export interface Account {
  account_id: string
  username: string
  display_name: string
  role: string
  status: string
  created_at: string
}

export async function getAccounts(params?: {
  page?: number
  page_size?: number
  role?: string
  status?: string
  query?: string
}): Promise<ApiResponse<PageResponse<Account>>> {
  if (USE_MOCK_API) {
    return mockApi.getAccounts(params)
  }
  const queryParams: Record<string, string> = {}
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined) {
        queryParams[key] = String(value)
      }
    })
  }
  const query = new URLSearchParams(queryParams).toString()
  return fetchApi<PageResponse<Account>>(`/admin/accounts?${query}`)
}

export interface CreateAccountRequest {
  username: string
  display_name: string
  role: string
  password: string
}

export async function createAccount(data: CreateAccountRequest): Promise<ApiResponse<Account>> {
  if (USE_MOCK_API) {
    return mockApi.createAccount(data)
  }
  return fetchApi<Account>('/admin/accounts', {
    method: 'POST',
    body: JSON.stringify(data)
  })
}

export async function deleteAccount(accountId: string): Promise<ApiResponse<void>> {
  if (USE_MOCK_API) {
    return mockApi.deleteAccount(accountId)
  }
  return fetchApi<void>(`/admin/accounts/${accountId}`, {
    method: 'DELETE'
  })
}

export async function updateAccountStatus(accountId: string, status: string): Promise<ApiResponse<void>> {
  if (USE_MOCK_API) {
    return mockApi.updateAccountStatus(accountId, status)
  }
  return fetchApi<void>(`/admin/accounts/${accountId}/status`, {
    method: 'PUT',
    body: JSON.stringify({ status })
  })
}

export interface ResetPasswordRequest {
  new_password: string
}

export async function resetAccountPassword(accountId: string, newPassword: string): Promise<ApiResponse<void>> {
  return fetchApi<void>(`/admin/accounts/${accountId}/password`, {
    method: 'PUT',
    body: JSON.stringify({ new_password: newPassword })
  })
}

export interface DashboardSummary {
  total_claims: number
  pending_review_claims: number
  terminated_claims: number
  high_risk_claims: number
  first_reject_rate: number
  approval_rate: number
  terminated_rate: number
  payment_success_rate: number
  paid_claims: number
  payment_failed_claims: number
}

export async function getDashboardSummary(period?: string): Promise<ApiResponse<DashboardSummary>> {
  if (USE_MOCK_API) {
    return mockApi.getDashboardSummary()
  }
  const params = period && period !== 'all' ? `?period=${period}` : ''
  return fetchApi<DashboardSummary>(`/dashboard/summary${params}`)
}

export interface DistributionItem {
  code: string
  label: string
  count: number
  ratio: number
}

export async function getProcessStatusDistribution(period?: string): Promise<ApiResponse<{ items: DistributionItem[] }>> {
  if (USE_MOCK_API) {
    return mockApi.getProcessStatusDistribution()
  }
  const params = period && period !== 'all' ? `?period=${period}` : ''
  return fetchApi<{ items: DistributionItem[] }>(`/dashboard/process-status-distribution${params}`)
}

export async function getLineStatusDistribution(period?: string): Promise<ApiResponse<{ items: DistributionItem[] }>> {
  const params = period && period !== 'all' ? `?period=${period}` : ''
  return fetchApi<{ items: DistributionItem[] }>(`/dashboard/line-status-distribution${params}`)
}

export async function getRiskLevelDistribution(period?: string): Promise<ApiResponse<{ items: DistributionItem[] }>> {
  if (USE_MOCK_API) {
    return mockApi.getRiskLevelDistribution()
  }
  const params = period && period !== 'all' ? `?period=${period}` : ''
  return fetchApi<{ items: DistributionItem[] }>(`/dashboard/risk-level-distribution${params}`)
}

export async function getPaymentStatusDistribution(period?: string): Promise<ApiResponse<{ items: DistributionItem[] }>> {
  const params = period && period !== 'all' ? `?period=${period}` : ''
  return fetchApi<{ items: DistributionItem[] }>(`/dashboard/payment-status-distribution${params}`)
}

export interface ClaimRateTrendItem {
  date: string
  total: number
  completed: number
  paid_amount: number
  claim_rate: number
}

export async function getClaimRateTrend(days?: number): Promise<ApiResponse<{ items: ClaimRateTrendItem[] }>> {
  const params = days ? `?days=${days}` : ''
  return fetchApi<{ items: ClaimRateTrendItem[] }>(`/dashboard/claim-rate-trend${params}`)
}

export interface RuleHitItem {
  rule_code: string
  rule_name: string
  hit_count: number
  severity: string
}

export async function getRuleHitTop5(): Promise<ApiResponse<{ items: RuleHitItem[] }>> {
  return fetchApi<{ items: RuleHitItem[] }>('/dashboard/rule-hit-top5')
}

export interface RiskAlertItem {
  claim_id: string
  claim_no: string
  alert_time: string
  severity: string
  rule_name: string
  rule_code: string
  overall_level: string
}

export async function getRiskAlerts(limit?: number): Promise<ApiResponse<{ items: RiskAlertItem[] }>> {
  const params = limit ? `?limit=${limit}` : ''
  return fetchApi<{ items: RiskAlertItem[] }>(`/dashboard/risk-alerts${params}`)
}

export async function getRoles(): Promise<ApiResponse<{ value: string; label: string }[]>> {
  if (USE_MOCK_API) {
    return mockApi.getRoles()
  }
  return fetchApi<{ value: string; label: string }[]>(`/meta/roles`)
}
