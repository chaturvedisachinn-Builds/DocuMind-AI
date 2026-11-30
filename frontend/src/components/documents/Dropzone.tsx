
import { useRef, useState } from 'react'
import { FileUp } from 'lucide-react'
import { cn } from '../../lib/cn'

export function Dropzone({ onFiles }: { onFiles: (f: File[]) => void }) {
  const [over, setOver] = useState(false)
  const [msg, setMsg] = useState('')
  const ref = useRef<HTMLInputElement>(null)

  const take = (list: FileList | null) => {
    if (!list) return

    const all = Array.from(list)
    const pdfs = all.filter(
      (file) =>
        file.type === 'application/pdf' ||
        file.name.toLowerCase().endsWith('.pdf')
    )

    setMsg(
      pdfs.length < all.length
        ? `${all.length - pdfs.length} file(s) skipped: only PDF is supported.`
        : ''
    )

    if (pdfs.length) {
      onFiles(pdfs)
    }
  }

  return (
    <div>
      <button
        type="button"
        onClick={() => ref.current?.click()}
        onDragOver={(e) => {
          e.preventDefault()
          setOver(true)
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault()
          setOver(false)
          take(e.dataTransfer.files)
        }}
        className={cn(
          'group flex w-full flex-col items-center gap-2 rounded-card border border-dashed px-6 py-10 text-center transition-colors',
          over
            ? 'border-evidence bg-evidence/10'
            : 'border-line bg-panel/60 hover:border-brand hover:bg-brand/5'
        )}
      >
        <span className="grid h-12 w-12 place-items-center rounded-full bg-thread text-white">
          <FileUp size={22} strokeWidth={1.5} aria-hidden="true" />
        </span>

        <span className="font-display text-lg font-semibold">
          Drop PDFs here, or browse
        </span>

        <span className="text-sm text-t2">
          Upload PDF documents to your DocuMind AI backend for processing and analysis.
        </span>
      </button>

      <input
        ref={ref}
        type="file"
        accept="application/pdf,.pdf"
        multiple
        className="sr-only"
        tabIndex={-1}
        aria-hidden="true"
        onChange={(e) => {
          take(e.target.files)
          e.target.value = ''
        }}
      />

      {msg && (
        <p role="alert" className="mt-2 text-sm text-warn">
          {msg}
        </p>
      )}
    </div>
  )
}
