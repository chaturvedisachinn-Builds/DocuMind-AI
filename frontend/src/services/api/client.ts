
import { API_BASE_URL, USE_MOCK } from './config'

export interface Health {
  status: 'ok' | 'unavailable'
  mode: 'mock' | 'http'
  baseUrl: string
  embeddingsEnabled?: boolean
  chromaEnabled?: boolean
  semanticReady?: boolean
  semanticError?: string | null
  geminiConfigured?: boolean
}

export interface DocumentRecord {
  id: string
  filename: string
  size_bytes: number
  page_count: number | null
  status: string
  created_at: string
  error: string | null
}

export interface DocumentDetail extends DocumentRecord {
  text_pages: number
  ocr_pages: number
  table_count: number
  image_count: number
  chunk_count: number
}

export interface QueryRequest {
  documentId?: string
  documentIds?: string[]
  question: string
  topK?: number
}

export interface TextBlock {
  text: string
  x0: number
  y0: number
  x1: number
  y1: number
}

export interface PageData {
  document_id: string
  page_number: number
  text: string
  text_blocks: TextBlock[]
}

export interface Evidence {
  id: string
  documentId: string
  document: string
  page: number
  excerpt: string
  relevance: number
  status: 'demonstration' | 'verified'
  startWordIndex?: number | null
  endWordIndex?: number | null
  highlightRectangles?: TextBlock[]
}

export interface QueryResponse {
  answer: string
  evidence: Evidence[]
  simulated: boolean
  answerMode: 'gemini' | 'extractive' | 'abstained'
  abstained: boolean
  latencyMs: number
  note?: string | null
}

// --------------------------------------------------
// Retrieval evaluation
// --------------------------------------------------

export interface EvaluationAggregate {
  total_questions: number
  recall_at_k: number
  precision_at_k: number
  mrr: number
  citation_precision: number
  citation_recall: number
  abstention_accuracy: number
  answerable_questions: number
  unanswerable_questions: number
  average_latency_ms: number
}

export interface EvaluationRun {
  run_at: string
  evaluation_type: string
  top_k: number
  gemini_used: boolean
  total_questions: number
  aggregate: EvaluationAggregate
  notes?: string[]
}

export interface RetrievalEvaluationReport {
  run_at?: string
  evaluation_type?: string
  top_k?: number
  gemini_used?: boolean
  total_questions?: number
  aggregate: EvaluationAggregate
  notes?: string[]
}

// --------------------------------------------------
// Generation evaluation
// --------------------------------------------------

export interface GenerationAggregate {
  total_questions?: number
  answerable_questions?: number
  unanswerable_questions?: number
  generation_attempts?: number
  reference_token_f1?: number
  gemini_answers?: number
  extractive_fallbacks?: number
  model_abstentions?: number
  abstention_accuracy?: number
  average_retrieval_latency_ms?: number
  average_generation_latency_ms?: number
  token_f1?: number
  citation_precision?: number
  citation_recall?: number
  [key: string]: unknown
}

export interface GenerationEvaluationReport {
  run_at?: string
  evaluation_type?: string
  aggregate?: GenerationAggregate
  results?: Record<string, unknown>[]
  notes?: string[]
  [key: string]: unknown
}

// --------------------------------------------------
// Quality evaluation
// --------------------------------------------------

export interface QualityAggregate {
  total_questions?: number
  evaluated_answers?: number
  evaluation_errors?: number
  missing_answers?: number
  missing_evidence?: number
  correct_abstentions?: number
  failed_abstentions?: number
  citation_scores_not_verifiable?: number
  groundedness?: number
  completeness?: number
  citation_support?: number | null
  unsupported_claim_ratio?: number
  [key: string]: unknown
}

export interface QualityEvaluationReport {
  run_at?: string
  evaluation_type?: string
  aggregate?: QualityAggregate
  results?: Record<string, unknown>[]
  notes?: string[]
  [key: string]: unknown
}

// --------------------------------------------------
// Combined analytics response
// --------------------------------------------------

export type EvaluationReportStatus =
  | 'available'
  | 'not_found'
  | 'invalid_structure'
  | 'read_error'

export interface EvaluationReports {
  retrieval: RetrievalEvaluationReport | null
  generation: GenerationEvaluationReport | null
  quality: QualityEvaluationReport | null
}

export interface EvaluationReportStatuses {
  retrieval: EvaluationReportStatus
  generation: EvaluationReportStatus
  quality: EvaluationReportStatus
}

export interface EvaluationResponse {
  // Backward-compatible retrieval fields.
  runs: EvaluationRun[]
  measured: boolean
  note?: string

  // New combined evaluation reports.
  reports?: EvaluationReports
  report_status?: EvaluationReportStatuses
}
export interface QueryActivityDay {
  date: string;
  queries: number;
  average_latency_ms: number;
}

