from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from html import escape
from urllib.parse import urlsplit, quote
import mimetypes
import argparse
import json
import re

ROOT = Path(__file__).parent
DATA_ROOT = ROOT / 'data'
STATIC_ROOT = ROOT / 'static'
widths_manifest = DATA_ROOT / 'image-widths.json'
image_widths = json.loads(widths_manifest.read_text(encoding='utf-8')) if widths_manifest.exists() else {}
mimetypes.add_type('image/webp', '.webp')

SECURITY_HEADERS = {
    'Content-Security-Policy': (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; "
        "media-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
        "form-action 'none'"
    ),
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
}

TYPES = {
    'cr': 'Cold Rolled Steel',
    'hr': 'Hot Rolled Steel',
    'ga': 'GA Steel',
    'gi': 'Galvanized Steel',
    'gpsp': 'GPSP Steel',
    'structures': 'Structural Steel',
    'pipes': 'Steel Pipes',
    'channels': 'Steel Channels',
}

CATEGORY_DESCRIPTIONS = {
    'cr': 'Cold rolled (CR / CRCA) coils, sheets, and precision slit coils with bright surface finish for automotive panels, appliances, and fabrication.',
    'hr': 'Hot rolled (HR / HRPO) sheets, coils, chequered plates, and high-tensile IS 2062 plates for heavy engineering, PEB, and structural fabrication.',
    'ga': 'Galvannealed (GA) zinc-iron alloy coated coils, sheets, and slit coils offering superior weldability and paint adhesion for automotive, appliances, and fire doors.',
    'gi': 'Galvanized (GI / GP) zero-spangle sheets, coils, and decking profiles with 80–275 GSM zinc coating for corrosion-resistant industrial and building applications.',
    'gpsp': 'Galvanized skin-passed (GPSP) coils and sheets engineered for flatness and smooth surface quality in appliances, automotive parts, and safety enclosures.',
    'structures': 'Hot rolled structural beams (ISMB), mild steel angles, and flat bars in IS 2062 grades for sheds, warehouses, PEB, and machinery frames.',
    'pipes': 'Industrial steel pipes supplied for fabrication, process lines, and structural assemblies.',
    'channels': 'Hot rolled mild steel channels in E350 and structural grades for chassis, trolleys, PEB purlins, and framework fabrication.',
}

