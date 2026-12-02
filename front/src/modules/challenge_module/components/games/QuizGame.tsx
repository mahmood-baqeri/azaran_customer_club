import type { GameProps } from "./game.types";
import { formatNumber as number } from "../../utils/format";

export function QuizGame({ today, game, busy, selected, setSelected, act }: GameProps) {
  return <>
          {today.game === "quiz" && game?.options && <section className="weekly-panel">
            <h3>{game.question}</h3>
            <div className="weekly-options">{game.options.map((option, i) => <button key={i}
              aria-pressed={i === selected} onClick={() => setSelected(i)}>{number(i + 1)}. {option}</button>)}</div>
            <button className="weekly-primary" disabled={busy || selected === null} onClick={() => selected !== null && void act("play", selected)}>ثبت پاسخ</button>
          </section>}
  </>;
}
