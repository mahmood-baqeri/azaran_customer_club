document.addEventListener("change", ({target}) => {
  const form = target.closest(".site-editor");
  if (!form) return;
  const preview = form.querySelector("[data-site-preview]");
  if (target.matches("[data-setting-key]")) {
    form.querySelector('[role="alert"]')?.remove();
    const photo = target.selectedOptions[0].hasAttribute("data-photo");
    const fileLabel = form.querySelector("[data-setting-photo]");
    const textLabel = form.querySelector("[data-setting-text]");
    fileLabel.hidden = fileLabel.querySelector("input").disabled = !photo;
    textLabel.hidden = textLabel.querySelector("textarea").disabled = photo || !target.value;
    fileLabel.querySelector("input").value = "";
    textLabel.querySelector("textarea").value = "";
    preview.hidden = true;
  }
  if (target.type === "file") {
    const file = target.files[0];
    target.setCustomValidity("");
    if (!preview.dataset.original) preview.dataset.original = preview.getAttribute("src") || "";
    if (!file || file.size === 0 || file.size > 5 * 1024 * 1024 || !/\.(jpe?g|png|webp)$/i.test(file.name)) {
      preview.hidden = !preview.dataset.original;
      if (!preview.hidden) preview.src = preview.dataset.original;
      if (file) {
        target.setCustomValidity("تصویر JPG، PNG یا WebP غیرخالی تا ۵ مگابایت انتخاب کنید.");
        target.reportValidity();
      }
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      if (target.files[0] !== file) return;
      preview.src = reader.result;
      preview.hidden = false;
    };
    reader.readAsDataURL(file);
  }
  if (target.name === "destination" || target.name === "audience") {
    const {destination, audience} = form.elements;
    const required = {project:"executive",factor:"seller"}[destination.value];
    destination.setCustomValidity(required && required !== audience.value
      ? (required === "seller" ? "ثبت فاکتور فقط برای فروشندگان است." : "ثبت پروژه فقط برای مجریان است.") : "");
    destination.reportValidity();
  }
});
