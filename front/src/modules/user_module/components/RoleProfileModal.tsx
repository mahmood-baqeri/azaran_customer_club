import { useState, type FormEvent } from "react";
import GlobalModal from "../../../shared/components/GlobalModal";
import { useUser } from "../hooks/use-user";
import { userRepository } from "../repository/user.repository";

type Nature = "executive" | "seller";

function RoleForm() {
  const { setUser } = useUser();
  const [nature, setNature] = useState<Nature | "">("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving || !nature) return;
    setSaving(true);
    setError("");
    try {
      setUser(await userRepository.setRole(nature));
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "ثبت نقش ناموفق بود.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <GlobalModal isOpen onClose={() => undefined}>
      <form className="p-5" dir="rtl" onSubmit={submit}>
        <h2 className="fs-18 fw-700 mb-3">تعیین نقش کاربری</h2>
        <div className="d-flex gap-2" role="group" aria-label="نقش کاربری">
          {([["executive", "مجری"], ["seller", "فروشنده"]] as const).map(([role, label]) => (
            <button type="button" key={role} aria-pressed={nature === role}
              disabled={saving}
              className={`btn flex-fill ${nature === role ? "btn-primary" : "btn-outline-primary"}`}
              onClick={() => setNature(role)}>{label}</button>
          ))}
        </div>
        {error && <p className="text-danger mt-2" role="alert">{error}</p>}
        <button type="submit" className="auth-btn mt-5 w-100" disabled={saving || !nature}>ثبت</button>
      </form>
    </GlobalModal>
  );
}

export default function RoleProfileModal() {
  const { user, loading } = useUser();
  return !loading && user?.nature === "user" ? <RoleForm key={user.uuid} /> : null;
}
