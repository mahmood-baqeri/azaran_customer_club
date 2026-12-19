import { useRef, useState } from "react";
import { MyNotification } from "../../../shared/utils/notification";
import { getErrorMessage } from "../../../shared/api/errors";
import { certificateRepository } from "../repository/certificate.repository";

export function useOrderCertificate() {
  const checking = useRef(false);
  const [showCertModal, setShowCertModal] = useState(false);

  async function withApprovedCertificate(onApproved: () => void) {
    if (checking.current) return;
    checking.current = true;
    try {
      const certificates = await certificateRepository.list();
      if (certificates.some(cert => cert.status === "approved")) onApproved();
      else setShowCertModal(true);
    } catch (error) {
      MyNotification("", getErrorMessage(error, "بررسی مدرک شغلی ناموفق بود."), "error");
    } finally {
      checking.current = false;
    }
  }

  return { showCertModal, setShowCertModal, withApprovedCertificate };
}
