// 1) helpers FIRST
const root = document.documentElement;
const $ = (s, c = document) => c.querySelector(s);

// 2) restore saved theme immediately
root.dataset.theme = localStorage.getItem('ps-theme') || 'light';

// 3) Tamil dictionary
const TA = {
  "SALES":"விற்பனை","CATALOGUE":"பட்டியல்","INSIGHTS":"நுண்ணறிவு",
  "Dashboard":"டாஷ்போர்டு","New Bill":"புதிய பில்",
  "Bills & Invoices":"பில்கள் & விலைப்பட்டியல்",
  "Payments & Dues":"கட்டணங்கள் & நிலுவை",
  "Returns & Refunds":"திருப்புதல் & பணத்திருப்பம்",
  "Products":"பொருட்கள்","Stock & Purchase":"இருப்பு & கொள்முதல்",
  "Customers":"வாடிக்கையாளர்கள்","Suppliers":"சப்ளையர்கள்",
  "Reports":"அறிக்கைகள்","Notifications":"அறிவிப்புகள்","Settings":"அமைப்புகள்",
  "Module 3 · Product, Stock & Purchase":"தொகுதி 3 · பொருள், இருப்பு & கொள்முதல்",
  "Category List":"வகைப் பட்டியல்","Add / Edit Category":"வகையைச் சேர் / திருத்து",
  "Search":"தேடு","Filters":"வடிகட்டிகள்","+ New":"+ புதியது",
  "CATEGORY":"வகை","SUB-CATEGORY OF":"துணை வகை","PRODUCTS":"பொருட்கள்",
  "STATUS":"நிலை","Edit":"திருத்து","Save":"சேமி","Cancel":"ரத்து",
  "Active":"செயலில்","Inactive":"செயலில் இல்லை",
  "No categories yet.":"இன்னும் வகைகள் இல்லை.",
  "Dark mode":"இருண்ட பயன்முறை","Light mode":"ஒளி பயன்முறை",
  "Category name":"வகையின் பெயர்","Parent category":"தாய் வகை",
  "Product List":"பொருள் பட்டியல்","Add / Edit Product":"பொருளைச் சேர் / திருத்து",
  "Categories":"வகைகள்","PRODUCT":"பொருள்","SKU":"SKU","BARCODE":"பார்கோடு",
  "GST":"ஜிஎஸ்டி","PRICE":"விலை","STOCK":"இருப்பு","No products yet.":"இன்னும் பொருட்கள் இல்லை.",
  "Product name":"பொருளின் பெயர்","Barcode":"பார்கோடு","HSN code":"HSN குறியீடு",
  "GST rate":"ஜிஎஸ்டி விகிதம்","Unit":"அலகு","MRP":"MRP","Selling price":"விற்பனை விலை",
  "Purchase price":"கொள்முதல் விலை","Reorder level":"மறுஆர்டர் அளவு",
  "Category":"வகை","Status":"நிலை",

  "Bulk Import":"மொத்த இறக்குமதி","Barcode Labels":"பார்கோடு லேபிள்கள்",
  "All categories":"அனைத்து வகைகள்","Low stock only":"குறைந்த இருப்பு மட்டும்",
  "Product Details":"பொருள் விவரங்கள்",
  "Bulk Import (CSV / Excel)":"மொத்த இறக்குமதி (CSV / Excel)",
  "Barcode Label Print":"பார்கோடு லேபிள் அச்சு",
  "Basic details":"அடிப்படை விவரங்கள்","Pricing & tax":"விலை & வரி",
  "Stock summary":"இருப்பு சுருக்கம்","Price-change history":"விலை மாற்ற வரலாறு",
  "Upload file":"கோப்பை பதிவேற்று","Column mapping":"நெடுவரிசை பொருத்தம்",
  "Validation report":"சரிபார்ப்பு அறிக்கை","Import result":"இறக்குமதி முடிவு",
  "Select products":"பொருட்களைத் தேர்வு செய்","Label size":"லேபிள் அளவு",
  "Copies per product":"ஒவ்வொரு பொருளுக்கும் நகல்கள்","Include price":"விலையைச் சேர்",
  "Print":"அச்சிடு","Back":"பின்செல்","Import":"இறக்குமதி",
  "Download template":"மாதிரி கோப்பு","Current stock":"தற்போதைய இருப்பு",
  "Low stock":"குறைந்த இருப்பு","In stock":"இருப்பு உள்ளது",
  "DATE":"தேதி","OLD SELLING":"பழைய விற்பனை விலை","NEW SELLING":"புதிய விற்பனை விலை",
  "OLD PURCHASE":"பழைய கொள்முதல் விலை","NEW PURCHASE":"புதிய கொள்முதல் விலை",
  "No price changes yet.":"இன்னும் விலை மாற்றங்கள் இல்லை.",

  "Organize your categories in a structured way":"உங்கள் வகைகளை ஒழுங்காக நிர்வகிக்கவும்",
  "Search categories or products…":"வகைகள் அல்லது பொருட்களைத் தேடுக",
  "All Status":"அனைத்து நிலைகள்","All Levels":"அனைத்து நிலைகள்",
  "Main Category":"முதன்மை வகை","Sub-Category":"துணை வகை","Product":"பொருள்",
  "New Category":"புதிய வகை","Reset":"மீட்டமை","NAME":"பெயர்","TYPE":"வகைமை",
  "Total Categories":"மொத்த வகைகள்","Total Products":"மொத்த பொருட்கள்",

  "Organize your products with Main Category and Sub-category":"உங்கள் பொருட்களை முதன்மை மற்றும் துணை வகைகளுடன் ஒழுங்குபடுத்துங்கள்",
  "Category Types:":"வகை நிலைகள்:",
  "(No parent)":"(தாய் வகை இல்லை)",
  "(Under Main Category)":"(முதன்மை வகையின் கீழ்)",
  "(Under Sub-Category)":"(துணை வகையின் கீழ்)",

  "SUB-CATEGORY":"துணை வகை","All status":"அனைத்து நிலைகள்",
  "Delete":"நீக்கு","View":"பார்",

  "Category Management":"வகை மேலாண்மை",
  "Manage your product categories and sub-categories":"உங்கள் பொருள் வகைகள் மற்றும் துணை வகைகளை நிர்வகிக்கவும்",
  "Add New Category":"புதிய வகையைச் சேர்","Edit Category":"வகையைத் திருத்து",
  "Category Name":"வகையின் பெயர்","Parent Category":"தாய் வகை",
  "New":"புதியது","PARENT CATEGORY":"தாய் வகை","ACTIONS":"செயல்கள்",
  "Enter category name…":"வகையின் பெயரை உள்ளிடவும்","Search categories…":"வகைகளைத் தேடுக",

  "Expand all":"அனைத்தையும் விரி","Collapse all":"அனைத்தையும் சுருக்கு",
  "Main category":"முதன்மை வகை","Sub-category":"துணை வகை"
};

