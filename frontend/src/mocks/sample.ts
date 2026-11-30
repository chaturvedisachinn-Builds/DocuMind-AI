
// SAMPLE DATA ONLY. Not produced by any backend, Gemini or RAG pipeline.

export type DocumentStatus =
  | 'ready'
  | 'processing'
  | 'failed'
  | 'pending'

export interface Doc {
  id: string
  name: string
  sizeBytes: number
  pages: number | null
  source: 'sample' | 'local'
  status?: DocumentStatus
  error?: string | null
  file?: File
}

export const SAMPLE_DOCS: Doc[] = [
  {
    id: 's1',
    name: 'Sample - Annual Report FY24.pdf',
    sizeBytes: 4_820_000,
    pages: 48,
    source: 'sample',
  },
  {
    id: 's2',
    name: 'Sample - Clinical Trial Protocol.pdf',
    sizeBytes: 2_310_000,
    pages: 31,
    source: 'sample',
  },
  {
    id: 's3',
    name: 'Sample - Grid Infrastructure Study.pdf',
    sizeBytes: 7_090_000,
    pages: 76,
    source: 'sample',
  },
  {
    id: 's4',
    name: 'Sample - Vendor Master Agreement.pdf',
    sizeBytes: 960_000,
    pages: 14,
    source: 'sample',
  },
]
