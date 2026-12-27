import { useLocation, useParams } from "react-router-dom";
import { BsGeoAlt, BsPerson, BsHeart, BsHeartFill } from "react-icons/bs";
import { useUser } from "../../user_module/hooks/use-user";
import Header from "../../../app/layouts/header";
import { useGalleryDetail } from "../hooks/use-gallery-detail";
import { useLikeGallery } from "../hooks/use-like-gallery";
import { DOMAIN } from "../../../shared/constants/env";
import "../../../shared/styles/gallery.css";

export default function GalleryDetailScreen() {
  const { id } = useParams<{ id: string }>();
  const { user } = useUser();
  const { state } = useLocation();
  const { gallery, loading, setGallery } = useGalleryDetail(id ? Number(id) : null);
  const { toggleLike, loadingId } = useLikeGallery();
  if (loading || !gallery) return <>
    <Header title="جزئیات عکس" showBack showLogo={false} />
    <p className="text-center mt-5">{loading ? "در حال دریافت اطلاعات..." : "اطلاعات تصویر یافت نشد."}</p>
  </>;

  const photo = gallery.photo
    ? /^https?:\/\//i.test(gallery.photo) ? gallery.photo : `${DOMAIN}/${gallery.photo.replace(/^\/+/, "")}`
    : undefined;
  const canLike = gallery.status === "approved" && !state?.fromMyPhotos
    && !(user?.mobile && user.mobile === gallery.user?.mobile);
  const Heart = gallery.is_liked_by_me ? BsHeartFill : BsHeart;
  const handleLike = async () => {
    if (!canLike) return;
    const result = await toggleLike(gallery.id);
    if (result) setGallery(prev => prev ? {
      ...prev, is_liked_by_me: result.is_liked, likes_count: result.likes_count,
    } : null);
  };
  const location = [gallery.province?.name, gallery.city?.name].filter(Boolean).join("، ")
    || gallery.location || "نامشخص";
  return <>
    <Header title="جزئیات عکس" showBack showLogo={false} />
    <div className="body-section gallery-detail-page pt-0" dir="rtl">
      <div className="gallery-detail-image"><img src={photo} alt={gallery.caption || "عکس گالری"} /></div>
      <div className="gallery-detail-summary">
        <div className="gallery-detail-heading">
          <h2>{gallery.caption || "عکس گالری"}</h2>
          {canLike ? <button type="button" className="gallery-detail-like" onClick={() => void handleLike()}
            disabled={loadingId === gallery.id} aria-pressed={gallery.is_liked_by_me}
            aria-label={gallery.is_liked_by_me ? "برداشتن پسند" : "پسندیدن عکس"}>
            <Heart aria-hidden="true" />{gallery.likes_count.toLocaleString("fa-IR")}
          </button> : <span className="gallery-detail-count"><BsHeart aria-hidden="true" />{gallery.likes_count.toLocaleString("fa-IR")}</span>}
        </div>
        <div className="gallery-detail-meta"><BsPerson aria-hidden="true" /><span>{gallery.user?.name || "کاربر"}</span></div>
        <div className="gallery-detail-meta"><BsGeoAlt aria-hidden="true" /><span>{location}</span></div>

      </div>
    </div>
  </>;
}
