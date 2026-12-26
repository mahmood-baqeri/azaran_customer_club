import { usePageContentClass } from "../../../shared/hooks/use-page-content-class";
import type { Result } from "../interface/challenge.types";
import { formatNumber as number } from "../utils/format";
import { ResultConfetti } from "./ResultConfetti";

export function WeekCompleted({ result, onBack }: { result: Result; onBack: () => void }) {
  usePageContentClass("mt-0 px-0 pt-2");

  return <section className="weekly-complete" dir="rtl" aria-labelledby="weekly-complete-title">
    <ResultConfetti />
    <p className="weekly-complete-count">هفته‌ی کامل، {number(7)} از {number(7)} چالش</p>
    <div className="weekly-complete-flame" aria-hidden="true">
      <svg viewBox="0 0 120 200" focusable="false">
        <defs>
          <linearGradient id="weekly-flame-outer" x2="0" y2="1">
            <stop stopColor="#ffb000" /><stop offset="1" stopColor="#ff6100" />
          </linearGradient>
          <linearGradient id="weekly-flame-inner" x2="0" y2="1">
            <stop stopColor="#fff3bd" /><stop offset="1" stopColor="#ffcd32" />
          </linearGradient>
        </defs>
        <path fill="url(#weekly-flame-outer)" d="M59 1C69 40 118 73 118 130c0 42-25 69-57 69C28 199 2 176 2 130c0-25 10-47 25-71 4 20 12 30 23 29C36 62 40 36 59 1Z" />
        <path fill="url(#weekly-flame-inner)" d="M59 70c4 25 34 43 34 71 0 27-15 44-32 44-20 0-34-18-34-44 0-17 8-37 21-53 2 8 6 13 11 15-3-11-3-22 0-33Z" />
      </svg>
      <strong>{number(7)}</strong>
    </div>
    <h2 id="weekly-complete-title">هفته‌ات کامل شد!</h2>
    <p className="weekly-complete-message">هر {number(7)} چالش این هفته رو انجام دادی</p>
    <p className="weekly-complete-bonus"><img src="/assets/coin.png" alt="" /><span><b dir="ltr">+{number(result.weekly_bonus)}</b> آذرین جایزه‌ی هفته‌ی کامل</span></p>
    {result.weekly_total !== undefined && <p className="weekly-complete-total">با {number(result.weekly_total - result.weekly_bonus)} آذرین چالش‌ها، این هفته {number(result.weekly_total)} آذرین گرفتی</p>}
    <button className="weekly-primary weekly-complete-back" type="button" onClick={onBack}>بازگشت</button>
  </section>;
}
