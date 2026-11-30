
import { useEffect, useMemo, useState } from 'react'
import { AnimatePresence } from 'motion/react'
import { FolderOpen } from 'lucide-react'

import { useDocs } from '../store/docs'
import { Dropzone } from '../components/documents/Dropzone'
import { DocCard } from '../components/documents/DocCard'
import { SearchField, Segmented } from '../components/ui/Field'
import { Button } from '../components/ui/Button'
import { Overlay } from '../components/ui/Overlay'

const FILTERS = [
  ['all', 'All'],
  ['local', 'My files'],
  ['sample', 'Samples'],
] as const

export function Library() {
  const {
    docs,
    loading,
    error,
    loadDocuments,
    addFiles,
    remove,
  } = useDocs()

  const [q, setQ] = useState('')
  const [f, setF] = useState<(typeof FILTERS)[number][0]>('all')
  const [pending, setPending] = useState<string | null>(null)

  useEffect(() => {
    void loadDocuments()
  }, [loadDocuments])

  const shown = useMemo(() => {
    return docs.filter(
      (doc) =>
        (f === 'all' || doc.source === f) &&
        doc.name.toLowerCase().includes(q.toLowerCase())
    )
  }, [docs, q, f])

  const target = docs.find((doc) => doc.id === pending)

  async function handleRemove() {
    if (!pending) return

    await remove(pending)
    setPending(null)
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <header>
        <p className="eyebrow">Library</p>
        <h2 className="mt-1 text-3xl font-semibold">
          Your documents
        </h2>
        <p className="mt-1 text-t2">
          Upload PDFs to build your document knowledge base.
        </p>
      </header>

      {loading && (
        <p className="text-sm text-t2">
          Loading documents from backend...
        </p>
      )}

      {error && (
        <p className="text-sm text-rose-400">
          Backend error: {error}
        </p>
      )}

      <Dropzone onFiles={addFiles} />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <SearchField
          label="Search documents"
          value={q}
          onChange={setQ}
          className="sm:w-80"
        />

        <Segmented
          label="Filter documents"
          value={f}
          onChange={(value) => setF(value as typeof f)}
          options={FILTERS}
        />
      </div>

      {shown.length === 0 ? (
        <div className="surface grid place-items-center gap-2 p-12 text-center">
          <FolderOpen
            size={28}
            strokeWidth={1.5}
            className="text-evidence"
            aria-hidden="true"
          />

          <p className="font-display text-lg font-semibold">
            {loading ? 'Loading your documents' : 'No documents found'}
          </p>

          <p className="text-sm text-t2">
            {loading
              ? 'Please wait while your library is synchronized.'
              : 'Clear the search or upload a PDF above.'}
          </p>
        </div>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <AnimatePresence>
            {shown.map((doc) => (
              <DocCard
                key={doc.id}
                doc={doc}
                onRemove={
                  doc.source === 'local'
                    ? () => setPending(doc.id)
                    : undefined
                }
              />
            ))}
          </AnimatePresence>
        </ul>
      )}

      <Overlay
        open={!!target}
        onClose={() => setPending(null)}
        title="Remove document?"
      >
        <p className="text-sm text-t2">
          {target?.name} will be removed from DocuMind AI's backend
          storage. This does not delete any other copy on your computer.
        </p>

        <div className="flex justify-end gap-2">
          <Button
            variant="ghost"
            onClick={() => setPending(null)}
          >
            Cancel
          </Button>

          <Button
            variant="danger"
            onClick={() => void handleRemove()}
          >
            Remove
          </Button>
        </div>
      </Overlay>
    </div>
  )
}
