//  front/src/modules/gallery_module/screen/galleries_list.screen.tsx

import { useState } from "react";
import { Link } from "react-router-dom";
import { BsCamera, BsCheck2, BsClock, BsHeart, BsHeartFill, BsX } from "react-icons/bs";
import { useUser } from "../../user_module/hooks/use-user";
import { useGalleries } from "../hooks/use-galleries";
import { useLikeGallery } from "../hooks/use-like-gallery";
import type { GalleryStatus } from "../interface/gallery.types";
import { GALLERY_ROUTES } from "../routes";
import { DOMAIN } from "../../../shared/constants/env";
import MyImage from "../../../shared/components/image-show";
import "../../../shared/styles/gallery.css";
import Header from "../../../app/layouts/header";
import { useLevel } from "../../user_module/hooks/use-level";

type GalleryFilter = "popular" | "mine";

const STATUSES = {
     pending: { label: "در انتظار تأیید", Icon: BsClock },
     approved: { label: "منتشر شده", Icon: BsCheck2 },
     rejected: { label: "رد شده", Icon: BsX },
};

const dateFormatter = new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
     day: "numeric", month: "long", timeZone: "Asia/Tehran",
});

function galleryDate(value: string | null) {
     const date = value ? new Date(value) : null;
     return date && !Number.isNaN(date.getTime()) ? dateFormatter.format(date) : "";
}

function mediaUrl(path: string | null | undefined) {
     if (!path) return undefined;
     return /^https?:\/\//i.test(path) ? path : `${DOMAIN}/${path.replace(/^\/+/, "")}`;
}

function GalleryStatusBadge({ status }: { status: GalleryStatus }) {
     const { label, Icon } = STATUSES[status];
     return <span className={`gallery-status gallery-status--${status}`}><Icon aria-hidden="true" />{label}</span>;
}

function GalleryResults({ filter }: { filter: GalleryFilter }) {
     const { user } = useUser();
     const { galleries, loading, error, setGalleries } = useGalleries(filter);
     const { toggleLike, loadingId } = useLikeGallery();
     const mine = filter === "mine";

     const handleLike = async (id: number) => {
          const result = await toggleLike(id);
          if (result) {
               setGalleries(items => items.map(item => item.id === id
                    ? { ...item, likes_count: result.likes_count, is_liked_by_me: result.is_liked }
                    : item));
          }
     };

     if (loading) return <p className="gallery-list-message" role="status">در حال بارگذاری…</p>;
     if (error) return <p className="gallery-list-message" role="alert">{error}</p>;
     if (!galleries.length) return <p className="gallery-list-message">تصویری برای نمایش وجود ندارد.</p>;

     return (
          <div className={`gallery-grid${mine ? " gallery-grid--mine" : ""}`}>
               {galleries.map(item => {
                    const ownPhoto = mine || Boolean(user?.mobile && user.mobile === item.user?.mobile);
                    const title = mine ? item.caption?.trim() || "عکس نصب" : item.user?.name || "کاربر";
                    const location = item.province?.name ?? item.location;
                    const metadata = [mine ? galleryDate(item.created_at) : "", location].filter(Boolean).join(" · ");
                    const Heart = item.is_liked_by_me ? BsHeartFill : BsHeart;

                    return (
                         <article key={item.id} className="gallery-card">
                              <Link className="gallery-card-link" to={GALLERY_ROUTES.detail(item.id)}
                                   state={mine ? { fromMyPhotos: true } : undefined}>
                                   <div className="gallery-card-photo">
                                        <MyImage src={mediaUrl(item.photo)} loading="lazy" decoding="async" />
                                        {mine && <GalleryStatusBadge status={item.status} />}
                                   </div>
                                   <div className={`gallery-card-info${ownPhoto ? "" : " gallery-card-info--liked"}`}>
                                        <h2>{title}</h2>
                                        {metadata && <p>{metadata}</p>}
                                   </div>
                              </Link>
                              {!ownPhoto && (
                                   <button type="button" className="gallery-card-like"
                                        aria-label={item.is_liked_by_me ? "برداشتن پسند" : "پسندیدن عکس"}
                                        aria-pressed={item.is_liked_by_me} disabled={loadingId !== null}
                                        onClick={() => void handleLike(item.id)}>
                                        <Heart aria-hidden="true" />
                                        <span>{item.likes_count.toLocaleString("fa-IR")}</span>
                                   </button>
                              )}
                         </article>
                    );
               })}
          </div>
     );
}

export default function GalleriesListScreen() {
     const [filter, setFilter] = useState<GalleryFilter>("popular");
     const { nature } = useLevel();
     const gallery_title = nature == "executive" ? "گالری مجریان" : "گالری فروشندگان";

     const filters: { key: GalleryFilter; label: string }[] = [
          { key: "popular", label: gallery_title },
          { key: "mine", label: "عکس‌های من" },
     ];

     return (
          <section className="gallery-list-page" aria-labelledby="gallery-title">

               <Header title={gallery_title} showBack showLogo={false} />

               <Link className="gallery-create-link" to={GALLERY_ROUTES.create}>
                    <BsCamera aria-hidden="true" /> افزودن عکس
               </Link>
               <p className="gallery-list-intro">عکس نصب با بیشترین لایک، برندهٔ جایزهٔ هفته می‌شود.</p>

               <div className="gallery-tabs" role="group" aria-label="نمای گالری">
                    {filters.map(tab => (
                         <button key={tab.key} type="button"
                              className={`gallery-tab${filter === tab.key ? " active" : ""}`}
                              aria-pressed={filter === tab.key} onClick={() => setFilter(tab.key)}>
                              {tab.label}
                         </button>
                    ))}
               </div>

               <GalleryResults key={filter} filter={filter} />
          </section>
     );
}
