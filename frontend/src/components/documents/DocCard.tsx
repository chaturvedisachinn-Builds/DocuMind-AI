
import { motion } from 'motion/react'
import { FileText, Trash2 } from 'lucide-react'

import { hoverLift } from '../../lib/motion'
import type { Doc } from '../../mocks/sample'
import { formatBytes } from '../../lib/format'
import { SampleBadge } from '../ui/Badge'

export function DocCard({
  doc,
  onRemove,
}: {
  doc: Doc
  onRemove?: () => void
}) {
  const status = {
    ready: {
      label: 'Ready',
      className: 'border-emerald-400/30 text-emerald-400',
    },
    processing: {
      label: 'Processing',
      className: 'border-amber-400/30 text-amber-400',
    },
    failed: {
      label: 'Processing failed',
      className: 'border-rose-400/30 text-rose-400',
    },
    pending: {
      label: 'Pending processing',
      className: 'border-line text-t2',
    },
  } as const

  const currentStatus =
    doc.status && status[doc.status]
      ? status[doc.status]
      : status.pending

  return (
    <motion.li
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      whileHover={hoverLift}
      className="surface group relative flex flex-col gap-3 p-4 transition-colors duration-base hover:border-brand/60"
    >
      <div className="flex items-start gap-3">
        <span className="grid h-11 w-9 shrink-0 place-items-center rounded-md border border-line bg-raised text-evidence">
          <FileText size={18} strokeWidth={1.5} aria-hidden="true" />
        </span>

        <div className="min-w-0 flex-1">
          <p className="truncate font-medium" title={doc.name}>
            {doc.name}
          </p>

          <p className="mt-0.5 font-mono text-xs text-t3">
            {formatBytes(doc.sizeBytes)} ·{' '}
            {doc.pages
              ? `${doc.pages} pages`
              : 'pages unknown until parsed'}
          </p>
        </div>
      </div>

      <div className="flex items-center justify-between">
        {doc.source === 'sample' ? (
          <SampleBadge label="Sample" />
        ) : (
          <span
            className={`rounded-full border px-2 py-0.5 font-mono text-[11px] ${currentStatus.className}`}
            title={doc.error ?? undefined}
          >
            {currentStatus.label}
          </span>
        )}

        {onRemove && (
          <button
            onClick={onRemove}
            aria-label={`Remove ${doc.name}`}
            className="grid h-9 w-9 place-items-center rounded-ctl text-t3 hover:bg-danger/10 hover:text-danger"
          >
            <Trash2 size={16} strokeWidth={1.5} />
          </button>
        )}
      </div>
    </motion.li>
  )
}
