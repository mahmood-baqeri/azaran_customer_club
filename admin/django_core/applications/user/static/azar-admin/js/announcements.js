(() => {
  const panel = document.querySelector(".members");
  let timer, controller;

  function changed(form) {
    const section = form.closest(".announce");
    const publish = section.querySelector("[data-publish] button");
    if (publish) {
      publish.disabled = true;
      section.querySelector("[data-changed]").hidden = false;
    }
    form.querySelector("[data-draft]").textContent =
      form.elements.scheduled_at.value ? "ذخیره زمان‌بندی" : "ذخیره پیش‌نویس";
  }

  panel.addEventListener("change", event => {
    const form = event.target.closest("[data-announcement]");
    if (!form || event.target.matches("[data-lookup]")) return;
    changed(form);
    if (event.target.name !== "target_type") return;
    clearTimeout(timer);
    controller?.abort();
    const type = event.target.value;
    const field = form.querySelector("[data-recipients]");
    field.hidden = !["user", "users"].includes(type);
    const picked = field.querySelector("[data-picked]");
    if (field.hidden || (type === "user" && picked.childElementCount > 1)) picked.replaceChildren();
    field.querySelector("[data-lookup]").value = "";
    field.querySelector("[data-results]").replaceChildren();
  });

  panel.addEventListener("click", event => {
    const remove = event.target.closest("[data-remove]");
    if (remove) {
      changed(remove.form);
      remove.remove();
    }
  });

  panel.addEventListener("input", event => {
    const input = event.target;
    const form = input.closest("[data-announcement]");
    if (!form) return;
    if (!input.matches("[data-lookup]")) return changed(form);
    clearTimeout(timer);
    controller?.abort();
    const results = form.querySelector("[data-results]");
    const picked = form.querySelector("[data-picked]");
    const query = input.value.trim();
    results.textContent = query.length < 2 ? "حداقل دو حرف یا رقم وارد کنید." : "در حال جست‌وجو…";
    if (query.length < 2) return;
    controller = new AbortController();
    const signal = controller.signal;
    timer = setTimeout(async () => {
      try {
        const response = await fetch(input.dataset.lookup + "?q=" + encodeURIComponent(query), {signal});
        const data = await response.json();
        if (signal.aborted) return;
        results.textContent = data.items.length ? "" : "عضوی یافت نشد.";
        for (const row of data.items) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.textContent = row.label;
          btn.onclick = () => {
            if (form.elements.target_type.value === "user") picked.replaceChildren();
            if (![...picked.querySelectorAll("input")].some(el => el.value === String(row.id))) {
              const chip = document.createElement("button");
              chip.type = "button";
              chip.dataset.remove = "";
              chip.textContent = row.label + " ×";
              const field = document.createElement("input");
              field.type = "hidden";
              field.name = "target_users";
              field.value = row.id;
              chip.append(field);
              picked.append(chip);
              changed(form);
            }
            results.replaceChildren();
            input.value = "";
          };
          results.append(btn);
        }
      } catch {
        if (!signal.aborted) results.textContent = "جست‌وجو انجام نشد. دوباره تلاش کنید.";
      }
    }, 250);
  });
})();
