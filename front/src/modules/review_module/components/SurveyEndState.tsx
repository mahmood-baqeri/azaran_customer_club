export function SurveyEndState({ completed, onRefresh }: { completed: boolean; onRefresh: () => void }) {
     return <div className="survey-end-state" role="status" dir="rtl">
          {completed ? <img className="survey-end-art" src="/assets/img/survey/completed.png" alt="" /> :
               <div className="survey-end-empty-icon" aria-hidden="true">
                    <svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                         strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
                         <rect x="4" y="3" width="16" height="18" rx="3" />
                         <path d="M8 8h8M8 12h8M8 16h4" />
                    </svg>
               </div>}
          <h1>{completed ? "سپاس از همراهی شما" : "فعلاً نظرسنجی فعالی وجود ندارد"}</h1>
          <p>{completed ? "همه موضوعات نظرسنجی را تکمیل کردی. از زمانی که برای پاسخ‌ها گذاشتی سپاسگزاریم." :
               "هنوز موضوعی برای پاسخ‌گویی در دسترس نیست. پس از انتشار موضوع جدید می‌توانی آن را اینجا ببینی."}</p>
          {!completed && <button className="survey-status-retry" type="button" onClick={onRefresh}>بررسی دوباره</button>}
     </div>;
}
