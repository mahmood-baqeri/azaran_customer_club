import type { GameProps } from "./game.types";
import { formatNumber as number } from "../../utils/format";

export function GameStart({ today, busy, act }: GameProps) {
  return <>
          {<section className="weekly-panel">
            {today.game === "attendance" && <div className="weekly-attendance"><b>{number(today.attendance ?? 0)}</b><p>همکار امروز حضور ثبت کرده‌اند</p></div>}
            <button type="button" className="weekly-primary" disabled={busy} onClick={() => void act("start")}>
              {today.game === "attendance" ? "سر میز بشین" : "شروع"}
            </button>
          </section>}
  </>;
}
