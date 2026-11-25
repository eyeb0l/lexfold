'use strict';
for (const panel of document.querySelectorAll('[data-filter]')) {
  const list = document.getElementById(panel.dataset.filter);
  const entries = [...list.querySelectorAll('[data-item]')];
  const query = panel.querySelector('input');
  const selects = [...panel.querySelectorAll('select')];
  const status = panel.querySelector('[role=status]');
  function update() {
    const words = (query?.value || '').trim().toLowerCase().split(/\s+/).filter(Boolean);
    let count = 0;
    for (const entry of entries) {
      const label = (entry.dataset.search || entry.textContent).toLowerCase();
      const visible = words.every(word => label.includes(word)) && selects.every(select =>
        !select.value || (entry.dataset[select.name] || '').split('|').includes(select.value));
      entry.hidden = !visible;
      if (visible) count++;
    }
    status.textContent = count === 0 ? 'No matches. Change or clear the filters.' : count + ' of ' + entries.length + ' shown';
  }
  panel.addEventListener('input',update);
  panel.addEventListener('change',update);
  panel.addEventListener('reset',() => requestAnimationFrame(update));
  update();
}
