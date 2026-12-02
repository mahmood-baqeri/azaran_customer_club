import type { GameProps } from "./game.types";
import { formatNumber as number } from "../../utils/format";

export function TreasureGame({ today, game, busy, act }: GameProps) {
  return <>
          {today.game === "treasure" && game?.tiles && <>
            <div className="weekly-tiles">{game.tiles.map((tile, i) => {
              const picked = game.picks?.includes(i);
              return <button key={i} disabled={busy || picked} onClick={() => void act("play", i)}>
                <img src={tile.image} alt="" /><span>{picked ? "× " : ""}{tile.label}</span>
              </button>;
            })}</div>
            <p>فرصت باقی‌مانده: {number((game.tries ?? 0) - (game.picks?.length ?? 0))}</p>
          </>}
  </>;
}
