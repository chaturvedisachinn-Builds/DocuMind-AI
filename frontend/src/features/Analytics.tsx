import {
  Activity,
  BarChart3,
  CheckCircle2,
  Clock3,
  FileCheck2,
  Gauge,
  Target,
  BrainCircuit,
  ShieldCheck,
  Sparkles,
  type LucideIcon,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import {
  documindApi,
  type DocumentRecord,
  type EvaluationResponse,
  type QueryActivityResponse,
} from '../services/api/client'

interface MetricCard {
  label: string
  value: string
  description: string
  icon: LucideIcon
}

function percentage(value?: number | null): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return '—'
  }

  return `${(value * 100).toFixed(2)}%`
}

function numberValue(value?: number | null, digits = 2): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return '—'
  }

  return value.toFixed(digits)
}

function countValue(value?: number | null): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return '—'
  }

  return value.toLocaleString()
}

function milliseconds(value?: number | null): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return '—'
  }

  return `${value.toFixed(2)} ms`
}

function formatDate(value?: string): string {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return value

  return date.toLocaleString()
}

function reportStatusLabel(status?: string): string {
  switch (status) {
    case 'available':
      return 'REPORT AVAILABLE'
    case 'not_found':
      return 'NOT YET RUN'
    case 'invalid_structure':
      return 'INVALID REPORT'
    case 'read_error':
      return 'READ ERROR'
    default:
      return 'STATUS UNKNOWN'
  }
}

function MetricGrid({
  metrics,
}: {
  metrics: MetricCard[]
}): ReactNode {
  return (
    <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {metrics.map(({ label, value, description, icon: Icon }) => (
        <div
          key={label}
          className="rounded-ctl border border-line bg-panel p-4"
        >
          <div className="flex items-center justify-between">
            <p className="text-sm text-t2">{label}</p>
            <Icon size={17} className="text-evidence" />
          </div>

          <p className="mt-3 font-mono text-2xl font-semibold">
            {value}
          </p>

          <p className="mt-1 text-xs text-t3">
            {description}
          </p>
        </div>
      ))}
    </div>
  )
}

function ReportHeader({
  title,
  description,
  status,
}: {
  title: string
  description: string
  status?: string
}): ReactNode {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h3 className="font-semibold">{title}</h3>
        <p className="mt-1 text-sm text-t2">{description}</p>
      </div>

      <span className="rounded-full border border-line px-3 py-1 text-xs text-evidence">
        {reportStatusLabel(status)}
      </span>
    </div>
  )
}

function EmptyReport({
  title,
  description,
}: {
  title: string
  description: string
}): ReactNode {
  return (
    <div className="mt-5 grid place-items-center rounded-ctl border border-dashed border-line p-9 text-center">
      <Activity size={25} className="text-t3" />
      <p className="mt-3 font-medium">{title}</p>
      <p className="mt-1 max-w-lg text-sm text-t2">
        {description}
      </p>
    </div>
  )
}

