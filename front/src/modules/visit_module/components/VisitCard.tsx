// src/modules/visit_module/components/VisitTimeline.tsx


import type { RequestVisit } from "../interface/visit.types";

export default function VisitCard({ visit }: { visit: RequestVisit }) {
     return (
          <>
               <div className="vsc-row">
                    <p className="m-0 fs-12 color-primary w-100 d-flex justify-content-between">
                         <span>شماره درخواست: {visit.id}</span>
                         <span className={`fs-11 status_visit status ${visit.status}`}>
                              {visit.status_display}
                         </span>
                    </p>
               </div>
               <div className="vsc-row color-primary fs-12">
                    <strong className="text-break">{visit.visit.title}</strong>
               </div>
               <div className="vsc-row color-primary fs-12">
                    <span>تاریخ بازدید:</span>
                    <span className="fs-11">{visit.visit.date ? new Date(visit.visit.date).toLocaleString("fa-IR", { timeZone:"Asia/Tehran", weekday:"long", year:"numeric", month:"long", day:"numeric", hour:"2-digit", minute:"2-digit" }) : "—"}</span>
               </div>
               <div className="vsc-row color-primary fs-12">
                    <span>تعداد بازدید کننده:</span>
                    <span className="fs-11">{visit.have_companion ? "۲ نفر (شما و یک همراه)" : "۱ نفر"}</span>
               </div>
          </>
     );
}