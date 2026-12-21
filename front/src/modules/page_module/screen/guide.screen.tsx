import { Link } from "react-router-dom";
import { BsChevronRight } from "react-icons/bs";
import { AUTH_ROUTES } from "../../auth_module/routes";
import MyImage from "../../../shared/components/image-show";
import { ICONS } from "../../../shared/constants/icons";
import PdfViewer from "../../../shared/components/PdfViewer";
import "../../../shared/styles/guide.css";
const GUIDE_PDF_URL = `${import.meta.env.BASE_URL}assets/club-guide-document.json`;

export default function GuideScreen() {


     return (
          <main className="club-guide" dir="rtl" lang="fa">
               <header className="club-guide__header">
                    <div className="club-guide__heading">
                         <Link className="club-guide__back" to={AUTH_ROUTES.login} aria-label="بازگشت به ورود">
                              <BsChevronRight size={19} aria-hidden="true" />
                         </Link>
                         <h1 className="fs-16">راهنما و قوانین باشگاه</h1>
                    </div>

                    <MyImage className="club-guide__logo" src={ICONS.logo} width={130} alt="باشگاه مشتریان آذر" />
               </header>
               <PdfViewer src={GUIDE_PDF_URL} label="" downloadName="Azar-Club-Rules-Points.pdf" />
          </main>
     );
}
