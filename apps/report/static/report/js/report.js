/* Module 7 (Reports): theme, language, filters. Self-contained. */
(function () {
  'use strict';

  var TA = {
    "SALES":"விற்பனை","CATALOGUE":"பட்டியல்","INSIGHTS":"நுண்ணறிவு",
    "Dashboard":"டாஷ்போர்டு","New Bill":"புதிய பில்","Bills & Invoices":"பில்கள் & விலைப்பட்டியல்",
    "Payments & Dues":"கட்டணங்கள் & நிலுவை","Returns & Refunds":"திருப்புதல் & பணத்திருப்பம்",
    "Products":"பொருட்கள்","Stock & Purchase":"இருப்பு & கொள்முதல்","Customers":"வாடிக்கையாளர்கள்",
    "Suppliers":"சப்ளையர்கள்","Reports":"அறிக்கைகள்","Notifications":"அறிவிப்புகள்","Settings":"அமைப்புகள்",
    "Dark mode":"இருண்ட பயன்முறை","Light mode":"ஒளி பயன்முறை",
    "Module 7 · Reports, Dashboard & Analytics":"தொகுதி 7 · அறிக்கைகள், டாஷ்போர்டு & பகுப்பாய்வு",
    "Pick a report, apply filters and export it":"ஒரு அறிக்கையைத் தேர்ந்தெடுத்து, வடிகட்டி, ஏற்றுமதி செய்யுங்கள்",
    "Stock & Low-Stock Report":"இருப்பு & குறைந்த இருப்பு அறிக்கை","Purchase Report":"கொள்முதல் அறிக்கை",
    "Current stock, reorder levels and stock value":"தற்போதைய இருப்பு, மறுஆர்டர் அளவு மற்றும் இருப்பு மதிப்பு",
    "Purchases by supplier and date range with GST totals":"சப்ளையர் மற்றும் தேதி வாரியாக கொள்முதல், ஜிஎஸ்டி மொத்தத்துடன்",
    "Coming soon":"விரைவில்","Needs":"தேவை","Date range":"தேதி வரம்பு","Filters":"வடிகட்டிகள்","Reset":"மீட்டமை",
    "Export PDF / Excel / CSV":"PDF / Excel / CSV ஏற்றுமதி","PDF (print view)":"PDF (அச்சு பார்வை)",
    "Excel (.xlsx)":"Excel (.xlsx)","CSV":"CSV","Search…":"தேடுக…",
    "All Categories":"அனைத்து வகைகள்","All Stock":"அனைத்து இருப்பு","In Stock":"இருப்பு உள்ளது",
    "Low Stock":"குறைந்த இருப்பு","Out of Stock":"இருப்பு இல்லை",
    "No data for the selected filters.":"தேர்ந்தெடுத்த வடிப்பான்களுக்கு தரவு இல்லை.",
    "Showing":"காட்டுவது","to":"முதல்","of":"மொத்தம்",
    "Total Products":"மொத்த பொருட்கள்","Units in Stock":"இருப்பில் உள்ள அலகுகள்","Stock Value":"இருப்பு மதிப்பு",
    "Purchases":"கொள்முதல்கள்","Subtotal":"துணை மொத்தம்","GST":"ஜிஎஸ்டி","Total":"மொத்தம்",
    "Product":"பொருள்","SKU":"SKU","Category":"வகை","Stock":"இருப்பு","Reorder level":"மறுஆர்டர் அளவு",
    "Status":"நிலை","Stock value":"இருப்பு மதிப்பு","Purchase No.":"கொள்முதல் எண்","Date":"தேதி",
    "Supplier":"சப்ளையர்","Invoice":"விலைப்பட்டியல்","Items":"பொருட்கள்"
  };

  var root = document.documentElement;
  function $(s, c) { return (c || document).querySelector(s); }
  function $$(s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); }
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* storage blocked */ } }
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }

  function setThemeLabel() {
    var btn = $('#rpThemeBtn');
    if (!btn) return;
    var key = root.dataset.theme === 'dark' ? 'Light mode' : 'Dark mode';
    btn.textContent = root.lang === 'ta' ? (TA[key] || key) : key;
  }

  function applyLang(lang) {
    $$('[data-i18n]').forEach(function (el) {
      if (!el.dataset.en) el.dataset.en = el.textContent.trim();
      el.textContent = lang === 'ta' ? (TA[el.dataset.en] || el.dataset.en) : el.dataset.en;
    });
    $$('[data-i18n-ph]').forEach(function (el) {
      if (!el.dataset.enPh) el.dataset.enPh = el.placeholder;
      el.placeholder = lang === 'ta' ? (TA[el.dataset.enPh] || el.dataset.enPh) : el.dataset.enPh;
    });
    root.lang = lang;
    store('ps-lang', lang);   // same keys as the other modules, so the choice carries across pages
    setThemeLabel();
  }

  var themeBtn = $('#rpThemeBtn');
  if (themeBtn) themeBtn.addEventListener('click', function () {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    store('ps-theme', root.dataset.theme);
    setThemeLabel();
  });

  var langBtn = $('#rpLangBtn');
  if (langBtn) langBtn.addEventListener('click', function () {
    applyLang(root.lang === 'ta' ? 'en' : 'ta');
  });

  var fBtn = $('#rpFilterBtn'), fPanel = $('#rpFilterPanel');
  if (fBtn && fPanel) fBtn.addEventListener('click', function () { fPanel.hidden = !fPanel.hidden; });

  // filters apply instantly; search runs while typing
  $$('.rp-bar select, .rp-bar input[type=date]').forEach(function (el) {
    el.addEventListener('change', function () { el.form.submit(); });
  });
  var search = $('.rp-search input');
  if (search && search.form) {
    var timer;
    search.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () { search.form.submit(); }, 450);
    });
    if (search.value) {
      search.focus();
      search.setSelectionRange(search.value.length, search.value.length);
    }
  }

  // close the export menu when clicking elsewhere
  document.addEventListener('click', function (e) {
    $$('details.rp-export[open]').forEach(function (d) {
      if (!d.contains(e.target)) d.removeAttribute('open');
    });
  });

  applyLang(read('ps-lang') || 'en');
})();