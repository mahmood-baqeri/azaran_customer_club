(() => {
  const root = document.querySelector(".members");
  const fa = new Intl.NumberFormat("fa-IR");
  function sync(form) {
    const select = form.elements.verdict;
    const reject = select.value === "rejected";
    const approve = select.value === "approved";
    if (select.value) form.action = select.selectedOptions[0].dataset.target;
    form.elements.reason.required = reject;
    const total = Number(form.dataset.balance) - Number(form.dataset.before)
      + (approve ? Number(form.dataset.reward) : 0);
    form.querySelector("[data-next]").textContent = select.value ? fa.format(total) : "—";
    form.closest(".editor").querySelector('[form="gallery-decision"]').textContent =
      approve ? "ثبت تأیید" : reject ? "ثبت رد" : "ثبت تصمیم";
  }
  root.addEventListener("click", e => {
    const zoom = e.target.closest(".gallery-card [data-zoom]");
    if (zoom) {
      const expanded = zoom.closest(".proof").classList.contains("zoomed");
      zoom.querySelector("span").textContent = expanded ? "بازگشت به بررسی" : "بزرگ‌نمایی عکس";
      zoom.setAttribute("aria-expanded", String(expanded));
    }
    const pick = e.target.closest("[data-verdict]");
    if (!pick) return;
    const form = root.querySelector("#gallery-decision");
    form.elements.verdict.value = pick.dataset.verdict;
    sync(form);
    form.elements.reason.focus();
  });
  root.addEventListener("submit", e => {
    if (e.target.id !== "gallery-decision") return;
    sync(e.target);
    const reason = e.target.elements.reason;
    if (reason.required && !reason.value.trim()) {
      e.preventDefault();
      reason.value = "";
      reason.reportValidity();
    }
  });
  root.addEventListener("change", async e => {
    const input = e.target;
    const form = input.form;
    if (input.name === "verdict") sync(form);
    if (input.name === "photo") {
      const img = form.querySelector(".gallery-upload");
      const file = input.files[0];
      img.hidden = !file;
      if (file) {
        img.onload = img.onerror = () => URL.revokeObjectURL(img.src);
        img.src = URL.createObjectURL(file);
      }
    }
    if (!input.matches("[data-gallery-province]")) return;
    const city = form.elements.city;
    const province = input.value;
    city.replaceChildren(new Option("انتخاب شهر", ""));
    if (!province) return;
    try {
      const url = new URL(form.action);
      url.searchParams.set("province", province);
      const response = await fetch(url);
      if (!response.ok) throw Error();
      const data = await response.json();
      if (input.value === province) data.cities.forEach(c => city.add(new Option(c.name,c.id)));
    } catch {
      if (input.value === province) city.replaceChildren(new Option("استان را دوباره انتخاب کنید", ""));
    }
  });
  const fallback = img => {
    if (img.matches(".gallery-thumb,.gallery-preview")) {
      img.hidden = true;
      img.nextElementSibling.hidden = false;
      const zoom = img.closest("[data-zoom]");
      if (zoom) {
        zoom.disabled = true;
        zoom.querySelector("span").hidden = true;
      }
    }
  };
  root.addEventListener("error", e => fallback(e.target), true);
  root.querySelectorAll("img").forEach(img => { if (img.complete && !img.naturalWidth) fallback(img); });
})();
