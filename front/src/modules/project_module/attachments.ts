import type { Attachment, AttachmentType } from "./interface/project.types";

type PhotoSlot = { type: AttachmentType; title: string; hint: string; icon: string };

export const PROJECT_PHOTOS: PhotoSlot[] = [
     { type: "exterior_view_building", title: "نمای خارجی ساختمان", hint: "پلاک یا تابلوی ساختمان دیده شود.", icon: "⌂" },
     { type: "azar_products_installed", title: "سیستم اجراشده با محصولات آذر", hint: "از کل سیستم نصب‌شده عکس بگیرید.", icon: "▦" },
     { type: "azar_products_closeup", title: "نمای نزدیک محصولات آذر نصب‌شده", hint: "نشان آذر روی محصول خوانا باشد.", icon: "◇" },
     { type: "azar_products_depot", title: "دپوی محصولات قبل از نصب", hint: "خودتان کنار محصولات دیده شوید.", icon: "+" },
];

export const PROJECT_INVOICE: PhotoSlot = {
     type: "Invoice", title: "فاکتور محصولات", hint: "اختیاری", icon: "+",
};

const MIN_PROJECT_PHOTOS = 3;

export function missingProjectPhotoCount(
     attachments: Attachment[],
     selected: Partial<Record<AttachmentType, File>> = {},
) {
     const count = PROJECT_PHOTOS.filter(slot => selected[slot.type] || attachments.some(
          item => item.type === slot.type && item.file && item.file_size > 0 && item.status !== "rejected",
     )).length;
     return Math.max(0, MIN_PROJECT_PHOTOS - count);
}
