// src/modules/auth_module/components/auth-guard.tsx

import { useEffect, useRef } from "react";
import { BASE_URL } from "../../../shared/constants/env";
import { apiGET } from "../../../shared/api/http";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { getLocalStorage } from "../../../shared/storage/local-storage";
import { Token } from "../../../shared/constants/storage-keys";
import { AUTH_ROUTES } from "../routes";

export default function AuthGuard() {
     const token = getLocalStorage(Token);
     const isAuthenticated = !!token && token !== "undefined" && token !== "null";

     const location = useLocation();
     const checking = useRef(false);
     useEffect(() => {
          if (!isAuthenticated) return;
          async function check() {
               if (checking.current || document.hidden) return;
               checking.current = true;
               try {
                    await apiGET(BASE_URL + "auth/session/");
               } catch {
                    // Revocation and token refresh are handled in the shared HTTP client.
               } finally {
                    checking.current = false;
               }
          }
          void check();
          const timer = window.setInterval(check, 20000);
          document.addEventListener("visibilitychange", check);
          return () => {
               window.clearInterval(timer);
               document.removeEventListener("visibilitychange", check);
          };
     }, [isAuthenticated, location.pathname]);

     // ❌ اگر کاربر لاگین نبود، به صفحه لاگین هدایت شود
     if (!isAuthenticated) {
          return <Navigate to={AUTH_ROUTES.login} replace />;
     }

     // ✅ اگر لاگین بود، اجازه ورود به صفحه را بده
     return <Outlet />;
}