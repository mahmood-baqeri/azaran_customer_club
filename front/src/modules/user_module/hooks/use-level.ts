// src/modules/user_module/hooks/use-level.ts

import { useMemo } from "react";
import type { LevelPerk } from "../interface/level.types";
import type { UserLevelInfo } from "../interface/user.types";
import { ICONS } from "../../../shared/constants/icons";
import { GIFT_ROUTES } from "../../gift_module/routes";
import { PROMOTION_ROUTES } from "../../promotion_module/routes";
import { VISIT_ROUTES } from "../../visit_module/routes";
import { useUser } from "./use-user";
import { PROJECT_ROUTES } from "../../project_module/routes";
import { FACTOR_ROUTES } from "../../factor_module/routes";

// ✅ مزایای کاردان (تصویر سمت چپ)
const KARDAN_ACTIVE_PERKS: LevelPerk[] = [
  { id: "k1", title: "کسب آذرین از چالش‌ها", icon: ICONS.star, is_locked: false, help: "", href: "" },
  { id: "k2", title: "خرید هدایای متنوع با آذرین", icon: ICONS.basket_verify, is_locked: false, help: "", href: GIFT_ROUTES.list },
  { id: "k3", title: " 1 پک تبلیغاتی در سال", icon:  ICONS.box, is_locked: false, help: "", href: PROMOTION_ROUTES.list },
];

const KARDAN_LOCKED_PERKS: LevelPerk[] = [
  { id: "kl1", title: "۱۰٪ تخفیف روی هدایا", icon: ICONS.percentage_square, is_locked: true, help: "", href: GIFT_ROUTES.list  },
  { id: "kl2", title: " 2 پک تبلیغاتی در سال", icon:  ICONS.box, is_locked: true , help: "", href: PROMOTION_ROUTES.list},
  { id: "kl3", title: "هدایای مناسبتی ویژه", icon: ICONS.gift_5, is_locked: true, help: "", href: "" },
  { id: "kl4", title: "بازدید حضوری از کارخانه", icon: ICONS.building, is_locked: true, help: "ویژه اعضای اصفهان", href: VISIT_ROUTES.create },
];

// ✅ مزایای استادکار (تصویر سمت راست)
const OSTADKAR_ACTIVE_PERKS: LevelPerk[] = [
  { id: "o1", title: "کسب آذرین از چالش‌ها", icon: ICONS.star, is_locked: false, help: "", href: "" },
  { id: "o2", title: "خرید هدایای متنوع با آذرین", icon: ICONS.basket_verify, is_locked: false, help: "", href: GIFT_ROUTES.list },
  { id: "o3", title: " 2 پک تبلیغاتی در سال", icon: ICONS.box, is_locked: false, help: "", href: PROMOTION_ROUTES.list },
  { id: "o4", title: "۱۰٪ تخفیف روی هدایا", icon: ICONS.percentage_square, is_locked: false, help: "", href: GIFT_ROUTES.list  },
  { id: "o5", title: "هدایای مناسبتی ویژه", icon: ICONS.gift_5, is_locked: false, help: "", href: "" },
  { id: "o6", title: "بازدید حضوری از کارخانه", icon: ICONS.building, is_locked: false, help: "ویژه اعضای اصفهان" , href: VISIT_ROUTES.create },
];

export interface LevelProfileView {
  user_name: string;
  avatar: string | null;
  levelInfo: UserLevelInfo;
  activePerks: LevelPerk[];
  lockedPerks: LevelPerk[];
}

export const useLevel = () => {
  const { user, loading } = useUser();

  const profile = useMemo<LevelProfileView | null>(() => {
    if (!user?.level) return null;
    
    const isOstadkar = user.nature == "executive" ? user.level.current_level === "ostadkar" : false;
    const isAminTojar = user.nature == "seller" ? user.level.current_level === "amin_tojar" : false;
     
    const activity = user.nature === "seller"
      ? { title: "کسب آذرین از چالش‌ها و ثبت فاکتور", href: FACTOR_ROUTES.create }
      : user.nature === "executive"
        ? { title: "کسب آذرین از چالش‌ها و ثبت پروژه", href: PROJECT_ROUTES.create }
        : { title: "کسب آذرین از چالش‌ها", href: "" };
    const activePerks = (isOstadkar || isAminTojar ? OSTADKAR_ACTIVE_PERKS : KARDAN_ACTIVE_PERKS)
      .map(perk => perk.id === "k1" || perk.id === "o1" ? { ...perk, ...activity } : perk);
    return {
      user_name: user.short_name || user.name || "کاربر",
      avatar: user.avatar,
      levelInfo: user.level,
      activePerks,
      lockedPerks: (isOstadkar || isAminTojar) ? [] : KARDAN_LOCKED_PERKS,
    };
  }, [user]);

  // ✅ استخراج اطلاعات سطح برای استفاده در سایر کامپوننت‌ها
  const isOstadkar = user?.nature == "executive" ? user?.level?.current_level === "ostadkar" : false;
  const isAminTojar = user?.nature == "seller" ? user?.level?.current_level === "amin_tojar" : false;
  const levelName = user?.nature == "executive" ? "استاد کار" : "امین تجار";
  const nature = user?.nature; // 👈 این خط اضافه شد

  return { 
     profile, 
     loading,
     isOstadkar,
     isAminTojar,
     levelName,
     nature
  };
};