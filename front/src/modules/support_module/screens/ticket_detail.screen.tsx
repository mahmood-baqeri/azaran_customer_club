import { useEffect, useRef, useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";
import { FaPaperclip, FaPaperPlane } from "react-icons/fa";
import Header from "../../../app/layouts/header";
import { getErrorMessage } from "../../../shared/api/errors";
import { convertToJalaliDateTime } from "../../../shared/utils/date";
import { handel_photo_address } from "../../../shared/utils/handler";
import { supportRepository } from "../repository/support.repository";
import type { SupportTicket } from "../interface/support.types";
import { SUPPORT_ROUTES } from "../routes";
import "../../../shared/styles/support.css";

const MAX_MESSAGE_LENGTH = 1000;
const POLL_INTERVAL = 5000;
const MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024;

function TicketChat({ id }: { id: number }) {
     const [ticket, setTicket] = useState<SupportTicket>();
     const [text, setText] = useState("");
     const [file, setFile] = useState<File | null>(null);
     const [error, setError] = useState("");
     const [sending, setSending] = useState(false);
     const input = useRef<HTMLInputElement>(null);
     const messages = useRef<HTMLDivElement>(null);
     const pending = useRef(false);

     const revision = useRef(0);
     const followLatest = useRef(true);
     const previousLastId = useRef<number | undefined>(undefined);
     const [hasNewMessages, setHasNewMessages] = useState(false);
     const lastId = ticket?.messages?.[ticket.messages.length - 1]?.id;

     useEffect(() => {
          let active = true;
          let timer: number | undefined;
          let loaded = false;
          async function refresh(initial = false) {
               if (!active) return;
               const version = revision.current;
               if (!pending.current && (!document.hidden || initial)) {
                    try {
                         const data = await supportRepository.getTicket(id);
                         if (active && version === revision.current && !pending.current) {
                              if (!loaded) setError("");
                              loaded = true;
                              setTicket(data);
                         }
                    } catch (failure) {
                         if (active && initial) setError(getErrorMessage(failure, "دریافت گفتگو ناموفق بود."));
                    }
               }
               if (active) timer = window.setTimeout(() => void refresh(), POLL_INTERVAL);
          }
          void refresh(true);
          return () => {
               active = false;
               window.clearTimeout(timer);
          };
     }, [id]);

     function scrollToLatest() {
          const viewport = messages.current;
          if (viewport) viewport.scrollTop = viewport.scrollHeight;
          followLatest.current = true;
          setHasNewMessages(false);
     }

     useEffect(() => {
          if (lastId === undefined || lastId === previousLastId.current) return;
          previousLastId.current = lastId;
          if (followLatest.current) scrollToLatest();
          else setHasNewMessages(true);
     }, [lastId]);

     function trackScroll() {
          const viewport = messages.current;
          if (!viewport) return;
          followLatest.current = viewport.scrollHeight - viewport.scrollTop - viewport.clientHeight < 48;
          if (followLatest.current) setHasNewMessages(false);
     }

     function clearFile() {
          setFile(null);
          if (input.current) input.current.value = "";
     }

     async function send(event: FormEvent<HTMLFormElement>) {
          event.preventDefault();
          if (pending.current || !ticket || ticket.status === "closed") return;
          const messageText = text.trim();
          if (!messageText) {
               setError("لطفاً متن پیام را وارد کنید.");
               return;
          }
          pending.current = true;
          revision.current++;
          setSending(true);
          setError("");
          const data = new FormData();
          data.append("text", messageText);
          if (file) data.append("file", file);
          try {
               const message = await supportRepository.sendMessage(id, data);
               followLatest.current = true;
               setTicket(current => current ? {
                    ...current,
                    status: ticket.status === "resolved" ? "open" : ticket.status,
                    status_display: ticket.status === "resolved" ? "در انتظار پاسخ" : ticket.status_display,
                    messages: [...(current.messages ?? []), message],
               } : current);
               setText("");
               clearFile();
          } catch (failure) {
               setError(getErrorMessage(failure, "ارسال پیام ناموفق بود."));
          } finally {
               pending.current = false;
               setSending(false);
          }
     }

     return <main className="support-chat" dir="rtl">
          {!ticket && !error && <p role="status">در حال دریافت گفتگو…</p>}
          {ticket && <>
               <div className="support-chat__heading">
                    <div><h2>{ticket.subject}</h2><small>پیگیری {id.toLocaleString("fa-IR", { useGrouping: false })}</small></div>
                    <span className={`support-history-status is-${ticket.status}`}>{ticket.status_display}</span>
               </div>
               <div className="support-chat__messages" ref={messages} onScroll={trackScroll} role="log" aria-label="پیام‌های گفتگو">
                    {ticket.messages?.map(message => (
                         <article className={`support-chat__bubble ${message.is_admin_reply ? "is-agent" : "is-mine"}`} key={message.id}>
                              <strong>{message.is_admin_reply ? "پشتیبانی" : "شما"}</strong>
                              {message.text && <p>{message.text}</p>}
                              {message.file && <a className="support-chat__attachment" href={handel_photo_address(message.file)}
                                   target="_blank" rel="noreferrer"><FaPaperclip aria-hidden="true" /> مشاهدهٔ پیوست</a>}
                              <small>{convertToJalaliDateTime(message.created_at ?? "")}</small>
                         </article>
                    ))}
               </div>
               {hasNewMessages && <button className="btn btn-sm btn-outline-primary mb-2"
                    type="button" onClick={scrollToLatest}>رفتن به پیام جدید</button>}
               {ticket.status === "closed" ? <p className="support-chat__closed">این گفتگو بسته شده است.</p> : (
                    <form className="support-chat__composer" onSubmit={send}>
                         {file && <div className="support-chat__file">
                              <span>{file.name}</span>
                              <button type="button" className="btn btn-sm btn-outline-secondary" disabled={sending} onClick={clearFile}>حذف</button>
                         </div>}
                         <div className="support-chat__controls">
                              <label className="support-chat__attach" aria-label="انتخاب پیوست">
                                   <FaPaperclip aria-hidden="true" />
                                   <input ref={input} type="file" accept=".jpg,.jpeg,.png,.gif,.webp,.pdf" disabled={sending}
                                        onChange={event => {
                                             const next = event.target.files?.[0] ?? null;
                                             if (next && !/\.(jpe?g|png|gif|webp|pdf)$/i.test(next.name)) {
                                                  clearFile();
                                                  setError("فقط تصویر JPG، PNG، GIF، WebP یا فایل PDF قابل ارسال است.");
                                             } else if (next && next.size === 0) {
                                                  clearFile();
                                                  setError("فایل انتخاب‌شده خالی است.");
                                             } else if (next && next.size > MAX_ATTACHMENT_BYTES) {
                                                  clearFile();
                                                  setError("حجم پیوست باید حداکثر ۵ مگابایت باشد.");
                                             } else {
                                                  setFile(next);
                                                  setError("");
                                             }
                                        }} />
                              </label>
                              <textarea rows={1} maxLength={MAX_MESSAGE_LENGTH}
                                   placeholder="پیام خود را بنویسید…" aria-label="متن پیام"
                                   value={text} onChange={event => setText(event.target.value)} disabled={sending} />
                              <button type="submit" className="support-chat__send"
                                   aria-label={sending ? "در حال ارسال" : "ارسال پیام"}
                                   title={sending ? "در حال ارسال" : "ارسال پیام"}
                                   disabled={sending}>
                                   {sending ? <span className="spinner-border spinner-border-sm" aria-hidden="true" /> : <FaPaperPlane aria-hidden="true" />}
                              </button>
                         </div>
                    </form>
               )}
          </>}
          {error && <p role="alert" className="text-danger mt-2">{error}</p>}
     </main>;
}

export default function TicketDetailScreen() {
     const { id } = useParams();
     const ticketId = Number(id);
     return <>
          <Header title="گفتگو با پشتیبانی" showBack showLogo={false} btnBg="lightBlue" backTo={SUPPORT_ROUTES.list} />
          {Number.isSafeInteger(ticketId) && ticketId > 0
               ? <TicketChat key={ticketId} id={ticketId} />
               : <p className="support-chat" role="alert">شمارهٔ تیکت معتبر نیست.</p>}
     </>;
}
