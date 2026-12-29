(() => {
  const panel = document.querySelector(".members");
  function sync() {
    panel.querySelectorAll(".visit-editor input[name=unlimited]").forEach(box => {
      box.form.elements.capacity.disabled = box.checked;
    });
  }
  sync();
  new MutationObserver(sync).observe(panel.querySelector("#remote"), {childList:true});
  panel.addEventListener("change", event => {
    const input = event.target;
    if (input.name === "unlimited") sync();
    if (input.name === "have_companion") {
      input.form.querySelector("[data-companion]").hidden = !input.checked;
    }
  });
})();
