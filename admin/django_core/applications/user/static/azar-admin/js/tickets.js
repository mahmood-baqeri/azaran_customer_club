(() => {
  const panel = document.querySelector(".members");
  const modal = panel.querySelector("#remote");
  panel.querySelector("#ticket-filters[data-errors]")?.showModal();

  function bottom() {
    const thread = panel.querySelector(".thread");
    if (thread) thread.scrollTop = thread.scrollHeight;
  }
  bottom();
  new MutationObserver(bottom).observe(modal, {childList:true});
  modal.addEventListener("close", () => {
    if (modal.querySelector("[data-chat]")) location.reload();
  });

  let timer, controller;
  panel.addEventListener("input", event => {
    const input = event.target;
    if (!input.matches("[data-members]")) return;
    clearTimeout(timer);
    controller?.abort();
    input.form.elements.user.value = "";
    const results = input.closest(".member-find").querySelector("[data-results]");
    const q = input.value.trim();
    results.textContent = q.length < 2 ? "حداقل دو حرف یا رقم وارد کنید." : "در حال جست‌وجو…";
    if (q.length < 2) return;
    controller = new AbortController();
    const signal = controller.signal;
    timer = setTimeout(async () => {
      try {
        const response = await fetch(input.dataset.members + "?q=" + encodeURIComponent(q), {signal});
        const data = await response.json();
        if (signal.aborted) return;
        results.textContent = data.items.length ? "" : "عضوی یافت نشد.";
        for (const row of data.items) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.textContent = row.label;
          btn.onclick = () => {
            input.value = row.label;
            input.form.elements.user.value = row.id;
            results.replaceChildren();
          };
          results.append(btn);
        }
      } catch {
        if (!signal.aborted) results.textContent = "جست‌وجوی عضو انجام نشد. دوباره تلاش کنید.";
      }
    }, 300);
  });

  panel.addEventListener("change", event => {
    const el = event.target;
    if (el.matches("[data-reply] select[name=status]")) {
      el.form.querySelector("[data-reason]").hidden = el.value !== "closed";
    }
    if (!el.matches(".ticket input[type=file]")) return;
    const file = el.files[0];
    const error = !file ? "" : !file.size ? "فایل انتخاب‌شده خالی است." :
      file.size > 5242880 ? "حداکثر حجم پیوست ۵ مگابایت است." :
      /\.(pdf|jpe?g|png|gif|webp)$/i.test(file.name) ? "" : "فقط تصویر یا PDF انتخاب کنید.";
    el.setCustomValidity(error);
    el.form.querySelector("[data-file-error]").textContent = error;
  });

  panel.addEventListener("submit", async event => {
    const form = event.target;
    if (!form.matches("[data-reply]")) return;
    event.preventDefault();
    if (form.dataset.busy) return;
    const action = event.submitter?.value || "save";
    const error = form.querySelector("[data-error]");
    if ((action === "send" || form.elements.file.files.length) && !form.elements.text.value.trim()) {
      error.textContent = "متن پیام را وارد کنید.";
      form.elements.text.focus();
      return;
    }
    const body = new FormData(form);
    body.set("action",action);
    form.dataset.busy = "1";
    const buttons = form.querySelectorAll("button");
    buttons.forEach(btn => btn.disabled = true);
    try {
      const response = await fetch(form.getAttribute("action"),{method:"POST",body,headers:{"X-Requested-With":"XMLHttpRequest"}});
      if (response.status === 403 || response.redirected) {
        error.textContent = "نشست یا دسترسی شما معتبر نیست. دوباره وارد پنل شوید.";
        return;
      }
      if (response.status === 413) {
        error.textContent = "حجم پیوست بیش از حد مجاز است.";
        return;
      }
      const doc = new DOMParser().parseFromString(await response.text(),"text/html");
      const editor = doc.querySelector("[data-chat]");
      if (!response.ok || !editor) throw Error();
      const formatter = new Intl.DateTimeFormat("fa-IR",{timeZone:"Asia/Tehran",year:"numeric",month:"2-digit",day:"2-digit"});
      editor.querySelectorAll("time[datetime]").forEach(el => {
        const date = new Date(el.dateTime);
        if (!isNaN(date)) el.textContent = formatter.format(date);
      });
      editor.querySelectorAll("[data-num]").forEach(el => el.textContent = el.textContent.replace(/[0-9]/g, n => "۰۱۲۳۴۵۶۷۸۹"[n]));
      form.closest("[data-chat]").replaceWith(editor);
      bottom();
      editor.querySelector(".errorlist")?.scrollIntoView({block:"nearest"});
    } catch {
      error.textContent = "نتیجهٔ ثبت مشخص نیست. پیش از ارسال مجدد، گفت‌وگو را بررسی کنید.";
    } finally {
      delete form.dataset.busy;
      buttons.forEach(btn => btn.disabled = false);
    }
  });
})();
