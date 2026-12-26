import { useEffect, useState } from 'react'
import { documindApi } from '../services/api/client'

type Result = Awaited<ReturnType<typeof documindApi.query>>
type Docs = Awaited<ReturnType<typeof documindApi.listDocuments>>

export function Research() {
  const [docs, setDocs] = useState<Docs>([])
  const [picked, setPicked] = useState<string[]>([])
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    documindApi.listDocuments()
      .then((all) => setDocs(all.filter((d) => d.status === 'ready')))
      .catch((e: Error) => setError(e.message))
  }, [])

  const ask = async () => {
    setBusy(true)
    setError('')
    setResult(null)

    try {
      setResult(
        await documindApi.query({
          documentIds: picked,
          question: question.trim(),
          topK: 8,
        })
      )
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Query failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <header>
        <h1 className="font-display text-2xl font-semibold">AI Research</h1>
        <p className="text-sm text-t2">
          Ask one question across one or more documents.
        </p>
      </header>

      <fieldset className="space-y-2">
        <legend className="mb-2 text-sm font-medium">Documents</legend>

        {docs.map((d) => (
          <label key={d.id} className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={picked.includes(d.id)}
              onChange={() => {
                setResult(null)
                setPicked((p) =>
                  p.includes(d.id)
                    ? p.filter((x) => x !== d.id)
                    : [...p, d.id]
                )
              }}
            />
            {d.filename}
          </label>
        ))}

        {!docs.length && (
          <p className="text-sm text-t3">
            No ready documents yet. Upload them in the Library.
          </p>
        )}
      </fieldset>

      <textarea
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        rows={3}
        aria-label="Question"
        className="w-full rounded-ctl border border-line bg-panel p-3 text-sm"
        placeholder="What do these documents say about..."
      />

      <button
        type="button"
        onClick={ask}
        disabled={busy || picked.length < 1 || question.trim().length < 2}
        className="rounded-ctl bg-thread px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
      >
        {busy ? 'Searching...' : 'Ask'}
      </button>

      {error && (
        <p role="alert" className="text-sm text-warn">
          {error}
        </p>
      )}

      {result && (
        <section className="space-y-3">
          <p className="font-mono text-xs uppercase text-evidence">
            {result.abstained ? 'Not answered' : `${result.answerMode} answer`}
          </p>

          <p className="whitespace-pre-wrap text-sm leading-7">
            {result.answer}
          </p>

          {result.note && (
            <p className="text-xs text-t3">{result.note}</p>
          )}

          <h2 className="text-sm font-semibold">
            {result.abstained ? 'Search results (not an answer)' : 'Retrieved evidence'}
          </h2>

          {result.evidence.map((item) => (
            <a
              key={item.id}
              href={`${documindApi.getPdfUrl(item.documentId)}#page=${item.page}`}
              target="_blank"
              rel="noreferrer"
              className="block rounded-ctl border border-line p-3 text-sm hover:border-evidence"
            >
              <span className="font-mono text-xs text-t3">
                {docs.find((d) => d.id === item.documentId)?.filename} · page {item.page}
              </span>

              <span className="mt-1 block">{item.excerpt}</span>
            </a>
          ))}
        </section>
      )}
    </div>
  )
}