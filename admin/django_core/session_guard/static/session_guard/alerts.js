(() => {
  const link = document.querySelector("[data-guard-url]");
  if (!link) return;
  let busy = false;
  async function check() {
    if (busy || document.hidden) return;
    busy = true;
    try {
      const response = await fetch(link.dataset.guardUrl, {cache:"no-store"});
      const data = await response.json();
      if (data.error_code === "SESSION_REVOKED") { location.reload(); return; }
      if (!Number.isInteger(data.guard_alerts)) return;
      const n = data.guard_alerts;
      link.hidden = !n;
      link.textContent = "هشدار امنیتی (" + n + ")";
      const counter = document.querySelector("[data-security-counter]");
      if (counter) counter.textContent = n + " هشدار بررسی‌نشده";
    } catch { /* Retry on the next poll. */ }
    finally { busy = false; }
  }
  setInterval(check,20000);
  document.addEventListener("visibilitychange",check);
})();