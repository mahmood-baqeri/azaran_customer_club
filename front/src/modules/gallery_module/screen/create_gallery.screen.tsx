import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Header from "../../../app/layouts/header";
import { galleryRepository } from "../repository/gallery.repository";
import { MyNotification } from "../../../shared/utils/notification";
import { GALLERY_ROUTES } from "../routes";
import ImageUpload from "../../../shared/components/inputs/Image";
import SelectElement, { type Option } from "../../../shared/tools/select";
import { useCities, useProvinces } from "../../settings_module/hooks/use-locations";
import TextInput from "../../../shared/components/inputs/Text";
import { useUser } from "../../user_module/hooks/use-user";
import "../../../shared/styles/gallery.css";
import "../../../shared/styles/react-select.css";

export default function CreateGalleryScreen() {
  const navigate = useNavigate();
  const { user } = useUser();
  const seller = user?.nature === "seller";
  const [photo, setPhoto] = useState<File | null>(null);
  const [caption, setCaption] = useState("");
  const [province, setProvince] = useState<Option | null>(null);
  const [city, setCity] = useState<Option | null>(null);
  const { provinces, loading: provincesLoading } = useProvinces();
  const { cities, loading: citiesLoading } = useCities(province ? Number(province.value) : null);
  const [submitting, setSubmitting] = useState(false);
  const wordCount = caption.trim() ? caption.trim().split(/\s+/).length : 0;

  const handleSubmit = async () => {
    if (!photo || !province || !city) {
      MyNotification("خطا", "تصویر، استان و شهر را انتخاب کنید.", "error");
      return;
    }
    if (wordCount > 4) {
      MyNotification("خطا", "کپشن حداکثر ۴ کلمه است.", "error");
      return;
    }
    setSubmitting(true);
    try {
      const data = new FormData();
      data.append("photo", photo);
      if (caption.trim()) data.append("caption", caption.trim());
      data.append("province_id", String(province.value));
      data.append("city_id", String(city.value));
      await galleryRepository.create(data);
      MyNotification("", "عکس ثبت شد و در انتظار تأیید است.", "success");
      navigate(GALLERY_ROUTES.list);
    } catch (err) {
      MyNotification("خطا", err instanceof Error ? err.message : "خطا در ثبت تصویر", "error");
    } finally { setSubmitting(false); }
  };

  return <>
    <Header title="افزودن عکس" showBack showLogo={false} btnBg="lightBlue" />
    <div className="body-section gallery-body display-grid-wrapper">
      <div className="grid-wrapper">
        <div className="bg-4 py-4 px-3 rounded-15">
          <ImageUpload value={photo} onChange={setPhoto} label="تصویر عکس" emptyBackground="#fff" />
          <label className="proj-label mt-4 fs-14 color-primary fw-600">کپشن</label>
          <TextInput value={caption} onChange={next => {
            if (!next.trim() || next.trim().split(/\s+/).length <= 4) setCaption(next);
          }} maxLength={200} className="proj-input" placeholder="حداکثر ۴ کلمه" />
          <small className="gallery-form-hint">{wordCount.toLocaleString("fa-IR")} از ۴ کلمه</small>
          <label className="proj-label mt-3 fs-14 color-primary fw-600">{seller ? "استان فروشگاه" : "استان محل اجرا"}</label>
          <SelectElement options={provinces.map(p => ({ label: p.name, value: p.id }))}
            value={province} onChange={p => { setProvince(p); setCity(null); }}
            placeholder="انتخاب استان" isLoading={provincesLoading} isClearable />
          <label className="proj-label mt-3 fs-14 color-primary fw-600">{seller ? "شهر فروشگاه" : "شهر محل اجرا"}</label>
          <SelectElement options={cities.map(c => ({ label: c.name, value: c.id }))}
            value={city} onChange={setCity} placeholder="انتخاب شهر"
            isLoading={citiesLoading} isDisabled={!province || citiesLoading} isClearable />
        </div>
        <div className="display-grid-end-section mt-4">
          <button type="button" className="auth-btn" onClick={handleSubmit}
            disabled={!photo || !province || !city || submitting}>
            {submitting ? "در حال ارسال..." : "ثبت عکس"}
          </button>
        </div>
      </div>
    </div>
  </>;
}