INDUSTRIES = [
    {
        'num': '01',
        'title': 'Automobiles & Auto Components',
        'desc': 'Precision body panels, chassis brackets, stamped mounts, exhaust shields, and formed sub-assemblies requiring consistent drawability.',
        'grades': 'SAPH 410–590 · IS 513 CR1 · D / DD / EDD · SGCC',
        'materials': [('HR / HRPO', 'hr'), ('CR / CRCA', 'cr'), ('GA Steel', 'ga'), ('GPSP', 'gpsp')],
        'quote': 'Automotive Steel Coils & Sheets',
        'image': 'industry-automotive.webp',
        'alt': 'Stamped steel car body on an automotive assembly line',
        'icon': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 17h14v-4l-2.5-5h-9L5 13v4z"/><circle cx="7.5" cy="17" r="2"/><circle cx="16.5" cy="17" r="2"/><path d="M3 13h18"/></svg>',
    },
    {
        'num': '02',
        'title': 'Home & Commercial Appliances',
        'desc': 'Smooth, defect-free sheets and coils for washing machine cabinets, refrigerator panels, HVAC housings, and electrical control enclosures.',
        'grades': 'IS 513 CR1 · Tata Steelium · Zero Spangle · Skin Pass',
        'materials': [('CRCA Bright', 'cr'), ('GPSP Skin Pass', 'gpsp'), ('GI / GP', 'gi'), ('GA Steel', 'ga')],
        'quote': 'Appliance Grade CRCA & GPSP Sheets',
        'image': 'industry-appliances.webp',
        'alt': 'Washing machines and refrigerator cabinets on an appliance production line',
        'icon': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 8h16"/><circle cx="12" cy="14" r="3"/><path d="M8 5.5h2"/></svg>',
    },
    {
        'num': '03',
        'title': 'PEB, Sheds, Warehouses & Infra',
        'desc': 'Load-bearing structural frameworks, industrial sheds, warehouse portals, purlins, roof and floor decking, and bridge infrastructure.',
        'grades': 'IS 2062 E250 / E350 · ISMB 150 · IS 277 Decking',
        'materials': [('Structural Beams & Angles', 'structures'), ('HR Plates', 'hr'), ('Channels', 'channels'), ('GI Decking', 'gi')],
        'quote': 'PEB & Warehouse Structural Steel',
        'image': 'industry-warehouse.webp',
        'alt': 'Steel portal frames inside a pre-engineered warehouse',
        'icon': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M3 21V9l9-5 9 5v12"/><path d="M3 21h18M9 21v-6h6v6M7 11h10"/></svg>',
    },
    {
        'num': '04',
        'title': 'Earth-Moving & Heavy Equipment',
        'desc': 'High-strength plates and normalized sections built for excavator booms, loader buckets, crane structures, and heavy machinery frames.',
        'grades': 'IS 2062 E350 / E450 / E550',
        'materials': [('High-Tensile Plates', 'hr'), ('HR Coils & Plates', 'hr'), ('Structural Sections', 'structures')],
        'quote': 'High-Tensile IS 2062 Plates',
        'image': 'industry-heavy-equipment.webp',
        'alt': 'Excavator with a steel boom and bucket in a quarry',
        'icon': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M3 17h11v-4H6l-3 4z"/><path d="M11 13l4-7 4 3-2 4"/><circle cx="6" cy="18" r="2"/><circle cx="12" cy="18" r="2"/><path d="M17 14l3 3v2h-3"/></svg>',
    },
    {
        'num': '05',
        'title': 'Wheels, Casters & Transportation',
        'desc': 'Custom slit coils, flat bars, and channels engineered for heavy-duty caster forks, wheel rims, material-handling trolleys, and trailer chassis.',
        'grades': 'Custom Slit 12–1250 mm · IS 1079 · E250 / E350',
        'materials': [('HR & CR Slit Coils', 'cr'), ('HRPO Sheets', 'hr'), ('Flat Bars', 'structures'), ('Channels', 'channels')],
        'quote': 'Wheels & Casters Slit Coils & Bars',
        'image': 'industry-casters.webp',
        'alt': 'Industrial trolley with steel-mounted caster wheels',
        'icon': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 4v5M12 15v5M4 12h5M15 12h5"/></svg>',
    },
    {
        'num': '06',
        'title': 'Fire Protection Doors & Enclosures',
        'desc': 'Flat, paintable, and corrosion-resistant zinc-coated sheets for fire-rated door skins, reinforced frames, and industrial safety partitions.',
        'grades': '80–275 GSM Zinc · Zinc-Iron Alloy · Zero Spangle',
        'materials': [('GI / GP Sheets', 'gi'), ('GPSP Skin Pass', 'gpsp'), ('GA Paintable', 'ga'), ('CRCA Sheets', 'cr')],
        'quote': 'Fire Protection Door Steel Sheets',
        'image': 'industry-fire-doors.webp',
        'alt': 'Double steel doors in an industrial corridor',
        'icon': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="5" y="2" width="14" height="20" rx="1"/><path d="M12 2v20"/><circle cx="9.5" cy="12" r="1"/><circle cx="14.5" cy="12" r="1"/><path d="M3 22h18"/></svg>',
    },
]

SPEC_CARD_PRIORITY = (
    'grade', 'steel grade', 'material grade', 'crca grade', 'cr grade',
    'thickness', 'sheet thickness', 'zinc coating', 'coating',
    'width', 'sheet width', 'slit width', 'section', 'size', 'sheet size', 'length'
)


def short_code(key):
    return key.upper() if len(key) < 5 else key.title()


def image(src, alt, eager=False):
    loading = 'eager' if eager else 'lazy'
    mobile = Path(src).stem + '-480.webp'
    picture = f'<img src="/static/images/{escape(src)}" alt="{escape(alt)}" loading="{loading}" decoding="async">'
    if src in image_widths:
        return picture.replace(' alt=', f' srcset="/static/images/{escape(mobile)} 480w, /static/images/{escape(src)} {image_widths[src]}w" sizes="(max-width: 600px) 100vw, 50vw" alt=', 1)
    return picture


def button(label, url, cls=''):
    return f'<a class="btn {cls}" href="{escape(url)}">{escape(label)} <span>↗</span></a>'


def company_info():
    return (
        '<div class="identity"><dl>'
        '<dt>Established</dt><dd>2014</dd>'
        '<dt>Proprietor</dt><dd>Abhishek Garg</dd>'
        '<dt>GSTIN</dt><dd>06AUJPG0539M1ZI</dd>'
        '<dt>Mill preference</dt><dd>Confirm with sales</dd>'
        '</dl></div>'
    )


