#!/usr/bin/env python3
"""
SEO, Web Scraper & AI-Agent Discoverability Asset Generator for BLR · HYD Car Radar.
Generates standards-compliant crawler directives, XML sitemaps, llms.txt catalogs,
OpenSearch descriptor, Schema.org JSON-LD graphs, pre-rendered HTML car cards,
and clean normalized JSON endpoints under api/.
"""

import html
import json
import os
import re
from collections import Counter

BASE_URL = "https://kiranpuli.github.io/bangalore-car-radar"
CITY_CODES = {
    "bangalore": "BLR", "hyderabad": "HYD", "chennai": "CHE", "pune": "PNQ",
    "mumbai": "BOM", "delhi": "DEL", "delhi-ncr": "NCR", "gurgaon": "GGN",
    "noida": "NOI", "kolkata": "CCU", "ahmedabad": "AMD", "kochi": "COK",
    "jaipur": "JAI", "chandigarh": "IXC",
}


def _esc(val):
    return html.escape(str(val if val is not None else ""), quote=True)


def _clean_hub(hub, city_name):
    cleaned = re.sub(r"^Spinny\s+(?:Car\s+Hub|Park)[,\s]*", "", hub or city_name, flags=re.I)
    cleaned = re.sub(r",\s*(?:Bangalore|Bengaluru|Hyderabad|Secunderabad)$", "", cleaned, flags=re.I)
    cleaned = re.sub(r"^,\s*", "", cleaned).strip()
    return cleaned or city_name


def normalize_car_for_api(c):
    """Return a clean, flat, scraper- and LLM-friendly vehicle record."""
    price = int(round(c.get("price") or 0))
    orig_p = int(round(c.get("orig_retail_price") or 0))
    disc_pct = c.get("retail_discount_pct")
    if disc_pct is None and orig_p > 0:
        disc_pct = round(((orig_p - price) / orig_p) * 100)
    an = c.get("analysis") or {}
    city_name = c.get("city") or "Bangalore"
    city_slug = c.get("city_slug") or "bangalore"

    return {
        "id": str(c.get("id", "")),
        "city": city_name,
        "city_slug": city_slug,
        "platform": c.get("platform") or "Spinny",
        "category": c.get("category") or "",
        "make": c.get("make") or "",
        "model": c.get("model") or "",
        "variant": c.get("variant") or "",
        "title": f"{c.get('make_year', '')} {c.get('make', '')} {c.get('model', '')} {c.get('variant', '')}".strip(),
        "make_year": int(c.get("make_year") or 0),
        "price_inr": price,
        "price_lakhs": round(price / 100000.0, 2),
        "on_road_price_inr": orig_p,
        "savings_pct": int(disc_pct or 0),
        "deal_score": int(c.get("deal_score") or 0),
        "deal_grade": c.get("deal_grade") or "",
        "is_top_deal": bool(c.get("is_top_deal")),
        "mileage_km": int(c.get("mileage") or 0),
        "fuel_type": (c.get("fuel_type") or "Petrol").title(),
        "transmission": (c.get("transmission") or "MT").upper(),
        "owners": int(c.get("owners") or 1),
        "rto_code": c.get("rto_code") or "",
        "rto_state": c.get("rto_state") or "",
        "rto_status": c.get("rto_status") or "unknown",
        "rto_note": c.get("rto_note") or "",
        "hub": c.get("hub") or city_name,
        "verdict": c.get("verdict") or "",
        "est_resale_2yr_inr": int(round(an.get("est_buyback_2yr") or 0)),
        "est_annual_service_inr": int(round(an.get("est_annual_maint") or 0)),
        "url": c.get("url") or "",
        "img": c.get("img") or "",
    }


