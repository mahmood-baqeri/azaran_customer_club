import { CheckCircle2, Coffee, HardHat, Plus, UserRoundCheck } from "lucide-react";
import type { GameProps } from "./games/game.types";
import { formatNumber as number } from "../utils/format";

const seats = [0, 52, 104, 156, 208, 260, 312];

export function FridayAttendance({ today, busy, act }: Pick<GameProps, "today" | "busy" | "act">) {
  const result = today.result;
  const attending = Boolean(result);

  return <section className="friday-attendance">
    <div className="friday-table">
      <div className="friday-table-center">
        <Coffee aria-hidden="true" />
        <strong>{number(today.attendance ?? 0)}</strong>
        <small>همکار امروز حضور دارن</small>
      </div>
      {seats.map((angle, index) => {
        const radians = angle * Math.PI / 180;
        const ownSeat = index === 3;
        const Icon = ownSeat ? attending ? UserRoundCheck : Plus : HardHat;
        return <span className={`friday-seat${ownSeat ? attending ? " friday-seat-occupied" : " friday-seat-empty" : ""}`}
          key={angle} style={{ left: `${50 + Math.sin(radians) * 40}%`, top: `${50 - Math.cos(radians) * 40}%` }} aria-hidden="true">
          <Icon />
        </span>;
      })}
    </div>

    {result ? <div className="friday-reward" role="status">
      <div className="friday-reward-medal" aria-hidden="true">★<b dir="ltr">+{number(result.points)}</b></div>
      <div><strong>جمعه‌ات با آذران ثبت شد</strong><p>{number(result.points)} آذرین به حسابت اضافه شد</p></div>
      <span aria-hidden="true">✦</span>
    </div> : <p className="friday-empty-message">جات کنار بقیه همکارها خالیه</p>}

    <button type="button" className={`weekly-primary friday-action${attending ? " friday-action-done" : ""}`}
      disabled={busy || attending} onClick={() => void act("start")}>
      {attending ? <>امروز حاضر شدی <CheckCircle2 aria-hidden="true" /></> : "سر میز بشین"}
    </button>
  </section>;
}
