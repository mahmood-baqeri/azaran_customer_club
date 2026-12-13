// src/modules/faq_module/components/FaqCard.tsx
import { useNavigate } from "react-router-dom";
import { convertToJalaliDateMonth } from "../../../shared/utils/date";
import type { FAQ } from "../interface/faq.types";
import { FAQ_ROUTES } from "../routes";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";

export default function FaqCard({ faq }: { faq: FAQ }) {
     const navigate = useNavigate();

     return (
          <div className="faq-card color-primary" onClick={() => navigate(FAQ_ROUTES.detail(faq.id))}>
               <div className="faq-card-header">
                    <span className="faq-user fs-13">{faq.user.name}</span>
                    <span className="faq-date fs-11">{convertToJalaliDateMonth(faq.created_at ?? "")}</span>
               </div>
               <p className="faq-question">{faq.question}</p>
               <div className="faq-card-footer">
                    <span className="faq-answers-count fs-14">
                         <MyImage src={ICONS.messages_2} width={25} />
                         {faq.answers_count} پاسخ
                    </span>

                    <i className="icon-arrow-left-2 ml-0 fs-15 fw-900 color-primary"></i>

               </div>
          </div>
     );
}