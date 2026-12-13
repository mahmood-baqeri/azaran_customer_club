// src/modules/faq_module/components/AskQuestionModal.tsx

import { useState } from "react";
import type { Category } from "../interface/faq.types";
import GlobalModal from "../../../shared/components/GlobalModal";

interface Props {
     isOpen: boolean;
     onClose: () => void;
     categories: Category[];
     defaultCategoryId?: number;
     onSubmit: (question: string, categoryId: number) => Promise<boolean>;
     submitting: boolean;
}

export default function AskQuestionModal({
     isOpen,
     onClose,
     categories,
     defaultCategoryId,
     onSubmit,
     submitting,
}: Props) {
     const [question, setQuestion] = useState("");
     // ✅ مقدار اولیه undefined تا کاربر مجبور به انتخاب شود
     // (اگر defaultCategoryId پاس داده شده باشد، همان استفاده می‌شود)
     const [categoryId, setCategoryId] = useState<number | undefined>(
          defaultCategoryId
     );

     if (!isOpen) return null;

     const handleSubmit = async () => {
          if (!question.trim() || !categoryId) return;
          const success = await onSubmit(question.trim(), categoryId);
          if (success) {
               setQuestion("");
               setCategoryId(defaultCategoryId); // ریست به حالت اولیه
               onClose();
          }
     };

     return (
          <GlobalModal isOpen={isOpen} onClose={onClose}>
               <div className="ask-modal-header">
                    <h2>ثبت پرسش جدید</h2>
                    <button className="close-btn" onClick={onClose}>
                         &times;
                    </button>
               </div>

               <div className="ask-modal-body">
                    <div className="auth-label">دسته‌بندی سوال</div>
                    <div className="auth-select">
                         <select
                              value={categoryId ?? ""}
                              onChange={(e) => {
                                   const val = e.target.value;
                                   setCategoryId(
                                        val === "" ? undefined : Number(val)
                                   );
                              }}
                         >
                              {/* ✅ گزینه placeholder برای انتخاب دسته‌بندی */}
                              <option value="" disabled>
                                   انتخاب دسته‌بندی
                              </option>
                              {categories.map((c) => (
                                   <option key={c.id} value={c.id}>
                                        {c.title}
                                   </option>
                              ))}
                         </select>
                    </div>

                    <div className="auth-label" style={{ marginTop: 16 }}>
                         متن سوال
                    </div>
                    <textarea
                         className="auth-textarea"
                         value={question}
                         onChange={(e) => setQuestion(e.target.value)}
                         placeholder="سوال خود را با جزئیات کامل بنویسید..."
                         rows={4}
                    />
               </div>

               <div className="ask-modal-footer">
                    <button
                         className="auth-btn"
                         onClick={handleSubmit}
                         disabled={!question.trim() || !categoryId || submitting}
                    >
                         {submitting ? "در حال ثبت..." : "ثبت سوال و دریافت امتیاز"}
                    </button>
               </div>
          </GlobalModal>
     );
}