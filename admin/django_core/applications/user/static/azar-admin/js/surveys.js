document.addEventListener("change", event => {
  const radio = event.target;
  if (!radio.matches('.sv fieldset input[type=radio]')) return;
  const container = radio.closest(".editor");
  const reason = radio.closest("fieldset").querySelector("textarea");
  if (reason) reason.hidden = !["little","very_little"].includes(radio.value);
  for (const field of container.querySelectorAll("[data-parent]")) {
    if ("q" + field.dataset.parent === radio.name) field.hidden = field.dataset.option !== radio.value;
  }
});