Object.assign(TA, {
  "View and manage your products":"உங்கள் பொருட்களைப் பார்த்து நிர்வகிக்கவும்",
  "Search products…":"பொருட்களைத் தேடுக","All Categories":"அனைத்து வகைகள்",
  "All Products":"அனைத்து பொருட்கள்","Add Product":"பொருளைச் சேர்",
  "PRODUCT NAME":"பொருளின் பெயர்","Showing":"காட்டுவது","to":"முதல்","of":"மொத்தம்",
  "products":"பொருட்கள்","Product Image":"பொருள் படம்","Product image":"பொருள் படம்",
  "Remove image":"படத்தை நீக்கு","All Status":"அனைத்து நிலைகள்"
});

// Product page: expandable category tree
function ptToggle(key, hide) {
  document.querySelectorAll(`.pt-node[data-nparent="${key}"]`).forEach(n => {
    if (hide) {
      n.classList.add('pt-hidden');
      ptToggle(n.dataset.nkey, true);
    } else {
      n.classList.remove('pt-hidden');
      const c = n.querySelector('.pt-chev');
      if (!c || !c.classList.contains('collapsed')) ptToggle(n.dataset.nkey, false);
    }
  });
}
document.querySelectorAll('.pt-chev').forEach(btn => {
  btn.addEventListener('click', () => {
    ptToggle(btn.dataset.node, btn.classList.toggle('collapsed'));
  });
});

// Product page: filters apply instantly
document.querySelectorAll('.pl-bar select, .pl-bar input[type=checkbox]').forEach(el => {
  el.addEventListener('change', () => el.form.submit());
});

// 4) language + theme