def hero():
    return """
    <section class="cinema" aria-labelledby="cinema-title">
      <video id="foundry-film" muted playsinline loop preload="none" poster="/static/images/foundry-poster.webp" data-src="/static/media/steel-hd.mp4" data-mobile="/static/media/steel-mobile.mp4" aria-hidden="true"></video>
      <div class="cinema-copy">
        <div class="cinema-location">Ganpati Steel &nbsp;/&nbsp; Faridabad &nbsp;/&nbsp; Est. 2014</div>
        <h1 id="cinema-title">Every build starts <br>with <em>steel.</em></h1>
        <p>Steel sheets, coils, plates and sections for manufacturing, fabrication and infrastructure.</p>
        <div class="cinema-actions">
          <a class="btn orange" href="/quote">Get a Quote <span>↗</span></a>
          <a class="btn cinema-browse" href="#range">Explore products</a>
        </div>
      </div>
    </section>
    <div class="trust-bar" aria-label="Supply capabilities">
      <div><strong>Mill Preference</strong><span>Confirm with your enquiry</span></div>
      <div><strong>Custom Processing</strong><span>Slitting &amp; cut-to-size sheets</span></div>
      <div><strong>Grade references</strong><span>IS 2062 · IS 513 · IS 277 · IS 1079</span></div>
      <div><strong>B2B Dispatch</strong><span>Faridabad NCR · GST 06AUJPG0539M1ZI</span></div>
    </div>"""


def industries_section():
    cards = []
    for item in INDUSTRIES:
        pills = ''.join(
            f'<a href="/category/{escape(cat)}">{escape(label)}</a>'
            for label, cat in item['materials']
        )
        cards.append(
            f'<article class="industry-card">'
            f'<div class="industry-cover">{image(item["image"], item["alt"])}'
            f'<div class="industry-overlay"><span class="industry-icon" aria-hidden="true">{item["icon"]}</span>'
            f'<h3>{escape(item["title"])}</h3></div>'
            f'</div>'
            f'<div class="industry-body">'
            f'<p>{escape(item["desc"])}</p>'
            f'<div class="industry-grades"><small>TYPICAL GRADES &amp; FINISH</small><span>{escape(item["grades"])}</span></div>'
            f'<div class="industry-tags" aria-label="Materials used">{pills}</div>'
            f'</div>'
            f'</article>'
        )
    return (
        '<section class="industries" id="industries" aria-labelledby="industries-title">'
        '<div class="section-head">'
        '<div><label>WHERE OUR MATERIALS ARE USED</label><h2 id="industries-title">Industries &amp; applications<span>.</span></h2></div>'
        '<a class="view" href="/catalogue">Browse all materials →</a>'
        '</div>'
        '<p class="section-lead">Flat, coated, and structural steel for high-volume manufacturing, infrastructure, and engineering requirements.</p>'
        f'<div class="industry-grid">{"".join(cards)}</div>'
        '</section>'
    )


def material_gallery():
    return '<div class="gallery">' + ''.join(
        f'<a href="/category/{k}"><figure>{image("product-coated-5.webp" if k == "gpsp" else k + ".webp", v + " steel supply")}<figcaption>{escape(v)}</figcaption></figure></a>'
        for k, v in TYPES.items()
    ) + '</div>'


def extract_grade(product):
    for key, value in product['specs'].items():
        if key.lower() in ('grade', 'steel grade', 'material grade', 'crca grade', 'cr grade'):
            return str(value)
    return ''


def card(product):
    url = '/product/' + product['slug']
    picked = []
    seen_buckets = set()
    specs_items = list(product['specs'].items())
    for pref in SPEC_CARD_PRIORITY:
        for key, value in specs_items:
            kl = key.lower()
            if kl == pref:
                bucket = 'grade' if 'grade' in kl else ('thick' if 'thick' in kl else ('width' if 'width' in kl or 'size' in kl else kl))
                if bucket not in seen_buckets:
                    picked.append((key, value))
                    seen_buckets.add(bucket)
                    break
        if len(picked) >= 3:
            break
    if len(picked) < 3:
        for key, value in specs_items:
            if (key, value) not in picked:
                picked.append((key, value))
            if len(picked) >= 3:
                break
    specs = ''.join(f'<dt>{escape(key)}</dt><dd>{escape(str(value))}</dd>' for key, value in picked[:3])
    details = f'<dl>{specs}</dl>' if specs else ''
    return (
        f'<article class="product">'
        f'<a class="cover" href="{url}">{image(product["image"], product["name"] + " material illustration")}</a>'
        f'<div class="product-copy"><small>{escape(TYPES[product["category"]])} / {escape(product["form"])}</small>'
        f'<h3><a href="{url}">{escape(product["name"])}</a></h3>{details}</div>'
        f'<div class="card-actions"><a href="{url}">Specifications</a><a href="/quote?product={quote(product["name"])}">Get a Quote</a></div>'
        f'</article>'
    )


