import { useEffect, useMemo, useState } from "react";
import Header from "../../../app/layouts/header";
import { DOMAIN } from "../../../shared/constants/env";
import { useReview } from "../hooks/use-review";
import { SurveyEndState } from "../components/SurveyEndState";
import { SurveyLoadState } from "../components/SurveyLoadState";
import { SurveyRewardModal, type SurveyReward } from "../components/SurveyRewardModal";
import { reviewRepository } from "../repository/review.repository";
import type { SurveyAnswer, SurveyQuestion } from "../interface/review.types";
import "../../../shared/styles/review.css";

const faces = [
     { value: "very_little", color: "#ce646b", mouth: "M8 16 Q12 11 16 16" },
     { value: "little", color: "#e59191", mouth: "M8 16 Q12 12 16 16" },
     { value: "average", color: "#d6a900", mouth: "M9 15h6" },
     { value: "a_lot", color: "#65aa82", mouth: "M8 14 Q12 18 16 14" },
     { value: "very_much", color: "#38865e", mouth: "M8 13h8 Q12 20 8 13" },
     { value: "unknown", color: "#657792", mouth: "" },
];

function Face({ index, selected }: { index: number; selected: boolean }) {
     const face = faces[index];
     return <svg viewBox="0 0 24 24" aria-hidden="true" className="survey-face"
          style={{ color: selected ? face.color : "#9daec1" }} fill="none" stroke="currentColor"
          strokeWidth="1.25" strokeLinecap="round" strokeLinejoin="round">
          {index === 5 ? <path d="M8 8a4 4 0 1 1 6 3.5Q12 12 12 15M12 19h.1" /> : <>
               <circle cx="12" cy="12" r="10.5" fill={selected ? "currentColor" : "none"} />
               <g stroke={selected ? "#fff" : "currentColor"}>
                    {index === 0 || index === 4 ? <path d="M7 10q2 -3 4 0M13 10q2 -3 4 0" /> :
                         <><circle cx="9" cy="10" r="1" /><circle cx="15" cy="10" r="1" /></>}
                    <path d={face.mouth} />
               </g>
          </>}
     </svg>;
}

function visible(questions: SurveyQuestion[], answers: Record<number, SurveyAnswer>) {
     return questions.filter(q => !q.depends_on || answers[q.depends_on]?.answer === q.condition_value);
}
function imageUrl(url: string) { return new URL(url, DOMAIN).href; }
function fa(n: number) { return n.toLocaleString("fa-IR"); }
function daysUntil(date: string | null) {
     if (!date) return null;
     const timestamp = Date.parse(date);
     return Number.isFinite(timestamp) ? Math.max(1, Math.ceil((timestamp - Date.now()) / 86400000)) : null;
}