Object.assign(TA, {
  "Import your products in bulk":"உங்கள் பொருட்களை மொத்தமாக இறக்குமதி செய்யுங்கள்",
  "Download Template":"மாதிரி கோப்பு",
  "Upload File":"கோப்பைப் பதிவேற்று","Map Columns":"நெடுவரிசைகளைப் பொருத்து",
  "Validate & Import":"சரிபார் & இறக்குமதி",
  "Choose a CSV or Excel file to import":"இறக்குமதி செய்ய CSV அல்லது Excel கோப்பைத் தேர்வு செய்யவும்",
  "Drag & Drop your file here":"உங்கள் கோப்பை இங்கே இழுத்து விடவும்","or":"அல்லது",
  "Choose File":"கோப்பைத் தேர்வு செய்",
  "Supports: .csv, .xlsx | Max size: 5MB":"ஆதரவு: .csv, .xlsx | அதிகபட்ச அளவு: 5MB",
  "Map your file columns to system fields":"உங்கள் கோப்பின் நெடுவரிசைகளை கணினி புலங்களுடன் பொருத்தவும்",
  "File Column":"கோப்பு நெடுவரிசை","Map To":"பொருத்து",
  "Ignore this column":"இந்த நெடுவரிசையைத் தவிர்",
  "Fields marked with * are required":"* குறியிட்ட புலங்கள் கட்டாயம்",
  "Check data before importing":"இறக்குமதிக்கு முன் தரவைச் சரிபார்க்கவும்",
  "File is Valid!":"கோப்பு சரியாக உள்ளது!","records found":"பதிவுகள் உள்ளன",
  "Valid Records":"சரியான பதிவுகள்","Errors":"பிழைகள்","Import Data":"தரவை இறக்குமதி செய்",
  "Needs attention":"கவனம் தேவை","Upload a file to start.":"தொடங்க ஒரு கோப்பைப் பதிவேற்றவும்.",
  "Map all required fields to continue.":"தொடர அனைத்து கட்டாய புலங்களையும் பொருத்தவும்.",
  "Only valid rows will be imported.":"சரியான வரிசைகள் மட்டுமே இறக்குமதி செய்யப்படும்.",
  "Total Records":"மொத்த பதிவுகள்","Imported":"இறக்குமதி ஆனவை","Failed":"தோல்வி",
  "Completed":"முடிந்தது","Partially Completed":"பகுதியாக முடிந்தது","Pending":"நிலுவை",
  "Import Date":"இறக்குமதி தேதி",
  "records were skipped because of errors.":"பதிவுகள் பிழைகளால் தவிர்க்கப்பட்டன."
});

Object.assign(TA, {
  "Import your products in bulk quickly and easily":"உங்கள் பொருட்களை விரைவாகவும் எளிதாகவும் மொத்தமாக இறக்குமதி செய்யுங்கள்",
  "Column Mapping":"நெடுவரிசை பொருத்தம்","Validation Report":"சரிபார்ப்பு அறிக்கை","Import Result":"இறக்குமதி முடிவு",
  "Drag & Drop your CSV or Excel file to import or choose a file":"CSV அல்லது Excel கோப்பை இழுத்து விடவும் அல்லது கோப்பைத் தேர்வு செய்யவும்",
  "OR":"அல்லது","Invalid Records":"தவறான பதிவுகள்",
  "File is Ready for Import!":"கோப்பு இறக்குமதிக்குத் தயார்!",
  "All required columns are mapped":"அனைத்து கட்டாய நெடுவரிசைகளும் பொருத்தப்பட்டன",
  "No valid records to import":"இறக்குமதி செய்ய சரியான பதிவுகள் இல்லை",
  "Missing required:":"தேவையானவை இல்லை:"
});