def custom_supply_card(cat_key, cat_name):
    return (
        f'<article class="product product-custom">'
        f'<div class="product-copy">'
        f'<small>{escape(cat_name)} / Custom Supply</small>'
        f'<h3>Need custom sizes or bulk tonnage?</h3>'
        f'<p>Share your required grade, wall thickness, length, and quantity. Include any preferred mill and delivery date.</p>'
        f'</div>'
        f'<div class="card-actions"><a href="/category/{escape(cat_key)}">View category</a>'
        f'<a href="/quote?product={quote(cat_name)}">Request quote</a></div>'
        f'</article>'
    )


def weight_calculator(products):
    options = [
        ('Sheet or plate', 'flat'), ('Coil or slit coil', 'coil'),
        ('Steel angle', 'angle'), ('Round pipe', 'pipe'),
        ('Beam, channel or structural section', 'section'), ('Flat bar', 'flat'),
    ]
    for product in products:
        name = product['name']
        form = product['form']
        shape = {'Pipe': 'pipe', 'Coil': 'coil', 'Section': 'section'}.get(form, 'flat')
        if 'angle' in name.lower():
            shape = 'angle'
        elif 'flat bar' in name.lower():
            shape = 'flat'
        elif 'decking' in name.lower() or 'chequer' in name.lower():
            shape = 'section'
        options.append((name, shape))
    choices = ''.join(f'<option data-shape="{shape}">{escape(name)}</option>' for name, shape in dict.fromkeys(options))
    return f"""<form id="weight-form">
      <label>Product<select name="Product">{choices}</select></label>
      <p id="weight-hint"></p>
      <div id="weight-dimensions"></div>
      <label>Number of pieces<input name="pieces" type="number" min="1" step="1" value="1" required></label>
      <button class="btn orange">Calculate weight</button>
    </form><output id="weight-result" aria-live="polite"></output><a id="use-weight" class="btn orange" hidden>Use in quote</a>"""


def grade_filters(product):
    raw = extract_grade(product)
    tokens = re.findall(r'\b(?:E\s*\d{3}|SS\s*\d{3}L?|CR\s*[1-9]|SAPH\s*\d{3})\b', raw.upper())
    return sorted({*([raw.upper()] if raw else []), *(token.replace(' ', '') for token in tokens)})


