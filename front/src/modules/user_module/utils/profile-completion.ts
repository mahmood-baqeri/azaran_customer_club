import type { UserMe } from "../interface/user.types";

export function getProfileCompletion(user: UserMe) {
     const birthDate = Boolean(user.profile?.birth_date);
     const docs = Boolean(user.job_certificates?.some(cert => cert.status === "approved"));
     const address = Boolean(user.profile?.address && user.profile?.province && user.profile?.city);
     const favorites = Boolean(user.has_answered_all_favorites);
     const count = [birthDate, docs, address, favorites].filter(Boolean).length;
     return { birthDate, docs, address, favorites, count, total: 4, complete: count === 4 };
}
