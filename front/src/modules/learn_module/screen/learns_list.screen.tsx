import { FaPhoneAlt } from "react-icons/fa";
import { useSettings } from "../../settings_module/hooks/use-settings";
import Header from "../../../app/layouts/header";
import { useLearns } from "../hooks/use-learns";
import { handel_photo_address } from "../../../shared/utils/handler";
import "../../../shared/styles/learn.css";

export default function LearnsListScreen() {
     const { settings } = useSettings();
     const phone = settings?.phone || "+989103143105";
     const { categories, selectedId, videos, select, loading, error } = useLearns();

     return <>
          <Header title="آموزش باشگاه" showBack showLogo={false} />
          <main className="px-3 pb-3 display-grid-wrapper" dir="rtl">
               <div className="display-grid">
                    <div>
                         {categories.length > 0 && (
                              <nav className="video-learn__categories" aria-label="دسته‌بندی ویدیوها">
                                   {categories.map(category => (
                                        <button key={category.id} type="button" aria-pressed={category.id === selectedId}
                                             onClick={() => select(category.id)}>{category.title}</button>
                                   ))}
                              </nav>
                         )}
                         {loading && <p className="video-learn__notice" role="status">در حال بارگذاری…</p>}
                         {error && <p className="video-learn__notice" role="alert">{error}</p>}
                         {!loading && !error && !videos.length && (
                              <p className="video-learn__notice">{selectedId === null ? "دسته‌ای منتشر نشده است." : "در این دسته هنوز ویدیویی منتشر نشده است."}</p>
                         )}
                         <div className="video-learn__grid">
                              {videos.map(video => (
                                   <article className="video-learn__card" key={video.id}>
                                        <video
                                             className="video-learn__inline-video"
                                             src={`${handel_photo_address(video.video)}#t=0.1`}
                                             aria-label={video.title}
                                             controls
                                             playsInline
                                             preload="metadata"
                                        />
                                        <h2>{video.title}</h2>
                                   </article>
                              ))}
                         </div>
                    </div>

                    <a className="learn-support-btn fs-15 display-grid-end-section" href={`tel:${phone}`}>
                         <FaPhoneAlt aria-hidden="true" /> تماس با پشتیبانی
                    </a>
               </div>

          </main>
     </>;
}
