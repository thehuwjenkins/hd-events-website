# -*- coding: utf-8 -*-
"""Builds the HD Events site pages from tools/site_content.py.

    python3 tools/build_site.py

Writes:  public/<slug>.html for every service page, the shared header/footer and
structured data into public/index.html, plus sitemap.xml, robots.txt, llms.txt,
_redirects and _headers. Old page files that have moved are removed.
"""
import datetime, html, json, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(__file__))
from site_content import *  # noqa

# Draft case studies are only built when asked for, so an unfinished page can't be published.
if not os.environ.get("PREVIEW_DRAFTS"):
    CASE_STUDIES = [c for c in CASE_STUDIES if not c.get("draft")]
    if any("TODO" in repr(c) for c in CASE_STUDIES):
        raise SystemExit("A case study still has TODO notes in it: finish it or mark it draft=True")

ROOT = os.path.join(os.path.dirname(__file__), "..", "public")
TODAY = datetime.date.today().isoformat()
e = html.escape


def url(slug):
    return SITE + ("/" if slug in ("", "index") else "/" + slug)


def fit(text, limit=160):
    """Shorten a meta description to the limit: whole sentences if they fit well, else whole words."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if end >= 90:
        return cut[:end + 1]
    return cut[:limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/") + "</script>"


ORG_ID = SITE + "/#organization"
ORG = {
    "@type": "LocalBusiness", "@id": ORG_ID, "name": "HD Events", "url": SITE + "/",
    "logo": SITE + "/assets/logo.png", "image": SITE + "/assets/concorde-dinner.jpg",
    "description": "HD Events provides audio visual hire, technician-led AV delivery and collection, and custom-built digital lecterns from its base in Neath, South Wales, across South Wales, London and the UK: sound systems, wireless microphones, screens and lighting, supplied and operated by its own technical team.",
    "telephone": PHONE, "email": EMAIL,
    "foundingDate": str(FOUNDED), "founder": {"@type": "Person", "name": FOUNDER},
    "address": {"@type": "PostalAddress", "addressLocality": TOWN, "addressRegion": "South Wales", "addressCountry": "GB"},
    # Official profiles, so search engines connect them to this business (Google Business Profile first)
    "sameAs": [GOOGLE_REVIEWS, FACEBOOK, INSTAGRAM, LINKEDIN, YOUTUBE],
    "areaServed": [{"@type": "AdministrativeArea", "name": "South Wales"}, {"@type": "City", "name": "Swansea"}, {"@type": "City", "name": "Cardiff"}, {"@type": "City", "name": "London"}, {"@type": "Country", "name": "United Kingdom"}],
    "knowsAbout": ["Corporate audio visual hire", "Conference AV", "Awards ceremony production", "Gala dinner production",
                   "PA hire", "Wireless microphone hire", "Relay screens", "Event lighting", "Digital lecterns",
                   "Festival sound", "Dry hire", "AV installation", "AV equipment delivery and collection", "Custom digital lectern builds"],
    "brand": [{"@type": "Brand", "name": b} for b in BRANDS],
}


# ---------- Shared pieces ----------
def header(active=None):
    items = []
    for label, target in MENU:
        if isinstance(target, list):
            sub = "".join(
                f'<li><a href="{s if s.startswith(("/", "http")) else "/" + s}"><b>{e(l)}</b><span>{e(d)}</span></a></li>' for l, s, d in target)
            cur = ' class="current"' if active == label else ""
            items.append(f'<li class="has-sub"><button type="button" aria-expanded="false"{cur}>{e(label)} <span aria-hidden="true">▾</span></button><ul class="sub">{sub}</ul></li>')
        else:
            cur = ' aria-current="page"' if active == label else ""
            items.append(f'<li><a href="/{target}"{cur}>{e(label)}</a></li>')
    return f'''<header class="site-header">
  <a class="brand" href="/" aria-label="HD Events home"><img src="/assets/logo-sm.webp" alt="HD Events" width="164" height="77"></a>
  <a class="header-login" href="https://hq.hd-events.co.uk/" aria-label="Staff and crew login"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg><span>Login</span></a>
  <nav class="main-nav" id="mainNav" aria-label="Main navigation"><ul>{"".join(items)}</ul>
    <a class="button solid nav-cta" href="{QUOTE}" data-enquiry>Request a quote <span>↗</span></a></nav>
  <a class="header-driver" href="/av-delivery-collection#book"><small>Need transport?</small><b>Book a driver <i aria-hidden="true">→</i></b></a>
  <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="mainNav"><span class="bars" aria-hidden="true"></span><span class="label">Menu</span></button>
</header>'''


def footer():
    links = [(l, t) for l, t in MENU if not isinstance(t, list) and t != "events"] + [(l, s) for l, s, _ in MENU[-1][1] if not s.startswith("http") and s != "contact"]
    svc = "".join(f'<li><a href="{s if s.startswith(("/", "http")) else "/" + s}">{e(l)}</a></li>' for l, s in links)
    return f'''<footer class="site-footer">
  <div class="footer-grid">
    <div class="footer-brand"><a class="brand" href="/"><img src="/assets/logo-sm.webp" alt="HD Events" width="130" height="65"></a>
      <p>Event AV hire, AV delivery by technicians, and custom-built digital lecterns. Sound, screens and lighting, supplied and run by our own team from our base in Neath, South Wales, to London and across the UK.</p></div>
    <div><h2>Services</h2><ul>{svc}</ul></div>
    <div><h2>Contact</h2><ul><li>HD Events, {TOWN}, South Wales</li><li><a href="tel:{PHONE_LINK}">{PHONE}</a></li><li><a href="mailto:{EMAIL}">{EMAIL}</a></li><li><a href="{WHATSAPP}" target="_blank" rel="noopener">WhatsApp us ↗</a></li><li><a href="{QUOTE}" data-enquiry>Request a quote ↗</a></li><li><a href="/contact">All contact options</a></li></ul></div>
    <div><h2>Follow</h2><ul><li><a href="{GOOGLE_REVIEWS}" target="_blank" rel="noopener">Google reviews ↗</a></li><li><a href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram ↗</a></li><li><a href="{FACEBOOK}" target="_blank" rel="noopener">Facebook ↗</a></li><li><a href="{LINKEDIN}" target="_blank" rel="noopener">LinkedIn ↗</a></li><li><a href="{YOUTUBE}" target="_blank" rel="noopener">YouTube ↗</a></li><li><a href="/events">Upcoming events</a></li></ul></div>
  </div>
  <div class="footer-base"><span>© {datetime.date.today().year} HD Events · Corporate audio visual hire · South Wales, London &amp; nationwide</span><span class="footer-links"><a href="/privacy">Privacy &amp; cookies</a><a href="https://hq.hd-events.co.uk/">Staff &amp; crew login</a><a href="#">Back to top ↑</a></span></div>
</footer>'''


WHATSAPP_BUTTON = f'<a class="wa-fixed" href="{WHATSAPP}" aria-label="Message HD Events on WhatsApp" target="_blank" rel="noopener"><svg viewBox="0 0 32 32" aria-hidden="true"><path fill="none" stroke="white" stroke-width="2" d="M5 22a12 12 0 1 1 5 5l-7 2z"/><path fill="white" d="M11 9c-2 0-3 2-2 5 2 5 5 8 10 9 2 0 4-1 4-4l-4-2-2 2c-2-1-4-3-5-5l1-2-1-3z"/></svg><span>Message us</span></a>'
ENQ_TYPES = ['Corporate / conference', 'Awards or gala dinner', 'Live music / entertainment', 'Festival / outdoor', 'Dry hire', 'Digital lectern', 'AV delivery', 'AV installation', 'PA repair', 'Other']


def enquiry_form(label="Enquiry form"):
    opts = "".join(f"<option>{e(t)}</option>" for t in ENQ_TYPES)
    return f'''<form class="dq-form enq-form" action="{ENQUIRY_URL}" method="post" aria-label="{label}" novalidate>
  <div class="dq-step"><label class="dq-f"><span>Your name <em>*</em></span><input name="name" required maxlength="80" autocomplete="name"></label><label class="dq-f"><span>Email <em>*</em></span><input name="email" type="email" required maxlength="254" autocomplete="email"></label>
  <label class="dq-f"><span>Phone</span><input name="phone" type="tel" maxlength="30" autocomplete="tel"></label><label class="dq-f"><span>Company or organisation</span><input name="company" maxlength="120" autocomplete="organization"></label>
  <label class="dq-f"><span>What is it for?</span><select name="type">{opts}</select></label><label class="dq-f"><span>Event date</span><input name="date" type="date"></label>
  <label class="dq-f"><span>Venue or town</span><input name="venue" maxlength="160"></label><label class="dq-f"><span>Number of guests</span><input name="guests" inputmode="numeric" maxlength="20"></label>
  <label class="dq-f wide"><span>Tell us about your event <em>*</em></span><textarea name="message" required rows="4" maxlength="3000" placeholder="Times, what's happening on the day, and what you need: speeches, music, screens, lecterns, lighting, crew"></textarea></label>
  <label class="enq-hp" aria-hidden="true">Leave this empty<input name="website" tabindex="-1" autocomplete="off"></label></div>
  <div class="dq-send"><button class="button solid" type="submit">Send enquiry <span>→</span></button><p class="hint enq-status" role="status" aria-live="polite">We reply by email, usually the same day. Fields marked * are needed.</p></div>
</form>'''


DIALOG = f'<dialog id="enquiry"><div class="dialog-head"><h2>Tell us about your event.</h2><button id="close-enquiry" aria-label="Close enquiry form">×</button></div><p>Share the date, venue and what you need, and we will reply with recommendations and a quote.</p>{enquiry_form()}<div class="dialog-contact"><a href="{WHATSAPP}" target="_blank" rel="noopener">WhatsApp us: {PHONE} ↗</a><a href="tel:{PHONE_LINK}">Call {PHONE}</a><a href="mailto:{EMAIL}">Email {EMAIL} ↗</a></div></dialog>'
LX_SUMMARY = '<section id="lxBuildSummary" hidden><label for="lxSpec">Your lectern build</label><textarea id="lxSpec" readonly rows="5" style="width:100%"></textarea><p>This build is sent with your enquiry. Add the date, venue and whether you want to buy or hire below.</p></section>'
# Google tag (GTM-T49KV83L, owned by hello@hd-events.co.uk). Everything is denied until the visitor accepts
# the cookie banner; contact.js then loads the tag. Nothing from Google loads before consent.
GOOGLE_TAG = '''<!-- Google tag: consent first, loaded by contact.js only after the visitor accepts -->
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('consent', 'default', {ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'denied'});
</script>'''
HEAD_COMMON = '''<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
''' + GOOGLE_TAG + '''
<meta name="theme-color" content="#050609">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">'''


def social(title, desc, page_url, image):
    return f'''<link rel="canonical" href="{page_url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="HD Events">
<meta property="og:locale" content="en_GB">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{page_url}">
<meta property="og:image" content="{SITE}/assets/{image or 'live-audience.jpg'}">
<meta name="twitter:card" content="summary_large_image">'''


def faq_html(faqs):
    items = "".join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faqs)
    return f'<div class="faq-list">{items}</div>'


def packages_block():
    """Reuse the package cards from the home page so prices stay in one place."""
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    m = re.search(r'<div class="package-grid">.*?\n    </div>\n', src, re.S)
    return m.group(0) if m else ""


def money(n):
    return f"£{n:,.0f}"


def lectern_section():
    """The 30-second video and the photo showcase (the configurator is lectern_config)."""
    L = LECTERN
    show = "".join(f'<figure><img src="/assets/{img}" alt="{e(cap)}" loading="lazy"><figcaption>{e(cap)}</figcaption></figure>' for img, cap in L["showcase"])
    showcase = f'<section class="lx-show" aria-labelledby="show-title"><div class="section-intro"><p class="eyebrow"><i></i> SEE IT IN ACTION</p><h2 id="show-title">Built for the<br>moments that matter.</h2></div><div class="lx-show-row">{show}</div></section>'
    video = """<section class="lx-video" aria-labelledby="video-title"><div class="lx-video-frame"><video src="/assets/lectern-advert.mp4" poster="/assets/lectern-advert-poster.jpg" autoplay muted loop playsinline preload="metadata" aria-label="30-second video: HD Events digital lecterns for hire and custom builds"></video></div><div class="lx-video-copy"><p class="eyebrow"><i></i> 30 SECONDS</p><h2 id="video-title">See it<br><span>centre stage.</span></h2><p>Your logo, sponsors or speaker names on a full-height portrait screen, in front of every camera in the room. Hire one for an awards night or conference, or have one built for your venue.</p><div class="hero-actions"><a class="button driver" href="#build">Build &amp; price yours <span>→</span></a><a class="button" href="#hire">Hire one <span>↗</span></a></div></div></section>"""
    return video + showcase


def lectern_config():
    L = LECTERN
    inc = "".join(f"<li>{e(x)}</li>" for x in L["included"])
    def opt(u, n, d, pr, mon):
        return (f'<label class="opt"><input type="checkbox" value="{u}" data-price="{"" if pr is None else pr}" data-name="{e(n)}"{" data-monitor" if mon else ""}>'
                f'<span class="opt-box"><b>{e(n)}</b><span>{e(d)}</span></span><span class="opt-price">{"+ " + money(pr) if pr is not None else "Price on request"}</span></label>')
    order = ["Speaker screen (choose one)", "Microphones", "Finish & branding", "Built-in extras", "Protection & transport"]
    groups = sorted({g for *_, g in L["upgrades"]}, key=lambda g: order.index(g) if g in order else 99)
    rows = "\n".join(f'<fieldset class="opt-group"><legend>{e(g)}</legend>' + "".join(opt(*x[:5]) for x in L["upgrades"] if x[5] == g) + '</fieldset>' for g in groups)
    table = "".join(f'<tr><td>{e(n)}</td><td>{e(d)}</td><td>{money(pr) if pr is not None else "On request"}</td></tr>' for u, n, d, pr, mon, g in L["upgrades"])
    lead = f'<li><b>Lead time</b>{e(L["lead_time"])}</li>' if L["lead_time"] else ""
    return f'''<section class="lx" id="build" aria-labelledby="build-title">
    <div class="section-intro"><p class="eyebrow"><i></i> LECTERN CONFIGURATOR · BUY OR CUSTOM BUILD</p><h2 id="build-title">Build &amp; price<br><span>your lectern.</span></h2>
    <p>Start with our standard digital lectern, add the upgrades you need, and send us your specification. We will confirm a fixed price and build date.</p></div>
    <div class="lx-grid">
      <div class="lx-base"><p class="eyebrow">STANDARD BUILD</p><h3>{e(L["base_name"])}</h3><p class="lx-from">From <b>{money(L["base_price"])}</b> <small>ex VAT</small></p>
        <ul class="lx-inc">{inc}</ul>
        <ul class="lx-facts"><li><b>Buy</b>Built to order, delivered and installed UK-wide</li><li><b>Hire</b>{e(L["hire_note"])}</li>{lead}</ul></div>
      <form class="lx-config" aria-label="Choose upgrades">
        <p class="eyebrow">ADD UPGRADES <small>Tick what you need. The total updates as you go.</small></p>{rows}
        <div class="lx-total" id="lxSend" aria-live="polite"><div><span>Your build from</span><b id="lxTotal" class="lx-total-figure">{money(L["base_price"])}</b><small id="lxNote">ex VAT</small></div>
          <div class="hero-actions"><button class="button solid" id="lxEnquire" type="button">Enquire about this build</button><a class="button" id="lxWhatsApp" href="{WHATSAPP}" target="_blank" rel="noopener">Send spec on WhatsApp <span>↗</span></a><a class="button" id="lxEmail" href="mailto:{EMAIL}">Email my spec <span>↗</span></a></div>
          <p class="hint">No commitment. We reply with a fixed quote and build date.</p></div>
      </form>
    </div>
    <div class="lx-mini" id="lxMini" hidden><span><small id="lxMiniCount">Standard build</small><b id="lxMiniTotal">{money(L["base_price"])}</b></span><a class="button solid small" href="#lxSend">Send my build <span>↓</span></a></div>
    <div class="lx-table-wrap" id="prices"><h3>Price list</h3><table class="lx-table"><thead><tr><th>Item</th><th>What it does</th><th>Price</th></tr></thead>
      <tbody><tr><td><b>{e(L["base_name"])}</b></td><td>Standard build, as above</td><td><b>{money(L["base_price"])}</b></td></tr>{table}
      <tr><td><b>Hire</b></td><td>Per day, on its own or with a full AV package</td><td><b>{money(L["hire_price"])}/day</b> + delivery</td></tr></tbody></table><p class="hint">All prices exclude VAT and delivery. Final price confirmed on quote.</p></div>
    <script type="application/json" id="lxData">{json.dumps({"base": L["base_price"], "name": L["base_name"]})}</script>
  </section>'''


def buy_or_hire():
    L = LECTERN
    hire_msg = "Hi HD Events, I would like to hire a digital lectern.\n\nEvent date:\nVenue / town:\nHow many lecterns:\nAnything else (mics, screens, sound):"
    from urllib.parse import quote
    return f'''<section class="choose" id="hire" aria-labelledby="choose-title">
    <div class="section-intro"><p class="eyebrow"><i></i> HIRE, BUY OR CUSTOM BUILD</p><h2 id="choose-title">Three ways to get one.</h2></div>
    <div class="choose-grid">
      <article class="choose-card"><p class="eyebrow">HIRE</p><h3>For a single event</h3><p class="choose-price">From <b>{money(L["hire_price"])}</b><small>/day + delivery</small></p>
        <p>For a conference, awards night, AGM or launch, anywhere in the UK including London. Hire a lectern on its own, or with sound, microphones and screens from our <a class="in-text" href="/corporate-av-hire">corporate AV hire</a>.</p>
        <a class="button solid" href="{WHATSAPP}?text={quote(hire_msg)}" target="_blank" rel="noopener">Check hire availability <span>↗</span></a> <a class="text-link" href="mailto:{EMAIL}?subject={quote("Digital lectern hire")}&amp;body={quote(hire_msg)}">Email a hire enquiry</a></article>
      <article class="choose-card"><p class="eyebrow">BUY</p><h3>Our standard build</h3><p class="choose-price">From <b>{money(L["base_price"])}</b> <small>ex VAT</small></p>
        <p>For venues that host speakers often: conference centres, hotels, universities, councils and offices. A full-height front display in a stage-ready black cabinet, built to order in the UK and delivered UK-wide.</p>
        <a class="button solid" href="#build">Price the standard build <span>↓</span></a> <a class="text-link" href="#prices">See the full price list</a></article>
      <article class="choose-card"><p class="eyebrow">CUSTOM BUILD</p><h3>Branded to your spec</h3><p class="choose-price">Options from <b>{money(min(x[3] for x in L["upgrades"] if x[3]))}</b> <small>ex VAT</small></p>
        <p>Add custom branding, a comfort or touch monitor, microphone inputs and goosenecks, a flight case, or a brushed steel finish. Tick what you need in the configurator and the price updates as you go.</p>
        <a class="button solid" href="#build">Open the configurator <span>↓</span></a> <a class="text-link" href="/digital-lectern-guide">Read the buyer's guide</a></article>
    </div>
  </section>'''


def facts_strip(facts):
    return '<section class="facts" aria-label="At a glance"><ul>' + "".join(f"<li><b>{e(a)}</b><span>{e(b)}</span></li>" for a, b in facts) + "</ul></section>"


def delivery_quote():
    return f'''<section class="dq" id="book" aria-labelledby="dq-title">
    <div class="dq-wrap">
      <div class="dq-side"><p class="eyebrow"><i></i> BOOK A DRIVER</p><h2 id="dq-title">Tell us the run.<br><span>We’ll confirm a price.</span></h2>
        <p>Send us the details and we’ll come back with a fixed price. Delivery starts from £85 each way.</p>
        <ul class="dq-points"><li>An AV technician, not just a driver</li><li>Set up, crew and same-night collection if you need it</li><li>Nothing is booked until you agree the price</li></ul>
        <p class="dq-alt">Prefer to talk? <a href="tel:{PHONE_LINK}">Call {PHONE}</a></p></div>
      <form class="dq-form" id="dqForm" aria-label="Book a driver" novalidate>
        <fieldset class="dq-step"><legend><b>1</b> Your details</legend>
          <label class="dq-f"><span>Company <em>*</em></span><input name="company" required autocomplete="organization"></label><label class="dq-f"><span>Your name <em>*</em></span><input name="name" required autocomplete="name"></label><label class="dq-f"><span>Phone <em>*</em></span><input name="phone" required type="tel" autocomplete="tel"></label><label class="dq-f"><span>Email <em>*</em></span><input name="email" required type="email" autocomplete="email"></label></fieldset>
        <fieldset class="dq-step"><legend><b>2</b> The run</legend>
          <label class="dq-f"><span>Collection address <em>*</em></span><textarea name="from" rows="2" required placeholder="Address and postcode"></textarea></label><label class="dq-f"><span>Drop-off address <em>*</em></span><textarea name="to" rows="2" required placeholder="Venue and postcode"></textarea></label><label class="dq-f"><span>Date <em>*</em></span><input name="date" required type="date"></label><label class="dq-f"><span>Delivery time</span><input name="time" placeholder="e.g. on site by 2pm"></label>
          <label class="dq-f"><span>Collect back</span><select name="collect"><option>Same night, after the event</option><option>Next day</option><option>Another date</option><option>Delivery only</option></select></label>
          <label class="dq-f"><span>Extra stops</span><select name="stops"><option value="0">None</option><option value="1">1 extra stop</option><option value="2">2 extra stops</option><option value="3">3 or more</option></select></label></fieldset>
        <fieldset class="dq-step"><legend><b>3</b> Equipment and requirements</legend>
          <label class="dq-f wide"><span>What equipment is being moved? <em>*</em></span><textarea name="load" rows="2" required placeholder="e.g. 2 speakers, 2 subs, a desk in a case, 6 cable cases"></textarea></label>
          <div class="dq-chips wide" role="group" aria-label="What do you need from us?"><label><input type="checkbox" name="setup"><span>Set up &amp; test</span></label><label><input type="checkbox" name="crew"><span>Stay on as crew</span></label><label><input type="checkbox" name="other"><span>Another hire company</span></label><label><input type="checkbox" name="handball"><span>Extra hands to load</span></label></div>
          <label class="dq-f wide"><span>Anything else?</span><textarea name="needs" rows="2" placeholder="Access, parking, loading times, stairs or lifts, site contact"></textarea></label></fieldset>
        <div class="dq-send"><a class="button wa" id="dqWhatsApp" href="{WHATSAPP}" target="_blank" rel="noopener">Send on WhatsApp <span>↗</span></a><a class="button" id="dqEmail" href="mailto:{EMAIL}">Send by email <span>↗</span></a>
          <p class="hint" id="dqHint">Fields marked * are needed for a price.</p></div>
      </form>
    </div>
  </section>'''


DEFAULT_STEPS = [
    ("Share your brief", "Venue, date, running order, audience size and anything you already have in place."),
    ("We design the setup", "The right equipment for your venue, with a clear, itemised quote."),
    ("We deliver and operate", "On site before your guests, a technician throughout where needed, and a clean, discreet derig."),
]


def hero_actions(p):
    acts = p.get("hero_actions")
    if not acts:
        return f'<a class="button solid" href="{QUOTE}" data-enquiry>Request a quote <span>↗</span></a><a class="button" href="{WHATSAPP}" target="_blank" rel="noopener">WhatsApp us <span>↗</span></a>'
    out = []
    for i, (label, href, arrow) in enumerate(acts):
        ext = href == "WHATSAPP"
        if href == "QUOTE":
            out.append(f'<a class="button{" solid" if i == 0 else ""}" href="{QUOTE}" data-enquiry>{label} <span>{arrow}</span></a>')
            continue
        out.append(f'<a class="button{" solid" if i == 0 else ""}" href="{WHATSAPP if ext else href}"{" target=\"_blank\" rel=\"noopener\"" if ext else ""}>{label} <span>{arrow}</span></a>')
    return "".join(out)


BESPOKE_DEFAULT = ("Need something bespoke?", "Every event is different. If what you need isn't listed here, tell us what you're planning and we'll put together a bespoke sound, lighting and video specification around your venue, audience and budget.")
BESPOKE_SKIP = {"digital-lecterns", "digital-lectern-guide", "pa-repairs", "av-delivery-collection", "event-planning"}


def bespoke_block(p, slug):
    """A nudge to get in touch for anything not listed: industry-standard kit, designed to the brief."""
    if slug in BESPOKE_SKIP and not p.get("bespoke"):
        return ""
    title, text = p.get("bespoke") or BESPOKE_DEFAULT
    return f'''<section class="bespoke" aria-labelledby="bespoke-title"><div><p class="eyebrow"><i></i> BESPOKE SYSTEMS</p><h2 id="bespoke-title">{e(title)}</h2><p>{e(text)}</p></div>
    <div class="bespoke-actions"><a class="button solid" href="{QUOTE}" data-enquiry>Discuss your requirements <span>↗</span></a><a class="button" href="{WHATSAPP}" target="_blank" rel="noopener">WhatsApp us <span>↗</span></a></div></section>'''


def lectern_promo(img):
    """Cross-link from event pages to digital lectern hire and builds."""
    L = LECTERN
    return f'''<section class="bespoke lectern-promo" aria-labelledby="lp-title"><div><p class="eyebrow"><i></i> DIGITAL LECTERN HIRE</p><h2 id="lp-title">Put your brand on the lectern.</h2>
    <p>Hire one of our <a class="in-text" href="/digital-lecterns">digital lecterns</a> from {money(L["hire_price"])} a day plus delivery, with your logo, sponsors or speaker names on a full-height screen, on its own or with your AV. Running a venue? Buy one built to order from {money(L["base_price"])} ex VAT, or read our <a class="in-text" href="/digital-lectern-guide">digital lectern buyer's guide</a>.</p></div>
    <div class="bespoke-actions"><a class="button solid" href="/digital-lecterns#hire">Digital lectern hire <span>→</span></a><a class="button" href="/digital-lecterns#build">Build &amp; price one <span>→</span></a></div></section>'''


# ---------- Service page ----------
def service_page(slug, p):
    page_url = url(slug)
    services = "".join(f'<article class="svc-card"><h3>{e(t)}</h3><p>{e(d)}</p></article>' for t, d in p["services"])
    chips = "".join(f"<li>{e(x)}</li>" for x in p["events"])
    gallery = "".join(f'<figure><img src="/assets/{img}" alt="{e(alt)}" loading="lazy"></figure>' for img, alt in p["gallery"])
    related = "".join(f'<a href="/{r}"><b>{e(PAGES[r]["short"])}</b><span>{e(PAGES[r]["description"][:90].rsplit(" ", 1)[0])}… ↗</span></a>' for r in p["related"])
    brands = "".join(f"<li>{e(b.upper()).replace('SE ELECTRONICS', 'sE ELECTRONICS')}</li>" for b in BRANDS)
    breadcrumb_label = re.sub("<[^>]+>", " ", p["h1"]).split()[0]
    crumb_name = p["short"]
    packages = ""
    if p.get("packages"):
        packages = f'''<section class="packages" id="packages" aria-labelledby="packages-title">
    <div class="section-intro"><p class="eyebrow"><i></i> CORPORATE PACKAGES</p><h2 id="packages-title">Packages built<br>around your event.</h2>
    <p>Each package is a starting point, tailored to your venue, audience and running order.</p></div>
    {packages_block()}  </section>'''
    lectern_cta = lectern_section() if p.get("lectern") else ""

    # Structured data
    offers = None
    if "£" in p["price"]:
        price = str(min(int(x.replace(",", "")) for x in re.findall(r"£([\d,]+)", p["price"])))
        offers = {"@type": "AggregateOffer", "priceCurrency": "GBP", "lowPrice": price, "offerCount": 1, "availability": "https://schema.org/InStock"}
    graph = [
        {"@type": "WebPage", "@id": page_url + "#webpage", "url": page_url, "name": p["title"], "description": p["description"],
         "isPartOf": {"@id": SITE + "/#website"}, "about": {"@id": page_url + "#service"}, "primaryImageOfPage": SITE + "/assets/" + p["hero"],
         "dateModified": TODAY, "inLanguage": "en-GB"},
        {"@type": "Service", "@id": page_url + "#service", "name": crumb_name, "serviceType": p["service_type"], "description": p["description"],
         "provider": {"@id": ORG_ID}, "areaServed": {"@type": "AdministrativeArea" if p["area"] == "South Wales" else "City", "name": p["area"]} if p.get("area") else ORG["areaServed"], "url": page_url,
         "hasOfferCatalog": {"@type": "OfferCatalog", "name": p["services_title"],
                             "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": t, "description": d}} for t, d in p["services"]]},
         **({"offers": offers} if offers else {})},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": crumb_name, "item": page_url}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faqs"]]},
        ORG,
    ]
    if p.get("article"):
        graph.append({"@type": "Article", "@id": page_url + "#article", "headline": p["title"].split(" | ")[0], "description": p["description"],
                      "image": [SITE + "/assets/" + p["hero"]] + [SITE + "/assets/" + g for g, _ in p["gallery"]],
                      "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID}, "dateModified": TODAY, "inLanguage": "en-GB",
                      "mainEntityOfPage": {"@id": page_url + "#webpage"}, "about": "Digital lecterns"})
    if p.get("lectern"):
        L = LECTERN
        no_vat = {"@type": "PriceSpecification", "priceCurrency": "GBP", "valueAddedTaxIncluded": False}
        graph.append({"@type": "Product", "@id": page_url + "#product", "name": L["base_name"], "brand": {"@type": "Brand", "name": "HD Events"},
                      "manufacturer": {"@id": ORG_ID}, "image": [SITE + "/assets/" + img for img, _ in L["showcase"][:4]],
                      "subjectOf": {"@type": "VideoObject", "name": "HD Events digital lecterns", "description": "30-second look at HD Events digital lecterns for hire and custom builds.", "contentUrl": SITE + "/assets/lectern-advert.mp4", "thumbnailUrl": SITE + "/assets/lectern-advert-poster.jpg", "uploadDate": "2026-12-03", "duration": "PT30S"},
                      "description": "Digital lectern with a full-height front display, built to order in the UK by HD Events. Options include custom branding, a comfort or multi-touch presenter monitor, microphone inputs, gooseneck microphones, a padded or flight case, and Kramer CAT6 signal converters. Also available to hire.",
                      "category": "Lecterns", "countryOfOrigin": {"@type": "Country", "name": "United Kingdom"},
                      "additionalProperty": [{"@type": "PropertyValue", "name": "Included", "value": x} for x in L["included"]],
                      "offers": {"@type": "Offer", "url": page_url + "#build", "priceCurrency": "GBP", "price": L["base_price"],
                                 "priceSpecification": {**no_vat, "price": L["base_price"]}, "itemCondition": "https://schema.org/NewCondition",
                                 "availability": "https://schema.org/MadeToOrder", "seller": {"@id": ORG_ID},
                                 "areaServed": {"@type": "Country", "name": "United Kingdom"}}})
        graph.append({"@type": "Service", "@id": page_url + "#hire", "name": "Digital lectern hire", "serviceType": "Digital lectern hire",
                      "description": L["hire_note"], "provider": {"@id": ORG_ID}, "areaServed": ORG["areaServed"], "url": page_url + "#hire",
                      "offers": {"@type": "Offer", "priceCurrency": "GBP", "price": L["hire_price"], "url": page_url + "#hire",
                                 "priceSpecification": {"@type": "UnitPriceSpecification", "price": L["hire_price"], "priceCurrency": "GBP", "unitCode": "DAY", "unitText": "per day", "valueAddedTaxIncluded": False},
                                 "seller": {"@id": ORG_ID}}})

    return f'''<!doctype html>
<html lang="en-GB">
<head>
{HEAD_COMMON}
<title>{e(p["title"])}</title>
<meta name="description" content="{e(p["description"])}">
{social(p["title"], p["description"], page_url, p["hero"])}
<link rel="stylesheet" href="/style.css">
<link rel="stylesheet" href="/home.css">
<link rel="stylesheet" href="/site.css">
{jsonld({"@context": "https://schema.org", "@graph": graph})}
</head>
<body class="home page">
<a class="skip" href="#main">Skip to content</a>
{header(p["nav"])}
{WHATSAPP_BUTTON}
<main id="main">
  <section class="page-hero" aria-labelledby="page-title">
    <div class="hero-media" aria-hidden="true"><img src="/assets/{p["hero"]}" alt=""></div>
    <div class="hero-inner">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">/</span> <span aria-current="page">{e(crumb_name)}</span></nav>
      <p class="eyebrow"><i></i> {e(p["eyebrow"])}</p>
      <h1 id="page-title">{p["h1"]}</h1>
      <p class="hero-sub">{e(p["lead"])}</p>
      <div class="hero-actions">{hero_actions(p)}</div>
      <p class="hero-price">{p["price"]} · South Wales, London &amp; nationwide</p>
    </div>
  </section>

  {facts_strip(p["facts"]) if p.get("facts") else f'<section class="brands slim" aria-label="Brands we supply"><ul class="brand-row">{brands}</ul></section>'}

  <section class="page-intro">
    <h2>{e(p["intro_title"])}</h2>
    <div>{"".join(f"<p>{e(x)}</p>" for x in p["intro"])}</div>
  </section>
  {buy_or_hire() + lectern_config() if p.get("lectern") else ""}

  <section class="svc" aria-labelledby="svc-title">
    <div class="section-intro"><p class="eyebrow"><i></i> {"OPTIONS" if p.get("lectern") else "SERVICES"}</p><h2 id="svc-title">{e(p["services_title"])}</h2></div>
    <div class="svc-grid">{services}</div>
    <ul class="event-types" aria-label="Typical events">{chips}</ul>
  </section>
  {bespoke_block(p, slug)}
  {lectern_promo(p["lectern_promo"]) if p.get("lectern_promo") else ""}

  <div class="ribbon-divider" data-ribbon="0" aria-hidden="true"><canvas></canvas></div>

  {f'<section class="page-gallery" aria-label="Photos from our events"><div class="gallery-row n{len(p["gallery"])}">{gallery}</div></section>' if p["gallery"] else ""}
  {featured_cases(p["cases_title"], p.get("cases")) if p.get("cases_title") else ""}

  {packages}
  {lectern_cta}
  {delivery_quote() if p.get("delivery_quote") else ""}

  <section class="steps" aria-labelledby="steps-title">
    <div class="section-intro"><p class="eyebrow"><i></i> HOW IT WORKS</p><h2 id="steps-title">From first brief<br>to final applause.</h2></div>
    <ol>{"".join(f"<li><b>{e(t)}</b>{e(d)}</li>" for t, d in p.get("steps", DEFAULT_STEPS))}</ol>
  </section>

  <section class="faq" aria-labelledby="faq-title">
    <div class="section-intro"><p class="eyebrow"><i></i> FREQUENTLY ASKED QUESTIONS</p><h2 id="faq-title">Questions, answered.</h2></div>
    {faq_html(p["faqs"])}
  </section>

  <section class="more-services" aria-labelledby="related-title">
    <div class="section-intro"><p class="eyebrow"><i></i> RELATED SERVICES</p><h2 id="related-title">You may also need.</h2></div>
    <div class="service-cards">{related}</div>
  </section>

  <section class="closing" id="contact">
    <div class="sound-ribbon" data-ribbon="3" aria-hidden="true"><canvas></canvas></div>
    <div class="eyebrow"><i></i> START YOUR EVENT</div>
    <h2>Let’s plan<br><span>your next event.</span></h2>
    <div class="closing-bottom"><p>Share the date, venue and format.<br>We’ll recommend the right setup and send a detailed quote.</p>
      <a class="button solid" href="{QUOTE}" data-enquiry>Request a quote <span>↗</span></a></div>
    <div class="contact-options"><a class="button whatsapp" href="{WHATSAPP}" target="_blank" rel="noopener">WhatsApp us <span>↗</span></a><a class="phone" href="tel:{PHONE_LINK}">{PHONE}</a><a href="mailto:{EMAIL}">{EMAIL} ↗</a></div>
  </section>
</main>
{footer()}
{DIALOG.replace('<form class="dq-form enq-form"', LX_SUMMARY + '<form class="dq-form enq-form"', 1) if p.get("lectern") else DIALOG}
<script src="/contact.js"></script>
<script src="/nav.js"></script>
<script src="/home.js"></script>
<script src="/ribbons.js"></script>
{'<script src="/lectern.js"></script>' if p.get("lectern") else ""}{'<script src="/delivery.js"></script>' if p.get("delivery_quote") else ""}
</body>
</html>
'''


# ---------- Events page ----------
CONTACT_PAGE = dict(
    title="Contact HD Events | AV Hire in Neath, South Wales & UK",
    description="Contact HD Events in Neath for AV hire, technicians, digital lecterns and installations across South Wales, London and the UK. Call, WhatsApp or email us.",
    faqs=[
        ("What should I include in an enquiry?", "The date and times, the venue, roughly how many guests, and what is happening on the day (speeches, a band, a presentation, an awards ceremony). If you have a running order or a venue tech spec, send that too."),
        ("How quickly will you reply?", "We reply as quickly as we can. WhatsApp is the fastest way to reach us, and you can send photos, plans or a voice note."),
        ("Do you cover my area?", "Yes. We're based in Neath and cover all of South Wales, including Swansea, Port Talbot, Bridgend, Llanelli and Cardiff. We also work in London and travel to events across the UK."),
        ("Can I see a digital lectern before I buy?", "Get in touch and we can send photos and videos of our lecterns in use, or talk about seeing one in person."),
    ],
)

EVENTS_PAGE = dict(
    title="Upcoming Events & Tickets | HD Events",
    description="Events hosted by HD Events: dates, venues and tickets for our upcoming live music, festival and community events in South Wales and beyond.",
    hero="festival-stage-night.jpg",
)


def _when(ev):
    start = datetime.datetime.fromisoformat(ev["start"])
    end = datetime.datetime.fromisoformat(ev["end"]) if ev.get("end") else start.replace(hour=23, minute=59)
    return start, end


def _nice_time(t):
    h, m = t.hour % 12 or 12, t.minute
    return f"{h}{':%02d' % m if m else ''}{'am' if t.hour < 12 else 'pm'}"


def _nice_dates(start, end):
    day = lambda d: d.strftime("%a ") + str(d.day) + d.strftime(" %B %Y")
    if end.date() != start.date():
        return f"{start.strftime('%a ')}{start.day} – {day(end)}"
    has_time = (start.hour, start.minute) != (0, 0)
    return day(start) + (" · " + _nice_time(start) if has_time else "")


def ribbon(status):
    """Diagonal banner across an event image: red for sold out or cancelled, amber for anything else."""
    return f'<span class="ev-ribbon{" red" if status in ("sold out", "cancelled") else ""}">{e(status.capitalize())}</span>' if status else ""


def alt_date(ev):
    return f'<a class="button solid" href="/events/{ev["alt"][0]}">{e(ev["alt"][1])} <span>→</span></a>' if ev.get("alt") else ""


def event_card(ev):
    start, end = _when(ev)
    status = (ev.get("status") or "").lower()
    where = ", ".join(x for x in (ev.get("venue"), ev.get("town")) if x)
    poster = (f'<img src="/assets/{e(ev["poster"])}" alt="Poster for {e(ev["title"])}" loading="lazy">' if ev.get("poster")
              else f'<div class="ev-noposter" aria-hidden="true"><span>{e(ev["title"])}</span></div>')
    tag = ribbon(status)
    if status == "cancelled":
        cta = '<span class="button ev-off" aria-disabled="true">Cancelled</span>'
    elif status == "sold out":
        cta = '<span class="button ev-off" aria-disabled="true">Sold out</span>' + alt_date(ev)
    elif ev.get("tickets"):
        cta = f'<a class="button solid ev-tickets" href="{e(ev["tickets"])}" target="_blank" rel="noopener">Buy tickets <span>↗</span></a>'
    else:
        cta = '<span class="button ev-off" aria-disabled="true">Tickets coming soon</span>'
    price = f'<span class="ev-price">{e(ev["price"])}</span>' if ev.get("price") else ""
    page = f"/events/{ev['slug']}" if ev.get("slug") else ""
    if page:
        poster = f'<a href="{page}" aria-label="{e(ev["title"])}: event details">{poster}</a>'
        cta += f'<a class="button ev-more" href="{page}">More info <span>→</span></a>'
    title = f'<a href="{page}">{e(ev["title"])}</a>' if page else e(ev["title"])
    return f'''<article class="ev-card" data-start="{start.isoformat()}" data-end="{end.isoformat()}">
      <figure class="ev-poster">{poster}{tag}</figure>
      <div class="ev-body">
        <p class="ev-date"><time datetime="{start.isoformat()}">{_nice_dates(start, end)}</time></p>
        <h3>{title}</h3>
        {f'<p class="ev-where">{e(where)}</p>' if where else ""}
        <p class="ev-desc">{e(ev.get("description", ""))}</p>
        <div class="ev-cta">{cta}{price}</div>
      </div>
    </article>'''


def event_jsonld(ev):
    start, end = _when(ev)
    status = (ev.get("status") or "").lower()
    place = {"@type": "Place", "name": ev.get("venue") or ev.get("town") or "", "address": ev.get("address") or ", ".join(x for x in (ev.get("venue"), ev.get("town")) if x)}
    out = {"@type": "Event", "name": ev["title"], "startDate": ev["start"] if len(ev["start"]) == 10 else start.isoformat(), "endDate": ev["start"] if len(ev["start"]) == 10 and not ev.get("end") else end.isoformat(),
           "eventStatus": "https://schema.org/EventCancelled" if status == "cancelled" else "https://schema.org/EventScheduled",
           "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "location": place,
           "description": ev.get("description", ""), "organizer": {"@type": "Organization", "name": ev["organiser"][0], "url": ev["organiser"][1]} if ev.get("organiser") else {"@type": "Organization", "@id": ORG_ID, "name": "HD Events", "url": SITE + "/"}}
    images = []
    for key in ("poster", "banner", "image"):
        if ev.get(key) and ev[key] not in images:
            images.append(ev[key])
    if images:
        out["image"] = [SITE + "/assets/" + x for x in images]
    if ev.get("slug"):
        out["url"] = SITE + "/events/" + ev["slug"]
    if ev.get("lineup"):
        out["performer"] = [{"@type": "PerformingGroup" if "band" in what.lower() else "Person", "name": name} for name, what in ev["lineup"]]
    if ev.get("doors"):
        m = re.match(r"(\d{1,2})(?:[.:](\d\d))?\s*(am|pm)", ev["doors"].lower())
        if m:
            h = int(m.group(1)) % 12 + (12 if m.group(3) == "pm" else 0)
            out["doorTime"] = start.replace(hour=h, minute=int(m.group(2) or 0)).isoformat()
    if ev.get("tickets"):
        offer = {"@type": "Offer", "url": ev["tickets"], "priceCurrency": "GBP",
                 "availability": "https://schema.org/SoldOut" if status == "sold out" else "https://schema.org/InStock"}
        m = re.search(r"£\s*([\d.,]+)", ev.get("price") or "")
        if m:
            offer["price"] = m.group(1).replace(",", "")
        elif re.search(r"free", ev.get("price") or "", re.I):
            offer["price"] = "0"
        if ev.get("on_sale"):
            offer["validFrom"] = ev["on_sale"] + "T00:00:00+00:00"
        out["offers"] = offer
    return out


def contact_page():
    P = CONTACT_PAGE
    page_url = url("contact")
    graph = [
        {"@type": "ContactPage", "@id": page_url + "#webpage", "url": page_url, "name": P["title"], "description": P["description"],
         "isPartOf": {"@id": SITE + "/#website"}, "about": {"@id": ORG_ID}, "dateModified": TODAY, "inLanguage": "en-GB"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Contact", "item": page_url}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in P["faqs"]]},
        ORG,
    ]
    card = lambda icon, title, text, href, label, extra="": f'''<a class="ct-card" href="{href}"{extra}><span class="ct-icon" aria-hidden="true">{icon}</span><b>{title}</b><span>{text}</span><span class="ct-go">{label}</span></a>'''
    cards = "".join([
        card("💬", "WhatsApp", "The quickest way to reach us. Send photos, plans or a voice note.", WHATSAPP, "Message us ↗", ' target="_blank" rel="noopener"'),
        card("📞", "Call", PHONE, "tel:" + PHONE_LINK, "Call now →"),
        card("✉️", "Email", EMAIL, "mailto:" + EMAIL, "Send an email →"),
        card("📝", "Request a quote", "Tell us the date, venue and what you need, and we'll send an itemised quote.", "#enquire", "Fill in the form ↓"),
        card("🚐", "Book a driver", "AV delivery and collection by technicians, from £85 each way.", "/av-delivery-collection#book", "Book a driver →"),
        card("🎤", "Build a digital lectern", "Choose your screen, mic and options and see the price as you go.", "/digital-lecterns#build", "Build and price →"),
    ])
    return f'''<!doctype html>
<html lang="en-GB">
<head>
{HEAD_COMMON}
<title>{e(P["title"])}</title>
<meta name="description" content="{e(P["description"])}">
{social(P["title"], P["description"], page_url, "corporate-setup.jpg")}
<link rel="stylesheet" href="/style.css">
<link rel="stylesheet" href="/home.css">
<link rel="stylesheet" href="/site.css">
{jsonld({"@context": "https://schema.org", "@graph": graph})}
</head>
<body class="home page contact-page">
<a class="skip" href="#main">Skip to content</a>
{header(None)}
{WHATSAPP_BUTTON}
<main id="main">
  <section class="ct-hero" aria-labelledby="page-title">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">/</span> <span aria-current="page">Contact</span></nav>
    <p class="eyebrow"><i></i> CONTACT HD EVENTS</p>
    <h1 id="page-title">Let's talk about <br><span>your event.</span></h1>
    <p class="hero-sub">AV hire, delivery, digital lecterns, installations or something bespoke. Pick whichever way suits you and we'll take it from there.</p>
  </section>
  <section class="ct-grid" aria-label="Ways to contact us">{cards}</section>
  <section class="ct-form" id="enquire" aria-labelledby="enq-title"><div class="dq-wrap"><div class="dq-side"><p class="eyebrow"><i></i> ENQUIRY FORM</p><h2 id="enq-title">Request a <span>quote.</span></h2><p>Tell us the date, the venue and what you need. We reply with a recommended setup and an itemised quote, usually the same day.</p><ul class="dq-points"><li>Clear, itemised quotes</li><li>Our own technicians set up and run it</li><li>Nothing is booked until you accept</li></ul><p class="dq-alt">Prefer to talk? <a href="tel:{PHONE_LINK}">Call {PHONE}</a></p></div>{enquiry_form("Request a quote")}</div></section>
  <section class="ct-tips" aria-labelledby="tips-title">
    <div><p class="eyebrow"><i></i> FOR THE FASTEST QUOTE</p><h2 id="tips-title">Tell us four things.</h2></div>
    <ol><li><b>When</b>The date, and rough times for setup, the event and pack-down.</li><li><b>Where</b>The venue, and anything we should know about access or power.</li><li><b>How many</b>Roughly how many guests, and how many people will speak or perform.</li><li><b>What's happening</b>Speeches, presentations, a band, awards, a festival stage. A running order or venue tech spec helps.</li></ol>
  </section>
  <section class="faq" aria-labelledby="faq-title">
    <div class="section-intro"><p class="eyebrow"><i></i> QUESTIONS</p><h2 id="faq-title">Before you get in touch.</h2></div>
    {faq_html(P["faqs"])}
  </section>
</main>
{footer()}
{DIALOG}
<script src="/contact.js"></script>
<script src="/nav.js"></script>
<script src="/home.js"></script>
</body>
</html>
'''


def event_page(ev):
    """A full page for one event: /events/<slug>."""
    start, end = _when(ev)
    page_url = SITE + "/events/" + ev["slug"]
    status = (ev.get("status") or "").lower()
    where = ", ".join(x for x in (ev.get("venue"), ev.get("town")) if x)
    day = start.strftime("%a %-d %b %Y")
    title = next((t for t in (f"{ev['title']} | {day}, {where}", f"{ev['title']} | {day}, {ev.get('town', '')}", f"{ev['title']} | {ev.get('town', '')} tickets") if len(t) <= 60), ev["title"][:60])
    desc = fit(ev.get("description", ""))
    if status == "cancelled":
        cta = '<span class="button ev-off" aria-disabled="true">Cancelled</span>'
    elif status == "sold out":
        cta = '<span class="button ev-off" aria-disabled="true">Sold out</span>' + alt_date(ev)
    elif ev.get("tickets"):
        cta = f'<a class="button solid ev-buy" href="{e(ev["tickets"])}" target="_blank" rel="noopener">Buy tickets <span>↗</span></a>'
    else:
        cta = '<span class="button ev-off" aria-disabled="true">Tickets coming soon</span>'
    maps = "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(ev.get("address") or where)
    facts = [("Date", start.strftime("%A ") + str(start.day) + start.strftime(" %B %Y")),
             ("Doors", ev["doors"]) if ev.get("doors") else ("Time", _nice_time(start) if len(ev["start"]) > 10 else "To be announced"),
             *([("Starts", _nice_time(start).replace(":", "."))] if ev.get("doors") else []),
             ("Venue", f'{where} · <a href="{e(maps)}" target="_blank" rel="noopener">Map ↗</a>')]
    if ev.get("price"):
        facts.append(("Tickets", e(ev["price"])))
    fact_html = "".join(f'<div><dt>{k}</dt><dd>{v if k == "Venue" else e(v)}</dd></div>' for k, v in facts)
    lineup = "".join(f"<li><b>{e(n)}</b><span>{e(w)}</span></li>" for n, w in ev.get("lineup", []))
    about = "".join(f"<p>{e(x)}</p>" for x in ev.get("about") or [desc])
    graph = [
        {"@type": "WebPage", "@id": page_url + "#webpage", "url": page_url, "name": title, "description": desc,
         "isPartOf": {"@id": SITE + "/#website"}, "dateModified": TODAY, "inLanguage": "en-GB"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Events", "item": url("events")},
            {"@type": "ListItem", "position": 3, "name": ev["title"], "item": page_url}]},
        ORG, event_jsonld(ev),
    ]
    share_text = urllib.parse.quote(f"{ev['title']} · {_nice_dates(start, end).split(' · ')[0]} · {where} {page_url}")
    return f'''<!doctype html>
<html lang="en-GB">
<head>
{HEAD_COMMON}
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{social(title, desc, page_url, ev.get("banner") or ev.get("poster") or ev.get("image"))}
<link rel="stylesheet" href="/style.css">
<link rel="stylesheet" href="/home.css">
<link rel="stylesheet" href="/site.css">
{jsonld({"@context": "https://schema.org", "@graph": graph})}
</head>
<body class="home page event-page">
<a class="skip" href="#main">Skip to content</a>
{header("Events")}
{WHATSAPP_BUTTON}
<main id="main">
  <section class="evp-hero" aria-labelledby="page-title" data-end="{end.isoformat()}">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">/</span> <a href="/events">Events</a> <span aria-hidden="true">/</span> <span aria-current="page">{e(ev["title"])}</span></nav>
    {f'<figure class="evp-banner"><img src="/assets/{e(ev["banner"])}" alt="{e(ev["title"])}: {e(ev.get("subtitle", ""))} at {e(where)}" width="2000" height="1041">{ribbon(status)}</figure>' if ev.get("banner") else ""}
    <div class="evp-head">
      <div><p class="eyebrow"><i></i> {e((ev.get("subtitle") or "Live event").upper())}</p>
        <h1 id="page-title">{e(ev["title"])}</h1>
        <dl class="evp-facts">{fact_html}</dl></div>
      <div class="evp-cta">{cta}<p class="evp-note" hidden>This event has finished. Thank you to everyone who came.</p>
        <div class="evp-share"><span>Share</span><a href="https://wa.me/?text={share_text}" target="_blank" rel="noopener">WhatsApp</a><a href="https://www.facebook.com/sharer/sharer.php?u={urllib.parse.quote(page_url)}" target="_blank" rel="noopener">Facebook</a><button type="button" data-copy="{page_url}">Copy link</button></div></div>
    </div>
  </section>

  <section class="evp-body">
    {f'<figure class="evp-poster"><img src="/assets/{e(ev["poster"])}" alt="Poster for {e(ev["title"])}" loading="lazy" width="1200" height="1500">{ribbon(status)}</figure>' if ev.get("poster") else ""}
    <div class="evp-text">
      <h2>About the event</h2>
      {about}
      {f'<h2>Line-up</h2><ul class="evp-lineup">{lineup}</ul>' if lineup else ""}
      <h2>Getting there</h2>
      <p><b>{e(where)}</b>{" · doors " + e(ev["doors"]) + ", starts " + _nice_time(start).replace(":", ".") if ev.get("doors") else ""}. <a href="{e(maps)}" target="_blank" rel="noopener">Open in Google Maps ↗</a></p>
      <div class="evp-cta bottom">{cta}<a class="button" href="/events">All events <span>→</span></a></div>
    </div>
  </section>
</main>
{footer()}
{DIALOG}
<script>
(() => {{
  const hero = document.querySelector('.evp-hero');
  if (hero && new Date(hero.dataset.end) < new Date()) {{
    document.querySelectorAll('.ev-buy').forEach((b) => b.replaceWith(Object.assign(document.createElement('span'), {{className: 'button ev-off', textContent: 'This event has finished'}})));
    document.querySelector('.evp-note').hidden = false;
  }}
  document.querySelectorAll('[data-copy]').forEach((b) => b.addEventListener('click', () => {{
    const done = () => {{ b.textContent = 'Link copied'; setTimeout(() => (b.textContent = 'Copy link'), 2000); }};
    if (navigator.share) navigator.share({{title: document.title, url: b.dataset.copy}}).catch(() => {{}});
    else navigator.clipboard?.writeText(b.dataset.copy).then(done, () => {{}});
  }}));
}})();
</script>
<script src="/contact.js"></script>
<script src="/nav.js"></script>
<script src="/home.js"></script>
</body>
</html>
'''


def featured_event_banner():
    """A slim "tickets on sale" bar on the home page for events marked feature=True (hidden once they've passed)."""
    out = []
    for ev in sorted((x for x in EVENTS if x.get("feature") and x.get("slug")), key=lambda x: x["start"]):
        start, end = _when(ev)
        if end.date() < datetime.date.today():
            continue
        where = ", ".join(x for x in (ev.get("venue"), ev.get("town")) if x)
        status = (ev.get("status") or "").lower()
        off = status in ("sold out", "cancelled")
        tag = f'<span class="feat-ev-tag{" red" if off else " amber" if status else ""}">{e(status.capitalize() or "On sale now")}</span>'
        out.append(f'''<aside class="feat-ev" data-end="{end.isoformat()}" aria-label="Upcoming event"><a href="/events/{ev["slug"]}" class="feat-ev-link">{tag}<span><b>{e(ev["title"])}</b> · {_nice_dates(start, end).split(" · ")[0]} · {e(where)}</span></a>{f'<a class="feat-ev-btn" href="{e(ev["tickets"])}" target="_blank" rel="noopener">Get tickets ↗</a>' if ev.get("tickets") and not off else ""}</aside>''')
    if not out:
        return ""
    return "<!-- featured-event -->" + "".join(out) + "<script>document.querySelectorAll('.feat-ev').forEach(function(a){if(new Date(a.dataset.end)<new Date())a.remove();});</script><!-- /featured-event -->"


def events_page():
    P = EVENTS_PAGE
    page_url = url("events")
    evs = sorted(EVENTS, key=lambda ev: ev["start"])
    cards = "\n    ".join(event_card(ev) for ev in evs)
    graph = [
        {"@type": "WebPage", "@id": page_url + "#webpage", "url": page_url, "name": P["title"], "description": P["description"],
         "isPartOf": {"@id": SITE + "/#website"}, "dateModified": TODAY, "inLanguage": "en-GB"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Events", "item": page_url}]},
        ORG,
    ] + [event_jsonld(ev) for ev in evs]
    return f'''<!doctype html>
<html lang="en-GB">
<head>
{HEAD_COMMON}
<title>{e(P["title"])}</title>
<meta name="description" content="{e(P["description"])}">
{social(P["title"], P["description"], page_url, P["hero"])}
<link rel="stylesheet" href="/style.css">
<link rel="stylesheet" href="/home.css">
<link rel="stylesheet" href="/site.css">
{jsonld({"@context": "https://schema.org", "@graph": graph})}
</head>
<body class="home page events-page">
<a class="skip" href="#main">Skip to content</a>
{header("Events")}
{WHATSAPP_BUTTON}
<main id="main">
  <section class="page-hero short" aria-labelledby="page-title">
    <div class="hero-media" aria-hidden="true"><img src="/assets/{P["hero"]}" alt=""></div>
    <div class="hero-inner">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">/</span> <span aria-current="page">Events</span></nav>
      <p class="eyebrow"><i></i> EVENTS BY HD EVENTS</p>
      <h1 id="page-title">What’s on.<br><span>Get your tickets.</span></h1>
      <p class="hero-sub">The events we are hosting this year. Choose an event to find out more and buy tickets.</p>
    </div>
  </section>

  <section class="events" aria-labelledby="upcoming-title">
    <div class="section-intro"><p class="eyebrow"><i></i> UPCOMING</p><h2 id="upcoming-title">Upcoming events</h2></div>
    <div class="ev-grid" id="evUpcoming">
    {cards}
    </div>
    <div class="ev-empty" id="evEmpty"{"" if not evs else " hidden"}>
      <h3>New dates coming soon.</h3>
      <p>We announce our events here and on Instagram first.</p>
      <a class="button" href="{INSTAGRAM}" target="_blank" rel="noopener">Follow us on Instagram <span>↗</span></a>
    </div>
  </section>

  <section class="events past" id="evPastWrap" aria-labelledby="past-title" hidden>
    <div class="section-intro"><p class="eyebrow"><i></i> PAST EVENTS</p><h2 id="past-title">Thanks for coming.</h2></div>
    <div class="ev-grid" id="evPast"></div>
  </section>

  <section class="closing" id="contact">
    <div class="sound-ribbon" data-ribbon="3" aria-hidden="true"><canvas></canvas></div>
    <div class="eyebrow"><i></i> RUNNING YOUR OWN EVENT?</div>
    <h2>We can help<br><span>make it happen.</span></h2>
    <div class="closing-bottom"><p>Sound, lighting, staging, planning and licensing<br>for festivals, concerts and community events.</p>
      <a class="button solid" href="{QUOTE}" data-enquiry>Request a quote <span>↗</span></a></div>
    <div class="contact-options"><a class="button whatsapp" href="{WHATSAPP}" target="_blank" rel="noopener">WhatsApp us <span>↗</span></a><a class="phone" href="tel:{PHONE_LINK}">{PHONE}</a><a href="mailto:{EMAIL}">{EMAIL} ↗</a></div>
  </section>
</main>
{footer()}
{DIALOG}
<script src="/contact.js"></script>
<script src="/nav.js"></script>
<script src="/home.js"></script>
<script src="/ribbons.js"></script>
<script src="/events.js"></script>
</body>
</html>
'''


# ---------- Home page: shared header, footer and site-wide structured data ----------
def update_home():
    # Google Search Console and Bing Webmaster Tools verify the site with these tags in the home page
    # <head>. Removing them loses verification on both, so the build refuses to run without them.
    head = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read().split("</head>")[0]
    for tag in ('name="google-site-verification"', 'name="msvalidate.01"'):
        if tag not in head:
            sys.exit(f"public/index.html is missing its {tag} verification tag. Put it back in the <head>.")
    path = os.path.join(ROOT, "index.html")
    s = open(path, encoding="utf-8").read()
    # Replace whatever Google tag block the home page has with the current one.
    s = re.sub(r"<!-- Google tag[^\n]*-->\n(?:<script[^>]*>.*?</script>\n?)+", "", s, count=1, flags=re.S)
    s = s.replace('<meta name="viewport" content="width=device-width, initial-scale=1">', '<meta name="viewport" content="width=device-width, initial-scale=1">\n' + GOOGLE_TAG, 1)
    s = re.sub(r"<!-- featured-event -->.*?<!-- /featured-event -->\n?", "", s, flags=re.S)
    s = re.sub(r"<header.*?</header>", lambda m: header(None) + "\n" + featured_event_banner(), s, count=1, flags=re.S)
    s = re.sub(r"<footer.*?</footer>", lambda m: footer(), s, count=1, flags=re.S)
    s = re.sub(r'<dialog id="enquiry">.*?</dialog>', lambda m: DIALOG, s, count=1, flags=re.S)
    s = re.sub(r'<script type="application/ld\+json">.*?</script>\n', "", s, flags=re.S)
    home_graph = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/", "name": "HD Events", "publisher": {"@id": ORG_ID}, "inLanguage": "en-GB"},
        {**ORG, "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Audio visual services",
                                    "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": PAGES[k]["service_type"], "url": url(k)}} for k in PAGES]}},
    ]}
    faqs = re.findall(r"<details><summary>(.*?)</summary><p>(.*?)</p></details>", s.split('class="faq home-faq"', 1)[1].split("</section>", 1)[0]) if 'class="faq home-faq"' in s else []
    if faqs:
        unesc = lambda t: html.unescape(re.sub("<[^>]+>", "", t))
        home_graph["@graph"].append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": unesc(q), "acceptedAnswer": {"@type": "Answer", "text": unesc(a)}} for q, a in faqs]})
    s = s.replace("</head>", jsonld(home_graph) + "\n</head>", 1)
    for tag in ['<link rel="icon" href="/favicon.ico" sizes="48x48">', '<link rel="icon" href="/favicon.png" type="image/png">', '<link rel="apple-touch-icon" href="/apple-touch-icon.png">', '<meta property="og:site_name" content="HD Events">', '<meta property="og:locale" content="en_GB">', '<meta property="og:url" content="' + SITE + '/">', '<meta name="twitter:card" content="summary_large_image">']:
        if tag not in s:
            s = s.replace("<link rel=\"stylesheet\" href=\"style.css\">", tag + "\n<link rel=\"stylesheet\" href=\"style.css\">", 1)
    # Absolute paths so the home page works from any URL
    for a in ("style.css", "home.css", "contact.js", "home.js", "ribbons.js", "flair.js"):
        s = s.replace(f'href="{a}"', f'href="/{a}"').replace(f'src="{a}"', f'src="/{a}"')
    if '/site.css' not in s:
        s = s.replace('<link rel="stylesheet" href="/home.css">', '<link rel="stylesheet" href="/home.css">\n<link rel="stylesheet" href="/site.css">', 1)
    if '/nav.js' not in s:
        s = s.replace('<script src="/contact.js"></script>', '<script src="/contact.js"></script>\n<script src="/nav.js"></script>', 1)
    s = s.replace('src="assets/', 'src="/assets/')
    s = re.sub(r"<!-- case-studies -->.*?<!-- /case-studies -->", lambda m: "<!-- case-studies -->" + featured_cases("Events we've worked on.", HOME_FEATURED_CASES) + "<!-- /case-studies -->", s, count=1, flags=re.S)
    s = re.sub(r"<!-- clients -->.*?<!-- /clients -->", lambda m: "<!-- clients -->" + clients_block() + "<!-- /clients -->", s, count=1, flags=re.S)
    open(path, "w", encoding="utf-8").write(s)


