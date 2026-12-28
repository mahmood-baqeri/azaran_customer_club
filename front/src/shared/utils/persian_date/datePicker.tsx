// front/src/shared/utils/persianDatePicker.tsx

import React from "react";
import DateObject from "react-date-object";
import persian from "react-date-object/calendars/persian";
import persian_fa from "react-date-object/locales/persian_fa";
import "./datePicker.css";

interface PersianDatePickerProps {
  value?: Date | null;
  onChange: (date: Date | null) => void;
  placeholder?: string;
  disabled?: boolean;
  containerClassName?: string;
  variant?: "general" | "birth" | "invoice";
}

type DateParts = { day: string; month: string; year: string };
type Panel = "day" | "month" | "year" | null;
const emptyParts: DateParts = { day: "", month: "", year: "" };
const normalizeDigits = (s: string) => s.replace(/[۰-۹٠-٩]/g, c =>
  String(c.charCodeAt(0) - (c >= "۰" ? 0x06f0 : 0x0660)));
const fa = (s: string | number) => String(s).replace(/\d/g, c => "۰۱۲۳۴۵۶۷۸۹"[Number(c)]);

function partsFromDate(date?: Date | null): DateParts {
  if (!date || !Number.isFinite(date.getTime())) return { ...emptyParts };
  const d = new DateObject({ date, calendar: persian, locale: persian_fa });
  return { day: String(d.day), month: String(d.month.number), year: String(d.year) };
}

function monthLength(month: number, year: number): number {
  if (month < 1 || month > 12) return 31;
  if (month <= 6) return 31;
  if (month <= 11) return 30;
  return year >= 1 && year <= 3177 && persian.isLeap(year) ? 30 : 29;
}

function parseParts(parts: DateParts): { date: Date | null; error: string } {
  if (!parts.day || !parts.month || !parts.year) return { date: null, error: "" };
  if (parts.year.length !== 4) return { date: null, error: "سال را به‌صورت چهاررقمی وارد کنید." };
  const year = Number(parts.year), month = Number(parts.month), day = Number(parts.day);
  if (year < 1 || year > 3177 || day < 1 || day > monthLength(month, year))
    return { date: null, error: "تاریخ شمسی معتبر نیست." };
  try {
    const d = new DateObject({ year, month, day, calendar: persian, locale: persian_fa });
    if (d.year !== year || d.month.number !== month || d.day !== day)
      return { date: null, error: "این تاریخ در تقویم شمسی معتبر نیست." };
    const date = d.toDate();
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    date.setHours(0, 0, 0, 0);
    if (!Number.isFinite(date.getTime())) return { date: null, error: "تاریخ معتبر نیست." };
    if (date > today) return { date: null, error: "تاریخ آینده قابل انتخاب نیست." };
    return { date, error: "" };
  } catch {
    return { date: null, error: "تاریخ معتبر نیست." };
  }
}

