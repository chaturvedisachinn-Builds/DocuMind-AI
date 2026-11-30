
import {
  FileText,
  ScanSearch,
  BrainCircuit,
  Database,
  Network,
  Quote,
  Sparkles,
} from 'lucide-react'

const nodes = [
  { label: 'PDF', icon: FileText, className: 'orb-node-pdf' },
  { label: 'OCR', icon: ScanSearch, className: 'orb-node-ocr' },
  { label: 'RAG', icon: BrainCircuit, className: 'orb-node-rag' },
  { label: 'VECTOR', icon: Database, className: 'orb-node-vector' },
  { label: 'AI', icon: Sparkles, className: 'orb-node-ai' },
  { label: 'CITATIONS', icon: Quote, className: 'orb-node-citations' },
  { label: 'HYBRID', icon: Network, className: 'orb-node-hybrid' },
]

export function OrbitalConstellation() {
  return (
    <div
      className="orbital-scene"
      aria-label="Illustration of the DocuMind AI document intelligence pipeline"
      role="img"
    >
      <div className="orbital-glow" />

      <div className="orbital-stars" aria-hidden="true">
        {Array.from({ length: 32 }, (_, i) => (
          <span key={i} className={`orb-star orb-star-${(i % 5) + 1}`} />
        ))}
      </div>

      <div className="orbital-system" aria-hidden="true">
        <div className="orbital-ring orbital-ring-outer" />
        <div className="orbital-ring orbital-ring-middle" />
        <div className="orbital-ring orbital-ring-inner" />

        <div className="orbital-cross orbital-cross-horizontal" />
        <div className="orbital-cross orbital-cross-vertical" />
        <div className="orbital-cross orbital-cross-diagonal" />

        <div className="orbital-core">
          <BrainCircuit size={34} strokeWidth={1.4} />
          <span>DOCUMIND</span>
          <small>INTELLIGENCE CORE</small>
        </div>

        {nodes.map(({ label, icon: Icon, className }) => (
          <div key={label} className={`orbital-node ${className}`}>
            <Icon size={23} strokeWidth={1.6} />
            <span>{label}</span>
          </div>
        ))}

        <Sparkles className="orbital-spark orbital-spark-one" size={19} />
        <Sparkles className="orbital-spark orbital-spark-two" size={14} />
        <Sparkles className="orbital-spark orbital-spark-three" size={17} />
      </div>

      <div className="orbital-caption">
        <span className="orbital-caption-dot" />
        MULTIMODAL INTELLIGENCE
      </div>
    </div>
  )
}