def page(path, base_url=''):
    data = json.loads((DATA_ROOT / 'catalogue.json').read_text(encoding='utf-8-sig'))
    products = [p for p in data if p['category'] and not p['review']]
    counts = {k: sum(1 for p in products if p['category'] == k) for k in TYPES}
    title = 'Steel Sheets, Coils & Sections'
    description = 'Browse Ganpati Steel’s flat, coated, and structural steel catalogue and prepare a product-specific enquiry from Faridabad, Haryana.'

    if path == '/':
        feature = ''
        for k, v in TYPES.items():
            feat_items = [p for p in products if p['category'] == k and p['featured']]
            cards = ''.join(card(p) for p in feat_items)
            if not cards and counts[k]:
                cards = ''.join(card(p) for p in products if p['category'] == k)
            sourcing = (
                f'<a href="/quote?product={quote(v)}">Enquire about other {escape(v.lower())} products</a>'
                if len(feat_items) < 3 else ''
            )
            feature += (
                f'<div data-panel="{k}" {"hidden" if k != "cr" else ""}>'
                f'<div class="products">{cards}</div>'
                f'<div class="featured-links"><a class="view" href="/category/{k}">View all {v} ({counts[k]}) →</a>{sourcing}</div>'
                f'</div>'
            )

        range_cards = ''.join(
            f'<a href="/category/{k}">'
            f'{image("product-coated-5.webp" if k == "gpsp" else k + ".webp", v + " illustration")}'
            f'<div><strong>{short_code(k)}</strong><span class="range-chevron" aria-hidden="true"></span></div>'
            f'<small>{escape(v)} · {counts[k]} {("item" if counts[k] == 1 else "items")}</small>'
            f'</a>'
            for k, v in TYPES.items()
        )
        tabs = ''.join(
            f'<button type="button" data-tab="{k}" aria-pressed="{str(k == "cr").lower()}">{short_code(k)}</button>'
            for k in TYPES
        )
        select_opts = ''.join(f'<option value="{k}">{v}</option>' for k, v in TYPES.items())

        body = (
            hero()
            + '<nav class="section-links" aria-label="Homepage sections">'
              '<a href="#range">Product types</a>'
              '<a href="#featured">Featured materials</a>'
              '<a href="#industries">Industries</a>'
              '<a href="#about">Company</a>'
              '<a href="#contact">Contact</a>'
              '<span class="section-marker" aria-hidden="true"></span></nav>'
            + '<section id="range">'
              '<div class="section-head"><div><label>PRODUCT RANGE</label><h2>Browse by material<span>.</span></h2></div>'
              '<a class="view" href="/catalogue">Browse full catalogue →</a></div>'
              f'<div class="types">{range_cards}</div>'
              '</section>'
            + '<section class="featured" id="featured">'
              '<div class="section-head"><div><label>PRODUCT SELECTION</label><h2>Featured materials<span>.</span></h2></div>'
              '<a class="view" href="/catalogue">Search the catalogue →</a></div>'
              f'<div class="tabs">{tabs}</div>'
              f'<select id="type-select" aria-label="Featured product type">{select_opts}</select>'
              f'{feature}'
              '</section>'
            + industries_section()
            + '<section id="about">'
              + '<div><label>ABOUT GANPATI STEEL</label>'
                '<h2>Steel supply from Faridabad<span>.</span></h2>'
                '<p>Since 2014, Ganpati Steel has supplied flat and structural steel to manufacturers, fabricators and infrastructure buyers.</p>'
                + company_info()
                + '<p><a href="/about" class="view">About the company →</a></p>'
                '</div><aside id="contact" class="company-contact"><label>CONTACT</label>'
                '<h3>Have a material requirement?</h3><address>Ground Floor, C-23A, Nehru Ground<br>Faridabad, Haryana, India</address>'
                + '<div class="company-actions"><a class="btn light" href="/static/brochure.pdf">Download brochure</a>' + button("Request a quote", "/quote", "orange")
                + '</div>'
                + '<a class="view" href="/contact">Contact &amp; location →</a></aside>'
                '</section>'

        )

    elif path == '/about':
        title = 'About Ganpati Steel'
        description = 'Established in 2014 in Faridabad, Ganpati Steel supplies sheets, coils, plates, and structural sections across industrial sectors.'
        capabilities = (
            '<div class="cap-grid">'
            '<article class="cap-card"><small>01 / FLAT &amp; COATED STEEL</small><h3>CR, HR, GA, GI &amp; GPSP</h3><p>Sheets, coils, and HRPO stock across IS 513, IS 1079, IS 2062, and IS 277 specifications.</p></article>'
            '<article class="cap-card"><small>02 / PROCESSING SUPPORT</small><h3>Slitting &amp; Cut-to-Size</h3><p>Custom slit coil widths from 12 mm upwards and tailored sheet lengths for volume production lines.</p></article>'
            '<article class="cap-card"><small>03 / STRUCTURAL STEEL</small><h3>Beams, Channels &amp; Plates</h3><p>High-tensile E250–E550 plates, ISMB joists, angles, flat bars, and decking profiles for PEB and infra.</p></article>'
            '<article class="cap-card"><small>04 / MILL DOCUMENTATION</small><h3>Mill and grade documentation</h3><p>Ask about the mill, grade and available documentation when requesting your quote.</p></article>'
            '</div>'
        )
        body = (
            '<section class="company-lead"><div><label>ABOUT GANPATI STEEL</label>'
            '<h1>Steel supply from Faridabad.</h1>'
            '<p>Established in 2014, Ganpati Steel supplies flat, coated, and structural steel from Ground Floor, C-23A, Nehru Ground, Faridabad, Haryana to manufacturing and infrastructure buyers.</p>'
            + company_info()
            + button('Browse the catalogue', '/catalogue', 'orange')
            + '</div>'
            + image('hero.webp', 'Illustration of coiled steel', eager=True)
            + '</section>'
            + '<section class="inner"><div class="section-head"><div><label>CAPABILITIES</label><h2>Built for industrial procurement<span>.</span></h2></div>'
              '<a class="view" href="/quote">Request a quote →</a></div>'
              + capabilities
              + '</section>'
            + '<section><div class="section-head"><div><label>MATERIAL FAMILIES</label><h2>Explore our materials<span>.</span></h2></div>'
              '<a class="view" href="/catalogue">Full catalogue →</a></div>'
              + material_gallery()
              + '</section>'
        )

    elif path == '/contact':
        title = 'Contact Ganpati Steel'
        description = 'Contact Ganpati Steel at Nehru Ground, Faridabad, Haryana for flat and structural steel quotations.'
        body = (
            '<section class="inner contact-page">'
            '<div><label>CONTACT GANPATI STEEL</label>'
            '<h1>Talk steel with us.</h1>'
            '<p>Include your required steel grade, thickness, width or length, tonnage, and delivery destination when preparing a quotation request.</p>'
            '<ul class="checklist">'
            '<li><strong>Material &amp; Grade:</strong> e.g. IS 2062 E350, IS 513 CR1, IS 277 GP/GPSP</li>'
            '<li><strong>Dimensions:</strong> Thickness (mm), coil/slit width, or sheet size</li>'
            '<li><strong>Quantity &amp; Delivery:</strong> Weight in kg/tonnes and city or PIN code</li>'
            '</ul>'
            + button('Prepare a quote request', '/quote', 'orange')
            + '</div>'
            '<aside><h2>Faridabad Office</h2><p>Abhishek Garg · Sales<br><a class="view" href="tel:+919999569865">+91 99995 69865</a></p>'
            '<address>Ground Floor, C-23A, Nehru Ground<br>Faridabad, Haryana, India</address>'
            '<a class="map-link" href="https://www.google.com/maps/search/?api=1&amp;query=Ganpati+Steel+C-23A+Nehru+Ground+Faridabad" target="_blank" rel="noopener">Open in Google Maps ↗</a>'
            + company_info()
            + '</aside></section>'
        )

    elif path == '/catalogue' or path.removeprefix('/category/') in TYPES:
        k = path.split('/')[-1]
        specific = k in TYPES
        title = TYPES.get(k, 'Product catalogue')
        description = CATEGORY_DESCRIPTIONS.get(k, description)

        def select(key, opts):
            return (
                f'<select data-filter="{key}" aria-label="Filter by {key}">'
                f'<option value="">All {key}s</option>'
                + ''.join(f'<option value="{escape(a)}">{escape(b)}</option>' for a, b in opts)
                + '</select>'
            )

        items = [p for p in products if not specific or p['category'] == k]
        filters = (
            '<input id="search" type="search" aria-label="Search products" placeholder="Search product, grade or application…">'
            + ('' if specific else select('type', TYPES.items()))
            + select('form', [(s, s) for s in sorted(set(p['form'] for p in items))])
            + select('grade', [(s, s) for s in sorted({grade for p in items for grade in grade_filters(p)})])
        )
        listing = ''.join(
            f'<div data-item data-type="{p["category"]}" data-form="{escape(p["form"])}" '
            f'data-grade="{escape(json.dumps(grade_filters(p)))}" '
            f'data-search="{escape((p["name"] + " " + p["form"] + " " + TYPES[p["category"]] + " " + " ".join(f"{sk} {sv}" for sk, sv in p["specs"].items()) + (" HRPO" if "pickled" in p["name"].lower() else "")).lower())}">'
            f'{card(p)}</div>'
            for p in items
        )
        family_nav = (
            '<div class="family-nav" role="navigation" aria-label="Product families">'
            f'<a href="/catalogue" aria-current="{"page" if not specific else "false"}">All</a>'
            + ''.join(
                f'<a href="/category/{key}" aria-current="{"page" if key == k else "false"}">{escape(short_code(key))}</a>'
                for key in TYPES
            )
            + '</div>'
        )
        intro_note = f'<p class="cat-desc">{escape(CATEGORY_DESCRIPTIONS[k])}</p>' if specific else ''
        body = (
            f'<section class="inner"><label>GANPATI STEEL / CATALOGUE</label>'
            f'<div class="catalogue-title"><h1>{escape(title)}<em>.</em></h1><a href="/quote" class="text-link">Enquire about a material →</a></div>'
            + intro_note
            + family_nav
            + (
                f'<div class="filters">{filters}</div>'
                f'<div class="filter-status"><span id="count" role="status">{len(items)} products</span><button id="clear" type="button" hidden>Clear filters</button></div>'
                f'<div class="products">{listing}</div><button id="more-products" class="btn light-outline" hidden>Show more products</button>'
                f'<p id="empty" hidden>No matches found. Try clearing filters or searching another grade.</p>'
                if items
                else '<p>Contact our team with your required grade, size and quantity.</p>' + button('Enquire about ' + title, '/quote?product=' + quote(title), 'orange')
            )
            + '</section>'
        )

    elif path.startswith('/product/'):
        p = next((p for p in products if p['slug'] == path.split('/')[-1]), None)
        if not p:
            return None
        title = p['name']
        description = f'Explore {title} specifications and prepare a quote enquiry with Ganpati Steel.'
        cat = p['category']
        related = [r for r in products if r['category'] == cat and r['slug'] != p['slug']][:3]
        related_html = (
            '<section class="related"><div class="section-head"><div><label>MORE IN THIS FAMILY</label>'
            f'<h2>Related {escape(TYPES[cat])}<span>.</span></h2></div>'
            f'<a class="view" href="/category/{cat}">View all {escape(TYPES[cat])} →</a></div>'
            f'<div class="products">{"".join(card(r) for r in related)}</div></section>'
            if related else ''
        )
        meta_tags = f'<div class="detail-tags"><span>{escape(TYPES[cat])}</span><span>Form: {escape(p["form"])}</span><span>Faridabad Supply</span></div>'
        assurances = (
            '<div class="detail-assurances">'
            '<div><strong>Mill Sourcing</strong><span>Confirm your preferred mill with sales</span></div>'
            '<div><strong>Processing</strong><span>Slitting &amp; custom sheet cutting on bulk orders</span></div>'
            '<div><strong>Documentation</strong><span>Ask about documentation for your grade</span></div>'
            '</div>'
        )
        body = (
            f'<section class="detail">{image(p["image"], title + " material illustration", eager=True)}'
            f'<div><a class="view" href="/category/{cat}">← {escape(TYPES[cat])}</a>'
            f'<h1>{escape(title)}</h1>'
            + meta_tags
            + '<div class="detail-cta">' + button('Get a Quote', '/quote?product=' + quote(title), 'orange') + '<a class="btn light-outline" href="/catalogue">All materials</a></div>'
            + '<p><a class="view" href="/calculator?product=' + quote(title) + '">Calculate steel weight</a></p>'
            + assurances
            + '<h2 class="spec-title">Material specifications</h2><dl>'
            + ''.join(f'<dt>{escape(k)}</dt><dd>{escape(str(v))}</dd>' for k, v in sorted({'Form': p['form'], **p['specs']}.items(), key=lambda pair: SPEC_CARD_PRIORITY.index(pair[0].lower()) if pair[0].lower() in SPEC_CARD_PRIORITY else len(SPEC_CARD_PRIORITY)))
            + '</dl></div></section>'
            + related_html
        )

    elif path == '/calculator':
        title = 'Steel weight calculator'
        description = 'Estimate steel weight from dimensions or supplier weight per metre.'
        body = '<section class="inner calculator"><h1>Steel weight calculator</h1>' + weight_calculator(products) + '</section>'

    elif path == '/quote':
        title = 'Request a quote'
        description = 'Prepare a steel quotation enquiry with product, grade, thickness, quantity, and delivery location.'
        fields = [
            ('Product', 'text', True, 'e.g. IS 2062 E350 Plate, CRCA Sheet, GPSP Coil'),
            ('Quantity', 'number', True, 'e.g. 10'),
            ('Grade or dimensions', 'text', False, 'e.g. 2 mm x 1250 mm, IS 513 CR1'),
            ('Delivery city or PIN', 'text', True, 'e.g. Faridabad 121001'),
            ('Name', 'text', True, 'Your full name'),
            ('Company', 'text', False, 'Company name'),
            ('Phone or email', 'text', True, 'Contact number or email'),
        ]
        form_fields = ''.join(
            f'<label>{n}<input name="{n}" type="{t}" placeholder="{escape(ph)}" '
            + ('required ' if req else '')
            + ('min="0.000000001" step="any"' if t == 'number' else '')
            + '></label>'
            + ('<label>Unit<select name="Unit"><option>tonnes</option><option>kg</option><option>pieces</option></select></label>' if n == 'Quantity' else '')
            for n, t, req, ph in fields
        )
        body = (
            '<section class="inner quote">'
            '<div class="quote-header"><label>SALES ENQUIRY</label><h1>Request a quote<em>.</em></h1>'
            '<p>Your enquiry details will open in WhatsApp. Review them there and tap Send.</p></div>'
            '<details class="quote-calculator" id="quote-calculator"><summary>Steel weight calculator</summary>'
            + weight_calculator(products) + '</details>'
            + '<div class="quote-layout">'
            f'<form id="quote-form" method="post"><noscript><p>Enable JavaScript to prepare your WhatsApp enquiry.</p></noscript>{form_fields}<label>Additional note<textarea name="Note" placeholder="Edge condition, coating GSM, packing, or delivery schedule"></textarea></label>'
            '<button type="submit" class="btn orange">Continue to WhatsApp ↗</button></form>'
            '<aside class="quote-guide">'
            '<h3>Faster quotation guide</h3>'
            '<p>Specify exact dimensions and standard grade so our team can confirm mill stock and dispatch lead time.</p>'
            '<ul>'
            '<li><strong>Flat &amp; Coated:</strong> CR, HR, HRPO, GA, GI/GP, GPSP</li>'
            '<li><strong>Structural:</strong> IS 2062 Plates, Beams, Channels, Angles, Flat Bars</li>'
            '<li><strong>Mill preference:</strong> Include any required mill or test certificate.</li>'
            '<li><strong>Customisation:</strong> Slitting (12 mm+) &amp; cut-to-length sheets</li>'
            '</ul>'
            + company_info()
            + '</aside>'
            '</div>'
            '</section>'
        )

    elif path == '/404':
        title = 'Page not found'
        description = 'Find steel products and quotations from Ganpati Steel.'
        body = '<section class="inner"><h1>Page not found</h1><p>Browse the catalogue or contact us for help finding a product.</p>' + button('Browse the catalogue', '/catalogue', 'orange') + '</section>'
    else:
        return None

    social_image = '/static/images/hero.webp'
    if path.startswith('/product/'):
        social_image = '/static/images/' + p['image']
    metadata = (
        f'<link rel="canonical" href="{escape(base_url + path)}">'
        f'<meta property="og:url" content="{escape(base_url + path)}">'
        f'<meta property="og:image" content="{escape(base_url + social_image)}">'
    ) if base_url and path != '/404' else (f'<link rel="canonical" href="{escape(path)}">' if path != '/404' else '<meta name="robots" content="noindex">')
    return (
        f'<!DOCTYPE html><html lang="en"><head>'
        f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)} | Ganpati Steel</title>'
        f'<meta name="description" content="{escape(description)}">'
        f'<meta property="og:title" content="{escape(title)} | Ganpati Steel">'
        f'<meta property="og:description" content="{escape(description)}">'
        f'<meta property="og:type" content="website">'
        f'<link rel="icon" href="/static/images/favicon.webp" type="image/webp">'
        f'{metadata}'
        f'<link rel="stylesheet" href="/static/css/style.css?v=13">'
        f'<script src="/static/js/app.js?v=14" defer></script>'
        f'<script defer src="/_vercel/insights/script.js"></script></head><body id="top" tabindex="-1">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header id="site-header" tabindex="-1">'
        f'<a class="brand" href="/"><img class="brand-logo" src="/static/images/brand.png" alt=""><span>Ganpati<strong>Steel</strong></span></a>'
        f'<button id="menu" type="button" aria-controls="main-nav" aria-expanded="false">Menu ☰</button>'
        f'<nav id="main-nav" aria-label="Primary navigation">'
        f'<a href="/">Home</a>'
        f'<a href="/catalogue">Products</a>'
        f'<a href="/#industries">Industries</a>'
        f'<a href="/about">About us</a>'
        f'<a href="/contact">Contact</a>'
        + f'</nav>'
        f'{button("Get a Quote", "/quote", "orange")}'
        f'</header>'
        f'<main id="main">{body}</main>'
        + ('<footer class="compact-footer">' if path == "/" else '<footer id="contact">')
        +
        f'<div class="footer-cta"><label>CONTACT</label><h2>Have a material<br>requirement<span>?</span></h2>{button("Request a quote", "/quote", "orange")}</div>'
        f'<div class="footer-links"><label>NAVIGATION</label><ul>'
        f'<li><a href="/catalogue">Product catalogue</a></li>'
        f'<li><a href="/#industries">Industries served</a></li>'
        f'<li><a href="/about">About Ganpati Steel</a></li>'
        f'<li><a href="/contact">Contact &amp; location</a></li>'
        f'</ul></div>'
        f'<address><label>REGISTERED OFFICE</label><strong>Ganpati Steel</strong><br>Ground Floor, C-23A, Nehru Ground<br>Faridabad, Haryana, India<br><span>GSTIN: 06AUJPG0539M1ZI</span><br><a href="/contact">Contact details →</a></address>'
        f'<div class="footer-base"><small>© Ganpati Steel · Established 2014 · Proprietor: Abhishek Garg</small><div><a href="/catalogue">Product catalogue</a><a href="#top">Back to top ↑</a></div></div>'
        f'</footer>'
        f'</body></html>'
    )


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('directory', str(STATIC_ROOT))
        super().__init__(*args, **kwargs)

    def end_headers(self):
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404)
        return None

    def do_GET(self):
        self.serve_request()

    def do_HEAD(self):
        self.serve_request(head_only=True)

    def serve_request(self, head_only=False):
        path = urlsplit(self.path).path.rstrip('/') or '/'
        if path.startswith('/static/'):
            self.path = self.path[len('/static'):]
            return super().do_HEAD() if head_only else super().do_GET()
        legacy = DATA_ROOT / 'redirects.json'
        dest = json.loads(legacy.read_text(encoding='utf-8-sig')).get(path) if legacy.exists() else None
        if dest:
            self.send_response(301)
            self.send_header('Location', dest)
            self.end_headers()
            return
        html = page(path)
        status = 404 if html is None or path == '/404' else 200
        if html is None:
            html = page('/404')
        buf = html.encode()
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(buf)))
        self.end_headers()
        if not head_only:
            self.wfile.write(buf)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run the Ganpati Steel website.')
    parser.add_argument('port', nargs='?', type=int, default=4173)
    parser.add_argument('--host', default='127.0.0.1')
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f'Serving Ganpati Steel on {args.host}:{args.port} (Ctrl+C to stop)', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nServer stopped.')
    finally:
        server.server_close()
