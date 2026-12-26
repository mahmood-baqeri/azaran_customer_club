// src/modules/project_module/screen/create_project.screen.tsx

import { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { getErrorMessage } from "../../../shared/api/errors";
import Header from "../../../app/layouts/header";
import { projectRepository } from "../repository/project.repository";
import { MyNotification } from "../../../shared/utils/notification";
import ProjectAttachmentsModal from "../components/ProjectAttachmentsModal";
import { missingProjectPhotoCount } from "../attachments";
import ColleaguesModal from "../components/ColleaguesModal";
import { PROJECT_ROUTES } from "../routes";
import { deleteCookie, getCookie, setCookie } from "../../../shared/hooks/use-cookie";
import ProjectForm, {
     type ProjectFormData,
} from "../components/ProjectForm";
import { convertPersianToEnglish } from "../../../shared/utils/slug";
import type { Attachment, Project, CreateProjectPayload } from "../interface/project.types";
import "../../../shared/styles/project.css";

const COOKIE_NAME = "draft_project_id";

export default function CreateProjectScreen() {
     const navigate = useNavigate();
     const [searchParams] = useSearchParams();
     const draftId = searchParams.get("draft");
     const [showAttachments, setShowAttachments] = useState(false);
     const [attachments, setAttachments] = useState<Attachment[]>([]);
     const [sending, setSending] = useState(false);
     const sendLock = useRef(false);
     const [loading, setLoading] = useState(true);
     const [draftAction, setDraftAction] = useState<"colleagues" | "skip" | null>(null);
     const savingDraft = draftAction !== null;

     const saving = useRef(false);
     const [colleaguesDone, setColleaguesDone] = useState(false);
     const [confirmed, setConfirmed] = useState(false);
     const [saveError, setSaveError] = useState("");
     const [colleagueTotal, setColleagueTotal] = useState({ count: 0, share: 100 });
     const [savedProjectId, setSavedProjectId] = useState<number | null>(null);
     const [showColleagues, setShowColleagues] = useState(false);

     const [initialData, setInitialData] = useState<Project | null>(null);
     const [formData, setFormData] = useState<ProjectFormData | null>(null);
     const [isValid, setIsValid] = useState(false);

     // ۱. بررسی کوکی در هنگام رفرش
     useEffect(() => {
          const cookieVal = draftId ?? getCookie(COOKIE_NAME);
          if (cookieVal) {
               const id = Number(cookieVal);
               if (Number.isSafeInteger(id) && id > 0) {
                    projectRepository
                         .detail(id)
                         .then((p) => {
                              if (p?.status === "draft") {
                                   setInitialData(p);
                                   setAttachments(p.attachments ?? []);
                                   setSavedProjectId(id);
                                   const active = (p.colleagues ?? []).filter(item => item.is_active);
                                   setColleagueTotal({ count: active.length, share: Math.max(0, 100 - active.reduce((sum, item) => sum + item.percent, 0)) });
                                   setColleaguesDone(active.length > 0 || (p.attachments?.length ?? 0) > 0);
                              } else if (draftId) {
                                   navigate(PROJECT_ROUTES.detail(id), { replace: true });
                              } else {
                                   deleteCookie(COOKIE_NAME);
                              }
                         })
                         .catch(() => deleteCookie(COOKIE_NAME))
                         .finally(() => setLoading(false));
                    return;
               }
          }
          setLoading(false);
     }, [draftId, navigate]);

     const handleFormChange = useCallback(
          (data: ProjectFormData, valid: boolean) => {
               setFormData(data);
               setIsValid(valid);
          },
          []
     );

     const handleSave = async (withColleagues: boolean) => {
          if (saving.current) return;
          if (savedProjectId) {
               if (withColleagues) setShowColleagues(true);
               else setColleaguesDone(true);
               return;
          }
          if (!formData || !isValid) return;
          saving.current = true;
          setDraftAction(withColleagues ? "colleagues" : "skip");
          setSaveError("");
          try {
               const payload: CreateProjectPayload = {
                    type: formData.type,
                    title: `پروژه ${formData.type === "water" ? "آبی" : "گازی"}`,
                    address: formData.address.trim(),
                    owner_mobile: formData.owner_mobile
                         ? convertPersianToEnglish(formData.owner_mobile)
                         : undefined,
                    unit_count: formData.unit_count
                         ? Number(formData.unit_count)
                         : undefined,
                    number_water_taps: formData.number_water_taps
                         ? Number(formData.number_water_taps)
                         : undefined,
                    number_gas_taps: formData.number_gas_taps
                         ? Number(formData.number_gas_taps)
                         : undefined,
                    number_connections: formData.number_connections
                         ? Number(formData.number_connections)
                         : undefined,
                    pipe_length: formData.pipe_length
                         ? Number(formData.pipe_length)
                         : undefined,
                    completion_at: formData.completion_at,
               };

               const project = await projectRepository.create(payload);
               if (!project?.id) throw new Error("شناسهٔ پروژه پس از ثبت دریافت نشد.");
               setSavedProjectId(project.id);
               setAttachments(project.attachments ?? []);
               setCookie(COOKIE_NAME, String(project.id), 5);
               if (withColleagues) setShowColleagues(true);
               else setColleaguesDone(true);
          } catch (err: unknown) {
               const message = getErrorMessage(err, "خطا در ثبت اطلاعات پروژه");
               setSaveError(message);
               MyNotification("خطا", message, "error");
          } finally {
               saving.current = false;
               setDraftAction(null);
          }
     };

     if (loading)
          return <div className="text-center mt-5">در حال بارگذاری...</div>;

     const canStart = isValid || savedProjectId !== null;
     const canUpload = savedProjectId !== null && colleaguesDone;
     const hasPhotos = missingProjectPhotoCount(attachments) === 0;
     const handleSubmit = async () => {
          if (!savedProjectId || !canUpload || !hasPhotos || !confirmed || sendLock.current) return;
          sendLock.current = true;
          setSending(true);
          setSaveError("");
          try {
               await projectRepository.submit(savedProjectId, confirmed);
               if (getCookie(COOKIE_NAME) === String(savedProjectId)) deleteCookie(COOKIE_NAME);
               navigate(PROJECT_ROUTES.list, { replace: true });
          } catch (error) {
               setSaveError(getErrorMessage(error, "ارسال پروژه برای بررسی انجام نشد"));
          } finally {
               sendLock.current = false;
               setSending(false);
          }
     };

     return (
          <>
               <Header title="ثبت پروژه" showBack showLogo={false} btnBg="lightBlue" />
               <div className="project-create-flow pt-0">
                    <fieldset disabled={savingDraft} aria-label="مشخصات پروژه">
                         <ProjectForm initialData={initialData} requireProducts onChange={handleFormChange} />
                    </fieldset>
                    <div className="project-create-flow__actions mt-1">
                         {!canStart && !savingDraft && (
                              <p className="project-create-flow__hint">با تکمیل مشخصات، افزودن همکاران فعال می‌شود.</p>
                         )}
                         {saveError && <p role="alert" className="text-danger">{saveError}</p>}
                         <button type="button" className={`project-create-flow__button ${colleaguesDone ? "is-complete" : ""}`}
                              disabled={!canStart || savingDraft || sending} onClick={() => void handleSave(true)}>
                              <strong>{draftAction === "colleagues" ? "در حال ثبت پروژه…" : colleaguesDone ? "همکاران پروژه" : "افزودن همکاران"}</strong>
                              <span>{colleaguesDone ? "ویرایش" : "اختیاری"}</span>
                         </button>
                         {(canStart || savingDraft || colleaguesDone) && (
                              <div className="project-create-flow__colleague-step" aria-busy={savingDraft}>
                                   {colleaguesDone ? (
                                        <p className="project-create-flow__hint">
                                             {colleagueTotal.count ? `${colleagueTotal.count.toLocaleString("fa-IR")} همکار` : "بدون همکار"} · سهم شما {colleagueTotal.share.toLocaleString("fa-IR")}٪
                                        </p>
                                   ) : (
                                        <button type="button" className="project-create-flow__skip"
                                             disabled={!canStart || savingDraft || sending}
                                             onClick={() => void handleSave(false)}>
                                             {draftAction === "skip" ? "در حال ذخیره پیش‌نویس…" : "بدون همکار ادامه می‌دهم"}
                                        </button>
                                   )}
                              </div>
                         )}
                         <button type="button" className={`project-create-flow__button ${hasPhotos ? "is-complete" : ""}`} disabled={!canUpload || sending}
                              onClick={() => setShowAttachments(true)}>
                              <strong>{attachments.length ? "تصاویر پروژه" : "افزودن تصاویر"}</strong><span>{hasPhotos ? "ویرایش" : "حداقل ۳ عکس"}</span>
                         </button>
                         <label className="project-create-flow__confirm">
                              <input type="checkbox" checked={confirmed} disabled={!canUpload || sending}
                                   onChange={event => setConfirmed(event.target.checked)} />
                              این پروژه را خودم اجرا کرده‌ام و قبلاً ثبت نشده است.
                         </label>
                         <button type="button" className="project-create-flow__button is-centered"
                              disabled={!canUpload || !hasPhotos || !confirmed || sending}
                              onClick={() => void handleSubmit()}>
                              {sending ? "در حال ارسال…" : "ارسال پروژه برای بررسی"}
                         </button>
                    </div>
               </div>
               {savedProjectId && showAttachments && (
                    <ProjectAttachmentsModal projectId={savedProjectId} attachments={attachments}
                         onClose={() => setShowAttachments(false)}
                         onSave={items => {
                              setAttachments(items);
                              setSaveError("");
                              setShowAttachments(false);
                         }} />
               )}
               {savedProjectId && showColleagues && (
                    <ColleaguesModal isOpen={showColleagues} projectId={savedProjectId}
                         onClose={() => setShowColleagues(false)}
                         onContinue={summary => {
                              setColleagueTotal(summary);
                              setColleaguesDone(true);
                              setShowColleagues(false);
                         }} />
               )}
          </>
     );
}
