// src/modules/project_module/screen/create_project.screen.tsx

import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import Header from "../../../app/layouts/header";
import { projectRepository } from "../repository/project.repository";
import { MyNotification } from "../../../shared/utils/notification";
import ColleaguesModal from "../components/ColleaguesModal";
import { PROJECT_ROUTES } from "../routes";
import { deleteCookie, getCookie, setCookie } from "../../../shared/hooks/use-cookie";
import ProjectForm, {
     type ProjectFormData,
     type FormValidationErrors,
} from "../components/ProjectForm";
import { convertPersianToEnglish } from "../../../shared/utils/slug";
import type { Project, CreateProjectPayload } from "../interface/project.types";
import "../../../shared/styles/project.css";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";

const COOKIE_NAME = "draft_project_id";

export default function CreateProjectScreen() {
     const navigate = useNavigate();
     const [loading, setLoading] = useState(true);
     const [submitting, setSubmitting] = useState(false);

     const [showSaveReminder, setShowSaveReminder] = useState(false);
     const [savedProjectId, setSavedProjectId] = useState<number | null>(null);
     const [showColleagues, setShowColleagues] = useState(false);

     const [initialData, setInitialData] = useState<Project | null>(null);
     const [formData, setFormData] = useState<ProjectFormData | null>(null);
     const [isValid, setIsValid] = useState(false);
     // ✅ state جدید برای نگهداری دلایل عدم اعتبار
     const [validationErrors, setValidationErrors] = useState<FormValidationErrors>({});

     // ۱. بررسی کوکی در هنگام رفرش
     useEffect(() => {
          const cookieVal = getCookie(COOKIE_NAME);
          if (cookieVal) {
               const id = Number(cookieVal);
               if (!isNaN(id)) {
                    projectRepository
                         .detail(id)
                         .then((p) => {
                              if (p) {
                                   setInitialData(p);
                                   setSavedProjectId(id);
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
     }, []);

     // ✅ دریافت دلایل عدم اعتبار از فرم
     const handleFormChange = useCallback(
          (data: ProjectFormData, valid: boolean, errors: FormValidationErrors) => {
               setFormData(data);
               setIsValid(valid);
               setValidationErrors(errors);
          },
          []
     );

     // ✅ نمایش دلایل عدم اعتبار به کاربر
     const showValidationReasons = useCallback(() => {
          const messages = Object.values(validationErrors).filter(
               (m): m is string => Boolean(m)
          );

          if (messages.length === 0) {
               MyNotification("", "لطفاً فرم را تکمیل کنید", "warning");
          } else {
               MyNotification(
                    "فرم ناقص است",
                    messages.join("\n"),
                    "warning"
               );
          }
     }, [validationErrors]);

     const handleSave = async () => {
          if (savedProjectId || submitting) return;
          if (!formData || !isValid) {
               showValidationReasons();
               return;
          }
          setSubmitting(true);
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
               if (!project) return;
               setSavedProjectId(project.id);
               setCookie(COOKIE_NAME, String(project.id), 5);
               MyNotification("", "پروژه با موفقیت ثبت شد", "success");
          } catch (err: unknown) {
               let msg = "خطا در ثبت اطلاعات";
               if (axios.isAxiosError(err) && err.response?.data?.message) {
                    msg = err.response.data.message;
               }
               MyNotification("خطا", msg, "error");
          } finally {
               setSubmitting(false);
          }
     };

     if (loading)
          return <div className="text-center mt-5">در حال بارگذاری...</div>;

     // ✅ استایل مشترک برای دکمه‌های غیرفعال
     const disabledStyle = !isValid
          ? { opacity: 0.5, cursor: "not-allowed" as const }
          : undefined;

     return (
          <>
               <Header
                    title="ثبت پروژه"
                    showBack
                    showLogo={false}
                    btnBg="lightBlue"
               />

               <div className="pt-0 px-3 pb-3 display-grid-wrapper">
                    <div className="display-grid">
                         <div className="div">
                              {savedProjectId && (
                                   <div className="proj-body" style={{ paddingBottom: 0 }}>
                                        <div className="proj-success-banner bg-9 color-primary">
                                             پروژه ثبت شد. می‌توانید همکار اضافه کنید یا تصاویر را بارگذاری کنید.
                                        </div>
                                   </div>
                              )}

                              <ProjectForm initialData={initialData} onChange={handleFormChange} />

                              <div className="proj-body mb-4">
                                   <p className="fs-12 mb-2">همکاران این پروژه (اختیاری)</p>
                                   <button
                                        type="button"
                                        aria-disabled={!savedProjectId}
                                        className="proj-add-colleague-btn mb-3"
                                        onClick={() => {
                                             if (!savedProjectId) {
                                                  setShowSaveReminder(true);
                                                  return;
                                             }
                                             setShowColleagues(true);
                                        }}
                                        style={{ border: "1.5px dashed #14306b", color: "#14306b" }}
                                   >
                                        <MyImage src={ICONS.user_add} className="w__20 " />
                                        <span className="mt-1"> افزودن همکاران</span>
                                   </button>
                                   <div className="proj-save-reminder" role="status">
                                        {!savedProjectId && showSaveReminder && "برای افزودن همکار، ابتدا پروژه را ثبت کنید."}
                                   </div>
                              </div>
                         </div>

                         <div className="display-grid-end-section" style={{ display: "flex", flexDirection: "column", gap: 8 }} >
                              {savedProjectId ? (
                                   <button
                                        className="project-btn"
                                        onClick={() => navigate(PROJECT_ROUTES.upload(savedProjectId))}
                                   >
                                        بارگذاری تصاویر
                                   </button>
                              ) : (
                                   /* ✅ دکمه ثبت پروژه - هوشمند */
                                   <button
                                        className="project-btn"
                                        onClick={() => {
                                             if (!isValid) {
                                                  showValidationReasons();
                                                  return;
                                             }
                                             handleSave();
                                        }}
                                        disabled={submitting}
                                        aria-disabled={!isValid || submitting}
                                        style={disabledStyle}
                                   >
                                        {submitting ? "در حال ثبت..." : "ثبت پروژه"}
                                   </button>
                              )}
                         </div>

                    </div>

                    {savedProjectId && (
                         <ColleaguesModal
                              isOpen={showColleagues}
                              onClose={() => setShowColleagues(false)}
                              projectId={savedProjectId}
                         />
                    )}
               </div>
          </>
     );
}