def write(name, text):
    open(os.path.join(ROOT, name), "w", encoding="utf-8").write(text)


def webp_images():
    """Make a WebP copy of every JPEG/PNG photo in assets (about a third smaller) and point <img> tags at it.
    The JPEGs stay for social previews (og:image) and structured data, which expect JPEG/PNG."""
    try:
        from PIL import Image
    except ImportError:
        print("Pillow not installed: skipping WebP images")
        return
    assets = os.path.join(ROOT, "assets")
    have = set()
    for folder, _, files in os.walk(assets):
        for f in files:
            if not f.lower().endswith((".jpg", ".jpeg")):
                continue
            src = os.path.join(folder, f)
            dst = os.path.splitext(src)[0] + ".webp"
            if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
                im = Image.open(src).convert("RGB")
                if im.width > 1800:
                    im = im.resize((1800, round(im.height * 1800 / im.width)))
                im.save(dst, "WEBP", quality=78, method=6)
            have.add("/" + os.path.relpath(src, ROOT).replace(os.sep, "/"))
    pages = [f for f in os.listdir(ROOT) if f.endswith(".html")]
    if os.path.isdir(os.path.join(ROOT, "events")):
        pages += ["events/" + f for f in os.listdir(os.path.join(ROOT, "events")) if f.endswith(".html")]
    swap = lambda m: m.group(1) + os.path.splitext(m.group(2))[0] + ".webp" + m.group(3) if m.group(2) in have else m.group(0)
    for f in pages:
        path = os.path.join(ROOT, f)
        t = open(path, encoding="utf-8").read()
        t2 = re.sub(r"(<img\b[^>]*?\ssrc=\")(/assets/[^\"]+\.jpe?g)(\")", swap, t)
        if t2 != t:
            open(path, "w", encoding="utf-8").write(t2)



