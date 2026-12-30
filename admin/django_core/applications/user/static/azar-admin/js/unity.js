(() => {
  const panel = document.querySelector('#az-content');
  if (!panel) return;

  // Keep the first rows reachable on phones. A submitted filter stays visible.
  const narrow = matchMedia('(max-width:720px)');
  const query = new URLSearchParams(location.search);
  for (const form of panel.querySelectorAll('.members form.az-filters')) {
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'az-filters-toggle';
    toggle.setAttribute('aria-controls', form.id);
    let expanded = Array.from(form.elements).some(field => query.get(field.name)) ||
      Boolean(form.querySelector('.errorlist,[role=alert]'));
    function update() {
      const visible = expanded || !narrow.matches;
      form.hidden = !visible;
      toggle.hidden = !narrow.matches;
      toggle.textContent = visible ? 'بستن فیلترها' : 'جستجو و فیلتر';
      toggle.setAttribute('aria-expanded', String(visible));
    }
    toggle.onclick = () => { expanded = !expanded; update(); };
    narrow.addEventListener('change', update);
    form.before(toggle);
    update();
  }

  window.azConfirm = message => {
    const dialog = panel.querySelector('#confirm-action');
    if (!dialog || dialog.open) return Promise.resolve(false);
    dialog.querySelector('p').textContent = message;
    dialog.returnValue = '';
    return new Promise(resolve => {
      dialog.addEventListener('close', () => resolve(dialog.returnValue === 'yes'), {once:true});
      dialog.showModal();
    });
  };

  for (const notice of panel.querySelectorAll('.az-notice')) {
    const close = () => notice.remove();
    notice.querySelector('button').addEventListener('click', close);
    if (!notice.matches('.success,.info')) continue;
    let timer;
    function resume() {
      clearTimeout(timer);
      if (!notice.matches(':hover,:focus-within')) timer = setTimeout(close, 2800);
    }
    for (const type of ['pointerenter','focusin']) notice.addEventListener(type, () => clearTimeout(timer));
    for (const type of ['pointerleave','focusout']) notice.addEventListener(type, resume);
    resume();
  }

  panel.addEventListener('invalid', event => {
    const field = event.target;
    field.setAttribute('aria-invalid','true');
    const section = field.closest('details');
    if (section) section.open = true;
  }, true);
  panel.addEventListener('input', ({target}) => {
    if (target.validity?.valid) target.removeAttribute('aria-invalid');
  });
  for (const errors of panel.querySelectorAll('ul.errorlist')) {
    const field = errors.id.endsWith('_error') && document.getElementById(errors.id.slice(0,-6));
    if (field) field.setAttribute('aria-invalid','true');
    const section = errors.closest('details');
    if (section) section.open = true;
  }

  // Keep wide tables keyboard-scrollable without adding tab stops to tables that fit.
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(entries => {
      for (const {target} of entries) {
        const container = target.closest('.box');
        if (!container || container.matches('form,dialog,details')) continue;
        if (container.scrollWidth > container.clientWidth + 1 && container.clientWidth) {
          if (!container.hasAttribute('tabindex')) {
            container.tabIndex = 0;
            container.dataset.scrollTable = '';
            const hint = document.createElement('small');
            hint.className = 'az-scroll-hint';
            hint.textContent = '↔ برای دیدن ستون‌های بیشتر، جدول را به طرفین بکشید.';
            container.before(hint);
          }
        } else if (container.hasAttribute('data-scroll-table')) {
          container.removeAttribute('tabindex');
          delete container.dataset.scrollTable;
          if (container.previousElementSibling?.classList.contains('az-scroll-hint'))
            container.previousElementSibling.remove();
        }
      }
    });
    panel.querySelectorAll('.members .box table').forEach(table => {
      observer.observe(table);
      observer.observe(table.closest('.box'));
    });
  }
  for (const active of panel.querySelectorAll('.tabs a.on')) {
    active.setAttribute('aria-current','page');
  }
  for (const dialog of panel.querySelectorAll('dialog:not([aria-labelledby],[aria-label])')) {
    const heading = dialog.querySelector('h2,h3');
    if (heading) dialog.setAttribute('aria-label',heading.textContent.trim());
  }
})();
