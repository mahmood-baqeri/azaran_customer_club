import { useEffect, useId, useRef, useState } from "react";
import { DOMAIN } from "../../../shared/constants/env";
import GlobalModal from "../../../shared/components/GlobalModal";
import { getErrorMessage } from "../../../shared/api/errors";
import { PROJECT_INVOICE, PROJECT_PHOTOS, missingProjectPhotoCount } from "../attachments";
import type { Attachment, AttachmentType } from "../interface/project.types";
import { projectRepository } from "../repository/project.repository";
import "../../../shared/styles/project.css";

type Props = {
     projectId: number;
     attachments: Attachment[];
     onClose: () => void;
     onSave: (attachments: Attachment[]) => void;
};

const MAX_IMAGE_SIZE = 5 * 1024 * 1024;
const IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];

function PhotoThumbnail({ file, storedUrl, fallback }: {
     file?: File;
     storedUrl?: string;
     fallback: string;
}) {
     const [local, setLocal] = useState<{ file: File; url: string } | null>(null);
     const [failedSrc, setFailedSrc] = useState("");

     useEffect(() => {
          if (!file) return;
          const url = URL.createObjectURL(file);
          setLocal({ file, url });
          return () => URL.revokeObjectURL(url);
     }, [file]);

     const src = file
          ? (local?.file === file ? local.url : "")
          : storedUrl ? new URL(storedUrl, DOMAIN + "/").href : "";

     return (
          <span className="project-photo-sheet__icon" aria-hidden="true">
               {src && failedSrc !== src
                    ? <img src={src} alt="" onError={() => setFailedSrc(src)} />
                    : fallback}
          </span>
     );
}

export default function ProjectAttachmentsModal({ projectId, attachments, onClose, onSave }: Props) {
     const heading = useId();
     const saveLock = useRef(false);
     const [files, setFiles] = useState<Partial<Record<AttachmentType, File>>>({});
     const [fileErrors, setFileErrors] = useState<Partial<Record<AttachmentType, string>>>({});
     const [saveError, setSaveError] = useState("");
     const [saving, setSaving] = useState(false);

     const missing = missingProjectPhotoCount(attachments, files);
     const hasFiles = Object.keys(files).length > 0;
     const close = () => {
          if (!saveLock.current) onClose();
     };

     const select = (type: AttachmentType, file: File) => {
          let error = "";
          if (file.size === 0) error = "فایل انتخاب‌شده خالی است.";
          else if (file.size > MAX_IMAGE_SIZE) error = "حجم تصویر نباید بیشتر از ۵ مگابایت باشد.";
          else if (!IMAGE_TYPES.includes(file.type)) error = "تصویر باید JPG، PNG یا WebP باشد.";
          setFileErrors(previous => ({ ...previous, [type]: error }));
          setSaveError("");
          if (!error) setFiles(previous => ({ ...previous, [type]: file }));
     };

     const save = async () => {
          if (saveLock.current || !hasFiles || Object.values(fileErrors).some(Boolean)) return;
          saveLock.current = true;
          setSaving(true);
          setSaveError("");
          try {
               onSave(await projectRepository.uploadAttachmentsBatch(projectId, files));
          } catch (error) {
               setSaveError(getErrorMessage(error, "ذخیره تصاویر پروژه انجام نشد"));
          } finally {
               saveLock.current = false;
               setSaving(false);
          }
     };

     const renderSlot = (slot: (typeof PROJECT_PHOTOS)[number]) => {
          const selected = files[slot.type];
          const stored = attachments.find(item => item.type === slot.type && item.file);
          return (
               <div key={slot.type} className="position-relative">
                    <label className="project-photo-sheet__slot">
                         <PhotoThumbnail file={selected} storedUrl={stored?.file} fallback={slot.icon} />
                         <span className="project-photo-sheet__slot-text">
                              <strong>{slot.title}</strong>
                              <small>{slot.hint}</small>
                              <span className="project-photo-sheet__selection">
                                   {selected?.name ?? (stored ? "تغییر تصویر" : "انتخاب تصویر")}
                              </span>
                              {stored && !selected && (
                                   <span className="project-photo-sheet__stored">
                                        {stored.status === "rejected" ? "رد شده؛ تصویر را جایگزین کنید" : "تصویر ذخیره شده است"}
                                   </span>
                              )}
                         </span>
                         <input type="file" accept=".jpg,.jpeg,.png,.webp" disabled={saving}
                              aria-label={slot.title} onChange={event => {
                                   const file = event.currentTarget.files?.[0];
                                   event.currentTarget.value = "";
                                   if (file) select(slot.type, file);
                              }} />
                    </label>
                    {(selected || fileErrors[slot.type]) && (
                         <button type="button" className="project-photo-sheet__clear" disabled={saving}
                              onClick={() => {
                                   setFiles(previous => {
                                        const next = { ...previous };
                                        delete next[slot.type];
                                        return next;
                                   });
                                   setFileErrors(previous => ({ ...previous, [slot.type]: "" }));
                              }}>
                              {selected ? "لغو انتخاب جدید" : "پاک کردن خطا"}
                         </button>
                    )}
                    {fileErrors[slot.type] && <small className="text-danger" role="alert">{fileErrors[slot.type]}</small>}
               </div>
          );
     };

     return (
          <GlobalModal isOpen onClose={close}>
               <section className="project-photo-sheet" role="dialog" aria-modal="true" aria-labelledby={heading}>
                    <header className="project-photo-sheet__header">
                         <h2 id={heading}>تصاویر پروژه</h2>
                         <button type="button" onClick={close} disabled={saving}>بستن ×</button>
                    </header>
                    <div className="project-photo-sheet__body">
                         <p>برای ارسال پروژه، حداقل ۳ عکس از ۴ جایگاه را ثبت کنید.</p>
                         {PROJECT_PHOTOS.map(renderSlot)}
                         <details open={Boolean(attachments.some(item => item.type === "Invoice")) || undefined}>
                              <summary>افزودن فاکتور (اختیاری)</summary>
                              {renderSlot(PROJECT_INVOICE)}
                         </details>
                         {missing > 0 && <small className="project-photo-sheet__stored">
                              {missing.toLocaleString("fa-IR")} تصویر الزامی باقی مانده است.
                         </small>}
                         {saveError && <p className="text-danger" role="alert">{saveError}</p>}
                    </div>
                    <footer className="project-photo-sheet__footer">
                         <button className="project-create-flow__button is-centered" type="button"
                              disabled={saving || !hasFiles || Object.values(fileErrors).some(Boolean)}
                              onClick={() => void save()}>
                              {saving ? "در حال ذخیره…" : "ذخیره تصاویر"}
                         </button>
                    </footer>
               </section>
          </GlobalModal>
     );
}
