import { useState, type FormEvent } from "react";
import { getErrorMessage } from "../../../shared/api/errors";
import { MyNotification } from "../../../shared/utils/notification";
import { userRepository } from "../repository/user.repository";

export default function ChangePasswordForm() {
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState("");

     async function submit(event: FormEvent<HTMLFormElement>) {
          event.preventDefault();
          if (saving) return;
          const form = event.currentTarget;
          const fields = new FormData(form);
          const currentPassword = String(fields.get("currentPassword") ?? "");
          const newPassword = String(fields.get("newPassword") ?? "");
          const confirmPassword = String(fields.get("confirmPassword") ?? "");
          if (!currentPassword || !newPassword || !confirmPassword) {
               setError("هر سه فیلد رمز عبور را وارد کنید.");
               return;
          }
          if (newPassword !== confirmPassword) {
               setError("رمز جدید و تکرار آن یکسان نیستند.");
               return;
          }

          setSaving(true);
          setError("");
          try {
               await userRepository.changePassword(fields);
               form.reset();
               MyNotification("", "رمز عبور تغییر کرد.", "success");
          } catch (failure) {
               setError(getErrorMessage(failure, "تغییر رمز عبور ناموفق بود."));
          } finally {
               setSaving(false);
          }
     }

     return (
          <section className="profile-password mb-5">
               <h2 className="profile-password__title">تغییر رمز عبور</h2>
               <form className="profile-password__form" onSubmit={submit}>
                    <label className="profile-password__field">رمز فعلی
                         <input className="profile-password__input" type="password" dir="ltr" name="currentPassword" autoComplete="current-password" required />
                    </label>
                    <label className="profile-password__field">رمز جدید
                         <input className="profile-password__input" type="password" dir="ltr" name="newPassword" autoComplete="new-password" required />
                    </label>
                    <label className="profile-password__field">تکرار رمز جدید
                         <input className="profile-password__input" type="password" dir="ltr" name="confirmPassword" autoComplete="new-password" required />
                    </label>
                    {error && <p className="profile-password__error" role="alert">{error}</p>}
                    <button className="profile-password__submit" type="submit" disabled={saving}>
                         {saving ? "در حال ثبت…" : "تغییر رمز عبور"}
                    </button>
               </form>
          </section>
     );
}