def _vehicle_json_ld(car_api, position):
    """Build a Schema.org ListItem + Vehicle + Offer node."""
    tx = (car_api["transmission"] or "").upper()
    gearbox = "Automatic" if any(k in tx for k in ("AT", "AUTO", "AMT", "CVT", "DSG", "DCT")) else "Manual"
    owners = car_api["owners"]
    car_url = car_api["url"] or f"{BASE_URL}/#card-{car_api['id']}"

    vehicle = {
        "@type": "Car",
        "name": car_api["title"],
        "brand": {"@type": "Brand", "name": car_api["make"]},
        "model": car_api["model"],
        "vehicleModelDate": str(car_api["make_year"]) if car_api["make_year"] else None,
        "fuelType": car_api["fuel_type"],
        "vehicleTransmission": gearbox,
        "numberOfPreviousOwners": owners,
        "itemCondition": "https://schema.org/UsedCondition",
        "mileageFromOdometer": {
            "@type": "QuantitativeValue",
            "value": car_api["mileage_km"],
            "unitCode": "KMT",
        },
        "offers": {
            "@type": "Offer",
            "url": car_url,
            "priceCurrency": "INR",
            "price": car_api["price_inr"],
            "availability": "https://schema.org/InStock",
            "itemCondition": "https://schema.org/UsedCondition",
            "seller": {"@type": "Organization", "name": car_api["platform"]},
            "areaServed": {
                "@type": "City",
                "name": car_api["city"],
            },
        },
    }
    if car_api["img"]:
        vehicle["image"] = car_api["img"]
    if car_api["verdict"]:
        vehicle["description"] = car_api["verdict"]
    # Remove None values
    vehicle = {k: v for k, v in vehicle.items() if v is not None}

    return {
        "@type": "ListItem",
        "position": position,
        "url": car_url,
        "item": vehicle,
    }


def build_json_ld_script(api_cars, stats, sync_iso):
    """Build combined Schema.org @graph JSON-LD <script> block."""
    featured = [c for c in api_cars if c["is_top_deal"]][:30] or api_cars[:30]

    graph = [
        {
            "@type": "WebSite",
            "@id": f"{BASE_URL}/#website",
            "url": f"{BASE_URL}/",
            "name": "BLR · HYD Car Radar",
            "alternateName": ["Bangalore Car Radar", "Hyderabad Car Radar"],
            "description": (
                f"Live pre-owned car search engine aggregating {stats['total_cars']:,} inspected listings across "
                f"Spinny, Cars24, Truwo, and OLX in Bangalore and Hyderabad with RTO state tax checks, "
                f"ownership history, and transparent Deal Score ratings."
            ),
            "inLanguage": "en-IN",
            "potentialAction": {
                "@type": "SearchAction",
                "target": {
                    "@type": "EntryPoint",
                    "urlTemplate": f"{BASE_URL}/?q={{search_term_string}}",
                },
                "query-input": "required name=search_term_string",
            },
        },
        {
            "@type": "Organization",
            "@id": f"{BASE_URL}/#organization",
            "name": "BLR · HYD Car Radar",
            "url": f"{BASE_URL}/",
            "logo": f"{BASE_URL}/icon-512.png",
            "sameAs": ["https://github.com/kiranpuli/bangalore-car-radar"],
        },
        {
            "@type": "Dataset",
            "@id": f"{BASE_URL}/#dataset",
            "name": "Bangalore & Hyderabad Pre-Owned Car Market Dataset",
            "description": (
                f"Hourly refreshed dataset of {stats['total_cars']:,} used car listings across Spinny, Cars24, Truwo, "
                f"and OLX in Bangalore (KA) and Hyderabad (TS/TG) including price, estimated city on-road cost, "
                f"savings %, RTO code compliance, ownership count, mileage, and algorithmic Deal Score (0-100)."
            ),
            "url": f"{BASE_URL}/",
            "dateModified": sync_iso,
            "isAccessibleForFree": True,
            "license": "https://opensource.org/licenses/MIT",
            "spatialCoverage": [
                {"@type": "Place", "name": "Bengaluru, Karnataka, India"},
                {"@type": "Place", "name": "Hyderabad, Telangana, India"},
            ],
            "distribution": [
                {
                    "@type": "DataDownload",
                    "encodingFormat": "application/json",
                    "contentUrl": f"{BASE_URL}/api/top-deals.json",
                    "name": "Top Deals JSON Feed (Score 80+)",
                },
                {
                    "@type": "DataDownload",
                    "encodingFormat": "application/json",
                    "contentUrl": f"{BASE_URL}/api/cars.json",
                    "name": "Full Normalized Vehicle Inventory JSON",
                },
                {
                    "@type": "DataDownload",
                    "encodingFormat": "application/json",
                    "contentUrl": f"{BASE_URL}/api/stats.json",
                    "name": "Market Summary Statistics JSON",
                },
                {
                    "@type": "DataDownload",
                    "encodingFormat": "text/plain",
                    "contentUrl": f"{BASE_URL}/llms-full.txt",
                    "name": "LLM Full Markdown Dataset",
                },
            ],
        },
        {
            "@type": "ItemList",
            "@id": f"{BASE_URL}/#top-deals",
            "name": "Top Verified Used Car Deals in Bangalore & Hyderabad",
            "numberOfItems": len(featured),
            "itemListElement": [_vehicle_json_ld(c, idx + 1) for idx, c in enumerate(featured)],
        },
        {
            "@type": "FAQPage",
            "@id": f"{BASE_URL}/#faq",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": "Why do out-of-state RTO plates receive a -12 point penalty in Bangalore and Hyderabad?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": (
                            "Buying an out-of-state car (such as MH, DL, UP, or HR in Karnataka or Telangana) requires obtaining "
                            "Form 28 NOC from the original RTO and paying fresh state life-time road tax (~13% to 18% of depreciated invoice value). "
                            "Local KA or TS/TG plates (plus transferable BH series) avoid this cost and compliance friction."
                        ),
                    },
                },
                {
                    "@type": "Question",
                    "name": "How is Deal Score (0-100) calculated?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": (
                            "Deal Score weights remaining mechanical life (model year & odometer km), savings vs city-specific brand-new on-road price "
                            "(KA vs TS/TG road tax multipliers), serviceability & parts availability, 1st vs multi-owner history, "
                            "seller assurance, and local RTO compliance."
                        ),
                    },
                },
                {
                    "@type": "Question",
                    "name": "How can AI agents or scrapers query live inventory programmatically?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": (
                            f"Bots and AI agents can fetch structured JSON directly from {BASE_URL}/api/top-deals.json, "
                            f"{BASE_URL}/api/cars.json, and {BASE_URL}/api/stats.json, or read plain-text Markdown summaries at "
                            f"{BASE_URL}/llms.txt and {BASE_URL}/llms-full.txt."
                        ),
                    },
                },
            ],
        },
    ]

    payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")
    return f'  <script type="application/ld+json">\n    {payload}\n  </script>'


