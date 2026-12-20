import { useEffect, useRef, useState } from "react";
import { BsChevronLeft, BsChevronRight, BsDashLg, BsPlusLg } from "react-icons/bs";
import { Document, Page, pdfjs } from "react-pdf";
import workerUrl from "react-pdf/node_modules/pdfjs-dist/build/pdf.worker.min.mjs?url";
import "react-pdf/dist/Page/TextLayer.css";
import "react-pdf/dist/Page/AnnotationLayer.css";

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl;

const MIN_ZOOM = 1;
const MAX_ZOOM = 2.5;
const ZOOM_STEP = 0.25;
const number = new Intl.NumberFormat("fa-IR");
const percent = new Intl.NumberFormat("fa-IR", { style: "percent", maximumFractionDigits: 0 });
const options = { isEvalSupported: false };

export default function GuidePdfViewer({ url }: { url: string }) {
     const viewport = useRef<HTMLDivElement>(null);
     const [width, setWidth] = useState(0);
     const [pages, setPages] = useState(0);
     const [page, setPage] = useState(1);
     const [zoom, setZoom] = useState(MIN_ZOOM);

     useEffect(() => {
          const element = viewport.current;
          if (!element) return;
          const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)));
          observer.observe(element);
          return () => observer.disconnect();
     }, []);

     const changePage = (next: number) => {
          setPage(next);
          viewport.current?.scrollTo({ top: 0, left: 0 });
     };

     return (
          <section className="guide-pdf" aria-label="نمایش فایل راهنما">
               <div className="guide-pdf__toolbar">
                    {pages > 1 ? (
                         <div className="guide-pdf__controls" role="group" aria-label="صفحه‌های سند">
                              <button type="button" aria-label="صفحه قبل" disabled={page === 1}
                                   onClick={() => changePage(page - 1)}><BsChevronRight aria-hidden="true" /></button>
                              <span aria-live="polite">{number.format(page)} از {number.format(pages)}</span>
                              <button type="button" aria-label="صفحه بعد" disabled={page === pages}
                                   onClick={() => changePage(page + 1)}><BsChevronLeft aria-hidden="true" /></button>
                         </div>
                    ) : <span className="guide-pdf__label">قوانین و امتیازها</span>}
                    <div className="guide-pdf__controls" role="group" aria-label="بزرگ‌نمایی سند">
                         <button type="button" aria-label="کوچک‌نمایی" disabled={!pages || zoom <= MIN_ZOOM}
                              onClick={() => setZoom(value => Math.max(MIN_ZOOM, value - ZOOM_STEP))}>
                              <BsDashLg aria-hidden="true" />
                         </button>
                         <button type="button" className="guide-pdf__zoom-value" aria-label="تطبیق با عرض نمایشگر"
                              title="تطبیق با عرض نمایشگر" disabled={!pages || zoom === MIN_ZOOM}
                              onClick={() => setZoom(MIN_ZOOM)}>{percent.format(zoom)}</button>
                         <button type="button" aria-label="بزرگ‌نمایی" disabled={!pages || zoom >= MAX_ZOOM}
                              onClick={() => setZoom(value => Math.min(MAX_ZOOM, value + ZOOM_STEP))}>
                              <BsPlusLg aria-hidden="true" />
                         </button>
                    </div>
               </div>
               <div className="guide-pdf__viewport" ref={viewport} dir="ltr">
                    <Document file={url} options={options} onLoadSuccess={({ numPages }) => setPages(numPages)}
                         loading={<p className="guide-pdf__message" dir="rtl" role="status">در حال بارگذاری راهنما…</p>}
                         error={<p className="guide-pdf__message" dir="rtl" role="alert">نمایش فایل ممکن نشد. از دکمهٔ «باز کردن PDF» استفاده کنید.</p>}>
                         {width > 0 && <Page pageNumber={page}
                              width={Math.max(1, Math.min(780, width) - 16)} scale={zoom}
                              loading={<p className="guide-pdf__message" dir="rtl" role="status">در حال نمایش صفحه…</p>}
                              error={<p className="guide-pdf__message" dir="rtl" role="alert">این صفحه بارگذاری نشد.</p>} />}
                    </Document>
               </div>
          </section>
     );
}
