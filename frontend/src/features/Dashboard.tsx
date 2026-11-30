
import { Link } from 'react-router-dom';
import { ButtonLink } from '../components/ui/Button';
import { motion, useReducedMotion } from 'motion/react';
import {
  Plus,
  PlugZap,
  FileStack,
  FolderOpen,
  HardDrive,
  ArrowUpRight,
  FileText,
} from 'lucide-react';

import { useDocs } from '../store/docs';
import { PageIllumination } from '../components/documents/PageIllumination';
import { SampleBadge } from '../components/ui/Badge';
import { OrbitalConstellation } from '../components/ui/OrbitalConstellation';

import { formatBytes } from '../lib/format';
import { USE_MOCK, API_BASE_URL } from '../services/api/config';
import { fadeUp } from '../lib/motion';

const stars = [
  { x: '8%', y: '18%', size: 2 },
  { x: '17%', y: '72%', size: 3 },
  { x: '29%', y: '32%', size: 2 },
  { x: '42%', y: '84%', size: 2 },
  { x: '55%', y: '14%', size: 3 },
  { x: '68%', y: '76%', size: 2 },
  { x: '82%', y: '22%', size: 3 },
  { x: '94%', y: '61%', size: 2 },
  { x: '48%', y: '48%', size: 2 },
  { x: '12%', y: '91%', size: 2 },
  { x: '74%', y: '42%', size: 2 },
  { x: '90%', y: '89%', size: 3 },
];

function StarField() {
  const reduceMotion = useReducedMotion();

  return (
    <div
      className="pointer-events-none absolute inset-0 overflow-hidden"
      aria-hidden="true"
    >
      {stars.map((star, index) => (
        <motion.span
          key={index}
          style={{
            left: star.x,
            top: star.y,
            width: star.size,
            height: star.size,
          }}
          animate={
            reduceMotion
              ? undefined
              : {
                  opacity: [0.2, 0.9, 0.2],
                  scale: [0.8, 1.3, 0.8],
                }
          }
          transition={{
            duration: 2.5 + (index % 3),
            repeat: Infinity,
            delay: index * 0.25,
          }}
          className="absolute rounded-full bg-white shadow-[0_0_8px_rgba(255,255,255,0.7)]"
        />
      ))}
    </div>
  );
}