function Chevron() {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
      <path d="m4 6 4 4 4-4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export const PersianDatePicker: React.FC<PersianDatePickerProps> = ({
  value, onChange, placeholder = "انتخاب تاریخ", disabled, containerClassName, variant = "general",
}) => {
  const id = React.useId();
  const root = React.useRef<HTMLDivElement>(null);
  const timestamp = value && Number.isFinite(value.getTime()) ? value.getTime() : null;
  const emitted = React.useRef<number | null>(timestamp);
  const [parts, setParts] = React.useState<DateParts>(() => partsFromDate(value));
  const [panel, setPanel] = React.useState<Panel>(null);
  const currentYear = new DateObject({ date: new Date(), calendar: persian }).year;
  const [yearTouched, setYearTouched] = React.useState(false);

  React.useEffect(() => {
    if (timestamp !== emitted.current) {
      emitted.current = timestamp;
      setParts(partsFromDate(timestamp === null ? null : new Date(timestamp)));
      setYearTouched(false);
    }
  }, [timestamp]);

  React.useEffect(() => {
    if (!panel) return;
    const outside = (e: PointerEvent) => {
      if (!root.current?.contains(e.target as Node)) setPanel(null);
    };
    const escape = (e: KeyboardEvent) => { if (e.key === "Escape") setPanel(null); };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [panel]);

  const year = parts.year.length === 4 ? Number(parts.year) : 0;
  const days = monthLength(Number(parts.month), year);
  const result = parseParts(parts);
  const enteredYear = Number(parts.year);
  const yearError = parts.year.length === 4 && (enteredYear < 1 || enteredYear > currentYear)
    ? "سال باید معتبر و حداکثر سال جاری باشد."
    : yearTouched && parts.year.length > 0 && parts.year.length !== 4
      ? "سال را به‌صورت چهاررقمی وارد کنید." : "";
  const error = yearError || (parts.year.length === 4 ? result.error : "");
  const commit = (next: DateParts) => {
    const knownYear = next.year.length === 4 && Number(next.year) > 0;
    const limit = Number(next.month) === 12 && !knownYear
      ? 30 : monthLength(Number(next.month), knownYear ? Number(next.year) : 0);
    if (Number(next.day) > limit) next = { ...next, day: "" };
    setParts(next);
    const parsed = parseParts(next);
    const stamp = parsed.date?.getTime() ?? null;
    if (stamp !== emitted.current) {
      emitted.current = stamp;
      onChange(parsed.date);
    }
  };
  const toggle = (next: Panel) => setPanel(current => current === next ? null : next);
  const monthName = parts.month ? persian_fa.months[Number(parts.month) - 1]?.[0] : "";
  const panelId = id + "-panel";

  return (
    <div ref={root} dir="rtl" className={["persian-date-root", containerClassName].filter(Boolean).join(" ")}>
      <div className="pd-fields" role="group" aria-label={placeholder}>
        <div className="pd-field">
          <span className="pd-label" id={id + "-day"}>روز</span>
          <button type="button" className="pd-control" disabled={disabled}
            aria-labelledby={id + "-day"} aria-expanded={panel === "day"}
            onClick={() => toggle("day")}>
            <span>{parts.day ? fa(parts.day) : "انتخاب روز"}</span><Chevron />
          </button>
        </div>
        <div className="pd-field">
          <span className="pd-label" id={id + "-month"}>ماه</span>
          <button type="button" className="pd-control" disabled={disabled}
            aria-labelledby={id + "-month"} aria-expanded={panel === "month"}
            onClick={() => toggle("month")}>
            <span>{monthName || "انتخاب ماه"}</span><Chevron />
          </button>
        </div>
        <div className="pd-field">
          {variant === "invoice" ? <>
            <span className="pd-label" id={id + "-year"}>سال</span>
            <button type="button" className="pd-control" disabled={disabled}
              aria-labelledby={id + "-year"} aria-expanded={panel === "year"}
              onClick={() => toggle("year")}>
              <span>{parts.year ? fa(parts.year) : "انتخاب سال"}</span><Chevron />
            </button>
          </> : <>
            <label className="pd-label" htmlFor={id + "-year"}>سال</label>
            <input id={id + "-year"} className="pd-control pd-year-input" type="text"
              inputMode="numeric" dir="ltr" autoComplete="off" disabled={disabled}
              placeholder="وارد کردن سال" value={fa(parts.year)} aria-invalid={!!yearError}
              aria-describedby={error ? id + "-error" : undefined}
              onFocus={() => { setPanel(null); setYearTouched(false); }} onBlur={() => setYearTouched(true)}
              onChange={e => {
                const next = normalizeDigits(e.target.value);
                if (/^\d{0,4}$/.test(next)) commit({ ...parts, year: next });
              }} />
          </>}
        </div>
      </div>
      {panel && !disabled && (
        <div className="pd-panel" id={panelId}>
          {panel === "day" && <>
            <div className="pd-panel-title">انتخاب روز</div>
            <div className="pd-options pd-days">
              {Array.from({ length: days }, (_, i) => String(i + 1)).map(day => (
                <button type="button" key={day} aria-pressed={parts.day === day}
                  onClick={() => { commit({ ...parts, day }); setPanel(null); }}>{fa(day)}</button>
              ))}
            </div>
          </>}
          {variant === "invoice" && panel === "year" && <>
            <div className="pd-panel-title">انتخاب سال</div>
            <div className="pd-options pd-years">
              {Array.from({ length: 4 }, (_, i) => currentYear - i)
                .map(y => <button type="button" key={y} aria-pressed={parts.year === String(y)}
                  onClick={() => { commit({ ...parts, year: String(y).padStart(4, "0") }); setPanel(null); }}>
                  {fa(y)}
                </button>)}
            </div>
          </>}
          {panel === "month" && <>
            <div className="pd-panel-title">انتخاب ماه</div>
            <div className="pd-options pd-months">
              {persian_fa.months.map(([name], i) => (
                <button type="button" key={name} aria-pressed={parts.month === String(i + 1)}
                  onClick={() => { commit({ ...parts, month: String(i + 1) }); setPanel(null); }}>{name}</button>
              ))}
            </div>
          </>}

        </div>
      )}
      {error && <span className="pd-error" id={id + "-error"} role="alert">{error}</span>}
    </div>
  );
};
