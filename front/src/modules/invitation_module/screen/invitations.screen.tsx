// src/modules/invitation_module/screen/invitations.screen.tsx

import Header from "../../../app/layouts/header";
import { useUser } from "../../user_module/hooks/use-user";
import { useInvitations } from "../hooks/use-invitations";
import { DOMAIN } from "../../../shared/constants/env";
import { MyNotification } from "../../../shared/utils/notification";
import "../../../shared/styles/invitation.css";
import { ICONS } from "../../../shared/constants/icons";
import MyImage from "../../../shared/components/image-show";
import { useLayout } from "../../../app/contexts/layout-context";
import { useEffect } from "react";

export default function InvitationsScreen() {


     const { setBodyClassName } = useLayout();

     useEffect(() => {
          setBodyClassName("transparent-header-page");
          return () => setBodyClassName("");   // پاک کردن موقع خروج
     }, [setBodyClassName]);


     const { user } = useUser();

     const { invitations, loading } = useInvitations();

     // محاسبه تعداد دعوت‌شدگان و سکه‌های گرفته شده
     const totalInvited = invitations.length;
     const totalRewarded = invitations.filter((inv) => inv.is_rewarded).length;
     const totalCoins = totalRewarded * 20; // فرض: به ازای هر نفر ۲۰ سکه

     const referralCode = user?.referral_code || "-----";

     const full = (p: string | null | undefined) =>
          p ? (p.startsWith("http") ? p : `${DOMAIN}${p}`) : undefined;

     const handleCopyCode = () => {
          if (!referralCode) return;
          navigator.clipboard.writeText(referralCode);
          MyNotification("", "کد معرف کپی شد", "success");
     };

     if (!user) return;
     const username =
          [user?.firstname, user?.lastname].filter(Boolean).join(" ") ||
          user?.mobile ||
          "";
     const sms = `همکار گرامی\n
          ${username} شما را به عضویت در باشگاه مشتریان آذر دعوت کرده است.\n
          با ثبت‌نام از طریق کد معرف زیر، ۲۰ امتیاز خوش‌آمدگویی دریافت کنید و از هدایا و مزایای اختصاصی باشگاه بهره‌مند شوید.
          \n
          کد معرف: ${user.referral_code}
          \n
          لینک عضویت:
          \n
          ${window.location.origin}
          `;

     const inviteMessage = user?.referral_code ? sms : "";
     const isIOS = /iPhone|iPad|iPod/.test(navigator.userAgent)
          || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
     const smsLink = `sms:${isIOS ? "&" : "?"}body=${encodeURIComponent(inviteMessage)}`;

     return (
          <>
               <Header showBack showLogo={false} menuBg="transparent" />

               <div className="inv-body display-grid-wrapper">

                    <MyImage src={ICONS.invitation_header} className="w-100 banner" />

                    <div className="body-section pt-4 display-grid">

                         <div className="">
                              {/* ✅ کارت خلاصه (Summary Card) */}
                              <div className="inv-card">
                                   <div className="inv-card-header">
                                        <h2 className="inv-card-title fs-16 fw-600">همکاران دعوت شده: {totalInvited.toLocaleString("fa-IR")}</h2>
                                        {totalCoins > 0 && (
                                             <span className="inv-badge">
                                                  <MyImage src={ICONS.coin} className="w__20 ms-1" />
                                                  <span className="fs-13 color-primary fw-500">{totalCoins.toLocaleString("fa-IR")} سکه دریافت شد</span>

                                             </span>
                                        )}
                                   </div>

                                   <div className="inv-avatars-row">
                                        {loading ? (
                                             <p className="text-muted fs-14">در حال بارگذاری...</p>
                                        ) : invitations.length === 0 ? (
                                             <p className="text-muted fs-14">هنوز کسی را دعوت نکرده‌اید.</p>
                                        ) : (
                                             invitations.map((inv) => (
                                                  <div key={inv.id} className="inv-avatar-item">
                                                       <div className="inv-avatar-wrap">
                                                            {inv.user?.avatar ? (
                                                                 <img src={full(inv.user.avatar)} alt={inv.user.name} className="inv-avatar-img" />
                                                            ) : (
                                                                 <div className="inv-avatar-placeholder">
                                                                      <svg width="24" height="24" viewBox="0 0 24 24" fill="#a0aec0" stroke="none"><circle cx="12" cy="8" r="4" /><path d="M4 20c0-4.4 3.6-8 8-8s8 3.6 8 8" /></svg>
                                                                 </div>
                                                            )}

                                                            {/* نشان تایید (تیک سبز) */}
                                                            {inv.is_registered && (
                                                                 <div className="inv-avatar-check">
                                                                      <svg width="12" height="12" viewBox="0 0 24 24" fill="#fff" stroke="#10b981" strokeWidth="3"><polyline points="20 6 9 17 4 12" /></svg>
                                                                 </div>
                                                            )}
                                                       </div>

                                                       {/* نمایش شماره یا نام */}
                                                       <span className="inv-avatar-name">
                                                            {inv.user?.name || inv.invited_mobile}
                                                       </span>

                                                       {/* نمایش سکه برای جوایز */}
                                                       {inv.is_rewarded && (
                                                            <div className="inv-avatar-coin">
                                                                 <img src="/assets/coin_15.png" alt="coin" width={12} height={12} />
                                                                 <span>۲۰</span>
                                                            </div>
                                                       )}
                                                  </div>
                                             ))
                                        )}
                                   </div>

                                   <p className="inv-hint">
                                        بعد از تایید مدارک شغلی همکاران معرفی شده، ۲۰ امتیاز به حساب شما واریز می‌شود.
                                   </p>
                              </div>



                              {/* ✅ کد معرف */}
                              <div className="inv-code-box">
                                   <span className="inv-code-label">کد معرف:</span>
                                   <div className="inv-code-value" onClick={handleCopyCode}>
                                        <span style={{ direction: "ltr" }}>{referralCode}</span>
                                        <MyImage src={ICONS.copy} width={22} />
                                   </div>
                              </div>

                         </div>

                         {/* ✅ دکمه ارسال پیامک */}
                         {inviteMessage && (
                              <a
                                   className="auth-btn mt-3 d-flex align-items-center justify-content-center display-grid-end-section"
                                   href={smsLink}
                                   onClick={() => {
                                        void navigator.clipboard?.writeText(inviteMessage).catch(() => undefined);
                                   }}
                              >
                                   ارسال پیامک دعوت
                              </a>
                         )}
                    </div>
               </div>
          </>
     );
}