// src/modules/gift_module/screen/order_detail.screen.tsx

import { useParams } from "react-router-dom";
import Header from "../../../app/layouts/header";
import { useOrderDetail } from "../hooks/use-order-detail";
import { convertToJalaliDate } from "../../../shared/utils/date";
import "../../../shared/styles/gift.css";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";

// آیکون‌های اختصاصی هر مرحله (سمت راست)
const StepIcon = ({ type }: { type: number }) => {
     switch (type) {
          case 1: return <MyImage src={ICONS.basket_add} className="step-svg-icon" def="/assets/none.png" alt="basket" />;
          case 2: return <MyImage src={ICONS.basket_verify} className="step-svg-icon" def="/assets/none.png" alt="basket" />;
          case 3: return <MyImage src={ICONS.box} className="step-svg-icon" def="/assets/none.png" alt="" />;
          case 4: return <MyImage src={ICONS.truck_start} className="step-svg-icon" def="/assets/none.png" alt="truck" />;
          case 5: return <MyImage src={ICONS.truck_tick} className="step-svg-icon" def="/assets/none.png" alt="truck" />;
          default: return null;
     }
};

// آیکون تیک وسط دایره
const CheckIcon = () => (
     <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="20 6 9 17 4 12" />
     </svg>
);

const STATUS_ORDER = ["pending", "approved", "preparing", "shipped", "delivered"];
const STATUS_LABELS = ["ثبت سفارش", "تایید سفارش", "در حال آماده‌سازی", "ارسال شده", "تحویل به مشتری"];

export default function OrderDetailScreen() {
     const { id } = useParams<{ id: string }>();
     const orderId = id ? Number(id) : null;
     const { order, loading } = useOrderDetail(orderId);

     if (loading || !order) {
          return (
               <>
                    <Header title="وضعیت سفارش" showBack showLogo={false} />
                    <p className="text-center text-muted mt-5">در حال دریافت اطلاعات...</p>
               </>
          );
     }

     // پیدا کردن ایندکس وضعیت فعلی
     const currentStatusIndex = STATUS_ORDER.indexOf(order.status);

     // تاریخ‌های مربوط به هر مرحله (از لاگ‌ها استخراج می‌کنیم)
     const getStepDate = (status: string) => {
          if (status === "shipped" && order.sent_at) return convertToJalaliDate(order.sent_at);
          const log = order.logs?.find((l) => l.to_status === status && l.from_status !== status);
          return log && log.created_at ? convertToJalaliDate(log.created_at) : "";
     };

     return (
          <>
               <Header title="وضعیت سفارش" showBack showLogo={false} />

               <div className="p-4">
                    {["rejected", "cancelled", "returned"].includes(order.status) ? (
                         <div className="alert alert-light">
                              <strong>{order.status_display}</strong>
                              {order.rejection_reason && <p>{order.rejection_reason}</p>}
                         </div>
                    ) : <>
                    {order.carrier_display && <p>روش ارسال · {order.carrier_display}</p>}
                    <div className="timeline-wrapper">
                         {STATUS_ORDER.map((statusKey, index) => {
                              const isActive = index <= currentStatusIndex;
                              if (statusKey === "preparing" && currentStatusIndex > index && !order.logs?.some(log => log.to_status === "preparing")) return null;
                              const isLast = index === STATUS_ORDER.length - 1;
                              const stepDate = getStepDate(statusKey);

                              return (
                                   <div className="timeline-step" key={statusKey}>

                                        {/* 1. سمت راست: عنوان و آیکون */}
                                        <div className="timeline-content">
                                             <span className={`timeline-title fw-500 ${isActive ? "" : "inactive"}`}>
                                                  {STATUS_LABELS[index]}
                                                  <StepIcon type={index + 1} />
                                             </span>

                                             {/* لینک رهگیری پست فقط در مرحله تحویل به پست */}
                                             {statusKey === "shipped" && isActive && order.tracking_code && (
                                                  <span className="timeline-link" onClick={() => alert(`کد رهگیری: ${order.tracking_code}`)}>
                                                       <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" /><polyline points="15 3 21 3 21 9" /><line x1="10" y1="14" x2="21" y2="3" /></svg>
                                                       وضعیت مرسوله
                                                  </span>
                                             )}
                                        </div>

                                        {/* 2. وسط: دایره تیک و خط */}
                                        <div className="timeline-line-container">
                                             <div className={`timeline-icon-circle ${isActive ? "" : "inactive"}`}>
                                                  {isActive && <CheckIcon />}
                                             </div>
                                             {!isLast && (
                                                  <div className={`timeline-line ${isActive && index + 1 <= currentStatusIndex ? "" : "dashed"}`} />
                                             )}
                                        </div>

                                        {/* 3. سمت چپ: تاریخ */}
                                        <div className="timeline-date fw-400">{stepDate}</div>

                                   </div>
                              );
                         })}
                    </div>
                    </>}
               </div>
          </>
     );
}