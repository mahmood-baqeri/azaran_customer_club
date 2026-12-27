// src/modules/user_module/screen/level.screen.tsx

import Header from "../../../app/layouts/header";
import { useLevel } from "../hooks/use-level";
import "../../../shared/styles/level.css";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";
import { useEffect } from "react";
import { useLayout } from "../../../app/contexts/layout-context";

export default function LevelProfileScreen() {
     const { profile, loading, isOstadkar, isAminTojar, levelName, nature } = useLevel();

     const { setBodyClassName } = useLayout();

     useEffect(() => {
          setBodyClassName("transparent-header-page");
          return () => setBodyClassName("");   // پاک کردن موقع خروج
     }, [setBodyClassName]);


     if (loading) {
          return (
               <>
                    <Header title="سطح من" showBack showLogo={false} />
                    <p className="text-center mt-5 text-muted">در حال دریافت اطلاعات...</p>
               </>
          );
     }

     if (!profile) {
          return (
               <>
                    <Header title="سطح من" showBack showLogo={false} />
                    <p className="text-center mt-5 text-muted">اطلاعات سطح در دسترس نیست. لطفاً دوباره تلاش کنید.</p>
               </>
          );
     }

     const { levelInfo } = profile;
     const keyword = nature == "executive" ? "استادکار" : "امین تجار";

     return (
          <>
               <Header title="" showBack showLogo={false} menuBg="transparent" btnBg="white" />

               <div className="level-body">
                    <div className="level-header">
                         <div className="lh-avatar">
                              {nature == "executive" ?
                                   <>
                                        {isOstadkar
                                             ? <MyImage src={ICONS.ostadkar_2} className="w-100" />
                                             : <MyImage src={ICONS.ostadkar_1} className="w-100" />}
                                   </> : <>
                                        {isAminTojar
                                             ? <MyImage src={ICONS.bazargan_2} className="w-100" />
                                             : <MyImage src={ICONS.bazargan_1} className="w-100" />}
                                   </>
                              }
                         </div>
                         <div className="lh-info">
                              <span className="lh-name">سطح شما: {levelInfo.current_level_display}</span>

                              <div className="lh-progress-track">
                                   <div className="lh-progress-fill" style={{ width: `${levelInfo.progress_percentage}%` }} />
                                   {(isOstadkar || isAminTojar) && <MyImage src={ICONS.star_2} className="lh-progress-img" width={27} />}
                              </div>

                              <span className="lh-next-level">
                                   {(isOstadkar || isAminTojar)
                                        ? "شما جزو ۱۰٪ برتر باشگاه هستید"
                                        : `${levelInfo.points_needed_for_next.toLocaleString("fa-IR")} آذرین تا سطح ${levelName}`}
                              </span>
                         </div>
                    </div>

                    <div className="level-section mt-3">
                         <h3 className="level-section-title">مزایای سطح فعلی شما</h3>
                         <div className="perks-list">
                              {profile.activePerks.map((perk) => (
                                   <a key={perk.id} className="perk-item active" href={perk.href}>
                                        <MyImage src={perk.icon} className="perk-icon" width={30} />
                                        <span className="perk-title fw-600">{perk.title}</span>
                                        {perk.help !== "" && <span className="perk-help">{perk.help}</span>}
                                        <span className="perk-arrow">
                                             <i className="icon-arrow-left-2 color-primary fw-800"></i>
                                        </span>
                                   </a>
                              ))}
                         </div>
                    </div>

                    {profile.lockedPerks.length > 0 && (
                         <div className="level-section">
                              <p className="level-locked-hint">با رسیدن به سطح "{keyword}" باز می‌شود</p>
                              <div className="perks-list">
                                   {profile.lockedPerks.map((perk) => (
                                        <div key={perk.id} className="perk-item locked">
                                             <MyImage src={perk.icon} className="perk-icon" width={30} />
                                             <span className="perk-title fw-600">{perk.title}</span>
                                             {perk.help !== "" && <span className="perk-help">{perk.help}</span>}
                                        </div>
                                   ))}
                              </div>
                         </div>
                    )}
               </div>
          </>
     );
}