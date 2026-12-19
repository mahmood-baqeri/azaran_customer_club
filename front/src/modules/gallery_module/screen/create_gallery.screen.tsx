// src/modules/gallery_module/screen/create_gallery.screen.tsx

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import Header from "../../../app/layouts/header";
import { galleryRepository } from "../repository/gallery.repository";
import { MyNotification } from "../../../shared/utils/notification";
import { GALLERY_ROUTES } from "../routes";
import "../../../shared/styles/gallery.css";
import ImageUpload from "../../../shared/components/inputs/Image";
import SelectElement, { type Option } from "../../../shared/tools/select";
import { useProvinces } from "../../settings_module/hooks/use-locations";
import "../../../shared/styles/react-select.css";
import TextInput from "../../../shared/components/inputs/Text";

export default function CreateGalleryScreen() {
     const navigate = useNavigate();
     const [photo, setPhoto] = useState<File | null>(null);
     const [caption, setCaption] = useState("");
     const [province, setProvince] = useState<Option | null>(null);
     const { provinces, loading: provincesLoading } = useProvinces();
     const [submitting, setSubmitting] = useState(false);


     const handleSubmit = async () => {
          if (!photo) {
               MyNotification("خطا", "لطفاً تصویر نصب را انتخاب کنید.", "error");
               return;
          }

          setSubmitting(true);
          try {
               const fd = new FormData();
               fd.append("photo", photo);
               if (caption.trim()) fd.append("caption", caption.trim());
               if (province) fd.append("province_id", String(province.value));

               await galleryRepository.create(fd);
               MyNotification("", "عکس با موفقیت ارسال شد و در انتظار تایید است.", "success");
               navigate(GALLERY_ROUTES.list);
          } catch (err: unknown) {
               let msg = "خطا در ثبت تصویر";
               if (axios.isAxiosError(err) && err.response?.data?.message) {
                    msg = err.response.data.message;
               } else if (err instanceof Error) {
                    msg = err.message;
               }
               MyNotification("خطا", msg, "error");
          } finally {
               setSubmitting(false);
          }
     };

     return (
          <>
               <Header title="بارگذاری عکس نصب" showBack showLogo={false} btnBg="lightBlue" />

               <div className="body-section gallery-body display-grid-wrapper">
                    <div className="grid-wrapper">
                         <div className="bg-4 py-4 px-3 rounded-15">
                              <h2 className="fs-15 fw-600">
                                   عکس نصب خود را ثبت کنید
                              </h2>

                              <ImageUpload
                                   value={photo}
                                   onChange={(file) => {
                                        setPhoto(file);
                                   }}
                                   label="پیشنهاد : عکس عمودی بگیرید"
                                   emptyBackground="#fff"
                              />

                              <label className="proj-label mt-4 fs-14 color-primary fw-600">کپشن</label>
                              <TextInput
                                   value={caption}
                                   onChange={setCaption}
                                   minLength={3}
                                   maxLength={200}
                                   className="proj-input"
                                   placeholder="مثلا نصب لوله کشی ساختمان مسکونی"

                              />

                              <label className="proj-label mt-3 fs-14 color-primary fw-600">استان</label>
                              <SelectElement
                                   options={provinces.map(item => ({ label: item.name, value: item.id }))}
                                   value={province}
                                   onChange={setProvince}
                                   placeholder="انتخاب استان"
                                   isLoading={provincesLoading}
                                   isClearable
                              />
                         </div>

                         <div className="display-grid-end-section">
                              <button className="auth-btn" onClick={handleSubmit} disabled={!photo || submitting}>
                                   {submitting ? "در حال ارسال..." : "ارسال عکس"}
                              </button>
                         </div>
                    </div>
               </div>
          </>
     );
}