PRIVACY_UPDATED = "3 December 2026"
PRIVACY_SECTIONS = [
    ("Who we are", [
        "HD Events provides event production, AV hire, AV delivery and digital lecterns. We decide how the personal information described here is used, so we are its data controller under UK data protection law (the UK GDPR and the Data Protection Act 2018).",
        f'Questions about your data, or requests to use your rights: email <a href="mailto:{EMAIL}">{EMAIL}</a> or call <a href="tel:{PHONE_LINK}">{PHONE}</a>.',
    ]),
    ("What we collect and why", [
        "<b>Enquiries and quotes.</b> When you contact us by our quote form, email, phone or WhatsApp we keep your name, contact details, organisation and what you tell us about your event, so we can reply and quote. Lawful basis: taking steps at your request before a contract.",
        "<b>Bookings.</b> If you book, we keep the event details, venue, contacts on the day, quotes, invoices, payments and the hire agreement you sign. Lawful basis: performing our contract with you, and keeping accounting records the law requires.",
        "<b>Quote and invoice links.</b> When you open a quote or invoice link we send you, we record when it was opened, the type of device and the approximate town, so we know it reached you and when to follow up. Lawful basis: our legitimate interest in managing quotes and payments.",
        "<b>Card payments.</b> Card payments are taken by Stripe. Your card details go straight to Stripe and are never seen or stored by us; we receive confirmation that a payment was made.",
        "<b>Event mailing lists.</b> If you sign up for news about an event (for example Aberavon Beach Fest) we keep your name, email and the details you choose to give, with a record of what you agreed to and when. Lawful basis: your consent, which you can withdraw at any time.",
        "<b>Crew and suppliers.</b> We keep contact details, availability and job records for the freelancers and suppliers we work with. Lawful basis: our contract with you and our legitimate interest in running events safely.",
        "<b>Website visits.</b> If you accept cookies, Google Analytics and Google Ads measure how the site is used and which pages lead to enquiries (including clicks on our WhatsApp button). If you decline, these never load.",
    ]),
    ("Cookies", [
        "We remember your cookie choice in your browser so we don't ask again. Analytics and advertising cookies (Google) are set only if you press Accept. You can change your mind with the <b>Cookie settings</b> link at the bottom of any page.",
    ]),
    ("Who we share it with", [
        "We don't sell your information. We use trusted services to run the business, each bound by data protection terms: Cloudflare (hosting our website and booking system, data stored in western Europe), Google (Google Workspace for email and documents and, if you accept cookies, Analytics and Ads), Stripe (card payments) and WhatsApp (if you message us there). We may share event details with a venue or supplier where needed to deliver your event, and with authorities where the law requires it.",
        "Some of these providers may process data outside the UK. Where they do, they use the safeguards UK law requires, such as UK adequacy regulations or the International Data Transfer Addendum.",
    ]),
    ("How long we keep it", [
        "Enquiries that don't go ahead: up to 2 years, then deleted.",
        "Bookings, invoices and payment records: 6 years after the end of the financial year, as UK tax law requires.",
        "Event mailing lists: until you unsubscribe or ask us to remove you, or the event series ends.",
        "Backups: our systems keep daily backups for 35 days and monthly backups for 2 years, after which they are deleted automatically.",
    ]),
    ("Keeping it secure", [
        "Our booking system is only open to people we invite, with each sign-in confirmed by a code sent to their email. Each person sees only what their role needs, every change is logged, and data is encrypted in transit and backed up daily.",
    ]),
    ("Your rights", [
        "You can ask for a copy of the information we hold about you, ask us to correct or delete it, object to or restrict how we use it, ask for it in a portable format, and withdraw consent at any time. We'll reply within one month. There's no charge.",
        'If you\'re unhappy with how we\'ve handled your data, please tell us first so we can put it right. You can also complain to the Information Commissioner\'s Office: <a href="https://ico.org.uk/make-a-complaint/" target="_blank" rel="noopener">ico.org.uk</a> or 0303 123 1113.',
    ]),
]


