(() => {
  const fa = n => Number(n).toLocaleString("fa-IR");
  function sum(form) {
    const total = [...form.querySelectorAll('[name^="weight_"]')].reduce((n, input) => n + Number(input.value), 0);
    const wheel = form.elements.game.value === "wheel";
    form.querySelector("[data-total]").textContent = wheel
      ? "مجموع احتمال‌ها " + fa(total) + "٪ · مجموع باید ۱۰۰٪ باشد."
      : "مجموع وزن‌ها " + fa(total) + " · احتمال هر جایزه برابر سهم وزن آن از مجموع است.";
  }
  function setup(form) {
    const game = form.elements.game.value;
    for (const wrap of form.querySelectorAll("[data-games]")) {
      const field = wrap.dataset.field || "";
      const extra = (form.elements.four_choices && /^option_[45]$/.test(field)) ||
        (form.elements.nine_tiles && /^(tile|label)_(9|10|11)(_|$)/.test(field));
      const show = wrap.dataset.games.split(" ").includes(game) && !extra;
      wrap.hidden = !show;
      wrap.querySelectorAll("input,textarea,select").forEach(el => {el.disabled = !show;});
      if (field.startsWith("weight_")) {
        wrap.querySelector("label").textContent = (game === "wheel" ? "احتمال برد (٪) " : "وزن جایزه ") + fa(+field.slice(7)+1);
      }
    }
    form.elements.correct.max = form.elements.four_choices ? 4 : 6;
    sum(form);
  }
  function prepare(root) {
    root.querySelectorAll(".cw-form").forEach(setup);
    root.querySelectorAll('img[src^="/assets/"]').forEach(img => {
      const path = img.getAttribute("src");
      if (/^\/assets\/(icons\/gift_[2-5]|logo_1)\.png$/.test(path)) {
        img.src = "/static/azar-admin/images/challenge-" + path.split("/").pop();
      }
    });
  }
  prepare(document);
  const remote = document.querySelector("#remote");
  new MutationObserver(() => prepare(remote)).observe(remote, {childList:true});
  document.addEventListener("input", e => {
    const form = e.target.closest(".cw-form");
    if (form && e.target.name.startsWith("weight_")) sum(form);
  });
  document.addEventListener("change", e => {
    const form = e.target.closest(".cw-form");
    if (form && e.target.name === "game") setup(form);
    if (e.target.matches("#puzzles input[type=file]")) {
      const files = [...e.target.files];
      e.target.setCustomValidity(files.length > 10 ? "حداکثر ۱۰ تصویر انتخاب کنید." : "");
      e.target.reportValidity();
      e.target.form.querySelector("ol").replaceChildren(...files.map(file => {
        const li = document.createElement("li"); li.textContent = file.name; return li;
      }));
    }
    if (form && e.target.type === "file" && e.target.files[0]) {
      const img = form.querySelector('[data-image="' + e.target.name.replace("_upload", "_url") + '"]');
      if (img && e.target.files[0].size <= 5242880) {
        const reader = new FileReader();
        reader.onload = () => {img.src = reader.result; img.hidden = false;};
        reader.readAsDataURL(e.target.files[0]);
      }
    }
  });
  document.querySelectorAll(".cw-demo").forEach(dialog => {
    const result = dialog.querySelector(".cw-result");
    const tiles = [...dialog.querySelectorAll("[data-pick]")];
    let target, tries;
    const reset = () => {
      result.textContent = "";
      tiles.forEach(tile => {tile.disabled = false;});
      target = tiles[Math.floor(Math.random()*tiles.length)];
      tries = +dialog.dataset.tries;
    };
    reset();
    dialog.addEventListener("close",reset);
    dialog.addEventListener("click", event => {
      const btn = event.target.closest("button");
      if (!btn) return;
      if (btn.hasAttribute("data-answer")) result.textContent = btn.dataset.answer ? "پاسخ درست است." : "دوباره تلاش کنید.";
      if (btn.hasAttribute("data-pick")) {
        btn.disabled = true;
        tries--;
        result.textContent = btn === target ? "گنج را پیدا کردید!" : tries ? fa(tries) + " فرصت دیگر" : "فرصت‌ها تمام شد.";
        if (!tries || btn === target) tiles.forEach(t => {t.disabled = true;});
      }
      if (btn.hasAttribute("data-play")) {
        const prizes = [...dialog.querySelectorAll("[data-prize]")];
        let ticket = Math.random() * prizes.reduce((n, p) => n + Number(p.dataset.weight), 0);
        const choice = prizes.find(p => (ticket -= Number(p.dataset.weight)) < 0);
        result.textContent = fa(choice?.dataset.prize ?? dialog.dataset.reward) + " امتیاز آزمایشی";
      }
    });
  });
})();
