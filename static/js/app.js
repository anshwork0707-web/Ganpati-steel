const one = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];

const menuButton = one('#menu');
const mainNav = one('#main-nav');

function closeMenu() {
  if (!mainNav || !menuButton) return;
  mainNav.classList.remove('open');
  menuButton.setAttribute('aria-expanded', 'false');
}

if (menuButton && mainNav) {
  menuButton.onclick = () => {
    const isOpen = mainNav.classList.toggle('open');
    menuButton.setAttribute('aria-expanded', String(isOpen));
  };
  document.addEventListener('pointerdown', event => {
    if (!event.target.closest('header')) closeMenu();
  });
  document.addEventListener('focusin', event => {
    if (!event.target.closest('header')) closeMenu();
  });
  matchMedia('(min-width: 881px)').addEventListener('change', closeMenu);
  mainNav.addEventListener('click', closeMenu);
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && mainNav.classList.contains('open')) {
      closeMenu();
      menuButton.focus();
    }
  });
}

function selectType(type) {
  all('[data-panel]').forEach(panel => { panel.hidden = panel.dataset.panel !== type; });
  all('[data-tab]').forEach(tab => tab.setAttribute('aria-pressed', String(tab.dataset.tab === type)));
  const typeSelect = one('#type-select');
  if (typeSelect) typeSelect.value = type;
  const panel = all('[data-panel]').find(el => el.dataset.panel === type);
  if (panel && !reducedMotion.matches) panel.animate([{opacity:.65},{opacity:1}], {duration:190,easing:'ease-out'});
}
all('[data-tab]').forEach(tab => { tab.onclick = () => selectType(tab.dataset.tab); });
if (one('#type-select')) {
  one('#type-select').onchange = event => selectType(event.target.value);
}

let visibleLimit = 12;
function filterProducts(event) {
  if (event || this?.id === "clear") visibleLimit = 12;
  const searchEl = one('#search');
  if (!searchEl) return;
  const query = searchEl.value.trim().toLowerCase();
  const filters = all('[data-filter]').filter(input => input.value);
  const params = new URLSearchParams(location.search);
  for (const input of all('[data-filter]')) {
    if (input.value) params.set(input.dataset.filter, input.value);
    else params.delete(input.dataset.filter);
  }
  if (query) params.set('q', searchEl.value.trim());
  else params.delete('q');
  const queryString = params.toString();
  history.replaceState(null, '', location.pathname + (queryString ? '?' + queryString : '') + location.hash);
  const items = all('[data-item]');
  items.forEach(item => {
    const matchesSearch = query.split(/\s+/).every(word => item.dataset.search.includes(word));
    const matchesFilters = filters.every(input => input.dataset.filter === 'grade'
      ? JSON.parse(item.dataset.grade).includes(input.value)
      : item.dataset[input.dataset.filter] === input.value);
    item.hidden = !(matchesSearch && matchesFilters);
  });
  const matched = items.filter(item => !item.hidden);
  const count = matched.length;
  matched.slice(visibleLimit).forEach(item => { item.hidden = true; });
  const more = one('#more-products');
  more.hidden = count <= visibleLimit;
  more.textContent = 'Show ' + Math.min(12,count-visibleLimit) + ' more products';
  more.onclick = () => {
    const next = matched[visibleLimit];
    visibleLimit += 12;
    filterProducts();
    next?.querySelector('a')?.focus();
  };
  if (one('#empty')) one('#empty').hidden = count > 0;
  if (one('#count')) one('#count').textContent = count + (count === 1 ? ' product' : ' products');
  if (one('#clear')) one('#clear').hidden = !query && !filters.length;
}

if (one('#search')) {
  one('#search').oninput = filterProducts;
  const params = new URLSearchParams(location.search);
  one('#search').value = params.get('q') || '';
  for (const input of all('[data-filter]')) {
    const selected = params.get(input.dataset.filter);
    if ([...input.options].some(option => option.value === selected)) input.value = selected;
  }
  filterProducts();
}
all('[data-filter]').forEach(input => { input.onchange = filterProducts; });
if (one('#clear')) {
  one('#clear').onclick = () => {
    visibleLimit = 12;
    one('#search').value = '';
    all('[data-filter]').forEach(input => { input.value = ''; });
    filterProducts();
    one('#search').focus();
  };
}

