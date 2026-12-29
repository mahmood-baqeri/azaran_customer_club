(() => {
  const root = document.querySelector(".members");
  const viewer = root.querySelector("#review-photo");
  const money = new Intl.NumberFormat("fa-IR");
  function format() {
    root.querySelectorAll("[data-money]").forEach(el => {
      if (/^\d+$/.test(el.textContent)) el.textContent = money.format(Number(el.textContent));
    });
  }
  format();
  new MutationObserver(format).observe(root.querySelector("#remote"), {childList:true});
  root.addEventListener("click", event => {
    const pick = event.target.closest("[data-pick]");
    if (pick) {
      const form = root.querySelector("#check-item");
      form.elements.verdict.value = pick.dataset.pick;
      form.elements.verdict.dispatchEvent(new Event("change", {bubbles:true}));
      (pick.dataset.pick === "reject" ? form.elements.reason : form.elements.points).focus();
    }
    const photo = event.target.closest("[data-photo]")?.querySelector("img");
    if (!photo) return;
    viewer.querySelector("strong").textContent = photo.alt;
    viewer.querySelector("img").src = photo.src;
    viewer.showModal();
  });
  let timer, pending;
  root.addEventListener("input", event => {
    const input = event.target;
    if (!input.matches("[data-member]")) return;
    clearTimeout(timer);
    pending?.abort();
    const form = input.form;
    const select = form.elements.user;
    const hint = form.querySelector("[data-results]");
    const term = input.value.trim();
    select.replaceChildren(new Option("انتخاب عضو", ""));
    hint.textContent = term.length < 3 ? "حداقل سه حرف وارد کنید." : "در حال جست‌وجو…";
    if (term.length < 3) return;
    timer = setTimeout(async () => {
      pending = new AbortController();
      const url = new URL(form.action);
      url.searchParams.set("member", term);
      try {
        const response = await fetch(url, {signal:pending.signal});
        if (!response.ok) throw Error();
        const {results} = await response.json();
        if (input.value.trim() !== term) return;
        results.forEach(row => select.add(new Option(row.label, row.id)));
        hint.textContent = !results.length ? "عضوی پیدا نشد." :
          results.length === 20 ? "۲۰ نتیجه اول نمایش داده شده است. جست‌وجو را دقیق‌تر کنید." : "عضو را از فهرست انتخاب کنید.";
      } catch (error) {
        if (error.name !== "AbortError") hint.textContent = "جست‌وجو انجام نشد. دوباره تلاش کنید.";
      }
    }, 300);
  });

  function impact(form) {
    const summary = form.querySelector("[data-summary]");
    const raw = form.elements.points.value.trim().replace(/[۰-۹٠-٩]/g, d => String(d.charCodeAt(0) & 15));
    const points = Number(raw);
    const valid = /^\d+$/.test(raw) && points > 0 && points <= 2147483647;
    form.elements.points.setCustomValidity(raw && !valid ? "امتیاز باید عدد صحیح مثبت باشد." : "");
    const balance = Number(summary.dataset.balance);
    const after = form.elements.points.disabled ? balance : valid ? balance + points : null;
    summary.querySelector("b").textContent = after === null ? "—" : money.format(after);
  }
  root.addEventListener("input", event => {
    if (event.target.name === "points") impact(event.target.form);
  });
  root.addEventListener("change", event => {
    const input = event.target;
    if (input.name === "verdict") {
      const form = input.form;
      const reject = input.value === "reject";
      form.action = reject ? form.dataset.reject : form.dataset.approve;
      form.elements.points.disabled = reject;
      form.elements.points.closest("label").hidden = reject;
      form.elements.reason.required = reject;
      impact(form);
      root.querySelector('[form="check-item"]').textContent = reject ? "ثبت رد" : "ثبت تأیید";
    }
    if (input.type !== "file") return;
    const label = input.closest("label");
    label.querySelector(".review-preview")?.remove();
    const file = input.files[0];
    if (!file?.type.startsWith("image/")) return;
    const img = new Image();
    img.className = "review-preview";
    img.alt = "پیش‌نمایش";
    img.onload = img.onerror = () => URL.revokeObjectURL(img.src);
    img.src = URL.createObjectURL(file);
    label.append(img);
  });
})();
