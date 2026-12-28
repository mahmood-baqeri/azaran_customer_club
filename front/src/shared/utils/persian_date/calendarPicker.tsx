import React from "react";
import DatePicker from "react-multi-date-picker";
import type DateObject from "react-date-object";
import persian from "react-date-object/calendars/persian";
import persian_fa from "react-date-object/locales/persian_fa";
import "./calendarPicker.css";

interface PersianCalendarPickerProps {
  value?: Date | null;
  onChange: (date: Date | null) => void;
  placeholder?: string;
  disabled?: boolean;
  containerClassName?: string;
}

const fullWeekDays = persian_fa.weekDays.map(([name]) => [name, name]);

export const PersianCalendarPicker: React.FC<PersianCalendarPickerProps> = ({
  value, onChange, placeholder = "انتخاب تاریخ", disabled, containerClassName,
}) => {
  const id = React.useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const calendarClass = `persian-calendar-${id}`;
  return (
    <DatePicker
      value={value ?? ""}
      onChange={(selected: DateObject | DateObject[] | null) => {
        onChange(selected && !Array.isArray(selected) ? selected.toDate() : null);
      }}
      calendar={persian}
      locale={persian_fa}
      weekDays={fullWeekDays}
      format="YYYY/MM/DD"
      calendarPosition="bottom-center"
      className={`club-persian-calendar ${calendarClass}`}
      containerClassName={["persian-calendar-field", containerClassName].filter(Boolean).join(" ")}
      portal
      zIndex={1100}
      arrow
      editable={false}
      maxDate={new Date()}
      placeholder={placeholder}
      disabled={disabled}
      onPositionChange={({ popper, scroll }) => {
        const calendar = document.querySelector<HTMLElement>(`.club-persian-calendar.${calendarClass}`);
        if (!calendar) return;
        const viewport = window.innerWidth;
        const width = Math.min(viewport * 0.9, 500);
        const left = popper.left - scroll.scrollLeft;
        const target = viewport <= 556
          ? (viewport - width) / 2
          : Math.max(12, Math.min(left, viewport - width - 12));
        calendar.style.setProperty("--calendar-shift", `${target - left}px`);
      }}
      style={{
        width: "100%", height: "40px", padding: "0 16px", boxSizing: "border-box",
        background: "#fff", border: "1.5px solid #e7e7e7", borderRadius: "8px",
        fontSize: "13px", color: "#14306b", fontFamily: "inherit", textAlign: "center",
        cursor: disabled ? "not-allowed" : "pointer",
      }}
    />
  );
};