Object.assign(TA, {
  "Overview":"கண்ணோட்டம்","Stock In":"இருப்பு சேர்","Stock Out":"இருப்பு குறை",
  "Stock Out / Adjustment":"இருப்பு குறை / சரிசெய்","Stock Ledger":"இருப்பு பேரேடு",
  "Low Stock Alerts":"குறைந்த இருப்பு எச்சரிக்கைகள்","Adjustment":"சரிசெய்தல்",
  "Stock Overview":"இருப்பு கண்ணோட்டம்",
  "Track current stock across all products":"அனைத்து பொருட்களின் தற்போதைய இருப்பைக் கண்காணிக்கவும்",
  "Add stock to a product":"பொருளுக்கு இருப்பைச் சேர்க்கவும்",
  "Remove or correct stock with a reason":"காரணத்துடன் இருப்பைக் குறைக்கவும் அல்லது சரிசெய்யவும்",
  "Every stock change is recorded here":"ஒவ்வொரு இருப்பு மாற்றமும் இங்கே பதிவாகும்",
  "Products at or below their reorder level":"மறுஆர்டர் அளவு அல்லது அதற்குக் கீழ் உள்ள பொருட்கள்",
  "Total Products":"மொத்த பொருட்கள்","Units in Stock":"இருப்பில் உள்ள அலகுகள்","Stock Value":"இருப்பு மதிப்பு",
  "Out of Stock":"இருப்பு இல்லை","In Stock":"இருப்பு உள்ளது","Low Stock":"குறைந்த இருப்பு",
  "All Stock":"அனைத்து இருப்பு","All Types":"அனைத்து வகைகள்","Recent Movements":"சமீபத்திய இயக்கங்கள்",
  "REORDER LEVEL":"மறுஆர்டர் அளவு","DATE":"தேதி","TYPE":"வகை","QUANTITY":"அளவு","BALANCE":"மீதி",
  "REASON":"காரணம்","REFERENCE":"குறிப்பு எண்","SHORTAGE":"பற்றாக்குறை",
  "Quantity":"அளவு","Reference":"குறிப்பு எண்","Note":"குறிப்பு","Action":"செயல்","Reason":"காரணம்",
  "For Adjustment, enter the actual counted stock.":"சரிசெய்தலுக்கு, எண்ணிய உண்மையான இருப்பை உள்ளிடவும்.",
  "No stock movements yet.":"இன்னும் இருப்பு இயக்கங்கள் இல்லை.",
  "entries":"பதிவுகள்","alerts":"எச்சரிக்கைகள்","Show all":"அனைத்தையும் காட்டு",
  "Showing movements for":"இவற்றுக்கான இயக்கங்கள்"
});

Object.assign(TA, {
  "Total Stock In":"மொத்த இருப்பு வரவு","Total Stock Out":"மொத்த இருப்பு வெளியேற்றம்",
  "Current Stock":"தற்போதைய இருப்பு","Stock Summary":"இருப்பு சுருக்கம்",
  "Recent Stock Activities":"சமீபத்திய இருப்பு நடவடிக்கைகள்","View All":"அனைத்தையும் பார்",
  "Date":"தேதி","Product Name":"பொருளின் பெயர்","Type":"வகை","Balance":"மீதி"
});

Object.assign(TA, {
  "Total Entries":"மொத்த பதிவுகள்","Net Change":"நிகர மாற்றம்","ACTION":"செயல்",
  "Search product or reference…":"பொருள் அல்லது குறிப்பு எண்ணைத் தேடுக"
});

Object.assign(TA, {
  "Purchases":"கொள்முதல்கள்","Purchase List":"கொள்முதல் பட்டியல்","Purchase Entry":"கொள்முதல் பதிவு",
  "Purchase Details":"கொள்முதல் விவரங்கள்","Purchase No.":"கொள்முதல் எண்","Supplier":"சப்ளையர்",
  "Amount":"தொகை","Posted":"பதிவானது","items":"பொருட்கள்","From":"இருந்து","To":"வரை",
  "Search by Purchase No., Supplier…":"கொள்முதல் எண், சப்ளையர் மூலம் தேடுக",
  "No Purchase Records Found":"கொள்முதல் பதிவுகள் இல்லை",
  "Start adding your first purchase entry":"உங்கள் முதல் கொள்முதல் பதிவைச் சேர்க்கத் தொடங்குங்கள்",
  "Add Purchase":"கொள்முதல் சேர்","Invoice number":"விலைப்பட்டியல் எண்","Items & quantity":"பொருட்கள் & அளவு",
  "Product":"பொருள்","Unit cost":"அலகு விலை","GST %":"ஜிஎஸ்டி %","Line total":"வரிசை மொத்தம்",
  "Add item":"பொருளைச் சேர்","Subtotal":"துணை மொத்தம்","Total":"மொத்தம்",
  "Supplier & invoice":"சப்ளையர் & விலைப்பட்டியல்","Items":"பொருட்கள்","Tax summary":"வரி சுருக்கம்",
  "Total items":"மொத்த பொருட்கள்","Total quantity":"மொத்த அளவு","Total GST":"மொத்த ஜிஎஸ்டி",
  "Grand Total":"மொத்த தொகை","Stock posted":"இருப்பு பதிவு","Quantity added":"சேர்த்த அளவு",
  "Balance after":"பிறகு மீதி","No Stock Records Found":"இருப்பு பதிவுகள் இல்லை",
  "Stock details will appear here once added.":"சேர்த்த பின் இருப்பு விவரங்கள் இங்கே தோன்றும்.",
  "Select product…":"பொருளைத் தேர்வு செய்","Select or type supplier…":"சப்ளையரைத் தேர்வு செய் அல்லது உள்ளிடு",
  "Enter Invoice Number":"விலைப்பட்டியல் எண்ணை உள்ளிடவும்","Optional note":"விருப்பக் குறிப்பு"
});

