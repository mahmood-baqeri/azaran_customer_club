// src/modules/project_module/screen/project_detail.screen.tsx

import { useState } from "react";
import { useLocation, useParams, useNavigate } from "react-router-dom";
import Header from "../../../app/layouts/header";
import ProjectAttachmentsModal from "../components/ProjectAttachmentsModal";
import { useProjectDetail } from "../hooks/use-project-detail";
import { PROJECT_ROUTES } from "../routes";
import { missingProjectPhotoCount } from "../attachments";
import { convertToJalaliDate } from "../../../shared/utils/date";
import "../../../shared/styles/project.css";

export default function ProjectDetailScreen() {
     const { id } = useParams<{ id: string }>();
     const projectId = id ? Number(id) : null;
     const navigate = useNavigate();

     const { state } = useLocation();
     const [showAttachments, setShowAttachments] = useState(state?.openProjectAttachments === true);
     const { project, loading, setProject } = useProjectDetail(projectId);


     if (loading || !project) return null;

     const missingBasic = missingProjectPhotoCount(project.attachments ?? []);
     const isPending = project.status === "pending";
     const canUpload = isPending || project.status === "draft";

     return (
          <>
               <Header title="جزئیات پروژه" showBack showLogo={false} />

               <div className="body-section pt-0">

                    <div className="proj-body" >
                         <div className="proj-summary-card bg-4">
                              <h3>اطلاعات پروژه</h3>
                              <div style={{ fontSize: 12, color: "#6b7794", lineHeight: 2 }}>
                                   <div>
                                        نوع: <strong>{project.type_display}</strong>
                                   </div>
                                   <div>
                                        تاریخ ثبت: <strong>{convertToJalaliDate(project.created_at ?? "")}</strong>
                                   </div>
                                   <div>
                                        وضعیت: <strong>{project.status_display}</strong>
                                   </div>
                              </div>
                         </div>

                         <button
                              className="proj-add-colleague-btn"
                              onClick={() => navigate(PROJECT_ROUTES.colleagues(project.id))}
                         >
                              مدیریت همکاران پروژه ({project.colleagues?.length || 0} نفر)
                         </button>

                         {project.status === "draft" && (
                              <button type="button" className="auth-btn fs-15 mt-4"
                                   onClick={() => navigate(PROJECT_ROUTES.resume(project.id))}>
                                   ادامه ثبت پروژه
                              </button>
                         )}
                         {isPending && (
                              <button
                                   type="button"
                                   className="auth-btn fs-15 mt-4"
                                   onClick={() => setShowAttachments(true)}
                              >
                                   بارگذاری تصاویر
                                   {missingBasic > 0 && ` (${missingBasic} تصویر باقی‌مانده)`}
                              </button>
                         )}
                    </div>

               </div>
               {showAttachments && canUpload && (
                    <ProjectAttachmentsModal projectId={project.id} attachments={project.attachments ?? []}
                         onClose={() => setShowAttachments(false)}
                         onSave={attachments => {
                              setProject(previous => previous ? { ...previous, attachments } : previous);
                              setShowAttachments(false);
                         }} />
               )}
          </>
     );
}