def privacy_page():
    title = "Privacy & Cookies | HD Events"
    desc = "How HD Events collects, uses, shares and protects personal information, how long we keep it, cookies, and your rights under UK data protection law."
    page_url = url("privacy")
    graph = [{"@type": "WebPage", "@id": page_url + "#webpage", "url": page_url, "name": title, "description": desc,
              "isPartOf": {"@id": SITE + "/#website"}, "about": {"@id": ORG_ID}, "dateModified": TODAY, "inLanguage": "en-GB"}, ORG]
    body = "".join(f'<h2>{h}</h2>' + "".join(f"<p>{t}</p>" for t in paras) for h, paras in PRIVACY_SECTIONS)
    return f'''<!doctype html>
<html lang="en-GB">
<head>
{HEAD_COMMON}
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{social(title, desc, page_url, "corporate-setup.jpg")}
<link rel="stylesheet" href="/style.css">
<link rel="stylesheet" href="/home.css">
<link rel="stylesheet" href="/site.css">
{jsonld({"@context": "https://schema.org", "@graph": graph})}
</head>
<body class="home page contact-page privacy-page">
<a class="skip" href="#main">Skip to content</a>
{header(None)}
{WHATSAPP_BUTTON}
<main id="main">
  <section class="ct-hero" aria-labelledby="page-title">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">/</span> <span aria-current="page">Privacy &amp; cookies</span></nav>
    <p class="eyebrow"><i></i> PRIVACY NOTICE</p>
    <h1 id="page-title">Privacy &amp; <br><span>cookies.</span></h1>
    <p class="hero-sub">What we collect, why, who sees it, how long we keep it, and your rights. Last updated {PRIVACY_UPDATED}.</p>
  </section>
  <section class="legal" aria-label="Privacy notice">{body}</section>
</main>
{footer()}
{DIALOG}
<script src="/contact.js"></script>
<script src="/nav.js"></script>
<script src="/home.js"></script>
</body>
</html>
'''


