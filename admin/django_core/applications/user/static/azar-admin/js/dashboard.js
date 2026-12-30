(() => {
  const board = document.getElementById("club-board");
  const format = new Intl.NumberFormat("fa-IR", {maximumFractionDigits: 2});
  const walker = document.createTreeWalker(board, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (node.parentElement.closest(".rank span,.db-matches,.gbar span,.sline span:first-child")) continue;
    node.nodeValue = node.nodeValue.replace(/\d+(?:\.\d+)?/g, n => format.format(Number(n)));
  }

  board.querySelectorAll("select").forEach(select => {
    select.addEventListener("change", () => {
      const url = new URL(location.href);
      url.searchParams.set(select.name, select.value);
      url.hash = select.closest("section, #traffic").id;
      location.assign(url);
    });
  });

  const marks = board.querySelectorAll(".wplot button");
  marks.forEach(mark => {
    const show = () => {
      marks.forEach(other => other.setAttribute("aria-pressed", String(other === mark)));
      const total = document.createElement("b");
      total.textContent = format.format(Number(mark.dataset.count)) + " نفر";
      const day = mark.dataset.day.replace(/\d+/g, n => format.format(Number(n)));
      board.querySelector("#read19").replaceChildren(day + " · ", total);
    };
    ["mouseenter", "focus", "click"].forEach(event => mark.addEventListener(event, show));
  });

  const dialog = board.querySelector("dialog");
  board.querySelectorAll("[data-detail]").forEach(card => {
    card.tabIndex = 0;
    card.setAttribute("role", "button");
    card.setAttribute("aria-haspopup", "dialog");
    card.addEventListener("click", () => {
      if (card.dataset.detail === "invoices") {
        board.querySelector("#invoice-report").showModal();
        return;
      }
      const content = board.querySelector("#detail-" + card.dataset.detail);
      dialog.querySelector(".detail-body").replaceChildren(content.content.cloneNode(true));
      dialog.showModal();
    });
    card.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        card.click();
      }
    });
  });
  const button = document.getElementById("db-export");
  const exportLabel = button.textContent;
  function loadExcel() {
    if (window.XLSX) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const library = document.createElement("script");
      library.src = button.dataset.excelSrc;
      library.onload = () => window.XLSX ? resolve() : reject();
      library.onerror = () => { library.remove(); reject(); };
      document.head.append(library);
    });
  }
  button.addEventListener("click", async () => {
    if (button.disabled) return;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    button.textContent = "آماده‌سازی اکسل…";
    try {
      await loadExcel();
      button.textContent = exportLabel;
      exportRows();
    } catch {
      button.textContent = "دریافت ناموفق، تلاش مجدد";
    } finally {
      button.disabled = false;
      button.removeAttribute("aria-busy");
    }
  });
  function exportRows() {
    const rows = [["بخش", "شاخص", "مقدار", "جزئیات", "گروه", "امتیاز"]];
    const number = el => Number(el.innerText.replace(/٬/g, "").replace("٫", ".")
      .replace(/[۰-۹]/g, digit => "۰۱۲۳۴۵۶۷۸۹".indexOf(digit)));
    const label = el => Array.from(el.childNodes).filter(node => node.nodeType === Node.TEXT_NODE)
      .map(node => node.textContent.trim()).join(" ").trim();
    marks.forEach(mark => rows.push(["بازدیدکنندگان روزانه (برآوردی)", mark.dataset.day, Number(mark.dataset.count)]));
    board.querySelectorAll(".wrank,.pf21").forEach(row => {
      rows.push([row.matches(".wrank") ? "پربازدیدترین صفحات" : "قیف ثبت پروژه (برآوردی)",
        row.querySelector("span").innerText, number(row.querySelector("b")), row.querySelector("small")?.innerText]);
    });
    board.querySelectorAll(".r26:not(.h26,.links26) > div").forEach(cell => {
      rows.push([cell.previousElementSibling ? "فاکتور" : "پروژه", cell.querySelector("span").innerText,
        cell.querySelector("b,button").innerText, cell.querySelector("small")?.innerText]);
    });
    rows.push(["صف بررسی", "میانگین زمان تأیید مدارک شغلی", board.querySelector(".dispatch22 strong").innerText]);
    board.querySelectorAll("section").forEach(section => {
      const title = section.querySelector("h2").innerText;
      const add = (...values) => rows.push([title, ...values]);
      section.querySelectorAll("article").forEach(card => {
        const heading = card.querySelector("h3")?.innerText || "";
        const strong = card.querySelector(":scope > strong");
        if (strong) {
          const name = heading || card.querySelector(".mt,a,b")?.innerText || label(card);
          add(name, card.matches(".ship25") ? strong.innerText : number(strong), card.querySelector(":scope > small")?.innerText || label(card));
        }
        card.querySelectorAll(".shares small,.legend div,.durations div,.invsum span,.work div,.combined div").forEach(el => {
          const value = el.querySelector("b");
          if (value) add(label(el), value.innerText, el.querySelector("small")?.innerText || "");
        });
        card.querySelectorAll(".gbar,.sline:not(.cap)").forEach(el => {
          add(el.querySelector("span").innerText, number(el.children[2]), el.children[3]?.innerText || "");
        });
        card.querySelectorAll(".rank").forEach(el => {
          if (el.querySelector("b")) add(heading, ...Array.from(el.children, child => child.innerText));
        });
        const total = card.querySelector(".sum");
        if (total) add(total.firstElementChild.innerText, number(total.lastElementChild));
      });
    });
    const book = XLSX.utils.book_new();
    const sheet = XLSX.utils.aoa_to_sheet(rows);
    sheet["!cols"] = [23,32,55,26,20,20].map(wch => ({wch}));
    XLSX.utils.book_append_sheet(book, sheet, "داشبورد");
    XLSX.writeFile(book, "Azar-dashboard.xlsx");
  }
})();
