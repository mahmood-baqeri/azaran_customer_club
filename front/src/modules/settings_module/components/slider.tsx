// src/modules/settings_module/components/slider.tsx

import { useEffect, useRef, useState } from "react";
import { DOMAIN } from "../../../shared/constants/env";
import type { SliderItem } from "../interface/settings.types";
import "../../../shared/styles/slider.css";

import { Link } from "react-router-dom";
import { PROJECT_ROUTES } from "../../project_module/routes";
import { FACTOR_ROUTES } from "../../factor_module/routes";
import { REVIEW_ROUTES } from "../../review_module/routes";
import { INVITATION_ROUTES } from "../../invitation_module/routes";
import { GIFT_ROUTES } from "../../gift_module/routes";
import { CHALLENGE_ROUTES } from "../../challenge_module/routes";

const destinations = new Map([
     ["project", PROJECT_ROUTES.create],
     ["factor", FACTOR_ROUTES.create],
     ["survey", REVIEW_ROUTES.main],
     ["invite", INVITATION_ROUTES.list],
     ["gifts", GIFT_ROUTES.list],
     ["challenge", CHALLENGE_ROUTES.weekly],
]);

interface Props {
     slides: SliderItem[];
     autoPlayInterval?: number;
     showArrows?: boolean;
     showDots?: boolean;
}

export default function Slider({
     slides,
     autoPlayInterval = 5000,
     showArrows = true,
     showDots = true,
}: Props) {
     const [index, setIndex] = useState(0);
     const [paused, setPaused] = useState(false);
     const trackRef = useRef<HTMLDivElement>(null);
     const touchStartX = useRef<number | null>(null);
     const touchDeltaX = useRef<number>(0);

     const total = slides.length;

     useEffect(() => {
          if (autoPlayInterval <= 0 || paused || total <= 1) return;
          const t = setInterval(() => {
               setIndex((i) => (i + 1) % total);
          }, autoPlayInterval);
          return () => clearInterval(t);
     }, [autoPlayInterval, paused, total]);

     useEffect(() => {
          setIndex(0);
     }, [total]);

     const goTo = (i: number) => {
          if (total === 0) return;
          setIndex(((i % total) + total) % total);
     };
     const goPrev = () => goTo(index - 1);
     const goNext = () => goTo(index + 1);

     const onTouchStart = (e: React.TouchEvent) => {
          touchStartX.current = e.touches[0].clientX;
          touchDeltaX.current = 0;
          setPaused(true);
     };
     const onTouchMove = (e: React.TouchEvent) => {
          if (touchStartX.current === null) return;
          touchDeltaX.current = e.touches[0].clientX - touchStartX.current;
     };
     const onTouchEnd = () => {
          if (touchStartX.current !== null && Math.abs(touchDeltaX.current) > 40) {
               if (touchDeltaX.current < 0) goNext();
               else goPrev();
          }
          touchStartX.current = null;
          touchDeltaX.current = 0;
          setPaused(false);
     };

     const buildPhotoUrl = (photo: string | null): string => {
          if (!photo) return "/assets/placeholder-slider.png";
          if (photo.startsWith("http")) return photo;
          if (!photo.startsWith("/")) {
               return `${DOMAIN}/media/${photo}`;
          }
          return `${DOMAIN}${photo}`;
     };

     if (total === 0) return null;

     return (
          <div
               className="slider-wrapper"
               onMouseEnter={() => setPaused(true)}
               onMouseLeave={() => setPaused(false)}
               onTouchStart={onTouchStart}
               onTouchMove={onTouchMove}
               onTouchEnd={onTouchEnd}
          >
               <div
                    className="slider-track"
                    ref={trackRef}
                    style={{ transform: `translateX(${index * 100}%)` }}
               >
                    {slides.map((s, i) => {
                         const path = destinations.get(s.destination ?? "");
                         const image = (
                              <img src={buildPhotoUrl(s.photo)} alt={s.title || "بنر"}
                                   loading="lazy" draggable={false}
                                   onError={({ currentTarget }) => {
                                        if (!currentTarget.src.endsWith("/assets/placeholder-slider.png")) {
                                             currentTarget.src = "/assets/placeholder-slider.png";
                                        }
                                   }} />
                         );
                         return path ? (
                              <Link key={s.id} className="slider-slide" to={path}
                                   aria-hidden={i !== index} tabIndex={i === index ? 0 : -1}>
                                   {image}
                              </Link>
                         ) : <div className="slider-slide" key={s.id}>{image}</div>;
                    })}
               </div>

               {showArrows && total > 1 && (
                    <>
                         <button
                              type="button"
                              className="slider-arrow slider-arrow--prev"
                              onClick={goPrev}
                              aria-label="قبلی"
                         >
                              ›
                         </button>
                         <button
                              type="button"
                              className="slider-arrow slider-arrow--next"
                              onClick={goNext}
                              aria-label="بعدی"
                         >
                              ‹
                         </button>
                    </>
               )}

               {showDots && total > 1 && (
                    <div className="slider-dots">
                         {slides.map((_, i) => (
                              <button
                                   key={i}
                                   type="button"
                                   className={`slider-dot ${i === index ? "active" : ""}`}
                                   onClick={() => goTo(i)}
                                   aria-label={`اسلاید ${i + 1}`}
                              />
                         ))}
                    </div>
               )}
          </div>
     );
}