def render_ssr_cards_html(api_cars):
    """Pre-render default curated cards as semantic HTML inside #cars-grid for non-JS crawlers."""
    curated = [
        c for c in api_cars
        if c["deal_score"] >= 80 and 0 < c["price_inr"] <= 400000 and c["mileage_km"] <= 80000
    ]
    sample = (curated or api_cars)[:24]
    parts = []

    for c in sample:
        plat = c["platform"].lower()
        plat_cls = "olx" if plat == "olx" else ("truwo" if plat == "truwo" else ("cars24" if plat == "cars24" else "spinny"))
        tier = "Direct Seller" if plat == "olx" else ("Direct Owner" if plat == "truwo" else ("Assured" if c["category"] in ("assured", "verified") else ("Certified" if plat == "cars24" else "Wholesale")))
        city_name = c["city"]
        city_short = CITY_CODES.get(c["city_slug"], city_name[:3].upper())
        price_str = f"₹{c['price_lakhs']:.2f}L"
        top_price_str = f"₹{c['on_road_price_inr'] / 100000:.2f}L" if c["on_road_price_inr"] else ""
        disc_pct = c["savings_pct"]
        km_str = f"{round(c['mileage_km'] / 1000)}k km"
        hub_clean = _clean_hub(c["hub"], city_name)

        score = c["deal_score"]
        if score >= 80:
            g_cls, g_lbl = "top", f"{score} · Top Deal"
        elif score >= 68:
            g_cls, g_lbl = "value", f"{score} · Value Pick"
        else:
            g_cls, g_lbl = "fair", f"{score} · Fair Price"

        owners = c["owners"]
        owner_lbl = "1st Owner" if owners == 1 else ("2nd Owner" if owners == 2 else ("3rd Owner" if owners == 3 else f"{owners}+ Owners"))
        owner_cls = "owner-first" if owners == 1 else "owner-multi"

        r_stat = c["rto_status"]
        r_code = c["rto_code"]
        if r_stat == "out_of_state":
            rto_pill = f'<span class="rto-pill rto-oos" title="{_esc(c["rto_note"] or "Out-of-state RTO")}">⚠️ {_esc(r_code or "Out-of-State")} · Out-of-State</span>'
        elif r_stat == "bh":
            rto_pill = f'<span class="rto-pill rto-bh" title="{_esc(c["rto_note"] or "All-India BH Series")}">🪪 BH · All-India</span>'
        elif r_stat == "local":
            rto_pill = f'<span class="rto-pill rto-local" title="{_esc(c["rto_note"] or "Local state RTO")}">🏛️ {_esc(r_code or city_short)} · Local</span>'
        else:
            rto_pill = f'<span class="rto-pill rto-unknown" title="{_esc(c["rto_note"] or "Verify RC state with seller")}">🔎 Check RC</span>'

        img_html = (
            f'<img src="{_esc(c["img"])}" alt="{_esc(c["title"])}" loading="lazy" referrerpolicy="no-referrer" itemprop="image" />'
            if c["img"]
            else ""
        )
        verdict = c["verdict"] or "Inspected car with verified service record."

        parts.append(
            f'<article class="card" id="card-{_esc(c["id"])}" itemscope itemtype="https://schema.org/Vehicle">'
            f'<meta itemprop="brand" content="{_esc(c["make"])}" />'
            f'<meta itemprop="model" content="{_esc(c["model"])}" />'
            f'<meta itemprop="vehicleModelDate" content="{c["make_year"]}" />'
            f'<div class="card-photo">'
            f'<button type="button" class="badge-grade {g_cls}" onclick="openScoreModal(\'{_esc(c["id"])}\', event)"><span>★ {_esc(g_lbl)}</span></button>'
            f'<div class="card-badges-top-right"><span class="source-tag source-{plat_cls}"><span class="source-dot {plat_cls}-dot"></span><span>{_esc(c["platform"])}</span><span class="source-tier">{_esc(tier)}</span></span></div>'
            f'{img_html}'
            f'</div>'
            f'<div class="card-content">'
            f'<h2 class="car-title" itemprop="name">{_esc(c["title"])}</h2>'
            f'<div class="car-meta-line"><span>{km_str}</span> · <span itemprop="fuelType">{_esc(c["fuel_type"].upper())}</span> · <span itemprop="vehicleTransmission">{_esc(c["transmission"])}</span> · <span class="owner-pill {owner_cls}">👤 {owner_lbl}</span> · {rto_pill} · <span class="meta-hub">📍 {city_short} · {_esc(hub_clean)}</span></div>'
            f'<div class="card-pricing-bar" itemprop="offers" itemscope itemtype="https://schema.org/Offer">'
            f'<meta itemprop="priceCurrency" content="INR" /><meta itemprop="price" content="{c["price_inr"]}" />'
            f'<div class="pricing-main-wrap"><span class="pricing-val-main">{price_str}</span>'
            + (f'<span class="pricing-val-top">{top_price_str}</span>' if top_price_str else "")
            + (f'<span class="discount-pill">Save {disc_pct}%</span>' if disc_pct > 0 else "")
            + f'</div></div>'
            f'<p class="card-verdict-line">{_esc(verdict)}</p>'
            f'<div class="card-footer">'
            f'<button type="button" class="card-audit-btn" onclick="openScoreModal(\'{_esc(c["id"])}\', event)"><span>Price Details</span></button>'
            f'<a href="{_esc(c["url"] or "#")}" target="_blank" rel="noopener noreferrer" class="cta-primary-btn" itemprop="url"><span>View on {_esc(c["platform"])}</span><span>&rarr;</span></a>'
            f'</div></div></article>'
        )

    return "\n      ".join(parts)


