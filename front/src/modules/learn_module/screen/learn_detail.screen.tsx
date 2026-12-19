import { useParams } from "react-router-dom";
import Header from "../../../app/layouts/header";
import { handel_photo_address } from "../../../shared/utils/handler";
import { useLearnDetail } from "../hooks/use-learn-detail";
import { LEARN_ROUTES } from "../routes";
import "../../../shared/styles/learn.css";

export default function LearnDetailScreen() {
  const { id } = useParams();
  const videoId = Number(id);
  const validId = Number.isSafeInteger(videoId) && videoId > 0;
  const { learn, loading } = useLearnDetail(validId ? videoId : null);

  return <>
    <Header title="آموزش باشگاه" showBack showLogo={false} backTo={LEARN_ROUTES.list} />
    <main className="video-learn" dir="rtl">
      {validId && loading ? <p role="status">در حال بارگذاری…</p> : learn ? (
        <article className="video-learn__player">
          <h1>{learn.title}</h1>
          <p>{learn.category.title}</p>
          <video key={learn.id} controls playsInline preload="metadata" src={handel_photo_address(learn.video)} />
        </article>
      ) : <p className="video-learn__notice">ویدیو یافت نشد.</p>}
    </main>
  </>;
}
