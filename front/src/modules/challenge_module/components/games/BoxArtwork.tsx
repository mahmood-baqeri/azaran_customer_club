export function BoxArtwork({ open = false, winner = false }: { open?: boolean; winner?: boolean }) {
  return <span className={`weekly-box-art${open ? " weekly-box-art-open" : ""}`} aria-hidden="true">
    {open ? <>
      <i className="weekly-box-interior" />
      <i className="weekly-box-back-flap" />
      <i className="weekly-box-side-flap" />
      {winner && <span className="weekly-box-reward"><img src="/assets/coin.png" alt="" /></span>}
      <i className="weekly-box-front-flap" />
    </> : <i className="weekly-box-lid" />}
    <i className="weekly-box-left" />
    <i className="weekly-box-right" />
    <b className="weekly-box-brand" dir="ltr"><i />AZAR</b>
  </span>;
}
