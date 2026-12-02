import { GameStart } from "./games/GameStart";
import { WheelGame } from "./games/WheelGame";
import { QuizGame } from "./games/QuizGame";
import { BoxGame } from "./games/BoxGame";
import { TreasureGame } from "./games/TreasureGame";
import { PuzzleGame } from "./games/PuzzleGame";
import type { GameProps } from "./games/game.types";

const games = { wheel: WheelGame, quiz: QuizGame, box: BoxGame, treasure: TreasureGame,
  puzzle: PuzzleGame, attendance: GameStart };

export function ChallengeGame(props: GameProps) {
  const Game = props.game ? games[props.today.game] : GameStart;
  return <Game {...props} />;
}
