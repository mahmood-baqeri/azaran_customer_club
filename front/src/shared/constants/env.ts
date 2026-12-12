// src/shared/constants/env.ts

export const APPLEVEL = "1.1.1";

// 1. ابتدا هاست‌های لوکال را تعریف می‌کنیم
const LOCAL_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "::1"];

// 2. تشخیص می‌دهیم که آیا روی سرور هستیم یا لوکال
const useDevProxy = Boolean(import.meta.env.DEV && import.meta.env.VITE_CLUB_DJANGO_ORIGIN);
export const RunInServer = !useDevProxy && !LOCAL_HOSTS.includes(window.location.hostname);
// export const RunInServer = true

// 3. دامنه را بر اساس محیط تنظیم می‌کنیم
export const DOMAIN = RunInServer 
    ? "https://clubtest.azaran.group" 
    : useDevProxy ? window.location.origin : "http://127.0.0.1:8000";

export const Domain_Manager = `${DOMAIN}/manager`;

export const MEDIA = `${DOMAIN}/media/`;
export const BASE_URL = `${Domain_Manager}/api/v1/`;