def stamp_assets():
    """Add ?v=<content hash> to every CSS/JS link so visitors always get the latest styles."""
    import hashlib
    ver = {f: hashlib.sha1(open(os.path.join(ROOT, f), "rb").read()).hexdigest()[:8]
           for f in os.listdir(ROOT) if f.endswith((".css", ".js"))}
    for f in os.listdir(ROOT) + ["events/" + x for x in (os.listdir(os.path.join(ROOT, "events")) if os.path.isdir(os.path.join(ROOT, "events")) else [])]:
        if f.endswith(".html"):
            path = os.path.join(ROOT, f)
            s = open(path, encoding="utf-8").read()
            s2 = re.sub(r'(href|src)="/([\w-]+\.(?:css|js))(?:\?v=\w+)?"', lambda m: f'{m.group(1)}="/{m.group(2)}?v={ver[m.group(2)]}"' if m.group(2) in ver else m.group(0), s)
            if s2 != s:
                open(path, "w", encoding="utf-8").write(s2)


# ---------- About, Our work and case studies ----------
def simple_page(slug, title, desc, hero, crumbs, eyebrow, h1, lead, body, graph_extra, facts=None, cta=True, hero_alt=""):
    page_url = url(slug)
    trail = [("Home", SITE + "/")] + [(n, url(s)) for n, s in crumbs]
    graph = [{"@type": "WebPage", "@id": page_url + "#webpage", "url": page_url, "name": title, "description": desc,
              "isPartOf": {"@id": SITE + "/#website"}, "primaryImageOfPage": SITE + "/assets/" + hero, "dateModified": TODAY, "inLanguage": "en-GB"},
             {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(trail)]},
             ORG] + graph_extra
    crumb_html = ' <span aria-hidden="true">/</span> '.join([f'<a href="/">Home</a>'] + [f'<a href="/{s}">{e(n)}</a>' for n, s in crumbs[:-1]] + [f'<span aria-current="page">{e(crumbs[-1][0])}</span>'])
    return f'''<!doctype html>
<html lang="en-GB">
<head>
{HEAD_COMMON}
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{social(title, desc, page_url, hero)}
<link rel="stylesheet" href="/style.css">
<link rel="stylesheet" href="/home.css">
<link rel="stylesheet" href="/site.css">
{jsonld({"@context": "https://schema.org", "@graph": graph})}
</head>
<body class="home page">
<a class="skip" href="#main">Skip to content</a>
{header("More")}
{WHATSAPP_BUTTON}
<main id="main">
  <section class="page-hero" aria-labelledby="page-title">
    <div class="hero-media"{"" if hero_alt else ' aria-hidden="true"'}><img src="/assets/{hero}" alt="{e(hero_alt)}"></div>
    <div class="hero-inner">
      <nav class="crumbs" aria-label="Breadcrumb">{crumb_html}</nav>
      <p class="eyebrow"><i></i> {e(eyebrow)}</p>
      <h1 id="page-title">{h1}</h1>
      <p class="hero-sub">{e(lead)}</p>
      <div class="hero-actions"><a class="button solid" href="{QUOTE}" data-enquiry>Request a quote <span>→</span></a><a class="button" href="{WHATSAPP}" target="_blank" rel="noopener">WhatsApp us <span>↗</span></a></div>
    </div>
  </section>
  {facts_strip(facts) if facts else ""}
{body}
  {f'''<section class="closing" id="contact">
    <div class="sound-ribbon" data-ribbon="3" aria-hidden="true"><canvas></canvas></div>
    <div class="eyebrow"><i></i> START YOUR EVENT</div>
    <h2>Let’s plan<br><span>your next event.</span></h2>
    <div class="closing-bottom"><p>Share the date, venue and format.<br>We’ll recommend the right setup and send a detailed quote.</p>
      <a class="button solid" href="{QUOTE}" data-enquiry>Request a quote <span>→</span></a></div>
  </section>''' if cta else ""}
</main>
{footer()}
{DIALOG}
<script src="/contact.js"></script>
<script src="/nav.js"></script>
<script src="/home.js"></script>
<script src="/ribbons.js"></script>
</body>
</html>
'''


