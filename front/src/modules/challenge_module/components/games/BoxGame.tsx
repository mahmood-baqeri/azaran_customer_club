import type { GameProps } from "./game.types";
import { formatNumber as number } from "../../utils/format";
import { BoxArtwork } from "./BoxArtwork";

export function BoxGame({ game, busy, act }: GameProps) {
  if (!game?.boxes) return null;

  return <>
    <p className="weekly-box-instruction">یکی از جعبه‌ها رو انتخاب کن</p>
    <div className="weekly-boxes">
      {Array.from({ length: game.boxes }, (_, index) =>
        <button key={index} type="button" disabled={busy} aria-label={`جعبهٔ ${number(index + 1)}`}
          onClick={() => void act("play", index)}>
          <BoxArtwork />
        </button>,
      )}
    </div>
  </>;
}
