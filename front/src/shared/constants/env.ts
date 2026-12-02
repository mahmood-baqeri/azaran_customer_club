// src/shared/constants/env.ts

export const APPLEVEL = "1.1.1";

// 1. ابتدا هاست‌های لوکال را تعریف می‌کنیم
const LOCAL_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "::1"];

// 2. تشخیص می‌دهیم که آیا روی سرور هستیم یا لوکال
export const RunInServer = !LOCAL_HOSTS.includes(window.location.hostname);

// 3. دامنه را بر اساس محیط تنظیم می‌کنیم
export const DOMAIN = RunInServer 
    ? "https://clubtest.azaran.group" 
    : "http://127.0.0.1:8000";

export const Domain_Manager = `${DOMAIN}/manager`;

export const MEDIA = `${DOMAIN}/media/`;
export const BASE_URL = `${Domain_Manager}/api/v1/`;