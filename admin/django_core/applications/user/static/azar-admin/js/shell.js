(() => {
  const body = document.body;
  const sidebar = document.getElementById("az-sidebar");
  const nav = sidebar.querySelector("nav");
  const burger = document.getElementById("az-burger");
  const shade = document.getElementById("az-shade");
  const mobile = matchMedia("(max-width:980px)");
  const menus = document.querySelectorAll(".az-header details");
  const mode = document.getElementById("az-mode");
  const fullscreen = document.getElementById("az-fullscreen");
  document.getElementById("az-date").textContent = new Date().toLocaleDateString("fa-IR", {
    timeZone:"Asia/Tehran", weekday:"long", year:"numeric", month:"long", day:"numeric"
  });

  function theme(dark) {
    body.classList.toggle("dark-theme", dark);
    mode.textContent = dark ? "حالت روشن" : "حالت تیره";
    mode.setAttribute("aria-pressed", String(dark));
  }
  try { theme(localStorage.getItem("azar.admin.theme") === "dark"); } catch { theme(false); }
  mode.addEventListener("click", () => {
    theme(!body.classList.contains("dark-theme"));
    try { localStorage.setItem("azar.admin.theme", body.classList.contains("dark-theme") ? "dark" : "light"); } catch {}
  });

  const links = Array.from(nav.querySelectorAll("a[data-view]"));
  const view = nav.dataset.view;
  const exact = links.find(a => a.dataset.view === view || a.pathname === location.pathname);
  const related = links.filter(a => a.dataset.view !== "app_dashboard:dashboard" &&
    a.dataset.view.split(":")[0] === view.split(":")[0]);
  const active = exact || related.find(a => a.dataset.view.endsWith("_index") &&
      view.startsWith(a.dataset.view.slice(0,-5))) ||
    related.filter(a => location.pathname.startsWith(a.pathname.replace(/\/?$/, "/")))
      .sort((a,b) => b.pathname.length - a.pathname.length)[0] ||
    (related.length === 1 && !view.startsWith("app_dashboard:") ? related[0] : null);
  if (active) {
    active.setAttribute("aria-current", "page");
    const parent = active.closest("details");
    if (parent) {
      parent.open = true;
      parent.classList.add("az-current");
    }
  }

  function badge(element, count) {
    const span = document.createElement("span");
    span.className = "az-count";
    span.textContent = count.toLocaleString("fa-IR");
    element.append(span);
  }
  const totals = new Map();
  document.querySelectorAll(".az-menu a[data-count]").forEach(item => {
    const link = links.find(a => a.pathname === item.pathname);
    if (link && Number(item.dataset.count) > 0) {
      totals.set(link, (totals.get(link) || 0) + Number(item.dataset.count));
    }
  });
  totals.forEach((count, link) => badge(link, count));
  nav.querySelectorAll("details").forEach(group => {
    const count = Array.from(group.querySelectorAll("a")).reduce((n,a) => n + (totals.get(a) || 0), 0);
    if (count) badge(group.querySelector("summary"), count);
  });

  function drawer(open) {
    body.classList.toggle("az-open", open);
    document.querySelector(".az-workspace").inert = open;
    shade.hidden = !open;
    burger.setAttribute("aria-expanded", String(open));
    if (open) (active || sidebar.querySelector("a")).focus();
    else if (mobile.matches) burger.focus();
  }
  burger.addEventListener("click", () => drawer(true));
  shade.addEventListener("click", () => drawer(false));
  mobile.addEventListener("change", () => drawer(false));
  document.addEventListener("click", event => {
    menus.forEach(menu => {
      if (!menu.contains(event.target)) menu.open = false;
    });
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    if (!shade.hidden) drawer(false);
    if (document.querySelector("dialog[open]")) return;
    menus.forEach(menu => {
      if (!menu.open) return;
      menu.open = false;
      menu.querySelector("summary").focus();
    });
  });
  if (fullscreen && document.fullscreenEnabled) {
    fullscreen.hidden = false;
    fullscreen.addEventListener("click", () => {
      fullscreen.closest("details").open = false;
      const change = document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
      change.catch(() => { fullscreen.hidden = true; });
    });
    document.addEventListener("fullscreenchange", () => {
      fullscreen.textContent = document.fullscreenElement ? "خروج از تمام صفحه" : "تمام صفحه";
    });
  }
})();
