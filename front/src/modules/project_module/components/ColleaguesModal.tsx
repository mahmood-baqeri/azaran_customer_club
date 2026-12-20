// src/modules/project_module/components/ColleaguesModal.tsx

import { useEffect, useState } from "react";
import axios from "axios";
import { useProjectDetail } from "../hooks/use-project-detail";
import { projectRepository } from "../repository/project.repository";
import { MyNotification } from "../../../shared/utils/notification";
import MobileNumberInput from "../../../shared/components/inputs/Mobile";
import NumberInput from "../../../shared/components/inputs/Number";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";
import GlobalModal from "../../../shared/components/GlobalModal";
import type { Project } from "../interface/project.types";

interface Props {
     isOpen: boolean;
     onClose: () => void;
     projectId: number;
     onProjectChange?: (project: Project) => void;
     onContinue?: (summary: { count: number; share: number }) => void;
}

/** استخراج پیام خطای انسانی از هر نوع خطای ناشناخته */
function extractErrorMessage(err: unknown, fallback: string): string {
     if (axios.isAxiosError(err)) {
          return err.response?.data?.message || err.message || fallback;
     }
     if (err instanceof Error) return err.message || fallback;
     if (typeof err === "object" && err !== null && "message" in err) {
          const m = (err as { message: unknown }).message;
          if (typeof m === "string") return m;
     }
     return fallback;
}

