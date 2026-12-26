
import { create } from 'zustand'
import { SAMPLE_DOCS, type Doc, type DocumentStatus } from '../mocks/sample'
import { documindApi } from '../services/api/client'
import { USE_MOCK } from '../services/api/config'

interface DocsState {
  docs: Doc[]
  loading: boolean
  error: string | null
  loadDocuments: () => Promise<void>
  addFiles: (files: File[]) => Promise<void>
  remove: (id: string) => Promise<void>
}

function mapDocument(document: {
  id: string
  filename: string
  size_bytes: number
  page_count: number | null
  status: string
  error?: string | null
}): Doc {
  const validStatuses: DocumentStatus[] = [
    'ready',
    'processing',
    'failed',
    'pending',
  ]

  const status = validStatuses.includes(
    document.status as DocumentStatus
  )
    ? (document.status as DocumentStatus)
    : 'pending'

  return {
    id: document.id,
    name: document.filename,
    sizeBytes: document.size_bytes,
    pages: document.page_count,
    source: 'local',
    status,
    error: document.error ?? null,
  }
}

export const useDocs = create<DocsState>((set) => ({
  docs: USE_MOCK ? SAMPLE_DOCS : [],
  loading: false,
  error: null,

  loadDocuments: async () => {
    if (USE_MOCK) return

    set({ loading: true, error: null })

    try {
      const documents = await documindApi.listDocuments()

      set({
        docs: documents.map(mapDocument),
        loading: false,
      })
    } catch (error) {
      set({
        loading: false,
        error:
          error instanceof Error
            ? error.message
            : 'Could not load documents.',
      })
    }
  },

  addFiles: async (files) => {
    if (USE_MOCK) {
      set((state) => ({
        docs: [
          ...state.docs,
          ...files.map(
            (file): Doc => ({
              id: crypto.randomUUID(),
              name: file.name,
              sizeBytes: file.size,
              pages: null,
              source: 'local',
              status: 'pending',
              file,
            })
          ),
        ],
      }))
      return
    }

    const failures: string[] = []
    set({ error: null })

    for (const file of files) {
      try {
        const uploaded = await documindApi.uploadDocument(file)

        set((state) => ({
          docs: [
            ...state.docs.filter((doc) => doc.id !== uploaded.id),
            mapDocument(uploaded),
          ],
        }))
      } catch (error) {
        failures.push(
          `${file.name}: ${error instanceof Error ? error.message : 'Upload failed'}`
        )
      }
    }

    if (failures.length) {
      // Reload so documents that failed processing appear in the library.
      await useDocs.getState().loadDocuments()
      set({ error: failures.join(' | ') })
    }
  },

  remove: async (id) => {
    if (!USE_MOCK) {
      try {
        await documindApi.deleteDocument(id)
      } catch (error) {
        set({
          error:
            error instanceof Error
              ? error.message
              : 'Could not delete document.',
        })
        return
      }
    }

    set((state) => ({
      docs: state.docs.filter((doc) => doc.id !== id),
      error: null,
    }))
  },
}))
