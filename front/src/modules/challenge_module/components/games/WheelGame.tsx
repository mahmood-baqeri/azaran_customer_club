import { useEffect, useRef } from "react";
import type { GameProps } from "./game.types";
import { formatNumber as number } from "../../utils/format";

const rimStuds = [30, 70, 110, 150, 210, 250, 290, 330];

export function WheelGame({ game, busy, act }: GameProps) {
  const disc = useRef<HTMLDivElement>(null);
  const animation = useRef<Animation>(null);
  useEffect(() => () => animation.current?.cancel(), []);

  const prizes = game?.points;
  if (!prizes?.length) return null;
  const count = prizes.length;
  const slice = 360 / count;
  const compact = count > 8;
  const sectors = prizes.map((_, index) => {
    const start = index * slice;
    const end = start + slice;
    const silver = index % 2 === 1;
    return [
      `${silver ? "#fdfdff" : "#65b9ff"} ${start}deg ${start + .55}deg`,
      `${silver ? "#edf0f5" : "#06346f"} ${start + .55}deg ${end - .55}deg`,
      `${silver ? "#8f9bae" : "#031533"} ${end - .55}deg ${end}deg`,
    ].join(",");
  });

  async function spin() {
    const wheel = disc.current;
    if (!wheel || busy || animation.current) return;
    if (!wheel.animate) {
      await act("play");
      return;
    }

    const turnDuration = 1100;
    const waiting = wheel.animate(
      [{ transform: "rotate(0deg)" }, { transform: "rotate(360deg)" }],
      { duration: turnDuration, iterations: Infinity },
    );
    animation.current = waiting;
    try {
      await act("play", undefined, async (segment) => {
        if (disc.current !== wheel || segment < 0 || segment >= count) return;

        const angle = ((Number(waiting.currentTime ?? 0) % turnDuration) / turnDuration) * 360;
        const winningAngle = (360 - segment * slice) % 360;
        const distance = 1080 + (winningAngle - angle + 360) % 360;
        const landing = angle + distance;

        waiting.cancel();
        const frames = [
          { transform: `rotate(${angle}deg)`, easing: "cubic-bezier(.16,.42,.26,1)" },
          { transform: `rotate(${landing}deg)`, offset: .86 },
          { transform: `rotate(${landing}deg)` },
        ];
        const finish = wheel.animate(frames, { duration: 3500, fill: "forwards" });
        animation.current = finish;
        await finish.finished.then(() => { wheel.style.transform = "rotate(" + landing + "deg)"; }, () => undefined);
      });
    } finally {
      animation.current?.cancel();
      animation.current = null;
    }
  }

  return <>
    <div className="weekly-wheel-wrap" dir="ltr">
      <div className="weekly-wheel-rim" aria-hidden="true">
        {rimStuds.map(angle => <i key={angle} style={{
          transform: `rotate(${angle}deg) translateY(-45.8cqi)`,
        }} />)}
      </div>
      <div ref={disc} className="weekly-wheel" style={{
        backgroundImage: `radial-gradient(circle, #03152f42 8%, transparent 46%, #03112624 94%), conic-gradient(from ${-slice / 2}deg, ${sectors.join(",")})`,
      }}>
        {prizes.map((points, index) => {
          const angle = index * slice * Math.PI / 180;
          const tilt = Math.sin(angle) * -19;
          return <span className={`weekly-wheel-value${compact ? " weekly-wheel-value-compact" : ""}`}
            key={index} style={{
              left: `${50 + Math.sin(angle) * 34}%`,
              top: `${50 - Math.cos(angle) * 34}%`,
              color: index % 2 ? "#071d46" : "#fff",
              transform: `translate(-50%, -50%) rotate(${tilt}deg)`,
            }}>
            {points ? <><b>{number(points)}</b><span>امتیاز</span></> :
              <><span className="weekly-wheel-face" aria-hidden="true">☹</span><span>پوچ</span></>}
          </span>;
        })}
      </div>
      <div className="weekly-wheel-hub" aria-hidden="true" />
      <div className="weekly-pointer" aria-hidden="true" />
    </div>
    <button className="weekly-primary weekly-spin" disabled={busy} onClick={() => void spin()}>
      {busy ? "در حال چرخش…" : "بچرخون"}
    </button>
  </>;
}
