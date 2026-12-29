(() => {
  const root = document.querySelector(".members");
  const fa = new Intl.NumberFormat("fa-IR");
  const signed = new Intl.NumberFormat("fa-IR", {signDisplay:"exceptZero"});
  const digits = s => s.replace(/[۰-۹٠-٩]/g, c => String(c.charCodeAt(0) & 15));
  function format(scope) {
    scope.querySelectorAll("[data-quantity]").forEach(el => {
      const n = Number(el.textContent);
      if (Number.isFinite(n)) el.textContent = (el.hasAttribute("data-signed") ? signed : fa).format(n);
    });
  }
  format(root);
  const remote = root.querySelector("#remote");
  new MutationObserver(() => format(remote)).observe(remote,{childList:true});
  const form = root.querySelector("[data-adjust]");
  if (form) {
    const update = () => {
      const amount = Number(digits(form.elements.amount.value));
      const balance = Number(form.dataset.adjust);
      const next = balance + (form.elements.direction.value === "spent" ? -amount : amount);
      form.querySelector("[data-after]").textContent = Number.isSafeInteger(amount) && amount > 0 ? fa.format(next) : "—";
      form.elements.amount.setCustomValidity(next < 0 && form.elements.direction.value === "spent" ? "موجودی کافی نیست." : "");
    };
    form.addEventListener("input", update);
    update();
  }
  const input = root.querySelector("[data-lookup]");
  if (!input) return;
  const person = root.querySelector("[data-person]");
  const hint = root.querySelector("[data-hint]");
  let timer, pending;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    pending?.abort();
    const term = input.value.trim();
    person.replaceChildren(new Option("همه اعضا",""));
    hint.textContent = term.length < 2 ? "حداقل دو حرف وارد کنید." : "در حال جست‌وجو…";
    if (term.length < 2) return;
    timer = setTimeout(async () => {
      pending = new AbortController();
      const url = new URL(input.form.action);
      url.searchParams.set("lookup",term);
      try {
        const response = await fetch(url,{signal:pending.signal});
        if (!response.ok) throw Error();
        const {matches} = await response.json();
        if (input.value.trim() !== term) return;
        matches.forEach(row => person.add(new Option(row.title,row.id)));
        if (matches.length === 1) person.selectedIndex = 1;
        hint.textContent = matches.length === 1 ? "عضو انتخاب شد." : matches.length ? "عضو را از فهرست انتخاب کنید." : "عضوی پیدا نشد.";
      } catch (error) {
        if (error.name !== "AbortError") hint.textContent = "جست‌وجو انجام نشد. دوباره تلاش کنید.";
      }
    },300);
  });
})();
