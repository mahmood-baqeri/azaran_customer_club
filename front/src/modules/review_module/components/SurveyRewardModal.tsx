import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";

export interface SurveyReward {
     points: number;
     completed: number;
     total: number;
     nextTitle: string | null;
     nextAvailableAt: string | null;
}

function daysUntil(date: string | null): number | null {
     if (!date) return null;
     const time = Date.parse(date);
     return Number.isFinite(time) ? Math.max(1, Math.ceil((time - Date.now()) / 86400000)) : null;
}

export function SurveyRewardModal({ reward, onClose }: { reward: SurveyReward; onClose: () => void }) {
     const buttonRef = useRef<HTMLButtonElement>(null);
     const closeRef = useRef(onClose);
     closeRef.current = onClose;
     const next = Boolean(reward.nextTitle);
     const days = daysUntil(reward.nextAvailableAt);
     useEffect(() => {
          const previous = document.activeElement as HTMLElement | null;
          const overflow = document.body.style.overflow;
          document.body.style.overflow = "hidden";
          buttonRef.current?.focus();
          const onKey = (event: KeyboardEvent) => {
               if (event.key === "Escape") { event.preventDefault(); closeRef.current(); }
               if (event.key === "Tab") { event.preventDefault(); buttonRef.current?.focus(); }
          };
          document.addEventListener("keydown", onKey);
          return () => {
               document.removeEventListener("keydown", onKey);
               document.body.style.overflow = overflow;
               if (previous?.isConnected) previous.focus();
          };
     }, []);
     return createPortal(
          <div className="survey-reward-backdrop" dir="rtl">
               <div className={`survey-reward-dialog ${next ? "has-next" : "is-complete"}`}
                    role="dialog" aria-modal="true" aria-labelledby="survey-reward-heading" aria-describedby="survey-reward-description">
                    <div className="survey-reward-gem" aria-hidden="true">
                         <img src="/assets/img/survey/gem.png" alt="" />
                    </div>
                    <h2 id="survey-reward-heading">{reward.points.toLocaleString("fa-IR")} {next ? "آذرین" : "امتیاز"} گرفتی!</h2>
                    <p id="survey-reward-description">{next ? "پاسخ‌ها ثبت شدند." : "همه موضوعات نظرسنجی را تکمیل کردی."}</p>
                    {next && <>
                         <div className="survey-reward-stats">
                              <span><b>{reward.completed.toLocaleString("fa-IR")}</b> موضوع پاسخ داده شده</span>
                              <span><b>{(reward.total - reward.completed).toLocaleString("fa-IR")}</b> موضوع باقی مانده</span>
                         </div>
                         <div className="survey-reward-track" role="progressbar" aria-label="موضوع‌های تکمیل شده"
                              aria-valuemin={0} aria-valuemax={reward.total} aria-valuenow={reward.completed}>
                              {Array.from({ length: reward.total }, (_, index) =>
                                   <i key={index} className={index < reward.completed ? "done" : ""} />)}
                         </div>
                         <div className="survey-reward-next">
                              <span>موضوع بعدی</span>
                              <strong>{reward.nextTitle}</strong>
                              {days !== null && <span>{days.toLocaleString("fa-IR")} روز دیگر فعال می‌شود.</span>}
                         </div>
                    </>}
                    <button ref={buttonRef} type="button" className="survey-reward-close" onClick={onClose}>متوجه شدم</button>
               </div>
          </div>, document.body);
}