def about_page():
    A = ABOUT
    body = "".join(f'''  <section class="page-intro"><h2>{e(h)}</h2><div>{"".join(f"<p>{e(x)}</p>" for x in ps)}</div></section>\n''' for h, ps in A["sections"])
    body += f'''  <section class="more-services" aria-labelledby="links-title"><div class="section-intro"><p class="eyebrow"><i></i> SEE MORE</p><h2 id="links-title">Our work and services.</h2></div>
    <div class="service-cards"><a href="/our-work"><b>Our work</b><span>Case studies and recent events ↗</span></a><a href="/av-hire-south-wales"><b>AV hire in South Wales</b><span>Swansea, Neath, Port Talbot, Cardiff ↗</span></a><a href="/av-hire-london"><b>AV hire in London</b><span>Conferences, awards and launches ↗</span></a><a href="/contact"><b>Contact us</b><span>Phone, WhatsApp, email or the enquiry form ↗</span></a></div></section>\n'''
    extra = [{"@type": "AboutPage", "@id": url("about") + "#about", "url": url("about"), "name": A["title"], "about": {"@id": ORG_ID}, "mainEntity": {"@id": ORG_ID}}]
    return simple_page("about", A["title"], A["description"], A["hero"], [("About us", "about")], A["eyebrow"], A["h1"], A["lead"], body, extra, A["facts"])