export function Analytics(): ReactNode {
  const [documents, setDocuments] = useState<DocumentRecord[]>([])
  const [evaluation, setEvaluation] = useState<EvaluationResponse | null>(null)
  const [queryActivity, setQueryActivity] =
    useState<QueryActivityResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true

    async function loadAnalytics() {
      try {
        setLoading(true)
        setError(null)
        const [documentData, evaluationData, activityData] =
          await Promise.all([
          documindApi.listDocuments(),
          documindApi.getEvaluation(),
          documindApi.getQueryActivity(7),
       ])



        if (!active) return

        setDocuments(documentData)
        setEvaluation(evaluationData)
        setQueryActivity(activityData)
      } catch (err) {
        if (!active) return

        setError(
          err instanceof Error
            ? err.message
            : 'Unable to load analytics data.',
        )
      } finally {
        if (active) setLoading(false)
      }
    }

    loadAnalytics()

    return () => {
      active = false
    }
  }, [])

  const readyDocuments = documents.filter(
    (document) => document.status === 'ready',
  ).length

  const failedDocuments = documents.filter(
    (document) => document.status === 'failed',
  ).length

  const reports = evaluation?.reports
  const statuses = evaluation?.report_status

  // Keep backward compatibility with the original retrieval response.
  const latestRun = evaluation?.runs?.[0]
  const retrievalReport = reports?.retrieval
  const retrievalAggregate =
    retrievalReport?.aggregate ?? latestRun?.aggregate

  const generationReport = reports?.generation
  const generationAggregate = generationReport?.aggregate

  const qualityReport = reports?.quality
  const qualityAggregate = qualityReport?.aggregate

  const retrievalMetrics: MetricCard[] = retrievalAggregate
    ? [
        {
          label: 'Recall@5',
          value: percentage(retrievalAggregate.recall_at_k),
          description: 'Relevant chunks retrieved',
          icon: Target,
        },
        {
          label: 'Precision@5',
          value: percentage(retrievalAggregate.precision_at_k),
          description: 'Relevant chunks among top 5',
          icon: Gauge,
        },
        {
          label: 'Mean Reciprocal Rank',
          value: percentage(retrievalAggregate.mrr),
          description: 'Ranking quality',
          icon: BarChart3,
        },
        {
          label: 'Abstention accuracy',
          value: percentage(retrievalAggregate.abstention_accuracy),
          description: 'Correct answerability decisions',
          icon: CheckCircle2,
        },
        {
          label: 'Citation precision',
          value: percentage(retrievalAggregate.citation_precision),
          description: 'Evidence-chunk overlap precision',
          icon: Target,
        },
        {
          label: 'Citation recall',
          value: percentage(retrievalAggregate.citation_recall),
          description: 'Relevant evidence coverage',
          icon: Activity,
        },
        {
          label: 'Average latency',
          value: milliseconds(retrievalAggregate.average_latency_ms),
          description: 'Retrieval evaluation average',
          icon: Clock3,
        },
      ]
    : []

  const generationMetrics: MetricCard[] = generationAggregate
    ? [
        {
          label: 'Token F1',
          value: percentage(generationAggregate.reference_token_f1),
          description: 'Generated answer overlap with reference',
          icon: Target,
        },
        {
          label: 'Gemini answers',
          value: countValue(generationAggregate.gemini_answers),
          description: 'Answers generated by Gemini',
          icon: Sparkles,
        },
        {
          label: 'Extractive fallbacks',
          value: countValue(generationAggregate.extractive_fallbacks),
          description: 'Answers supplied by extractive fallback',
          icon: FileCheck2,
        },
        {
          label: 'Model abstentions',
          value: countValue(generationAggregate.model_abstentions),
          description: 'Questions declined by the model',
          icon: ShieldCheck,
        },
        {
          label: 'Abstention accuracy',
          value: percentage(generationAggregate.abstention_accuracy),
          description: 'Correct generation abstention decisions',
          icon: CheckCircle2,
        },
        {
          label: 'Citation precision',
          value: percentage(generationAggregate.citation_precision),
          description: 'Generated citation precision',
          icon: Target,
        },
        {
          label: 'Citation recall',
          value: percentage(generationAggregate.citation_recall),
          description: 'Generated citation coverage',
          icon: Activity,
        },
        {
          label: 'Retrieval latency',
          value: milliseconds(
            generationAggregate.average_retrieval_latency_ms,
          ),
          description: 'Average retrieval time',
          icon: Clock3,
        },
        {
          label: 'Generation latency',
          value: milliseconds(
            generationAggregate.average_generation_latency_ms,
          ),
          description: 'Average generation time',
          icon: BrainCircuit,
        },
      ]
    : []

  const qualityMetrics: MetricCard[] = qualityAggregate
    ? [
        {
          label: 'Groundedness',
          value: percentage(qualityAggregate.groundedness),
          description: 'Claims supported by document evidence',
          icon: ShieldCheck,
        },
        {
          label: 'Completeness',
          value: percentage(qualityAggregate.completeness),
          description: 'Coverage of expected answer content',
          icon: CheckCircle2,
        },
        {
          label: 'Citation support',
          value: percentage(qualityAggregate.citation_support),
          description: 'Support provided by cited evidence',
          icon: Target,
        },
        {
          label: 'Unsupported claim ratio',
          value: percentage(qualityAggregate.unsupported_claim_ratio),
          description: 'Proportion of unsupported claims',
          icon: Gauge,
        },
        {
          label: 'Evaluated answers',
          value: countValue(qualityAggregate.evaluated_answers),
          description: 'Answers assessed by the quality judge',
          icon: FileCheck2,
        },
        {
          label: 'Evaluation errors',
          value: countValue(qualityAggregate.evaluation_errors),
          description: 'Quality evaluation failures',
          icon: Activity,
        },
      ]
    : []

  const totalQuestions =
    retrievalAggregate?.total_questions ??
    generationAggregate?.total_questions

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <header>
        <p className="eyebrow">Analytics</p>

        <h2 className="mt-1 text-3xl font-semibold">
          Research performance
        </h2>

        <p className="mt-1 text-sm text-t2">
          Measured document statistics, retrieval performance,
          generation evaluation, and answer quality.
        </p>
      </header>

      {error && (
        <section className="surface border border-rose-400/30 p-4">
          <p className="text-sm text-rose-400">
            Analytics loading error: {error}
          </p>
        </section>
      )}

      {/* Document overview */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <section className="surface p-5">
          <FileCheck2 size={19} className="text-evidence" />
          <p className="mt-4 text-sm text-t2">Total documents</p>
          <p className="mt-1 font-mono text-3xl font-semibold">
            {loading ? '—' : documents.length}
          </p>
          <p className="mt-1 text-xs text-t3">
            Actual indexed library count
          </p>
        </section>

        <section className="surface p-5">
          <CheckCircle2 size={19} className="text-evidence" />
          <p className="mt-4 text-sm text-t2">Ready documents</p>
          <p className="mt-1 font-mono text-3xl font-semibold">
            {loading ? '—' : readyDocuments}
          </p>
          <p className="mt-1 text-xs text-t3">
            Successfully processed
          </p>
        </section>

        <section className="surface p-5">
          <Target size={19} className="text-evidence" />
          <p className="mt-4 text-sm text-t2">Evaluation questions</p>
          <p className="mt-1 font-mono text-3xl font-semibold">
            {loading ? '—' : countValue(totalQuestions)}
          </p>
          <p className="mt-1 text-xs text-t3">
            Latest available evaluation
          </p>
        </section>

        <section className="surface p-5">
          <Activity size={19} className="text-evidence" />
          <p className="mt-4 text-sm text-t2">Failed documents</p>
          <p className="mt-1 font-mono text-3xl font-semibold">
            {loading ? '—' : failedDocuments}
          </p>
          <p className="mt-1 text-xs text-t3">
            Processing failures
          </p>
        </section>
      </div>

      {/* Retrieval evaluation */}
      <section className="surface p-5">
        <ReportHeader
          title="01 · Retrieval performance"
          description="Ranking, evidence selection, and retrieval quality."
          status={statuses?.retrieval ?? (
            retrievalAggregate ? 'available' : undefined
          )}
        />

        {loading ? (
          <p className="mt-8 text-center text-sm text-t2">
            Loading retrieval results...
          </p>
        ) : retrievalAggregate ? (
          <>
            <div className="mt-3 text-xs text-t3">
              {(
                retrievalReport?.evaluation_type ??
                latestRun?.evaluation_type ??
                'retrieval evaluation'
              ).replace(/_/g, ' ')}
              {' · Top K: '}
              {retrievalReport?.top_k ?? latestRun?.top_k ?? 5}
              {' · '}
              {formatDate(
                retrievalReport?.run_at ?? latestRun?.run_at,
              )}
            </div>

            <MetricGrid metrics={retrievalMetrics} />

            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <div className="rounded-ctl bg-panel p-4">
                <p className="text-sm text-t2">Answerable questions</p>
                <p className="mt-1 font-mono text-xl">
                  {countValue(retrievalAggregate.answerable_questions)}
                </p>
              </div>

              <div className="rounded-ctl bg-panel p-4">
                <p className="text-sm text-t2">Unanswerable questions</p>
                <p className="mt-1 font-mono text-xl">
                  {countValue(retrievalAggregate.unanswerable_questions)}
                </p>
              </div>
            </div>

            <div className="mt-5 rounded-ctl border border-line p-4">
              <p className="text-sm font-medium">
                Retrieval evaluation scope
              </p>
              <p className="mt-2 text-sm text-t2">
                These metrics evaluate retrieval and evidence selection.
                Citation precision and recall here measure evidence-chunk
                overlap; they do not independently establish the
                correctness of generated-answer citations.
              </p>

              {latestRun?.notes?.length ? (
                <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-t3">
                  {latestRun.notes.map((note, index) => (
                    <li key={index}>{note}</li>
                  ))}
                </ul>
              ) : null}
            </div>
          </>
        ) : (
          <EmptyReport
            title="No retrieval report available"
            description="Run the retrieval evaluation suite to populate ranking and evidence-selection metrics."
          />
        )}
      </section>

      {/* Generation evaluation */}
      <section className="surface p-5">
        <ReportHeader
          title="02 · Generation performance"
          description="Gemini answer generation, reference similarity, and generation behavior."
          status={statuses?.generation}
        />

        {loading ? (
          <p className="mt-8 text-center text-sm text-t2">
            Loading generation results...
          </p>
        ) : generationAggregate ? (
          <>
            <div className="mt-3 text-xs text-t3">
              {generationReport?.evaluation_type?.replace(/_/g, ' ') ??
                'Generation evaluation'}
              {' · '}
              {formatDate(generationReport?.run_at)}
            </div>

            <MetricGrid metrics={generationMetrics} />

            <div className="mt-5 rounded-ctl border border-line p-4">
              <p className="text-sm font-medium">
                Generation evaluation scope
              </p>
              <p className="mt-2 text-sm text-t2">
                Token F1 measures overlap with reference answers.
                Gemini answers, extractive fallbacks, and model
                abstentions are shown separately so that answer
                generation behavior is not confused with retrieval
                performance.
              </p>
            </div>
          </>
        ) : (
          <EmptyReport
            title="No generation report available"
            description="Run the Gemini generation evaluation suite to populate answer-generation metrics."
          />
        )}
      </section>

      {/* Answer quality evaluation */}
      <section className="surface p-5">
        <ReportHeader
          title="03 · Answer quality"
          description="Independent evaluation of groundedness, completeness, and citation support."
          status={statuses?.quality}
        />

        {loading ? (
          <p className="mt-8 text-center text-sm text-t2">
            Loading answer-quality results...
          </p>
        ) : qualityAggregate ? (
          <>
            <div className="mt-3 text-xs text-t3">
              {qualityReport?.evaluation_type?.replace(/_/g, ' ') ??
                'Quality evaluation'}
              {' · '}
              {formatDate(qualityReport?.run_at)}
            </div>

            <MetricGrid metrics={qualityMetrics} />

            <div className="mt-5 grid gap-3 sm:grid-cols-3">
              <div className="rounded-ctl bg-panel p-4">
                <p className="text-sm text-t2">Correct abstentions</p>
                <p className="mt-1 font-mono text-xl">
                  {countValue(qualityAggregate.correct_abstentions)}
                </p>
              </div>

              <div className="rounded-ctl bg-panel p-4">
                <p className="text-sm text-t2">Failed abstentions</p>
                <p className="mt-1 font-mono text-xl">
                  {countValue(qualityAggregate.failed_abstentions)}
                </p>
              </div>

              <div className="rounded-ctl bg-panel p-4">
                <p className="text-sm text-t2">
                  Missing evidence
                </p>
                <p className="mt-1 font-mono text-xl">
                  {countValue(qualityAggregate.missing_evidence)}
                </p>
              </div>
            </div>

            <div className="mt-5 rounded-ctl border border-line p-4">
              <p className="text-sm font-medium">
                Quality evaluation scope
              </p>
              <p className="mt-2 text-sm text-t2">
                These scores come from the independent quality evaluator.
                Citation support may be unavailable when the cited
                evidence cannot be verified in the evaluation evidence.
                The unsupported-claim ratio is a measure of unsupported
                content, so lower values are preferable.
              </p>

              {typeof qualityAggregate.citation_scores_not_verifiable ===
                'number' &&
                qualityAggregate.citation_scores_not_verifiable > 0 && (
                  <p className="mt-2 text-xs text-t3">
                    Citation scores not verifiable:{' '}
                    {qualityAggregate.citation_scores_not_verifiable}
                  </p>
                )}
            </div>
          </>
        ) : (
          <EmptyReport
            title="No answer-quality report available"
            description="Run the independent quality evaluation suite to populate groundedness, completeness, and citation-support metrics."
          />
        )}
      </section>

      {/* Query activity and evaluation history */}
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="surface p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-semibold">Query activity</h3>
              <p className="mt-1 text-xs text-t3">
                Actual queries recorded over the last 7 days
              </p>
            </div>

            <span className="rounded-full border border-line px-3 py-1 text-xs text-evidence">
              {queryActivity?.measured ? 'LIVE DATA' : 'NO DATA'}
            </span>
          </div>

          {loading ? (
            <p className="mt-8 text-center text-sm text-t2">
              Loading query activity...
            </p>
          ) : queryActivity?.measured && queryActivity.activity.length > 0 ? (
            <>
              <div className="mt-5 grid grid-cols-2 gap-3">
                <div className="rounded-ctl bg-panel p-3">
                  <p className="text-xs text-t3">Total queries</p>
                  <p className="mt-1 font-mono text-2xl font-semibold">
                    {queryActivity.total_queries}
                  </p>
                </div>

                <div className="rounded-ctl bg-panel p-3">
                  <p className="text-xs text-t3">Period</p>
                  <p className="mt-1 font-mono text-2xl font-semibold">
                    {queryActivity.days} days
                  </p>
                </div>
              </div>

              <div className="mt-8 flex h-44 items-end gap-3">
                {queryActivity.activity.map((day) => {
                  const maxQueries = Math.max(
                    1,
                    ...queryActivity.activity.map((item) => item.queries),
                  )

                  const height =
                    day.queries > 0
                      ? Math.max(8, (day.queries / maxQueries) * 100)
                      : 0

                  return (
                    <div
                      key={day.date}
                      className="flex h-full flex-1 flex-col justify-end"
                    >
                      <div
                        className="rounded-t bg-thread opacity-80"
                        style={{ height: `${height}%` }}
                        title={`${day.queries} queries | ${day.average_latency_ms.toFixed(2)} ms average latency`}
                      />

                      <span className="mt-2 text-center font-mono text-[10px] text-t3">
                        {new Date(`${day.date}T00:00:00`).toLocaleDateString(
                          undefined,
                          { weekday: 'short' },
                        )}
                      </span>
                    </div>
                  )
                })}
              </div>

              <div className="mt-4 space-y-2">
                {queryActivity.activity
                  .filter((day) => day.queries > 0)
                  .map((day) => (
                    <div
                      key={day.date}
                      className="flex items-center justify-between gap-3 border-t border-line pt-3 text-xs"
                    >
                      <span className="text-t2">{day.date}</span>

                      <span className="font-mono">
                        {day.queries} queries
                      </span>

                      <span className="text-t3">
                        {day.average_latency_ms.toFixed(2)} ms
                      </span>
                    </div>
                  ))}
              </div>
            </>
          ) : (
            <div className="mt-8 rounded-ctl border border-dashed border-line p-8 text-center">
              <Activity size={25} className="mx-auto text-t3" />

              <p className="mt-3 font-medium">
                No query activity yet
              </p>

              <p className="mt-1 text-sm text-t2">
                Ask questions about your documents to start recording real query activity.
              </p>
            </div>
          )}
        </section>


        <section className="surface p-5">
          <h3 className="font-semibold">
            Evaluation history
          </h3>

          {loading ? (
            <p className="mt-8 text-center text-sm text-t2">
              Loading evaluation history...
            </p>
          ) : latestRun ? (
            <div className="mt-6 rounded-ctl border border-line p-4">
              <div className="flex items-center justify-between gap-3">
                <p className="font-medium">
                  Retrieval evaluation
                </p>
                <span className="text-xs text-evidence">
                  VERIFIED REPORT
                </span>
              </div>

              <p className="mt-2 text-sm text-t2">
                {formatDate(latestRun.run_at)}
              </p>

              <div className="mt-4 grid grid-cols-2 gap-3">
                <div>
                  <p className="text-xs text-t3">Questions</p>
                  <p className="mt-1 font-mono text-xl">
                    {latestRun.total_questions}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-t3">Recall@5</p>
                  <p className="mt-1 font-mono text-xl">
                    {percentage(latestRun.aggregate.recall_at_k)}
                  </p>
                </div>
              </div>
            </div>
          ) : (
            <div className="mt-8 grid place-items-center rounded-ctl border border-dashed border-line p-12 text-center">
              <Target size={26} className="text-t3" />
              <p className="mt-3 font-medium">
                No retrieval history
              </p>
              <p className="mt-1 text-sm text-t2">
                No measured retrieval evaluation run is available yet.
              </p>
            </div>
          )}

          {evaluation?.note && (
            <p className="mt-3 text-xs text-t3">
              {evaluation.note}
            </p>
          )}
        </section>
      </div>
    </div>
  )
}
