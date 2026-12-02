import { DOMAIN } from "../../../../shared/constants/env";
import type { GameProps } from "./game.types";
import { formatNumber as number } from "../../utils/format";

export function PuzzleGame({ today, game, busy, selected, order, remaining, swap, act }: GameProps) {
  if (today.game !== "puzzle" || !game?.image) return null;
  const image = new URL(game.image, DOMAIN).href;

  return <>
    <p>دو قطعه را برای جابه‌جایی انتخاب کنید. زمان باقی‌مانده: {number(remaining)} ثانیه</p>
    <div className="weekly-puzzle" dir="ltr">
      {order.map((piece, i) => <button key={i} aria-label={`قطعهٔ ${number(i + 1)}`} aria-pressed={selected === i}
        disabled={!remaining || busy} onClick={() => swap(i)} style={{
          backgroundImage: `url(${JSON.stringify(image)})`,
          backgroundPosition: `${piece % 2 * 100}% ${Math.floor(piece / 2) * 50}%`,
        }} />)}
    </div>
    <button className="weekly-primary" disabled={busy} onClick={() => void act("play", order)}>مشاهده نتیجه</button>
  </>;
}
