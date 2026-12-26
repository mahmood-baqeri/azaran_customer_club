import { Link } from "react-router-dom";
import { useState } from "react";
import { FaChevronLeft, FaSearch } from "react-icons/fa";
import Header from "../../../app/layouts/header";
// import { handel_photo_address } from "../../../shared/utils/handler";
import { convertToJalaliDateMonth } from "../../../shared/utils/date";
// import { useSettings } from "../../settings_module/hooks/use-settings";
import type { SupportStatus } from "../interface/support.types";
import { useTickets } from "../hooks/use-tickets";
import { SUPPORT_ROUTES } from "../routes";
import "../../../shared/styles/support.css";

const statusLabels: Record<SupportStatus, string> = {
     open: "در انتظار پاسخ",
     in_progress: "در حال بررسی",
     resolved: "پاسخ داده شده",
     closed: "بسته شده",
};

const normalize = (text: string) => text.trim().toLowerCase()
     .replace(/[۰-۹]/g, digit => String(digit.charCodeAt(0) - 1776))
     .replace(/[٠-٩]/g, digit => String(digit.charCodeAt(0) - 1632))
     .replace(/ي/g, "ی").replace(/ك/g, "ک");

export default function TicketsListScreen() {
     // const { settings } = useSettings();
     const { tickets, loading, error } = useTickets();
     const [search, setSearch] = useState("");
     const query = normalize(search);
     const visibleTickets = tickets.filter(ticket =>
          normalize(ticket.subject).includes(query) || String(ticket.id).includes(query),
     );

     return <>
          <Header title="سوابق پیام‌ها" showBack showLogo={false} btnBg="lightBlue" backTo={SUPPORT_ROUTES.create} />
          <main className="support-history-page" dir="rtl">
               <label className="support-history-search">
                    <FaSearch aria-hidden="true" />
                    <input type="search" aria-label="جست‌وجوی موضوع یا شماره پیگیری"
                         placeholder="جست‌وجوی موضوع یا شماره پیگیری" value={search}
                         onChange={event => setSearch(event.target.value)} />
               </label>
               {loading && <p role="status">در حال بارگذاری…</p>}
               {error && <p role="alert">{error}</p>}
               {!loading && !error && visibleTickets.length === 0 && (
                    <p className="text-muted">{query ? "تیکتی مطابق جست‌وجو پیدا نشد." : "هنوز پیامی ثبت نکرده‌اید."}</p>
               )}
               {visibleTickets.map(ticket => {
                    const unread = ticket.has_unread_reply;
                    const status = ticket.status;
                    const date = ticket.last_message_at ?? ticket.created_at;
                    return <article className={`support-history-card${unread ? " is-unread" : ""}`} key={ticket.id}>
                         <div className="support-history-row">
                              <span className="support-history-number">پیگیری {ticket.id.toLocaleString("fa-IR", { useGrouping: false })}</span>
                              <span className={`support-history-status is-${status}`}>{statusLabels[status]}</span>
                         </div>
                         <h2>{ticket.subject}</h2>
                         <div className="support-history-row support-history-footer">
                              <span>{ticket.category_display}{date && ` · ${convertToJalaliDateMonth(date).replace(/ \d{4}$/, "").replace(/\d/g, digit => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)])}`}</span>
                              <Link className="support-history-open" to={SUPPORT_ROUTES.detail(ticket.id)}>
                                   {unread ? "پاسخ جدید" : "مشاهده"}
                                   <FaChevronLeft aria-hidden="true" />
                              </Link>
                         </div>
                    </article>;
               })}
          </main>
     </>;
}