export interface QueryActivityResponse {
  days: number;
  total_queries: number;
  activity: QueryActivityDay[];
  measured: boolean;
}

const BASE_URL = API_BASE_URL.replace(/\/+$/, '')

async function request<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${BASE_URL}${endpoint}`, options)

  if (!response.ok) {
    let message = `Request failed (${response.status})`

    try {
      const body = await response.json()
      const detail = body.detail

      message =
        typeof detail === 'string'
          ? detail
          : detail?.message || message
    } catch {
      // Keep the default HTTP error message.
    }

    throw new Error(message)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return response.json() as Promise<T>
}

export const documindApi = {
  async health(): Promise<Health> {
    if (USE_MOCK) {
      return {
        status: 'ok',
        mode: 'mock',
        baseUrl: BASE_URL,
      }
    }

    const data = await request<{
      status: string
      embeddings_enabled: boolean
      chroma_enabled: boolean
      semantic_ready: boolean
      semantic_error: string | null
      gemini_configured: boolean
    }>('/health')

    return {
      status: data.status === 'ok' ? 'ok' : 'unavailable',
      mode: 'http',
      baseUrl: BASE_URL,
      embeddingsEnabled: data.embeddings_enabled,
      chromaEnabled: data.chroma_enabled,
      semanticReady: data.semantic_ready,
      semanticError: data.semantic_error,
      geminiConfigured: data.gemini_configured,
    }
  },

  async listDocuments(): Promise<DocumentRecord[]> {
    return request<DocumentRecord[]>('/api/v1/documents')
  },

  async uploadDocument(file: File): Promise<DocumentDetail> {
    const formData = new FormData()
    formData.append('file', file)

    return request<DocumentDetail>('/api/v1/documents/upload', {
      method: 'POST',
      body: formData,
    })
  },

  async deleteDocument(documentId: string): Promise<void> {
    return request<void>(
      `/api/v1/documents/${encodeURIComponent(documentId)}`,
      { method: 'DELETE' },
    )
  },

  async getDocument(documentId: string): Promise<DocumentDetail> {
    return request<DocumentDetail>(
      `/api/v1/documents/${encodeURIComponent(documentId)}`,
    )
  },

  async getPage(
    documentId: string,
    pageNumber: number,
  ): Promise<PageData> {
    return request<PageData>(
      `/api/v1/documents/${encodeURIComponent(documentId)}/pages/${pageNumber}`,
    )
  },

  getPdfUrl(documentId: string): string {
    return `${BASE_URL}/api/v1/documents/${encodeURIComponent(documentId)}/file`
  },

  async query({
    documentId,
    documentIds,
    question,
    topK = 5,
  }: QueryRequest): Promise<QueryResponse> {
    const selectedIds =
      documentIds ?? (documentId ? [documentId] : undefined)

    const data = await request<{
      answer: string
      answer_mode: 'gemini' | 'extractive' | 'abstained'
      abstained: boolean
      evidence: {
        chunk_id: string
        document_id: string
        filename: string
        page_number: number
        snippet: string
        score: number
        retrieval: 'bm25' | 'hybrid'
        evidence_id?: string | null
        start_word_index?: number | null
        end_word_index?: number | null
        highlight_rectangles?: TextBlock[]
      }[]
      query_latency_ms: number
      note?: string | null
    }>('/api/v1/chat/query', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        question,
        document_ids: selectedIds,
        top_k: topK,
      }),
    })

    return {
      simulated: false,
      answer: data.answer,
      answerMode: data.answer_mode,
      abstained: data.abstained,
      latencyMs: data.query_latency_ms,
      note: data.note,
      evidence: data.evidence.map((item) => ({
        id: item.evidence_id ?? item.chunk_id,
        documentId: item.document_id,
        document: item.filename,
        page: item.page_number,
        excerpt: item.snippet,
        relevance: item.score,
        status: 'verified',
        startWordIndex: item.start_word_index,
        endWordIndex: item.end_word_index,
        highlightRectangles: item.highlight_rectangles,
      })),
    }
  },


  async getEvaluation(): Promise<EvaluationResponse> {
    if (USE_MOCK) {
      return {
        runs: [],
        measured: false,
        reports: {
          retrieval: null,
          generation: null,
          quality: null,
        },
        report_status: {
          retrieval: 'not_found',
          generation: 'not_found',
          quality: 'not_found',
        },
        note: 'Evaluation data is unavailable in mock mode.',
      }
    }

    return request<EvaluationResponse>(
      '/api/v1/analytics/evaluation',
    )
  },

  async getQueryActivity(
    days = 7
  ): Promise<QueryActivityResponse> {
    if (USE_MOCK) {
      return {
        days,
        total_queries: 0,
        activity: [],
        measured: false,
      }
    }

    return request<QueryActivityResponse>(
      `/api/v1/analytics/query-activity?days=${days}`
    )
  },
}
