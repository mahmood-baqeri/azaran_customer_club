import { Navigate, useParams } from "react-router-dom";
import { PROJECT_ROUTES } from "../routes";

export default function ProjectAttachmentsRedirect() {
     const { id } = useParams<{ id: string }>();

     if (!id) return <Navigate to={PROJECT_ROUTES.list} replace />;

     return <Navigate to={PROJECT_ROUTES.detail(id)} replace state={{ openProjectAttachments: true }} />;
}
