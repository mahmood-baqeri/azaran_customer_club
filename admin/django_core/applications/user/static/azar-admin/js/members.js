(() => {
  const root = document.querySelector(".members");
  const remote = root.querySelector("#remote");
  const confirmDialog = root.querySelector("#confirm-action");
  const calendar = new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
    year: "numeric", month: "2-digit", day: "2-digit", timeZone: "Asia/Tehran"
  });
  const fa = text => text.replace(/[0-9]/g, n => "۰۱۲۳۴۵۶۷۸۹"[n]);
  function prepare(container) {
    container.querySelectorAll("[data-num]").forEach(el => { el.textContent = fa(el.textContent); });
    container.querySelectorAll("time[datetime]").forEach(el => {
      const date = new Date(el.dateTime);
      if (!isNaN(date)) el.textContent = calendar.format(date);
    });
    container.querySelectorAll("[data-jalali]").forEach(input => {
      if (/^\d{4}-\d{2}-\d{2}$/.test(input.value) && Number(input.value.slice(0,4)) > 1700 && !isNaN(Date.parse(input.value))) {
        input.value = calendar.format(new Date(input.value));
      }
    });
    container.querySelectorAll("form[data-mode]").forEach(form => {
      const active = form.elements.is_active;
      const sync = () => { form.elements.note.required = active.value === "0"; };
      sync();
      active.addEventListener("change", sync);
    });
  }
  prepare(root);
  const search = root.querySelector("[data-search]");
  if (search) {
    let timer;
    const run = () => {
      clearTimeout(timer);
      const url = new URL(location.href);
      if (search.value.trim()) url.searchParams.set("q", search.value.trim());
      else url.searchParams.delete("q");
      url.searchParams.delete("page");
      if (url.href !== location.href) location.replace(url);
    };
    search.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(run, 600);
    });
    search.addEventListener("keydown", e => {
      if (e.key === "Enter") { e.preventDefault(); run(); }
    });
    if (search.value) {
      search.focus({preventScroll:true});
      search.setSelectionRange(search.value.length, search.value.length);
    }
  }

  function decision(form) {
    const reject = form.elements.decision.value === "rejected";
    form.elements.reason.required = reject;
    form.elements.reason.disabled = !reject;
    form.querySelector("[data-impact]").textContent = reject
      ? "علت رد به عضو نمایش داده می‌شود."
      : "پس از تأیید یک مدرک، عضو می‌تواند درخواست هدیه یا اقلام تبلیغاتی ثبت کند.";
  }

  root.addEventListener("change", async e => {
    const input = e.target;
    if (input.name === "decision") decision(input.form);
    if (!input.matches("[data-province]")) return;
    const city = input.form.querySelector("[data-city]");
    const province = input.value;
    city.replaceChildren(new Option("انتخاب شهر", ""));
    city.disabled = true;
    if (!province) { city.disabled = false; return; }
    try {
      const url = new URL(root.dataset.cities, location.origin);
      url.searchParams.set("province", province);
      url.searchParams.set("mode", input.form.dataset.mode || "filter");
      const response = await fetch(url);
      if (!response.ok) throw Error();
      const data = await response.json();
      if (input.value !== province) return;
      data.cities.forEach(c => city.add(new Option(c.name, c.id)));
      city.disabled = false;
    } catch {
      if (input.value === province) city.replaceChildren(new Option("دریافت شهرها ناموفق بود. استان را دوباره انتخاب کنید.", ""));
    }
  });

  root.addEventListener("click", async event => {
    const el = event.target.closest("a,button");
    if (!el) return;
    if (el.hasAttribute("data-editor") && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
      event.preventDefault();
      if (remote.open || remote.hasAttribute("aria-busy")) return;
      remote.setAttribute("aria-busy", "true");
      try {
        const response = await fetch(el.href);
        const doc = new DOMParser().parseFromString(await response.text(), "text/html");
        const editor = doc.querySelector("[data-editor-body]");
        if (!response.ok || !editor) throw Error();
        remote.replaceChildren(editor);
        prepare(remote);
        remote.showModal();
      } catch {
        location.assign(el.href);
      } finally { remote.removeAttribute("aria-busy"); }
    }
    if (el.dataset.open) {
      const dialog = document.getElementById(el.dataset.open);
      dialog.querySelectorAll("img[data-src]").forEach(img => { if (!img.src) img.src = img.dataset.src; });
      const form = dialog.querySelector("[data-review]");
      if (form?.elements.decision) decision(form);
      dialog.showModal();
    }
    if (el.hasAttribute("data-zoom")) {
      const zoom = el.closest(".proof").classList.toggle("zoomed");
      el.querySelector("span").textContent = zoom ? "بازگشت به بررسی" : "بزرگ‌نمایی مدرک";
    }
    if (el.hasAttribute("data-delete")) el.closest(".editor").querySelector("[data-delete-form]").requestSubmit();
    if (el.hasAttribute("data-close") || (el.hasAttribute("data-back") && remote.open)) {
      if (el.hasAttribute("data-back")) event.preventDefault();
      el.closest("dialog").close();
    }
  });

  root.addEventListener("invalid", event => {
    const details = event.target.closest("details");
    if (details) details.open = true;
  }, true);
  root.addEventListener("submit", event => {
    const form = event.target;
    if (form.dataset.confirm && !form.dataset.accepted) {
      event.preventDefault();
      confirmDialog.querySelector("p").textContent = form.dataset.confirm;
      confirmDialog.returnValue = "";
      confirmDialog.addEventListener("close", () => {
        if (confirmDialog.returnValue === "yes") {
          form.dataset.accepted = "true";
          form.requestSubmit();
        }
      }, {once:true});
      confirmDialog.showModal();
      return;
    }
    if (form.matches("[data-review]")) {
      if (!form.elements.decision) { event.preventDefault(); return; }
      if (form.elements.decision.value === "rejected") {
        if (!form.elements.reason.value.trim()) {
          event.preventDefault();
          form.elements.reason.value = "";
          form.elements.reason.reportValidity();
          return;
        }
        form.action = form.dataset.reject;
      }
    }
    const city = form.querySelector("[data-city]");
    if (city?.disabled) {
      event.preventDefault();
      city.closest("details")?.setAttribute("open", "");
      city.scrollIntoView({block:"center"});
    }
  });
})();
