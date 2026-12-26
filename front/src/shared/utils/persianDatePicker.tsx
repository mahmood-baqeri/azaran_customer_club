// front/src/shared/utils/persianDatePicker.tsx

import React from "react";
import calendarStyles from "./persianDatePicker.css?inline";
import DatePicker from "react-multi-date-picker";
import persian from "react-date-object/calendars/persian";
import persian_fa from "react-date-object/locales/persian_fa";
import type DateObject from "react-date-object";

const fullPersianWeekDays = persian_fa.weekDays.map(([name]) => [name, name]);

interface PersianDatePickerProps {
  value?: Date | null;
  onChange: (date: Date | null) => void;
  placeholder?: string;
  disabled?: boolean;
  containerClassName?: string;
}

export const PersianDatePicker: React.FC<PersianDatePickerProps> = ({
  value,
  onChange,
  placeholder = "انتخاب تاریخ",
  disabled,
  containerClassName,
}) => {
  const calendarId = React.useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const calendarClass = `club-persian-calendar-${calendarId}`;

  return (
    <> 
    <style>{calendarStyles}</style>
    <DatePicker
      value={value ?? ""}
      onChange={(dateObject: DateObject | DateObject[] | null) => {
        if (dateObject && !Array.isArray(dateObject)) {
          onChange(dateObject.toDate());
        } else {
          onChange(null);
        }
      }}
      calendar={persian}
      locale={persian_fa}
      calendarPosition="bottom-center"
      className={`club-persian-calendar ${calendarClass}`}
      containerClassName={containerClassName}
      portal
      zIndex={1100}
      arrow
      onPositionChange={({ popper, scroll }) => {
        const calendar = document.querySelector<HTMLElement>(`.${calendarClass}.rmdp-wrapper`);
        if (!calendar) return;
        const viewportLeft = popper.left - scroll.scrollLeft;
        const shift = window.innerWidth * 0.9 <= 500 ? window.innerWidth * 0.05 - viewportLeft : 0;
        calendar.style.setProperty("--calendar-shift", `${shift}px`);
      }}
      weekDays={fullPersianWeekDays}
      placeholder={placeholder}
      disabled={disabled}
      // 👇 استایل اینلاین برای هم‌شکل شدن دقیق با EditInput
      style={{
        width: "100%",
        height: "40px",
        padding: "0 16px",
        background: "#fff",
        border: "1.5px solid #E7E7E7",
        borderRadius: "8px",
        fontSize: "13px",
        color: "#14306b",
        fontFamily: "inherit",
        outline: "none",
        boxSizing: "border-box",
        textAlign: "center",
        cursor: "pointer",
      }}
    />
    </>
  );
};