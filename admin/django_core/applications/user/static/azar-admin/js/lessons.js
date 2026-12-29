(() => {
  const panel = document.querySelector(".members");
  panel.querySelector("[data-lesson-category]")?.addEventListener("change", event => {
    event.target.form.requestSubmit();
  });
  const previews = new WeakMap();
  function release(player) {
    player.pause();
    const url = previews.get(player);
    if (url) URL.revokeObjectURL(url);
    previews.delete(player);
  }
  panel.addEventListener("change", event => {
    const input = event.target;
    if (!input.matches('.lesson input[name="video"]')) return;
    const player = input.form.querySelector("video");
    player.dataset.original ??= player.getAttribute("src") || "";
    release(player);
    const file = input.files[0];
    const src = file ? URL.createObjectURL(file) : player.dataset.original;
    if (file) previews.set(player, src);
    player.hidden = !src;
    if (src) player.src = src;
    else player.removeAttribute("src");
    player.load();
  });
  panel.querySelector("#remote").addEventListener("close", event => {
    const dialog = event.currentTarget;
    dialog.querySelectorAll("video").forEach(release);
    dialog.replaceChildren();
  });
})();
