import Header from "../../../app/layouts/header";
import { FaChevronLeft } from 'react-icons/fa';
import SliderSection from "../../settings_module/components/slider-section";
import "../../../shared/styles/home-page.css"
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";
import { GIFT_ROUTES } from "../../gift_module/routes";
import { PROMOTION_ROUTES } from "../../promotion_module/routes";
import { FAQ_ROUTES } from "../../faq_module/routes";
import { PROJECT_ROUTES } from "../../project_module/routes";
import { FACTOR_ROUTES } from "../../factor_module/routes";
import SupportModal from "../components/SupportModal";
import { useCallback, useEffect, useMemo, useState } from "react";
import { GALLERY_ROUTES } from "../../gallery_module/routes";
import { REVIEW_ROUTES } from "../../review_module/routes";
import { Link, useNavigate } from "react-router-dom";
import { LEARN_ROUTES } from "../../learn_module/routes";
import { INVITATION_ROUTES } from "../../invitation_module/routes";
import { useUser } from "../../user_module/hooks/use-user";
import { SCORE_ROUTES } from "../../score_module/routes";
import { useLayout } from "../../../app/contexts/layout-context";
import { useLevel } from "../../user_module/hooks/use-level";

export default function HomeScreen() {
     const { setBodyClassName } = useLayout();

     useEffect(() => {
          setBodyClassName("bg-4"); // کلاس دلخواه فقط برای صفحه اول
          return () => setBodyClassName("");   // پاک کردن موقع خروج
     }, [setBodyClassName]);

     return (
          <>
               <Header menuHi="big" menuBg="white" />
               <section className="bg-4 pt-3 home-page-element">
                    <SliderSection />

                    <div className="py-3">
                         <TopActionCards />
                         <EarnPointsSection />
                         <GiftsSection />
                         <SupportSection />
                    </div>
               </section>
          </>
     );
}


// ==========================================
// ۱. کامپوننت باکس‌های بالایی (ثبت پروژه و چالش روز)
// ==========================================
const TopActionCards = () => {
     const { user } = useUser();
     return (
          <>
               <div className="row g-3 mb-4 rtl">
                    {/* چالش روز */}
                    <div className="col-6">
                         <Link to="/weekly-challenges" className="action-card bg-warning text-dark h-90 p-3 rounded-4 d-flex flex-column justify-content-between">
                              <div className="d-flex justify-content-between align-items-start mb-2">
                                   <MyImage src={ICONS.calendar} def="/assets/none.png" alt="photo" width={35} />
                                   <div className="chalaneg-date">
                                        <MyImage src={ICONS.fire} def="/assets/none.png" alt="photo" width={10} />
                                        <span className="fs-12 fw-400 me-2">5 روز پیاپی</span>
                                   </div>
                              </div>
                              <h6 className="fw-bold mb-2 fs-16">چالش‌ روز</h6>
                              <p className="small mb-0 fs-15 text-dark opacity-75 fw-400">هر روز امتیاز بگیر</p>
                         </Link>
                    </div>

                    {/*   ثبت پروژه و فاکتور */}
                    <div className="col-6">
                         <a href={user?.nature == "executive" ? PROJECT_ROUTES.list : FACTOR_ROUTES.list} className="action-card bg-warning text-dark h-90 p-3 rounded-4 d-flex flex-column justify-content-between">
                              <div className="d-flex justify-content-between align-items-start mb-2">
                                   <MyImage src={ICONS.project} def="/assets/none.png" alt="photo" width={35} />
                              </div>
                              {user?.nature == "executive" ?
                                   <>
                                        <h6 className="fw-bold mb-2 fs-16">ثبت پروژه</h6>
                                        <p className="small mb-0 fs-15 text-dark opacity-75 fw-400">پروژه‌ات را ثبت کن</p>
                                   </> : <>
                                        <h6 className="fw-bold mb-2 fs-16">ثبت فاکتور</h6>
                                        <p className="small mb-0 fs-15 text-dark opacity-75 fw-400">فاکتورت را ثبت کن</p>
                                   </>
                              }
                         </a>
                    </div>
               </div>

          </>
     );
};

// ==========================================
// ۲. کامپوننت سکشن «کسب امتیاز»
// ==========================================
const EarnPointsSection = () => {
     const { nature } = useLevel();
     const gallery_title = nature == "executive" ? "گالری مجریان" : "گالری فروشندگان"

     const items = [
          { title: 'پرسش از اهل فن', icon: ICONS.question, width: 27, href: FAQ_ROUTES.list },
          { title: gallery_title, icon: ICONS.gallery, width: 24, href: GALLERY_ROUTES.list },
          { title: 'معرفی همکاران', icon: ICONS.user, width: 33, href: INVITATION_ROUTES.list },
          { title: 'نظرسنجی', icon: ICONS.notebook, width: 23, href: REVIEW_ROUTES.main },
     ];

     return (
          <div className="mb-4 rtl ">
               <div className="d-flex justify-content-between align-items-center mb-2">
                    <h6 className="fw-bold mb-0 fs-16">کسب امتیاز</h6>
                    <Link to={SCORE_ROUTES.history} className="text-decoration-none  d-flex align-items-center gap-1 fw-500 fs-12 color-primary">
                         <span className="fs-15 mb-0">  سوابق امتیاز</span>
                         <FaChevronLeft size={12} />
                    </Link>
               </div>
               <div className="bg-white rounded-4 p-3">
                    <div className="row g-3">
                         {items.map((item, index) => (
                              <Link className="col-6" key={index} to={item.href}>
                                   <div className={`d-flex align-items-center justify-content-between1 pe-3 py-3 rounded-15 bg-6 h__60`}>
                                        <MyImage src={item.icon} def="/assets/none.png" alt="photo" width={item.width} />

                                        <span className="fs-13 fw-600 color-primary ps-0 me-2">{item.title}</span>
                                   </div>
                              </Link>
                         ))}
                    </div>
               </div>
          </div>
     );
};