function StatisticsCards({
  documents,
  localFiles,
  totalSize,
}: {
  documents: number;
  localFiles: number;
  totalSize: string;
}) {
  const reduceMotion = useReducedMotion();

  const stats = [
    {
      label: 'Documents',
      value: documents,
      description: 'Documents in your library',
      Icon: FileStack,
      accent: 'text-cyan-300',
      iconBg: 'bg-cyan-400/10',
      border: 'group-hover:border-cyan-400/40',
      glow: 'group-hover:shadow-[0_0_30px_rgba(34,211,238,0.08)]',
    },
    {
      label: 'Your local files',
      value: localFiles,
      description: 'Files stored locally',
      Icon: FolderOpen,
      accent: 'text-violet-300',
      iconBg: 'bg-violet-400/10',
      border: 'group-hover:border-violet-400/40',
      glow: 'group-hover:shadow-[0_0_30px_rgba(139,92,246,0.08)]',
    },
    {
      label: 'Local storage',
      value: totalSize,
      description: 'Combined local file size',
      Icon: HardDrive,
      accent: 'text-blue-300',
      iconBg: 'bg-blue-400/10',
      border: 'group-hover:border-blue-400/40',
      glow: 'group-hover:shadow-[0_0_30px_rgba(59,130,246,0.08)]',
    },
  ];

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      {stats.map(
        (
          { label, value, description, Icon, accent, iconBg, border, glow },
          index
        ) => (
          <motion.div
            key={label}
            {...fadeUp(index)}
            whileHover={reduceMotion ? undefined : { y: -5 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
            className={`surface group relative overflow-hidden p-5 transition-all duration-300 ${border} ${glow}`}
          >
            <div className="pointer-events-none absolute -right-10 -top-10 h-32 w-32 rounded-full bg-white/[0.02] blur-2xl" />

            <div className="relative flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-t2">
                  {label}
                </p>

                <p className="mt-3 font-mono text-3xl font-semibold tracking-tight text-t1">
                  {value}
                </p>

                <p className="mt-2 text-xs text-t3">
                  {description}
                </p>
              </div>

              <div
                className={`flex h-11 w-11 items-center justify-center rounded-xl border border-white/5 ${iconBg}`}
              >
                <Icon
                  size={21}
                  strokeWidth={1.7}
                  className={accent}
                />
              </div>
            </div>

            <div className="relative mt-5 flex items-center justify-between border-t border-white/[0.06] pt-3">
              <span className="font-mono text-[9px] tracking-[0.16em] text-t3">
                DOCUMIND ANALYTICS
              </span>

              <ArrowUpRight
                size={14}
                className={`${accent} opacity-50 transition-all duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:opacity-100`}
              />
            </div>
          </motion.div>
        )
      )}
    </div>
  );
}

export function Dashboard() {
  const docs = useDocs((s) => s.docs);

  const local = docs.filter(
    (doc) => doc.source === 'local'
  );

  const totalSize = formatBytes(
    local.reduce(
      (total, doc) => total + doc.sizeBytes,
      0
    )
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6">

      {/* HERO SECTION */}

      <section className="relative isolate overflow-hidden rounded-2xl border border-white/10 bg-[#05070c] p-6 text-white shadow-2xl md:p-10">

        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_75%_45%,rgba(34,211,238,0.10),transparent_45%),radial-gradient(ellipse_at_20%_80%,rgba(99,102,241,0.12),transparent_50%)]" />

        <StarField />

        <div className="relative z-10 grid items-center gap-8 md:grid-cols-[1.1fr_0.9fr]">

          {/* LEFT CONTENT */}

          <div className="py-4 md:py-8">

            <p className="mb-6 inline-flex items-center gap-2 rounded-full border border-cyan-300/20 bg-cyan-300/5 px-4 py-2 font-mono text-xs tracking-wider text-cyan-200">
              <span className="h-2 w-2 rounded-full bg-cyan-300 shadow-[0_0_10px_#22d3ee]" />
              MULTIMODAL DOCUMENT INTELLIGENCE
            </p>

            <h2 className="max-w-2xl text-4xl font-semibold leading-[1.08] tracking-tight md:text-6xl">
              Beyond documents.
              <span className="block bg-gradient-to-r from-blue-400 via-cyan-300 to-violet-400 bg-clip-text text-transparent">
                Into understanding.
              </span>
            </h2>

            <p className="mt-6 max-w-lg text-sm leading-7 !text-slate-300 md:text-base">
              Transform complex documents into meaningful knowledge with
              advanced retrieval, multimodal understanding, and
              evidence-grounded AI.
            </p>

            <div className="mt-8 flex flex-wrap gap-3">

              <ButtonLink
                to="/library"
                className="!inline-flex !flex-row !items-center !justify-center !gap-2 h-11 border-0 bg-cyan-400 px-5 text-slate-950 hover:bg-cyan-300"
              >
                <Plus size={18} aria-hidden="true" />
                New analysis
              </ButtonLink>

              <Link
                to="/workspace"
                className="inline-flex h-11 items-center rounded-xl border border-white/15 bg-white/5 px-5 text-sm text-white transition hover:border-cyan-300/40 hover:bg-white/10"
              >
                Explore workspace
              </Link>

            </div>

            <div className="mt-8 flex flex-wrap gap-5 font-mono text-[10px] tracking-wider text-slate-500">
              <span>ADVANCED RAG</span>
              <span>·</span>
              <span>HYBRID SEARCH</span>
              <span>·</span>
              <span>OCR + VISION</span>
            </div>

          </div>

          {/* RIGHT ORBITAL CONSTELLATION */}

          <div className="relative flex w-full items-center justify-center">
            <OrbitalConstellation />
          </div>

        </div>
      </section>

      {/* STATISTICS CARDS */}

      <StatisticsCards
        documents={docs.length}
        localFiles={local.length}
        totalSize={totalSize}
      />

      {/* RECENT DOCUMENTS AND ILLUMINATION */}

      <div className="grid gap-4 lg:grid-cols-5">

        <section className="surface p-5 lg:col-span-3">

          <div className="flex items-center justify-between gap-3">

            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-cyan-400">
                Your workspace
              </p>

              <h3 className="mt-1 text-lg font-semibold">
                Recent documents
              </h3>

              <p className="mt-1 text-xs text-t2">
                Your recently added document collection
              </p>
            </div>

            <Link
              to="/library"
              className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-line/70 px-3 py-2 text-xs font-medium text-t2 transition hover:border-cyan-400/50 hover:text-cyan-400"
            >
              View library
              <ArrowUpRight size={14} />
            </Link>

          </div>

          <div className="mt-5 space-y-2">

            {docs.length > 0 ? (

              docs.slice(0, 4).map((doc) => (

                <div
                  key={doc.id}
                  className="group flex items-center justify-between gap-3 rounded-xl border border-transparent bg-raised/60 p-3 transition duration-200 hover:border-cyan-400/25 hover:bg-raised"
                >

                  <div className="flex min-w-0 items-center gap-3">

                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-cyan-400/15 bg-cyan-400/10 text-cyan-400 transition group-hover:border-cyan-400/30">
                      <FileText size={20} strokeWidth={1.6} />
                    </div>

                    <div className="min-w-0">

                      <p className="truncate text-sm font-medium text-t1">
                        {doc.name}
                      </p>

                      <p className="mt-1 text-xs text-t3">
                        {formatBytes(doc.sizeBytes)}
                      </p>

                    </div>

                  </div>

                  <div className="flex shrink-0 items-center gap-2">

                    {doc.source === 'sample' ? (

                      <SampleBadge label="Sample" />

                    ) : (

                      <span className="rounded-full border border-emerald-400/20 bg-emerald-400/10 px-2.5 py-1 font-mono text-[10px] text-emerald-400">
                        LOCAL
                      </span>

                    )}

                    <ArrowUpRight
                      size={15}
                      className="text-t3 transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-cyan-400"
                      aria-hidden="true"
                    />

                  </div>

                </div>

              ))

            ) : (

              <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-line p-8 text-center">

                <FolderOpen
                  size={30}
                  className="mb-3 text-t3"
                />

                <p className="text-sm font-medium text-t1">
                  No documents yet
                </p>

                <p className="mt-1 text-xs text-t3">
                  Upload a PDF to start building your document library.
                </p>

                <Link
                  to="/library"
                  className="mt-4 text-xs font-medium text-cyan-400 hover:underline"
                >
                  Add your first document
                </Link>

              </div>

            )}

          </div>

        </section>

        <section className="surface p-5 lg:col-span-2">

          <div className="flex items-center justify-between gap-2">

            <h3 className="text-lg font-semibold">
              Illumination
            </h3>

            <SampleBadge label="Illustration" />

          </div>

          <p className="mb-4 mt-1 text-sm text-t2">
            How a document will light up as it is read, once a backend can
            process it.
          </p>

          <PageIllumination pages={12} />

        </section>

      </div>

      {/* BACKEND STATUS */}

      <section className="surface flex items-start gap-3 p-5">

        <PlugZap
          size={20}
          strokeWidth={1.5}
          className="mt-0.5 text-warn"
          aria-hidden="true"
        />

        <p className="text-sm text-t2">

          <span className="font-medium text-t1">
            Backend not connected.
          </span>{' '}

          Adapter: {USE_MOCK ? 'mock' : 'http'} · {API_BASE_URL}.{' '}

          No answers, citations or scores exist yet.

        </p>

      </section>

    </div>
  );
}