Object.assign(TA, {
  "Module 7 · Reports, Dashboard & Analytics":"தொகுதி 7 · அறிக்கைகள், டாஷ்போர்டு & பகுப்பாய்வு",
  "Pick a report, apply filters and export it":"ஒரு அறிக்கையைத் தேர்ந்தெடுத்து, வடிகட்டி, ஏற்றுமதி செய்யுங்கள்",
  "Stock & Low-Stock Report":"இருப்பு & குறைந்த இருப்பு அறிக்கை","Purchase Report":"கொள்முதல் அறிக்கை",
  "Current stock, reorder levels and stock value":"தற்போதைய இருப்பு, மறுஆர்டர் அளவு மற்றும் இருப்பு மதிப்பு",
  "Purchases by supplier and date range with GST totals":"சப்ளையர் மற்றும் தேதி வாரியாக கொள்முதல், ஜிஎஸ்டி மொத்தத்துடன்",
  "Coming soon":"விரைவில்","Needs":"தேவை","rows":"வரிசைகள்","Date range":"தேதி வரம்பு",
  "Export PDF / Excel / CSV":"PDF / Excel / CSV ஏற்றுமதி","PDF (print view)":"PDF (அச்சு பார்வை)",
  "Excel (.xlsx)":"Excel (.xlsx)","CSV":"CSV","Search…":"தேடுக…",
  "No data for the selected filters.":"தேர்ந்தெடுத்த வடிப்பான்களுக்கு தரவு இல்லை.",
  "Stock":"இருப்பு","Stock value":"இருப்பு மதிப்பு","Invoice":"விலைப்பட்டியல்",
  "Units in Stock":"இருப்பில் உள்ள அலகுகள்","Purchases":"கொள்முதல்கள்"
});

function setThemeLabel() {
  const btn = $('#themeBtn');
  if (!btn) return;
  const key = root.dataset.theme === 'dark' ? 'Light mode' : 'Dark mode';
  btn.textContent = root.lang === 'ta' ? (TA[key] || key) : key;
}

function applyLang(lang) {
  document.querySelectorAll('[data-i18n]').forEach(el => {
    // first non-empty text node (keeps icons / child tags)
    const node = [...el.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
    if (!node) return;
    if (!el.dataset.en) el.dataset.en = node.textContent.replace(/\s+/g, ' ').trim();
    const en = el.dataset.en;
    if (lang === 'ta' && !TA[en]) console.warn('Missing Tamil key:', JSON.stringify(en));
    node.textContent = lang === 'ta' ? (TA[en] || en) : en;
  });
  document.querySelectorAll('[data-i18n-ph]').forEach(el => {
    if (!el.dataset.enPh) el.dataset.enPh = el.placeholder;
    el.placeholder = lang === 'ta' ? (TA[el.dataset.enPh] || el.dataset.enPh) : el.dataset.enPh;
  });
  root.lang = lang;
  localStorage.setItem('ps-lang', lang);
  setThemeLabel();
}

const themeBtn = $('#themeBtn');
if (themeBtn) {
  themeBtn.type = 'button';
  themeBtn.addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    localStorage.setItem('ps-theme', root.dataset.theme);
    setThemeLabel();
  });
}

const langBtn = $('#langBtn');
if (langBtn) {
  langBtn.type = 'button';
  langBtn.addEventListener('click', e => {
    e.preventDefault();
    applyLang(root.lang === 'ta' ? 'en' : 'ta');
  });
}

// 5) nav / tab highlight
const active = document.body.dataset.active;
if (active) { const a = $(`[data-nav="${active}"]`); if (a) a.classList.add('active'); }
const tabName = document.body.dataset.tab;
if (tabName) { const t = $(`.tabs [data-tab="${tabName}"]`); if (t) t.classList.add('active'); }

// 6) init
applyLang(localStorage.getItem('ps-lang') || 'en');

