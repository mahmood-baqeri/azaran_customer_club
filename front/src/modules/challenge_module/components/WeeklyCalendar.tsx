import { Check, CircleHelp, FerrisWheel, Gift, Package, Puzzle, Users } from "lucide-react";
import type { Game, Week } from "../interface/challenge.types";
import { formatNumber as number } from "../utils/format";

const icons = { wheel: FerrisWheel, quiz: CircleHelp, box: Gift, treasure: Package, puzzle: Puzzle, attendance: Users } satisfies Record<Game, typeof Puzzle>;
const dayFormatter = new Intl.DateTimeFormat("fa-IR-u-ca-persian", { day: "numeric", timeZone: "UTC" });

export function WeeklyCalendar({ week, showStreak = true }: { week: Week; showStreak?: boolean }) {

  return <>
    <ol className="weekly-calendar" aria-label="تقویم چالش‌ها" dir="rtl">
      {week.calendar.map(day => {
        const Icon = day.game ? icons[day.game] : undefined;
        return <li key={day.date} aria-current={day.today ? "date" : undefined}
          className={day.completed ? "weekly-day-completed" : undefined} title={day.title ?? day.label}>
          <span className="weekly-day-label">{day.label}</span>
          <span className="weekly-day-icon">
            {Icon ? <Icon aria-hidden="true" /> : <span aria-hidden="true">·</span>}
            {day.completed && <span className="weekly-day-check" role="img" aria-label="انجام شده"><Check aria-hidden="true" /></span>}
          </span>
          <time dateTime={day.date}>{dayFormatter.format(new Date(day.date))}</time>
        </li>;
      })}
    </ol>
    {showStreak && <p className="weekly-streak">{number(week.streak)} از ۷ روز متوالی</p>}
  </>;
}
