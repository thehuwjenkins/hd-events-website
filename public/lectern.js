// Digital lectern configurator: running total and a ready-written spec for WhatsApp or email.
(() => {
  const form = document.querySelector('.lx-config');
  if (!form) return;
  const data = JSON.parse(document.getElementById('lxData').textContent);
  const fmt = n => '£' + n.toLocaleString('en-GB');
  const update = () => {
    const picked = [...form.querySelectorAll('input:checked')];
    let total = data.base, poa = [];
    picked.forEach(i => { if (i.dataset.price) total += Number(i.dataset.price); else poa.push(i.dataset.name); });
    document.getElementById('lxTotal').textContent = fmt(total);
    const mini = document.getElementById('lxMiniTotal');
    if (mini) {
      mini.textContent = fmt(total);
      document.getElementById('lxMiniCount').textContent = picked.length ? 'Your build · ' + picked.length + ' upgrade' + (picked.length > 1 ? 's' : '') : 'Standard build';
    }
    document.getElementById('lxNote').textContent = 'ex VAT' + (poa.length ? ' + ' + poa.length + ' item' + (poa.length > 1 ? 's' : '') + ' priced on request' : '');
    const lines = ['Hi HD Events, I would like a quote for a digital lectern.', '', 'Build: ' + data.name + ' (from ' + fmt(data.base) + ')'];
    if (picked.length) { lines.push('Upgrades:'); picked.forEach(i => lines.push('- ' + i.dataset.name)); }
    lines.push('', 'Estimated from ' + fmt(total) + ' ex VAT', '', 'Buy or hire:', 'Venue / location:', 'Date needed:');
    const spec = document.getElementById('lxSpec');
    if (spec) spec.value = [data.name + ' — ' + fmt(data.base), ...picked.map(i => i.dataset.name + ' — ' + (i.dataset.price ? fmt(Number(i.dataset.price)) : 'price on request')), 'Estimated purchase price from ' + fmt(total) + ' ex VAT, excluding delivery'].join('\n');
    const text = lines.join('\n');
    document.getElementById('lxWhatsApp').href = 'https://wa.me/447487650010?text=' + encodeURIComponent(text);
    document.getElementById('lxEmail').href = 'mailto:hello@hd-events.co.uk?subject=' + encodeURIComponent('Digital lectern quote') + '&body=' + encodeURIComponent(text);
  };
  form.addEventListener('change', event => {
    const choice = event.target;
    if (choice.matches('input[data-monitor]:checked')) {
      form.querySelectorAll('input[data-monitor]').forEach(input => {
        if (input !== choice) input.checked = false;
      });
    }
    update();
  });
  const dialog = document.getElementById('enquiry');
  const summary = document.getElementById('lxBuildSummary');
  // Show the build in the enquiry form. contact.js sends it with the enquiry.
  window.attachLecternBuild = () => {
    summary.hidden = false;
    dialog.querySelector('select[name="type"]').value = 'Digital lectern';
  };
  document.getElementById('lxEnquire')?.addEventListener('click', () => { window.attachLecternBuild(); dialog.showModal(); });
  dialog?.addEventListener('close', () => { if (summary) summary.hidden = true; });
  // On phones the total sits below a long list, so a small bar keeps it in view while choosing.
  const bar = document.getElementById('lxMini'), send = document.getElementById('lxSend');
  if (bar && 'IntersectionObserver' in window) {
    let inForm = false, atTotal = false;
    const show = () => { bar.hidden = !(inForm && !atTotal); };
    new IntersectionObserver(([en]) => { inForm = en.isIntersecting; show(); }).observe(form);
    new IntersectionObserver(([en]) => { atTotal = en.isIntersecting; show(); }).observe(send);
  }
  update();
})();
