// src/modules/faq_module/components/BottomInputBar.tsx
import { useState, useRef, useEffect } from "react";

interface Props {
     placeholder: string;
     onSubmit: (text: string) => Promise<boolean>;
     submitting: boolean;
}

export default function BottomInputBar({ placeholder, onSubmit, submitting }: Props) {
     const [text, setText] = useState("");
     const textareaRef = useRef<HTMLTextAreaElement>(null);

     const isDisabled = !text.trim() || submitting;

     // تنظیم ارتفاع خودکار textarea هنگام تایپ
     useEffect(() => {
          if (textareaRef.current) {
               textareaRef.current.style.height = "auto"; // ریست ارتفاع
               textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 120)}px`; // حداکثر ۱۲۰ پیکسل
          }
     }, [text]);

     const handleSubmit = async () => {
          if (isDisabled) return;
          const success = await onSubmit(text.trim());
          if (success) {
               setText("");
               // بعد از ارسال، ارتفاع را ریست کن
               if (textareaRef.current) textareaRef.current.style.height = "auto";
          }
     };

     const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
          // ارسال با Enter (بدون Shift)
          if (e.key === "Enter" && !e.shiftKey) {
               e.preventDefault(); // جلوگیری از رفتن به خط بعد
               handleSubmit();
          }
          // با Shift + Enter به صورت پیش‌فرض خط جدید ایجاد می‌شود (نیازی به کد نیست)
     };

     return (
          <div className="faq-bottom-bar">
               <textarea
                    ref={textareaRef}
                    className="faq-input"
                    placeholder={placeholder}
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    onKeyDown={handleKeyDown}
                    rows={1} // شروع با یک خط
               />

               <button
                    className={`faq-send-btn ${isDisabled ? "disabled" : ""}`}
                    onClick={handleSubmit}
                    disabled={isDisabled}
                    aria-label="ارسال"
               >
                    {/* آیکون ارسال (فلش داخل دایره) مشابه تصویر */}
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                         <path d="M19 12H5M12 19l-7-7 7-7" />
                    </svg>
                    {/* یا اگر آیکون SVG دارید:
                    <MyImage src={ICONS.send} width={20} />
                    */}
               </button>
          </div>
     );
}