const sales = { whatsapp: '919999569865' };
const form = one('#quote-form');

const film = one('#foundry-film');
if (film) {
  const preference = matchMedia('(prefers-reduced-motion: reduce)');
  const motionAllowed = () => !preference.matches && !navigator.connection?.saveData;
  let inView = true;
  function playback() {
    if (!motionAllowed() || !inView || document.hidden) {
      film.pause();
      return;
    }
    if (!film.hasAttribute('src')) film.src = matchMedia('(max-width: 700px)').matches ? film.dataset.mobile : film.dataset.src;
    film.play().catch(() => {});
  }
  preference.addEventListener('change', () => {
    if (!motionAllowed() && film.hasAttribute('src')) {
      film.removeAttribute('src');
      film.load();
    }
    playback();
  });
  document.addEventListener('visibilitychange', playback);
  new IntersectionObserver(([entry]) => { inView = entry.isIntersecting; playback(); }).observe(film);
  playback();
}

const currentPath = location.pathname;
for (const link of all('header nav a')) {
  const matches = link.pathname === currentPath && !link.hash ||
    (link.pathname === '/catalogue' && /^\/(product|category)\//.test(currentPath));
  if (matches) link.setAttribute('aria-current', 'page');
}

const sectionNav = one('.section-links');
const sectionLinks = all('.section-links a');
const siteHeader = one('#site-header');
if (sectionNav && siteHeader) {
  const sections = sectionLinks.map(link => document.getElementById(link.hash.slice(1)));
  const marker = one('.section-marker');
  let queued = false;
  let inset = 0;

  function markSection() {
    queued = false;
    let active = -1;
    sections.forEach((section, index) => {
      if (section && section.getBoundingClientRect().top <= inset + 32) active = index;
    });
    sectionLinks.forEach((link,index) => {
      if (index === active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    const current = sectionLinks[active];
    marker.style.width = current ? current.offsetWidth + 'px' : '0px';
    marker.style.transform = 'translateX(' + (current?.offsetLeft || 0) + 'px)';
  }

  function measureNavigation() {
    const headerHeight = siteHeader.offsetHeight;
    const barHeight = getComputedStyle(sectionNav).position === 'sticky' ? sectionNav.offsetHeight : 0;
    inset = headerHeight + barHeight + 12;
    document.documentElement.style.setProperty('--header-height', headerHeight + 'px');
    document.documentElement.style.setProperty('--home-anchor-offset', inset + 'px');
    markSection();
  }

  window.addEventListener('scroll', () => {
    if (!queued) requestAnimationFrame(markSection);
    queued = true;
  }, {passive:true});
  const sizes = new ResizeObserver(measureNavigation);
  sizes.observe(siteHeader);
  sizes.observe(sectionNav);
  window.addEventListener('resize', measureNavigation);
  measureNavigation();
}

all('a[href="#top"]').forEach(link => link.addEventListener('click', event => {
  if (!siteHeader) return;
  event.preventDefault();
  history.replaceState(null, '', location.pathname + location.search + '#top');
  siteHeader.focus({preventScroll:true});
  window.scrollTo({top:0});
}));

const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const entranceFrames = [{ opacity: 0.65, transform: 'translateY(14px)' }, { opacity: 1, transform: 'translateY(0)' }];
function enter(element, delay = 0) {
  if (!reducedMotion.matches && element.animate) {
    element.animate(entranceFrames, { duration: 400, delay, easing: 'cubic-bezier(.2,.7,.25,1)' });
  }
}
function revealHeading(heading) {
  if (reducedMotion.matches || !heading.animate) return;
  const label = heading.textContent.trim();
  const walker = document.createTreeWalker(heading, NodeFilter.SHOW_TEXT);
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  let index = 0;
  heading.setAttribute('aria-label', label);
  for (const node of nodes) {
    const words = document.createDocumentFragment();
    for (const part of node.textContent.split(/(\s+)/)) {
      if (!part.trim()) {
        words.append(part);
        continue;
      }
      const word = document.createElement('span');
      word.className = 'reveal-word';
      word.setAttribute('aria-hidden', 'true');
      word.textContent = part;
      words.append(word);
      word.animate([{opacity:0, transform:'translateY(.38em)'},{opacity:1, transform:'translateY(0)'}],
        {duration:420, delay:Math.min(index++ * 42, 250), easing:'cubic-bezier(.2,.7,.25,1)', fill:'backwards'});
    }
    node.replaceWith(words);
  }
}

const heroParts = all('.cinema-copy > *');
heroParts.forEach((part,index) => {
  if (part.matches('h1')) revealHeading(part);
  else enter(part, index * 55);
});
if ('IntersectionObserver' in window && sectionNav) {
  const reveal = new IntersectionObserver(entries => {
    let stagger = 0;
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      if (entry.target.matches('h2')) revealHeading(entry.target);
      else enter(entry.target, Math.min(stagger++ * 42, 126));
      reveal.unobserve(entry.target);
    }
  }, {threshold:0.08});
  all('.section-head h2,#about h2,.types a,.featured .product,.industry-card,.company-contact,.compact-footer .footer-base').forEach(el => reveal.observe(el));
}

// Direct WhatsApp product handoff.
all('[data-wa-message]').forEach(button => {
  button.onclick = () => {
    location.href = 'https://wa.me/' + sales.whatsapp + '?text=' + encodeURIComponent(button.dataset.waMessage);
  };
});
if (form) {
  const params = new URLSearchParams(location.search);
  form.elements.Product.value = params.get('product') || '';
  if (params.get('quantity')) form.elements.Quantity.value = params.get('quantity');
  if (params.get('unit') === 'kg') form.elements.Unit.value = 'kg';
  if (params.get('dimensions')) form.elements['Grade or dimensions'].value = params.get('dimensions');
  function message() {
    return 'Hello Ganpati Steel,\nI would like to request a quotation.\n\n' +
      Array.from(new FormData(form)).filter(([,v]) => String(v).trim()).map(([k,v]) => k + ': ' + v).join('\n');
  }
  form.onsubmit = event => {
    event.preventDefault();
    if (form.reportValidity()) location.href = 'https://wa.me/' + sales.whatsapp + '?text=' + encodeURIComponent(message());
  };
}
const weightForm = one('#weight-form');
if (weightForm) {
  const length = ['length', 'Length (mm)'];
  const width = ['width', 'Width (mm)'];
  const thickness = ['thickness', 'Thickness (mm)'];
  const shapes = {
    flat: { fields: [length, width, thickness], volume: (l,w,t) => l*w*t },
    coil: { fields: [['length','Unrolled length (mm)'],width,thickness], volume: (l,w,t) => l*w*t },
    angle: { fields: [length,['legA','Leg A (mm)'],['legB','Leg B (mm)'],thickness],
      volume: (l,a,b,t) => t < Math.min(a,b) ? l*t*(a+b-t) : 0 },
    pipe: { fields: [length,['diameter','Outside diameter (mm)'],['wall','Wall thickness (mm)']],
      volume: (l,d,t) => 2*t < d ? l*Math.PI*t*(d-t) : 0 },
    section: { fields: [length,['rate','Supplier weight (kg/m)']] }
  };
  const select = weightForm.elements.Product;
  const requested = new URLSearchParams(location.search).get('product');
  const selected = [...select.options].find(option => option.value === requested);
  if (selected) select.value = selected.value;
  const output = one('#weight-result');
  const use = one('#use-weight');
  function resetWeight() { output.textContent = ''; use.hidden = true; }
  function updateFields() {
    const shape = shapes[select.selectedOptions[0].dataset.shape];
    one('#weight-hint').textContent = shape.volume
      ? 'Estimate from dimensions and density. Confirm the actual weight with your supplier.'
      : 'Enter the weight per metre for your exact section or profile from the supplier’s data sheet.';
    one('#weight-dimensions').innerHTML = shape.fields.map(([key,label]) =>
      '<label>' + label + '<input name="' + key + '" type="number" min="0.000001" step="any" required></label>'
    ).join('') + (shape.volume ? '<label>Density (kg/m³)<input name="density" type="number" min="1" step="any" value="' +
      (/stainless|ss304/i.test(select.value) ? '8000' : '7850') + '" required></label>' : '');
    resetWeight();
  }
  weightForm.addEventListener('input', resetWeight);
  select.addEventListener('change', updateFields);
  updateFields();
  weightForm.onsubmit = event => {
    event.preventDefault();
    const shape = shapes[select.selectedOptions[0].dataset.shape];
    const values = new FormData(weightForm);
    const dimensions = shape.fields.map(([key]) => Number(values.get(key)));
    const pieces = Number(values.get('pieces'));
    const each = shape.volume
      ? shape.volume(...dimensions) * Number(values.get('density')) / 1e9
      : dimensions[0] / 1000 * dimensions[1];
    const total = each * pieces;
    if (!Number.isFinite(total) || total <= 0 || !Number.isInteger(pieces)) {
      output.textContent = 'Check the dimensions. Wall thickness must be less than half the outside diameter and angle thickness must be smaller than either leg.';
      return;
    }
    const format = n => n.toLocaleString(undefined, { maximumSignificantDigits: 6 });
    output.textContent = format(each) + ' kg per piece · ' + format(total) + ' kg total · ' + format(total / 1000) + ' tonnes';
    const description = shape.fields.map(([,label],i) => label + ': ' + dimensions[i]).join(', ');
    const params = new URLSearchParams({ product: select.value, quantity: String(Number(total.toPrecision(10))),
      unit: 'kg', dimensions: description + (shape.volume ? ', Density (kg/m³): ' + values.get('density') : '') + ', Pieces: ' + pieces });
    use.href = '/quote?' + params.toString();
    use.hidden = false;
  };
}
if (form && weightForm) {
  one('#use-weight').addEventListener('click', event => {
    event.preventDefault();
    const values = new URL(event.currentTarget.href).searchParams;
    form.elements.Product.value = values.get('product');
    form.elements.Quantity.value = values.get('quantity');
    form.elements.Unit.value = 'kg';
    form.elements['Grade or dimensions'].value = values.get('dimensions');
    form.dispatchEvent(new Event('input'));
    form.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',block:'center'});
    form.elements.Quantity.focus({preventScroll:true});
  });
}

if (form) {
  const contact = form.elements['Phone or email'];
  contact.autocomplete = 'email';
  form.elements.Name.autocomplete = 'name';
  form.elements.Company.autocomplete = 'organization';
  const validate = () => {
    const value = contact.value.trim();
    const valid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value) || (/^[+()0-9 .-]+$/.test(value) && /^\d{7,15}$/.test(value.replace(/\D/g,'')));
    contact.setCustomValidity(value && !valid ? 'Enter a phone number or email address.' : '');
    for (const field of form.querySelectorAll('input[type=text][required]')) {
      if (field !== contact) field.setCustomValidity(field.value.trim() ? '' : 'Please complete this field.');
    }
  };
  form.addEventListener('input', validate);
  const choices = document.createElement('datalist');
  choices.id = 'material-options';
  for (const option of weightForm.elements.Product.options) choices.append(new Option(option.value, option.value));
  form.append(choices);
  form.elements.Product.setAttribute('list', choices.id);
}
if (!sectionNav && !reducedMotion.matches && 'IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.isIntersecting) {
      enter(entry.target);
      observer.unobserve(entry.target);
    }
  });
  all('main h1, main h2, main .product, .cap-card').forEach(el => observer.observe(el));
}
