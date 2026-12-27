/* eslint-disable react-hooks/exhaustive-deps */
// front/src/modules/profile_module/screens/completion.screen.tsx

import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { FaChevronLeft, FaCheck } from "react-icons/fa";
import { getProfileCompletion } from "../utils/profile-completion";
import { useUser } from "../../user_module/hooks/use-user";
import { userRepository } from "../../user_module/repository/user.repository";
import Header from "../../../app/layouts/header";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";
import { MyNotification } from "../../../shared/utils/notification";
import { USER_ROUTES } from "../routes";
import "../../../shared/styles/profile.css"
import {
     ProfileFormState, EMPTY_FORM, AddressForm,
     mapFormToApiPayload, BirthDayForm, JobCertificatesForm,
} from "../components/ProfileForms";
import { getErrorMessage } from "../../../shared/api/errors";

type ModalType = "documents" | "address" | "birth_day" | null;

export default function CompletionScreen() {
     const { user, setUser } = useUser();
     const navigate = useNavigate();

     const [activeModal, setActiveModal] = useState<ModalType>(null);
     const [form, setForm] = useState<ProfileFormState>(EMPTY_FORM);
     const [saving, setSaving] = useState(false);

     // ✅ این صفحه به فیلدهای full نیاز دارد: job_certificates, has_answered_all_favorites, profile
     const fetchedFor = useRef<string | null>(null);
     const [loadingFull, setLoadingFull] = useState(false);

     useEffect(() => {
          if (!user) return;
          if (fetchedFor.current === user.uuid) return;
          if (user.stats !== undefined) {
               fetchedFor.current = user.uuid;
               return;
          }
          fetchedFor.current = user.uuid;
          setLoadingFull(true);
          userRepository.loadFullInformation()
               .then((full) => setUser(full))
               .catch((err) => console.error("[completion] full load failed:", err))
               .finally(() => setLoadingFull(false));
     }, [user?.uuid, setUser]);

     if (!user) return null;

     const activity = user.nature === "seller"
          ? { label: "فاکتور", total: user.stats?.role_activity?.kind === "factor"
               ? user.stats.role_activity.total : user.stats?.factors?.total ?? 0 }
          : user.nature === "executive"
               ? { label: "پروژه", total: user.stats?.role_activity?.kind === "project"
                    ? user.stats.role_activity.total : user.stats?.projects?.total ?? 0 }
               : null;

     const completion = getProfileCompletion(user);
     const {
          birthDate: isBirthDayComplete,
          docs: isDocsComplete,
          address: isAddressComplete,
          favorites: isFavoriteQuestionsComplete,
          complete: isFullComplete,
     } = completion;
     const fullCompleteText = `${completion.total - completion.count} مورد مانده تا دریافت هدیه `;

     const copyReferral = async () => {
          if (!user?.referral_code) return;
          try {
               await navigator.clipboard.writeText(user.referral_code);
               MyNotification("", "کد معرف کپی شد.", "success");
          } catch {
               MyNotification("", "کپی ناموفق بود.", "error");
          }
     };

     const handleOpenModal = (type: ModalType) => {
          setForm({
               ...EMPTY_FORM,
               firstname: user.firstname ?? "",
               lastname: user.lastname ?? "",
               gender: user.profile?.gender ?? "",
               mobile: user.mobile ?? "",
               birth_day: user.profile?.birth_date ? new Date(user.profile.birth_date) : null,
               national_code: user.profile?.national_code ?? "",
               address: user.profile?.address ?? "",
               post_code: user.profile?.post_code ?? "",
               province: user.profile?.province?.id ? { label: user.profile.province.name ?? "", value: user.profile.province.id } : null,
               city: user.profile?.city?.id ? { label: user.profile.city.name ?? "", value: user.profile.city.id } : null,
          });
          setActiveModal(type);
     };

     const updateForm = <K extends keyof ProfileFormState>(k: K, v: ProfileFormState[K]) =>
          setForm((prev) => ({ ...prev, [k]: v }));

     const handleSaveModal = async () => {
          // 🔒 جلوگیری از ذخیره در حالتی که اطلاعات کامل بارگذاری نشده
          if (user.stats === undefined) {
               MyNotification("", "لطفاً منتظر بارگذاری اطلاعات باشید.", "warning");
               return;
          }
          setSaving(true);
          try {
               const payload = mapFormToApiPayload(form);
               const updated = await userRepository.updateProfile(payload);
               // ✅ merge: پاسخ بک‌اند فقط base است
               setUser({ ...user, ...updated });
               MyNotification("", "اطلاعات با موفقیت ذخیره شد.", "success");
               setActiveModal(null);
          } catch (err) {
               console.error("[completion] save failed:", err);
               MyNotification("", getErrorMessage(err, "خطا در به‌روزرسانی پروفایل"), "error");
          } finally {
               setSaving(false);
          }
     };

     return (
          <>
               <Header
                    title="اطلاعات کاربری"
                    showBack={true}
                    showLogo={false}
                    menuHi="small"
                    action={
                         <a href={USER_ROUTES.profile} className="header-action-btn py-2">
                              <MyImage src={ICONS.lock_2} def="/assets/none.png" alt="settings" className="img20_20" />
                              <span className="color-primary fw-400 me-2">تنظیمات حساب</span>
                         </a>
                    }
               />
               <div className="body-section">
                    <div className="rounded-4 p-3 mb-4 text-white bg-primary">
                         <div className="d-flex justify-content-between align-items-start">
                              <div>
                                   <h6 className="fw-bold fs-17 text-white mb-2">{user.name}</h6>
                                   <p className="fs-14 fw-300 mb-0 text-white">{user.nature_display || "سطح کاردان"}</p>
                              </div>
                              <div className="d-grid">
                                   <div className="d-flex align-items-center gap-1 bg-opacity-10 px-2 py-1 rounded-pill justify-content-end">
                                        <span className="fs-14">{user.score?.current_balance?.toLocaleString() || "۰"}</span>
                                        <span className="fs-14 text-white">آذرین</span>
                                        <MyImage src={ICONS.coin_15} className="rounded-100" def="/assets/avatar.png" alt="coin" />
                                   </div>
                                   <div className="d-flex align-items-center gap-2 bg-opacity-10 rounded-2" style={{ width: "fit-content" }}>
                                        <span className="fs-14 fw-500 text-white">کد :</span>
                                        <span className="fs-13 fw-500 text-white" style={{ direction: "ltr" }}>{user.referral_code || "ثبت نشده"}</span>
                                        <button type="button" className="auth-link" onClick={copyReferral}>
                                             <MyImage src={ICONS.copy_2} def="/assets/avatar.png" alt="copy" className="img15_15" />
                                        </button>
                                   </div>
                              </div>
                         </div>
                         <div className="row m-0 mt-1"><hr /></div>
                         <div className="row">
                              {activity && (
                                   <div className="col text-center">
                                        <p className="text-light m-0 fs-14">{activity.total.toLocaleString("fa-IR")}</p>
                                        <span className="fs-15 fw-400">{activity.label}</span>
                                   </div>
                              )}
                              <div className="col text-center"><p className="text-light m-0 fs-14">{user.stats?.invitations.successful ?? 0}</p><span className="fs-15 fw-400">معرفی</span></div>
                              <div className="col text-center"><p className="text-light m-0 fs-14">{user.stats?.gallery.total ?? 0}</p><span className="fs-15 fw-400">عکس</span></div>
                              <div className="col text-center"><p className="text-light m-0 fs-14">{user.stats?.reviews.answered_count ?? 0}</p><span className="fs-15 fw-400">پرسش</span></div>
                         </div>
                    </div>

                    <h6 className="fw-bold fs-15 mb-3 color-primary text-end">اطلاعات من</h6>
                    <div className="d-flex flex-column gap-2 mb-4">
                         <CompletionCard title="تاریخ تولد" status={isBirthDayComplete ? "ویرایش" : "تکمیل نشده"} isComplete={isBirthDayComplete} onClick={() => handleOpenModal("birth_day")} />
                         <CompletionCard title="مدارک شغلی" status={isDocsComplete ? "ویرایش" : "تکمیل نشده"} isComplete={isDocsComplete} onClick={() => handleOpenModal("documents")} />
                         <CompletionCard title="آدرس و موقعیت" status={isAddressComplete ? "ویرایش" : "تکمیل نشده"} isComplete={isAddressComplete} onClick={() => handleOpenModal("address")} />
                         <CompletionCard title="علایق و سلایق" status={isFavoriteQuestionsComplete ? "ویرایش" : "تکمیل نشده"} isComplete={isFavoriteQuestionsComplete} onClick={() => navigate(USER_ROUTES.favorite)} />
                    </div>

                    <div className={`rounded-4 p-3 d-grid mb-4 ${isFullComplete ? "bg-warning" : "bg-7"}`}>
                         <div className="d-flex mb-3">
                              <div>
                                   <h6 className="fw-bold color-primary fs-17 mb-1">هدیه خوش‌آمدگویی</h6>

                                   <p className="text-muted fs-14 mb-0 lh-base">
                                        {isFullComplete ? " هدیه ات آماده سفارش شده است" : fullCompleteText}
                                   </p>

                              </div>
                              <div className="d-flex justify-content-center align-items-center rounded-3 me-auto">
                                   <MyImage src={ICONS.gift} def="/assets/none.png" alt="gift" className="w__30" />
                              </div>
                         </div>

                         {isFullComplete ?
                              // onClick={() => navigate(GIFT_ROUTES.success)}
                              <button className="btn w-100 text-white fw-bold fs-17 rounded-10 p-2 bg-primary h__50">
                                   دریافت هدیه
                              </button>
                              :
                              <button className="btn w-100 text-white fw-bold fs-17 rounded-10 p-2 bg-5 h__50">
                                   دریافت هدیه
                              </button>
                         }
                    </div>
               </div>

               {activeModal && (
                    <>
                         <div className="modal-backdrop fade show" onClick={() => setActiveModal(null)}></div>
                         <div className="modal fade show d-block" tabIndex={-1} role="dialog">
                              <div className="modal-dialog modal-dialog-centered modal-dialog-scrollable">
                                   <div className="modal-content rounded-4 border-0 overflow-unset">
                                        <div className="modal-header border-bottom-0 pb-0">
                                             <h5 className="modal-title fw-bold fs-15 color-primary">
                                                  {activeModal === "documents" && <h2 className="fw-bold fs-15 color-primary">مدارک شغلی <small className="fs-12 text-end">(بارگذاری یک مدرک کافی است.)</small></h2>}
                                                  {activeModal === "address" && "ویرایش آدرس و موقعیت"}
                                                  {activeModal === "birth_day" && "ویرایش تاریخ تولد"}
                                             </h5>
                                             <button type="button" className="btn-close" onClick={() => setActiveModal(null)} aria-label="بستن">x</button>
                                        </div>
                                        <div className="modal-body py-4 overflow-unset">
                                             {activeModal === "documents" && (
                                                  <>
                                                       <JobCertificatesForm />
                                                       <button type="button" className="auth-btn w-100 mt-3" onClick={() => setActiveModal(null)}>
                                                            ثبت مدارک
                                                       </button>
                                                  </>
                                             )}
                                             {activeModal === "address" && <AddressForm form={form} update={updateForm} />}
                                             {activeModal === "birth_day" && <BirthDayForm form={form} update={updateForm} />}
                                        </div>
                                        {activeModal !== "documents" && <div className="modal-footer border-top-0 pt-0">
                                             <button type="button" className="btn bg-primary rounded-3 fs-13" onClick={handleSaveModal} disabled={saving || loadingFull}>
                                                  {saving ? "در حال ذخیره..." : "ذخیره تغییرات"}
                                             </button>
                                        </div>}
                                   </div>
                              </div>
                         </div>
                    </>
               )}
          </>
     );
}

