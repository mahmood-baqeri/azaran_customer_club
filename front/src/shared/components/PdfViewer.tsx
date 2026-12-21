import { useEffect, useRef, useState } from "react";
import { BsDashLg, BsDownload, BsPlusLg } from "react-icons/bs";

// @ts-expect-error The nested PDF.js distribution does not type this entry.
import { getDocument } from "react-pdf/node_modules/pdfjs-dist/legacy/build/pdf.mjs";
// @ts-expect-error The nested PDF.js distribution does not type this worker entry.
import * as worker from "react-pdf/node_modules/pdfjs-dist/legacy/build/pdf.worker.min.mjs";
import type { PDFDocumentProxy } from "pdfjs-dist";
import "../styles/pdf-viewer.css";

Object.assign(globalThis, { pdfjsWorker: worker });

function PdfPage({ document, pageNumber, width }: {
     document: PDFDocumentProxy; pageNumber: number; width: number;
}) {
     const canvas = useRef<HTMLCanvasElement>(null);

     useEffect(() => {
          let cancelled = false;
          let task: ReturnType<Awaited<ReturnType<PDFDocumentProxy["getPage"]>>["render"]> | undefined;
          document.getPage(pageNumber).then(page => {
               const element = canvas.current;
               if (!element || cancelled) return;
               const viewport = page.getViewport({ scale: width / page.getViewport({ scale: 1 }).width });
               const density = Math.min(window.devicePixelRatio || 1, 2);
               element.width = Math.ceil(viewport.width * density);
               element.height = Math.ceil(viewport.height * density);
               element.style.width = `${viewport.width}px`;
               element.style.height = `${viewport.height}px`;
               const context = element.getContext("2d");
               if (!context) return;
               task = page.render({ canvasContext: context, viewport, transform: [density, 0, 0, density, 0, 0] });
               return task.promise;
          }).catch(error => {
               if (!cancelled) console.error("PDF page rendering failed", error);
          });
          return () => { cancelled = true; task?.cancel(); };
     }, [document, pageNumber, width]);

     return <canvas className="pdf-viewer__page" ref={canvas} aria-label={`صفحهٔ ${pageNumber}`} />;
}

const percent = new Intl.NumberFormat("fa-IR", { style: "percent", maximumFractionDigits: 0 });

export default function PdfViewer({ src, label = "سند PDF", downloadName }: { src: string; label?: string; downloadName?: string }) {
     const [zoom, setZoom] = useState(1);
     const viewport = useRef<HTMLDivElement>(null);
     const [width, setWidth] = useState(0);
     const [loaded, setLoaded] = useState<{ src: string; document: PDFDocumentProxy }>();
     const [failedSrc, setFailedSrc] = useState<string>();
     const document = loaded?.src === src ? loaded.document : undefined;

     useEffect(() => {
          const controller = new AbortController();
          let loading: { destroy: () => Promise<void> } | undefined;
          async function load() {
               try {
                    const response = await fetch(src, { signal: controller.signal });
                    if (!response.ok || response.status === 204) throw new Error(`PDF HTTP ${response.status}`);
                    const data = response.headers.get("content-type")?.includes("application/json")
                         ? Uint8Array.from(atob((await response.json()).pdf), character => character.charCodeAt(0))
                         : await response.arrayBuffer();
                    if (controller.signal.aborted) return;
                    const task = getDocument({ data, isEvalSupported: false });
                    loading = task;
                    const document: PDFDocumentProxy = await task.promise;
                    if (!controller.signal.aborted) setLoaded({ src, document });
               } catch (error) {
                    if (!controller.signal.aborted) {
                         console.error("PDF document loading failed", error);
                         setFailedSrc(src);
                    }
               }
          }
          void load();
          return () => { controller.abort(); void loading?.destroy().catch(() => undefined); };
     }, [src]);
     const pageWidth = Math.max(1, Math.floor((width - 16) * zoom));

     useEffect(() => {
          const element = viewport.current;
          if (!element) return;
          const measure = () => setWidth(element.clientWidth);
          const observer = new ResizeObserver(measure);
          observer.observe(element);
          measure();
          return () => observer.disconnect();
     }, []);

     const download = async () => {
          if (!document || !downloadName) return;
          const bytes = await document.getData();
          const url = URL.createObjectURL(new Blob([new Uint8Array(bytes)], { type: "application/pdf" }));
          const link = window.document.createElement("a");
          link.href = url;
          link.download = downloadName;
          window.document.body.append(link);
          link.click();
          link.remove();
          window.setTimeout(() => URL.revokeObjectURL(url), 1000);
     };

     return (
          <section className="pdf-viewer" aria-label={label}>
               <div className="pdf-viewer__toolbar">
                    <span className="pdf-viewer__label">{label}</span>
                    <div className="pdf-viewer__controls" role="group" aria-label="بزرگ‌نمایی سند">
                         <button type="button" aria-label="کوچک‌نمایی" disabled={zoom === 1}
                              onClick={() => setZoom(value => value - 0.25)}><BsDashLg aria-hidden="true" /></button>
                         <button type="button" className="pdf-viewer__zoom-value" aria-label="تطبیق با عرض نمایشگر"
                              disabled={zoom === 1} onClick={() => setZoom(1)}>{percent.format(zoom)}</button>
                         <button type="button" aria-label="بزرگ‌نمایی" disabled={zoom === 2.5}
                              onClick={() => setZoom(value => value + 0.25)}><BsPlusLg aria-hidden="true" /></button>
                         {downloadName && (
                              <button type="button" className="pdf-viewer__download" aria-label="دانلود PDF" title="دانلود PDF"
                                   disabled={!document} onClick={() => void download()}>
                                   <BsDownload aria-hidden="true" />
                              </button>
                         )}
                    </div>
               </div>
               <div className="pdf-viewer__viewport" dir="ltr" ref={viewport} tabIndex={0} role="region" aria-label="صفحات سند">
                    {document ? (
                         width > 16 && Array.from({ length: document.numPages }, (_, index) => (
                              <PdfPage key={index + 1} document={document} pageNumber={index + 1} width={pageWidth} />
                         ))
                    ) : failedSrc === src ? (
                         <p className="pdf-viewer__message" dir="rtl" role="alert">بارگذاری سند انجام نشد.</p>
                    ) : (
                         <p className="pdf-viewer__message" dir="rtl" role="status">در حال بارگذاری سند…</p>
                    )}
               </div>
          </section>
     );
}
