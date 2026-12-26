
import { useEffect, useMemo, useState } from 'react'
import { InlineMath, BlockMath } from 'react-katex'
import 'katex/dist/katex.min.css'
import {
  ChevronLeft,
  ChevronRight,
  Copy,
  FileText,
  Search,
  Send,
  Sparkles,
  LoaderCircle,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react'

import PdfViewer, {
  type PdfTextBlock,
} from '../components/PdfViewer'

import {
  documindApi,
  type DocumentRecord,
  type Evidence,
  type QueryResponse,
} from '../services/api/client'

// Select a useful sentence from retrieved evidence.
// Query terms help prioritize the sentence that answers the question.
function getFocusedSnippet(excerpt: string, question: string) {
  const sentences = excerpt
    .split(/(?<=[.!?])\s+|(?<=\n)/)
    .map((sentence) => sentence.trim())
    .filter((sentence) => sentence.length > 15)

  if (!sentences.length) return excerpt.trim()

  const stopWords = new Set([
    'what', 'when', 'where', 'which', 'who', 'whom', 'whose',
    'why', 'how', 'does', 'did', 'are', 'was', 'were', 'is',
    'the', 'and', 'for', 'from', 'with', 'that', 'this',
    'these', 'those', 'have', 'has', 'had', 'about', 'into',
    'their', 'there', 'they', 'them', 'then', 'than',
    'you', 'your', 'can', 'could', 'would', 'should',
    'will', 'shall', 'not', 'but', 'also', 'any',
  ])

  const terms = question
    .toLowerCase()
    .match(/[a-z0-9]+/g)
    ?.filter((word) => word.length > 2 && !stopWords.has(word)) ?? []

  if (!terms.length) return sentences[0]

  const ranked = sentences.map((sentence, index) => {
    const normalizedSentence = sentence.toLowerCase()
    const matches = terms.filter((term) =>
      normalizedSentence.includes(term),
    )

    return { sentence, index, score: matches.length }
  })

  ranked.sort((a, b) => b.score - a.score || a.index - b.index)

  return ranked[0].score > 0
    ? ranked[0].sentence
    : sentences[0]
}


// Render LaTeX delimiters returned by Gemini while leaving ordinary text intact.
function MathText({ content }: { content: string }) {
  const delimiterPattern = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\$[^$\n]+\$|\\\([^\n]+?\\\))/g
  const parts = content.split(delimiterPattern).filter((part) => part.length > 0)

  return (
    <span className="whitespace-pre-wrap break-words">
      {parts.map((part, index) => {
        const isDisplay = part.startsWith('$$') || part.startsWith('\\[')
        const isInline = part.startsWith('$') || part.startsWith('\\(')

        if (!isDisplay && !isInline) {
          return <span key={index}>{part}</span>
        }

        const math = isDisplay
          ? part.startsWith('$$')
            ? part.slice(2, -2).trim()
            : part.slice(2, -2).trim()
          : part.startsWith('$')
            ? part.slice(1, -1).trim()
            : part.slice(2, -2).trim()

        if (isDisplay) {
          return (
            <div key={index} className="my-3 overflow-x-auto text-center">
              <BlockMath math={math} />
            </div>
          )
        }

        return <InlineMath key={index} math={math} />
      })}
    </span>
  )
}