export default function ReviewScreen() {
     const { survey, loading, error, refresh } = useReview();
     const [answers, setAnswers] = useState<Record<number, SurveyAnswer>>({});
     const [feedback, setFeedback] = useState<Record<string, string>>({});
     const [busy, setBusy] = useState(false);
     const [message, setMessage] = useState("");
     const [reward, setReward] = useState<SurveyReward | null>(null);
     const [clock, setClock] = useState(Date.now());
     useEffect(() => {
          const timer = window.setInterval(() => setClock(Date.now()), 60000);
          return () => window.clearInterval(timer);
     }, []);
     useEffect(() => {
          if (survey?.next_available_at && clock >= Date.parse(survey.next_available_at)) void refresh();
     }, [clock, survey?.next_available_at, refresh]);
     const questions = useMemo(() => visible(survey?.questions ?? [], answers), [survey, answers]);
     const current = survey?.topics.find(t => t.id === survey.current);
     const done = survey?.topics.filter(t => t.done).length ?? 0;
     const daysLeft = daysUntil(survey?.next_available_at ?? null);
     const complete = questions.every(q => {
          const a = answers[q.id];
          return !!a?.answer?.trim() && !(q.kind === "rating" &&
               ["very_little", "little"].includes(a.answer) && !a.explanation?.trim());
     });
     const update = (id: number, patch: Partial<SurveyAnswer>) => {
          setMessage("");
          setAnswers(prev => {
               const next = { ...prev, [id]: { ...(prev[id] ?? { question_id: id, answer: "" }), ...patch } };
               if (patch.answer && !["very_little", "little"].includes(patch.answer)) next[id].explanation = "";
               return next;
          });
     };
     async function submit() {
          if (!current || !survey?.available || busy || !complete) return;
          setBusy(true); setMessage("");
          try {
               const result = await reviewRepository.submit(current.id, questions.map(q => answers[q.id]), feedback);
               const next = survey.topics.find(t => !t.done && t.id !== current.id);
               setReward({ points: result.points, completed: done + 1, total: survey.topics.length,
                    nextTitle: next?.title ?? null, nextAvailableAt: result.next_available_at ?? null });
               setAnswers({}); setFeedback({}); await refresh();
               window.scrollTo({ top: 0, behavior: "smooth" });
          } catch (e) { setMessage(e instanceof Error ? e.message : "ثبت پاسخ‌ها انجام نشد."); }
          finally { setBusy(false); }
     }
     return <>
          <Header title="نظرسنجی باشگاه آذر" showBack showLogo={false} />
          <main className="survey-page" dir="rtl">
               {(loading || error) && <SurveyLoadState loading={loading} message={error}
                    onRetry={() => void refresh()} />}

               {survey && !loading && !error &&
                    <>
                         {survey.available && current && <>
                         <div className="survey-stats">
                              <span><b>{fa(done)}</b> موضوع پاسخ داده شده</span>
                              <span><b>{fa(survey.topics.length - done)}</b> موضوع باقی مانده</span>
                         </div>
                         <div className="survey-track" role="progressbar" aria-label="موضوع‌های تکمیل شده"
                              aria-valuenow={done} aria-valuemax={survey.topics.length} aria-valuemin={0}>
                              {survey.topics.map(t => <i key={t.id} className={t.done ? "done" : t.id === survey.current && survey.available ? "current" : ""} />)}
                         </div>
                         </>}
                         {survey.available && current ? <>
                              <div className="survey-hero">
                                   <div>
                                        <div className="survey-muted">موضوع {fa(done + 1)} از {fa(survey.topics.length)}</div>
                                        <h1>{current.title}</h1>
                                        {/* <span className="survey-chip">{fa(survey.points_per_question)} امتیاز برای هر سؤال</span> */}
                                   </div>
                                   {current.image && <img src={imageUrl(current.image)} alt="" />}
                              </div>

                              <p className="fs-14 m-0">از هر مورد چقدر رضایت دارید؟</p>

                              {questions.map((q, idx) =>
                                   <article className="survey-question" key={q.id}>
                                        <div className="survey-label">
                                             <small>{fa(idx + 1)}.</small>
                                             <strong className="fs-15">{q.question}</strong>
                                        </div>
                                        {q.kind === "rating" ?
                                             <div className="survey-ratings" role="group" aria-label={q.question}>
                                                  {faces.map((face, index) => {
                                                       const label = q.options.find(o => o.value === face.value)?.label ?? face.value;
                                                       const selected = answers[q.id]?.answer === face.value;
                                                       return <>
                                                            <button type="button" className={selected ? "selected" : ""} key={face.value}
                                                                 aria-pressed={selected} onClick={() => update(q.id, { answer: face.value })}>
                                                                 <Face index={index} selected={selected} />
                                                                 <span className="fs-10">{label}</span>
                                                            </button>
                                                       </>
                                                  })}
                                             </div>
                                             : q.kind === "choice"
                                                  ?
                                                  <div className="survey-choices">
                                                       {q.options.map(o => <button key={o.value} type="button" aria-pressed={answers[q.id]?.answer === o.value}
                                                            className={answers[q.id]?.answer === o.value ? "selected" : ""}
                                                            onClick={() => update(q.id, { answer: o.value })}>{o.label}</button>)}
                                                  </div>
                                                  :
                                                  <textarea aria-label={q.question} maxLength={500} value={answers[q.id]?.answer ?? ""} onChange={e => update(q.id, { answer: e.target.value })} placeholder="پاسخ خود را بنویسید" />
                                        }


                                        {q.kind === "rating" && ["very_little", "little"].includes(answers[q.id]?.answer) &&
                                             <label className="survey-reason">دلیل نارضایتی <span>*</span>
                                                  <textarea required maxLength={800} value={answers[q.id]?.explanation ?? ""} onChange={e => update(q.id, { explanation: e.target.value })} placeholder="دلیل نارضایتی‌تان را بنویسید" />
                                             </label>
                                        }
                                   </article>)
                              }

                              {survey.feedback_fields.map((label, index) =>
                                   <label className="survey-reason" key={index}>
                                        {label} (اختیاری)
                                        <textarea maxLength={800} value={feedback[String(index)] ?? ""} onChange={e => setFeedback(prev => ({ ...prev, [index]: e.target.value }))} />
                                   </label>)
                              }

                              {message && <p role="alert" className="survey-error">{message}</p>}

                              <p className="survey-muted" aria-live="polite">
                                   {!complete ? "به همه سؤال‌ها و توضیحات لازم پاسخ دهید." : "پاسخ‌ها آماده ثبت هستند."}
                              </p>

                              <button type="button" className="survey-submit" disabled={!complete || busy} onClick={() => void submit()}>
                                   {busy ? "در حال ثبت…" : "ثبت پاسخ‌ها"}
                              </button>

                         </> :
                              survey.current ?
                                   <div className="survey-wait" role="status">
                                        <img className="survey-wait-art" src="/assets/img/survey/waiting.png" alt="" />
                                        <h1>پاسخ‌ها ثبت شدند</h1>
                                        <p>{survey.last_completed_title
                                             ? `نظرسنجی «${survey.last_completed_title}» را تکمیل کردی.`
                                             : "موضوع قبلی با موفقیت ثبت شده است."}</p>
                                        {current && <div className="survey-next">
                                             <span>موضوع بعدی</span>
                                             <strong>{current.title}</strong>
                                             {daysLeft !== null && <small>{fa(daysLeft)} روز دیگر فعال می‌شود.</small>}
                                        </div>}
                                   </div> :
                                   <SurveyEndState completed={survey.topics.length > 0}
                                        onRefresh={() => void refresh()} />
                         }
                    </>
               }
          </main>
          {reward !== null && <SurveyRewardModal reward={reward} onClose={() => setReward(null)} />}
     </>
}
