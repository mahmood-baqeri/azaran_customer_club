const form = document.getElementById("loginForm");
const eye = document.getElementById("eye");
const password = document.getElementById("password");
if (eye && password) {
  eye.addEventListener("click", () => {
    const visible = password.type === "password";
    password.type = visible ? "text" : "password";
    eye.textContent = visible ? "پنهان" : "نمایش";
    eye.setAttribute("aria-pressed", String(visible));
  });
}
const submit = form.querySelector(".enter");
const label = submit.textContent;
form.addEventListener("submit", () => {
  submit.disabled = true;
  submit.textContent = "در حال ارسال…";
});
window.addEventListener("pageshow", () => {
  submit.disabled = false;
  submit.textContent = label;
});
