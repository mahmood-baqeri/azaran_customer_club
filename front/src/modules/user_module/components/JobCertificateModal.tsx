import GlobalModal from "../../../shared/components/GlobalModal";
import { JobCertificatesForm } from "./ProfileForms";

export default function JobCertificateModal({ isOpen, onClose }: {
     isOpen: boolean;
     onClose: () => void;
}) {
     return (
          <GlobalModal isOpen={isOpen} onClose={onClose}>
               <section className="p-3" dir="rtl" aria-label="مدارک شغلی" style={{ maxHeight: "80dvh", overflowY: "auto" }}>
                    <div className="d-flex justify-content-between align-items-center mb-3">
                         <h2 className="h5 mb-0">مدارک شغلی <small className="fs-12 text-end">(بارگذاری یک مدرک کافی است.)</small></h2>

                         <button type="button" className="btn-close" onClick={onClose} aria-label="بستن" >x</button>

                    </div>
                    {isOpen && <JobCertificatesForm />}
                    <button type="button" className="auth-btn w-100 mt-3" onClick={onClose}>
                         ثبت مدارک
                    </button>
               </section>
          </GlobalModal>
     );
}
