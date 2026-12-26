
import { useEffect, useRef, useState } from "react";
import { getDocument, GlobalWorkerOptions } from "pdfjs-dist";
import workerSrc from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { documindApi } from "../services/api/client";

GlobalWorkerOptions.workerSrc = workerSrc;

export interface PdfTextBlock {
  text: string;
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

interface PdfViewerProps {
  documentId: string;
  pageNumber: number;
  textBlocks: PdfTextBlock[];
  // Rectangles are in PDF points, measured from the page's top left.
  highlightText?: string;
  highlightRectangles?: PdfTextBlock[];
}

export default function PdfViewer({
  documentId,
  pageNumber,
  highlightRectangles,
}: PdfViewerProps) {
  const [scale, setScale] = useState(1);
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const [pageSize, setPageSize] = useState({
    width: 0,
    height: 0,
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let cancelRender: (() => void) | null = null;

    async function renderPdf() {
      try {
        setLoading(true);
        setError(null);
        setPageSize({ width: 0, height: 0 });

        const canvas = canvasRef.current;
        const container = containerRef.current;

        if (!canvas || !container) {
          setLoading(false);
          return;
        }

        const loadingTask = getDocument({
          url: documindApi.getPdfUrl(documentId),
        });

        const pdf = await loadingTask.promise;

        if (cancelled) {
          await loadingTask.destroy();
          return;
        }

        if (pageNumber < 1 || pageNumber > pdf.numPages) {
          throw new Error("The requested PDF page does not exist.");
        }

        const page = await pdf.getPage(pageNumber);

        if (cancelled) return;

        const baseViewport = page.getViewport({ scale: 1 });

        const availableWidth = Math.max(
          280,
          container.clientWidth - 24,
        );

        const scale = availableWidth / baseViewport.width;
        const viewport = page.getViewport({ scale });

        const pixelRatio = window.devicePixelRatio || 1;
        const context = canvas.getContext("2d");

        if (!context) {
          throw new Error("Could not initialize the PDF canvas.");
        }

        canvas.width = Math.floor(viewport.width * pixelRatio);
        canvas.height = Math.floor(viewport.height * pixelRatio);

        canvas.style.width = `${viewport.width}px`;
        canvas.style.height = `${viewport.height}px`;

        setScale(scale);
        setPageSize({
          width: viewport.width,
          height: viewport.height,
        });

        context.setTransform(
          pixelRatio,
          0,
          0,
          pixelRatio,
          0,
          0,
        );

        const task = page.render({
          canvas,
          canvasContext: context,
          viewport,
        });

        cancelRender = () => task.cancel();

        await task.promise;

        if (!cancelled) {
          setLoading(false);
        }
      } catch (err) {
        if (cancelled) return;

        console.error("PDF rendering failed:", err);

        setError(
          err instanceof Error
            ? err.message
            : "Unable to render this PDF.",
        );

        setLoading(false);
      }
    }

    void renderPdf();

    return () => {
      cancelled = true;
      cancelRender?.();
    };
  }, [documentId, pageNumber]);

  return (
    <div
      ref={containerRef}
      className="relative w-full overflow-auto rounded-xl"
      style={{
        minHeight: 360,
        background: "#111827",
      }}
    >
      {loading && !error && (
        <div className="absolute inset-0 z-20 flex items-center justify-center">
          <div className="rounded-lg border border-slate-700 bg-slate-900/90 px-4 py-3 text-sm text-slate-300">
            Rendering PDF page {pageNumber}...
          </div>
        </div>
      )}

      {error ? (
        <div className="flex min-h-[360px] items-center justify-center p-6 text-center">
          <div>
            <p className="text-sm font-medium text-rose-400">
              PDF could not be displayed
            </p>

            <p className="mt-2 text-xs text-slate-400">
              {error}
            </p>
          </div>
        </div>
      ) : (
        <div className="flex justify-center p-3">
          <div
            className="relative shrink-0 bg-white shadow-2xl"
            style={{
              width: pageSize.width || "100%",
              height: pageSize.height || "auto",
            }}
          >
            <canvas
              ref={canvasRef}
              className="block"
              aria-label={`PDF page ${pageNumber}`}
            />
            {!loading && highlightRectangles?.map((r, i) => (
              <div
                key={i}
                className="pointer-events-none absolute"
                style={{
                  left: r.x0 * scale,
                  top: r.y0 * scale,
                  width: (r.x1 - r.x0) * scale,
                  height: (r.y1 - r.y0) * scale,
                  background: "rgba(250, 204, 21, 0.35)",
                }}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}