export default function ColleaguesModal({ isOpen, onClose, projectId, onContinue, onProjectChange }: Props) {
     const { project, refresh, setProject } = useProjectDetail(projectId);

     useEffect(() => {
          if (isOpen && project?.id === projectId) onProjectChange?.(project);
     }, [isOpen, project, projectId, onProjectChange]);

     // فرم
     const [mobile, setMobile] = useState("");
     const [percent, setPercent] = useState<number | null>(null);

     // اعتبار هر فیلد (از onValidityChange کامپوننت‌ها)
     const [mobileValid, setMobileValid] = useState(false);
     const [percentValid, setPercentValid] = useState(true);

     const [loading, setLoading] = useState(false);

     const [lookup, setLookup] = useState<{ mobile: string; name?: string; error?: string }>();
     const [actionError, setActionError] = useState("");
     const normalizedMobile = mobile.replace(/\D/g, "");
     const match = lookup?.mobile === normalizedMobile ? lookup : undefined;

     useEffect(() => {
          if (!isOpen || !mobileValid || normalizedMobile.length !== 11) return;
          let active = true;
          const timer = window.setTimeout(() => {
               projectRepository.lookupColleague(projectId, normalizedMobile).then(name => {
                    if (active) setLookup({ mobile: normalizedMobile, name });
               }).catch(error => {
                    if (active) setLookup({ mobile: normalizedMobile, error: extractErrorMessage(error, "بررسی شماره ناموفق بود.") });
               });
          }, 350);
          return () => { active = false; window.clearTimeout(timer); };
     }, [isOpen, mobileValid, normalizedMobile, projectId]);

     // نکته: به‌جای `if (!isOpen || !project) return null;`
     // چون GlobalModal خودش مدیریت باز/بسته شدن را انجام می‌دهد
     if (!isOpen) return null;

     // اگر هنوز project لود نشده، داخل مودال پیام بارگذاری نمایش می‌دهیم
     const isLoadingProject = !project;

     const colleagues = project?.colleagues || [];
     const totalPercent = colleagues
          .filter((c) => c.is_active)
          .reduce((sum, c) => sum + c.percent, 0);

     const remainingPercent = Math.max(0, 100 - totalPercent);
     const isLocked = project ? project.status !== "pending" && project.status !== "draft" : false;
     const isFull = remainingPercent === 0;

     // اعتبارسنجی نهایی
     const isMobileEmpty = mobile.replace(/\D/g, "").length === 0;
     const isPercentEmpty = percent === null;

     const isMobileOk = mobileValid && !isMobileEmpty;
     const isPercentOk = percentValid && !isPercentEmpty && !isFull;

     const canSubmit =
          isMobileOk && Boolean(match?.name) && isPercentOk && !loading && !isLocked && !isFull;

     const showMobileError = !isMobileEmpty && !mobileValid;
     const showPercentError = !isPercentEmpty && !percentValid;

     /* ------------------------------ Handlers ------------------------------ */

     const handleAdd = async () => {
          if (loading || !project || !match?.name) return;
          if (!isMobileOk) {
               MyNotification("خطا", "شماره موبایل نامعتبر است", "error");
               return;
          }
          if (!isPercentOk) {
               MyNotification(
                    "خطا",
                    isFull
                         ? "سقف ۱۰۰٪ تکمیل است"
                         : `درصد باید بین ۱ تا ${remainingPercent} باشد`,
                    "error"
               );
               return;
          }

          setLoading(true);
          setActionError("");
          try {
               const added = await projectRepository.addColleague(
                    projectId,
                    mobile.replace(/\D/g, ""),
                    percent as number
               );
               if (!added) throw new Error("اطلاعات همکار دریافت نشد.");
               setProject(current => current ? { ...current, colleagues: [...(current.colleagues ?? []), added] } : current);
               setLookup(undefined);
               setMobile("");
               setPercent(null);
               MyNotification("", "همکار با موفقیت اضافه شد", "success");
          } catch (err) {
               setActionError(extractErrorMessage(err, "خطا در افزودن همکار"));
          } finally {
               setLoading(false);
          }
     };

     const handleToggle = async (id: number) => {
          try {
               await projectRepository.toggleColleague(projectId, id);
               refresh();
          } catch (err) {
               MyNotification(
                    "خطا",
                    extractErrorMessage(err, "خطا در تغییر وضعیت"),
                    "error"
               );
          }
     };

     const handleDelete = async (id: number) => {
          if (!window.confirm("آیا از حذف این همکار مطمئن هستید؟")) return;
          try {
               await projectRepository.deleteColleague(projectId, id);
               MyNotification("", "همکار حذف شد", "success");
               refresh();
          } catch (err) {
               MyNotification("خطا", extractErrorMessage(err, "خطا در حذف"), "error");
          }
     };

     /* ------------------------------- Render ------------------------------- */

     return (
          <GlobalModal isOpen={isOpen} onClose={onClose}>
               <div className="proj-modal-header">
                    <h2>افزودن همکاران</h2>
                    <button className="close-btn fs-12" onClick={onClose}>
                         بستن ×
                    </button>
               </div>

               <div className="proj-modal-body">
                    {isLoadingProject ? (
                         <p
                              style={{
                                   textAlign: "center",
                                   fontSize: 12,
                                   color: "#8792a8",
                                   padding: "20px 0",
                              }}
                         >
                              در حال بارگذاری...
                         </p>
                    ) : (
                         <>
                              {!isLocked && (
                                   <>
                                        <p className="colleague-step__hint">شماره موبایل همکار را وارد کنید. پس از نمایش نام، سهم او را تعیین کنید.</p>
                                        <div className="colleague-step__fields">
                                             <div>
                                                  <label className="proj-label">موبایل همکار</label>
                                                  <MobileNumberInput value={mobile}
                                                       className="colleague-input-mobile w_100 h__40"
                                                       onValidityChange={setMobileValid}
                                                       onChange={raw => { setLookup(undefined); setMobile(raw); setActionError(""); }}
                                                       errorMessage="شماره موبایل معتبر نیست" />
                                             </div>
                                             <div>
                                                  <label className="proj-label">سهم (%)</label>
                                                  <div dir="ltr" className="colleague-step__percent">
                                                       <NumberInput value={percent}
                                                            onChange={value => { setPercent(value); setActionError(""); }}
                                                            onValidityChange={setPercentValid}
                                                            aria-label="درصد سهم همکار" min={1}
                                                            max={Math.max(1, remainingPercent)}
                                                            disabled={!match?.name || isFull}
                                                            className="colleague-input-percent" style={{ width: "100%", paddingRight: 22 }} />
                                                       <span aria-hidden="true">%</span>
                                                  </div>
                                             </div>
                                        </div>
                                        {match?.name && <p className="colleague-step__match">نام همکار <strong>{match.name}</strong></p>}
                                        {isMobileOk && !match && <p className="colleague-step__hint" role="status">در حال بررسی شماره…</p>}
                                        {(match?.error || showMobileError || showPercentError || isFull || actionError) && (
                                             <div className="project-create-flow__errors" role="alert">
                                                  {match?.error && <div>{match.error}</div>}
                                                  {showMobileError && <div>شماره موبایل معتبر نیست.</div>}
                                                  {isFull ? <div>سقف ۱۰۰٪ تکمیل است.</div>
                                                       : showPercentError && <div>سهم باید بین ۱ تا {remainingPercent.toLocaleString("fa-IR")} درصد باشد.</div>}
                                                  {actionError && <div>{actionError}</div>}
                                             </div>
                                        )}
                                        <button type="button" className="colleague-step__add" onClick={handleAdd} disabled={!canSubmit}>
                                             {loading ? "در حال افزودن…" : "+ افزودن به فهرست"}
                                        </button>
                                   </>
                              )}

                              <div className="colleagues-list">
                                   {colleagues.length === 0 ? (
                                        <p
                                             style={{
                                                  textAlign: "center",
                                                  fontSize: 12,
                                                  color: "#8792a8",
                                                  padding: "20px 0",
                                             }}
                                        >
                                             هنوز همکاری اضافه نکرده‌اید.
                                        </p>
                                   ) : (
                                        colleagues.map((c) => (
                                             <div
                                                  key={c.id}
                                                  className={`colleague-row ${!c.is_active ? "disabled" : ""}`}
                                             >
                                                  <div
                                                       style={{
                                                            display: "flex",
                                                            flexDirection: "column",
                                                       }}
                                                  >
                                                       <span
                                                            className="colleague-mobile"
                                                            dir="ltr"
                                                       >
                                                            {c.user_mobile}
                                                       </span>
                                                       <span
                                                            style={{
                                                                 fontSize: 10,
                                                                 color: "#6b7794",
                                                            }}
                                                       >
                                                            {c.user_name}
                                                       </span>
                                                  </div>
                                                  <div
                                                       style={{
                                                            display: "flex",
                                                            alignItems: "center",
                                                            gap: 12,
                                                       }}
                                                  >
                                                       <span className="fs-12">
                                                            {c.percent}%
                                                       </span>

                                                       <label
                                                            className="auth-switch"
                                                            aria-label={`فعال/غیرفعال کردن ${c.user_name}`}
                                                       >
                                                            <input
                                                                 type="checkbox"
                                                                 checked={c.is_active}
                                                                 onChange={() =>
                                                                      !isLocked &&
                                                                      handleToggle(c.id)
                                                                 }
                                                                 disabled={isLocked}
                                                            />
                                                            <span className="slider" />
                                                       </label>

                                                       {!isLocked && (
                                                            <button
                                                                 className="colleague-delete-btn"
                                                                 onClick={() =>
                                                                      handleDelete(c.id)
                                                                 }
                                                                 aria-label={`حذف ${c.user_name}`}
                                                            >
                                                                 <MyImage
                                                                      src={ICONS.trash}
                                                                      className="w__20 "
                                                                 />
                                                            </button>
                                                       )}
                                                  </div>
                                             </div>
                                        ))
                                   )}
                              </div>

                              <div className="colleagues-progress">
                                   <div className="progress-bar">
                                        <div
                                             className="progress-fill"
                                             style={{
                                                  width: `${Math.min(
                                                       remainingPercent,
                                                       100
                                                  )}%`,
                                             }}
                                        />
                                   </div>
                                   <div className="progress-labels">
                                        <span>سهم شما</span>
                                        <span>
                                             {remainingPercent.toLocaleString("fa-IR")}٪
                                        </span>
                                   </div>
                              </div>
                         </>
                    )}
                    <button type="button" className="project-btn w-100 mt-3" disabled={loading || isLoadingProject}
                         onClick={() => onContinue
                              ? onContinue({ count: colleagues.filter(item => item.is_active).length, share: remainingPercent })
                              : onClose()}>
                         ادامه
                    </button>
               </div>
          </GlobalModal>
     );
}