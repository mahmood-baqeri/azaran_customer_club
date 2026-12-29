document.addEventListener("change", ({target}) => {
  if (!target.matches("[data-gift-stage], #gift-status select[name=carrier]")) return;
  const form = target.form;
  const fields = form.querySelector(".shipment");
  fields.disabled = fields.hidden = form.elements.new_status.value === "preparing";
  form.elements.tracking_code.required = form.elements.carrier.value !== "pickup";
});
document.addEventListener("submit", event => {
  const form = event.target;
  if (form.id !== "gift-status" || !form.elements.note) return;
  const note = form.elements.note;
  if (event.submitter?.value === "rejected" && !note.value.trim()) {
    event.preventDefault();
    note.setCustomValidity("برای رد سفارش، علت را وارد کنید.");
    note.reportValidity();
    note.setCustomValidity("");
  }
}, true);