def generate_seo_and_agent_assets(base_dir, cars, alerts_list, sync_dt, base_url=BASE_URL):
    """Write robots.txt, sitemap.xml, opensearch.xml, llms*.txt, and api/*.json; return (json_ld, ssr_cards)."""
    sync_iso = sync_dt.strftime("%Y-%m-%dT%H:%M:%S+05:30")
    sync_human = sync_dt.strftime("%Y-%m-%d %H:%M IST")

    api_cars = [normalize_car_for_api(c) for c in cars]
    top_deals = [c for c in api_cars if c["is_top_deal"]]
    curated = [c for c in top_deals if 0 < c["price_inr"] <= 400000 and c["mileage_km"] <= 80000]

    city_counts = Counter(c["city_slug"] for c in api_cars)
    plat_counts = Counter(c["platform"] for c in api_cars)
    rto_counts = Counter(c["rto_status"] for c in api_cars)
    owner_counts = Counter("1st" if c["owners"] == 1 else ("2nd" if c["owners"] == 2 else "3+") for c in api_cars)
    top_makes = Counter(c["make"] for c in api_cars if c["make"]).most_common(12)

    stats = {
        "schema_version": "1.0",
        "site": f"{base_url}/",
        "generated_at": sync_iso,
        "total_cars": len(api_cars),
        "top_deals_score_80_plus": len(top_deals),
        "curated_under_4l_80k": len(curated),
        "cities": dict(city_counts.most_common()),
        "platforms": dict(plat_counts),
        "rto_compliance": dict(rto_counts),
        "owners": dict(owner_counts),
        "top_makes": [{"make": m, "count": cnt} for m, cnt in top_makes],
        "endpoints": {
            "top_deals_json": f"{base_url}/api/top-deals.json",
            "all_cars_json": f"{base_url}/api/cars.json",
            "stats_json": f"{base_url}/api/stats.json",
            "alerts_json": f"{base_url}/latest_alerts.json",
            "llms_txt": f"{base_url}/llms.txt",
            "llms_full_txt": f"{base_url}/llms-full.txt",
            "sitemap_xml": f"{base_url}/sitemap.xml",
        },
    }

    # 1. Write api/ JSON feeds
    api_dir = os.path.join(base_dir, "api")
    os.makedirs(api_dir, exist_ok=True)

    with open(os.path.join(api_dir, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    with open(os.path.join(api_dir, "top-deals.json"), "w", encoding="utf-8") as f:
        json.dump({
            "schema_version": "1.0",
            "generated_at": sync_iso,
            "source": f"{base_url}/",
            "count": len(top_deals),
            "cars": top_deals,
        }, f, ensure_ascii=False, separators=(",", ":"))

    with open(os.path.join(api_dir, "cars.json"), "w", encoding="utf-8") as f:
        json.dump({
            "schema_version": "1.0",
            "generated_at": sync_iso,
            "source": f"{base_url}/",
            "count": len(api_cars),
            "cars": api_cars,
        }, f, ensure_ascii=False, separators=(",", ":"))

    # 2. Write robots.txt (Explicitly welcoming Search Crawlers & AI Agents)
    robots_txt = f"""# BLR · HYD Car Radar — Open Access for Search Crawlers, Scrapers & AI Agents
# Structured Data Endpoints:
#   {base_url}/llms.txt
#   {base_url}/llms-full.txt
#   {base_url}/api/top-deals.json
#   {base_url}/api/cars.json
#   {base_url}/api/stats.json

User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-Web
Allow: /

User-agent: Anthropic-AI
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: DuckAssistBot
Allow: /

User-agent: meta-externalagent
Allow: /

User-agent: CCBot
Allow: /

User-agent: Bytespider
Allow: /

User-agent: *
Allow: /

Sitemap: {base_url}/sitemap.xml
"""
    with open(os.path.join(base_dir, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots_txt)

    # 3. Write sitemap.xml
    sitemap_entries = [
        (f"{base_url}/", "hourly", "1.0"),
        (f"{base_url}/deals.html", "hourly", "0.9"),
        (f"{base_url}/documentation.html", "weekly", "0.8"),
        (f"{base_url}/llms.txt", "hourly", "0.9"),
        (f"{base_url}/llms-full.txt", "hourly", "0.8"),
        (f"{base_url}/api/stats.json", "hourly", "0.8"),
        (f"{base_url}/api/top-deals.json", "hourly", "0.9"),
        (f"{base_url}/api/cars.json", "hourly", "0.8"),
    ]
    url_blocks = "\n".join(
        f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{sync_iso}</lastmod>\n    <changefreq>{freq}</changefreq>\n    <priority>{prio}</priority>\n  </url>"
        for loc, freq, prio in sitemap_entries
    )
    sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_blocks}
</urlset>
"""
    with open(os.path.join(base_dir, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    # 4. Write opensearch.xml
    opensearch_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<OpenSearchDescription xmlns="http://a9.com/-/spec/opensearch/1.1/">
  <ShortName>BLR HYD Car Radar</ShortName>
  <Description>Search {stats['total_cars']:,} verified used cars across Spinny, Cars24, Truwo &amp; OLX in Bangalore and Hyderabad.</Description>
  <InputEncoding>UTF-8</InputEncoding>
  <Image height="32" width="32" type="image/png">{base_url}/favicon-32x32.png</Image>
  <Url type="text/html" method="get" template="{base_url}/?q={{searchTerms}}" />
</OpenSearchDescription>
"""
    with open(os.path.join(base_dir, "opensearch.xml"), "w", encoding="utf-8") as f:
        f.write(opensearch_xml)

    # 5. Write llms.txt & llms-full.txt (llmstxt.org format)
    llms_txt = f"""# BLR · HYD Car Radar

> Independent pre-owned car search engine aggregating {stats['total_cars']:,} live inspected listings across Spinny, Cars24, Truwo, and OLX in Bangalore (KA) and Hyderabad (TS/TG). Every listing includes algorithmic Deal Score (0-100), estimated city-specific on-road savings, owner count, and RTO registration compliance warnings.

Last Synced: {sync_human}

## Structured Data Endpoints (Recommended for Bots & Scrapers)
- [Market Statistics JSON]({base_url}/api/stats.json): City, platform, owner, RTO compliance, and brand counts (`application/json`)
- [Top Deals JSON (Score 80+)]({base_url}/api/top-deals.json): All {len(top_deals):,} highest-rated used car deals (`application/json`)
- [Complete Normalized Inventory JSON]({base_url}/api/cars.json): Full {stats['total_cars']:,}-car flat dataset (`application/json`)
- [Recent Price Drop Alerts JSON]({base_url}/latest_alerts.json): Newest curated deals under ₹4L (`application/json`)
- [Full Markdown Catalog for LLMs]({base_url}/llms-full.txt): Live market tables + top 120 curated listings in Markdown (`text/plain`)

## Documentation & UI Pages
- [Live Car Search App]({base_url}/): Interactive filter UI with city toggle, budget slider, RTO checks, and ⌘K search
- [Buyer Guide & Scoring Formula]({base_url}/documentation.html): Complete explanation of Deal Score weights, KA vs TS/TG on-road pricing, and VAHAN/Parivahan checks

## Query URL Parameters (Deep Links for Users)
AI agents can construct direct pre-filtered links using URL query parameters:
- `?city=bangalore` or `?city=hyderabad` — Scope to one city (`all` if omitted)
- `?view=all` — Show full market (default is curated Score 80+ under ₹4L & ≤80k km)
- `?q=<text>` — Multi-word search across make, model, variant, hub, fuel, RTO code (e.g., `?q=swift%20automatic`)
- `?min_p=<INR>&max_p=<INR>` — Price bounds in rupees (e.g., `?max_p=400000`)
- `?year=<YYYY>&max_km=<KM>&disc=<PCT>` — Minimum model year, max odometer, min savings %
- `?trans=automatic` or `manual` — Gearbox filter
- `?fuel=petrol,diesel,cng` — Comma-separated fuel types
- `?owners=1` or `1,2` — Owner history filter (`1`, `2`, `3+`)
- `?rto=local` or `out_of_state,bh` — RTO status (`local` avoids NOC & state road tax)
- `?brands=maruti,hyundai,honda` — Automaker filter
- `?sort=score|discount_desc|price_asc|price_desc|year_desc|km_asc`

## Live Snapshot Summary
- Total Verified Listings: {stats['total_cars']:,} ({", ".join(f"{slug.title()}: {cnt:,}" for slug, cnt in stats['cities'].items())})
- Score 80+ Top Deals: {len(top_deals):,} (Curated <= ₹4L & <= 80k km: {len(curated):,})
- RTO Breakdown: Local={rto_counts.get('local', 0):,}, Out-of-State={rto_counts.get('out_of_state', 0):,}, BH={rto_counts.get('bh', 0):,}, Check RC={rto_counts.get('unknown', 0):,}
"""
    with open(os.path.join(base_dir, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(llms_txt)

    # Top 120 Score 80+ deals balanced across all active cities for llms-full.txt
    active_city_slugs = list(stats["cities"].keys()) or ["bangalore"]
    per_city = max(10, 120 // len(active_city_slugs))
    city_buckets = []
    for slug in active_city_slugs:
        city_buckets.extend([c for c in top_deals if c["city_slug"] == slug][:per_city])
    sample_rows = sorted(city_buckets, key=lambda x: x["deal_score"], reverse=True)[:120]

    table_lines = [
        "| Score | City | Vehicle | Price (₹L) | On-Road (₹L) | Save | KM | Fuel | Gear | Owners | RTO | Hub | Link |",
        "|---:|---|---|---:|---:|---:|---:|---|---|---:|---|---|---|",
    ]
    for c in sample_rows:
        on_rd = f"₹{c['on_road_price_inr'] / 100000:.2f}L" if c["on_road_price_inr"] else "—"
        title_clean = c["title"].replace("|", "/")
        hub_short = _clean_hub(c["hub"], c["city"]).replace("|", "/")
        rto_disp = f"{c['rto_code'] or '?'} ({c['rto_status']})"
        table_lines.append(
            f"| {c['deal_score']} | {c['city']} | {title_clean} | ₹{c['price_lakhs']:.2f}L | {on_rd} | {c['savings_pct']}% | "
            f"{c['mileage_km']:,} | {c['fuel_type']} | {c['transmission']} | {c['owners']} | {rto_disp} | {hub_short} | [Listing]({c['url']}) |"
        )

    plat_md = "\n".join(f"- **{k}**: {v:,} cars" for k, v in plat_counts.most_common())
    makes_md = "\n".join(f"- **{m}**: {cnt:,} cars" for m, cnt in top_makes)

    llms_full_txt = f"""# BLR · HYD Car Radar — Full Market Context & Live Top Deals
Updated: {sync_human}
Canonical Site: {base_url}/
JSON Endpoints:
- Full Cars JSON ({stats['total_cars']:,} records): {base_url}/api/cars.json
- Top Deals JSON ({len(top_deals):,} records): {base_url}/api/top-deals.json
- Stats JSON: {base_url}/api/stats.json

## Market Breakdown
- **Total Vehicles**: {stats['total_cars']:,}
- **Bangalore**: {stats['cities']['bangalore']:,} listings
- **Hyderabad**: {stats['cities']['hyderabad']:,} listings
- **Score 80+ Deals**: {len(top_deals):,}
- **Curated (Score 80+, <= ₹4.0L, <= 80,000 km)**: {len(curated):,}

### By Platform
{plat_md}

### By Ownership History
- **1st Owner**: {owner_counts.get('1st', 0):,}
- **2nd Owner**: {owner_counts.get('2nd', 0):,}
- **3+ Owners**: {owner_counts.get('3+', 0):,}

### By RTO Registration Compliance
- **Local State RTO** (KA for Bangalore; TS/TG/pre-2014 AP for Hyderabad): {rto_counts.get('local', 0):,}
- **BH Series (All-India)**: {rto_counts.get('bh', 0):,}
- **Out-of-State (-12 pts score penalty — Form 28 NOC + state road tax risk)**: {rto_counts.get('out_of_state', 0):,}
- **Unknown / Check RC**: {rto_counts.get('unknown', 0):,}

### Top 12 Automakers
{makes_md}

## Top 120 Score 80+ Cars (Balanced Bangalore & Hyderabad Sample)
For all {stats['total_cars']:,} cars, fetch `{base_url}/api/cars.json`.

{chr(10).join(table_lines)}
"""
    with open(os.path.join(base_dir, "llms-full.txt"), "w", encoding="utf-8") as f:
        f.write(llms_full_txt)

    json_ld_script = build_json_ld_script(api_cars, stats, sync_iso)
    ssr_cards = render_ssr_cards_html(api_cars)
    return json_ld_script, ssr_cards
