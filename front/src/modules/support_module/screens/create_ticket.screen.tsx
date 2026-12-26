// src/modules/support_module/screen/create_ticket.screen.tsx

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FaHistory } from "react-icons/fa";
// import { useNavigate } from "react-router-dom";
import axios from "axios";
import Header from "../../../app/layouts/header";
import { supportRepository } from "../repository/support.repository";
import { MyNotification } from "../../../shared/utils/notification";
// import { SUPPORT_ROUTES } from "../routes";
import type { SupportCategory } from "../interface/support.types";
import "../../../shared/styles/support.css";
import Textarea from "../../../shared/components/inputs/Textarea";
import { SUPPORT_ROUTES } from "../routes";
import { HOME_ROUTES } from "../../home_module/routes";

const CATEGORIES: { key: SupportCategory; label: string }[] = [
  { key: "site_issue", label: "مشکلات سایت" },
  { key: "invoice", label: "ثبت فاکتور" },
  { key: "gift_order", label: "سفارش هدیه" },
  { key: "complaint", label: "انتقاد" },
  { key: "suggestion", label: "پیشنهاد" },
  { key: "other", label: "سایر" },
];

export default function CreateTicketScreen() {
  const [unreadCount, setUnreadCount] = useState(0);
  useEffect(() => {
    let active = true;
    supportRepository.listTickets().then(tickets => {
      if (active) setUnreadCount(tickets.filter(ticket => ticket.has_unread_reply).length);
    }).catch(() => undefined);
    return () => { active = false; };
  }, []);

  // const navigate = useNavigate();
  const [category, setCategory] = useState<SupportCategory | null>(null);
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const input = event.currentTarget;
    const selected = input.files?.[0];
    if (!selected) return;

    let error = "";
    if (selected.size === 0) error = "فایل انتخاب‌شده خالی است.";
    else if (selected.size > 5 * 1024 * 1024) error = "حجم پیوست باید حداکثر ۵ مگابایت باشد.";
    else if (!/\.(jpe?g|png|gif|webp|pdf)$/i.test(selected.name))
      error = "فقط تصویر JPG، PNG، GIF، WebP یا فایل PDF قابل ارسال است.";

    if (error) {
      input.value = "";
      setFile(null);
      MyNotification("خطا", error, "error");
      return;
    }
    setFile(selected);
  };

  const handleSubmit = async () => {
    if (submitting) return;
    if (!category) {
      MyNotification("خطا", "لطفاً موضوع درخواست را انتخاب کنید.", "error");
      return;
    }
    if (!text.trim()) {
      MyNotification("خطا", "لطفاً متن پیام را وارد کنید.", "error");
      return;
    }

    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append("category", category);
      // چون فیلد موضوع در UI نداریم، ۳۰ کاراکتر اول متن را به عنوان موضوع می‌فرستیم
      fd.append("subject", text.substring(0, 30) + "...");
      fd.append("text", text.trim());

      if (file) {
        fd.append("file", file);
      }

      await supportRepository.createTicket(fd);

      MyNotification("", "درخواست شما با موفقیت ثبت شد.", "success");
      // navigate(SUPPORT_ROUTES.list);
    } catch (err: unknown) {
      let msg = "خطا در ثبت درخواست";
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
      <Header title="پیام به پشتیبانی" showBack showLogo={false} btnBg="lightBlue" backTo={HOME_ROUTES.home}
        action={
          <Link to={SUPPORT_ROUTES.list} className="header-action-btn support-history-link">
            <FaHistory aria-hidden="true" />
            <span>سوابق</span>
            {unreadCount > 0 && (
              <span className="support-history-link__badge" aria-label={`${unreadCount} تیکت با پاسخ خوانده‌نشده`}>
                {unreadCount.toLocaleString("fa-IR")}
              </span>
            )}
          </Link>
        }
      />

      <div className="display-grid body-section pt-1 display-grid-wrapper">

        <div className="support-body display-grid">
          <div>
            <h2 className="support-title">چگونه می‌توانیم به شما کمک کنیم؟</h2>
            <p className="support-subtitle">موضوع درخواست خود را انتخاب و توضیحات را وارد کنید</p>

            <h3 className="support-section-title">موضوع درخواست</h3>

            <div className="support-categories">
              {CATEGORIES.map((c) => (
                <button
                  key={c.key}
                  type="button"
                  aria-pressed={category === c.key}
                  className={`support-pill ${category === c.key ? "active" : ""}`}
                  onClick={() => setCategory(c.key)}
                >
                  {c.label}
                </button>
              ))}
            </div>

            <h3 className="support-section-title mt-4">لطفا موضوع را شرح دهید</h3>

            <Textarea
              value={text}
              onChange={setText}
              minLength={10}
              maxLength={1000}
              required
              showCounter
              className="support-textarea"
              placeholder="نوع مشکل و صفحه‌ای که در آن رخ داده را بنویسید"
              errorMessage="نظر باید بین ۱۰ تا ۱۰۰۰ کاراکتر باشد"
            />



            <label className="support-file-upload">
              <input type="file" accept=".jpg,.jpeg,.png,.gif,.webp,.pdf" onChange={handleFileChange} hidden />
              <div className="support-file-content">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#14306b" strokeWidth="2">
                  <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48" />
                </svg>
                <div className="support-file-text me-3">
                  <strong>پیوست فایل</strong>
                  <span>تصویر یا PDF، اختیاری</span>
                </div>
              </div>
              {file && <span className="support-file-name">{file.name}</span>}
            </label>

          </div>
        </div>


        <button
          className="support-submit-btn mt-auto"
          onClick={handleSubmit}
          disabled={submitting}
        >
          {submitting ? "در حال ارسال..." : "ارسال درخواست"}
        </button>
      </div>
    </>
  );
}