def case_page(c):
    slug = "our-work/" + c["slug"]
    built = "".join(f'<article class="svc-card"><h3>{e(t)}</h3><p>{e(d)}</p></article>' for t, d in c["built"])
    chips = "".join(f"<li>{e(x)}</li>" for x in c["kit"])
    gallery = "".join(f'<figure><img src="/assets/{img}" alt="{e(alt)}" loading="lazy"><figcaption>{e(alt)}</figcaption></figure>' for img, alt in c["gallery"])
    related = "".join(f'<a href="/{r}"><b>{e(PAGES[r]["short"])}</b><span>{e(PAGES[r]["description"][:90].rsplit(" ", 1)[0])}… ↗</span></a>' for r in c["related"])
    extra_lines = "".join(f"<br><b>{label}:</b> {e(c[k])}" for label, k in (("Location", "location"), ("Years", "years"), ("Dates", "dates"), ("Attendance", "attendance"), ("Crew", "crew")) if c.get(k))
    chips = f'<ul class="event-types" aria-label="Kit supplied">{chips}</ul>' if chips else ""
    story = "".join(f'<section class="page-intro"><h2>{e(t)}</h2><div>{"".join(f"<p>{e(x)}</p>" for x in ps)}</div></section>' for t, ps in c.get("story", []))
    closing_title, closing_html = c.get("closing") or ("Want one like it?", """Every HD Events lectern is built to order. Choose your screen, microphone, finish and extras in our <a class="in-text" href="/digital-lecterns#build">lectern configurator</a> and see the price as you go, or read the <a class="in-text" href="/digital-lectern-guide">digital lectern buyer's guide</a>.""")
    photo_credit = f'<p class="hint">{e(c["credit"])}</p>' if c.get("credit") else ""
    built_html = f'''<section class="svc" aria-labelledby="built-title"><div class="section-intro"><p class="eyebrow"><i></i> {e(c.get("built_eyebrow", "WHAT WE BUILT"))}</p><h2 id="built-title">{e(c.get("built_title", "The build, in detail."))}</h2></div>
    <div class="svc-grid">{built}</div>{chips}</section>''' if c["built"] else ""
    body = f'''  <section class="page-intro"><h2>The brief</h2><div><p><b>Client:</b> {e(c["client"])}{extra_lines}<br><b>Service:</b> {e(c["service"])}</p><p>{e(c["brief"])}</p></div></section>
  {built_html}
  {story}<section class="page-gallery" aria-label="Photos"><div class="gallery-row n{len(c["gallery"])}{c.get("gallery_class", "")}">{gallery}</div>{photo_credit}</section>
  <section class="page-intro"><h2>{e(closing_title)}</h2><div><p>{closing_html}</p></div></section>
  <section class="more-services" aria-labelledby="related-title"><div class="section-intro"><p class="eyebrow"><i></i> RELATED</p><h2 id="related-title">You may also like.</h2></div><div class="service-cards">{related}</div></section>
'''
    page_url = url(slug)
    extra = [{"@type": "Article", "@id": page_url + "#article", "headline": c["short"] + ": case study", "description": c["description"],
              "image": [SITE + "/assets/" + g for g, _ in c["gallery"]], "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
              "dateModified": TODAY, "inLanguage": "en-GB", "mainEntityOfPage": {"@id": page_url + "#webpage"},
              "about": [{"@type": "Place", "name": c["venue"], "address": {"@type": "PostalAddress", "addressLocality": c["town"], "addressCountry": "GB"}},
                        {"@type": "Thing", "name": c["service"]}]}]
    return simple_page(slug, c["title"], c["description"], c["hero"], [("Our work", "our-work"), (c["short"], slug)], c["eyebrow"], c["h1"], c["lead"], body, extra, hero_alt=c.get("hero_alt", ""))


# Case studies shown on the Festivals page, and on the home page with Brangwyn Hall added
FEATURED_CASES = ["jopofest-festival-production", "the-barn-dance-weobley-castle", "neath-arts-festival"]
HOME_FEATURED_CASES = FEATURED_CASES + ["brangwyn-hall-digital-lecterns"]


def case_card(c):
    return f'''<a class="work-case" href="/our-work/{c["slug"]}"><img src="/assets/{c["card_img"]}" alt="{e(c.get("hero_alt") or c["gallery"][-1][1])}" loading="lazy"><span class="eyebrow">CASE STUDY</span><b>{e(c["short"])}</b><span>{e(c.get("card_lead") or c["lead"])}</span><span class="ct-go">Read the case study →</span></a>'''


def featured_cases(title, slugs=None):
    by_slug = {c["slug"]: c for c in CASE_STUDIES}
    cards = "".join(case_card(by_slug[s]) for s in (slugs or FEATURED_CASES))
    return f'''<section class="work-cases featured" aria-labelledby="fcases-title"><div class="section-intro"><p class="eyebrow"><i></i> CASE STUDIES</p><h2 id="fcases-title">{e(title)}</h2></div><div class="work-case-grid">{cards}</div><p class="work-all"><a class="in-text" href="/our-work">See all our work</a></p></section>'''