// ==========================================
// ۳. کامپوننت سکشن «هدایا»
// ========================================== 
const GiftsSection = () => {
     return (
          <div className="mb-4 rtl">
               <div className="d-flex justify-content-between align-items-center mb-2">
                    <h6 className="fw-bold mb-0 fs-16">هدایا</h6>
                    <Link to={GIFT_ROUTES.orders} className="text-decoration-none  d-flex align-items-center gap-1 fw-500 fs-12 color-primary">
                         <span className="fs-15 mb-0">  سوابق هدایا</span>
                         <FaChevronLeft size={12} />
                    </Link>
               </div>
               <div className="bg-white rounded-4 p-3">
                    <div className="row g-3">
                         <div className="col-6">
                              <Link to={GIFT_ROUTES.list} className="d-flex align-items-center p-3 rounded-4 bg-6 h__60 ps-0" style={{ gap: 12 }}>
                                   <MyImage src={ICONS.gift} def="/assets/none.png" alt="photo" width={25} />
                                   <span className="fs-13 fw-600 color-primary">ویترین هدایا</span>
                              </Link>
                         </div>
                         <div className="col-6 pl-0">
                              <Link to={PROMOTION_ROUTES.list} className="d-flex align-items-center p-3 rounded-4 bg-6 h__60 ps-0" style={{ gap: 12 }}>
                                   <MyImage src={ICONS.ads} def="/assets/none.png" alt="photo" width={33} />
                                   <span className="fs-13 fw-600 color-primary">اقلام تبلیغاتی</span>
                              </Link>
                         </div>
                    </div>
               </div>
          </div>
     );
};

// ==========================================
// ۴. کامپوننت سکشن «پشتیبانی»
// ==========================================
const SupportSection = () => {
     const [showGuideModal, setShowGuideModal] = useState(false);
     const navigate = useNavigate();

     const openSupportChat = useCallback(() => {
          setShowGuideModal(true);
     }, []);

     const openGuide = useCallback(() => {
          // 🔍 دیباگ — بعد از حل مشکل پاکش کن
          console.log("LEARN_ROUTES:", LEARN_ROUTES);
          console.log("Target path:", LEARN_ROUTES?.list);

          const path = LEARN_ROUTES?.list;
          if (typeof path !== "string" || path.length === 0) {
               console.error("❌ LEARN_ROUTES.list معتبر نیست:", path);
               return;
          }
          navigate(path);
     }, [navigate]);   // 👈 navigate در deps

     const items = useMemo(
          () => [
               {
                    title: "پشتیبانی",
                    icon: ICONS.support_2,
                    withd: 27,
                    onClick: openSupportChat,
               },
               {
                    title: "راهنمای باشگاه",
                    icon: ICONS.help,
                    withd: 30,
                    onClick: openGuide,
               },
          ],
          [openSupportChat, openGuide],
     );

     return (
          <>
               <div className="mb-4">
                    <h6 className="fw-bold fs-16 mb-3">پشتیبانی</h6>
                    <div className="bg-white rounded-4 overflow-hidden px-4 w-100">
                         {items.map((item, index) => (
                              <div
                                   key={item.title}
                                   role="button"
                                   tabIndex={0}
                                   className={`d-flex align-items-center justify-content-between py-3 w-100 ${index !== items.length - 1 ? "border-bottom" : ""}`}
                                   style={{ cursor: "pointer" }}
                                   onClick={item.onClick}
                                   onKeyDown={(e) => {
                                        if (e.key === "Enter" || e.key === " ") {
                                             e.preventDefault();
                                             item.onClick();
                                        }
                                   }}
                              >
                                   <div className="d-flex align-items-center gap-3">
                                        <MyImage
                                             src={item.icon}
                                             def="/assets/none.png"
                                             alt={item.title}
                                             width={item.withd}
                                        />
                                        <span className="fs-15 fw-600 color-primary">{item.title}</span>
                                   </div>
                                   <FaChevronLeft className="text-muted" size={14} />
                              </div>
                         ))}
                    </div>
               </div>

               <SupportModal
                    isOpen={showGuideModal}
                    onClose={() => setShowGuideModal(false)}
               />
          </>
     );
};