export function Workspace() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([])
  const [selectedId, setSelectedId] = useState('')
  const [page, setPage] = useState(1)

  const [pageTextBlocks, setPageTextBlocks] = useState<PdfTextBlock[]>([])
  const [pageLoading, setPageLoading] = useState(false)
  const [documentsLoading, setDocumentsLoading] = useState(true)

  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState<QueryResponse | null>(null)
  const [evidence, setEvidence] = useState<Evidence[]>([])
  const [activeEvidenceId, setActiveEvidenceId] = useState<string | null>(null)
  const [focusedSnippet, setFocusedSnippet] = useState('')
  const [busy, setBusy] = useState(false)

  const [error, setError] = useState<string | null>(null)
  const [pageError, setPageError] = useState<string | null>(null)

  const selectedDocument = useMemo(
    () => documents.find((doc) => doc.id === selectedId),
    [documents, selectedId],
  )

  const activeEvidence = evidence.find((item) => item.id === activeEvidenceId && item.page === page && item.documentId === selectedId)

  // Load real documents from the backend.
  useEffect(() => {
    let cancelled = false

    async function loadDocuments() {
      setDocumentsLoading(true)
      setError(null)

      try {
        const result = await documindApi.listDocuments()

        if (cancelled) return

        setDocuments(result)

        const readyDocument = result.find(
          (doc) => doc.status === 'ready',
        )

        if (readyDocument) {
          setSelectedId(readyDocument.id)
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : 'Could not load documents.',
          )
        }
      } finally {
        if (!cancelled) {
          setDocumentsLoading(false)
        }
      }
    }

    void loadDocuments()

    return () => {
      cancelled = true
    }
  }, [])

  // Load actual page text and its PyMuPDF word coordinates.
  useEffect(() => {
    if (!selectedId) {
      setPageTextBlocks([])
      return
    }

    let cancelled = false

    async function loadPage() {
      setPageLoading(true)
      setPageError(null)
      setPageTextBlocks([])

      try {
        const result = await documindApi.getPage(selectedId, page)

        if (!cancelled) {
          setPageTextBlocks(result.text_blocks ?? [])
        }
      } catch (err) {
        if (!cancelled) {
          setPageError(
            err instanceof Error
              ? err.message
              : 'Could not load this page.',
          )
        }
      } finally {
        if (!cancelled) {
          setPageLoading(false)
        }
      }
    }

    void loadPage()

    return () => {
      cancelled = true
    }
  }, [selectedId, page])

  // Submit a question to the backend.
  const ask = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    if (!question.trim() || !selectedId || busy) return

    setBusy(true)
    setError(null)
    setAnswer(null)
    setEvidence([])
    setActiveEvidenceId(null)
    setFocusedSnippet('')

    try {
      const result = await documindApi.query({
        documentId: selectedId,
        question: question.trim(),
        topK: 5,
      })

      setAnswer(result)
      setEvidence(result.evidence)

      // The backend has already ranked evidence using document structure,
      // table-row grouping, and query intent. Do not re-rank it with frontend
      // keyword overlap: that can incorrectly prefer a narrative sentence.
      const bestEvidence = result.evidence[0]

      if (bestEvidence && !result.abstained) {
        setActiveEvidenceId(bestEvidence.id)
        setFocusedSnippet(
          getFocusedSnippet(bestEvidence.excerpt, question.trim()),
        )
        if (bestEvidence.documentId !== selectedId) {
          setSelectedId(bestEvidence.documentId)
        }
        setPage(bestEvidence.page)
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to query the document.',
      )
    } finally {
      setBusy(false)
    }
  }

  // Copy the generated answer.
  const copyAnswer = async () => {
    if (!answer) return

    try {
      await navigator.clipboard.writeText(answer.answer)
    } catch {
      setError('Could not copy the answer to clipboard.')
    }
  }

  // Change the selected document and reset its workspace state.
  const changeDocument = (id: string) => {
    setSelectedId(id)
    setPage(1)
    setAnswer(null)
    setEvidence([])
    setActiveEvidenceId(null)
    setFocusedSnippet('')
    setError(null)
  }

  // Open a selected evidence item in its source PDF page.
  const openEvidence = (item: Evidence) => {
    setActiveEvidenceId(item.id)
    setFocusedSnippet(item.excerpt)
    if (item.documentId !== selectedId) setSelectedId(item.documentId)
    setPage(item.page)
  }

  const maxPage = selectedDocument?.page_count ?? 1

  return (
    <div className="mx-auto max-w-[1600px] space-y-4">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">Research workspace</p>
          <h2 className="mt-1 text-3xl font-semibold">
            Evidence-first research
          </h2>
          <p className="mt-1 text-sm text-t2">
            Ask questions and explore evidence from your actual documents.
          </p>
        </div>

        <span className="flex items-center gap-2 rounded-full border border-emerald-400/30 bg-emerald-400/10 px-3 py-1 font-mono text-xs text-emerald-400">
          <CheckCircle2 size={14} />
          LIVE BACKEND
        </span>
      </header>

      {error && (
        <div className="flex items-start gap-2 rounded-ctl border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          <AlertCircle size={17} className="mt-0.5 shrink-0" />
          {error}
        </div>
      )}

      <div className="grid min-h-[620px] gap-4 xl:grid-cols-[220px_minmax(360px,1fr)_360px]">

        {/* Document selector and page navigation */}
        <aside className="surface p-4">
          <p className="text-xs font-mono uppercase tracking-widest text-t3">
            Document library
          </p>

          {documentsLoading ? (
            <p className="mt-4 flex items-center gap-2 text-sm text-t2">
              <LoaderCircle size={15} className="animate-spin" />
              Loading documents...
            </p>
          ) : documents.length === 0 ? (
            <p className="mt-4 text-sm text-t2">
              No documents found. Upload a PDF in Library first.
            </p>
          ) : (
            <>
              <select
                value={selectedId}
                onChange={(event) => changeDocument(event.target.value)}
                className="field mt-3 w-full text-sm"
                aria-label="Select document"
              >
                {documents.map((doc) => (
                  <option
                    key={doc.id}
                    value={doc.id}
                    disabled={doc.status !== 'ready'}
                  >
                    {doc.filename}
                  </option>
                ))}
              </select>

              {selectedDocument && (
                <>
                  <div className="mt-3 rounded-ctl bg-raised p-3">
                    <p className="break-words text-sm font-medium">
                      {selectedDocument.filename}
                    </p>
                    <p className="mt-1 font-mono text-xs text-t3">
                      {selectedDocument.page_count ?? '?'} pages
                    </p>
                    <p className="mt-2 font-mono text-xs text-emerald-400">
                      {selectedDocument.status.toUpperCase()}
                    </p>
                  </div>

                  <div className="mt-5 flex items-center justify-between">
                    <p className="text-xs font-mono uppercase tracking-widest text-t3">
                      Pages
                    </p>
                    <span className="font-mono text-xs text-t3">
                      {page} / {maxPage}
                    </span>
                  </div>

                  <div className="mt-3 flex items-center gap-2">
                    <button
                      onClick={() =>
                        setPage((current) => Math.max(1, current - 1))
                      }
                      disabled={page <= 1}
                      className="grid h-9 flex-1 place-items-center rounded-ctl border border-line disabled:opacity-30"
                      aria-label="Previous page"
                    >
                      <ChevronLeft size={17} />
                    </button>

                    <span className="font-mono text-sm">{page}</span>

                    <button
                      onClick={() =>
                        setPage((current) => Math.min(maxPage, current + 1))
                      }
                      disabled={page >= maxPage}
                      className="grid h-9 flex-1 place-items-center rounded-ctl border border-line disabled:opacity-30"
                      aria-label="Next page"
                    >
                      <ChevronRight size={17} />
                    </button>
                  </div>

                  <div className="mt-4 max-h-[340px] space-y-2 overflow-y-auto">
                    {Array.from(
                      { length: maxPage },
                      (_, index) => index + 1,
                    ).map((number) => (
                      <button
                        key={number}
                        onClick={() => setPage(number)}
                        className={`flex w-full items-center gap-3 rounded-ctl border p-2 text-left ${
                          page === number
                            ? 'border-evidence bg-evidence/10'
                            : 'border-line/50 hover:bg-raised'
                        }`}
                      >
                        <span className="grid h-9 w-8 place-items-center rounded bg-field font-mono text-xs text-t3">
                          {number}
                        </span>
                        <span className="text-sm">Page {number}</span>
                      </button>
                    ))}
                  </div>
                </>
              )}
            </>
          )}
        </aside>

        {/* Original PDF viewer with evidence highlighting */}
        <section className="surface flex min-h-[580px] flex-col overflow-hidden">
          <div className="flex items-center justify-between border-b border-line/60 px-4 py-3">
            <span className="flex items-center gap-2 text-sm text-t2">
              <FileText size={16} />
              Original PDF document
            </span>

            <span className="font-mono text-xs text-t3">
              PAGE {page}
            </span>
          </div>

          <div className="min-h-[580px] flex-1 overflow-y-auto bg-raised/30 p-4 md:p-7">
            {documentsLoading || pageLoading ? (
              <div className="grid min-h-[450px] place-items-center">
                <div className="text-center text-sm text-t2">
                  <LoaderCircle
                    size={25}
                    className="mx-auto mb-3 animate-spin text-evidence"
                  />
                  Loading original PDF page...
                </div>
              </div>
            ) : !selectedDocument ? (
              <div className="grid min-h-[450px] place-items-center text-center">
                <div>
                  <FileText size={35} className="mx-auto text-t3" />
                  <p className="mt-3 font-medium">No document selected</p>
                  <p className="mt-1 text-sm text-t2">
                    Upload and select a PDF to begin.
                  </p>
                </div>
              </div>
            ) : pageError ? (
              <div className="rounded-ctl border border-danger/30 p-4 text-sm text-danger">
                {pageError}
              </div>
            ) : (
              <div>
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="break-words text-sm font-medium text-t1">
                      {selectedDocument.filename}
                    </p>
                    <p className="mt-1 text-xs text-t3">
                      Original PDF · Page {page}
                    </p>
                  </div>

                  <span className="rounded-full border border-evidence/30 bg-evidence/10 px-3 py-1 font-mono text-xs text-evidence">
                    PDF VIEWER
                  </span>
                </div>

                <PdfViewer
                  documentId={selectedId}
                  pageNumber={page}
                  textBlocks={pageTextBlocks}
                  highlightText={
                    activeEvidence
                      ? focusedSnippet || activeEvidence.excerpt
                      : ''
                  }
                  highlightRectangles={activeEvidence?.highlightRectangles}
                />

                {activeEvidence && (
                  <div className="mt-3 rounded-ctl border border-evidence/30 bg-evidence/5 p-3">
                    <p className="text-xs font-mono uppercase tracking-wider text-evidence">
                      Selected evidence · Page {activeEvidence.page}
                    </p>

                    <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-t2">
                      {focusedSnippet || activeEvidence.excerpt}
                    </p>
                  </div>
                )}
              </div>
            )}
          </div>
        </section>

        {/* AI Research Assistant */}
        <aside className="surface flex min-h-[580px] flex-col p-4">
          <div className="flex items-center gap-2">
            <Sparkles size={18} className="text-evidence" />
            <h3 className="font-semibold">AI Research Assistant</h3>
          </div>

          <div className="mt-4 flex-1 space-y-3 overflow-y-auto">
            <div className="rounded-ctl bg-raised p-3 text-sm text-t2">
              Ask questions about the selected document. Answers are retrieved
              from your backend and accompanied by source evidence.
            </div>

            {answer && (
              <div className="rounded-ctl border border-evidence/30 bg-evidence/5 p-3">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs uppercase text-evidence">
                    {answer.abstained ? 'Not answered' : `${answer.answerMode} answer`}
                  </span>
                  <span className="font-mono text-xs text-t3">
                    {answer.latencyMs.toFixed(0)} ms
                  </span>
                </div>

                <div className="break-words text-sm leading-7">
                  <MathText content={answer.answer} />
                </div>

                {answer.note && (
                  <p className="mt-3 border-t border-line/50 pt-2 text-xs text-t2">
                    {answer.note}
                  </p>
                )}

                {answer.abstained && (
                  <p className="mt-2 text-xs text-amber-400">
                    No validated answer. Any passages listed are search results, not an answer.
                  </p>
                )}

                <button
                  onClick={copyAnswer}
                  className="mt-3 flex items-center gap-1 text-xs text-evidence"
                >
                  <Copy size={13} />
                  Copy answer
                </button>
              </div>
            )}

            {busy && (
              <div className="flex items-center gap-2 rounded-ctl bg-raised p-3 text-sm text-t2">
                <LoaderCircle size={16} className="animate-spin text-evidence" />
                Searching evidence and generating answer...
              </div>
            )}
          </div>

          <form onSubmit={ask} className="mt-4 border-t border-line/60 pt-4">
            <label
              className="mb-2 block text-xs text-t2"
              htmlFor="workspace-question"
            >
              Your question
            </label>

            <textarea
              id="workspace-question"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask something about this PDF..."
              className="field min-h-24 w-full resize-y"
              disabled={!selectedId || busy}
            />

            <button
              type="submit"
              disabled={!selectedId || !question.trim() || busy}
              className="mt-2 flex w-full items-center justify-center gap-2 rounded-ctl bg-brand px-4 py-3 text-sm font-medium text-white transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {busy ? (
                <LoaderCircle size={16} className="animate-spin" />
              ) : (
                <Send size={16} />
              )}
              {busy ? 'Processing...' : 'Ask DocuMind AI'}
            </button>
          </form>
        </aside>
      </div>

      {/* Evidence ledger */}
      <section className="surface p-5">
        <div className="flex flex-wrap items-center gap-2">
          <Search size={18} className="text-evidence" />
          <h3 className="font-semibold">Evidence ledger</h3>
          <span className="text-xs text-t3">
            Retrieved source passages
          </span>
        </div>

        {evidence.length === 0 ? (
          <p className="mt-4 rounded-ctl border border-line/50 p-4 text-sm text-t2">
            Ask a question to retrieve relevant passages from your document.
          </p>
        ) : (
          evidence.map((item) => (
            <button
              key={item.id}
              onClick={() => openEvidence(item)}
              className={`mt-3 grid w-full gap-2 rounded-ctl border p-3 text-left transition-colors md:grid-cols-[1fr_100px] ${
                activeEvidenceId === item.id
                  ? 'border-evidence bg-evidence/5'
                  : 'border-line/60 hover:border-evidence'
              }`}
            >
              <span>
                <span className="break-words font-medium">
                  {item.document}
                </span>
                <span className="mt-1 block whitespace-pre-wrap break-words font-serif text-sm leading-6 text-t2">
                  “{item.excerpt}”
                </span>
              </span>

              <span className="font-mono text-xs text-evidence md:text-right">
                PAGE {item.page}
                <br />
                VERIFIED
                <br />
                SCORE {item.relevance.toFixed(3)}
              </span>
            </button>
          ))
        )}
      </section>
    </div>
  )
}
