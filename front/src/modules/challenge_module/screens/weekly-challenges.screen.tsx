import { useState } from "react";
import Header from "../../../app/layouts/header";
import { WeeklyCalendar } from "../components/WeeklyCalendar";
import { ChallengeResult } from "../components/ChallengeResult";
import { ChallengeGame } from "../components/ChallengeGame";
import { useWeeklyChallenge } from "../hooks/use-weekly-challenge";
import "../styles/weekly.css";
import "../styles/box.css";
import "../styles/friday.css";
import { FridayAttendance } from "../components/FridayAttendance";
import { WeekCompleted } from "../components/WeekCompleted";

export default function WeeklyChallenges() {
  const state = useWeeklyChallenge();
  const [dismissedWeek, setDismissedWeek] = useState<string>();
  const { week, error } = state;
  const today = week?.today;
  const next = week?.calendar.findIndex(entry => entry.today) ?? -1;
  const nextDay = next >= 0 ? week?.calendar[(next + 1) % 7] : undefined;

  const friday = today?.game === "attendance";
  if (week && today?.result?.weekly_completed && dismissedWeek !== week.date) {
    return <main className="weekly weekly-complete-page">
      <WeekCompleted result={today.result} onBack={() => setDismissedWeek(week.date)} />
    </main>;
  }

  return <>

    <Header title="چالش‌های هفته" showBack showLogo={false} backTo="/" />

    <main className={`body-section ${friday ? "weekly weekly-friday" : "weekly"}`} dir="rtl">
      {week && <WeeklyCalendar week={week} showStreak={!friday} />}
      {week && !today && <section className="weekly-panel">چالشی برای امروز منتشر نشده است.</section>}
      {!week && !error && <p role="status">در حال دریافت چالش‌ها…</p>}
      {today && <>
        <h2>{today.title}</h2>{(today.game !== "box" || !today.game_data) && <p>{today.description}</p>}
        {friday ? <FridayAttendance today={today} busy={state.busy} act={state.act} /> : today.result
          ? <ChallengeResult today={today} result={today.result} />
          : <ChallengeGame {...state} today={today} game={today.game_data} />}
        {!friday && today.result && nextDay?.title && <p className="weekly-next">چالش بعدی، {nextDay.label} · {nextDay.title}</p>}
      </>}
      {error && <p className="weekly-error" role="alert">{error}</p>}
    </main>
  </>;
}