// ------- CompletionCard -------
const CompletionCard = ({ title, status, isComplete, onClick }: { title: string; status: string; isComplete: boolean; onClick: () => void }) => (
     <div className={`completionCard ${isComplete ? 'bg-1' : 'bg-6'}`} style={{ cursor: "pointer" }} onClick={onClick}>
          <div className="d-flex align-items-center gap-2">
               {isComplete ?
                    <>
                         <div className="rounded-circle d-flex justify-content-center align-items-center bg-success bg-opacity-10" style={{ width: 24, height: 24 }}>
                              <FaCheck size={13} className="text-white" style={{ strokeWidth: 2 }} />
                         </div>
                    </> :
                    <>
                         <div className="rounded-circle d-flex justify-content-center align-items-center bg-warning bg-opacity-10 fs-12 p-2" style={{ width: 24, height: 24 }}>
                              10+
                         </div>
                    </>}
               <div className="color-primary">
                    <p className="mb-2 fs-13 fw-bold">{title}</p >
                    {isComplete ? <p className="m-0 fs-11">تکمیل شده</p > : <p className="m-0 fs-11">تکمیل کن و 10 آذرین بگیر</p >}
               </div>
          </div>
          <div className="d-flex align-items-center gap-2">

               {isComplete
                    ? <>
                         <span className="fs-12 color-primary">{status}</span>
                         <MyImage src={ICONS.edit} def="/assets/none.png" alt="edit" width={22} />
                    </> : <FaChevronLeft size={12} className="text-muted" />}
          </div>
     </div>
);