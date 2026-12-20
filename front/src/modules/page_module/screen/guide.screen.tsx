import { Link } from "react-router-dom";
import { BsChevronRight, BsDownload } from "react-icons/bs";
import { AUTH_ROUTES } from "../../auth_module/routes";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";
import GuidePdfViewer from "../components/GuidePdfViewer";
import "../../../shared/styles/guide.css";

const GUIDE_PDF_URL = `${import.meta.env.BASE_URL}assets/Azar-Club-Rules-Points.pdf`;

export default function GuideScreen() {
     return (
          <main className="club-guide" dir="rtl" lang="fa">
               <header className="club-guide__header">
                    <div className="club-guide__heading">
                         <Link className="club-guide__back" to={AUTH_ROUTES.login} aria-label="بازگشت به ورود">
                              <BsChevronRight size={19} aria-hidden="true" />
                         </Link>
                         <h1>راهنما و قوانین باشگاه</h1>
                    </div>
                    <MyImage className="club-guide__logo" src={ICONS.logo} alt="باشگاه مشتریان آذر" />
               </header>
               <GuidePdfViewer url={GUIDE_PDF_URL} />
               <footer className="club-guide__footer">
                    <a href={GUIDE_PDF_URL} target="_blank" rel="noopener noreferrer">باز کردن PDF</a>
                    <a href={GUIDE_PDF_URL} download><BsDownload aria-hidden="true" /> دانلود PDF</a>
               </footer>
          </main>
     );
}
