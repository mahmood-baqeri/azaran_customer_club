// src/shared/components/user-avatar.tsx
import MyImage from "./image-show";
import { ICONS } from "../constants/icons";
import { DOMAIN } from "../constants/env";
import { useLevel } from "../../modules/user_module/hooks/use-level";

interface UserAvatarProps {
     /** آواتار خام کاربر (ممکن است نسبی یا کامل یا خالی باشد) */
     avatar?: string | null;
     /** کلاس اضافه برای تصویر */
     className?: string;
     /** تصویر پیش‌فرض در صورت نبود آواتار و نبود آیکون سطح */
     def?: string;
     /** عرض/ارتفاع اختیاری */
     width?: number;
     height?: number;
     alt?: string;
}

/**
 * نمایش آواتار کاربر با منطق:
 * 1) اگر کاربر آواتار ست کرده بود → همان نمایش داده می‌شود
 * 2) در غیر این صورت بر اساس nature / isOstadkar / isAminTojar آیکون پیش‌فرض انتخاب می‌شود
 */
export default function UserAvatar({
     avatar,
     className = "rounded-100 user-avatar",
     def = "/assets/avatar.png",
     width,
     height,
     alt = "avatar",
}: UserAvatarProps) {
     const { isOstadkar, isAminTojar, nature } = useLevel();

     // نرمال‌سازی آواتار: اگر نسبی بود DOMAIN اضافه شود
     const normalizedAvatar: string | undefined =
          typeof avatar === "string" && avatar.length > 0
               ? avatar.startsWith("http") || avatar.startsWith("blob:")
                    ? avatar
                    : `${DOMAIN}${avatar}`
               : undefined;

     // اگر کاربر آواتار ست کرده بود → همان را نشان بده
     if (normalizedAvatar) {
          return (
               <MyImage
                    src={normalizedAvatar}
                    className={className}
                    def={def}
                    alt={alt}
                    width={width}
                    height={height}
               />
          );
     }

     // در غیر این صورت بر اساس سطح کاربر آیکون پیش‌فرض
     const fallbackIcon =
          nature === "executive"
               ? isOstadkar
                    ? ICONS.ostadkar_2
                    : ICONS.ostadkar_1
               : isAminTojar
                    ? ICONS.bazargan_2
                    : ICONS.bazargan_1;

     return (
          <MyImage
               src={fallbackIcon}
               className={className}
               def={def}
               alt={alt}
               width={width}
               height={height}
          />
     );
}