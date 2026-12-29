(() => {
  const remote = document.querySelector("#remote");
  const history = [];
  remote.addEventListener("close", () => { history.length = 0; });
  // Keep the original question and its scroll position while inspecting replies.
  remote.addEventListener("click", async event => {
    const link = event.target.closest("[data-related], [data-qa-back]");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (link.hasAttribute("data-qa-back")) {
      if (!history.length) return;
      event.preventDefault();
      event.stopPropagation();
      const last = history.pop();
      remote.replaceChildren(last.body);
      remote.scrollTop = last.top;
      last.link.focus({preventScroll:true});
      return;
    }
    event.preventDefault();
    if (remote.hasAttribute("aria-busy")) return;
    const body = remote.firstElementChild;
    remote.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(link.href);
      const doc = new DOMParser().parseFromString(await response.text(), "text/html");
      const next = doc.querySelector("[data-editor-body]");
      if (!response.ok || !next) throw Error();
      if (!remote.open || remote.firstElementChild !== body) return;
      history.push({body, top:remote.scrollTop, link});
      next.querySelectorAll("[data-num]").forEach(el => {
        el.textContent = el.textContent.replace(/[0-9]/g, n => "۰۱۲۳۴۵۶۷۸۹"[n]);
      });
      next.querySelectorAll("time").forEach(el => {
        el.textContent = new Date(el.dateTime).toLocaleDateString("fa-IR", {timeZone:"Asia/Tehran"});
      });
      remote.replaceChildren(next);
      remote.scrollTop = 0;
      next.querySelector(".close").focus();
    } catch {
      if (remote.open) location.assign(link.href);
    } finally {remote.removeAttribute("aria-busy");}
  });
  document.addEventListener("click", event => {
    const button = event.target.closest("[data-reject], [data-cancel-reject]");
    if (!button) return;
    const root = button.closest(".qa-detail");
    const rejecting = button.hasAttribute("data-reject");
    root.querySelectorAll("[data-main], .note").forEach(el => {el.hidden = rejecting;});
    root.querySelectorAll("[data-alt], #qa-reject").forEach(el => {el.hidden = !rejecting;});
    if (rejecting) root.querySelector("textarea").focus();
  });
  document.addEventListener("input", e => {
    if (e.target.matches("#qa-reject textarea"))
      e.target.setCustomValidity(e.target.value.trim() ? "" : "دلیل رد را وارد کنید.");
  });
})();
