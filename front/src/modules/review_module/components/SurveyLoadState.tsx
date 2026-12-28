type Props = {
     loading?: boolean;
     message?: string;
     onRetry: () => void;
};

function SurveyStatusIllustration({ loading }: { loading: boolean }) {
     return <svg className="survey-status-art" viewBox="0 0 112 112" fill="none" aria-hidden="true">
          <circle cx="56" cy="56" r="52" fill="#E7F0FC" />
          <circle cx="56" cy="56" r="43" fill="#F2F7FE" />
          <rect x="34" y="25" width="43" height="59" rx="8" fill="#D1E2F7" stroke="#28558D" strokeWidth="2.5" />
          <rect x="39" y="31" width="33" height="47" rx="4" fill="#FFFFFF" />
          <path d="M47 25a9 9 0 0 1 18 0v5H47z" fill="#76A3D8" stroke="#28558D" strokeWidth="2" />
          <path d="M47 43h17M47 51h17M47 59h11" stroke="#8CAED5" strokeWidth="3" strokeLinecap="round" />
          {!loading && <>
               <circle cx="76" cy="76" r="15" fill="#174782" stroke="#F2F7FE" strokeWidth="3" />
               <path d="M76 68.5v8" stroke="white" strokeWidth="2.7" strokeLinecap="round" />
               <circle cx="76" cy="81.5" r="1.6" fill="white" />
          </>}
     </svg>;
}

export function SurveyLoadState({ loading = false, message, onRetry }: Props) {
     return <div className="survey-status-wrap" dir="rtl">
          <div className="survey-status-card" role={loading ? "status" : "alert"} aria-live="polite">
               <SurveyStatusIllustration loading={loading} />
               <h1>{loading ? "در حال دریافت نظرسنجی" : "دریافت نظرسنجی انجام نشد"}</h1>
               <p>{loading ? "لطفاً چند لحظه صبر کنید." : message || "لطفاً کمی بعد دوباره تلاش کنید."}</p>
               {loading ? <span className="survey-status-spinner" aria-hidden="true" /> :
                    <button className="survey-status-retry" type="button" onClick={onRetry}>
                         <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                              strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                              <path d="M20 7v5h-5M4 17v-5h5" />
                              <path d="M5.5 9A7 7 0 0 1 18 6l2 3M4 15l2 3a7 7 0 0 0 12.5-3" />
                         </svg>
                         تلاش مجدد
                    </button>}
          </div>
     </div>;
}
