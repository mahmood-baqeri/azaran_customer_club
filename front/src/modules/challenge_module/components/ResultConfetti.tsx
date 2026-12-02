const confetti = [
  [3, 6, 40, "#00a9e4"], [15, 1, 27, "#e50021"], [24, 21, 38, "#bd169b"],
  [35, 4, 31, "#6858b6"], [66, 9, -20, "#00a9e4"], [90, 1, -24, "#e50021"],
  [97, 6, -38, "#00a9e4"], [85, 19, -72, "#bd169b"], [99, 21, 65, "#f9bc19"],
  [11, 33, 28, "#00a9e4"], [2, 40, 3, "#f9bc19"], [98, 40, 1, "#f9bc19"],
  [2, 52, -24, "#e50021"], [19, 54, -20, "#bd169b"], [84, 55, 19, "#bd169b"],
];

export function ResultConfetti() {
  return <div className="weekly-confetti" aria-hidden="true">
      {confetti.map(([left, top, angle, color]) => <i key={`${left}-${top}`} style={{
        left: `${left}%`, top: `${top}%`, rotate: `${angle}deg`, background: String(color),
      }} />)}
      <b /><b /><b />
  </div>;
}


