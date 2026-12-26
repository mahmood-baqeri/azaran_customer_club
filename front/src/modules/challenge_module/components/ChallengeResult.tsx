import { ResultConfetti } from "./ResultConfetti";
import { BoxArtwork } from "./games/BoxArtwork";
import type { Result, Week } from "../interface/challenge.types";
import { formatNumber as number } from "../utils/format";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";

export function ChallengeResult({ today, result }: { today: NonNullable<Week["today"]>; result: Result }) {
  const missed = result.won === false || (result.won === undefined && result.points === 0);
  if (today.game === "box") {
    return <section className={`weekly-box-result${missed ? " weekly-box-result-miss" : ""}`} role="status">
      <div className="weekly-box-result-art">
        {!missed && <ResultConfetti />}
        <span className="weekly-box-result-points" dir="ltr">+{number(result.points)}</span>
        <BoxArtwork open winner={!missed} />
      </div>
      <h3>{missed ? "متاسفم" : "تبریک"}</h3>
      <p>{missed ? "در این جعبه آذرین نبود" : `شما برندهٔ ${result.points === 1 ? "یک" : number(result.points)}  آذرین شدید`}</p>
      {result.weekly_completed && <p className="weekly-result-extra">{number(result.weekly_bonus)} آذرین جایزهٔ هفت روز متوالی</p>}
    </section>;
  }

  const correctAnswer = result.correct === undefined ? undefined : today.game_data?.options?.[result.correct];

  return <section className={`weekly-result${missed ? " weekly-miss" : ""}`} role="status">
    {!missed && <ResultConfetti />}
    {missed ?
      <div className="weekly-medal">
        <span className="weekly-medal-mark" aria-hidden="true" />
        <span className="weekly-result-points" aria-label={`${number(result.points)} آذرین`} dir="ltr">
          +{number(result.points)}
        </span>
      </div>
      : <div className="weekly-vektory position-relative">
        <MyImage src={ICONS.coin_150} alt="photo" width={150} />
        <span className="weekly-result-points" aria-label={`${number(result.points)} آذرین`} dir="ltr">
          +{number(result.points)}
        </span>
      </div>}



    <h3>{result.weekly_completed ? "هفته‌ات کامل شد!" : missed ? "این بار نشد" : "آفرین"}</h3>
    <p className="weekly-result-message">
      {missed ? "تو خیلی نزدیک بودی، فردا دوباره امتحان کن" : `${number(result.points)}  آذرین به حسابت اضافه شد`}
    </p>
    {missed && correctAnswer && <div className="weekly-correct-answer">
      <b>پاسخ درست:</b>
      <span>{correctAnswer}</span>
    </div>}
    {!missed && <p className="weekly-balance">
      <i aria-hidden="true">✦</i>
      <span>موجودی تو: <b>{number(result.balance)}</b></span>
    </p>}
    {result.weekly_completed && <p className="weekly-result-extra">{number(result.weekly_bonus)} آذرین جایزهٔ هفت روز متوالی</p>}
    {today.game === "attendance" && <p className="weekly-result-extra">{number(today.attendance ?? 0)} نفر امروز حاضر شده‌اند.</p>}
  </section>;
}
