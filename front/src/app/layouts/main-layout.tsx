// front/src/app/layouts/main-layout.tsx
import RoleProfileModal from "../../modules/user_module/components/RoleProfileModal";
import { Outlet } from "react-router-dom";
import { useEffect } from "react";
import "../../shared/styles/desktop-layout.css";
import { LayoutProvider, useLayout } from "../contexts/layout-context";

function LayoutContent() {
     const { bodyClassName } = useLayout();

     useEffect(() => {
          // پاکسازی کلاس‌های قبلی و اضافه کردن کلاس جدید
          document.body.className = bodyClassName || "";

          return () => {
               document.body.className = "";
          };
     }, [bodyClassName]);

     return (
          <div className="page-content-wrapper container" dir="rtl" lang="fa">
               <Outlet />
               <RoleProfileModal />
          </div>
     );
}

export default function MainLayout() {
     return (
          <LayoutProvider>
               <LayoutContent />
          </LayoutProvider>
     );
}