import type { GameData, Week } from "../../interface/challenge.types";
import type { useWeeklyChallenge } from "../../hooks/use-weekly-challenge";

export type GameProps = ReturnType<typeof useWeeklyChallenge> & {
  today: NonNullable<Week["today"]>;
  game: GameData | null;
};