// 7) filter button
const filterBtn = $('#filterBtn');
if (filterBtn) {
  filterBtn.addEventListener('click', () => {
    const p = $('#filterPanel');
    if (p) p.hidden = !p.hidden;
  });
}

// 8) Category Types guide
const cfParent = $('#id_parent');
const tgMain = $('.tg-main');
const tgSub = $('.tg-sub');
function syncTypeGuide() {
  if (!cfParent || !tgMain || !tgSub) return;
  const isSub = !!cfParent.value;
  tgSub.classList.toggle('on', isSub);
  tgMain.classList.toggle('on', !isSub);
}
if (cfParent) { cfParent.addEventListener('change', syncTypeGuide); syncTypeGuide(); }

// 9) Active toggle
const cfToggle = $('.cf-toggle');
if (cfToggle) {
  const cfBox = cfToggle.querySelector('input[type=checkbox]');
  if (cfBox) {
    const syncToggle = () => cfToggle.classList.toggle('off', !cfBox.checked);
    cfBox.addEventListener('change', syncToggle);
    syncToggle();
  }
}

// 10) tree expand/collapse
function toggleChildren(key, hide) {
  document.querySelectorAll(`tr[data-parent="${key}"]`).forEach(row => {
    if (hide) {
      row.classList.add('hidden-row');
      toggleChildren(row.dataset.key, true);
    } else {
      row.classList.remove('hidden-row');
      if (!row.querySelector('.chev.collapsed')) toggleChildren(row.dataset.key, false);
    }
  });
}
document.querySelectorAll('.chev[data-toggle]').forEach(btn => {
  btn.addEventListener('click', () => {
    toggleChildren(btn.dataset.toggle, btn.classList.toggle('collapsed'));
  });
});

function setAll(collapse) {
  document.querySelectorAll('.chev[data-toggle]').forEach(b => b.classList.toggle('collapsed', collapse));
  document.querySelectorAll('tr[data-parent]').forEach(r => {
    if (r.dataset.parent) r.classList.toggle('hidden-row', collapse);
  });
}
const expandAll = $('#expandAll');
const collapseAll = $('#collapseAll');
if (expandAll) expandAll.addEventListener('click', () => setAll(false));
if (collapseAll) collapseAll.addEventListener('click', () => setAll(true));

// 11) live search + highlight
const sq = $('.list-bar .search input');
if (sq) {
  let st;
  sq.addEventListener('input', () => {
    clearTimeout(st);
    st = setTimeout(() => sq.form.submit(), 450);
  });
  if (sq.value) {
    sq.focus();
    sq.setSelectionRange(sq.value.length, sq.value.length);
    const term = sq.value.trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (term) {
      const re = new RegExp('(' + term + ')', 'gi');
      document.querySelectorAll('.tree-table .nm, .tree-table .subtext').forEach(el => {
        const parts = el.textContent.split(re);
        if (parts.length < 2) return;
        el.textContent = '';
        parts.forEach((p, i) => {
          if (i % 2) {
            const m = document.createElement('mark');
            m.textContent = p;
            el.appendChild(m);
          } else {
            el.appendChild(document.createTextNode(p));
          }
        });
      });
    }
  }
}

// 12) tree connector lines
const treeRows = [...document.querySelectorAll('tr[data-key]')];
const treeByKey = {};
treeRows.forEach(r => { treeByKey[r.dataset.key] = r; });
treeRows.forEach((r, i) => {
  const par = r.dataset.parent;
  if (!treeRows.slice(i + 1).some(x => x.dataset.parent === par)) r.classList.add('is-last');
});
treeRows.forEach(r => {
  const p = treeByKey[r.dataset.parent];
  if (p && p.dataset.parent && !p.classList.contains('is-last')) r.classList.add('gp-cont');
});

// Category list: expand / collapse
function catShow(key, show) {
  document.querySelectorAll('tr[data-parent="' + key + '"]').forEach(function (row) {
    if (!show) {
      row.classList.add('hidden-row');
      catShow(row.dataset.key, false);
    } else {
      row.classList.remove('hidden-row');
      const b = row.querySelector('.exp');
      if (b && !b.classList.contains('collapsed')) catShow(row.dataset.key, true);
    }
  });
}
document.querySelectorAll('.exp').forEach(function (b) {
  b.addEventListener('click', function () {
    const collapsed = b.classList.toggle('collapsed');
    catShow(b.dataset.tgl, !collapsed);
  });
});