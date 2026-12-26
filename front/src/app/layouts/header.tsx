// import { createPortal } from "react-dom";
// src/app/layouts/header.tsx

import { useEffect, useRef, useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { useSettings } from "../../modules/settings_module/hooks/use-settings";
import { useAuth } from "../../modules/auth_module/hooks/use-auth";
import { useUser } from "../../modules/user_module/hooks/use-user";
import { DOMAIN } from "../../shared/constants/env";
import SidebarMenu from "./sidebar-menu";
import "../../shared/styles/header.css";
import { ICONS } from "../../shared/constants/icons";
import { SCORE_ROUTES } from "../../modules/score_module/routes";
import { BsChevronRight } from "react-icons/bs";
import UserAvatar from "../../shared/components/user-avatar";


type MenuBg = "white" | "transparent" | "gray";
type BtnBg = "white" | "gray" | "lightBlue";
type MenuHeight = "big" | "small";

interface HeaderProps {
     /** عنوان وسط هدر (اختیاری) */
     title?: string;
     /** نمایش دکمه بازگشت (اختیاری، پیش‌فرض false) */
     showBack?: boolean;
     /** نمایش لوگو (اختیاری، پیش‌فرض true) */
     showLogo?: boolean;
     /** مسیر بازگشت؛ اگر مشخص نشود از تاریخچه مرورگر استفاده می‌شود */
     backTo?: string;
     /** رنگ پس‌زمینه دکمه منو (آواتار) — سفید یا شفاف */
     menuBg?: MenuBg;

     btnBg?: BtnBg;

     menuHi?: MenuHeight;

     action?: React.ReactNode;
}


function HeaderPosition({ children, size = "big" }: { children: ReactNode; size?: string; }) {
     const [mobile, setMobile] = useState(() => window.matchMedia("(max-width: 767px)").matches);

     useEffect(() => {
          const query = window.matchMedia("(max-width: 767px)");
          const update = () => setMobile(query.matches);
          query.addEventListener("change", update);
          update();
          return () => query.removeEventListener("change", update);
     }, []);

     if (!mobile) return children;

     return (
          <>
               <div className={`header-mobile-spacer header-area-height--${size}`} aria-hidden="true" />
               <div className="header-mobile-fixed" dir="rtl">
                    {children}
               </div>
          </>
     );
}


export default function Header({ title, showBack = false, backTo, showLogo = true, menuBg = "white", btnBg = "gray", menuHi = "small", action }: HeaderProps) {
     const navigate = useNavigate();
     const { settings } = useSettings();
     const { user } = useUser();
     const { logout } = useAuth();
     const menuButton = useRef<HTMLButtonElement>(null);
     const [isMenuOpen, setIsMenuOpen] = useState(false);
     const closeMenu = () => setIsMenuOpen(false);
     const handleLogout = () => {
          setIsMenuOpen(false);
          setTimeout(() => logout(), 280);
     };

     const handleBack = (): void => {
          if (backTo) {
               navigate(backTo);
          } else {
               navigate(-1);
          }
     };

     const displayName = user?.name || "کاربر عزیز";

     const avatarRaw = user?.avatar ?? null;

     const displayScore: string | number = user?.score && typeof user.score === "object" ? user.score.current_balance ?? 0 : 0;

     const logo = settings?.Logo;

     if (!user && !settings) {
          return (
               <HeaderPosition>
                    <div className="header-area">
                         <div className="container header-inner">
                              <div className="header-side header-side--start">
                                   <div className="skeleton-avatar" />
                              </div>
                              <div className="header-center" />
                              <div className="header-side header-side--end">
                                   <div className="skeleton-logo" />
                              </div>
                         </div>
                    </div>
               </HeaderPosition>
          );
     }

     return (
          <>
               <HeaderPosition size={menuHi}>
                    <div className={`header-area header-area--${menuBg} header-area-height--${menuHi}`}>
                         <div className={`container header-inner ${!showBack ? "header-inner-grid" : ""}`}>
                              {/* سمت راست: دکمه بازگشت یا منو/آواتار */}
                              <div className="header-side header-side--start">
                                   {showBack ? (
                                        <button
                                             type="button"
                                             className={`back-button header-back-btn--${btnBg}`}
                                             onClick={handleBack}
                                             aria-label="بازگشت"
                                        >
                                             {/* <i className="icon-arrow-right-3 fw-900"></i> */}

                                             <BsChevronRight />
                                        </button>
                                   ) : (
                                        <div className="menu-btn">
                                             <button
                                                  type="button"
                                                  className="menu-toggle"
                                                  ref={menuButton}
                                                  onClick={() => setIsMenuOpen(open => !open)}
                                                  aria-label="باز کردن منو"
                                                  aria-expanded={isMenuOpen}
                                             >
                                                  <UserAvatar avatar={avatarRaw} />
                                             </button>

                                             <div className="user-info">
                                                  <h1>{user?.name}</h1>
                                                  <div>
                                                       <span className="job">{user?.level?.current_level_display}</span>
                                                       <a href={SCORE_ROUTES.history} className="score">{user?.score?.current_balance?.toLocaleString() || "۰"}</a>
                                                       <img src={ICONS.coin_15} alt="coin" className="w__18" />
                                                  </div>

                                             </div>
                                        </div>
                                   )}
                              </div>

                              {/* وسط: تایتل */}
                              <div className="header-center">
                                   {title ? (
                                        <h1 className="header-title color-primary" title={title}>
                                             {title}
                                        </h1>
                                   ) : null}
                              </div>

                              {/* سمت چپ: لوگو */}
                              {showLogo ? <>
                                   <div className="header-side header-side--end">
                                        <div className="logo-wrapper">
                                             <a href="/" aria-label="خانه">
                                                  {logo && <img src={DOMAIN + logo} alt="logo" />}
                                             </a>
                                        </div>
                                   </div>
                              </> : (action ? action : "")
                              }
                         </div>
                    </div>

                    <SidebarMenu
                         anchorRef={menuButton}
                         isOpen={isMenuOpen}
                         onClose={closeMenu}
                         displayName={displayName}
                         displayScore={displayScore}
                         displayAvatar={typeof avatarRaw === "string" ? avatarRaw : undefined}
                         onLogout={handleLogout}
                    />

               </HeaderPosition>


          </>
     );
}