def clients_block():
    names = "".join(f"<li>{e(c)}</li>" for c in CLIENTS)
    return f'''<section class="clients" id="clients" aria-labelledby="clients-title"><div class="section-intro"><p class="eyebrow"><i></i> CLIENTS &amp; CUSTOMERS</p><h2 id="clients-title">Who we've worked with.</h2></div><ul class="client-list">{names}</ul></section>'''


def work_page():
    title = "Our Work | Case Studies & Recent Events | HD Events"
    desc = "Case studies and recent events from HD Events: digital lecterns for the Brangwyn Hall, JOPOFEST on Gower, a dinner beneath Concorde, conferences and stadiums."
    cases = "".join(case_card(c) for c in CASE_STUDIES)
    work = "".join(f'''<figure class="work-item"><img src="/assets/{img}" alt="{e(d)}" loading="lazy"><figcaption><b>{e(t)}</b>{e(d)} <a class="in-text" href="/{link}">{e(PAGES[link]["short"])} →</a></figcaption></figure>''' for img, t, d, link in WORK)
    body = f'''  <section class="work-cases" aria-labelledby="cases-title"><div class="section-intro"><p class="eyebrow"><i></i> CASE STUDIES</p><h2 id="cases-title">How we built it.</h2></div><div class="work-case-grid">{cases}</div></section>
  <section class="work-recent" aria-labelledby="recent-title"><div class="section-intro"><p class="eyebrow"><i></i> RECENT EVENTS</p><h2 id="recent-title">Where we've worked.</h2></div><div class="work-grid">{work}</div></section>
  {clients_block()}
'''
    extra = [{"@type": "CollectionPage", "@id": url("our-work") + "#collection", "url": url("our-work"), "name": title,
              "hasPart": [{"@type": "Article", "@id": url("our-work/" + c["slug"]) + "#article", "url": url("our-work/" + c["slug"]), "headline": c["short"] + ": case study"} for c in CASE_STUDIES]}]
    return simple_page("our-work", title, desc, "concorde-dinner-wide.jpg", [("Our work", "our-work")], "OUR WORK", "Our work,<br><span>case by case.</span>",
                       "Custom digital lecterns, corporate dinners, conferences, concerts, stadium and festival events: a look at what we have built and run.", body, extra,
                       hero_alt="Corporate dinner set beneath Concorde in its hangar, with stage, PA and lighting by HD Events")


def pricing_page():
    P = PRICING
    def table(title, note, rows):
        body = "".join(f'<tr><th scope="row"><a class="in-text" href="{link}">{e(n)}</a><small>{e(d)}</small></th><td>{e(pr)}</td></tr>' for n, d, pr, link in rows)
        return f'<section class="page-intro price-block"><h2>{e(title)}</h2><div><table class="price-table"><thead><tr><th scope="col">Service</th><th scope="col">Guide price</th></tr></thead><tbody>{body}</tbody></table><p class="hint">{e(note)}</p></div></section>'
    body = "".join(table(*t) for t in P["tables"])
    body += f'<section class="page-intro"><h2>What changes the price?</h2><div>{"".join(f"<p><b>{e(t)}.</b> {e(d)}</p>" for t, d in P["factors"])}</div></section>'
    body += f'<section class="faq" aria-labelledby="faq-title"><div class="section-intro"><p class="eyebrow"><i></i> PRICING QUESTIONS</p><h2 id="faq-title">Prices, explained.</h2></div>{faq_html(P["faqs"])}</section>'
    return simple_page("pricing", P["title"], P["description"], P["hero"], [("Pricing", "pricing")], P["eyebrow"], P["h1"], P["lead"], body, [faq_ld(P["faqs"])], facts=P["facts"])


def faq_ld(faqs):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}


def not_found_page():
    """Shown by Cloudflare for any address that doesn't exist (not_found_handling in wrangler.jsonc)."""
    links = [("/", "Home", "Start again from the front page"), ("/corporate-av-hire", "Corporate AV hire", "Sound, screens and lighting for events"),
             ("/digital-lecterns", "Digital lecterns", "Hire, buy or build your own"), ("/av-delivery-collection", "AV delivery", "Delivered by technicians"),
             ("/events", "Events & tickets", "Our upcoming shows"), ("/contact", "Contact us", "Call, WhatsApp or email")]
    cards = "".join(f'<a href="{h}"><b>{e(t)}</b><span>{e(d)} ↗</span></a>' for h, t, d in links)
    body = f'<section class="more-services" aria-labelledby="nf-title"><div class="section-intro"><h2 id="nf-title">Try one of these.</h2></div><div class="service-cards">{cards}</div></section>'
    page = simple_page("404", "Page not found | HD Events", "Sorry, that page doesn't exist. Find our services, events and contact details here.", "live-audience.jpg",
                       [("Page not found", "404")], "PAGE NOT FOUND", "Sorry, that page<br><span>isn't here.</span>", "The link may be old or mistyped. Here is where most people want to go.", body, [], cta=False)
    # An error page has no address of its own, so no canonical link or structured data
    page = re.sub(r'<link rel="canonical"[^>]*>\n', '<meta name="robots" content="noindex">\n', page, count=1)
    return re.sub(r'<script type="application/ld\+json">.*?</script>\n', "", page, flags=re.S)


def faq_page():
    P = FAQ
    body = "".join(f'<section class="faq" aria-label="{e(t)}"><div class="section-intro"><h2>{e(t)}</h2></div>{faq_html(qs)}</section>' for t, qs in P["groups"])
    return simple_page("faq", P["title"], P["description"], P["hero"], [("FAQ", "faq")], P["eyebrow"], P["h1"], P["lead"], body, [faq_ld([q for _, qs in P["groups"] for q in qs])])


def main():
    update_home()
    for slug, p in PAGES.items():
        write(slug + ".html", service_page(slug, p))
    write("events.html", events_page())
    write("contact.html", contact_page())
    write("privacy.html", privacy_page())
    write("about.html", about_page())
    write("our-work.html", work_page())
    write("pricing.html", pricing_page())
    write("faq.html", faq_page())
    write("404.html", not_found_page())
    os.makedirs(os.path.join(ROOT, "our-work"), exist_ok=True)
    for c in CASE_STUDIES:
        write("our-work/" + c["slug"] + ".html", case_page(c))
    os.makedirs(os.path.join(ROOT, "events"), exist_ok=True)
    for ev in EVENTS:
        if ev.get("slug"):
            write("events/" + ev["slug"] + ".html", event_page(ev))
    # Remove page files that have moved (the redirects send visitors to the new pages)
    for old in REDIRECTS:
        if old.endswith(".html") and os.path.exists(os.path.join(ROOT, old[1:])):
            os.remove(os.path.join(ROOT, old[1:]))
    webp_images()
    stamp_assets()
    write("_headers", "/assets/*\n  Cache-Control: public, max-age=2592000\n/*.css\n  Cache-Control: public, max-age=86400\n/*.js\n  Cache-Control: public, max-age=86400\n/llms.txt\n  Content-Type: text/plain; charset=utf-8\n")
    urls = [("", "1.0")] + [(s, "0.9" if PAGES[s]["nav"] != "More" else "0.6") for s in PAGES] + [("events", "0.8"), ("contact", "0.7"), ("about", "0.7"), ("our-work", "0.7"), ("pricing", "0.8"), ("faq", "0.7")] + [("our-work/" + c["slug"], "0.6") for c in CASE_STUDIES] + [("privacy", "0.3")] + [("events/" + ev["slug"], "0.7") for ev in EVENTS if ev.get("slug")]
    # Permanent trailing-slash redirects. Cloudflare's default HTML handling answers these with 307.
    slash_redirects = "".join(f"/{s}/ /{s} 301\n" for s, _ in urls if s)
    write("_redirects", "".join(f"{a} {b} 301\n" for a, b in REDIRECTS.items()) + slash_redirects)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
          "".join(f"  <url><loc>{url(s)}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>\n" for s, pr in urls) + "</urlset>\n")
    bots = ["Googlebot", "Bingbot", "Google-Extended", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Applebot", "Applebot-Extended", "DuckDuckBot"]
    write("robots.txt", "# HD Events welcomes search engines and AI assistants.\nUser-agent: *\nAllow: /\n\n" +
          "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) + f"Sitemap: {SITE}/sitemap.xml\n")
    llms = [f"# HD Events\n\n> Corporate audio visual hire and technical event production, based in Neath, South Wales, working across South Wales, London and the UK. HD Events supplies, installs and operates sound systems, wireless microphones, presentation and relay screens, lighting and custom-built digital lecterns for conferences, AGMs, awards ceremonies, gala dinners, live entertainment and festivals.\n",
            "\n## Key facts\n",
            f"- HD Events was started in {FOUNDED} by {FOUNDER}. It holds public liability insurance and its electrical equipment is PAT tested. About: {url('about')} · Case studies: {url('our-work')}\n",
            "- Based in Neath, South Wales. Coverage: South Wales (Swansea, Neath, Port Talbot, Cardiff and surrounding areas), London, and events nationwide across the UK.\n",
            "- Equipment brands: " + ", ".join(BRANDS) + ".\n",
            "- Corporate packages from £500 (Speaker Essentials: lectern with microphone, two Sennheiser wireless mics, compact PA, laptop audio connection, delivery, setup and collection; up to 150 guests).\n",
            "- Custom digital lecterns built to specification from £1,465, or hire from £250 per day plus delivery.\n",
            "- Guide prices: full stage infrastructure from £750; event crew from £300 per day; AV delivery from £85 each way.\n",
            "- Recent work includes a corporate dinner beneath Concorde, custom digital lecterns for the Brangwyn Hall in Swansea, concerts in cathedrals and theatres, and stadium and festival events.\n",
            "- Clients and customers include: " + ", ".join(CLIENTS) + ".\n",
            f"- Contact: {PHONE} · {EMAIL} · WhatsApp {WHATSAPP}\n",
            "\n## Digital lecterns (hire, sale and custom builds)\n",
            f"- Hire: from £{LECTERN['hire_price']} per day plus delivery, on its own or with a full AV package, UK-wide including London: {url('digital-lecterns')}#hire\n",
            f"- Buy: the {LECTERN['base_name']} standard build from £{LECTERN['base_price']:,} excluding VAT, designed and built to order in the UK, delivered and installed UK-wide.\n",
            "- Standard build includes: " + "; ".join(LECTERN["included"]) + ".\n",
            "- Custom build options (excluding VAT): " + "; ".join(f"{n} {'£' + format(pr, ',') if pr is not None else '(price on request)'}" for _, n, _, pr, _, _ in LECTERN["upgrades"]) + ".\n",
            f"- Online configurator with live pricing: {url('digital-lecterns')}#build · Buyer's guide: {url('digital-lectern-guide')}\n",
            "- Digital lecterns are also called digital podiums.\n",
            "\n## Services\n"]
    for slug, p in PAGES.items():
        llms.append(f"- [{p['title'].split(' | ')[0]}]({url(slug)}): {p['description']}\n")
    llms.append(f"- [Upcoming events and tickets]({url('events')}): {EVENTS_PAGE['description']}\n")
    llms.append(f"- [AV hire prices]({url('pricing')}): {PRICING['description']}\n")
    llms.append(f"- [AV hire FAQ]({url('faq')}): {FAQ['description']}\n")
    llms.append(f"- [Contact HD Events]({url('contact')}): {CONTACT_PAGE['description']}\n")
    for ev in EVENTS:
        if ev.get("slug"):
            llms.append(f"- [{ev['title']}]({url('events/' + ev['slug'])}): {ev.get('description', '')}\n")
    llms.append("\n## Case studies\n")
    for c in CASE_STUDIES:
        llms.append(f"- [{c['short']}]({url('our-work/' + c['slug'])}): {c['description'].removeprefix('Case study: ')}\n")
    write("llms.txt", "".join(llms))


if __name__ == "__main__":
    main()
    print("Built", len(PAGES), "service pages + home page")
