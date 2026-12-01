#!/usr/bin/env python3
"""
Spinny Bangalore Deals Screener
Redesigned with rules from https://github.com/elayadesign/ai-design-skills
Visual System:
- Typography: Geist & Geist Mono, Tailwind type scale, named text styles, zero italics, text-wrap balance/pretty
- Palette: Strict dark tokens (#000000, #181818, #1F1F1F, #272727, #313131, #131209)
- Surface: Flat surfaces, zero background gradients, complete 4-sided borders
- Motion: cubic-bezier(0.22, 1, 0.36, 1), scroll reveals, tagline word-reveal (B11)
- Ergonomic Filters: Multi-faceted workbench, continuous price scrubbing, quick archetypes, active filter tags
"""

import json
import os
import shutil
from rto_utils import parse_rto_info, classify_location_zone, LOCATION_ZONES

DIR = os.path.dirname(os.path.abspath(__file__))
json_path = os.path.join(DIR, "clean_bangalore_cars.json")
if not os.path.exists(json_path):
    json_path = "/tmp/clean_bangalore_cars.json"

if os.path.exists(json_path):
    with open(json_path) as f:
        cars = json.load(f)
else:
    cars = []

alerts_path = os.path.join(DIR, "latest_alerts.json")
if not os.path.exists(alerts_path):
    alerts_path = "/tmp/latest_alerts.json"

if os.path.exists(alerts_path):
    with open(alerts_path) as f:
        alerts_list = json.load(f)
else:
    alerts_list = []

from datetime import datetime
mtime = os.path.getmtime(json_path) if os.path.exists(json_path) else None
if mtime:
    sync_dt = datetime.fromtimestamp(mtime)
    sync_time_str = sync_dt.strftime("%d %b, %I:%M %p")
else:
    sync_time_str = datetime.now().strftime("%d %b, %I:%M %p")

spinny_total = len([c for c in cars if c.get('platform') == 'Spinny'])
cars24_total = len([c for c in cars if c.get('platform') == 'Cars24'])
truwo_total = len([c for c in cars if c.get('platform') == 'Truwo'])
olx_total = len([c for c in cars if c.get('platform') == 'OLX'])
blr_total = len([c for c in cars if (c.get('city_slug') or 'bangalore') == 'bangalore'])
hyd_total = len([c for c in cars if c.get('city_slug') == 'hyderabad'])

import re

MODEL_ON_ROAD_BASE = {
    # Maruti Suzuki
    "alto 800": 420000, "alto k10": 520000, "alto": 440000, "a-star": 480000, "astar": 480000,
    "s-presso": 560000, "spresso": 560000, "s presso": 560000, "omni": 350000, "eeco": 620000,
    "wagon r": 680000, "wagonr": 680000, "new wagon-r": 720000, "celerio": 660000, "celerio x": 700000,
    "ignis": 760000, "swift": 840000, "swift dzire": 880000, "dzire": 880000, "baleno": 920000, "baleno rs": 1050000,
    "fronx": 1080000, "brezza": 1220000, "vitara brezza": 1150000, "grand vitara": 1650000, "jimny": 1550000,
    "scross": 1220000, "s-cross": 1220000, "s cross": 1220000, "ciaz": 1280000, "ertiga": 1250000, "xl6": 1480000,
    "ritz": 620000, "invicto": 3200000, "esteem": 450000, "zen": 380000, "zen estilo": 460000, "stingray": 550000,
    
    # Hyundai
    "eon": 440000, "santro": 590000, "santro xing": 450000, "i10": 620000, "grand i10": 780000,
    "grand i10 nios": 820000, "aura": 860000, "xcent": 820000, "getz": 480000,
    "i20": 950000, "elite i20": 950000, "i20 active": 1020000, "i20 n line": 1280000,
    "exter": 860000, "venue": 1180000, "venue n line": 1480000,
    "verna": 1480000, "creta": 1680000, "creta n line": 2150000, "alcazar": 2250000,
    "tucson": 3450000, "elantra": 2150000, "santa fe": 3100000, "kona": 2650000, "ioniq 5": 4900000,

    # Tata
    "nano": 280000, "tiago": 720000, "tiago nrg": 760000, "tiago ev": 950000,
    "tigor": 820000, "tigor ev": 1350000, "zest": 820000, "bolt": 720000, "indica": 480000, "indigo": 550000,
    "altroz": 880000, "altroz racer": 1150000, "punch": 820000, "punch ev": 1250000,
    "curvv": 1650000, "curvv ev": 2150000, "nexon": 1250000, "nexon ev": 1680000,
    "harrier": 2150000, "safari": 2350000, "hexa": 1850000, "aria": 1650000, "sierra": 1750000,

    # Honda
    "brio": 660000, "amaze": 890000, "jazz": 960000, "wr-v": 1180000, "city": 1520000,
    "br-v": 1280000, "mobilio": 1050000, "civic": 2450000, "cr-v": 3450000, "elevate": 1520000, "accord": 3800000,

    # Volkswagen & Skoda
    "polo": 950000, "cross polo": 1020000, "ameo": 860000, "vento": 1420000, "virtus": 1650000,
    "taigun": 1750000, "tiguan": 3950000, "t-roc": 2650000, "troc": 2650000, "passat": 3400000, "jetta": 1950000, "gti": 3200000,
    "fabia": 680000, "rapid": 1350000, "slavia": 1620000, "kushaq": 1720000, "kylaq": 1150000,
    "kodiaq": 4400000, "octavia": 3200000, "superb": 4100000, "yeti": 2100000,

    # Ford
    "figo": 750000, "new figo": 780000, "aspire": 860000, "figo aspire": 860000,
    "freestyle": 890000, "fiesta": 950000, "fiesta classic": 750000, "classic": 750000, "fusion": 720000,
    "ecosport": 1180000, "endeavour": 4100000, "mustang": 8500000,

    # Toyota
    "etios liva": 750000, "etios": 850000, "glanza": 920000, "yaris": 1280000, "rumion": 1280000,
    "urban cruiser": 1220000, "urban cruiser taisor": 1150000, "taisor": 1150000,
    "urban cruiser hyryder": 1720000, "hyryder": 1720000,
    "corolla": 1650000, "corolla altis": 2150000, "camry": 4900000, "prius": 4400000,
    "innova": 1850000, "innova crysta": 2750000, "innova hycross": 3150000, "qualis": 550000,
    "fortuner": 4600000, "fortuner legender": 5300000, "hilux": 3800000, "land cruiser": 24000000, "vellfire": 14500000,

    # Renault & Nissan & Datsun
    "kwid": 560000, "triber": 840000, "kiger": 890000, "captur": 1380000, "lodgy": 1180000,
    "duster": 1320000, "pulse": 680000, "scala": 980000, "fluence": 1650000, "koleos": 2800000,
    "magnite": 860000, "micra": 720000, "micra active": 620000, "kicks": 1380000, "terrano": 1350000, "sunny": 1020000, "evalia": 1050000,
    "redi-go": 420000, "redi go": 420000, "redigo": 420000, "datsun go": 520000, "datsun go plus": 580000, "go": 520000, "go plus": 580000,

    # Kia
    "sonet": 1250000, "seltos": 1720000, "carens": 1550000, "syros": 1350000, "carnival": 3800000, "ev6": 6800000, "ev9": 14000000,

    # Mahindra
    "kuv100": 780000, "kuv 100": 780000, "xuv300": 1250000, "xuv 300": 1250000, "3xo": 1250000, "xuv 3xo": 1250000,
    "xuv400": 1950000, "thar": 1680000, "thar roxx": 1950000, "scorpio": 1680000, "scorpio classic": 1680000, "scorpio n": 2100000, "scorpio-n": 2100000,
    "xuv500": 1850000, "xuv700": 2450000, "bolero": 1080000, "bolero neo": 1120000, "bolero neo plus": 1250000,
    "tuv300": 1050000, "tuv 300": 1050000, "marazzo": 1750000, "nuvosport": 1020000, "xylo": 1050000,
    "verito": 780000, "verito vibe": 720000, "e2o": 750000, "e2o plus": 820000, "willys": 450000, "major": 450000,

    # MG
    "comet": 850000, "comet ev": 850000, "windsor": 1550000, "windsor ev": 1550000,
    "astor": 1520000, "hector": 1980000, "hector plus": 2150000, "zs ev": 2450000, "gloster": 4250000,

    # Jeep
    "compass": 2750000, "meridian": 3750000, "wrangler": 7500000, "grand cherokee": 9200000,

    # Chevrolet & Fiat
    "beat": 520000, "spark": 420000, "sail": 680000, "sail uva": 620000, "aveo": 650000, "aveo u-va": 550000,
    "optra": 950000, "optra magnum": 1050000, "cruze": 1650000, "enjoy": 850000, "tavera": 980000, "captiva": 2650000, "trailblazer": 2950000,
    "punto": 720000, "grand punto": 720000, "punto evo": 760000, "avventura": 880000, "linea": 1080000, "palio": 480000, "premier padmini": 250000,

    # Citroen
    "c3": 780000, "e c3": 1250000, "ec3": 1250000, "c3 aircross": 1350000, "basalt": 1280000, "c5 aircross": 4200000,

    # Luxury - BMW
    "2 series": 5400000, "2 series gran coupe": 5400000, "3 series": 6800000, "3 series gt": 6500000,
    "3 series gran limousine": 7400000, "320d": 6500000, "330i": 6800000, "m340i": 8500000,
    "5 series": 8800000, "520d": 8500000, "530d": 9500000, "6 series": 9500000, "6 series gt": 9500000,
    "7 series": 21000000, "i7": 23500000, "x1": 5900000, "ix1": 7400000, "x3": 8200000, "ix3": 9200000,
    "x4": 8800000, "x5": 12500000, "x6": 13500000, "x7": 16500000, "ix": 14500000, "z4": 10500000, "m2": 11500000,

    # Luxury - Mercedes-Benz
    "a-class": 5400000, "a class": 5400000, "b-class": 4200000, "b class": 4200000, "cla": 4800000,
    "c-class": 7200000, "c class": 7200000, "e-class": 9500000, "e class": 9500000,
    "s-class": 22000000, "s class": 22000000, "maybach": 32000000, "v-class": 12500000, "sl-class": 16500000,
    "gla": 6000000, "glb": 7400000, "glc": 8800000, "gle": 12500000, "gls": 16500000, "g-class": 28500000,
    "eqb": 8200000, "eqe": 14500000, "eqs": 18500000,

    # Luxury - Audi
    "a3": 4200000, "a4": 5800000, "a6": 8200000, "a7": 9800000, "a8": 16500000, "a8l": 17500000,
    "q2": 4500000, "q3": 5600000, "q5": 8200000, "q7": 11500000, "q8": 14500000, "e-tron": 13500000,

    # Luxury - Jaguar, Land Rover, Volvo, Porsche, others
    "xe": 6200000, "xf": 8500000, "xj": 13500000, "f-pace": 9200000, "f pace": 9200000, "f type": 14500000,
    "discovery sport": 8500000, "discovery": 11500000, "freelander": 5200000, "freelander 2": 5200000,
    "range rover evoque": 8500000, "evoque": 8500000, "range rover velar": 11500000, "velar": 11500000,
    "range rover sport": 21000000, "range rover": 32000000, "defender": 13500000,
    "s60": 5500000, "s90": 8500000, "xc40": 5800000, "xc40 recharge": 6500000, "xc60": 8500000, "xc90": 13000000,
    "macan": 11500000, "cayenne": 18500000, "panamera": 21000000, "911": 24000000, "boxster": 10500000,
    "countryman": 5200000, "cooper": 4800000,
    "lexus es": 7200000, "lexus nx": 7800000, "lexus rx": 11500000, "lexus lm": 24500000,
    "levante": 18500000, "ghibli": 15500000, "portofino": 48000000, "ghost": 45000000, "gurkha": 1850000
}

BRAND_BASE_FALLBACK = {
    "rolls-royce": 45000000, "ferrari": 45000000, "lamborghini": 35000000, "bentley": 38000000,
    "porsche": 14500000, "maserati": 16500000, "lexus": 8500000, "land rover": 11500000, "range rover": 16500000,
    "jaguar": 8500000, "mercedes-benz": 7500000, "mercedes": 7500000, "bmw": 7200000, "audi": 6800000, "volvo": 7500000,
    "mini": 4800000, "jeep": 3200000, "byd": 3600000, "isuzu": 2600000, "force motors": 1850000, "force": 1850000,
    "toyota": 1750000, "mahindra": 1650000, "mg": 1850000, "mg motor": 1850000, "mg motors": 1850000,
    "kia": 1550000, "volkswagen": 1450000, "skoda": 1450000, "honda": 1350000, "hyundai": 1250000,
    "tata": 1250000, "ford": 1250000, "renault": 950000, "nissan": 950000, "citroen": 1050000,
    "maruti suzuki": 880000, "maruti": 880000, "fiat": 850000, "chevrolet": 720000, "datsun": 480000
}

_SORTED_ITEMS = sorted(MODEL_ON_ROAD_BASE.items(), key=lambda x: len(x[0]), reverse=True)


def estimate_bangalore_on_road(make, model, variant, year, transmission, fuel_type=None, price=0, city_slug="bangalore"):
    m_clean = (model or "").lower().strip()
    make_clean = (make or "").lower().strip()
    v_clean = (variant or "").lower().strip()
    full_text = f"{make_clean} {m_clean} {v_clean}".strip()

    base = None
    # 1. Match specifically against model name first
    for k, v in _SORTED_ITEMS:
        pattern = r'(?:\b|_|^)' + re.escape(k) + r'(?:\b|_|$)'
        if re.search(pattern, m_clean):
            base = v
            break

    # 2. Match against full_text with word boundaries
    if not base:
        for k, v in _SORTED_ITEMS:
            pattern = r'(?:\b|_|^)' + re.escape(k) + r'(?:\b|_|$)'
            if re.search(pattern, full_text):
                base = v
                break

    # 3. Fallback to brand base
    if not base:
        for bk, bv in BRAND_BASE_FALLBACK.items():
            if bk in make_clean or make_clean in bk:
                base = bv
                break
        if not base:
            base = 950000

    # Year adjustment (Historical inflation relative to 2024 new car baseline)
    car_yr = year or 2018
    diff = car_yr - 2024
    yr_mult = max(0.68, min(1.08, 1.0 + (diff * 0.025)))

    # Variant adjustment (top spec vs base)
    v_mult = 1.0
    if any(top in v_clean for top in [
        "zxi+", "zxi plus", "zx+", "zx plus", "asta (o)", "asta opt", "alpha", "alpha plus",
        "titanium+", "titanium plus", "highline plus", "gt line", "gt-line", "gtx+", "gtx plus",
        "xz+", "xz plus", "xza+", "xza plus", "luxury line", "m sport", "top model", "tekna",
        "ax7", "ax7l", "sharp", "savvy", "legender", "rubicon", "longitude"
    ]):
        v_mult = 1.15
    elif any(mid in v_clean for mid in [
        "zxi", "vxi", "asta", "sportz", "delta", "zeta", "titanium", "highline", "comfortline",
        "trendline", "vx", "zx", "xz", "xt", "htx", "gt", "super", "smart", "pure", "adventure"
    ]):
        v_mult = 1.06

    # Powertrain adjustments:
    # Strong Hybrid
    if "hybrid" in v_clean or "strong hybrid" in full_text:
        v_mult += 0.20
    # Turbo engines
    elif "turbo" in v_clean or "tgdi" in v_clean or "tsi" in v_clean:
        v_mult += 0.10
    # 4WD / AWD
    if "4x4" in v_clean or "4wd" in v_clean or "awd" in v_clean or "4x4" in full_text:
        v_mult += 0.12

    # Transmission adjustment
    t_mult = 1.0
    t_lower = (transmission or "").lower()
    if any(a in t_lower for a in ["auto", "amt", "cvt", "dsg", "at", "dct", "tc"]) or any(a in v_clean for a in ["amt", "cvt", "dsg", "at", "dct", "automatic"]):
        t_mult = 1.08

    # Fuel type adjustment (diesel costs more on road due to tax & engine cost)
    f_mult = 1.0
    f_lower = (fuel_type or "").lower()
    if "diesel" in f_lower or "diesel" in full_text:
        f_mult = 1.07

    city_mult = 0.98 if (city_slug or "").lower() == "hyderabad" else 1.0
    est = base * yr_mult * v_mult * t_mult * f_mult * city_mult
    est = round(est / 10000) * 10000

    # Ensure on-road is strictly above used car asking price
    p = price or 0
    if est <= p * 1.08:
        age = max(1, 2026 - car_yr)
        est = round((p * max(1.18, 1.0 + (age * 0.05))) / 10000) * 10000

    return est


# Backwards compatibility alias
estimate_original_retail = estimate_bangalore_on_road


def get_ownership_review(make, model, fuel, trans, year):
    m_lower = (make or "").lower().strip()
    mod_lower = (model or "").lower().strip()
    f_lower = (fuel or "petrol").lower().strip()
    t_lower = (trans or "manual").lower().strip()
    is_auto = any(x in t_lower for x in ["auto", "amt", "cvt", "dsg", "at", "dct"])
    is_diesel = "diesel" in f_lower
    is_cng = "cng" in f_lower

    city_mpg = "12-14 km/l"
    hwy_mpg = "17-19 km/l"
    maint = "₹5,000 - ₹7,000 / yr"
    ride = "Balanced suspension over city potholes; 170mm ground clearance clears normal Bangalore humps."
    issues = "Inspect clutch wear in stop-and-go traffic; check front suspension bushes and brake pads."
    verdict = "Practical daily Bangalore commuter with steady parts availability and reliable resale liquidity."

    if "kwid" in mod_lower:
        city_mpg = "13-15 km/l" if not is_auto else "12-14 km/l"
        hwy_mpg = "19-21 km/l"
        maint = "₹4,000 - ₹5,500 / yr"
        ride = "184mm class-leading ground clearance clears severe Bangalore speed breakers with zero scraping."
        issues = "AMT gearbox exhibits noticeable shift lag in Silk Board crawl; inspect front lower arm bushes and AC cooling."
        verdict = "Best low-budget first car for narrow residential streets in Bangalore with low upkeep cost."
    elif "triber" in mod_lower:
        city_mpg = "11-13 km/l"
        hwy_mpg = "16-18 km/l"
        maint = "₹5,000 - ₹6,500 / yr"
        ride = "182mm ground clearance with long suspension travel absorbs bad roads; modular 7-seater flexibility."
        issues = "1.0L engine feels underpowered with full 7-passenger load on steep flyovers; verify clutch health."
        verdict = "Unbeatable space-per-rupee for Bangalore families needing 7-seater capability on a tight budget."
    elif "swift" in mod_lower or "dzire" in mod_lower:
        city_mpg = "13-15 km/l" if not is_diesel else "16-18 km/l"
        hwy_mpg = "19-22 km/l" if not is_diesel else "22-25 km/l"
        maint = "₹4,500 - ₹6,000 / yr"
        ride = "Plush low-speed damping over broken tarmac; 163mm ground clearance needs gentle angling on huge humps."
        issues = "Steering column rattle over rumble strips; inspect clutch plate wear from bumper-to-bumper ORR crawling."
        verdict = "Bangalore's gold standard commuter: instant parts availability at any FNG and fastest resale turnaround."
    elif "baleno" in mod_lower or "glanza" in mod_lower:
        city_mpg = "13-15 km/l"
        hwy_mpg = "19-21 km/l"
        maint = "₹4,500 - ₹6,000 / yr"
        ride = "Wide, airy cabin with light steering effortless in Bangalore traffic; supple low-speed ride."
        issues = "Thin sheet metal prone to minor city door dings; check lower suspension arm ball joints."
        verdict = "Superb rear seat legroom and low running costs make it an ideal family hatchback for daily city use."
    elif "wagon r" in mod_lower or "wagonr" in mod_lower:
        city_mpg = "14-16 km/l" if not is_cng else "22-25 km/kg"
        hwy_mpg = "19-22 km/l"
        maint = "₹3,500 - ₹5,000 / yr"
        ride = "Tall-boy upright seating gives commanding visibility in tight traffic; easy ingress/egress for elderly."
        issues = "Body roll on highway turns; AMT actuator can get jerky in peak summer traffic if fluid is old."
        verdict = "The ultimate stress-free Bangalore city runabout with negligible maintenance and highest fuel efficiency."
    elif "alto" in mod_lower:
        city_mpg = "15-18 km/l"
        hwy_mpg = "21-24 km/l"
        maint = "₹3,000 - ₹4,500 / yr"
        ride = "Compact footprint fits the tightest parking spots in Malleshwaram or Indiranagar; basic suspension."
        issues = "Lightweight steering lacks highway feel; inspect tyre wear and front wheel bearings."
        verdict = "Lowest cost-of-ownership car in India. Unmatched fuel economy and practically free maintenance."
    elif "i10" in mod_lower or "grand i10" in mod_lower:
        city_mpg = "11-13 km/l"
        hwy_mpg = "16-18 km/l"
        maint = "₹5,000 - ₹7,000 / yr"
        ride = "Refined 4-cylinder engine with whisper-quiet cabin insulation; very light clutch for Bangalore traffic."
        issues = "Steering column coupling bush wear causes dull thuds; clutch life typically 40k-50k km in heavy traffic."
        verdict = "Premium interior feel and smooth refinement make it one of the most comfortable daily hatchbacks."
    elif "i20" in mod_lower:
        city_mpg = "10-12 km/l" if not is_diesel else "14-16 km/l"
        hwy_mpg = "15-17 km/l" if not is_diesel else "19-22 km/l"
        maint = "₹6,000 - ₹8,000 / yr"
        ride = "Solid European-like highway composure and well-damped suspension; comfortable rear bench with rear AC vents."
        issues = "Slightly thirsty 1.2L petrol in Silk Board traffic (9-10 km/l); check steering rack end play."
        verdict = "Feature-packed premium hatchback that feels like a segment above on Mysore highway road trips."
    elif "creta" in mod_lower or "seltos" in mod_lower:
        city_mpg = "10-12 km/l" if not is_diesel else "14-16 km/l"
        hwy_mpg = "15-17 km/l" if not is_diesel else "19-21 km/l"
        maint = "₹7,500 - ₹10,000 / yr"
        ride = "190mm ground clearance floats effortlessly over potholed roads; high seating posture intimidates auto-rickshaws."
        issues = "Clutch hardness on manual variants; check brake pad wear and suspension stabilizer links."
        verdict = "Bangalore's most popular compact SUV for a reason: high prestige, zero scraping, and top-tier resale value."
    elif "venue" in mod_lower or "sonet" in mod_lower:
        city_mpg = "11-13 km/l"
        hwy_mpg = "16-18 km/l"
        maint = "₹6,000 - ₹8,500 / yr"
        ride = "195mm ground clearance handles monsoon flooding and giant speed breakers with absolute confidence."
        issues = "Slightly stiff rear suspension on sharp potholes; DCT automatic can heat up in standstill traffic."
        verdict = "Compact footprint with true SUV stance. Easy to park in Whitefield tech parks while soaking up cratered roads."
    elif "nexon" in mod_lower:
        city_mpg = "11-13 km/l" if not is_diesel else "15-17 km/l"
        hwy_mpg = "16-18 km/l" if not is_diesel else "20-22 km/l"
        maint = "₹6,000 - ₹8,500 / yr"
        ride = "5-Star Global NCAP safety tank with 209mm ground clearance; impervious to Bangalore's worst potholes."
        issues = "AMT gearbox feels jerky between 1st and 2nd gear; touchscreen infotainment occasionally lags."
        verdict = "Heavy-duty road safety and rugged suspension make it the ultimate crater-proof Bangalore city SUV."
    elif "tiago" in mod_lower or "tigor" in mod_lower:
        city_mpg = "12-14 km/l"
        hwy_mpg = "18-20 km/l"
        maint = "₹5,000 - ₹7,000 / yr"
        ride = "Solid build quality that feels much safer than Maruti rivals; stable at highway speeds."
        issues = "3-cylinder engine vibration at idle; check power window switches and front suspension bushes."
        verdict = "Safe, sturdy entry hatchback that offers great value and peace of mind on both city and highway trips."
    elif "altroz" in mod_lower:
        city_mpg = "12-14 km/l"
        hwy_mpg = "17-19 km/l"
        maint = "₹5,500 - ₹7,500 / yr"
        ride = "5-Star safety chassis with doors opening 90 degrees; planted European high-speed stability."
        issues = "Naturally aspirated petrol feels relaxed on overtakes; verify clutch cable smoothness."
        verdict = "Top choice for safety-conscious buyers wanting a stylish, rock-solid premium hatchback."
    elif "city" in mod_lower:
        city_mpg = "10-12 km/l"
        hwy_mpg = "16-18 km/l"
        maint = "₹6,500 - ₹9,000 / yr"
        ride = "Silky 1.5L i-VTEC petrol engine is an absolute mechanical masterpiece; sofa-grade rear seat comfort."
        issues = "Soft rear suspension bottoms out on tall Bangalore unscientific speed breakers with 4 adults onboard."
        verdict = "Timeless executive sedan. Engine will easily outlast 200,000 km with basic annual fluid changes."
    elif "amaze" in mod_lower:
        city_mpg = "12-14 km/l"
        hwy_mpg = "17-20 km/l"
        maint = "₹5,000 - ₹7,000 / yr"
        ride = "Huge 420L boot and comfortable suspension; CVT automatic is butter-smooth in crawling traffic."
        issues = "Lightweight steering at triple digit speeds; check brake disc rotor scoring."
        verdict = "Extremely reliable compact sedan with Honda mechanical dependability and stress-free ownership."
    elif "polo" in mod_lower or "vento" in mod_lower:
        city_mpg = "10-12 km/l"
        hwy_mpg = "15-18 km/l"
        maint = "₹9,000 - ₹14,000 / yr"
        ride = "Enthusiast's benchmark: laser-precise steering, tank-like door thud, and peerless highway stability."
        issues = "ABS wheel sensors fail frequently (₹2,500/wheel); verify DSG dual-clutch transmission history if automatic."
        verdict = "Driver's delight. Higher annual maintenance than Maruti, but unmatched driving pleasure and road feel."
    elif "ecosport" in mod_lower:
        city_mpg = "11-13 km/l" if not is_diesel else "14-16 km/l"
        hwy_mpg = "15-17 km/l" if not is_diesel else "19-21 km/l"
        maint = "₹7,000 - ₹10,000 / yr"
        ride = "200mm ground clearance with dynamic sporty steering; feels indestructible over rough patches."
        issues = "Ford official service exists but parts take 3-5 days to arrive; inspect timing belt condition on Dragon petrols."
        verdict = "Original compact SUV with rock-solid dynamics. Tremendous second-hand value if serviced regularly."
    elif "xuv" in mod_lower or "scorpio" in mod_lower or "thar" in mod_lower:
        city_mpg = "9-11 km/l"
        hwy_mpg = "13-15 km/l"
        maint = "₹8,000 - ₹12,000 / yr"
        ride = "High-perch road commanding presence; ladder frame or monocoque clears any floodwater or crater effortlessly."
        issues = "Heavy clutch pedal in bumper-to-bumper traffic; check suspension lower ball joints and brake pad life."
        verdict = "Mighty road presence and supreme durability for rough weekend excursions and long touring."
    elif "duster" in mod_lower or "kiger" in mod_lower:
        city_mpg = "12-14 km/l"
        hwy_mpg = "17-19 km/l"
        maint = "₹5,500 - ₹7,500 / yr"
        ride = "Magic carpet ride: absorbs cratered roads and broken tarmac better than cars twice its price."
        issues = "Plastic interior trim rattles over time; check AC cooling efficiency and clutch hydraulics."
        verdict = "Best suspension setup for Bangalore's worst roads. Glides over potholes without shaking the cabin."

    return {
        "fuel_economy": f"{city_mpg} (BLR City) · {hwy_mpg} (Highway)",
        "annual_maintenance": maint,
        "ride_comfort": ride,
        "known_issues": issues,
        "bangalore_verdict": verdict
    }


def calculate_score_and_breakdown(car, orig_retail, discount_pct):
    km = car.get("mileage", 100000)
    year = car.get("make_year", 2015)
    price = car.get("price", 500000)
    is_assured = car.get("category") in ["assured", "verified"] or car.get("platform") in ["Truwo", "OLX"]
    make = (car.get("make") or "").lower()

    factors = []
    base_score = 40
    factors.append({
        "pillar": "Base Inventory Baseline",
        "detail": "Verified clear title & documentation",
        "pts": "+40 pts",
        "type": "base"
    })

    # 1. Mileage Health
    if km <= 25000:
        km_pts = 24
        km_desc = f"Ultra-low odometer ({km//1000}k km) · pristine engine health"
    elif km <= 40000:
        km_pts = 18
        km_desc = f"Low mileage ({km//1000}k km) · well below market wear"
    elif km <= 60000:
        km_pts = 12
        km_desc = f"Moderate mileage ({km//1000}k km) · healthy mechanical life"
    elif km <= 80000:
        km_pts = 6
        km_desc = f"Standard city mileage ({km//1000}k km)"
    else:
        km_pts = -8
        km_desc = f"High mileage ({km//1000}k km) · nearing major suspension service"
    factors.append({
        "pillar": "Odometer & Engine Wear",
        "detail": km_desc,
        "pts": f"{'+' if km_pts > 0 else ''}{km_pts} pts",
        "type": "pos" if km_pts > 0 else "neg"
    })

    # 2. Year & Generation
    if year >= 2021:
        yr_pts = 20
        yr_desc = f"Modern {year} model · BS6 Phase 2 era & updated safety"
    elif year >= 2019:
        yr_pts = 16
        yr_desc = f"Recent {year} generation · BS6 compliant & low age wear"
    elif year >= 2017:
        yr_pts = 11
        yr_desc = f"Solid {year} manufacture · modern chassis"
    elif year >= 2015:
        yr_pts = 5
        yr_desc = f"{year} model · mid-life depreciation curve"
    else:
        yr_pts = -6
        yr_desc = f"{year} vintage · older generation approaching 15-year fitness"
    factors.append({
        "pillar": "Vehicle Age & Generation",
        "detail": yr_desc,
        "pts": f"{'+' if yr_pts > 0 else ''}{yr_pts} pts",
        "type": "pos" if yr_pts > 0 else "neg"
    })

    # 3. Price Discount vs New City On-Road Price
    city_name = car.get("city") or "Bangalore"
    if discount_pct >= 55:
        disc_pts = 18
        disc_desc = f"Steep {discount_pct}% discount vs ₹{orig_retail/100000:.2f}L new on-road price"
    elif discount_pct >= 45:
        disc_pts = 14
        disc_desc = f"High {discount_pct}% savings vs ₹{orig_retail/100000:.2f}L new on-road price"
    elif discount_pct >= 35:
        disc_pts = 9
        disc_desc = f"Healthy {discount_pct}% savings from new {city_name} on-road price"
    else:
        disc_pts = 4
        disc_desc = f"{discount_pct}% savings vs new {city_name} on-road price"
    factors.append({
        "pillar": f"{city_name} On-Road Price Savings",
        "detail": disc_desc,
        "pts": f"+{disc_pts} pts",
        "type": "pos"
    })

    # 4. Certification & Warranty
    if car.get("platform") == "Truwo":
        cert_pts = 14
        cert_desc = "Truwo Verified · Direct owner 200-pt inspection & title check"
    elif car.get("platform") == "OLX":
        cert_pts = 10
        cert_desc = "OLX Direct Seller · Zero dealer markup & private seller pricing"
    elif is_assured:
        cert_pts = 14
        cert_desc = "Certified Assured · 200-pt mechanical inspection & 1-year warranty"
    else:
        cert_pts = 4
        cert_desc = "Standard verification checklist · independent inspection recommended"
    factors.append({
        "pillar": "Warranty & Inspection",
        "detail": cert_desc,
        "pts": f"+{cert_pts} pts",
        "type": "pos"
    })

    # 5. Sweet spot / Brand liquidity
    extra_pts = 0
    sweet_reasons = []
    if year >= 2018 and km <= 40000:
        extra_pts += 5
        sweet_reasons.append("post-2018 under 40k km")
    if any(m in make for m in ["maruti", "hyundai", "honda", "toyota"]):
        extra_pts += 4
        sweet_reasons.append("trusted brand with easy resale & parts")
    dealer_bench = car.get("dealer_benchmark_price")
    if dealer_bench and dealer_bench > price:
        dealer_save = dealer_bench - price
        if dealer_save >= 50000:
            extra_pts += 4
            sweet_reasons.append(f"₹{dealer_save//1000}k below local dealer price")
    if extra_pts > 0:
        factors.append({
            "pillar": f"{city_name} Popular Demand",
            "detail": f"Great combination: {', '.join(sweet_reasons)}",
            "pts": f"+{extra_pts} pts",
            "type": "pos"
        })

    # 6. RTO Registration & Inter-State Road Tax Compliance
    rto_status = car.get("rto_status") or "unknown"
    rto_code = car.get("rto_code") or ""
    rto_state = car.get("rto_state") or ""
    rto_pts = 0
    if rto_status == "out_of_state":
        rto_pts = -12
        factors.append({
            "pillar": "Out-of-State RTO Tax & NOC Risk",
            "detail": f"{rto_code} ({rto_state}) · Requires Form 28 NOC & ~12-18% {city_name} road tax re-registration",
            "pts": f"{rto_pts} pts",
            "type": "neg"
        })
    elif rto_status == "bh":
        rto_pts = 2
        factors.append({
            "pillar": "RTO & Registration Status",
            "detail": "BH Series · Valid All-India, zero inter-state road tax liability",
            "pts": "+2 pts",
            "type": "pos"
        })
    elif rto_status == "local":
        rto_pts = 2
        factors.append({
            "pillar": "RTO & Registration Status",
            "detail": f"Local {rto_code} ({rto_state}) · Clean local transfer, no NOC/re-tax needed",
            "pts": "+2 pts",
            "type": "pos"
        })

    positive_capped = min(99, base_score + km_pts + yr_pts + disc_pts + cert_pts + extra_pts)
    final_score = min(99, max(40, positive_capped + rto_pts))

    if final_score >= 80:
        deal_grade = "TOP DEAL"
    elif final_score >= 68:
        deal_grade = "VALUE PICK"
    else:
        deal_grade = "FAIR"

    top_pos = [f["pillar"] for f in factors if f["type"] == "pos"][:2]
    rationale = f"Rated {final_score}/100 primarily driven by {', '.join(top_pos).lower()}."
    return final_score, deal_grade, factors, rationale


# Ensure consistent deal scoring, pricing intelligence, score breakdowns & ownership reviews
for c in cars:
    if not c.get("platform"):
        if str(c.get("id", "")).startswith("olx_") or "olx.in" in c.get("url", ""):
            c["platform"] = "OLX"
        elif str(c.get("id", "")).startswith("truwo_") or "truwo.ai" in c.get("url", ""):
            c["platform"] = "Truwo"
        elif str(c.get("id", "")).startswith("c24_") or "cars24.com" in c.get("url", ""):
            c["platform"] = "Cars24"
        else:
            c["platform"] = "Spinny"
    year = c.get("make_year", 2012)
    km = c.get("mileage", 100000)
    price = c.get("price", 500000)
    is_assured = c.get("category") == "assured"

    # Normalize city metadata
    city_slug = (c.get("city_slug") or "").lower()
    if not city_slug:
        hub_low = (c.get("hub") or "").lower()
        city_slug = "hyderabad" if ("hyderabad" in hub_low or "secunderabad" in hub_low or "ts" in (c.get("rto_code") or "").lower()) else "bangalore"
    c["city_slug"] = city_slug
    c["city"] = c.get("city") or ("Hyderabad" if city_slug == "hyderabad" else "Bangalore")

    # Classify canonical neighborhood / hub zone for Location filter
    loc_zone_id, loc_zone_label = classify_location_zone(c.get("hub"), city_slug=city_slug)
    c["location_zone"] = loc_zone_id
    c["location_zone_label"] = loc_zone_label

    # Normalize & clean RTO info
    raw_rto = c.get("rto_code") or ""
    if c.get("platform") == "OLX" and raw_rto.startswith(("OR", "AS")):
        raw_rto = ""
    if raw_rto or not c.get("rto_status"):
        rto_info = parse_rto_info(
            raw_rto=raw_rto,
            city_slug=city_slug,
            year=year,
            registered_place=c.get("rto_location"),
            registration_state=c.get("rto_state"),
        )
        c["rto_code"] = rto_info["rto_code"]
        c["rto_state"] = rto_info["rto_state"]
        c["rto_location"] = rto_info["rto_location"]
        c["rto_status"] = rto_info["rto_status"]
        c["rto_note"] = rto_info["rto_note"]

    # City On-Road Benchmark (Accounting for Karnataka/Telangana RTO tax ~12-19%, insurance, year & variant)
    orig_p = estimate_bangalore_on_road(
        c.get("make"), c.get("model"), c.get("variant"), year,
        c.get("transmission"), c.get("fuel_type"), price, city_slug=city_slug
    )
    c["orig_retail_price"] = orig_p
    discount_pct = max(5, min(85, round((1.0 - (price / orig_p)) * 100)))
    c["retail_discount_pct"] = discount_pct

    # Score calculation and breakdown
    final_score, deal_grade, score_factors, score_rationale = calculate_score_and_breakdown(c, orig_p, discount_pct)
    c["deal_score"] = final_score
    c["deal_grade"] = deal_grade
    c["is_top_deal"] = final_score >= 80
    c["score_breakdown"] = score_factors
    c["score_rationale"] = score_rationale

    # Ensure owners field is integer
    raw_owners = c.get("owners")
    if raw_owners is not None and str(raw_owners).isdigit() and int(raw_owners) > 0:
        c["owners"] = int(raw_owners)
    else:
        # Fallback based on age & category
        c["owners"] = 1 if year >= 2020 else (2 if year >= 2015 else 3)

    # Ownership review
    c["ownership_review"] = get_ownership_review(c.get("make"), c.get("model"), c.get("fuel_type"), c.get("transmission"), year)

    # Strip any assumed/synthetic verification data
    c.pop("verification", None)

    # Fixed price - Spinny and Cars24 operate on no-negotiation fixed pricing
    c.pop("negotiable_price", None)
    c.pop("negotiable_savings", None)

    pros = c.get("analysis", {}).get("pros", [])
    if pros:
        c["verdict"] = pros[0]
    else:
        c["verdict"] = c["ownership_review"]["bangalore_verdict"]

# Sort globally by deal_score so out-of-state cars settle appropriately in rank
cars.sort(key=lambda x: x.get("deal_score", 0), reverse=True)

with open(json_path, "w") as fp:
    json.dump(cars, fp, indent=2)

# Build compact embedded dataset (excludes unused ownership_review blobs) for ultra-fast browser load
embed_cars = [{k: v for k, v in c.items() if k != "ownership_review"} for c in cars]
cars_json = json.dumps(embed_cars, separators=(",", ":"))
alerts_json = json.dumps(alerts_list, separators=(",", ":"))
loc_zones_json = json.dumps({
    city: [{"id": zid, "label": zlbl} for zid, zlbl, _ in items] + [{"id": "blr_other" if city == "bangalore" else "hyd_other", "label": "Other Bangalore Areas" if city == "bangalore" else "Other Hyderabad Areas"}]
    for city, items in LOCATION_ZONES.items()
}, separators=(",", ":"))

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate" />
  <meta http-equiv="Pragma" content="no-cache" />
  <meta http-equiv="Expires" content="0" />

  <!-- Primary Meta Tags -->
  <title>Bangalore Car Radar — Honest Ratings &amp; Best Pre-Owned Deals</title>
  <meta name="title" content="Bangalore Car Radar — Honest Ratings &amp; Best Pre-Owned Deals">
  <meta name="description" content="Find verified used cars in Bangalore from Spinny, Cars24, Truwo, and OLX. Transparent prices, honest inspection checks, and live price deal ratings.">
  <meta name="keywords" content="Bangalore used cars, Spinny Bangalore, Cars24 Bangalore, Truwo Bangalore, OLX cars Bangalore, pre-owned cars, cars under 4 lakhs, used car deals, Bangalore car valuation">
  <meta name="author" content="Bangalore Car Radar">
  <meta name="robots" content="index, follow">

  <!-- Mobile, PWA & Browser Theme -->
  <meta name="theme-color" content="#F8FAFC" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#09090B" media="(prefers-color-scheme: dark)">
  <meta name="color-scheme" content="light dark">
  <meta name="mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="default">
  <meta name="apple-mobile-web-app-title" content="Bangalore Car Radar">
  <meta name="application-name" content="Bangalore Car Radar">
  <meta name="format-detection" content="telephone=no">

  <!-- Favicons & App Icons -->
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32x32.png">
  <link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
  <link rel="icon" href="favicon.ico" sizes="any">
  <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">
  <link rel="manifest" href="site.webmanifest">

  <!-- Open Graph / Facebook -->
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://kiranpuli.github.io/bangalore-car-radar/">
  <meta property="og:title" content="Bangalore Car Radar — Curated Used Cars, Honest Prices &amp; Deal Finder">
  <meta property="og:description" content="Find the best verified used cars in Bangalore across Spinny, Cars24, Truwo, and OLX with honest price checks, fair value scores, and instant deal alerts.">
  <meta property="og:image" content="https://kiranpuli.github.io/bangalore-car-radar/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="Bangalore Car Radar Preview">
  <meta property="og:site_name" content="Bangalore Car Radar">
  <meta property="og:locale" content="en_IN">

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:url" content="https://kiranpuli.github.io/bangalore-car-radar/">
  <meta name="twitter:title" content="Bangalore Car Radar — Curated Used Cars, Honest Prices &amp; Deal Finder">
  <meta name="twitter:description" content="Find the best verified used cars in Bangalore across Spinny, Cars24, Truwo, and OLX with honest price checks, fair value scores, and instant deal alerts.">
  <meta name="twitter:image" content="https://kiranpuli.github.io/bangalore-car-radar/og-image.png">
  <meta name="twitter:image:alt" content="Bangalore Car Radar Preview">

  <!-- Typography Preconnect -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
  
  <script>
    (function() {
      try {
        var saved = localStorage.getItem('app_theme');
        var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
        var theme = saved || (prefersDark ? 'dark' : 'light');
        document.documentElement.setAttribute('data-theme', theme);
      } catch(e) {}
    })();
  </script>

  <style>
    /*
      Visual System: Playful, Human-Centered, Dual-Theme (Light & Dark)
      - Primary Type: Plus Jakarta Sans (friendly, rounded terminals) & Geist
      - Monospace: Geist Mono
      - Accents: Emerald (#059669 / #10B981), Amber (#D97706 / #F59E0B), Blue (#2563EB / #3B82F6)
      - Responsive: Desktop & Mobile Drawer (Vaul-style)
    */
    :root, [data-theme="light"] {
      --font-sans: 'Plus Jakarta Sans', 'Geist', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, monospace;

      /* Unified Clean Ceramic Light Theme */
      --bg-canvas: #F8FAFC;
      --bg-surface: #FFFFFF;
      --bg-subsurface: #F1F5F9;
      --bg-subsurface-hover: #E2E8F0;
      --bg-header: rgba(255, 255, 255, 0.92);
      --bg-photo: #F8FAFC;
      --border-color: #E2E8F0;
      --border-focus: #2563EB;
      --border-subtle: rgba(15, 23, 42, 0.05);

      --text-primary: #0F172A;
      --text-body: #334155;
      --text-muted: #64748B;
      --text-subtle: #94A3B8;

      --accent-emerald: #059669;
      --accent-emerald-bg: #ECFDF5;
      --accent-emerald-border: #A7F3D0;
      --accent-emerald-text: #065F46;

      --accent-amber: #D97706;
      --accent-amber-bg: #FEF3C7;
      --accent-amber-border: #FDE68A;
      --accent-amber-text: #92400E;

      --accent-blue: #2563EB;
      --accent-blue-bg: #EFF6FF;
      --accent-blue-border: #BFDBFE;
      --accent-blue-text: #1D4ED8;

      --btn-primary-bg: #F59E0B;
      --btn-primary-hover: #D97706;
      --btn-primary-text: #0F172A;
      --btn-secondary-bg: #FFFFFF;
      --btn-secondary-hover: #F8FAFC;
      --btn-secondary-border: #CBD5E1;
      --btn-secondary-text: #0F172A;

      --badge-photo-bg: rgba(255, 255, 255, 0.94);
      --badge-photo-border: rgba(15, 23, 42, 0.08);
      --badge-photo-text: #0F172A;
      --badge-photo-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);

      --card-shadow: 0 1px 3px 0 rgba(15, 23, 42, 0.03), 0 4px 16px -2px rgba(15, 23, 42, 0.04);
      --card-shadow-hover: 0 12px 28px -4px rgba(15, 23, 42, 0.08), 0 4px 10px -2px rgba(15, 23, 42, 0.03);
      --modal-shadow: 0 25px 60px -12px rgba(15, 23, 42, 0.20), 0 12px 24px -6px rgba(15, 23, 42, 0.08);
      --modal-backdrop: rgba(15, 23, 42, 0.55);

      /* Spacing scale - expanded for breathing room */
      --sp-25: 2px;
      --sp-50: 4px;
      --sp-75: 8px;
      --sp-100: 12px;
      --sp-200: 16px;
      --sp-300: 24px;
      --sp-400: 32px;
      --sp-500: 40px;
      --sp-600: 48px;

      /* Radius scale */
      --radius-sm: 8px;
      --radius-md: 12px;
      --radius-lg: 16px;
      --radius-xl: 20px;
      --radius-pill: 9999px;

      /* Motion */
      --ease-base: cubic-bezier(0.22, 1, 0.36, 1);
      --dur-fast: 180ms;
      --dur-normal: 260ms;
      --dur-slow: 400ms;
    }

    [data-theme="dark"] {
      /* Warm Titanium Obsidian Dark Theme */
      --bg-canvas: #09090B;
      --bg-surface: #141417;
      --bg-subsurface: #1E1E23;
      --bg-subsurface-hover: #29292F;
      --bg-header: rgba(9, 9, 11, 0.90);
      --bg-photo: #111113;
      --border-color: #27272A;
      --border-focus: #FFFFFF;
      --border-subtle: rgba(255, 255, 255, 0.07);

      --text-primary: #FAFAFA;
      --text-body: #E4E4E7;
      --text-muted: #A1A1AA;
      --text-subtle: #71717A;

      --accent-emerald: #10B981;
      --accent-emerald-bg: rgba(16, 185, 129, 0.16);
      --accent-emerald-border: rgba(16, 185, 129, 0.35);
      --accent-emerald-text: #34D399;

      --accent-amber: #F59E0B;
      --accent-amber-bg: rgba(245, 158, 11, 0.16);
      --accent-amber-border: rgba(245, 158, 11, 0.35);
      --accent-amber-text: #FBBF24;

      --accent-blue: #3B82F6;
      --accent-blue-bg: rgba(59, 130, 246, 0.16);
      --accent-blue-border: rgba(59, 130, 246, 0.35);
      --accent-blue-text: #60A5FA;

      --btn-primary-bg: #F59E0B;
      --btn-primary-hover: #FBBF24;
      --btn-primary-text: #09090B;
      --btn-secondary-bg: #1E1E23;
      --btn-secondary-hover: #29292F;
      --btn-secondary-border: #3F3F46;
      --btn-secondary-text: #FAFAFA;

      --badge-photo-bg: rgba(18, 18, 20, 0.90);
      --badge-photo-border: rgba(255, 255, 255, 0.14);
      --badge-photo-text: #F4F4F5;
      --badge-photo-shadow: 0 4px 12px rgba(0, 0, 0, 0.5);

      --card-shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.55);
      --card-shadow-hover: 0 14px 34px -4px rgba(0, 0, 0, 0.75);
      --modal-shadow: 0 25px 60px -12px rgba(0, 0, 0, 0.75), 0 12px 24px -6px rgba(0, 0, 0, 0.55);
      --modal-backdrop: rgba(0, 0, 0, 0.78);
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    html, body {
      background-color: var(--bg-canvas);
      color: var(--text-body);
      font-family: var(--font-sans);
      font-size: 16px;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
      -moz-osx-font-smoothing: grayscale;
      overflow-x: clip;
    }

    /* ECC typography, text wrapping & tabular numerals (make-interfaces-feel-better) */
    .hero-heading, .car-title, .panel-label, .drawer-title, .score-modal-header h3, .empty-state h3 {
      text-wrap: balance;
    }
    .hero-subhead, .card-verdict-line, .modal-rationale-text, .score-audit-desc, .empty-state p {
      text-wrap: pretty;
    }
    .pricing-val-main, .pricing-val-top, .discount-pill, .cmdk-item-badge,
    .car-meta-line, .cmdk-item-sub, .range-readout-badge, .num-field,
    .scope-count, .btn-count, .qchip-count, .mobile-filter-badge,
    .drawer-count-badge, #res-count, .telemetry-num, .score-ring-val, .slider-ticks {
      font-variant-numeric: tabular-nums;
    }
    button:active, .ctrl-btn:active, .quick-chip:active, .scope-segment:active, .cta-primary-btn:active, .nav-btn:active, .chip-pill:active {
      transform: scale(0.97);
    }

    /* Named Text Styles */
    .heading-1 {
      font-size: clamp(32px, 5vw, 48px);
      line-height: 1.1;
      font-weight: 600;
      letter-spacing: -0.02em;
      text-wrap: balance;
    }
    .heading-3 {
      font-size: 30px;
      line-height: 36px;
      font-weight: 600;
      letter-spacing: -0.01em;
      text-wrap: balance;
    }
    .title-1 {
      font-size: 20px;
      line-height: 28px;
      font-weight: 600;
      color: var(--text-primary);
    }
    .title-2 {
      font-size: 18px;
      line-height: 28px;
      font-weight: 600;
      color: var(--text-primary);
    }
    .title-3 {
      font-size: 16px;
      line-height: 24px;
      font-weight: 500;
      color: var(--text-primary);
    }
    .title-4 {
      font-size: 14px;
      line-height: 20px;
      font-weight: 500;
      color: var(--text-primary);
    }
    .title-5 {
      font-size: 12px;
      line-height: 16px;
      font-weight: 500;
      color: var(--text-muted);
    }
    .body-3 {
      font-size: 16px;
      line-height: 24px;
      font-weight: 400;
      color: var(--text-muted);
      text-wrap: pretty;
    }
    .body-5 {
      font-size: 14px;
      line-height: 20px;
      font-weight: 500;
      color: var(--text-muted);
    }
    .body-6 {
      font-size: 14px;
      line-height: 20px;
      font-weight: 400;
      color: var(--text-muted);
      text-wrap: pretty;
    }
    .caption-3 {
      font-family: var(--font-mono);
      font-size: 12px;
      line-height: 16px;
      font-weight: 600;
    }
    .caption-4 {
      font-family: var(--font-mono);
      font-size: 12px;
      line-height: 16px;
      font-weight: 500;
    }
    .caption-5 {
      font-family: var(--font-mono);
      font-size: 12px;
      line-height: 16px;
      font-weight: 400;
    }

    /* Container Shell - Spacious & Uncramped */
    .shell {
      max-width: 1360px;
      margin: 0 auto;
      padding: 36px 32px 90px 32px;
    }

    /* Clean Edge-to-Edge Sticky Navigation */
    .site-header {
      position: sticky;
      top: 0;
      left: 0;
      right: 0;
      z-index: 100;
      background: var(--bg-header);
      backdrop-filter: blur(16px);
      -webkit-backdrop-filter: blur(16px);
      border-bottom: 1px solid var(--border-color);
      transition: background var(--dur-normal) var(--ease-base), border-color var(--dur-normal) var(--ease-base);
    }
    .site-header-inner {
      max-width: 1360px;
      margin: 0 auto;
      height: 56px;
      padding: 0 32px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
    }
    .site-header-left {
      display: flex;
      align-items: center;
      gap: 14px;
      min-width: 0;
    }
    .nav-brand {
      display: flex;
      align-items: center;
      gap: 9px;
      font-weight: 700;
      font-size: 15px;
      letter-spacing: -0.01em;
      color: var(--text-primary);
      text-decoration: none;
      white-space: nowrap;
      flex-shrink: 0;
      transition: opacity var(--dur-fast) var(--ease-base);
    }
    .nav-brand:hover {
      opacity: 0.9;
    }
    .nav-brand-icon {
      width: 22px;
      height: 22px;
      border-radius: 5px;
      flex-shrink: 0;
    }
    .nav-status-badge {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-pill);
      padding: 4px 12px;
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--text-muted);
      line-height: 1;
      white-space: nowrap;
      box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    }
    .nav-status-badge strong {
      color: var(--text-primary);
    }
    .status-sep {
      opacity: 0.35;
    }
    .pulse-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--accent-emerald);
      box-shadow: 0 0 8px var(--accent-emerald);
      flex-shrink: 0;
      animation: pulse-live 2s infinite ease-in-out;
    }
    @keyframes pulse-live {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.45; transform: scale(0.85); }
    }
    .site-header-actions {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-shrink: 0;
    }
    .btn-nav-icon {
      width: 14px;
      height: 14px;
      stroke-width: 2;
      stroke: currentColor;
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
      flex-shrink: 0;
    }
    .nav-btn {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-body);
      font-family: var(--font-sans);
      font-size: 12.5px;
      font-weight: 500;
      padding: 0 13px;
      height: 36px;
      border-radius: var(--radius-sm);
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      box-sizing: border-box;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
      transition-property: background-color, border-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
      white-space: nowrap;
    }
    .nav-btn:hover {
      background: var(--bg-subsurface-hover);
      border-color: var(--border-focus);
      color: var(--text-primary);
    }
    .nav-btn:active {
      transform: scale(0.97);
    }
    .theme-toggle-btn {
      font-weight: 600;
      cursor: pointer;
    }
    .mobile-theme-btn {
      flex-shrink: 0;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 42px;
      height: 42px;
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      color: var(--text-primary);
      font-size: 16px;
      cursor: pointer;
      transition-property: background-color, border-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: ease;
    }
    .mobile-theme-btn:active {
      transform: scale(0.92);
    }

    /* Top Bar Badges */
    .count-pill {
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 1px 7px;
      border-radius: var(--radius-pill);
      background: rgba(255, 255, 255, 0.08);
      color: inherit;
    }

    /* Alerts Drawer / Modal (Split Enter/Exit Transition) */
    .alerts-modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.7);
      backdrop-filter: blur(6px);
      -webkit-backdrop-filter: blur(6px);
      z-index: 999;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: var(--sp-200);
      opacity: 0;
      visibility: hidden;
      pointer-events: none;
      transition: opacity 180ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s linear 180ms;
    }
    .alerts-modal-backdrop.open {
      opacity: 1;
      visibility: visible;
      pointer-events: auto;
      transition: opacity 220ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s linear 0s;
    }
    .alerts-modal {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-xl);
      max-width: 620px;
      width: 100%;
      max-height: 85vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: var(--modal-shadow);
      opacity: 0;
      transform: translateY(12px) scale(0.975);
      transition: transform 220ms cubic-bezier(0.16, 1, 0.3, 1), opacity 180ms ease;
    }
    .alerts-modal-backdrop.open .alerts-modal {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
    .alerts-modal-header {
      padding: var(--sp-200);
      border-bottom: 1px solid var(--border-color);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .alerts-modal-header h3 {
      font-size: 16px;
      font-weight: 600;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .alerts-modal-close {
      background: transparent;
      border: none;
      color: var(--text-muted);
      font-size: 16px;
      cursor: pointer;
      padding: 4px;
    }
    .alerts-modal-body {
      padding: var(--sp-200);
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: var(--sp-100);
    }
    .alert-card {
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      padding: var(--sp-100);
      display: flex;
      align-items: center;
      gap: var(--sp-100);
      text-decoration: none;
      color: inherit;
      transition: border-color var(--dur-fast) var(--ease-base);
    }
    .alert-card:hover {
      border-color: var(--accent-blue);
    }
    .alert-card-thumb {
      width: 75px;
      height: 52px;
      object-fit: contain;
      background: var(--bg-photo);
      border-radius: var(--radius-sm);
      padding: 4px;
      flex-shrink: 0;
    }
    .alert-card-info {
      flex: 1;
      min-width: 0;
    }
    .alert-card-title {
      font-size: 13px;
      font-weight: 600;
      color: var(--text-primary);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .alert-card-meta {
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--text-muted);
      display: flex;
      gap: 8px;
      margin-top: 2px;
      align-items: center;
    }
    .alert-card-price {
      font-weight: 700;
      color: var(--accent-emerald);
      font-size: 13px;
    }
    .alert-bell-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      position: relative;
    }
    .alert-count-pill {
      background: var(--accent-amber);
      color: #000000;
      font-weight: 700;
      font-size: 10px;
      padding: 1px 6px;
      border-radius: var(--radius-pill);
    }

    /* Hero Section - Airy & Warm */
    .hero-section {
      text-align: center;
      margin: 0 auto 32px auto;
      max-width: 760px;
    }
    .hero-badge-row {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
      flex-wrap: wrap;
      justify-content: center;
    }
    .tagline-badge {
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--accent-blue-text);
      background: var(--accent-blue-bg);
      border: 1px solid var(--accent-blue-border);
      padding: 4px 10px;
      border-radius: var(--radius-pill);
    }
    .hero-live-pill {
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 500;
      color: var(--accent-emerald-text);
      background: var(--accent-emerald-bg);
      border: 1px solid var(--accent-emerald-border);
      padding: 4px 10px;
      border-radius: var(--radius-pill);
    }
    .hero-sync-pill {
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 500;
      color: var(--text-secondary);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      padding: 4px 10px;
      border-radius: var(--radius-pill);
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }
    .hero-heading {
      font-size: clamp(28px, 4.2vw, 42px);
      line-height: 1.25;
      font-weight: 700;
      letter-spacing: -0.025em;
      text-wrap: balance;
      color: var(--text-primary);
      margin-bottom: 12px;
    }
    .hero-subhead {
      color: var(--text-muted);
      font-size: 15.5px;
      line-height: 24px;
      text-wrap: balance;
      margin-bottom: 8px;
    }

    /* Cohesive Filter Workbench & Mobile Architecture (shadcn Collapsible Accordion) */
    .mobile-command-bar,
    .mobile-filter-backdrop,
    .mobile-drawer-header,
    .mobile-drawer-footer {
      display: none;
    }
    .drawer-accordion-wrap {
      display: grid;
      grid-template-rows: 0fr;
      opacity: 0;
      border-top: 1px solid transparent;
      padding-top: 0;
      transition: grid-template-rows 280ms cubic-bezier(0.22, 1, 0.36, 1),
                  opacity 210ms ease,
                  padding-top 280ms cubic-bezier(0.22, 1, 0.36, 1),
                  border-color 200ms ease;
      pointer-events: none;
    }
    .filter-deck.expanded .drawer-accordion-wrap {
      grid-template-rows: 1fr;
      opacity: 1;
      border-top-color: var(--border-subtle);
      padding-top: 18px;
      pointer-events: auto;
    }
    .drawer-scrollable-body {
      overflow: hidden;
      min-height: 0;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    .filter-deck {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-xl);
      box-shadow: var(--card-shadow);
      padding: 22px 24px;
      margin-bottom: 26px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    .deck-row-primary {
      display: flex;
      align-items: center;
      gap: 14px;
      flex-wrap: wrap;
    }

    .deck-search-wrap {
      flex: 1 1 280px;
      position: relative;
      display: flex;
      align-items: center;
    }
    .search-icon-svg {
      position: absolute;
      left: 14px;
      width: 16px;
      height: 16px;
      color: var(--text-subtle);
      pointer-events: none;
    }
    .deck-search-input {
      width: 100%;
      height: 44px;
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-size: 13.5px;
      padding: 0 40px 0 42px;
      outline: none;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
      transition-property: border-color, box-shadow, background-color;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .deck-search-input:focus {
      background: var(--bg-surface);
      border-color: var(--border-focus);
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
    }
    .search-clear-btn {
      position: absolute;
      right: 6px;
      width: 32px;
      height: 32px;
      background: transparent;
      border: none;
      color: var(--text-subtle);
      font-size: 13px;
      cursor: pointer;
      display: none;
      align-items: center;
      justify-content: center;
      border-radius: 50%;
      transition-property: background-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .search-clear-btn:hover {
      background: var(--bg-subsurface-hover);
      color: var(--text-primary);
    }
    .search-clear-btn:active {
      transform: scale(0.90);
    }

    .deck-segmented-scope {
      position: relative;
      display: inline-flex;
      align-items: center;
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      padding: 4px;
      gap: 4px;
      height: 44px;
      box-sizing: border-box;
    }
    .seg-slider-bg {
      position: absolute;
      top: 4px;
      left: 0;
      height: calc(100% - 8px);
      border-radius: var(--radius-sm);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
      transition: transform 240ms cubic-bezier(0.22, 1, 0.36, 1),
                  width 240ms cubic-bezier(0.22, 1, 0.36, 1),
                  opacity 150ms ease;
      pointer-events: none;
      z-index: 0;
    }
    .city-switcher-bar .seg-slider-bg {
      border-radius: var(--radius-pill);
      background: var(--accent-amber-bg);
      border-color: var(--accent-amber);
    }
    .scope-segment {
      position: relative;
      z-index: 1;
      background: transparent;
      border: 1px solid transparent;
      color: var(--text-muted);
      font-family: var(--font-sans);
      font-size: 12.5px;
      font-weight: 500;
      padding: 0 14px;
      height: 34px;
      border-radius: var(--radius-sm);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition-property: color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
      white-space: nowrap;
    }
    .scope-segment:hover {
      color: var(--text-primary);
    }
    .scope-segment.active, .scope-segment.active.curated {
      background: transparent;
      color: var(--text-primary);
      border-color: transparent;
      font-weight: 600;
      box-shadow: none;
    }
    .deck-segmented-scope.no-slider .scope-segment.active {
      background: var(--bg-surface);
      border-color: var(--border-color);
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    }
    .scope-count {
      font-family: var(--font-mono);
      font-size: 11px;
      opacity: 0.8;
    }

    .deck-actions-right {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      margin-left: auto;
    }
    .deck-sort-wrap {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      height: 44px;
      padding: 0 12px;
      display: inline-flex;
      align-items: center;
      box-sizing: border-box;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
    }
    .deck-select {
      background: transparent;
      border: none;
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-size: 13px;
      font-weight: 500;
      outline: none;
      cursor: pointer;
    }
    .deck-select option {
      background: var(--bg-surface);
      color: var(--text-primary);
    }
    .btn-toggle-filters {
      height: 44px;
      padding: 0 16px;
      border-radius: var(--radius-md);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-size: 13px;
      font-weight: 600;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      cursor: pointer;
      box-sizing: border-box;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
      transition-property: background-color, border-color, color, transform, box-shadow;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .btn-toggle-filters:hover {
      background: var(--bg-subsurface);
      border-color: var(--text-muted);
    }
    .btn-toggle-filters:active {
      transform: scale(0.97);
    }
    .filter-deck.expanded .btn-toggle-filters {
      background: var(--accent-amber-bg);
      border-color: var(--accent-amber);
      color: var(--accent-amber-text);
      box-shadow: 0 2px 8px rgba(245, 158, 11, 0.2);
    }
    .desktop-filter-badge {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 20px;
      height: 20px;
      padding: 0 6px;
      border-radius: 10px;
      background: var(--accent-amber);
      color: #0F172A;
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 700;
      line-height: 1;
    }
    .filter-deck.expanded .desktop-filter-badge {
      background: var(--accent-amber);
      color: #0F172A;
    }

    /* Simplified Clean Filter Grids */
    .deck-metrics-grid {
      display: grid;
      grid-template-columns: 1.25fr 1fr 1fr 1fr;
      gap: 16px;
      border-top: none;
      padding-top: 0;
    }
    .deck-facets-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
    }
    /* Owner badge pill styling */
    .owner-pill {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      font-size: 11px;
      font-weight: 600;
      padding: 1px 7px;
      border-radius: var(--radius-pill);
      line-height: 1.4;
      background: rgba(16, 185, 129, 0.10);
      color: #059669;
      border: 1px solid rgba(16, 185, 129, 0.22);
      white-space: nowrap;
    }
    [data-theme="dark"] .owner-pill {
      background: rgba(16, 185, 129, 0.16);
      color: #34d399;
      border-color: rgba(16, 185, 129, 0.30);
    }
    .owner-pill.owner-multi {
      background: rgba(59, 130, 246, 0.09);
      color: #2563eb;
      border-color: rgba(59, 130, 246, 0.20);
    }
    [data-theme="dark"] .owner-pill.owner-multi {
      background: rgba(59, 130, 246, 0.16);
      color: #60a5fa;
      border-color: rgba(59, 130, 246, 0.30);
    }
    /* RTO & State Risk Badges */
    .rto-pill {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      font-size: 11px;
      font-weight: 600;
      padding: 1px 7px;
      border-radius: var(--radius-pill);
      line-height: 1.4;
      white-space: nowrap;
      border: 1px solid transparent;
    }
    .rto-pill.rto-local {
      background: rgba(16, 185, 129, 0.09);
      color: #059669;
      border-color: rgba(16, 185, 129, 0.22);
    }
    [data-theme="dark"] .rto-pill.rto-local {
      background: rgba(16, 185, 129, 0.15);
      color: #34d399;
      border-color: rgba(16, 185, 129, 0.28);
    }
    .rto-pill.rto-bh {
      background: rgba(59, 130, 246, 0.10);
      color: #2563eb;
      border-color: rgba(59, 130, 246, 0.24);
    }
    [data-theme="dark"] .rto-pill.rto-bh {
      background: rgba(59, 130, 246, 0.16);
      color: #60a5fa;
      border-color: rgba(59, 130, 246, 0.30);
    }
    .rto-pill.rto-oos {
      background: rgba(239, 68, 68, 0.11);
      color: #dc2626;
      border-color: rgba(239, 68, 68, 0.28);
      font-weight: 700;
    }
    [data-theme="dark"] .rto-pill.rto-oos {
      background: rgba(239, 68, 68, 0.18);
      color: #f87171;
      border-color: rgba(239, 68, 68, 0.34);
    }
    .rto-pill.rto-unknown {
      background: rgba(245, 158, 11, 0.10);
      color: #b45309;
      border-color: rgba(245, 158, 11, 0.24);
    }
    [data-theme="dark"] .rto-pill.rto-unknown {
      background: rgba(245, 158, 11, 0.14);
      color: #fbbf24;
      border-color: rgba(245, 158, 11, 0.28);
    }
    /* Hero City Switcher Bar */
    .city-switcher-bar {
      position: relative;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      margin-top: 14px;
      padding: 4px;
      border-radius: var(--radius-pill);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      flex-wrap: wrap;
    }
    .city-seg-btn {
      position: relative;
      z-index: 1;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 14px;
      border-radius: var(--radius-pill);
      border: none;
      background: transparent;
      color: var(--text-secondary);
      font-family: var(--font-sans);
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition-property: color, transform, background-color;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .city-seg-btn:hover {
      color: var(--text-primary);
    }
    .city-seg-btn.active {
      background: transparent;
      color: var(--accent-amber-text);
      box-shadow: none;
    }
    /* Location Zone & Area Panel */
    .panel-location {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .loc-controls-row {
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }
    .loc-search-wrap {
      position: relative;
      flex: 0 1 320px;
      min-width: 220px;
      display: flex;
      align-items: center;
    }
    .loc-search-input {
      width: 100%;
      height: 36px;
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-sm);
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-size: 12.5px;
      padding: 0 32px 0 34px;
      outline: none;
      transition: border-color var(--dur-fast) var(--ease-base), box-shadow var(--dur-fast) var(--ease-base);
    }
    .loc-search-input:focus {
      border-color: var(--border-focus);
      box-shadow: 0 0 0 2px var(--bg-canvas), 0 0 0 4px var(--border-focus);
    }
    .loc-search-icon {
      position: absolute;
      left: 11px;
      font-size: 12.5px;
      pointer-events: none;
      opacity: 0.7;
    }
    .loc-chips-wrap {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      flex: 1;
      align-items: center;
    }
    .city-seg-count {
      font-family: var(--font-mono);
      font-size: 11px;
      opacity: 0.8;
    }
    /* Modal RTO Advisory Box */
    .modal-rto-box {
      border-radius: var(--radius-lg);
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      border: 1px solid var(--border-color);
      background: var(--bg-subsurface);
    }
    .modal-rto-box.rto-alert-oos {
      background: rgba(239, 68, 68, 0.08);
      border-color: rgba(239, 68, 68, 0.30);
    }
    .modal-rto-box.rto-alert-local {
      background: rgba(16, 185, 129, 0.07);
      border-color: rgba(16, 185, 129, 0.25);
    }
    .modal-rto-box.rto-alert-bh {
      background: rgba(59, 130, 246, 0.08);
      border-color: rgba(59, 130, 246, 0.26);
    }
    .modal-rto-box.rto-alert-unknown {
      background: rgba(245, 158, 11, 0.08);
      border-color: rgba(245, 158, 11, 0.26);
    }
    .modal-rto-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-weight: 700;
      font-size: 13px;
      color: var(--text-primary);
    }
    .modal-rto-desc {
      font-size: 12.5px;
      line-height: 1.5;
      color: var(--text-secondary);
      margin: 0;
    }
    /* Load More Pagination Bar */
    .load-more-bar {
      grid-column: 1 / -1;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      padding: 18px 0 8px 0;
      flex-wrap: wrap;
    }
    .btn-load-more {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 10px 22px;
      border-radius: var(--radius-pill);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: background-color var(--dur-fast) var(--ease-base),
                  border-color var(--dur-fast) var(--ease-base),
                  color var(--dur-fast) var(--ease-base),
                  transform var(--dur-fast) var(--ease-base);
    }
    .btn-load-more:hover {
      border-color: var(--accent-amber);
      color: var(--accent-amber-text);
      background: var(--accent-amber-bg);
    }
    .filter-panel {
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      box-sizing: border-box;
      min-width: 0;
    }
    .panel-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      min-height: 22px;
    }
    .panel-title-wrap {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
      flex: 1 1 auto;
      overflow: hidden;
    }
    .panel-label {
      font-family: var(--font-sans);
      font-size: 11px;
      font-weight: 700;
      color: var(--text-primary);
      letter-spacing: 0.01em;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .range-readout-badge {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: var(--radius-sm);
      background: var(--accent-amber-bg);
      border: 1px solid var(--accent-amber);
      color: var(--accent-amber);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      min-width: 0;
    }
    .btn-panel-action {
      background: transparent;
      border: none;
      color: var(--text-subtle);
      font-family: var(--font-mono);
      font-size: 10.5px;
      cursor: pointer;
      padding: 2px 4px;
      border-radius: 4px;
      transition: color var(--dur-fast) var(--ease-base);
      white-space: nowrap;
      flex-shrink: 0;
    }
    .btn-panel-action:hover {
      color: var(--text-primary);
    }

    /* Continuous Number Range Input UI */
    .num-range-row {
      display: flex;
      align-items: center;
      gap: 8px;
      height: 34px;
      box-sizing: border-box;
    }
    .num-box {
      flex: 1;
      min-width: 0;
      display: flex;
      align-items: center;
    }
    .num-input-inner {
      display: flex;
      align-items: center;
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: 6px;
      padding: 0 8px;
      height: 34px;
      width: 100%;
      min-width: 0;
      box-sizing: border-box;
      transition: border-color var(--dur-fast) var(--ease-base);
    }
    .num-input-inner:focus-within {
      border-color: var(--border-focus);
    }
    .num-currency {
      font-family: var(--font-mono);
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
      padding-right: 4px;
      flex-shrink: 0;
    }
    .num-field {
      flex: 1;
      width: 100%;
      min-width: 0;
      background: transparent;
      border: none;
      color: var(--text-primary);
      font-family: var(--font-mono);
      font-size: 13px;
      font-weight: 600;
      outline: none;
    }
    .num-unit {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      color: var(--text-subtle);
      padding-left: 2px;
      flex-shrink: 0;
    }
    .num-range-divider {
      color: var(--text-subtle);
      font-family: var(--font-mono);
      font-size: 12px;
      flex-shrink: 0;
    }

    /* Uniform Metric Pills Row */
    .btn-group-row-pills {
      display: flex;
      gap: 4px;
      height: 34px;
      align-items: center;
      box-sizing: border-box;
    }
    .btn-group-row-pills .ctrl-btn {
      flex: 1;
      min-width: 0;
      height: 34px;
      padding: 0 4px;
      font-size: 11px;
      justify-content: center;
      text-align: center;
      box-sizing: border-box;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .btn-group-row-pills .ctrl-btn > * {
      pointer-events: none;
    }

    /* Visual Continuous Range Slider */
    .slider-track-wrap {
      display: flex;
      flex-direction: column;
      gap: 4px;
      padding-top: 2px;
      box-sizing: border-box;
    }
    .range-slider-accent {
      -webkit-appearance: none;
      appearance: none;
      width: 100%;
      height: 6px;
      border-radius: var(--radius-pill);
      background: var(--border-color);
      outline: none;
      cursor: pointer;
      transition-property: background, border-color;
      transition-duration: var(--dur-fast);
    }
    .range-slider-accent::-webkit-slider-thumb {
      -webkit-appearance: none;
      appearance: none;
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: var(--bg-surface);
      border: 2px solid var(--accent-amber);
      cursor: pointer;
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.25);
      transition-property: transform, box-shadow, border-color;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .range-slider-accent::-webkit-slider-thumb:hover {
      transform: scale(1.18);
      box-shadow: 0 0 0 4px var(--accent-amber-bg);
    }
    .range-slider-accent::-moz-range-thumb {
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: var(--bg-surface);
      border: 2px solid var(--accent-amber);
      cursor: pointer;
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.25);
      transition-property: transform, box-shadow, border-color;
      transition-duration: var(--dur-fast);
    }
    .slider-ticks {
      display: flex;
      justify-content: space-between;
      font-family: var(--font-mono);
      font-size: 9.5px;
      color: var(--text-subtle);
      padding: 0 2px;
    }

    /* Discrete Source Buttons */
    .btn-group-row {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      align-items: center;
    }
    .ctrl-btn {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-muted);
      font-family: var(--font-sans);
      font-size: 11.5px;
      font-weight: 500;
      padding: 0 10px;
      height: 34px;
      border-radius: 6px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      transition: background-color var(--dur-fast) var(--ease-base), color var(--dur-fast) var(--ease-base), border-color var(--dur-fast) var(--ease-base), transform var(--dur-fast) var(--ease-base);
      white-space: nowrap;
      box-sizing: border-box;
    }
    .ctrl-btn:hover {
      color: var(--text-primary);
      border-color: var(--border-focus);
    }
    .ctrl-btn:active {
      transform: scale(0.97);
    }
    .ctrl-btn.active {
      background: var(--accent-amber-bg);
      color: var(--accent-amber-text);
      font-weight: 600;
      border-color: var(--accent-amber);
      box-shadow: 0 1px 3px rgba(245, 158, 11, 0.15);
    }
    .ctrl-btn.active .btn-count {
      opacity: 0.9;
      color: var(--accent-amber-text);
    }
    .btn-count {
      font-family: var(--font-mono);
      font-size: 10px;
      font-variant-numeric: tabular-nums;
      opacity: 0.7;
    }
    .btn-icon-symbol {
      display: inline-block;
      line-height: 1;
      font-size: 11.5px;
      transform: translateY(-0.5px);
    }

    /* Discrete Segmented Switches for Specs */
    .specs-segmented-wrap {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .segmented-switch {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: 6px;
      padding: 2px;
      display: flex;
      align-items: center;
      gap: 2px;
      height: 34px;
      box-sizing: border-box;
    }
    .switch-opt {
      flex: 1;
      background: transparent;
      border: none;
      color: var(--text-muted);
      font-family: var(--font-sans);
      font-size: 11.5px;
      font-weight: 500;
      padding: 0 8px;
      height: 28px;
      border-radius: 4px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      transition-property: background-color, color;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
      white-space: nowrap;
    }
    .switch-opt:hover {
      color: var(--text-primary);
    }
    .switch-opt.active {
      background: var(--bg-surface);
      color: var(--text-primary);
      border: 1px solid var(--border-color);
      font-weight: 600;
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
    }

    /* Discrete Brand Chips Panel */
    .panel-brands {
      grid-column: 1 / -1;
      width: 100%;
    }
    .brand-chips-wrap {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }
    .brand-chips-wrap .chip-pill {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-muted);
      font-family: var(--font-sans);
      font-size: 11.5px;
      font-weight: 500;
      padding: 5px 10px;
      border-radius: 6px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      transition-property: background-color, color, border-color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
      white-space: nowrap;
    }
    .brand-chips-wrap .chip-pill:hover {
      color: var(--text-primary);
      border-color: var(--border-focus);
    }
    .brand-chips-wrap .chip-pill.active {
      background: var(--accent-amber-bg);
      color: var(--accent-amber-text);
      font-weight: 600;
      border-color: var(--accent-amber);
      box-shadow: 0 1px 3px rgba(245, 158, 11, 0.15);
    }

    /* Source Dot Indicators */
    .source-dot {
      width: 5px;
      height: 5px;
      border-radius: 50%;
      display: inline-block;
      flex-shrink: 0;
    }
    .spinny-dot { background: #F59E0B; }
    .cars24-dot { background: #3B82F6; }
    .truwo-dot  { background: #10B981; }
    .olx-dot    { background: #A855F7; }

    /* Results Bar - Spacious & Crisp */
    .results-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 10px 4px 22px 4px;
      font-family: var(--font-mono);
      font-size: 13px;
      color: var(--text-muted);
      flex-wrap: wrap;
    }
    .results-meta strong {
      color: var(--text-primary);
    }
    .active-tags-row {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .active-tag {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-body);
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 4px 10px;
      border-radius: var(--radius-pill);
      display: inline-flex;
      align-items: center;
      gap: 6px;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
    }
    .active-tag-remove {
      background: transparent;
      border: none;
      color: var(--text-subtle);
      cursor: pointer;
      font-size: 11px;
    }
    .active-tag-remove:hover {
      color: #EF4444;
    }
    .btn-reset-all {
      background: transparent;
      border: 1px solid rgba(239, 68, 68, 0.35);
      color: #F87171;
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 4px 10px;
      border-radius: var(--radius-pill);
      cursor: pointer;
      transition-property: background-color, border-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .btn-reset-all:hover {
      background: rgba(239, 68, 68, 0.12);
      color: #EF4444;
    }

    /* Cars Grid & Cards - Spacious & Breathing */
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(100%, 390px), 1fr));
      gap: 28px;
    }

    @keyframes shadcnCardIn {
      from {
        opacity: 0;
        transform: translateY(10px) scale(0.985);
      }
      to {
        opacity: 1;
        transform: translateY(0) scale(1);
      }
    }
    .card {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-xl);
      box-shadow: var(--card-shadow);
      overflow: hidden;
      display: flex;
      flex-direction: column;
      animation: shadcnCardIn 260ms cubic-bezier(0.22, 1, 0.36, 1) both;
      animation-delay: calc(var(--stagger, 0) * 22ms);
      transition: border-color var(--dur-normal) var(--ease-base),
                  transform var(--dur-normal) var(--ease-base),
                  box-shadow var(--dur-normal) var(--ease-base);
    }
    .card:hover {
      border-color: rgba(245, 158, 11, 0.6);
      box-shadow: var(--card-shadow-hover);
      transform: translateY(-4px);
    }
    .card-photo {
      position: relative;
      height: 220px;
      background: var(--bg-photo);
      overflow: hidden;
      border-bottom: 1px solid var(--border-color);
    }
    .card-photo img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      outline: 1px solid var(--border-subtle);
      outline-offset: -1px;
      transition: transform var(--dur-slow) var(--ease-base);
    }
    .card:hover .card-photo img {
      transform: scale(1.025);
    }
    .card-photo-fallback {
      width: 100%;
      height: 100%;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      background: var(--bg-subsurface);
      color: var(--text-subtle);
      font-size: 12px;
      font-weight: 500;
    }
    .badge-grade {
      position: absolute;
      top: 12px;
      left: 12px;
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: var(--radius-pill);
      background: var(--badge-photo-bg);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      border: 1px solid var(--badge-photo-border);
      color: var(--badge-photo-text);
      box-shadow: var(--badge-photo-shadow);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      z-index: 2;
      transition: transform var(--dur-fast) var(--ease-base);
    }
    .badge-grade:hover {
      transform: scale(1.03);
    }
    .badge-grade.top {
      color: var(--accent-amber-text);
      background: var(--accent-amber-bg);
      border-color: var(--accent-amber-border);
    }
    .badge-grade.value {
      color: var(--accent-emerald-text);
      background: var(--accent-emerald-bg);
      border-color: var(--accent-emerald-border);
    }
    .card-badges-top-right {
      position: absolute;
      top: 12px;
      right: 12px;
      z-index: 2;
    }
    .source-tag {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      padding: 4px 10px;
      border-radius: var(--radius-pill);
      background: var(--badge-photo-bg);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      border: 1px solid var(--badge-photo-border);
      color: var(--badge-photo-text);
      box-shadow: var(--badge-photo-shadow);
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .source-tier {
      color: var(--text-muted);
      font-size: 10px;
      font-weight: 500;
      border-left: 1px solid var(--border-color);
      padding-left: 6px;
    }
    .card-content {
      padding: 22px 24px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      flex: 1;
      background: var(--bg-surface);
    }
    .car-title {
      font-size: 17px;
      font-weight: 700;
      color: var(--text-primary);
      line-height: 1.35;
      text-wrap: balance;
    }
    .car-meta-line {
      font-family: var(--font-mono);
      font-size: 12.5px;
      color: var(--text-muted);
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .meta-hub {
      color: var(--text-subtle);
    }
    .card-pricing-bar {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 10px;
      padding-top: 12px;
      border-top: 1px solid var(--border-subtle);
    }
    .pricing-main-wrap {
      display: inline-flex;
      align-items: baseline;
      gap: 10px;
    }
    .pricing-val-main {
      font-family: var(--font-mono);
      font-size: 25px;
      font-weight: 800;
      color: var(--text-primary);
      letter-spacing: -0.025em;
    }
    .pricing-val-top {
      font-family: var(--font-mono);
      font-size: 13.5px;
      color: var(--text-subtle);
      text-decoration: line-through;
    }
    .discount-pill {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: var(--radius-sm);
      background: var(--accent-emerald-bg);
      color: var(--accent-emerald-text);
      border: 1px solid var(--accent-emerald-border);
    }
    .pricing-source-badge {
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--text-subtle);
    }
    .pricing-source-badge.truwo {
      color: var(--accent-emerald-text);
    }
    .pricing-source-badge.olx {
      color: #A855F7;
    }
    .card-verdict-line {
      font-size: 13.5px;
      color: var(--text-body);
      line-height: 1.5;
      text-wrap: pretty;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .card-intel-peek {
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--text-subtle);
      display: flex;
      gap: 8px;
    }
    .card-footer {
      margin-top: auto;
      padding-top: 16px;
      border-top: 1px solid var(--border-color);
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .card-audit-btn {
      flex: 1;
      min-width: 0;
      background: var(--btn-secondary-bg);
      border: 1px solid var(--btn-secondary-border);
      color: var(--btn-secondary-text);
      font-family: var(--font-sans);
      font-size: 13px;
      font-weight: 600;
      padding: 0 12px;
      height: 44px;
      border-radius: var(--radius-md);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      box-sizing: border-box;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
      transition-property: background-color, border-color, color, transform, box-shadow;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
      white-space: nowrap;
      text-overflow: ellipsis;
      overflow: hidden;
    }
    .card-audit-btn:hover {
      background: var(--btn-secondary-hover);
      border-color: var(--text-muted);
      color: var(--text-primary);
    }
    .card-audit-btn:active {
      transform: scale(0.97);
    }
    .cta-primary-btn {
      flex: 1.25;
      min-width: 0;
      background: var(--btn-primary-bg);
      border: 1px solid rgba(0, 0, 0, 0.1);
      color: var(--btn-primary-text);
      font-family: var(--font-sans);
      font-size: 13.5px;
      font-weight: 700;
      padding: 0 14px;
      height: 44px;
      border-radius: var(--radius-md);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      text-decoration: none;
      box-sizing: border-box;
      box-shadow: 0 2px 8px rgba(245, 158, 11, 0.28);
      transition-property: background-color, border-color, color, transform, box-shadow;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
      white-space: nowrap;
      text-overflow: ellipsis;
      overflow: hidden;
    }
    .cta-primary-btn:hover {
      background: var(--btn-primary-hover);
      color: #000000;
      box-shadow: 0 4px 14px rgba(245, 158, 11, 0.38);
    }
    .cta-primary-btn:active {
      transform: scale(0.97);
    }
    .card-hide-btn {
      width: 44px;
      height: 44px;
      padding: 0;
      flex-shrink: 0;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      background: var(--btn-secondary-bg);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      color: var(--text-muted);
      cursor: pointer;
      box-sizing: border-box;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
      transition: color var(--dur-fast) var(--ease-base),
                  border-color var(--dur-fast) var(--ease-base),
                  background var(--dur-fast) var(--ease-base),
                  transform var(--dur-fast) var(--ease-base);
    }
    .card-hide-btn svg {
      width: 16px;
      height: 16px;
      pointer-events: none;
      transition: transform var(--dur-fast) var(--ease-base);
    }
    .card-hide-btn:hover {
      color: #EF4444;
      border-color: rgba(239, 68, 68, 0.4);
      background: rgba(239, 68, 68, 0.08);
    }
    .card-hide-btn:hover svg {
      transform: scale(1.1);
    }
    .card-hide-btn:active {
      transform: scale(0.92);
    }
    .modal-hide-btn {
      background: transparent;
      border: 1px solid var(--border-color);
      color: var(--text-muted);
      font-family: var(--font-sans);
      font-size: 12px;
      font-weight: 500;
      padding: 8px 12px;
      border-radius: var(--radius-md);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition-property: background-color, border-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .modal-hide-btn svg {
      width: 14px;
      height: 14px;
      pointer-events: none;
    }
    .modal-hide-btn:hover {
      color: #F43F5E;
      border-color: rgba(244, 63, 94, 0.4);
      background: rgba(244, 63, 94, 0.08);
    }
    .modal-hide-btn:active {
      transform: scale(0.96);
    }
    /* Sonner-Inspired Stacked Micro-Toasts */
    .sonner-container {
      position: fixed;
      bottom: 24px;
      right: 24px;
      z-index: 99999;
      display: flex;
      flex-direction: column-reverse;
      gap: 8px;
      pointer-events: none;
      max-width: 380px;
      width: calc(100vw - 32px);
    }
    .sonner-toast {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      box-shadow: var(--modal-shadow);
      padding: 12px 14px;
      color: var(--text-body);
      font-family: var(--font-sans);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      pointer-events: auto;
      animation: sonnerEnter 200ms cubic-bezier(0.16, 1, 0.3, 1) forwards;
      transition-property: transform, opacity;
      transition-duration: 180ms;
      transition-timing-function: ease;
    }
    @keyframes sonnerEnter {
      from {
        opacity: 0;
        transform: translateY(12px) scale(0.96);
      }
      to {
        opacity: 1;
        transform: translateY(0) scale(1);
      }
    }
    .sonner-toast.sonner-exit {
      opacity: 0;
      transform: translateY(8px) scale(0.96);
    }
    .sonner-content {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
      flex: 1;
    }
    .sonner-icon {
      font-size: 15px;
      flex-shrink: 0;
    }
    .sonner-text-wrap {
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
    }
    .sonner-title {
      font-size: 13px;
      font-weight: 600;
      color: var(--text-primary);
      line-height: 1.3;
      word-break: break-word;
    }
    .sonner-sub {
      font-size: 11.5px;
      color: var(--text-muted);
      line-height: 1.25;
    }
    .sonner-undo-btn {
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      color: var(--accent-amber);
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 600;
      padding: 5px 10px;
      border-radius: 6px;
      cursor: pointer;
      flex-shrink: 0;
      transition-property: background-color, border-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: ease;
    }
    .sonner-undo-btn:hover {
      background: var(--accent-amber-bg);
      border-color: var(--accent-amber);
      color: var(--accent-amber);
    }
    @media (max-width: 600px) {
      .sonner-container {
        left: 50%;
        right: auto;
        transform: translateX(-50%);
        bottom: 20px;
      }
    }

    /* cmdk Command Menu Palette (Split Enter/Exit Transition) */
    .cmdk-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.70);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      z-index: 10000;
      display: flex;
      align-items: flex-start;
      justify-content: center;
      padding: 60px 16px 20px 16px;
      opacity: 0;
      visibility: hidden;
      pointer-events: none;
      transition: opacity 160ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s linear 160ms;
    }
    .cmdk-backdrop.open {
      opacity: 1;
      visibility: visible;
      pointer-events: auto;
      transition: opacity 180ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s linear 0s;
    }
    .cmdk-palette {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-xl);
      width: 100%;
      max-width: 580px;
      box-shadow: var(--modal-shadow);
      overflow: hidden;
      display: flex;
      flex-direction: column;
      opacity: 0;
      transform: scale(0.965) translateY(-8px);
      transition: transform 200ms cubic-bezier(0.16, 1, 0.3, 1), opacity 160ms ease;
    }
    .cmdk-backdrop.open .cmdk-palette {
      opacity: 1;
      transform: scale(1) translateY(0);
    }
    .cmdk-header {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 14px 16px;
      border-bottom: 1px solid var(--border-color);
    }
    .cmdk-icon {
      color: var(--accent-amber);
      flex-shrink: 0;
    }
    .cmdk-input {
      flex: 1;
      background: transparent;
      border: none;
      outline: none;
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-size: 15px;
      font-weight: 500;
    }
    .cmdk-input::placeholder {
      color: var(--text-subtle);
    }
    .cmdk-kbd {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      padding: 3px 6px;
      border-radius: 4px;
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      color: var(--text-muted);
    }
    .cmdk-body {
      max-height: 380px;
      overflow-y: auto;
      padding: 8px 6px;
      scrollbar-width: thin;
    }
    .cmdk-group-title {
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-subtle);
      padding: 8px 10px 4px 10px;
    }
    .cmdk-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 9px 12px;
      border-radius: 8px;
      cursor: pointer;
      color: var(--text-body);
      font-size: 13.5px;
      transition: background 100ms ease;
    }
    .cmdk-item:hover, .cmdk-item.selected {
      background: var(--bg-subsurface);
      color: var(--text-primary);
    }
    .cmdk-item-left {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
      flex: 1;
    }
    .cmdk-item-icon {
      font-size: 15px;
      flex-shrink: 0;
    }
    .cmdk-item-label {
      font-weight: 500;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .cmdk-item-sub {
      font-size: 11px;
      color: var(--text-subtle);
      font-family: var(--font-mono);
      margin-left: 6px;
    }
    .cmdk-item-badge {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      color: var(--accent-amber);
      background: var(--accent-amber-bg);
      padding: 2px 7px;
      border-radius: 4px;
      flex-shrink: 0;
    }
    .cmdk-footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 8px 16px;
      border-top: 1px solid var(--border-color);
      background: var(--bg-photo);
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--text-subtle);
    }
    .cmdk-shortcuts {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .nav-search-trigger {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-muted);
      font-family: var(--font-sans);
      font-size: 12px;
      padding: 5px 10px;
      border-radius: 6px;
      cursor: pointer;
      transition-property: background-color, border-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: ease;
    }
    .nav-search-trigger:hover {
      background: var(--bg-subsurface-hover);
      border-color: var(--border-focus);
      color: var(--text-primary);
    }
    .nav-search-trigger kbd {
      font-family: var(--font-mono);
      font-size: 10px;
      padding: 1.5px 5px;
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: 3px;
      color: var(--text-muted);
    }

    /* Score Calculation Pop-up Modal (Split Enter/Exit Transition) */
    .score-modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.82);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      z-index: 1000;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: var(--sp-200);
      opacity: 0;
      visibility: hidden;
      pointer-events: none;
      transition: opacity 180ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s linear 180ms;
    }
    .score-modal-backdrop.open {
      opacity: 1;
      visibility: visible;
      pointer-events: auto;
      transition: opacity 220ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s linear 0s;
    }
    .score-modal {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-xl);
      max-width: 720px;
      width: 100%;
      max-height: 90vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: var(--modal-shadow);
      opacity: 0;
      transform: translateY(14px) scale(0.975);
      transition: transform 220ms cubic-bezier(0.16, 1, 0.3, 1), opacity 180ms ease;
    }
    .score-modal-backdrop.open .score-modal {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
    .score-modal-header {
      padding: 18px 24px;
      border-bottom: 1px solid var(--border-color);
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: var(--bg-surface);
      gap: 12px;
    }
    .modal-eyebrow {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 11px;
      font-weight: 700;
      color: var(--accent-amber);
      text-transform: uppercase;
      letter-spacing: 0.05em;
      font-family: var(--font-mono);
      margin-bottom: 3px;
    }
    .score-modal-header h3 {
      font-size: 18px;
      font-weight: 800;
      color: var(--text-primary);
      letter-spacing: -0.02em;
      margin: 0;
      line-height: 1.3;
    }
    .score-modal-close {
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      color: var(--text-muted);
      font-size: 14px;
      width: 36px;
      height: 36px;
      border-radius: 50%;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      transition-property: background-color, border-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .score-modal-close:hover {
      background: var(--bg-subsurface-hover);
      border-color: var(--border-focus);
      color: var(--text-primary);
      transform: scale(1.05);
    }
    .score-modal-body {
      padding: 22px 24px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 18px;
      background: var(--bg-surface);
    }
    .modal-sheet-handle {
      display: none;
    }
    .score-modal-footer {
      padding: 16px 24px;
      border-top: 1px solid var(--border-color);
      background: var(--bg-subsurface);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }
    .score-modal-footer-actions {
      display: flex;
      gap: 10px;
      align-items: center;
    }
    .modal-dismiss-btn {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-body);
      font-family: var(--font-sans);
      font-size: 13.5px;
      font-weight: 600;
      padding: 0 20px;
      height: 44px;
      border-radius: var(--radius-md);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
      transition-property: background-color, border-color, color;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .modal-dismiss-btn:hover {
      color: var(--text-primary);
      border-color: var(--border-focus);
      background: var(--bg-subsurface-hover);
    }
    .modal-action-cta {
      width: auto !important;
      padding: 0 24px !important;
      height: 44px !important;
      font-size: 13.5px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }

    /* Modal Hero Snapshot */
    .modal-car-hero {
      display: flex;
      gap: 16px;
      align-items: center;
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      padding: 18px 20px;
      flex-wrap: wrap;
      flex-shrink: 0;
    }
    .modal-car-thumb {
      width: 96px;
      height: 68px;
      object-fit: cover;
      border-radius: 10px;
      background: var(--bg-photo);
      border: 1px solid var(--border-color);
      flex-shrink: 0;
    }
    .modal-car-thumb.no-thumb {
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 11px;
      color: var(--text-subtle);
    }
    .modal-hero-info {
      flex: 1 1 240px;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .modal-hero-title {
      font-size: 16.5px;
      font-weight: 800;
      color: var(--text-primary);
      line-height: 1.35;
    }
    .modal-hero-price-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 2px;
    }
    .modal-hero-price {
      font-size: 21px;
      font-weight: 800;
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-variant-numeric: tabular-nums;
    }
    .modal-hero-saving-pill {
      font-size: 11px;
      font-weight: 700;
      color: var(--accent-emerald-text);
      background: var(--accent-emerald-bg);
      border: 1px solid var(--accent-emerald-border);
      padding: 2px 8px;
      border-radius: 9999px;
      font-family: var(--font-mono);
    }
    .modal-hero-meta {
      font-family: var(--font-sans);
      font-size: 12.5px;
      color: var(--text-muted);
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      margin-top: 2px;
    }
    .modal-hero-meta strong {
      color: var(--text-primary);
    }
    .modal-hero-source {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      font-size: 11.5px;
      color: var(--text-subtle);
      margin-top: 2px;
    }
    .modal-score-ring {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 10px 16px;
      border-radius: var(--radius-lg);
      border: 1px solid var(--border-color);
      background: var(--bg-surface);
      min-width: 105px;
      flex-shrink: 0;
      box-shadow: 0 2px 6px rgba(0,0,0,0.03);
    }
    .modal-score-ring.top {
      background: var(--accent-amber-bg);
      border-color: var(--accent-amber-border);
    }
    .modal-score-ring.top .score-ring-val,
    .modal-score-ring.top .score-ring-lbl {
      color: var(--accent-amber-text);
    }
    .modal-score-ring.value {
      background: var(--accent-emerald-bg);
      border-color: var(--accent-emerald-border);
    }
    .modal-score-ring.value .score-ring-val,
    .modal-score-ring.value .score-ring-lbl {
      color: var(--accent-emerald-text);
    }
    .score-ring-val {
      font-family: var(--font-sans);
      font-size: 26px;
      font-weight: 800;
      line-height: 1;
      font-variant-numeric: tabular-nums;
      color: var(--text-primary);
    }
    .score-ring-lbl {
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-top: 5px;
      color: var(--text-muted);
    }

    /* 4-Box Telemetry Grid */
    .telemetry-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 12px;
    }
    .telemetry-box {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.02);
      transition-property: transform, border-color, box-shadow;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .telemetry-box:hover {
      transform: translateY(-1px);
      box-shadow: 0 4px 12px rgba(0,0,0,0.04);
    }
    .telemetry-box.tel-resale {
      background: var(--accent-emerald-bg);
      border-color: var(--accent-emerald-border);
    }
    .telemetry-box.tel-savings {
      background: var(--accent-amber-bg);
      border-color: var(--accent-amber-border);
    }
    .telemetry-box.tel-dep {
      background: var(--accent-blue-bg);
      border-color: var(--accent-blue-border);
    }
    .telemetry-box.tel-maint {
      background: var(--bg-subsurface);
      border-color: var(--border-color);
    }
    .telemetry-top {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .telemetry-icon {
      font-size: 14px;
      line-height: 1;
    }
    .telemetry-lbl {
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .telemetry-num {
      font-family: var(--font-sans);
      font-size: 19px;
      font-weight: 800;
      color: var(--text-primary);
      font-variant-numeric: tabular-nums;
      margin-top: 2px;
    }
    .telemetry-num.buyback { color: var(--accent-emerald-text); }
    .telemetry-num.maint { color: var(--text-primary); }
    .telemetry-num.savings { color: var(--accent-amber-text); }
    .telemetry-num.dep { color: var(--accent-blue-text); }
    .telemetry-sub {
      font-family: var(--font-sans);
      font-size: 11px;
      color: var(--text-muted);
      line-height: 1.35;
      margin-top: 2px;
    }

    /* Rationale Callout */
    .modal-rationale-box {
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      padding: 14px 18px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .modal-rationale-box.top {
      border-left: 3px solid var(--accent-amber);
    }
    .modal-rationale-box.value {
      border-left: 3px solid var(--accent-emerald);
    }
    .rationale-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
    }
    .rationale-badge {
      font-size: 12px;
      font-weight: 700;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .rationale-badge.top {
      color: var(--accent-amber-text);
    }
    .rationale-badge.value {
      color: var(--accent-emerald-text);
    }
    .rationale-score-pill {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      color: var(--text-muted);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      padding: 2px 8px;
      border-radius: 9999px;
    }
    .modal-rationale-text {
      font-size: 13px;
      color: var(--text-body);
      line-height: 1.55;
    }

    /* Point Audit Table */
    .modal-breakdown-wrap {
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      overflow: hidden;
    }
    .modal-breakdown-head {
      display: flex;
      justify-content: space-between;
      padding: 10px 16px;
      background: var(--bg-subsurface);
      border-bottom: 1px solid var(--border-color);
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-muted);
    }
    .score-audit-list {
      display: flex;
      flex-direction: column;
    }
    .score-audit-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 10px 16px;
      border-bottom: 1px solid var(--border-subtle);
      gap: 12px;
    }
    .score-audit-row:last-child {
      border-bottom: none;
    }
    .score-audit-text {
      flex: 1;
      min-width: 0;
    }
    .score-audit-pillar {
      font-size: 13px;
      font-weight: 700;
      color: var(--text-primary);
    }
    .score-audit-desc {
      font-size: 11.5px;
      color: var(--text-muted);
      margin-top: 1px;
    }
    .score-audit-badge {
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 9999px;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .score-audit-badge.pos {
      background: var(--accent-emerald-bg);
      color: var(--accent-emerald-text);
      border: 1px solid var(--accent-emerald-border);
    }
    .score-audit-badge.neg {
      background: #FEE2E2;
      color: #991B1B;
      border: 1px solid #FECACA;
    }
    [data-theme="dark"] .score-audit-badge.neg {
      background: rgba(239, 68, 68, 0.18);
      color: #FCA5A5;
      border: 1px solid rgba(239, 68, 68, 0.35);
    }
    .score-audit-badge.base {
      background: var(--bg-subsurface);
      color: var(--text-muted);
      border: 1px solid var(--border-color);
    }
    .modal-breakdown-total {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 12px 16px;
      background: var(--bg-subsurface);
      border-top: 1px solid var(--border-color);
      font-family: var(--font-sans);
      font-size: 13.5px;
      font-weight: 700;
      color: var(--text-primary);
    }

    /* Mechanic Notes (Pros / Cons) */
    .modal-mechanic-notes {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 12px;
    }
    .notes-col {
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .notes-head {
      font-size: 12px;
      font-weight: 700;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .pros-col .notes-head { color: var(--accent-emerald-text); }
    .cons-col .notes-head { color: var(--accent-amber-text); }
    .notes-list {
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin: 0;
      padding: 0;
    }
    .notes-list li {
      font-size: 12px;
      color: var(--text-body);
      line-height: 1.45;
      display: flex;
      align-items: flex-start;
      gap: 6px;
    }
    .pro-dot {
      color: var(--accent-emerald);
      font-weight: bold;
      font-size: 12px;
      flex-shrink: 0;
    }
    .con-dot {
      color: var(--accent-amber);
      font-size: 12px;
      flex-shrink: 0;
    }

    /* PDI & Official Verification Guide */
    .modal-pdi-box {
      background: var(--bg-subsurface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .modal-pdi-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
    }
    .modal-pdi-title {
      font-size: 12.5px;
      font-weight: 700;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .pdi-official-badge {
      font-family: var(--font-mono);
      font-size: 10px;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--accent-amber-text);
      background: var(--accent-amber-bg);
      border: 1px solid var(--accent-amber-border);
      padding: 2px 7px;
      border-radius: 9999px;
    }
    .modal-pdi-links {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }
    .pdi-portal-link {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 12px;
      min-height: 42px;
      border-radius: var(--radius-md);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-size: 12px;
      font-weight: 600;
      text-decoration: none;
      box-shadow: 0 1px 2px rgba(0,0,0,0.02);
      transition-property: background-color, border-color, color, transform;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .pdi-portal-link:hover {
      background: var(--accent-blue-bg);
      border-color: var(--accent-blue-border);
      color: var(--accent-blue-text);
      transform: translateY(-1px);
    }
    .pdi-portal-name {
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }
    .pdi-arrow {
      font-size: 13px;
      font-weight: 700;
      color: var(--accent-blue);
      margin-left: 4px;
    }
    .pdi-checklist {
      list-style: none;
      padding: 0;
      margin: 0;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .pdi-checklist li {
      font-size: 12px;
      line-height: 1.45;
      color: var(--text-body);
      display: flex;
      align-items: flex-start;
      gap: 8px;
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      padding: 8px 12px;
    }
    .pdi-check-icon {
      color: var(--accent-emerald);
      font-size: 12px;
      font-weight: bold;
      margin-top: 1px;
      flex-shrink: 0;
    }


    /* Empty State */
    .empty-state {
      grid-column: 1 / -1;
      padding: var(--sp-600) var(--sp-300);
      text-align: center;
      background: var(--bg-surface);
      border: 2px dashed var(--border-color);
      border-radius: var(--radius-xl);
      box-shadow: var(--card-shadow);
    }
    .empty-state-icon {
      font-size: 42px;
      margin-bottom: 12px;
      animation: bounce 2s infinite ease-in-out;
    }
    @keyframes bounce {
      0%, 100% { transform: translateY(0); }
      50% { transform: translateY(-6px); }
    }
    .empty-state h3 {
      font-size: 20px;
      font-weight: 700;
      margin-bottom: 8px;
      color: var(--text-primary);
    }
    .empty-state p {
      font-size: 14px;
      color: var(--text-muted);
      margin-bottom: 20px;
      max-width: 480px;
      margin-left: auto;
      margin-right: auto;
    }

    /* shadcn Double-Ring Focus & Reduced Motion Safeguard */
    button:focus-visible, input:focus-visible, select:focus-visible, a:focus-visible {
      outline: none;
      box-shadow: 0 0 0 2px var(--bg-canvas), 0 0 0 4px var(--border-focus);
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
      }
    }

    /* Mobile & Tablet Responsive Optimization (elayadesign/ai-design-skills) */
    @media (max-width: 1100px) {
      .deck-metrics-grid {
        grid-template-columns: repeat(2, 1fr);
      }
      .deck-facets-grid {
        grid-template-columns: repeat(2, 1fr);
      }
      .panel-sources {
        grid-column: 1 / -1;
      }
    }

    @media (max-width: 768px) {
      html, body {
        overflow-x: hidden;
        max-width: 100vw;
      }
      .shell {
        padding: 16px 16px 80px 16px;
        max-width: 100%;
        overflow-x: hidden;
      }
      .site-header {
        height: 54px;
      }
      .site-header-inner {
        height: 54px;
        padding: 0 16px;
        gap: 10px;
        justify-content: space-between;
      }
      .site-header-left {
        flex: 1 1 auto;
        min-width: 0;
        overflow: hidden;
      }
      .nav-brand {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        max-width: 100%;
        overflow: hidden;
      }
      .nav-brand-logo {
        font-size: 20px;
        flex-shrink: 0;
      }
      .nav-brand-name {
        font-size: 14.5px;
        font-weight: 700;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .nav-status-badge {
        display: none;
      }
      .site-header-actions {
        display: flex;
        align-items: center;
        gap: 8px;
        flex-shrink: 0;
      }
      .site-header-actions .nav-search-trigger,
      .site-header-actions .push-alerts-btn,
      .site-header-actions a[href="documentation.html"] {
        display: none !important;
      }
      .theme-toggle-btn #theme-label {
        display: none !important;
      }
      .alert-bell-btn span:first-of-type {
        display: none !important;
      }
      .nav-btn {
        padding: 0 10px;
        height: 36px;
        font-size: 12px;
        gap: 5px;
        flex-shrink: 0;
      }

      /* Relaxed Hero on Mobile */
      .hero-section {
        margin: 0 auto 14px auto;
        padding: 6px 4px 4px 4px;
        text-align: left;
      }
      .hero-badge-row {
        display: flex !important;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 8px;
        justify-content: flex-start;
      }
      .tagline-badge {
        display: none !important;
      }
      .hero-live-pill, .hero-sync-pill {
        font-size: 11px !important;
        padding: 3px 8px !important;
      }
      .hero-tagline-wrap {
        display: none !important;
      }
      .hero-heading {
        font-size: 20px;
        line-height: 26px;
        letter-spacing: -0.02em;
        margin-bottom: 4px;
      }
      .hero-subhead {
        display: none !important;
      }

      /* Mobile Command Bar (Spacious Sticky Header) */
      .mobile-command-bar {
        display: flex !important;
        flex-direction: column;
        gap: 10px;
        position: sticky;
        top: 0;
        z-index: 80;
        background: var(--bg-header);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        padding: 12px 16px;
        border-bottom: 1px solid var(--border-color);
        margin: 0 -16px 16px -16px;
      }
      .mobile-search-row {
        display: flex;
        align-items: center;
        gap: 10px;
        width: 100%;
      }
      .mobile-search-box {
        flex: 1 1 auto;
        min-width: 0;
        position: relative;
        display: flex;
        align-items: center;
      }
      .mobile-search-box .search-icon-svg {
        left: 12px;
        width: 16px;
        height: 16px;
      }
      .mobile-search-input {
        width: 100%;
        height: 44px;
        background: var(--bg-surface);
        border: 1px solid var(--border-color);
        border-radius: var(--radius-md);
        color: var(--text-primary);
        font-family: var(--font-sans);
        font-size: 13.5px;
        padding: 0 36px 0 38px;
        outline: none;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02);
        transition-property: border-color, box-shadow;
        transition-duration: var(--dur-fast);
      }
      .mobile-search-input:focus {
        border-color: var(--border-focus);
        box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
      }
      .btn-mobile-filter-trigger {
        flex-shrink: 0;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        height: 44px;
        padding: 0 14px;
        background: var(--bg-surface);
        border: 1px solid var(--border-color);
        border-radius: var(--radius-md);
        color: var(--text-primary);
        font-family: var(--font-sans);
        font-size: 13px;
        font-weight: 600;
        cursor: pointer;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02);
        transition-property: background-color, border-color, transform;
        transition-duration: 0.15s;
      }
      .btn-mobile-filter-trigger:active {
        transform: scale(0.96);
      }
      .mobile-filter-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 20px;
        height: 20px;
        padding: 0 5px;
        border-radius: 10px;
        font-size: 11px;
        font-weight: 700;
        background: var(--accent-amber);
        color: #0F172A;
        font-variant-numeric: tabular-nums;
      }
      .mobile-theme-btn {
        flex-shrink: 0;
        width: 44px;
        height: 44px;
        border-radius: var(--radius-md);
        background: var(--bg-surface);
        border: 1px solid var(--border-color);
        color: var(--text-primary);
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 16px;
        cursor: pointer;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02);
        transition-property: background-color, border-color, transform;
        transition-duration: var(--dur-fast);
      }
      .mobile-theme-btn:active {
        transform: scale(0.94);
      }
      .mobile-subbar-row {
        display: flex;
        align-items: center;
        gap: 10px;
        width: 100%;
      }
      .mobile-quick-chips-strip {
        flex: 1 1 auto;
        min-width: 0;
        display: flex;
        align-items: center;
        gap: 8px;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
        padding: 2px 0;
      }
      .mobile-quick-chips-strip::-webkit-scrollbar {
        display: none;
      }
      .quick-chip {
        flex-shrink: 0;
        display: inline-flex;
        align-items: center;
        gap: 5px;
        height: 36px;
        padding: 0 14px;
        background: var(--bg-surface);
        border: 1px solid var(--border-color);
        border-radius: var(--radius-pill);
        color: var(--text-body);
        font-family: var(--font-sans);
        font-size: 12.5px;
        font-weight: 500;
        cursor: pointer;
        white-space: nowrap;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02);
        transition-property: background-color, border-color, color, transform;
        transition-duration: var(--dur-fast);
      }
      .quick-chip:active {
        transform: scale(0.95);
      }
      .quick-chip.active {
        background: var(--accent-amber-bg);
        border-color: var(--accent-amber);
        color: var(--accent-amber-text);
        font-weight: 600;
        box-shadow: 0 2px 6px rgba(245, 158, 11, 0.15);
      }
      .qchip-count {
        font-size: 10.5px;
        font-weight: 600;
        opacity: 0.9;
        font-variant-numeric: tabular-nums;
        background: rgba(0, 0, 0, 0.06);
        padding: 1px 5px;
        border-radius: 6px;
      }
      [data-theme="dark"] .qchip-count {
        background: rgba(255, 255, 255, 0.12);
      }
      .mobile-sort-wrap {
        flex-shrink: 0;
      }
      .mobile-sort-select {
        height: 36px;
        background: var(--bg-surface);
        border: 1px solid var(--border-color);
        border-radius: var(--radius-md);
        color: var(--text-primary);
        font-family: var(--font-sans);
        font-size: 12.5px;
        font-weight: 500;
        padding: 0 8px;
        outline: none;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02);
      }

      /* Filter Deck as Slide-up Bottom Sheet on Mobile */
      .filter-deck {
        display: none !important;
      }

      body.mobile-drawer-open .mobile-filter-backdrop {
        display: block !important;
        position: fixed !important;
        inset: 0 !important;
        background: rgba(0, 0, 0, 0.65) !important;
        backdrop-filter: blur(8px) !important;
        -webkit-backdrop-filter: blur(8px) !important;
        z-index: 999 !important;
        opacity: 1 !important;
      }

      body.mobile-drawer-open .filter-deck {
        display: flex !important;
        position: fixed !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        top: auto !important;
        width: 100% !important;
        max-width: 100% !important;
        height: 88vh !important;
        max-height: 88vh !important;
        z-index: 1000 !important;
        background: var(--bg-surface) !important;
        border-radius: 24px 24px 0 0 !important;
        border: 1px solid var(--border-color) !important;
        box-shadow: 0 -12px 48px rgba(0, 0, 0, 0.25) !important;
        padding: 0 !important;
        margin: 0 !important;
        overflow: hidden !important;
        animation: slideUpDrawer 0.28s cubic-bezier(0.16, 1, 0.3, 1) forwards !important;
      }

      .mobile-drawer-header {
        display: flex !important;
        flex-direction: column;
        padding: 14px 20px 14px 20px;
        border-bottom: 1px solid var(--border-color);
        background: var(--bg-subsurface);
        flex-shrink: 0;
      }
      .sheet-handle-bar {
        width: 44px;
        height: 4px;
        border-radius: 2px;
        background: var(--border-color);
        margin: 0 auto 10px auto;
      }
      .drawer-title-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
      }
      .drawer-title {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 16.5px;
        font-weight: 700;
        color: var(--text-primary);
      }
      .drawer-count-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 22px;
        height: 22px;
        padding: 0 7px;
        border-radius: 11px;
        font-size: 11.5px;
        font-weight: 700;
        background: var(--accent-amber);
        color: #0F172A;
      }
      .drawer-header-actions {
        display: flex;
        align-items: center;
        gap: 12px;
      }
      .btn-drawer-reset {
        background: none;
        border: none;
        color: var(--accent-amber);
        font-size: 13px;
        font-weight: 600;
        cursor: pointer;
        padding: 6px 8px;
      }
      .btn-drawer-close {
        background: var(--bg-surface);
        border: 1px solid var(--border-color);
        color: var(--text-primary);
        width: 34px;
        height: 34px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        cursor: pointer;
        font-size: 15px;
      }

      .deck-row-primary {
        display: none !important;
      }

      .drawer-accordion-wrap {
        flex: 1 1 auto !important;
        display: flex !important;
        flex-direction: column !important;
        min-height: 0 !important;
        opacity: 1 !important;
        pointer-events: auto !important;
        border-top: none !important;
        padding-top: 0 !important;
      }
      .drawer-scrollable-body {
        display: flex !important;
        flex-direction: column !important;
        gap: 14px !important;
        overflow-y: auto !important;
        -webkit-overflow-scrolling: touch !important;
        padding: 16px 20px 100px 20px !important;
        flex: 1 1 auto !important;
      }

      .deck-metrics-grid {
        display: flex !important;
        flex-direction: column !important;
        gap: 12px !important;
      }
      .deck-facets-grid {
        display: flex !important;
        flex-direction: column !important;
        gap: 12px !important;
      }
      .filter-panel {
        padding: 16px 18px;
        gap: 12px;
        border-radius: var(--radius-lg);
      }

      .mobile-drawer-footer {
        display: flex !important;
        position: absolute;
        bottom: 0;
        left: 0;
        right: 0;
        padding: 14px 20px;
        background: var(--bg-surface);
        border-top: 1px solid var(--border-color);
        box-shadow: 0 -4px 16px rgba(0,0,0,0.08);
        z-index: 10;
      }
      .btn-drawer-apply {
        width: 100%;
        height: 50px;
        border-radius: var(--radius-md);
        background: var(--accent-amber);
        color: #0F172A;
        border: none;
        font-family: var(--font-sans);
        font-size: 15px;
        font-weight: 700;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        cursor: pointer;
        box-shadow: 0 4px 14px rgba(245, 158, 11, 0.35);
      }
      .btn-drawer-apply:active {
        transform: scale(0.98);
      }

      .grid {
        grid-template-columns: 1fr;
        gap: 20px;
      }
      .card-photo {
        height: 200px;
      }
      .card-content {
        padding: 18px 20px;
        gap: 12px;
      }
      .badge-grade {
        max-width: 54%;
        font-size: 10.5px;
        padding: 3px 8px;
      }
      .card-badges-top-right {
        max-width: 46%;
      }
      .source-tag {
        font-size: 10.5px;
        padding: 3px 8px;
      }
      .car-title {
        font-size: 16.5px;
      }
      .pricing-val-main {
        font-size: 23px;
      }
      .results-bar {
        padding: 6px 2px 14px 2px;
        font-size: 12px;
        gap: 8px;
      }
      .results-meta {
        font-size: 12px;
      }
      .card-footer {
        display: flex;
        align-items: center;
        gap: 8px;
        padding-top: 14px;
        margin-top: auto;
      }
      .card-audit-btn {
        flex: 1 1 0;
        min-width: 0;
        height: 44px;
        font-size: 12.5px;
        font-weight: 600;
        padding: 0 8px;
        white-space: nowrap;
        text-overflow: ellipsis;
        overflow: hidden;
      }
      .cta-primary-btn {
        flex: 1.25 1 0;
        min-width: 0;
        height: 44px;
        font-size: 12.5px;
        font-weight: 700;
        padding: 0 8px;
        white-space: nowrap;
        text-overflow: ellipsis;
        overflow: hidden;
      }
      .card-hide-btn {
        width: 44px;
        height: 44px;
        min-width: 44px;
        flex-shrink: 0;
      }
    }

    /* Mobile Sheet / Price Details Modal (Phones <= 640px) */
    @media (max-width: 640px) {
      .score-modal-backdrop {
        padding: 0;
        align-items: flex-end;
      }
      .score-modal {
        border-radius: 20px 20px 0 0;
        max-height: 88vh;
        width: 100%;
        max-width: 100%;
        border-bottom: none;
      }
      .modal-sheet-handle {
        display: block;
        width: 40px;
        height: 4px;
        border-radius: 9999px;
        background: var(--border-color);
        margin: 0 auto 12px auto;
      }
      .score-modal-header {
        padding: 14px 18px;
      }
      .score-modal-body {
        padding: 16px 18px 24px 18px;
        gap: 14px;
      }
      .telemetry-grid {
        grid-template-columns: 1fr;
        gap: 10px;
      }
      .modal-mechanic-notes {
        grid-template-columns: 1fr;
        gap: 10px;
      }
      .modal-pdi-links {
        grid-template-columns: 1fr;
        gap: 8px;
      }
      .score-modal-footer {
        padding: 12px 16px;
        flex-direction: column-reverse;
        gap: 8px;
      }
      .score-modal-footer-actions {
        width: 100%;
        display: flex;
        gap: 8px;
      }
      .score-modal-footer-actions .modal-dismiss-btn {
        flex: 1;
        height: 46px;
      }
      .score-modal-footer-actions .modal-action-cta {
        flex: 2;
        height: 46px !important;
        justify-content: center;
      }
      .modal-hide-btn {
        width: 100%;
        height: 40px;
        justify-content: center;
      }
    }

    /* Small Phone Optimization (iPhone SE / 360px - 380px) */
    @media (max-width: 380px) {
      .shell {
        padding: 12px 12px 64px 12px;
      }
      .mobile-command-bar {
        padding: 10px 12px;
        margin: 0 -12px 14px -12px;
      }
      .nav-brand span:not(.pulse-dot) {
        font-size: 12px;
      }
      .nav-btn {
        padding: 4px 8px;
        font-size: 11px;
      }
      .pricing-val-main {
        font-size: 21px;
      }
      .pricing-val-top {
        font-size: 13px;
      }
      .card-content {
        padding: 16px 16px;
      }
      .card-audit-btn, .cta-primary-btn {
        font-size: 11.5px;
        padding: 0 6px;
      }
    }

    /* Mobile Touch & Viewport Polish */
    @media (hover: none) and (pointer: coarse) {
      button, a, select, input {
        -webkit-tap-highlight-color: transparent;
      }
      .facet-pill, .preset-chip-btn, .nav-btn, .cta-primary-btn, .card-audit-btn, .card-hide-btn {
        min-height: 42px;
      }
      .cta-primary-btn, .card-audit-btn {
        height: 44px;
      }
      .card-hide-btn {
        width: 44px;
        height: 44px;
        min-width: 44px;
      }
    }

    /* Polished Brand & Navbar Elements */
    .nav-brand-icon {
      width: 26px;
      height: 26px;
      border-radius: 6px;
      flex-shrink: 0;
      box-shadow: 0 2px 6px rgba(0,0,0,0.12);
      transition: transform var(--dur-fast) var(--ease-base);
    }
    .nav-brand:hover .nav-brand-icon {
      transform: scale(1.06);
    }
    .nav-brand-pill {
      display: inline-flex;
      align-items: center;
      padding: 2px 7px;
      border-radius: var(--radius-pill);
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 0.04em;
      background: rgba(16, 185, 129, 0.12);
      color: var(--badge-fair-text);
      border: 1px solid rgba(16, 185, 129, 0.28);
      text-transform: uppercase;
      margin-left: 2px;
      flex-shrink: 0;
    }
    @media (max-width: 640px) {
      .nav-brand-pill {
        display: none;
      }
    }

    /* Hero Platform Indicator Bar */
    .hero-platforms-bar {
      display: flex;
      align-items: center;
      justify-content: center;
      flex-wrap: wrap;
      gap: 8px 12px;
      margin-top: 14px;
    }
    .hero-plat-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: var(--radius-pill);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      font-size: 11.5px;
      color: var(--text-secondary);
      box-shadow: 0 1px 3px rgba(0,0,0,0.02);
      transition-property: border-color, transform, box-shadow;
      transition-duration: var(--dur-fast);
      transition-timing-function: var(--ease-base);
    }
    .hero-plat-badge:hover {
      border-color: var(--border-hover);
      transform: translateY(-1px);
    }
    .hero-plat-badge strong {
      color: var(--text-primary);
      font-weight: 600;
    }

    /* Market-Ready Comprehensive Footer */
    .site-footer {
      margin-top: 48px;
      padding-top: 36px;
      border-top: 1px solid var(--border-color);
      color: var(--text-secondary);
      font-size: 13px;
    }
    .footer-top-grid {
      display: grid;
      grid-template-columns: 2fr 1.2fr 1.5fr 1.2fr;
      gap: 32px 24px;
      margin-bottom: 32px;
    }
    .footer-brand-wrap {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .footer-brand-title {
      display: flex;
      align-items: center;
      gap: 8px;
      font-weight: 700;
      font-size: 15px;
      color: var(--text-primary);
      text-decoration: none;
    }
    .footer-brand-icon {
      width: 22px;
      height: 22px;
      border-radius: 5px;
    }
    .footer-brand-desc {
      font-size: 12.5px;
      line-height: 1.55;
      color: var(--text-muted);
      max-width: 320px;
    }
    .footer-live-stats {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 4px;
    }
    .footer-stat-pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 8px;
      font-size: 11px;
      border-radius: var(--radius-pill);
      background: var(--bg-surface);
      border: 1px solid var(--border-color);
      color: var(--text-secondary);
    }
    .footer-col-title {
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-primary);
      margin-bottom: 12px;
    }
    .footer-links-list {
      list-style: none;
      padding: 0;
      margin: 0;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .footer-link {
      color: var(--text-muted);
      text-decoration: none;
      font-size: 12.5px;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: color var(--dur-fast) var(--ease-base);
    }
    .footer-link:hover {
      color: var(--accent-primary);
    }
    .footer-link-badge {
      font-size: 9.5px;
      font-weight: 700;
      padding: 1px 5px;
      border-radius: 4px;
      background: rgba(59, 130, 246, 0.12);
      color: #3b82f6;
      text-transform: uppercase;
    }
    .footer-bottom {
      padding: 20px 0 28px 0;
      border-top: 1px solid var(--border-color);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      font-size: 11.5px;
      color: var(--text-muted);
    }
    .footer-disclaimer {
      max-width: 600px;
      line-height: 1.5;
    }
    .footer-credits {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .footer-credits a {
      color: var(--text-secondary);
      text-decoration: none;
      font-weight: 600;
    }
    .footer-credits a:hover {
      color: var(--accent-primary);
    }
    @media (max-width: 900px) {
      .footer-top-grid {
        grid-template-columns: 1fr 1fr;
        gap: 28px 20px;
      }
    }
    @media (max-width: 580px) {
      .footer-top-grid {
        grid-template-columns: 1fr;
        gap: 24px;
      }
      .footer-bottom {
        flex-direction: column;
        align-items: flex-start;
      }
    }
  </style>
</head>
<body>

  <!-- Top Site Navigation -->
  <header class="site-header" role="banner">
    <div class="site-header-inner">
      <div class="site-header-left">
        <a href="#" class="nav-brand" title="Bangalore & Hyderabad Car Radar — Verified Used Cars">
          <img src="favicon.svg" alt="Car Radar" class="nav-brand-icon" />
          <span class="nav-brand-name">BLR · HYD Car Radar</span>
          <span class="nav-brand-pill">LIVE RADAR</span>
        </a>
        <div class="nav-status-badge">
          <span class="pulse-dot" aria-hidden="true"></span>
          <span>Score 80+ (≤₹4L): <strong id="tele-curated">0</strong></span>
          <span class="status-sep">·</span>
          <span><span id="tele-total">0</span> cars</span>
        </div>
      </div>
      <nav class="site-header-actions" aria-label="Main Navigation">
        <button type="button" class="nav-search-trigger" onclick="openCmdk()" title="Quick search cars, brands or budget (⌘K)">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <span>Find</span>
          <kbd>⌘K</kbd>
        </button>
        <button type="button" class="nav-btn theme-toggle-btn" id="theme-toggle-btn" onclick="toggleTheme()" title="Switch Light/Dark Theme" aria-label="Switch Light/Dark Theme">
          <span id="theme-icon" aria-hidden="true">🌙</span>
          <span id="theme-label">Dark</span>
        </button>
        <button type="button" class="nav-btn alert-bell-btn" onclick="toggleAlertsModal()" title="View Recent Deal Alerts">
          <svg class="btn-nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path><path d="M13.73 21a2 2 0 0 1-3.46 0"></path></svg>
          <span>Price Drops</span>
          <span id="badge-alerts-count" class="alert-count-pill">0</span>
        </button>
        <button type="button" class="nav-btn push-alerts-btn" id="btn-open-push" onclick="openPushModal()" title="Instant Mobile Phone Alerts">
          <svg class="btn-nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8a6 6 0 0 0-9.33-5"></path><path d="M22 12A10 10 0 0 0 8.5 2.18"></path><rect x="2" y="6" width="12" height="16" rx="2"></rect><line x1="8" y1="18" x2="8.01" y2="18"></line></svg>
          <span>Phone Alerts</span>
        </button>
        <a href="documentation.html" class="nav-btn" title="Beginner Buying Guide & FAQs">
          <svg class="btn-nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>
          <span>Guide</span>
        </a>
      </nav>
    </div>
  </header>

  <div class="shell">
    <!-- Hero Section (Playful & Friendly) -->
    <header class="hero-section">
      <div class="hero-badge-row">
        <span class="tagline-badge">🚗 BLR &amp; HYD Car Radar</span>
        <span class="hero-live-pill" id="hero-live-pill">● <span id="hero-live-count">""" + f"{len(cars):,}" + """</span> verified cars live</span>
        <span class="hero-sync-pill" id="hero-sync-pill">⏱️ Synced <span id="hero-sync-time">""" + sync_time_str + """</span></span>
      </div>
      <h1 class="heading-1 hero-heading">Find verified cars in Bangalore &amp; Hyderabad — zero RTO surprises ✨</h1>
      <p class="body-3 hero-subhead">
        Honest price ratings, live RTO state &amp; tax checks, owner history, and zero sales pressure across 4 top marketplaces.
      </p>
      <div class="city-switcher-bar" id="city-switcher-bar" role="tablist" aria-label="City Filter">
        <span class="seg-slider-bg" aria-hidden="true"></span>
        <button type="button" class="city-seg-btn active" id="btn-city-all" data-city="all" onclick="setCity('all')" role="tab">
          <span>🌆 All Cities</span>
          <span class="city-seg-count" id="city-count-all">""" + f"{len(cars):,}" + """</span>
        </button>
        <button type="button" class="city-seg-btn" id="btn-city-bangalore" data-city="bangalore" onclick="setCity('bangalore')" role="tab">
          <span>🏙️ Bangalore</span>
          <span class="city-seg-count" id="city-count-blr">""" + f"{blr_total:,}" + """</span>
        </button>
        <button type="button" class="city-seg-btn" id="btn-city-hyderabad" data-city="hyderabad" onclick="setCity('hyderabad')" role="tab">
          <span>🕌 Hyderabad</span>
          <span class="city-seg-count" id="city-count-hyd">""" + f"{hyd_total:,}" + """</span>
        </button>
      </div>
      <div class="hero-platforms-bar">
        <span class="hero-plat-badge"><span class="source-dot spinny-dot"></span><strong>Spinny</strong><span class="hero-plat-count">(<span id="hero-count-spinny">""" + f"{spinny_total:,}" + """</span>)</span></span>
        <span class="hero-plat-badge"><span class="source-dot cars24-dot"></span><strong>Cars24</strong><span class="hero-plat-count">(<span id="hero-count-cars24">""" + f"{cars24_total:,}" + """</span>)</span></span>
        <span class="hero-plat-badge"><span class="source-dot truwo-dot"></span><strong>Truwo</strong><span class="hero-plat-count">(<span id="hero-count-truwo">""" + f"{truwo_total:,}" + """</span>)</span></span>
        <span class="hero-plat-badge"><span class="source-dot olx-dot"></span><strong>OLX</strong><span class="hero-plat-count">(<span id="hero-count-olx">""" + f"{olx_total:,}" + """</span>)</span></span>
      </div>
    </header>

    <!-- Mobile Command & Quick Facet Bar (Visible only on mobile <= 768px) -->
    <div class="mobile-command-bar" id="mobile-command-bar">
      <!-- Line 1: Search + Filters Button + Theme Toggle -->
      <div class="mobile-search-row">
        <div class="mobile-search-box">
          <svg class="search-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
          <input 
            type="text" 
            id="ctrl-mobile-search" 
            class="mobile-search-input" 
            placeholder="Search make, model, hub..." 
            oninput="onSearchInput(this.value)"
          />
          <button type="button" id="btn-clear-mobile-search" class="search-clear-btn" onclick="clearSearch()" title="Clear search">✕</button>
        </div>

        <button type="button" class="btn-mobile-filter-trigger" id="btn-open-filters" onclick="openMobileFilters()" aria-label="Open Filter Drawer">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
            <line x1="4" y1="21" x2="4" y2="14"></line><line x1="4" y1="10" x2="4" y2="3"></line>
            <line x1="12" y1="21" x2="12" y2="12"></line><line x1="12" y1="8" x2="12" y2="3"></line>
            <line x1="20" y1="21" x2="20" y2="16"></line><line x1="20" y1="12" x2="20" y2="3"></line>
            <line x1="1" y1="14" x2="7" y2="14"></line><line x1="9" y1="8" x2="15" y2="8"></line><line x1="17" y1="16" x2="23" y2="16"></line>
          </svg>
          <span>Filters</span>
          <span class="mobile-filter-badge" id="mobile-filter-badge" style="display:none;">0</span>
        </button>

        <button type="button" class="mobile-theme-btn" id="mobile-theme-btn" onclick="toggleTheme()" title="Switch Light/Dark Theme" aria-label="Switch Light/Dark Theme">
          <span id="mobile-theme-icon" aria-hidden="true">🌙</span>
        </button>
      </div>

      <!-- Line 2: 4 Clean Quick Chips + Sort Select -->
      <div class="mobile-subbar-row">
        <div class="mobile-quick-chips-strip" id="mobile-quick-strip" role="toolbar" aria-label="Quick Filters">
          <button type="button" class="quick-chip active" id="qchip-curated" onclick="toggleQuickFilter('curated')">
            <span>🎯 ≤₹4L · 80+</span>
            <span class="qchip-count" id="qcount-curated">0</span>
          </button>
          <button type="button" class="quick-chip" id="qchip-auto" onclick="toggleQuickFilter('transmission', 'automatic')">
            <span>⚡ Automatic</span>
          </button>
          <button type="button" class="quick-chip" id="qchip-under4l" onclick="toggleQuickFilter('budget4l')">
            <span>💰 Under ₹4L</span>
          </button>
          <button type="button" class="quick-chip" id="qchip-local-rto" onclick="toggleQuickFilter('rto', 'local')">
            <span>🏛️ Local RTO</span>
          </button>
          <button type="button" class="quick-chip" id="qchip-city-blr" onclick="setCity('bangalore')">
            <span>🏙️ Bangalore</span>
          </button>
          <button type="button" class="quick-chip" id="qchip-city-hyd" onclick="setCity('hyderabad')">
            <span>🕌 Hyderabad</span>
          </button>
          <button type="button" class="quick-chip" id="qchip-all" onclick="setViewMode('all')">
            <span>All Cars</span>
            <span class="qchip-count" id="qcount-all">0</span>
          </button>
        </div>

        <div class="mobile-sort-wrap">
          <select id="ctrl-mobile-sort" class="mobile-sort-select" onchange="onSortChange(this.value)" aria-label="Sort cars">
            <option value="score">Score: High-Low</option>
            <option value="price_asc">Price: Low-High</option>
            <option value="price_desc">Price: High-Low</option>
            <option value="discount_desc">Savings %</option>
            <option value="year_desc">Year: Newest</option>
            <option value="km_asc">KM: Lowest</option>
          </select>
        </div>
      </div>
    </div>

    <!-- Mobile Drawer Backdrop Overlay -->
    <div class="mobile-filter-backdrop" id="mobile-filter-backdrop" onclick="closeMobileFilters()"></div>

    <!-- Minimalist Filter Toolbar / Mobile Drawer (elayadesign/ai-design-skills) -->
    <section class="filter-deck" id="filter-workbench" aria-label="Car Filter Control Deck">
      <!-- Mobile Drawer Top Bar (Hidden on desktop) -->
      <div class="mobile-drawer-header">
        <div class="sheet-handle-bar"></div>
        <div class="drawer-title-row">
          <div class="drawer-title">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" style="color:var(--accent-amber);">
              <line x1="4" y1="21" x2="4" y2="14"></line><line x1="4" y1="10" x2="4" y2="3"></line>
              <line x1="12" y1="21" x2="12" y2="12"></line><line x1="12" y1="8" x2="12" y2="3"></line>
              <line x1="20" y1="21" x2="20" y2="16"></line><line x1="20" y1="12" x2="20" y2="3"></line>
              <line x1="1" y1="14" x2="7" y2="14"></line><line x1="9" y1="8" x2="15" y2="8"></line><line x1="17" y1="16" x2="23" y2="16"></line>
            </svg>
            <span>Filters</span>
            <span class="drawer-count-badge" id="drawer-active-count">0</span>
          </div>
          <div class="drawer-header-actions">
            <button type="button" class="btn-drawer-reset" onclick="resetAll()">Reset All</button>
            <button type="button" class="btn-drawer-close" onclick="closeMobileFilters()" title="Close filters">✕</button>
          </div>
        </div>
      </div>

      <!-- Line 1: Instant Search, Curated Presets & Sort -->
      <div class="deck-row-primary">
        <div class="deck-search-wrap">
          <svg class="search-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
          <input 
            type="text" 
            id="ctrl-search" 
            class="deck-search-input" 
            placeholder="Search make, model, hub, variant..." 
            oninput="onSearchInput(this.value)"
          />
          <button type="button" id="btn-clear-search" class="search-clear-btn" onclick="clearSearch()" title="Clear search">✕</button>
        </div>

        <div class="deck-segmented-scope" id="deck-scope-bar" role="tablist" aria-label="Inventory Scope">
          <span class="seg-slider-bg" aria-hidden="true"></span>
          <button type="button" class="scope-segment active curated" id="btn-mode-curated" onclick="setViewMode('curated')" role="tab">
            <span>🎯 ≤₹4L · Score 80+</span>
            <span class="scope-count" id="badge-curated-count">0</span>
          </button>
          <button type="button" class="scope-segment" id="btn-quick-auto" onclick="toggleQuickFilter('transmission', 'automatic')" role="tab">
            <span>⚡ Automatic</span>
          </button>
          <button type="button" class="scope-segment" id="btn-quick-4l" onclick="toggleQuickFilter('budget4l')" role="tab">
            <span>💰 Under ₹4L</span>
          </button>
          <button type="button" class="scope-segment" id="btn-mode-all" onclick="setViewMode('all')" role="tab">
            <span>All Cars</span>
            <span class="scope-count" id="badge-all-count">0</span>
          </button>
        </div>

        <div class="deck-actions-right">
          <div class="deck-sort-wrap">
            <select id="ctrl-sort" class="deck-select" onchange="onSortChange(this.value)">
              <option value="score">Deal Score (High–Low)</option>
              <option value="price_asc">Price: Low to High</option>
              <option value="price_desc">Price: High to Low</option>
              <option value="discount_desc">On-Road Savings %</option>
              <option value="year_desc">Model Year (Newest)</option>
              <option value="km_asc">Mileage (Lowest KM)</option>
            </select>
          </div>
          <button type="button" class="btn-toggle-filters" id="btn-toggle-desktop-filters" onclick="toggleDesktopFilters()" aria-expanded="false" title="Show or hide advanced filters">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true">
              <line x1="4" y1="21" x2="4" y2="14"></line><line x1="4" y1="10" x2="4" y2="3"></line>
              <line x1="12" y1="21" x2="12" y2="12"></line><line x1="12" y1="8" x2="12" y2="3"></line>
              <line x1="20" y1="21" x2="20" y2="16"></line><line x1="20" y1="12" x2="20" y2="3"></line>
              <line x1="1" y1="14" x2="7" y2="14"></line><line x1="9" y1="8" x2="15" y2="8"></line><line x1="17" y1="16" x2="23" y2="16"></line>
            </svg>
            <span>Filters</span>
            <span class="desktop-filter-badge" id="desktop-filter-badge" style="display:none;">0</span>
          </button>
        </div>
      </div>

      <!-- Smooth CSS Grid Accordion Wrapper on Desktop / Scroll Body on Mobile -->
      <div class="drawer-accordion-wrap">
      <div class="drawer-scrollable-body">
        <!-- Symmetrical 4-Card Numerical / Continuous Ranges Grid -->
        <div class="deck-metrics-grid">
        <!-- Metric 1: Budget Range (Min, Max, Slider) -->
        <div class="filter-panel panel-budget">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">💰 Maximum Budget</span>
              <span class="range-readout-badge" id="price-readout">Up to ₹5.00L</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearPrice()" title="Clear budget limits">Any Price</button>
          </div>
          <div class="num-range-row">
            <div class="num-box">
              <span class="num-label">Min</span>
              <div class="num-input-inner">
                <span class="num-currency">₹</span>
                <input 
                  type="number" 
                  id="ctrl-min-price" 
                  class="num-field" 
                  placeholder="0.0" 
                  step="0.25" 
                  min="0" 
                  max="25"
                  value=""
                  oninput="onMinPriceInput(this.value)"
                />
                <span class="num-unit">L</span>
              </div>
            </div>
            <span class="num-range-divider">—</span>
            <div class="num-box">
              <span class="num-label">Max</span>
              <div class="num-input-inner">
                <span class="num-currency">₹</span>
                <input 
                  type="number" 
                  id="ctrl-max-price" 
                  class="num-field" 
                  placeholder="4.0" 
                  step="0.25" 
                  min="0.5" 
                  max="25"
                  value="4.0"
                  oninput="onMaxPriceInput(this.value)"
                />
                <span class="num-unit">L</span>
              </div>
            </div>
          </div>
          <div class="slider-track-wrap">
            <input 
              type="range" 
              id="ctrl-price-range" 
              class="range-slider-accent" 
              min="1.0" 
              max="15.0" 
              step="0.25" 
              value="4.0" 
              oninput="onPriceSlider(this.value)"
              aria-label="Budget Range Slider"
            />
            <div class="slider-ticks">
              <span>₹1L</span>
              <span>₹2.5L</span>
              <span>₹4L</span>
              <span>₹7L</span>
              <span>₹10L</span>
              <span>₹15L+</span>
            </div>
          </div>
        </div>

        <!-- Metric 2: Model Year (Year Floor Pills) -->
        <div class="filter-panel panel-year">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">📅 Car Age</span>
              <span class="range-readout-badge" id="year-readout">Any Year</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearYear()" title="Clear year filter">All Years</button>
          </div>
          <div class="btn-group-row-pills" id="year-pills">
            <button type="button" class="ctrl-btn pill-all active" data-val="0" onclick="setYear(0, this)">All</button>
            <button type="button" class="ctrl-btn pill-item" data-val="2016" onclick="setYear(2016, this)">2016+</button>
            <button type="button" class="ctrl-btn pill-item" data-val="2018" onclick="setYear(2018, this)">2018+</button>
            <button type="button" class="ctrl-btn pill-item" data-val="2020" onclick="setYear(2020, this)">2020+</button>
            <button type="button" class="ctrl-btn pill-item" data-val="2022" onclick="setYear(2022, this)">2022+</button>
          </div>
        </div>

        <!-- Metric 3: Maximum Mileage (KM Pills) -->
        <div class="filter-panel panel-mileage">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">🛣️ Kilometers Driven</span>
              <span class="range-readout-badge" id="km-readout">≤ 80k km</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearKm()" title="Clear mileage ceiling">Any KM</button>
          </div>
          <div class="btn-group-row-pills" id="km-pills">
            <button type="button" class="ctrl-btn pill-all" data-val="0" onclick="setMaxKm(0, this)">Any</button>
            <button type="button" class="ctrl-btn pill-item" data-val="40000" onclick="setMaxKm(40000, this)">≤ 40k</button>
            <button type="button" class="ctrl-btn pill-item" data-val="60000" onclick="setMaxKm(60000, this)">≤ 60k</button>
            <button type="button" class="ctrl-btn pill-item active" data-val="80000" onclick="setMaxKm(80000, this)">≤ 80k</button>
            <button type="button" class="ctrl-btn pill-item" data-val="100000" onclick="setMaxKm(100000, this)">≤ 100k</button>
          </div>
        </div>

        <!-- Metric 4: On-Road Savings % -->
        <div class="filter-panel panel-discount">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">🏷️ On-Road Savings</span>
              <span class="range-readout-badge" id="discount-readout">Any Savings</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearDiscount()" title="Clear discount filter">Any</button>
          </div>
          <div class="btn-group-row-pills" id="discount-pills">
            <button type="button" class="ctrl-btn pill-all active" data-val="0" onclick="setDiscount(0, this)">All</button>
            <button type="button" class="ctrl-btn pill-item" data-val="20" onclick="setDiscount(20, this)">20%+</button>
            <button type="button" class="ctrl-btn pill-item" data-val="35" onclick="setDiscount(35, this)">35%+</button>
            <button type="button" class="ctrl-btn pill-item" data-val="50" onclick="setDiscount(50, this)">50%+</button>
          </div>
        </div>
      </div>

      <!-- Dedicated Concrete Location & Neighborhood Filter (Full Width) -->
      <div class="filter-panel panel-location">
        <div class="panel-header">
          <div class="panel-title-wrap">
            <span class="panel-label">📍 Location &amp; Hub Area</span>
            <span class="range-readout-badge" id="locations-readout">All Areas</span>
          </div>
          <button type="button" class="btn-panel-action" onclick="clearLocationFilter()" title="Reset location selection">All Areas</button>
        </div>
        <div class="loc-controls-row">
          <div class="loc-search-wrap">
            <span class="loc-search-icon" aria-hidden="true">📍</span>
            <input
              type="text"
              id="ctrl-location-search"
              class="loc-search-input"
              placeholder="Filter area, mall, or hub (e.g. Whitefield, Kondapur)..."
              oninput="onLocationSearchInput(this.value)"
            />
            <button type="button" id="btn-clear-location" class="search-clear-btn" onclick="clearLocationSearch()" title="Clear area filter" style="right:4px; width:26px; height:26px;">✕</button>
          </div>
          <div class="loc-chips-wrap" id="locations-pills">
            <!-- Dynamically populated for active city -->
          </div>
        </div>
      </div>

      <!-- Symmetrical Concrete Specs Grid (Transmission, Fuel, Owners, RTO, Sources) -->
      <div class="deck-facets-grid">
        <!-- Control 5: Dedicated Transmission Filter (elayadesign/ai-design-skills) -->
        <div class="filter-panel panel-transmission">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">🚦 Gearbox Choice</span>
              <span class="range-readout-badge" id="trans-readout">Any Gearbox</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearMultiFilter('transmissions')" title="Reset transmission filter">All Gears</button>
          </div>
          <div class="btn-group-row-pills" id="transmissions-pills" role="radiogroup" aria-label="Transmission">
            <button type="button" class="ctrl-btn pill-all active" onclick="clearMultiFilter('transmissions')">
              All <span class="btn-count" id="count-trans-all">1,780</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="automatic" onclick="toggleMultiFilter('transmissions', 'automatic')">
              <span class="btn-icon-symbol">⚡</span><span>Auto</span> <span class="btn-count" id="count-trans-auto">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="manual" onclick="toggleMultiFilter('transmissions', 'manual')">
              <span class="btn-icon-symbol">🕹️</span><span>Manual</span> <span class="btn-count" id="count-trans-manual">0</span>
            </button>
          </div>
        </div>

        <!-- Control 6: Dedicated Fuel Type Filter -->
        <div class="filter-panel panel-fuel">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">⛽ Fuel Choice</span>
              <span class="range-readout-badge" id="fuel-readout">Any Fuel</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearMultiFilter('fuels')" title="Reset fuel filter">All Fuels</button>
          </div>
          <div class="btn-group-row-pills" id="fuels-pills" role="radiogroup" aria-label="Fuel">
            <button type="button" class="ctrl-btn pill-all active" onclick="clearMultiFilter('fuels')">
              All <span class="btn-count" id="count-fuel-all">1,780</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="petrol" onclick="toggleMultiFilter('fuels', 'petrol')">
              <span class="btn-icon-symbol">⛽</span><span>Petrol</span> <span class="btn-count" id="count-petrol">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="diesel" onclick="toggleMultiFilter('fuels', 'diesel')">
              <span class="btn-icon-symbol">🛢️</span><span>Diesel</span> <span class="btn-count" id="count-diesel">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="cng" onclick="toggleMultiFilter('fuels', 'cng')">
              <span class="btn-icon-symbol">🍃</span><span>CNG</span> <span class="btn-count" id="count-cng">0</span>
            </button>
          </div>
        </div>

        <!-- Control 7: Dedicated Number of Owners Filter -->
        <div class="filter-panel panel-owners">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">👤 Ownership History</span>
              <span class="range-readout-badge" id="owners-readout">Any Owners</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearMultiFilter('owners')" title="Reset owners filter">All</button>
          </div>
          <div class="btn-group-row-pills" id="owners-pills" role="radiogroup" aria-label="Number of Owners">
            <button type="button" class="ctrl-btn pill-all active" onclick="clearMultiFilter('owners')">
              All <span class="btn-count" id="count-owners-all">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="1" onclick="toggleMultiFilter('owners', '1')">
              <span class="btn-icon-symbol">🥇</span><span>1st Owner</span> <span class="btn-count" id="count-owners-1">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="2" onclick="toggleMultiFilter('owners', '2')">
              <span class="btn-icon-symbol">🥈</span><span>2nd Owner</span> <span class="btn-count" id="count-owners-2">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="3+" onclick="toggleMultiFilter('owners', '3+')">
              <span class="btn-icon-symbol">🥉</span><span>3+ Owners</span> <span class="btn-count" id="count-owners-3plus">0</span>
            </button>
          </div>
        </div>

        <!-- Control 7b: RTO Registration & Out-of-State Compliance Filter -->
        <div class="filter-panel panel-rto">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">🏛️ RTO &amp; State Check</span>
              <span class="range-readout-badge" id="rtos-readout">Any RTO</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearMultiFilter('rtos')" title="Reset RTO filter">All</button>
          </div>
          <div class="btn-group-row-pills" id="rtos-pills" role="radiogroup" aria-label="RTO State Compliance">
            <button type="button" class="ctrl-btn pill-all active" onclick="clearMultiFilter('rtos')">
              All <span class="btn-count" id="count-rto-all">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="local" onclick="toggleMultiFilter('rtos', 'local')" title="Same-state KA/TS/TG registration — zero NOC or road tax headache">
              <span class="btn-icon-symbol">🏛️</span><span>Local RTO</span> <span class="btn-count" id="count-rto-local">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="out_of_state" onclick="toggleMultiFilter('rtos', 'out_of_state')" title="Other-state plate — requires Form 28 NOC & local road tax">
              <span class="btn-icon-symbol">⚠️</span><span>Out-of-State</span> <span class="btn-count" id="count-rto-oos">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="bh" onclick="toggleMultiFilter('rtos', 'bh')" title="All-India Bharat Series registration">
              <span class="btn-icon-symbol">🪪</span><span>BH</span> <span class="btn-count" id="count-rto-bh">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="unknown" onclick="toggleMultiFilter('rtos', 'unknown')" title="Plate state not listed by seller">
              <span class="btn-icon-symbol">🔎</span><span>Check RC</span> <span class="btn-count" id="count-rto-unknown">0</span>
            </button>
          </div>
        </div>

        <!-- Control 8: Discrete Source Multi-Select Buttons -->
        <div class="filter-panel panel-sources">
          <div class="panel-header">
            <div class="panel-title-wrap">
              <span class="panel-label">🏢 Where It's Listed</span>
              <span class="range-readout-badge" id="sources-readout">All Platforms</span>
            </div>
            <button type="button" class="btn-panel-action" onclick="clearMultiFilter('platforms')">All Sources</button>
          </div>
          <div class="btn-group-row" id="platforms-pills">
            <button type="button" class="ctrl-btn pill-all active" onclick="clearMultiFilter('platforms')">
              All <span class="btn-count" id="count-all">1,780</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="Spinny" onclick="toggleMultiFilter('platforms', 'Spinny')">
              <span class="source-dot spinny-dot"></span>Spinny <span class="btn-count" id="count-spinny">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="Cars24" onclick="toggleMultiFilter('platforms', 'Cars24')">
              <span class="source-dot cars24-dot"></span>Cars24 <span class="btn-count" id="count-cars24">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="Truwo" onclick="toggleMultiFilter('platforms', 'Truwo')">
              <span class="source-dot truwo-dot"></span>Truwo <span class="btn-count" id="count-truwo">0</span>
            </button>
            <button type="button" class="ctrl-btn pill-item" data-val="OLX" onclick="toggleMultiFilter('platforms', 'OLX')">
              <span class="source-dot olx-dot"></span>OLX <span class="btn-count" id="count-olx">0</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Automakers Brand Chips (Full Width) -->
      <div class="filter-panel panel-brands">
        <div class="panel-header">
          <div class="panel-title-wrap">
            <span class="panel-label">🚘 Brands</span>
            <span class="caption-5" style="color:var(--text-subtle);">Select one or more automakers</span>
          </div>
          <button type="button" class="btn-panel-action" onclick="clearMultiFilter('brands')" title="Reset brand selection">All Brands</button>
        </div>
        <div class="brand-chips-wrap" id="brands-pills">
          <button type="button" class="chip-pill pill-all active" onclick="clearMultiFilter('brands')">All Brands</button>
          <button type="button" class="chip-pill pill-item" data-val="maruti" onclick="toggleMultiFilter('brands', 'maruti')">Maruti (<span id="count-maruti">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="hyundai" onclick="toggleMultiFilter('brands', 'hyundai')">Hyundai (<span id="count-hyundai">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="tata" onclick="toggleMultiFilter('brands', 'tata')">Tata (<span id="count-tata">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="honda" onclick="toggleMultiFilter('brands', 'honda')">Honda (<span id="count-honda">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="volkswagen" onclick="toggleMultiFilter('brands', 'volkswagen')">Volkswagen (<span id="count-volkswagen">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="toyota" onclick="toggleMultiFilter('brands', 'toyota')">Toyota (<span id="count-toyota">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="skoda" onclick="toggleMultiFilter('brands', 'skoda')">Skoda (<span id="count-skoda">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="bmw" onclick="toggleMultiFilter('brands', 'bmw')">BMW (<span id="count-bmw">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="mahindra" onclick="toggleMultiFilter('brands', 'mahindra')">Mahindra (<span id="count-mahindra">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="renault" onclick="toggleMultiFilter('brands', 'renault')">Renault (<span id="count-renault">0</span>)</button>
          <button type="button" class="chip-pill pill-item" data-val="mg" onclick="toggleMultiFilter('brands', 'mg')">MG (<span id="count-mg">0</span>)</button>
        </div>
      </div>
      </div> <!-- end .drawer-scrollable-body -->
      </div> <!-- end .drawer-accordion-wrap -->

      <!-- Mobile Drawer Sticky Footer Action (Hidden on desktop) -->
      <div class="mobile-drawer-footer">
        <button type="button" id="btn-drawer-apply" class="btn-drawer-apply" onclick="closeMobileFilters()">
          <span>View</span>
          <span id="drawer-cars-count">0</span>
          <span>Verified Cars</span>
          <span>&rarr;</span>
        </button>
      </div>
    </section>

    <!-- Results Status Bar -->
    <div class="results-bar">
      <div class="results-meta">
        Showing <strong id="res-count">0</strong> verified <span id="res-city-label">Bangalore &amp; Hyderabad</span> cars
      </div>
      <div id="active-tags-container" class="active-tags-row"></div>
      <button class="btn-reset-all" id="btn-global-reset" onclick="resetAll()">Reset All ✕</button>
    </div>


    <main class="grid" id="cars-grid" aria-live="polite"></main>

    <!-- Market-Ready Comprehensive Footer -->
    <footer class="site-footer" role="contentinfo">
      <div class="footer-top-grid">
        <div class="footer-brand-wrap">
          <a href="#" class="footer-brand-title">
            <img src="favicon.svg" alt="BLR & HYD Car Radar" class="footer-brand-icon" />
            <span>BLR · HYD Car Radar</span>
          </a>
          <p class="footer-brand-desc">
            Independent Bangalore &amp; Hyderabad pre-owned car aggregator &amp; deal discovery engine. Track honest market values, verify local vs out-of-state RTO plates, compare across 4 top platforms, and avoid overpaying.
          </p>
          <div class="footer-live-stats">
            <span class="footer-stat-pill"><span class="pulse-dot"></span><span id="footer-count">""" + f"{len(cars):,}+" + """</span> Verified Cars</span>
            <span class="footer-stat-pill">⚡ Hourly Scan Sync</span>
          </div>
        </div>

        <div class="footer-col">
          <div class="footer-col-title">Platforms Scanned</div>
          <ul class="footer-links-list">
            <li><a href="https://www.spinny.com/used-cars-in-bangalore/s/" target="_blank" rel="noopener noreferrer" class="footer-link"><span class="source-dot spinny-dot"></span>Spinny Bangalore</a></li>
            <li><a href="https://www.cars24.com/buy-used-cars-bengaluru/" target="_blank" rel="noopener noreferrer" class="footer-link"><span class="source-dot cars24-dot"></span>Cars24 Bangalore</a></li>
            <li><a href="https://truwo.in/" target="_blank" rel="noopener noreferrer" class="footer-link"><span class="source-dot truwo-dot"></span>Truwo Hub</a></li>
            <li><a href="https://www.olx.in/bengaluru_g4058803/cars_c84" target="_blank" rel="noopener noreferrer" class="footer-link"><span class="source-dot olx-dot"></span>OLX Used Cars</a></li>
          </ul>
        </div>

        <div class="footer-col">
          <div class="footer-col-title">Govt Verification Tools</div>
          <ul class="footer-links-list">
            <li><a href="https://vahan.parivahan.gov.in/nrservices/faces/user/citizen/citizenlogin.xhtml" target="_blank" rel="noopener noreferrer" class="footer-link">Parivahan RC Portal <span class="footer-link-badge">Govt</span></a></li>
            <li><a href="https://btp.gov.in/" target="_blank" rel="noopener noreferrer" class="footer-link">Bangalore Traffic Police Challan <span class="footer-link-badge">BTP</span></a></li>
            <li><a href="https://iib.gov.in/" target="_blank" rel="noopener noreferrer" class="footer-link">IIB Vehicle Insurance History</a></li>
            <li><a href="https://www.npci.org.in/what-we-do/netc-fastag/check-your-netc-fastag-status" target="_blank" rel="noopener noreferrer" class="footer-link">FASTag Active &amp; Blacklist Check</a></li>
          </ul>
        </div>

        <div class="footer-col">
          <div class="footer-col-title">Navigation &amp; Utilities</div>
          <ul class="footer-links-list">
            <li><a href="documentation.html" class="footer-link">Buyer Guide &amp; Scoring Docs</a></li>
            <li><a href="javascript:void(0)" onclick="openCmdk()" class="footer-link">Quick Search <kbd style="font-size:10px; padding:1px 4px; background:var(--bg-card); border:1px solid var(--border-color); border-radius:3px;">⌘K</kbd></a></li>
            <li><a href="javascript:void(0)" onclick="toggleAlertsModal()" class="footer-link">Price Drop Alerts</a></li>
            <li><a href="javascript:void(0)" onclick="openPushModal()" class="footer-link">Push Notifications</a></li>
            <li><a href="https://github.com/kiranpuli/bangalore-car-radar" target="_blank" rel="noopener noreferrer" class="footer-link">GitHub Repository</a></li>
          </ul>
        </div>
      </div>

      <div class="footer-bottom">
        <div class="footer-disclaimer">
          © 2026 Bangalore Car Radar. Open source, independent consumer research utility. Not affiliated with, endorsed by, or sponsored by Spinny, Cars24, Truwo, OLX, or MoRTH Parivahan. All trademarks and vehicle badges are property of their respective owners.
        </div>
        <div class="footer-credits">
          <span>Bangalore, KA 🇮🇳</span>
          <a href="https://github.com/kiranpuli/bangalore-car-radar" target="_blank" rel="noopener noreferrer">v2.4.0 Production</a>
        </div>
      </div>
    </footer>
  </div>

  <!-- Deal Alerts Modal -->
  <div class="alerts-modal-backdrop" id="alerts-modal-backdrop" onclick="closeAlertsModalOnBackdrop(event)">
    <div class="alerts-modal" role="dialog" aria-modal="true" aria-labelledby="alerts-modal-title">
      <div class="alerts-modal-header">
        <h3 id="alerts-modal-title">🔔 Recent Top Deal Alerts (&lt; ₹4L)</h3>
        <button class="alerts-modal-close" onclick="toggleAlertsModal()" title="Close">✕</button>
      </div>
      <div style="padding:12px 16px; background:var(--bg-subsurface); border-bottom:1px solid var(--border-color); display:flex; justify-content:space-between; align-items:center;">
        <span class="caption-5" style="color:var(--text-muted);">Sends alerts instantly when good deals under ₹4 Lakh appear.</span>
        <button class="nav-btn" id="btn-req-notify" onclick="requestBrowserNotifications()">Enable Desktop Alerts</button>
      </div>
      <div class="alerts-modal-body" id="alerts-modal-body">
        <!-- Injected via JavaScript -->
      </div>
    </div>
  </div>

  <!-- Score Calculation Pop-up Modal -->
  <div class="score-modal-backdrop" id="score-modal-backdrop" onclick="closeScoreModalOnBackdrop(event)">
    <div class="score-modal" role="dialog" aria-modal="true" aria-labelledby="score-modal-title">
      <div class="score-modal-header">
        <div>
          <span class="modal-eyebrow">✨ Car &amp; Price Breakdown</span>
          <h3 id="score-modal-title" style="margin-top:2px;">Price &amp; Buyer Details</h3>
        </div>
        <button type="button" class="score-modal-close" id="score-modal-close-btn" onclick="closeScoreModal()" title="Close dialog">✕</button>
      </div>
      <div class="score-modal-body" id="score-modal-body">
        <!-- Injected dynamically on click -->
      </div>
      <div class="score-modal-footer">
        <button type="button" class="modal-hide-btn" id="modal-hide-btn" onclick="excludeModelFromModal()" title="Hide this car model from feed">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
            <line x1="1" y1="1" x2="23" y2="23"></line>
          </svg>
          <span>Hide Model</span>
        </button>
        <div class="score-modal-footer-actions">
          <button type="button" class="modal-dismiss-btn" id="btn-modal-done" onclick="closeScoreModal()">Done</button>
          <a href="#" target="_blank" rel="noopener noreferrer" class="cta-primary-btn modal-action-cta" id="modal-footer-cta">
            <span>Inspect Car</span>
            <span>&rarr;</span>
          </a>
        </div>
      </div>
    </div>
  </div>

  <!-- Mobile Push Notifications Setup Modal -->
  <div class="score-modal-backdrop" id="push-modal-backdrop" onclick="closePushModalOnBackdrop(event)">
    <div class="score-modal" role="dialog" aria-modal="true" aria-labelledby="push-modal-title">
      <div class="score-modal-header">
        <div>
          <span class="modal-eyebrow">📲 Instant Deal Alerts</span>
          <h3 id="push-modal-title" style="margin-top:2px;">Get Notified on New Deals</h3>
        </div>
        <button type="button" class="score-modal-close" onclick="closePushModal()" title="Close dialog">✕</button>
      </div>
      <div class="score-modal-body" style="gap:14px;">
        <div style="background:var(--bg-photo); border:1px solid var(--border-color); border-radius:var(--radius-lg); padding:16px; display:flex; flex-direction:column; gap:8px;">
          <div style="display:flex; align-items:center; gap:8px;">
            <span style="font-size:20px;">📲</span>
            <strong style="color:var(--text-primary); font-size:15px;">Get Deals Pushed Directly to Your Phone</strong>
          </div>
          <p class="caption-2" style="color:var(--text-muted); margin:0; line-height:1.5;">
            Top Bangalore deals get booked in under 3 hours. Connect your phone via <strong>ntfy.sh</strong> (free, open source, zero signups) to receive instant push alerts with direct listing links whenever a qualifying car drops.
          </p>
        </div>

        <div style="display:flex; flex-direction:column; align-items:center; gap:10px; background:var(--bg-subsurface); border:1px solid var(--border-color); border-radius:var(--radius-md); padding:16px; text-align:center;">
          <img src="https://api.qrserver.com/v1/create-qr-code/?size=140x140&amp;margin=6&amp;data=https://ntfy.sh/kiran-car-radar" alt="Scan with Phone Camera" style="border-radius:10px; border:1px solid var(--border-color); width:130px; height:130px; background:#fff; padding:4px;" />
          <div style="font-size:12.5px; color:var(--text-muted);">
            Point your phone camera at this QR code, or use the direct buttons below:
          </div>
        </div>

        <div style="display:flex; flex-direction:column; gap:10px;">
          <a href="https://ntfy.sh/kiran-car-radar" target="_blank" rel="noopener noreferrer" class="cta-primary-btn" style="text-decoration:none; display:flex; justify-content:center; align-items:center; gap:8px; padding:12px; font-size:13.5px; font-weight:700; height:44px;">
            <span>📱 1-Tap Browser Push (Open ntfy.sh/kiran-car-radar)</span>
            <span>&rarr;</span>
          </a>
          <a href="https://play.google.com/store/apps/details?id=io.heckel.ntfy" target="_blank" rel="noopener noreferrer" class="nav-btn" style="text-decoration:none; display:flex; justify-content:center; align-items:center; gap:8px; padding:12px; font-size:13px; font-weight:600; border-radius:var(--radius-md); background:var(--accent-blue-bg); border:1px solid var(--accent-blue-border); color:var(--accent-blue-text); height:44px;">
            <span>🤖 Google Play Store: Install Free ntfy App (Topic: kiran-car-radar)</span>
            <span>↗</span>
          </a>
        </div>

        <div style="background:var(--bg-subsurface); border:1px solid var(--border-color); border-radius:var(--radius-md); padding:14px 16px; display:flex; flex-direction:column; gap:6px;">
          <span class="modal-eyebrow">Quick Setup (Under 1 Minute)</span>
          <ol style="margin:0; padding-left:18px; font-size:12.5px; color:var(--text-body); line-height:1.6;">
            <li><strong>Browser push (Chrome / Samsung Internet):</strong> Tap the gold button above &rarr; Tap <strong>Subscribe</strong> &rarr; When phone asks, tap <strong>Allow</strong>.</li>
            <li><strong>Or Android App (Play Store):</strong> Install <strong>ntfy</strong> &rarr; Tap <code>+</code> &rarr; Type <code>kiran-car-radar</code> &rarr; Tap <strong>Subscribe</strong>.</li>
          </ol>
        </div>

        <button type="button" class="nav-btn" onclick="sendTestPushFromBrowser()" style="width:100%; justify-content:center; padding:12px; font-size:13px; font-weight:600; height:44px;">
          <span>⚡ Send Live Test Push Notification to Phone</span>
        </button>
        <div id="push-test-result" style="display:none; font-size:12px; font-family:var(--font-mono); text-align:center;"></div>
      </div>
      <div class="score-modal-footer">
        <span class="caption-5" style="color:var(--text-subtle);">Sends alerts instantly when matching cars drop.</span>
        <button type="button" class="modal-dismiss-btn" onclick="closePushModal()">Done</button>
      </div>
    </div>
  </div>

  <!-- Excluded Models Manager Modal -->
  <div class="score-modal-backdrop" id="excluded-modal-backdrop" onclick="closeExcludedModalOnBackdrop(event)">
    <div class="score-modal" role="dialog" aria-modal="true" aria-labelledby="excluded-modal-title">
      <div class="score-modal-header">
        <div>
          <span class="modal-eyebrow" style="color:#EF4444;">🛡️ Hidden Car Models</span>
          <h3 id="excluded-modal-title" style="margin-top:2px;">Hidden From Feed</h3>
        </div>
        <button type="button" class="score-modal-close" onclick="closeExcludedModal()" title="Close dialog">✕</button>
      </div>
      <div class="score-modal-body" style="gap:12px;">
        <p class="caption-2" style="color:var(--text-muted); margin:0; line-height:1.5;">
          Cars matching these models are hidden from your feed and scoring. Click the eye icon or Hide Model button on any car to hide models you dislike.
        </p>
        <div id="excluded-models-list" style="display:flex; flex-direction:column; gap:8px;">
          <!-- Injected dynamically -->
        </div>
      </div>
      <div class="score-modal-footer">
        <button type="button" class="modal-hide-btn" onclick="unhideAllModels()" style="color:#EF4444; border-color:rgba(239,68,68,0.3); height:44px; padding:0 16px;">Restore All Models</button>
        <button type="button" class="modal-dismiss-btn" onclick="closeExcludedModal()">Done</button>
      </div>
    </div>
  </div>

  <!-- cmdk Fast Command Menu / Search Palette -->
  <div class="cmdk-backdrop" id="cmdk-backdrop" onclick="closeCmdkOnBackdrop(event)">
    <div class="cmdk-palette" role="dialog" aria-modal="true" aria-label="Quick Search">
      <div class="cmdk-header">
        <svg class="cmdk-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
          <circle cx="11" cy="11" r="8"></circle>
          <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
        </svg>
        <input 
          type="text" 
          id="cmdk-input" 
          class="cmdk-input" 
          placeholder="Search car name, brand, budget (e.g. Swift, Automatic, 4 Lakh)..." 
          autocomplete="off"
          oninput="onCmdkInput(this.value)"
        />
        <kbd class="cmdk-kbd" onclick="closeCmdk()" style="cursor:pointer;">ESC</kbd>
      </div>
      <div class="cmdk-body" id="cmdk-results">
        <!-- Rendered dynamically -->
      </div>
      <div class="cmdk-footer">
        <div class="cmdk-shortcuts">
          <span>Navigate <kbd class="cmdk-kbd">↑</kbd> <kbd class="cmdk-kbd">↓</kbd></span>
          <span>Select <kbd class="cmdk-kbd">↵</kbd></span>
        </div>
        <span>Bangalore Car Radar</span>
      </div>
    </div>
  </div>

  <!-- Sonner-Inspired Stacked Micro-Toasts Container -->
  <div id="sonner-container" class="sonner-container" aria-live="polite"></div>

  <script>
    const CARS = """ + cars_json + """;
    const ALERTS = """ + alerts_json + """;
    const LOC_ZONES = """ + loc_zones_json + """;

    // Application state - Defaults strictly to Score 80+ cars under ₹4L and <= 80k km
    function loadExcludedModels() {
      try {
        const saved = localStorage.getItem('spinny_excluded_models');
        if (saved) {
          const arr = JSON.parse(saved);
          return new Set(arr.map(x => String(x).toLowerCase().trim()));
        }
      } catch (e) {}
      return new Set();
    }

    function saveExcludedModels() {
      try {
        localStorage.setItem('spinny_excluded_models', JSON.stringify(Array.from(state.excludedModels)));
      } catch (e) {}
    }

    // NumberFlow-Style Smooth Animated Counter
    function animateNumber(elementId, targetValue, duration = 280) {
      const el = document.getElementById(elementId);
      if (!el) return;
      const startVal = parseInt(el.textContent.replace(/,/g, ''), 10) || 0;
      if (startVal === targetValue) {
        el.textContent = targetValue.toLocaleString('en-IN');
        return;
      }
      const startTime = performance.now();
      function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const ease = 1 - Math.pow(1 - progress, 3);
        const current = Math.round(startVal + (targetValue - startVal) * ease);
        el.textContent = current.toLocaleString('en-IN');
        if (progress < 1) {
          requestAnimationFrame(update);
        } else {
          el.textContent = targetValue.toLocaleString('en-IN');
        }
      }
      requestAnimationFrame(update);
    }

    // Sonner-Style Stacked Toast System
    function showToast(msg, undoFn) {
      const container = document.getElementById('sonner-container');
      if (!container) return;
      const toast = document.createElement('div');
      toast.className = 'sonner-toast';
      
      const content = document.createElement('div');
      content.className = 'sonner-content';
      
      const icon = document.createElement('span');
      icon.className = 'sonner-icon';
      icon.textContent = undoFn ? '⊘' : '✓';
      content.appendChild(icon);
      
      const textWrap = document.createElement('div');
      textWrap.className = 'sonner-text-wrap';
      const title = document.createElement('span');
      title.className = 'sonner-title';
      title.textContent = msg;
      textWrap.appendChild(title);
      content.appendChild(textWrap);
      toast.appendChild(content);

      if (undoFn) {
        const undoBtn = document.createElement('button');
        undoBtn.type = 'button';
        undoBtn.className = 'sonner-undo-btn';
        undoBtn.textContent = 'Undo';
        undoBtn.onclick = () => {
          undoFn();
          toast.classList.add('sonner-exit');
          setTimeout(() => toast.remove(), 180);
        };
        toast.appendChild(undoBtn);
      }

      container.appendChild(toast);
      setTimeout(() => {
        toast.classList.add('sonner-exit');
        setTimeout(() => toast.remove(), 180);
      }, 3500);
    }

    // cmdk Instant Command Palette
    function openCmdk() {
      const backdrop = document.getElementById('cmdk-backdrop');
      if (backdrop) {
        backdrop.classList.add('open');
        document.body.style.overflow = 'hidden';
        const input = document.getElementById('cmdk-input');
        if (input) {
          input.value = '';
          input.focus();
          renderCmdkSuggestions('');
        }
      }
    }

    function closeCmdk() {
      const backdrop = document.getElementById('cmdk-backdrop');
      if (backdrop) {
        backdrop.classList.remove('open');
        document.body.style.overflow = '';
      }
    }

    function closeCmdkOnBackdrop(e) {
      if (e && e.target && e.target.id === 'cmdk-backdrop') {
        closeCmdk();
      }
    }

    function applySearchFromCmdk(val) {
      closeCmdk();
      onSearchInput(val);
      const grid = document.getElementById('cars-grid');
      if (grid) grid.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function onCmdkInput(val) {
      renderCmdkSuggestions(val.trim());
    }

    function renderCmdkSuggestions(query) {
      const container = document.getElementById('cmdk-results');
      if (!container) return;

      if (!query) {
        container.innerHTML = `
          <div class="cmdk-group-title">Quick Filters</div>
          <div class="cmdk-item" onclick="executeCmdkAction('city_bangalore')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🏙️</span>
              <span class="cmdk-item-label">Bangalore Cars Only</span>
              <span class="cmdk-item-sub">Whitefield, Electronic City, Yelahanka · KA RTO</span>
            </div>
            <span class="cmdk-item-badge">City</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('city_hyderabad')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🕌</span>
              <span class="cmdk-item-label">Hyderabad Cars Only</span>
              <span class="cmdk-item-sub">Madhapur, Kondapur, Uppal · TS / TG RTO</span>
            </div>
            <span class="cmdk-item-badge">City</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('loc_blr_whitefield')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">📍</span>
              <span class="cmdk-item-label">Whitefield / East Bengaluru</span>
              <span class="cmdk-item-sub">Whitefield, KR Puram, Marathahalli, Brookefield</span>
            </div>
            <span class="cmdk-item-badge">Area</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('loc_hyd_hitec')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">📍</span>
              <span class="cmdk-item-label">Madhapur / Gachibowli (HYD)</span>
              <span class="cmdk-item-sub">HITEC City, Kondapur, Jubilee Hills, Manikonda</span>
            </div>
            <span class="cmdk-item-badge">Area</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('filter_local_rto')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🏛️</span>
              <span class="cmdk-item-label">Local State RTO Only</span>
              <span class="cmdk-item-sub">Zero Form 28 NOC or inter-state road tax risk</span>
            </div>
            <span class="cmdk-item-badge">Safe RC</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('filter_top_deals')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🎯</span>
              <span class="cmdk-item-label">Score 80+ Cars</span>
              <span class="cmdk-item-sub">Deal score 80+ · verified value across all prices</span>
            </div>
            <span class="cmdk-item-badge">Score 80+</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('filter_under4l')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">💰</span>
              <span class="cmdk-item-label">Under ₹4 Lakh</span>
              <span class="cmdk-item-sub">Affordable starter cars</span>
            </div>
            <span class="cmdk-item-badge">Quick Filter</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('filter_auto')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🚦</span>
              <span class="cmdk-item-label">Automatic Cars</span>
              <span class="cmdk-item-sub">Easy to drive in city traffic</span>
            </div>
            <span class="cmdk-item-badge">Quick Filter</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('filter_lowkm')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">✨</span>
              <span class="cmdk-item-label">Low Mileage (&lt; 40,000 km)</span>
              <span class="cmdk-item-sub">Less mechanical wear</span>
            </div>
            <span class="cmdk-item-badge">Quick Filter</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('filter_1st_owner')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🥇</span>
              <span class="cmdk-item-label">1st Owner Only</span>
              <span class="cmdk-item-sub">Single hand, pristine provenance cars</span>
            </div>
            <span class="cmdk-item-badge">Quick Filter</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('filter_german')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🛡️</span>
              <span class="cmdk-item-label">German Cars Under ₹4 Lakh</span>
              <span class="cmdk-item-sub">Volkswagen Polo, Vento &amp; Skoda</span>
            </div>
            <span class="cmdk-item-badge">Quick Filter</span>
          </div>

          <div class="cmdk-group-title">Browse by Trusted Brands</div>
          <div class="cmdk-item" onclick="executeCmdkAction('brand_maruti')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🚗</span>
              <span class="cmdk-item-label">Maruti Suzuki</span>
              <span class="cmdk-item-sub">Lowest maintenance cost &amp; cheap spare parts</span>
            </div>
            <span class="cmdk-item-badge">Brand</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('brand_hyundai')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🚗</span>
              <span class="cmdk-item-label">Hyundai</span>
              <span class="cmdk-item-sub">Comfortable cabin, i10, i20, Venue</span>
            </div>
            <span class="cmdk-item-badge">Brand</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('brand_tata')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🛡️</span>
              <span class="cmdk-item-label">Tata Motors</span>
              <span class="cmdk-item-sub">Strong 5-star safety build (Tiago, Altroz, Nexon)</span>
            </div>
            <span class="cmdk-item-badge">Brand</span>
          </div>
          <div class="cmdk-item" onclick="executeCmdkAction('brand_honda')">
            <div class="cmdk-item-left">
              <span class="cmdk-item-icon">🚗</span>
              <span class="cmdk-item-label">Honda</span>
              <span class="cmdk-item-sub">Ultra-reliable i-VTEC engines (City, Amaze, Jazz)</span>
            </div>
            <span class="cmdk-item-badge">Brand</span>
          </div>
        `;
        return;
      }

      const q = query.trim().toLowerCase();
      const queryTokens = q.split(/\\s+/).filter(Boolean);

      const matches = CARS.filter(c => {
        const t = (c.transmission || '').toLowerCase();
        const isAuto = t.includes('auto') || t.includes('amt') || t.includes('at') || t.includes('cvt') || t.includes('dsg') || t.includes('dct');
        const transSynonyms = isAuto ? 'automatic auto amt at cvt dsg dct' : 'manual mt stick';
        const makeSynonyms = (c.make || '').toLowerCase().includes('maruti') ? 'maruti suzuki suzuki' : (c.make || '').toLowerCase();
        const dealGrade = (c.deal_grade || '').toLowerCase();
        const isTopDeal = (c.deal_score || 0) >= 80 || dealGrade.includes('top');
        const dealSynonyms = isTopDeal ? 'top deal top deals top-deal best value top pick' : '';
        const rtoSyns = c.rto_status === 'out_of_state' ? 'out of state other state non-local noc tax risk' : (c.rto_status === 'local' ? 'local rto same state home state' : '');
        const text = `${c.id} ${c.city || ''} ${c.city_slug || ''} ${c.rto_code || ''} ${c.rto_state || ''} ${c.rto_location || ''} ${rtoSyns} ${c.make_year} ${c.make} ${makeSynonyms} ${c.model} ${c.variant || ''} ${c.hub || ''} ${c.transmission || ''} ${transSynonyms} ${c.fuel_type || ''} ${c.platform || ''} ${dealGrade} ${dealSynonyms}`.toLowerCase();
        return queryTokens.every(tok => text.includes(tok));
      }).slice(0, 8);

      let html = `
        <div class="cmdk-item selected" onclick="applySearchFromCmdk('${q.replace(/'/g, "\\'")}')" id="cmdk-action-search">
          <div class="cmdk-item-left">
            <span class="cmdk-item-icon">🔍</span>
            <span class="cmdk-item-label">Search all cars for <strong>"${query}"</strong></span>
            <span class="cmdk-item-sub">Apply search to main inventory (${matches.length} matches found)</span>
          </div>
          <span class="cmdk-item-badge">Press ↵</span>
        </div>
      `;

      if (!matches.length) {
        html += `
          <div style="padding:28px 16px; text-align:center; color:var(--text-muted); font-size:13px; line-height:1.5;">
            No cars found matching "<strong>${query}</strong>".<br/>
            Try searching "Swift", "City", "Automatic", "Petrol", or "Creta".
          </div>
        `;
      } else {
        html += `<div class="cmdk-group-title">Matching Cars (${matches.length})</div>`;
        matches.forEach(c => {
          const title = `${c.make_year} ${c.make} ${c.model} ${c.variant || ''}`.trim();
          const price = '₹' + (c.price / 100000).toFixed(2) + 'L';
          const km = (c.mileage / 1000).toFixed(0) + 'k km';
          const trans = (c.transmission || 'MT').toUpperCase();
          const plat = c.platform || 'Spinny';
          html += `
            <div class="cmdk-item" onclick="selectCmdkCar('${c.id}')">
              <div class="cmdk-item-left">
                <span class="cmdk-item-icon">🚗</span>
                <span class="cmdk-item-label">${title}</span>
                <span class="cmdk-item-sub">${km} · ${trans} · ${plat} · ${c.hub || 'Bangalore'}</span>
              </div>
              <span class="cmdk-item-badge">${price}</span>
            </div>
          `;
        });
      }
      container.innerHTML = html;
    }

    function clearAllFilters() {
      state.search = '';
      state.viewMode = 'all';
      state.min_price = 0;
      state.max_price = 0;
      state.min_year = 0;
      state.max_km = 0;
      state.min_discount = 0;
      state.min_score = 0;
      state.sort = 'score';

      state.platforms.clear();
      state.brands.clear();
      state.transmissions.clear();
      state.fuels.clear();
      state.owners.clear();
      state.rtos.clear();
      state.locations.clear();
      state.locationQuery = '';

      syncAllFilterUIsFromState();
    }

    function executeCmdkAction(action) {
      closeCmdk();
      if (action === 'city_bangalore') {
        setCity('bangalore');
        showToast('Switched to Bangalore cars (KA RTO benchmark)');
      } else if (action === 'city_hyderabad') {
        setCity('hyderabad');
        showToast('Switched to Hyderabad cars (TS/TG RTO benchmark)');
      } else if (action === 'loc_blr_whitefield') {
        clearAllFilters();
        state.city = 'bangalore';
        state.locations.add('blr_whitefield');
        syncCityUI();
        refreshCityFacetCounts();
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Filtered to Whitefield / East Bengaluru');
      } else if (action === 'loc_hyd_hitec') {
        clearAllFilters();
        state.city = 'hyderabad';
        state.locations.add('hyd_hitec');
        syncCityUI();
        refreshCityFacetCounts();
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Filtered to Madhapur / Gachibowli (HYD)');
      } else if (action === 'filter_local_rto') {
        clearAllFilters();
        state.rtos.add('local');
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Filtered to Local State RTO cars (zero NOC / tax risk)');
      } else if (action === 'filter_top_deals') {
        clearAllFilters();
        state.min_score = 80;
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Filtered to Score 80+ cars');
      } else if (action === 'filter_under4l') {
        clearAllFilters();
        state.max_price = 400000;
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Filtered to cars under ₹4 Lakh');
      } else if (action === 'filter_auto') {
        clearAllFilters();
        state.transmissions.add('automatic');
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Filtered to Automatic gearbox cars');
      } else if (action === 'filter_lowkm') {
        clearAllFilters();
        state.max_km = 40000;
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Filtered to cars under 40,000 km');
      } else if (action === 'filter_1st_owner') {
        clearAllFilters();
        state.owners.add('1');
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Filtered to 1st Owner verified cars');
      } else if (action === 'filter_german') {
        filterGermanUnder4L();
        showToast('Filtered to German cars under ₹4 Lakh');
      } else if (action === 'brand_maruti') {
        clearAllFilters();
        state.brands.add('maruti');
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Showing Maruti Suzuki cars');
      } else if (action === 'brand_hyundai') {
        clearAllFilters();
        state.brands.add('hyundai');
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Showing Hyundai cars');
      } else if (action === 'brand_tata') {
        clearAllFilters();
        state.brands.add('tata');
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Showing Tata cars');
      } else if (action === 'brand_honda') {
        clearAllFilters();
        state.brands.add('honda');
        syncAllFilterUIsFromState();
        applyFilters();
        showToast('Showing Honda cars');
      }

      const grid = document.getElementById('cars-grid');
      if (grid) {
        grid.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }

    function selectCmdkCar(carId) {
      closeCmdk();
      openScoreModal(carId);
    }

    // Global keyboard listener for cmdk
    document.addEventListener('keydown', (e) => {
      const backdrop = document.getElementById('cmdk-backdrop');
      const isCmdkOpen = backdrop && backdrop.classList.contains('open');

      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (isCmdkOpen) {
          closeCmdk();
        } else {
          openCmdk();
        }
      } else if (e.key === 'Escape') {
        if (isCmdkOpen) closeCmdk();
      } else if (isCmdkOpen) {
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
          e.preventDefault();
          const items = Array.from(document.querySelectorAll('#cmdk-results .cmdk-item'));
          if (!items.length) return;
          let idx = items.findIndex(it => it.classList.contains('selected'));
          if (idx === -1) idx = 0;
          items[idx].classList.remove('selected');
          if (e.key === 'ArrowDown') {
            idx = (idx + 1) % items.length;
          } else {
            idx = (idx - 1 + items.length) % items.length;
          }
          items[idx].classList.add('selected');
          items[idx].scrollIntoView({ block: 'nearest' });
        } else if (e.key === 'Enter') {
          const selected = document.querySelector('#cmdk-results .cmdk-item.selected');
          if (selected) {
            e.preventDefault();
            selected.click();
          } else {
            const input = document.getElementById('cmdk-input');
            if (input && input.value.trim()) {
              e.preventDefault();
              applySearchFromCmdk(input.value.trim());
            }
          }
        }
      }
    });

    const state = {
      city: 'all',
      viewMode: 'curated',
      density: 'minimal',
      filterDrawerOpen: false,
      search: '',
      min_year: 0,
      min_price: 0,
      max_price: 400000,
      max_km: 80000,
      sort: 'score',
      platforms: new Set(),
      brands: new Set(),
      transmissions: new Set(),
      fuels: new Set(),
      owners: new Set(),
      rtos: new Set(),
      locations: new Set(),
      locationQuery: '',
      min_score: 80,
      min_discount: 0,
      renderLimit: 180,
      excludedModels: loadExcludedModels()
    };
    const expandedCards = new Set();
    const STORAGE_KEY = 'bangalore_car_radar_filters';

    let isInternalFilterSync = false;

    function saveFilterState() {
      if (isInternalFilterSync) return;
      try {
        const data = {
          city: state.city,
          viewMode: state.viewMode,
          search: state.search,
          min_price: state.min_price,
          max_price: state.max_price,
          min_year: state.min_year,
          max_km: state.max_km,
          min_discount: state.min_discount,
          sort: state.sort,
          platforms: Array.from(state.platforms),
          brands: Array.from(state.brands),
          transmissions: Array.from(state.transmissions),
          fuels: Array.from(state.fuels),
          owners: Array.from(state.owners),
          rtos: Array.from(state.rtos),
          locations: Array.from(state.locations || []),
          locationQuery: state.locationQuery || '',
          min_score: state.min_score || 0
        };
        localStorage.setItem(STORAGE_KEY, JSON.stringify(data));

        // Sync URL query parameters without reloading
        const params = new URLSearchParams();
        if (state.city && state.city !== 'all') params.set('city', state.city);
        if (state.search) params.set('q', state.search);
        if (state.viewMode && state.viewMode !== 'curated') params.set('view', state.viewMode);
        if (state.min_price > 0) params.set('min_p', state.min_price);
        if (state.max_price > 0 && state.max_price !== 400000) params.set('max_p', state.max_price);
        if (state.max_price === 0) params.set('max_p', '0');
        if (state.min_year > 0) params.set('year', state.min_year);
        if (state.max_km > 0 && state.max_km !== 80000) params.set('max_km', state.max_km);
        if (state.max_km === 0) params.set('max_km', '0');
        if (state.min_discount > 0) params.set('disc', state.min_discount);
        if (state.sort && state.sort !== 'score') params.set('sort', state.sort);
        if (state.platforms.size > 0) params.set('platforms', Array.from(state.platforms).join(','));
        if (state.brands.size > 0) params.set('brands', Array.from(state.brands).join(','));
        if (state.transmissions.size > 0) params.set('trans', Array.from(state.transmissions).join(','));
        if (state.fuels.size > 0) params.set('fuel', Array.from(state.fuels).join(','));
        if (state.owners.size > 0) params.set('owners', Array.from(state.owners).join(','));
        if (state.rtos.size > 0) params.set('rto', Array.from(state.rtos).join(','));
        if (state.locations && state.locations.size > 0) params.set('loc', Array.from(state.locations).join(','));
        if (state.locationQuery) params.set('area', state.locationQuery);
        if (state.min_score > 0 && state.viewMode !== 'curated') params.set('score', state.min_score);

        const qs = params.toString();
        const targetSearch = qs ? `?${qs}` : '';
        if (window.location.search !== targetSearch) {
          history.replaceState(null, '', window.location.pathname + targetSearch);
        }
      } catch (e) {}
    }

    function loadFilterState() {
      let loaded = null;

      // 1. URL search params take highest precedence (supports link sharing)
      try {
        const params = new URLSearchParams(window.location.search);
        if (Array.from(params.keys()).length > 0) {
          loaded = {
            city: (params.get('city') || 'all').toLowerCase(),
            search: params.get('q') || '',
            viewMode: params.get('view') || (params.has('q') ? 'custom' : 'curated'),
            min_price: params.has('min_p') ? Number(params.get('min_p')) || 0 : 0,
            max_price: params.has('max_p') ? Number(params.get('max_p')) || 0 : 400000,
            min_year: params.has('year') ? Number(params.get('year')) || 0 : 0,
            max_km: params.has('max_km') ? Number(params.get('max_km')) || 0 : 80000,
            min_discount: params.has('disc') ? Number(params.get('disc')) || 0 : 0,
            sort: params.get('sort') || 'score',
            platforms: params.has('platforms') ? params.get('platforms').split(',').map(x => x.trim()).filter(Boolean) : [],
            brands: params.has('brands') ? params.get('brands').split(',').map(x => x.trim().toLowerCase()).filter(Boolean) : [],
            transmissions: params.has('trans') ? params.get('trans').split(',').map(x => x.trim().toLowerCase()).filter(Boolean) : [],
            fuels: params.has('fuel') ? params.get('fuel').split(',').map(x => x.trim().toLowerCase()).filter(Boolean) : [],
            owners: params.has('owners') ? params.get('owners').split(',').map(x => x.trim()).filter(Boolean) : [],
            rtos: params.has('rto') ? params.get('rto').split(',').map(x => x.trim().toLowerCase()).filter(Boolean) : [],
            locations: params.has('loc') ? params.get('loc').split(',').map(x => x.trim()).filter(Boolean) : [],
            locationQuery: params.get('area') || '',
            min_score: params.has('score') ? (parseInt(params.get('score'), 10) || 0) : (params.get('view') === 'all' ? 0 : 80)
          };
        }
      } catch (e) {}

      // 2. If no URL params, load from localStorage
      if (!loaded) {
        try {
          const raw = localStorage.getItem(STORAGE_KEY);
          if (raw) {
            loaded = JSON.parse(raw);
          }
        } catch (e) {}
      }

      if (!loaded) return;

      if (typeof loaded.city === 'string' && ['all', 'bangalore', 'hyderabad'].includes(loaded.city)) state.city = loaded.city;
      if (typeof loaded.search === 'string') state.search = loaded.search;
      if (typeof loaded.viewMode === 'string') state.viewMode = loaded.viewMode;
      if (typeof loaded.min_price === 'number') state.min_price = loaded.min_price;
      if (typeof loaded.max_price === 'number') state.max_price = loaded.max_price;
      if (typeof loaded.min_year === 'number') state.min_year = loaded.min_year;
      if (typeof loaded.max_km === 'number') state.max_km = loaded.max_km;
      if (typeof loaded.min_discount === 'number') state.min_discount = loaded.min_discount;
      if (typeof loaded.sort === 'string') state.sort = loaded.sort;

      if (Array.isArray(loaded.platforms)) state.platforms = new Set(loaded.platforms);
      if (Array.isArray(loaded.brands)) state.brands = new Set(loaded.brands);
      if (Array.isArray(loaded.transmissions)) state.transmissions = new Set(loaded.transmissions);
      if (Array.isArray(loaded.fuels)) state.fuels = new Set(loaded.fuels);
      if (Array.isArray(loaded.owners)) state.owners = new Set(loaded.owners);
      if (Array.isArray(loaded.rtos)) state.rtos = new Set(loaded.rtos);
      if (Array.isArray(loaded.locations)) state.locations = new Set(loaded.locations);
      if (typeof loaded.locationQuery === 'string') state.locationQuery = loaded.locationQuery;
      if (typeof loaded.min_score === 'number') state.min_score = loaded.min_score;
    }

    function syncAllFilterUIsFromState() {
      isInternalFilterSync = true;
      try {
        // Search inputs
        const sInp = document.getElementById('ctrl-search');
        if (sInp) sInp.value = state.search || '';
        const mInp = document.getElementById('ctrl-mobile-search');
        if (mInp) mInp.value = state.search || '';
        const clearBtn = document.getElementById('btn-clear-search');
        if (clearBtn) clearBtn.style.display = state.search ? 'block' : 'none';
        const mClearBtn = document.getElementById('btn-clear-mobile-search');
        if (mClearBtn) mClearBtn.style.display = state.search ? 'block' : 'none';

        // Sort selects
        const sSort = document.getElementById('ctrl-sort');
        if (sSort) sSort.value = state.sort || 'score';
        const mSort = document.getElementById('ctrl-mobile-sort');
        if (mSort) mSort.value = state.sort || 'score';

        // Price inputs and slider
        const minInp = document.getElementById('ctrl-min-price');
        if (minInp) minInp.value = state.min_price > 0 ? (state.min_price / 100000).toFixed(1) : '';
        const maxInp = document.getElementById('ctrl-max-price');
        if (maxInp) maxInp.value = state.max_price > 0 ? (state.max_price / 100000).toFixed(1) : '';
        const slider = document.getElementById('ctrl-price-range');
        if (slider) slider.value = state.max_price > 0 ? (state.max_price / 100000) : 15.0;

        // Year, KM, Discount, Readout, Multi-filter Pills & Chips
        syncYearUI(state.min_year);
        syncKmUI(state.max_km);
        syncDiscountUI(state.min_discount);
        updatePriceReadout();
        updateAllMultiFilterUIs();

        // View mode buttons
        const btnCurated = document.getElementById('btn-mode-curated');
        const btnAll = document.getElementById('btn-mode-all');
        const btnGerman = document.getElementById('btn-german-4l');
        const btnBmw = document.getElementById('btn-mode-bmw');
        if (btnCurated) btnCurated.classList.toggle('active', state.viewMode === 'curated');
        if (btnCurated) btnCurated.classList.toggle('curated', state.viewMode === 'curated');
        if (btnAll) btnAll.classList.toggle('active', state.viewMode === 'all');
        if (btnGerman) btnGerman.classList.toggle('active', state.viewMode === 'german');
        if (btnBmw) btnBmw.classList.toggle('active', state.viewMode === 'bmw');

        updateQuickChips();
      } finally {
        isInternalFilterSync = false;
      }
    }

    function refreshCityFacetCounts() {
      const cityCars = state.city === 'all' ? CARS : CARS.filter(c => (c.city_slug || 'bangalore') === state.city);
      const curatedSubset = cityCars.filter(c => (c.price || 0) <= 400000 && (c.deal_score || 0) >= 80 && (c.mileage || 0) <= 80000);

      const spinnyCount = cityCars.filter(c => (c.platform || '').toLowerCase() === 'spinny').length;
      const cars24Count = cityCars.filter(c => (c.platform || '').toLowerCase() === 'cars24').length;
      const truwoCount = cityCars.filter(c => (c.platform || '').toLowerCase() === 'truwo').length;
      const olxCount = cityCars.filter(c => (c.platform || '').toLowerCase() === 'olx').length;

      const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
      setTxt('tele-total', cityCars.length.toLocaleString('en-IN'));
      setTxt('tele-curated', curatedSubset.length.toLocaleString('en-IN'));
      setTxt('badge-curated-count', curatedSubset.length.toLocaleString('en-IN'));
      setTxt('badge-all-count', cityCars.length.toLocaleString('en-IN'));
      setTxt('qcount-curated', curatedSubset.length.toLocaleString('en-IN'));
      setTxt('qcount-all', cityCars.length.toLocaleString('en-IN'));
      setTxt('count-all', cityCars.length.toLocaleString('en-IN'));
      setTxt('count-spinny', spinnyCount.toLocaleString('en-IN'));
      setTxt('count-cars24', cars24Count.toLocaleString('en-IN'));
      setTxt('count-truwo', truwoCount.toLocaleString('en-IN'));
      setTxt('count-olx', olxCount.toLocaleString('en-IN'));
      setTxt('hero-live-count', cityCars.length.toLocaleString('en-IN'));
      setTxt('hero-count-spinny', spinnyCount.toLocaleString('en-IN'));
      setTxt('hero-count-cars24', cars24Count.toLocaleString('en-IN'));
      setTxt('hero-count-truwo', truwoCount.toLocaleString('en-IN'));
      setTxt('hero-count-olx', olxCount.toLocaleString('en-IN'));
      setTxt('res-city-label', state.city === 'bangalore' ? 'Bangalore' : (state.city === 'hyderabad' ? 'Hyderabad' : 'Bangalore & Hyderabad'));

      ['maruti', 'hyundai', 'tata', 'renault', 'honda', 'volkswagen', 'toyota', 'mahindra', 'ford', 'kia', 'skoda', 'bmw', 'mg', 'jeep'].forEach(b => {
        setTxt(`count-${b}`, cityCars.filter(c => (c.make || '').toLowerCase().includes(b)).length.toLocaleString('en-IN'));
      });

      const autoCount = cityCars.filter(c => {
        const t = (c.transmission || '').toLowerCase();
        return t.includes('auto') || t.includes('amt') || t.includes('at') || t.includes('cvt') || t.includes('dsg') || t.includes('dct');
      }).length;
      setTxt('count-trans-auto', autoCount.toLocaleString('en-IN'));
      setTxt('count-trans-manual', (cityCars.length - autoCount).toLocaleString('en-IN'));
      setTxt('count-trans-all', cityCars.length.toLocaleString('en-IN'));

      const petrolCount = cityCars.filter(c => (c.fuel_type || '').toLowerCase().includes('petrol')).length;
      const dieselCount = cityCars.filter(c => (c.fuel_type || '').toLowerCase().includes('diesel')).length;
      setTxt('count-petrol', petrolCount.toLocaleString('en-IN'));
      setTxt('count-diesel', dieselCount.toLocaleString('en-IN'));
      setTxt('count-cng', (cityCars.length - petrolCount - dieselCount).toLocaleString('en-IN'));
      setTxt('count-fuel-all', cityCars.length.toLocaleString('en-IN'));

      setTxt('count-owners-1', cityCars.filter(c => (c.owners || 1) === 1).length.toLocaleString('en-IN'));
      setTxt('count-owners-2', cityCars.filter(c => (c.owners || 1) === 2).length.toLocaleString('en-IN'));
      setTxt('count-owners-3plus', cityCars.filter(c => (c.owners || 1) >= 3).length.toLocaleString('en-IN'));
      setTxt('count-owners-all', cityCars.length.toLocaleString('en-IN'));

      setTxt('count-rto-all', cityCars.length.toLocaleString('en-IN'));
      setTxt('count-rto-local', cityCars.filter(c => c.rto_status === 'local').length.toLocaleString('en-IN'));
      setTxt('count-rto-oos', cityCars.filter(c => c.rto_status === 'out_of_state').length.toLocaleString('en-IN'));
      setTxt('count-rto-bh', cityCars.filter(c => c.rto_status === 'bh').length.toLocaleString('en-IN'));
      setTxt('count-rto-unknown', cityCars.filter(c => !c.rto_status || c.rto_status === 'unknown').length.toLocaleString('en-IN'));

      renderLocationZonePills(cityCars);
    }

    function updateSegmentedSlider(containerId) {
      const bar = document.getElementById(containerId);
      if (!bar) return;
      const slider = bar.querySelector('.seg-slider-bg');
      if (!slider) return;
      const activeBtn = bar.querySelector('.active');
      if (!activeBtn || activeBtn.offsetWidth === 0) {
        slider.style.opacity = '0';
        return;
      }
      slider.style.opacity = '1';
      slider.style.width = `${activeBtn.offsetWidth}px`;
      slider.style.transform = `translate3d(${activeBtn.offsetLeft}px, 0, 0)`;
    }

    function getLocationZoneLabel(zoneId) {
      for (const list of Object.values(LOC_ZONES || {})) {
        const hit = list.find(z => z.id === zoneId);
        if (hit) return hit.label;
      }
      return zoneId;
    }

    function renderLocationZonePills(cityCars) {
      const container = document.getElementById('locations-pills');
      if (!container) return;
      const scopedCars = cityCars || (!state.city || state.city === 'all' ? CARS : CARS.filter(c => (c.city_slug || 'bangalore') === state.city));
      let zones = [];
      if (state.city === 'bangalore') {
        zones = (LOC_ZONES.bangalore || []).map(z => ({ ...z, prefix: '' }));
      } else if (state.city === 'hyderabad') {
        zones = (LOC_ZONES.hyderabad || []).map(z => ({ ...z, prefix: '' }));
      } else {
        const blr = (LOC_ZONES.bangalore || []).filter(z => z.id !== 'blr_other').map(z => ({ ...z, prefix: 'BLR · ' }));
        const hyd = (LOC_ZONES.hyderabad || []).filter(z => z.id !== 'hyd_other').map(z => ({ ...z, prefix: 'HYD · ' }));
        zones = blr.concat(hyd);
      }

      const zoneCounts = {};
      scopedCars.forEach(c => {
        const z = c.location_zone || '';
        if (z) zoneCounts[z] = (zoneCounts[z] || 0) + 1;
      });

      const allActive = (!state.locations || state.locations.size === 0) ? ' active' : '';
      let html = `<button type="button" class="ctrl-btn pill-all${allActive}" onclick="clearMultiFilter('locations')">All Areas <span class="btn-count">${scopedCars.length.toLocaleString('en-IN')}</span></button>`;
      zones.forEach(z => {
        const cnt = zoneCounts[z.id] || 0;
        if (cnt === 0 && (!state.locations || !state.locations.has(z.id))) return;
        const activeCls = (state.locations && state.locations.has(z.id)) ? ' active' : '';
        html += `<button type="button" class="ctrl-btn pill-item${activeCls}" data-val="${z.id}" onclick="toggleMultiFilter('locations', '${z.id}')">${z.prefix}${z.label} <span class="btn-count">${cnt.toLocaleString('en-IN')}</span></button>`;
      });
      container.innerHTML = html;
      updateLocationsReadout();
    }

    function updateLocationsReadout() {
      const inp = document.getElementById('ctrl-location-search');
      if (inp && inp.value !== (state.locationQuery || '')) {
        inp.value = state.locationQuery || '';
      }
      const clr = document.getElementById('btn-clear-location');
      if (clr) clr.style.display = state.locationQuery ? 'flex' : 'none';
      const readout = document.getElementById('locations-readout');
      if (!readout) return;
      const parts = [];
      if (state.locations && state.locations.size > 0) {
        parts.push(Array.from(state.locations).map(getLocationZoneLabel).join(', '));
      }
      if (state.locationQuery) {
        parts.push(`"${state.locationQuery}"`);
      }
      readout.textContent = parts.length > 0 ? parts.join(' + ') : 'All Areas';
    }

    function onLocationSearchInput(val) {
      state.locationQuery = (val || '').trim();
      const btn = document.getElementById('btn-clear-location');
      if (btn) btn.style.display = state.locationQuery ? 'flex' : 'none';
      updateLocationsReadout();
      applyFilters();
    }

    function clearLocationSearch() {
      state.locationQuery = '';
      const inp = document.getElementById('ctrl-location-search');
      if (inp) inp.value = '';
      const btn = document.getElementById('btn-clear-location');
      if (btn) btn.style.display = 'none';
      updateLocationsReadout();
      applyFilters();
    }

    function clearLocationFilter() {
      if (state.locations) state.locations.clear();
      state.locationQuery = '';
      const inp = document.getElementById('ctrl-location-search');
      if (inp) inp.value = '';
      const btn = document.getElementById('btn-clear-location');
      if (btn) btn.style.display = 'none';
      updateMultiFilterUI('locations');
      applyFilters();
    }

    function syncCityUI() {
      ['all', 'bangalore', 'hyderabad'].forEach(c => {
        const btn = document.getElementById(`btn-city-${c}`);
        if (btn) btn.classList.toggle('active', state.city === c);
      });
      const qBlr = document.getElementById('qchip-city-blr');
      const qHyd = document.getElementById('qchip-city-hyd');
      if (qBlr) qBlr.classList.toggle('active', state.city === 'bangalore');
      if (qHyd) qHyd.classList.toggle('active', state.city === 'hyderabad');
      requestAnimationFrame(() => updateSegmentedSlider('city-switcher-bar'));
    }

    function setCity(citySlug) {
      const nextCity = (citySlug && state.city === citySlug && citySlug !== 'all') ? 'all' : (citySlug || 'all');
      state.city = nextCity;
      if (nextCity !== 'all' && state.locations && state.locations.size > 0) {
        const validIds = new Set((LOC_ZONES[nextCity] || []).map(z => z.id));
        Array.from(state.locations).forEach(z => {
          if (!validIds.has(z)) state.locations.delete(z);
        });
      }
      syncCityUI();
      refreshCityFacetCounts();
      applyFilters();
    }

    // Initialize counts once
    const badgeAlerts = document.getElementById('badge-alerts-count');
    if (badgeAlerts) badgeAlerts.textContent = ALERTS.length.toLocaleString('en-IN');
    const footerCount = document.getElementById('footer-count');
    if (footerCount) footerCount.textContent = `${CARS.length.toLocaleString('en-IN')}+`;
    refreshCityFacetCounts();

    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && document.body.classList.contains('mobile-drawer-open')) {
        closeMobileFilters();
      }
    });

    loadFilterState();
    syncAllFilterUIsFromState();

    // Word-by-word reveal for B11 tagline
    const taglineContent = "Honest prices and simple condition checks. Every car in Bangalore rated for fair value so you buy with confidence.";
    const taglineEl = document.getElementById('tagline-words');
    if (taglineEl) {
      taglineEl.innerHTML = taglineContent.split(' ').map((word, i) => `<span class="tagline-word" data-w="${i}">${word}</span>`).join(' ');
      
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        document.querySelectorAll('.tagline-word').forEach(w => w.classList.add('revealed'));
      } else {
        const observer = new IntersectionObserver((entries) => {
          entries.forEach(entry => {
            if (entry.isIntersecting) {
              const words = entry.target.querySelectorAll('.tagline-word');
              words.forEach((w, idx) => {
                setTimeout(() => {
                  w.classList.add('revealed');
                }, idx * 60);
              });
              observer.unobserve(entry.target);
            }
          });
        }, { threshold: 0.15 });
        observer.observe(document.getElementById('tagline-reveal'));
      }
    }

    function toggleFilterDrawer() {
      const drawer = document.getElementById('filter-categories-drawer');
      const btn = document.getElementById('btn-toggle-filters');
      if (!drawer) return;
      const isClosed = drawer.style.display === 'none';
      if (isClosed) {
        drawer.style.display = 'flex';
        if (btn) btn.classList.add('open');
        state.filterDrawerOpen = true;
      } else {
        drawer.style.display = 'none';
        if (btn) btn.classList.remove('open');
        state.filterDrawerOpen = false;
      }
    }

    function toggleDesktopFilters() {
      const deck = document.getElementById('filter-workbench');
      const btn = document.getElementById('btn-toggle-desktop-filters');
      if (!deck) return;
      const isExpanded = deck.classList.toggle('expanded');
      if (btn) {
        btn.setAttribute('aria-expanded', isExpanded ? 'true' : 'false');
      }
    }

    function scrollToFilters() {
      if (window.innerWidth <= 768) {
        openMobileFilters();
      } else {
        const el = document.getElementById('filter-workbench');
        if (el) el.scrollIntoView({ behavior: 'smooth' });
      }
    }

    function openMobileFilters() {
      document.body.classList.add('mobile-drawer-open');
      document.body.style.overflow = 'hidden';
      const drawerCount = document.getElementById('drawer-cars-count');
      if (drawerCount) {
        const resEl = document.getElementById('res-count');
        drawerCount.textContent = resEl ? resEl.textContent : '0';
      }
    }

    function closeMobileFilters() {
      document.body.classList.remove('mobile-drawer-open');
      document.body.style.overflow = '';
    }

    function toggleQuickFilter(type, val) {
      if (type === 'curated') {
        if (state.viewMode === 'curated') {
          setViewMode('all');
        } else {
          setViewMode('curated');
        }
      } else if (type === 'transmission') {
        toggleMultiFilter('transmissions', val);
      } else if (type === 'fuel') {
        toggleMultiFilter('fuels', val);
      } else if (type === 'rto') {
        toggleMultiFilter('rtos', val);
      } else if (type === 'budget4l') {
        if (state.max_price === 400000) {
          state.max_price = 0;
          syncPriceUI(state.min_price, 0);
          if (state.viewMode === 'curated') {
            state.viewMode = 'custom';
            const btnCurated = document.getElementById('btn-mode-curated');
            if (btnCurated) btnCurated.classList.remove('active', 'curated');
          }
        } else {
          state.max_price = 400000;
          syncPriceUI(state.min_price, 400000);
        }
        applyFilters();
      } else if (type === 'lowkm') {
        if (state.max_km === 40000) {
          state.max_km = 0;
          syncKmUI(0);
        } else {
          state.max_km = 40000;
          syncKmUI(40000);
        }
        applyFilters();
      }
      updateQuickChips();
    }

    function syncPriceUI(minPrice, maxPrice) {
      const minInp = document.getElementById('ctrl-min-price');
      if (minInp) minInp.value = minPrice > 0 ? (minPrice / 100000).toFixed(1) : '';
      const maxInp = document.getElementById('ctrl-max-price');
      if (maxInp) maxInp.value = maxPrice > 0 ? (maxPrice / 100000).toFixed(1) : '';
      const slider = document.getElementById('ctrl-price-range');
      if (slider) slider.value = maxPrice > 0 ? (maxPrice / 100000) : 15.0;
      updatePriceReadout();
    }

    function updateQuickChips() {
      const isCuratedActive = state.viewMode === 'curated' && state.max_price === 400000 && state.max_km === 80000 && state.min_score >= 80;

      // Mobile Quick Chips (Simplified)
      const qCurated = document.getElementById('qchip-curated');
      const qAuto = document.getElementById('qchip-auto');
      const qUnder4L = document.getElementById('qchip-under4l');
      const qAll = document.getElementById('qchip-all');

      if (qCurated) qCurated.classList.toggle('active', isCuratedActive);
      if (qAuto) qAuto.classList.toggle('active', state.transmissions.has('automatic'));
      if (qUnder4L) qUnder4L.classList.toggle('active', state.max_price === 400000 && !isCuratedActive);
      const qLocalRto = document.getElementById('qchip-local-rto');
      if (qLocalRto) qLocalRto.classList.toggle('active', state.rtos.has('local'));
      const isCleanAll = state.viewMode === 'all' && state.transmissions.size === 0 && state.fuels.size === 0 && state.brands.size === 0 && state.rtos.size === 0 && state.locations.size === 0 && !state.locationQuery && state.max_price === 0 && state.max_km === 0 && state.min_score === 0;
      if (qAll) qAll.classList.toggle('active', isCleanAll);

      // Desktop Scope & Quick Buttons (Simplified)
      const btnCurated = document.getElementById('btn-mode-curated');
      const btnAuto = document.getElementById('btn-quick-auto');
      const btn4L = document.getElementById('btn-quick-4l');
      const btnAll = document.getElementById('btn-mode-all');

      if (btnCurated) btnCurated.classList.toggle('active', isCuratedActive);
      if (btnAuto) btnAuto.classList.toggle('active', state.transmissions.has('automatic'));
      if (btn4L) btn4L.classList.toggle('active', state.max_price === 400000 && !isCuratedActive);
      if (btnAll) btnAll.classList.toggle('active', isCleanAll || (!isCuratedActive && state.viewMode === 'all'));
      syncCityUI();
      requestAnimationFrame(() => updateSegmentedSlider('deck-scope-bar'));
    }

    /* Light / Dark Dual Theme Engine */
    function initTheme() {
      const saved = localStorage.getItem('app_theme');
      const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
      const theme = saved || (prefersDark ? 'dark' : 'light');
      applyTheme(theme, false);
    }

    function applyTheme(theme, notify = true) {
      document.documentElement.setAttribute('data-theme', theme);
      localStorage.setItem('app_theme', theme);
      const isDark = theme === 'dark';
      
      const icon = document.getElementById('theme-icon');
      const lbl = document.getElementById('theme-label');
      const mobIcon = document.getElementById('mobile-theme-icon');
      
      if (icon) icon.textContent = isDark ? '☀️' : '🌙';
      if (lbl) lbl.textContent = isDark ? 'Light' : 'Dark';
      if (mobIcon) mobIcon.textContent = isDark ? '☀️' : '🌙';
      
      const metaTheme = document.querySelector('meta[name="theme-color"]');
      if (metaTheme) metaTheme.setAttribute('content', isDark ? '#121214' : '#F8FAFC');

      if (notify && typeof showToast === 'function') {
        showToast(isDark ? 'Switched to Dark Mode 🌙' : 'Switched to Light Mode ☀️');
      }
    }

    function toggleTheme() {
      const current = document.documentElement.getAttribute('data-theme') || 'light';
      const next = current === 'dark' ? 'light' : 'dark';
      applyTheme(next, true);
    }

    function updateFilterBadge() {
      let count = 0;
      if (state.city && state.city !== 'all') count += 1;
      if (state.locations && state.locations.size > 0) count += state.locations.size;
      if (state.locationQuery) count += 1;
      if (state.platforms.size > 0) count += state.platforms.size;
      if (state.brands.size > 0) count += state.brands.size;
      if (state.transmissions.size > 0) count += state.transmissions.size;
      if (state.fuels.size > 0) count += state.fuels.size;
      if (state.owners.size > 0) count += state.owners.size;
      if (state.rtos.size > 0) count += state.rtos.size;
      if (state.min_year > 0) count += 1;
      if (state.max_km > 0 && !(state.viewMode === 'curated' && state.max_km === 80000)) count += 1;
      if (state.min_price > 0 || (state.max_price > 0 && !(state.viewMode === 'curated' && state.max_price === 400000))) count += 1;
      if (state.min_discount > 0) count += 1;
      if (state.min_score > 0 && state.viewMode !== 'curated') count += 1;

      const badge = document.getElementById('filter-active-count');
      if (badge) badge.textContent = count;
      const mBadge = document.getElementById('mobile-filter-badge');
      if (mBadge) {
        mBadge.textContent = count;
        mBadge.style.display = count > 0 ? 'inline-flex' : 'none';
      }
      const dBadge = document.getElementById('drawer-active-count');
      if (dBadge) dBadge.textContent = count;
      const dtBadge = document.getElementById('desktop-filter-badge');
      if (dtBadge) {
        dtBadge.textContent = count;
        dtBadge.style.display = count > 0 ? 'inline-flex' : 'none';
      }
    }


    function setDensityMode(mode) {
      state.density = mode;
      const btnMin = document.getElementById('btn-density-min');
      const btnExp = document.getElementById('btn-density-exp');
      if (mode === 'detailed') {
        if (btnExp) btnExp.classList.add('active');
        if (btnMin) btnMin.classList.remove('active');
      } else {
        if (btnMin) btnMin.classList.add('active');
        if (btnExp) btnExp.classList.remove('active');
      }
      applyFilters();
    }

    function toggleCardIntel(carId, event) {
      if (event) {
        event.stopPropagation();
        event.preventDefault();
      }
      const drawer = document.getElementById(`intel-drawer-${carId}`);
      const btn = document.getElementById(`intel-btn-${carId}`);
      const strId = String(carId);

      if (expandedCards.has(strId)) {
        expandedCards.delete(strId);
        if (drawer) drawer.classList.remove('open');
        if (btn) btn.classList.remove('active');
      } else {
        expandedCards.add(strId);
        if (drawer) drawer.classList.add('open');
        if (btn) btn.classList.add('active');
      }
    }

    // View Mode Switcher (Curated Top Deals vs All Market vs German vs BMW)
    function setViewMode(mode) {
      if (mode === 'curated' && state.viewMode === 'curated') {
        setViewMode('all');
        return;
      }
      state.viewMode = mode;
      const btnCurated = document.getElementById('btn-mode-curated');
      const btnAll = document.getElementById('btn-mode-all');
      const btnGerman = document.getElementById('btn-german-4l');
      const btnBmw = document.getElementById('btn-mode-bmw');

      if (btnCurated) btnCurated.classList.remove('active', 'curated');
      if (btnAll) btnAll.classList.remove('active');
      if (btnGerman) btnGerman.classList.remove('active');
      if (btnBmw) btnBmw.classList.remove('active');

      if (mode === 'curated') {
        if (btnCurated) btnCurated.classList.add('active', 'curated');

        state.min_price = 0;
        state.max_price = 400000;
        state.max_km = 80000;
        state.min_year = 0;
        state.min_discount = 0;
        state.min_score = 80;
        state.brands.clear();

        const minInput = document.getElementById('ctrl-min-price');
        if (minInput) minInput.value = '';
        const maxInput = document.getElementById('ctrl-max-price');
        if (maxInput) maxInput.value = '4.0';
        const slider = document.getElementById('ctrl-price-range');
        if (slider) slider.value = 4.0;

        syncYearUI(0);
        syncKmUI(80000);
        syncDiscountUI(0);
      } else {
        if (btnAll) btnAll.classList.add('active');

        state.min_price = 0;
        state.max_price = 0;
        state.max_km = 0;
        state.min_year = 0;
        state.min_discount = 0;
        state.min_score = 0;
        state.brands.clear();

        const minInput = document.getElementById('ctrl-min-price');
        if (minInput) minInput.value = '';
        const maxInput = document.getElementById('ctrl-max-price');
        if (maxInput) maxInput.value = '';
        const slider = document.getElementById('ctrl-price-range');
        if (slider) slider.value = 15.0;

        syncYearUI(0);
        syncKmUI(0);
        syncDiscountUI(0);
      }
      updatePriceReadout();
      updateAllMultiFilterUIs();
      requestAnimationFrame(() => updateSegmentedSlider('deck-scope-bar'));
      applyFilters();
    }

    // Deal Alerts Drawer / Modal
    function closeAlertsModal() {
      const modal = document.getElementById('alerts-modal-backdrop');
      if (modal) modal.classList.remove('open');
      document.body.style.overflow = '';
    }

    function toggleAlertsModal() {
      const modal = document.getElementById('alerts-modal-backdrop');
      if (!modal) return;
      if (modal.classList.contains('open')) {
        closeAlertsModal();
      } else {
        modal.classList.add('open');
        document.body.style.overflow = 'hidden';
      }
    }

    function closeAlertsModalOnBackdrop(e) {
      if (e.target.id === 'alerts-modal-backdrop') {
        closeAlertsModal();
      }
    }

    function renderAlertsList() {
      const body = document.getElementById('alerts-modal-body');
      if (!body) return;
      if (!ALERTS.length) {
        body.innerHTML = '<p style="color:var(--text-muted); padding:20px; text-align:center;">No recent alerts recorded yet. Hourly monitor refreshes active inventory continuously.</p>';
        return;
      }
      body.innerHTML = ALERTS.map(a => {
        const title = `${a.make_year} ${a.make} ${a.model} ${a.variant || ''}`.trim();
        const price = '₹' + (a.price / 100000).toFixed(2) + 'L';
        const disc = a.retail_discount_pct ? `${a.retail_discount_pct}% off` : '';
        const km = (a.mileage / 1000).toFixed(0) + 'k km';
        const plat = (a.platform || '').toLowerCase();
        const platBadge = plat === 'truwo' ? 'badge-platform truwo' : (plat === 'olx' ? 'badge-platform olx' : (plat === 'cars24' ? 'badge-platform cars24' : 'badge-platform spinny'));

        return `
          <a href="${a.url || '#'}" target="_blank" rel="noopener noreferrer" class="alert-card">
            ${a.img ? `<img src="${a.img}" class="alert-card-thumb" alt="${title}" />` : '<div class="alert-card-thumb"></div>'}
            <div class="alert-card-info">
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <span class="alert-card-title">${title}</span>
                <span class="${platBadge}" style="position:static; padding:1px 6px; font-size:10px;">${a.platform}</span>
              </div>
              <div class="alert-card-meta">
                <span class="alert-card-price">${price}</span>
                ${disc ? `<span style="color:var(--accent-emerald); font-weight:600;">(${disc} top price)</span>` : ''}
                <span>·</span>
                <span>${km}</span>
                <span>·</span>
                <span style="color:var(--accent-amber); font-weight:600;">Score ${a.deal_score}</span>
              </div>
              <div class="caption-5" style="color:var(--text-subtle); margin-top:2px;">Discovered: ${a.timestamp} · ${a.hub || 'Bangalore'}</div>
            </div>
            <span style="font-size:14px; color:var(--accent-blue); padding-right:4px;">&rarr;</span>
          </a>
        `;
      }).join('');
    }

    function requestBrowserNotifications() {
      if (!('Notification' in window)) {
        alert('Desktop notifications are not supported by this browser.');
        return;
      }
      Notification.requestPermission().then(permission => {
        const btn = document.getElementById('btn-req-notify');
        if (permission === 'granted') {
          if (btn) btn.textContent = '✓ Desktop Alerts Active';
          new Notification('🔥 Bangalore Deal Alerts Active', {
            body: 'You will receive desktop alerts when high-conviction car deals (< ₹4L) are found!',
            icon: 'https://www.spinny.com/favicon.ico'
          });
        } else {
          if (btn) btn.textContent = 'Permission Denied';
        }
      });
    }

    // Search input handler
    function onSearchInput(val) {
      const prevSearch = state.search;
      state.search = (val || '').toLowerCase().trim();
      const dInput = document.getElementById('ctrl-search');
      const mInput = document.getElementById('ctrl-mobile-search');
      if (dInput && dInput.value !== (val || '')) dInput.value = val || '';
      if (mInput && mInput.value !== (val || '')) mInput.value = val || '';

      const dClear = document.getElementById('btn-clear-search');
      const mClear = document.getElementById('btn-clear-mobile-search');
      if (dClear) dClear.style.display = state.search ? 'inline-flex' : 'none';
      if (mClear) mClear.style.display = state.search ? 'inline-flex' : 'none';

      // Auto-scope logic: when searching, lift default 4L cap & curated constraint so all matching models appear
      if (state.search && !prevSearch) {
        if (state.viewMode === 'curated') {
          state._previousViewMode = 'curated';
          state.viewMode = 'all';
          state.max_price = 0;
          state.min_score = 0;
          state.max_km = 0;
          const maxInput = document.getElementById('ctrl-max-price');
          if (maxInput) maxInput.value = '';
          const slider = document.getElementById('ctrl-price-range');
          if (slider) slider.value = 15.0;
          updatePriceReadout();
          syncKmUI(0);
          updateAllMultiFilterUIs();
          showToast(`Searching all Bangalore cars for "${val.trim()}"`);
        }
      } else if (!state.search && prevSearch) {
        if (state._previousViewMode === 'curated') {
          state._previousViewMode = null;
          setViewMode('curated');
          return;
        }
      }

      applyFilters();
    }

    function clearSearch() {
      onSearchInput('');
      const dInput = document.getElementById('ctrl-search');
      const mInput = document.getElementById('ctrl-mobile-search');
      if (dInput && window.innerWidth > 768) dInput.focus();
      else if (mInput && window.innerWidth <= 768) mInput.focus();
    }

    // Sort handler
    function onSortChange(val) {
      state.sort = val;
      const dSort = document.getElementById('ctrl-sort');
      const mSort = document.getElementById('ctrl-mobile-sort');
      if (dSort && dSort.value !== val) dSort.value = val;
      if (mSort && mSort.value !== val) mSort.value = val;
      applyFilters();
    }

    // Unified Multi-Filter Handlers
    function toggleMultiFilter(groupKey, val) {
      if (!state[groupKey]) return;
      if (state[groupKey].has(val)) {
        state[groupKey].delete(val);
      } else {
        state[groupKey].add(val);
        // If selecting BMW as brand while constrained by default sub-4L ceiling, uncap budget to show all BMWs
        if (groupKey === 'brands' && val === 'bmw' && state.max_price > 0 && state.max_price <= 400000 && state.brands.size === 1) {
          state.max_price = 0;
          const maxInput = document.getElementById('ctrl-max-price');
          if (maxInput) maxInput.value = '';
          updatePriceReadout();
          showToast('Budget ceiling lifted to display all live Bangalore BMW listings');
        }
      }
      updateMultiFilterUI(groupKey);
      applyFilters();
    }

    function clearMultiFilter(groupKey) {
      if (!state[groupKey]) return;
      state[groupKey].clear();
      updateMultiFilterUI(groupKey);
      applyFilters();
    }

    function updateMultiFilterUI(groupKey) {
      const container = document.getElementById(`${groupKey}-pills`);
      if (!container) return;
      const set = state[groupKey];
      const allBtn = container.querySelector('.pill-all');
      const items = container.querySelectorAll('.pill-item');

      if (set.size === 0) {
        if (allBtn) allBtn.classList.add('active');
        items.forEach(btn => btn.classList.remove('active'));
      } else {
        if (allBtn) allBtn.classList.remove('active');
        items.forEach(btn => {
          const val = btn.getAttribute('data-val');
          if (set.has(val)) {
            btn.classList.add('active');
          } else {
            btn.classList.remove('active');
          }
        });
      }

      if (groupKey === 'transmissions') {
        const readout = document.getElementById('trans-readout');
        if (readout) {
          if (set.size === 0 || (set.has('automatic') && set.has('manual'))) readout.textContent = 'Any Gearbox';
          else if (set.has('automatic')) readout.textContent = '⚡ Automatic';
          else if (set.has('manual')) readout.textContent = '🕹️ Manual';
        }
      } else if (groupKey === 'fuels') {
        const readout = document.getElementById('fuel-readout');
        if (readout) {
          readout.textContent = set.size === 0 ? 'Any Fuel' : Array.from(set).map(f => f.charAt(0).toUpperCase() + f.slice(1)).join(', ');
        }
      } else if (groupKey === 'platforms') {
        const readout = document.getElementById('sources-readout');
        if (readout) {
          readout.textContent = set.size === 0 ? 'All Platforms' : Array.from(set).join(', ');
        }
      } else if (groupKey === 'owners') {
        const readout = document.getElementById('owners-readout');
        if (readout) {
          if (set.size === 0) readout.textContent = 'Any Owners';
          else readout.textContent = Array.from(set).map(o => o === '1' ? '1st Owner' : (o === '2' ? '2nd Owner' : '3+ Owners')).join(', ');
        }
      } else if (groupKey === 'rtos') {
        const readout = document.getElementById('rtos-readout');
        if (readout) {
          if (set.size === 0) readout.textContent = 'Any RTO';
          else readout.textContent = Array.from(set).map(r => r === 'local' ? 'Local RTO' : (r === 'out_of_state' ? 'Out-of-State' : (r === 'bh' ? 'BH Series' : 'Check RC'))).join(', ');
        }
      } else if (groupKey === 'locations') {
        updateLocationsReadout();
      }
    }

    function updateAllMultiFilterUIs() {
      ['platforms', 'brands', 'transmissions', 'fuels', 'locations', 'owners', 'rtos'].forEach(updateMultiFilterUI);
    }

    // Slider Track Progress Indicator
    function updateSliderProgress(sliderId) {
      const s = document.getElementById(sliderId);
      if (!s) return;
      const min = parseFloat(s.min) || 0;
      const max = parseFloat(s.max) || 100;
      const val = parseFloat(s.value) || min;
      const pct = Math.max(0, Math.min(100, ((val - min) / (max - min)) * 100));
      s.style.background = `linear-gradient(to right, var(--accent-amber) 0%, var(--accent-amber) ${pct}%, var(--border-color) ${pct}%, var(--border-color) 100%)`;
    }

    // Year handlers
    function syncYearUI(yr) {
      const readout = document.getElementById('year-readout');
      if (readout) readout.textContent = yr > 0 ? `${yr}+` : 'Any Year';
      const slider = document.getElementById('ctrl-year-range');
      if (slider) {
        slider.value = yr || 2012;
        updateSliderProgress('ctrl-year-range');
      }
      document.querySelectorAll('#year-pills .ctrl-btn').forEach(b => {
        const val = Number(b.getAttribute('data-val') || 0);
        if (yr === val) b.classList.add('active');
        else b.classList.remove('active');
      });
    }

    function setYear(year, btn) {
      const yr = Number(year) || 0;
      state.min_year = yr;
      syncYearUI(yr);
      applyFilters();
    }

    function onYearSlider(val) {
      const yr = Number(val);
      state.min_year = yr <= 2012 ? 0 : yr;
      updateSliderProgress('ctrl-year-range');
      syncYearUI(state.min_year);
      applyFilters();
    }

    function clearYear() {
      setYear(0, null);
    }

    // Mileage handlers
    function syncKmUI(km) {
      const readout = document.getElementById('km-readout');
      if (readout) readout.textContent = km > 0 ? `≤ ${Math.round(km / 1000)}k km` : 'Any KM';
      const slider = document.getElementById('ctrl-km-range');
      if (slider) {
        slider.value = km ? Math.round(km / 1000) : 120;
        updateSliderProgress('ctrl-km-range');
      }
      document.querySelectorAll('#km-pills .ctrl-btn').forEach(b => {
        const val = Number(b.getAttribute('data-val') || 0);
        if (km === val) b.classList.add('active');
        else b.classList.remove('active');
      });
    }

    function setMaxKm(km, btn) {
      const k = Number(km) || 0;
      state.max_km = k;
      syncKmUI(k);
      applyFilters();
    }

    function onKmSlider(val) {
      const k = Number(val);
      state.max_km = k >= 120 ? 0 : k * 1000;
      updateSliderProgress('ctrl-km-range');
      syncKmUI(state.max_km);
      applyFilters();
    }

    function clearKm() {
      setMaxKm(0, null);
    }

    function updatePriceReadout() {
      const readout = document.getElementById('price-readout');
      if (!readout) return;
      const minL = state.min_price ? (state.min_price / 100000).toFixed(2).replace(/\\.00$/, '').replace(/(\\.[1-9])0$/, '$1') : '';
      const maxL = state.max_price ? (state.max_price / 100000).toFixed(2).replace(/\\.00$/, '').replace(/(\\.[1-9])0$/, '$1') : '';

      if (!minL && !maxL) {
        readout.textContent = 'Any Price';
      } else if (!minL && maxL) {
        readout.textContent = `Up to ₹${maxL}L`;
      } else if (minL && maxL) {
        readout.textContent = `₹${minL}L – ₹${maxL}L`;
      } else if (minL && !maxL) {
        readout.textContent = `Above ₹${minL}L`;
      }
      updateSliderProgress('ctrl-price-range');
    }

    function onMinPriceInput(val) {
      const num = parseFloat(val);
      state.min_price = (!isNaN(num) && num > 0) ? Math.round(num * 100000) : 0;
      updatePriceReadout();
      applyFilters();
    }

    function onMaxPriceInput(val) {
      const num = parseFloat(val);
      if (!isNaN(num) && num > 0) {
        state.max_price = Math.round(num * 100000);
        const slider = document.getElementById('ctrl-price-range');
        if (slider) {
          slider.value = Math.min(15.0, Math.max(1.0, num));
          updateSliderProgress('ctrl-price-range');
        }
      } else {
        state.max_price = 0;
      }
      updatePriceReadout();
      applyFilters();
    }

    function onPriceSlider(val) {
      const num = parseFloat(val);
      const maxInput = document.getElementById('ctrl-max-price');
      if (num >= 15.0) {
        state.max_price = 1500000;
        if (maxInput) maxInput.value = '15.0';
      } else {
        state.max_price = Math.round(num * 100000);
        if (maxInput) maxInput.value = num.toFixed(2).replace(/\\.00$/, '').replace(/(\\.[1-9])0$/, '$1');
      }
      updateSliderProgress('ctrl-price-range');
      updatePriceReadout();
      applyFilters();
    }

    function clearPrice() {
      const minInput = document.getElementById('ctrl-min-price');
      if (minInput) minInput.value = '';
      const maxInput = document.getElementById('ctrl-max-price');
      if (maxInput) maxInput.value = '';
      const slider = document.getElementById('ctrl-price-range');
      if (slider) {
        slider.value = 15.0;
        updateSliderProgress('ctrl-price-range');
      }
      state.min_price = 0;
      state.max_price = 0;
      updatePriceReadout();
      applyFilters();
    }

    // Discount handlers
    function syncDiscountUI(disc) {
      const num = parseInt(disc, 10) || 0;
      const readout = document.getElementById('discount-readout');
      if (readout) readout.textContent = num > 0 ? `≥ ${num}% Off` : 'Any';
      const slider = document.getElementById('ctrl-discount-range');
      if (slider) {
        slider.value = num;
        updateSliderProgress('ctrl-discount-range');
      }
      document.querySelectorAll('#discount-pills .ctrl-btn').forEach(b => {
        const val = Number(b.getAttribute('data-val') || 0);
        if (num === val) b.classList.add('active');
        else b.classList.remove('active');
      });
    }

    function onDiscountSlider(val) {
      const num = parseInt(val, 10);
      state.min_discount = (!isNaN(num) && num > 0) ? num : 0;
      updateSliderProgress('ctrl-discount-range');
      syncDiscountUI(state.min_discount);
      applyFilters();
    }

    function setDiscount(val, btn) {
      state.min_discount = val;
      syncDiscountUI(val);
      applyFilters();
    }

    function clearDiscount() {
      state.min_discount = 0;
      syncDiscountUI(0);
      applyFilters();
    }

    function syncQuickBudgetButtons() {}
    function syncDiscountButtons() {}

    function resetAll() {
      state.city = 'all';
      state.viewMode = 'curated';
      state.search = '';
      state.min_year = 0;
      state.min_price = 0;
      state.max_price = 400000;
      state.max_km = 80000;
      state.min_discount = 0;
      state.min_score = 80;
      state.sort = 'score';

      state.platforms.clear();
      state.brands.clear();
      state.transmissions.clear();
      state.fuels.clear();
      state.owners.clear();
      state.rtos.clear();
      state.locations.clear();
      state.locationQuery = '';
      const locInput = document.getElementById('ctrl-location-search');
      if (locInput) locInput.value = '';
      const locClr = document.getElementById('btn-clear-location');
      if (locClr) locClr.style.display = 'none';

      try {
        localStorage.removeItem(STORAGE_KEY);
        if (window.location.search) {
          history.replaceState(null, '', window.location.pathname);
        }
      } catch (e) {}

      syncCityUI();
      refreshCityFacetCounts();
      syncAllFilterUIsFromState();
      applyFilters();
    }

    function renderActiveTags() {
      const container = document.getElementById('active-tags-container');
      if (!container) return;
      const tags = [];

      if (state.city && state.city !== 'all') {
        tags.push({ label: state.city === 'hyderabad' ? '🕌 Hyderabad' : '🏙️ Bangalore', clear: () => setCity('all') });
      }

      if (state.viewMode === 'curated' && state.max_price === 400000 && state.max_km === 80000 && state.min_score >= 80) {
        tags.push({ label: '🎯 ≤₹4L · Score 80+', clear: () => setViewMode('all') });
      }

      if (state.excludedModels && state.excludedModels.size > 0) {
        tags.push({ label: `⊘ Hidden (${state.excludedModels.size} models)`, clear: () => openExcludedModal() });
      }

      if (state.search) {
        tags.push({ label: `🔍 "${state.search}"`, clear: () => clearSearch() });
      }

      if (state.platforms.size > 0) {
        state.platforms.forEach(plat => {
          tags.push({ label: `Platform: ${plat}`, clear: () => toggleMultiFilter('platforms', plat) });
        });
      }

      if (state.min_price > 0 || (state.max_price > 0 && state.viewMode !== 'curated')) {
        const minL = state.min_price ? (state.min_price / 100000).toFixed(1) : '0';
        const maxL = state.max_price ? (state.max_price / 100000).toFixed(1) : 'Any';
        tags.push({ label: `Budget: ₹${minL}L – ₹${maxL}L`, clear: () => clearPrice() });
      }

      if (state.min_discount > 0) {
        tags.push({ label: `Discount: ≥ ${state.min_discount}% Off Top Price`, clear: () => clearDiscount() });
      }

      if (state.brands.size > 0) {
        state.brands.forEach(b => {
          tags.push({ label: `Brand: ${b.toUpperCase()}`, clear: () => toggleMultiFilter('brands', b) });
        });
      }

      if (state.transmissions.size > 0) {
        state.transmissions.forEach(t => {
          const icon = t === 'automatic' ? '⚡' : '🕹️';
          const name = t === 'automatic' ? 'Automatic' : 'Manual';
          tags.push({ label: `Transmission: ${icon} ${name}`, clear: () => toggleMultiFilter('transmissions', t) });
        });
      }

      if (state.fuels.size > 0) {
        state.fuels.forEach(f => {
          tags.push({ label: `Fuel: ${f.toUpperCase()}`, clear: () => toggleMultiFilter('fuels', f) });
        });
      }

      if (state.owners && state.owners.size > 0) {
        state.owners.forEach(o => {
          const lbl = o === '1' ? '1st Owner' : (o === '2' ? '2nd Owner' : '3+ Owners');
          tags.push({ label: `Owners: ${lbl}`, clear: () => toggleMultiFilter('owners', o) });
        });
      }

      if (state.rtos && state.rtos.size > 0) {
        const rtoLabels = { local: '🏛️ Local RTO', out_of_state: '⚠️ Out-of-State', bh: '🪪 BH Series', unknown: '🔎 Check RC' };
        state.rtos.forEach(r => {
          tags.push({ label: `RTO: ${rtoLabels[r] || r}`, clear: () => toggleMultiFilter('rtos', r) });
        });
      }

      if (state.locations && state.locations.size > 0) {
        state.locations.forEach(loc => {
          tags.push({ label: `📍 ${getLocationZoneLabel(loc)}`, clear: () => toggleMultiFilter('locations', loc) });
        });
      }

      if (state.locationQuery) {
        tags.push({ label: `📍 Area: "${state.locationQuery}"`, clear: clearLocationSearch });
      }

      if (state.min_score > 0 && state.viewMode !== 'curated') {
        tags.push({ label: `🎯 Score ${state.min_score}+`, clear: () => { state.min_score = 0; applyFilters(); } });
      }

      if (state.min_year > 0) {
        tags.push({ label: `Year: ${state.min_year}+`, clear: () => setYear(0, null) });
      }

      if (state.max_km > 0 && !(state.viewMode === 'curated' && state.max_km === 80000)) {
        tags.push({ label: `Mileage: ≤ ${Math.round(state.max_km / 1000)}k km`, clear: () => setMaxKm(0, null) });
      }

      window._activeTags = tags;

      if (!tags.length) {
        container.innerHTML = '<span class="caption-5" style="color:var(--text-subtle);">None (Showing all verified inventory)</span>';
      } else {
        container.innerHTML = tags.map((t, idx) => `
          <span class="active-tag">
            <span>${t.label}</span>
            <button type="button" class="active-tag-remove" onclick="window._activeTags[${idx}].clear()" title="Remove filter">✕</button>
          </span>
        `).join('');
      }
    }

    function applyFilters(preserveRenderLimit = false) {
      if (!preserveRenderLimit) state.renderLimit = 180;
      let filtered = CARS.filter(c => {
        // City filter
        if (state.city && state.city !== 'all') {
          if ((c.city_slug || 'bangalore') !== state.city) return false;
        }

        // Excluded models check
        if (state.excludedModels && state.excludedModels.size > 0) {
          const fullCarName = `${c.make || ''} ${c.model || ''}`.toLowerCase();
          for (const ex of state.excludedModels) {
            if (fullCarName.includes(ex)) return false;
          }
        }

        // Search (Multi-token keyword matching across all fields + city & RTO synonyms)
        if (state.search) {
          const queryTokens = state.search.toLowerCase().split(/\\s+/).filter(Boolean);
          const t = (c.transmission || '').toLowerCase();
          const isAuto = t.includes('auto') || t.includes('amt') || t.includes('at') || t.includes('cvt') || t.includes('dsg') || t.includes('dct');
          const transSynonyms = isAuto ? 'automatic auto amt at cvt dsg dct' : 'manual mt stick';
          const makeSynonyms = (c.make || '').toLowerCase().includes('maruti') ? 'maruti suzuki suzuki' : (c.make || '').toLowerCase();
          const own = c.owners || 1;
          const ownerSynonyms = own === 1 ? '1st owner first owner single hand' : (own === 2 ? '2nd owner second owner' : `${own} owner ${own}rd ${own}th`);
          const dealGrade = (c.deal_grade || '').toLowerCase();
          const isTopDeal = (c.deal_score || 0) >= 80 || dealGrade.includes('top');
          const dealSynonyms = isTopDeal ? 'top deal top deals top-deal best value top pick highest score 80+' : ((c.deal_score || 0) >= 68 ? 'value pick good deal' : '');
          const rtoSyns = c.rto_status === 'out_of_state' ? 'out of state other state non-local noc road tax' : (c.rto_status === 'local' ? 'local rto same state home state' : (c.rto_status === 'bh' ? 'bh bharat series' : ''));
          const citySyns = (c.city_slug || 'bangalore') === 'hyderabad' ? 'hyderabad hyd secunderabad telangana' : 'bangalore blr bengaluru karnataka';
          const searchTarget = `${c.id} ${c.city || ''} ${citySyns} ${c.rto_code || ''} ${c.rto_state || ''} ${c.rto_location || ''} ${rtoSyns} ${c.make_year} ${c.make} ${makeSynonyms} ${c.model} ${c.variant || ''} ${c.hub || ''} ${c.transmission || ''} ${transSynonyms} ${c.fuel_type || ''} ${c.platform || ''} ${c.category || ''} ${ownerSynonyms} ${dealGrade} ${dealSynonyms} ${c.verdict || ''}`.toLowerCase();
          const matchesAllTokens = queryTokens.every(tok => searchTarget.includes(tok));
          if (!matchesAllTokens) return false;
        }

        // Platform (Multi-Select)
        if (state.platforms.size > 0) {
          const p = (c.platform || '').toLowerCase();
          const match = [...state.platforms].some(plat => plat.toLowerCase() === p);
          if (!match) return false;
        }

        // Brand (Multi-Select, matching includes for Maruti / Maruti Suzuki)
        if (state.brands.size > 0) {
          const make = (c.make || '').toLowerCase();
          const match = [...state.brands].some(b => make.includes(b.toLowerCase()));
          if (!match) return false;
        }

        // Transmission (Multi-Select)
        if (state.transmissions.size > 0) {
          const t = (c.transmission || '').toLowerCase();
          const isAuto = t.includes('auto') || t.includes('amt') || t.includes('at') || t.includes('cvt') || t.includes('dsg') || t.includes('dct');
          const wantAuto = state.transmissions.has('automatic');
          const wantManual = state.transmissions.has('manual');
          if (wantAuto && wantManual) {
            // Both selected -> pass
          } else if (wantAuto && !isAuto) {
            return false;
          } else if (wantManual && isAuto) {
            return false;
          }
        }

        // Fuel (Multi-Select)
        if (state.fuels.size > 0) {
          const f = (c.fuel_type || '').toLowerCase();
          const match = [...state.fuels].some(fuel => f.includes(fuel.toLowerCase()));
          if (!match) return false;
        }

        // Ownership (Multi-Select: '1', '2', '3+')
        if (state.owners && state.owners.size > 0) {
          const own = c.owners || 1;
          const match = [...state.owners].some(o => {
            if (o === '1') return own === 1;
            if (o === '2') return own === 2;
            if (o === '3+') return own >= 3;
            return false;
          });
          if (!match) return false;
        }

        // RTO Registration Compliance (Multi-Select: 'local', 'out_of_state', 'bh', 'unknown')
        if (state.rtos && state.rtos.size > 0) {
          const rStat = c.rto_status || 'unknown';
          if (!state.rtos.has(rStat)) return false;
        }

        // Minimum Score Threshold (default curated = 80+)
        if (state.min_score > 0 && (c.deal_score || 0) < state.min_score) return false;

        // Location Zone Filter (Multi-Select)
        if (state.locations && state.locations.size > 0) {
          if (!state.locations.has(c.location_zone)) return false;
        }

        // Locality / Hub Area Search
        if (state.locationQuery) {
          const lq = state.locationQuery.toLowerCase();
          const hubStr = `${c.hub || ''} ${c.location_zone_label || ''} ${c.rto_location || ''} ${c.city || ''}`.toLowerCase();
          if (!hubStr.includes(lq)) return false;
        }

        // Discount on Top Price
        if (state.min_discount > 0) {
          const disc = c.retail_discount_pct || (c.orig_retail_price ? Math.round(((c.orig_retail_price - c.price) / c.orig_retail_price) * 100) : 0);
          if (disc < state.min_discount) return false;
        }

        // Budget range
        if (state.min_price > 0 && (c.price || 0) < state.min_price) return false;
        if (state.max_price > 0 && (c.price || 0) > state.max_price) return false;

        // Year & Mileage ceilings
        if (state.min_year > 0 && (c.make_year || 0) < state.min_year) return false;
        if (state.max_km > 0 && (c.mileage || 0) > state.max_km) return false;

        return true;
      });

      // Sorting
      if (state.sort === 'discount_desc') {
        filtered.sort((a, b) => (b.retail_discount_pct || 0) - (a.retail_discount_pct || 0));
      } else if (state.sort === 'price_asc') {
        filtered.sort((a, b) => (a.price || 0) - (b.price || 0));
      } else if (state.sort === 'price_desc') {
        filtered.sort((a, b) => (b.price || 0) - (a.price || 0));
      } else if (state.sort === 'year_desc') {
        filtered.sort((a, b) => (b.make_year || 0) - (a.make_year || 0));
      } else if (state.sort === 'km_asc') {
        filtered.sort((a, b) => (a.mileage || 0) - (b.mileage || 0));
      } else {
        filtered.sort((a, b) => (b.deal_score || 0) - (a.deal_score || 0));
      }

      const resCount = document.getElementById('res-count');
      if (resCount) animateNumber('res-count', filtered.length);
      const drawerCount = document.getElementById('drawer-cars-count');
      if (drawerCount) animateNumber('drawer-cars-count', filtered.length);
      updateFilterBadge();
      updateQuickChips();
      renderActiveTags();
      renderCards(filtered);
      saveFilterState();
    }

    function openScoreModal(carId, event) {
      if (event) {
        event.stopPropagation();
        event.preventDefault();
      }
      const car = CARS.find(x => String(x.id) === String(carId));
      if (!car) return;

      const plat = (car.platform || '').toLowerCase();
      const isTruwo = plat === 'truwo';
      const isCars24 = plat === 'cars24';
      const isOlx = plat === 'olx';
      const platformClass = isOlx ? 'olx' : (isTruwo ? 'truwo' : (isCars24 ? 'cars24' : 'spinny'));
      const platformName = car.platform || (isOlx ? 'OLX' : (isTruwo ? 'Truwo' : (isCars24 ? 'Cars24' : 'Spinny')));
      const title = `${car.make_year} ${car.make} ${car.model} ${car.variant || ''}`.trim();
      const price = '₹' + (car.price / 100000).toFixed(2) + 'L';
      const topPrice = car.orig_retail_price ? ('₹' + (car.orig_retail_price / 100000).toFixed(2) + 'L') : '';
      const discPct = car.retail_discount_pct || (car.orig_retail_price ? Math.round(((car.orig_retail_price - car.price) / car.orig_retail_price) * 100) : 0);
      const km = (car.mileage / 1000).toFixed(0) + 'k km';

      const ownerNum = car.owners || 1;
      const ownerLabel = ownerNum === 1 ? '1st Owner' : (ownerNum === 2 ? '2nd Owner' : (ownerNum === 3 ? '3rd Owner' : `${ownerNum}+ Owners`));
      const ownerClass = ownerNum === 1 ? 'owner-first' : 'owner-multi';

      const an = car.analysis || {};
      const buyback = an.est_buyback_2yr ? ('₹' + (an.est_buyback_2yr / 100000).toFixed(2) + 'L') : ('₹' + ((car.price * 0.65) / 100000).toFixed(2) + 'L');
      const maint = an.maintenance_yr || '₹6,000 - ₹8,000/yr';
      const retention = an.retention_pct ? `${Math.round(an.retention_pct * 100)}%` : '65%';
      const monthly = an.monthly_loss ? ('₹' + Math.round(an.monthly_loss).toLocaleString('en-IN') + '/mo') : ('₹' + Math.round((car.price * 0.35) / 24).toLocaleString('en-IN') + '/mo');

      let gradeClass = 'fair';
      let gradeLabel = 'Fair Price';
      let gradeColor = 'var(--text-body)';
      if (car.deal_score >= 80) {
        gradeClass = 'top';
        gradeLabel = 'Top Deal';
        gradeColor = 'var(--accent-amber)';
      } else if (car.deal_score >= 68) {
        gradeClass = 'value';
        gradeLabel = 'Value Pick';
        gradeColor = 'var(--accent-emerald)';
      }

      const cityName = car.city || 'Bangalore';
      const isHyd = (car.city_slug || 'bangalore') === 'hyderabad';
      const cityShort = isHyd ? 'HYD' : 'BLR';

      function friendlyPillar(p) {
        if (!p) return 'Car Health Factor';
        if (p.includes('Base Inventory')) return 'Clean Title & Registration Check';
        if (p.includes('Odometer')) return 'Kilometers Driven & Usage';
        if (p.includes('Depreciation') || p.includes('Discount') || p.includes('Showroom') || p.includes('Price') || p.includes('On-Road')) return `${cityName} On-Road Price Savings`;
        if (p.includes('Vehicle Age')) return 'Car Age & Fitness';
        if (p.includes('Warranty')) return 'Inspection & Seller Verification';
        return p;
      }

      const rStat = car.rto_status || 'unknown';
      const rCode = car.rto_code || '';
      const rState = car.rto_state || '';
      const rLoc = car.rto_location || '';
      const rNote = car.rto_note || '';
      let rtoBoxHtml = '';
      if (rStat === 'out_of_state') {
        rtoBoxHtml = `
          <div class="modal-rto-box rto-alert-oos">
            <div class="modal-rto-head">
              <span>⚠️ Out-of-State RTO Warning: ${rCode} (${rState || 'Non-Local'})</span>
              <span class="rto-pill rto-oos">-12 pts Risk</span>
            </div>
            <p class="modal-rto-desc">
              ${rNote || `Registered outside ${cityName}.`} <strong>Buyer checklist:</strong> confirm original owner NOC &amp; loan hypothecation clearance, and budget ₹40k–₹1.5L extra for ${isHyd ? 'Telangana' : 'Karnataka'} road tax (origin state tax refunds often take several months).
            </p>
          </div>
        `;
      } else if (rStat === 'bh') {
        rtoBoxHtml = `
          <div class="modal-rto-box rto-alert-bh">
            <div class="modal-rto-head">
              <span>🪪 All-India BH Series Registration</span>
              <span class="rto-pill rto-bh">Zero Re-Tax Risk</span>
            </div>
            <p class="modal-rto-desc">${rNote || 'Bharat Series plates transfer across states without road tax re-payment if buyer is eligible.'}</p>
          </div>
        `;
      } else if (rStat === 'local') {
        rtoBoxHtml = `
          <div class="modal-rto-box rto-alert-local">
            <div class="modal-rto-head">
              <span>🏛️ Local State RTO Verified: ${rCode}${rLoc ? ` · ${rLoc}` : ''}</span>
              <span class="rto-pill rto-local">Clean Local Transfer</span>
            </div>
            <p class="modal-rto-desc">${rNote || `Clean local ${isHyd ? 'Telangana' : 'Karnataka'} registration — zero NOC or inter-state road tax required.`}</p>
          </div>
        `;
      } else {
        rtoBoxHtml = `
          <div class="modal-rto-box rto-alert-unknown">
            <div class="modal-rto-head">
              <span>🔎 Registration Plate Not Specified</span>
              <span class="rto-pill rto-unknown">Verify RC</span>
            </div>
            <p class="modal-rto-desc">${rNote || `Seller did not specify the plate number. Confirm it starts with ${isHyd ? 'TS/TG' : 'KA'} on Parivahan before paying any advance.`}</p>
          </div>
        `;
      }

      const cityPortalLink = isHyd
        ? `<a href="https://echallan.tspolice.gov.in/" target="_blank" rel="noopener noreferrer" class="pdi-portal-link" title="Telangana Police Official e-Challan Portal">
             <span class="pdi-portal-name">🚨 Check Hyderabad Police Fines (TS e-Challan)</span>
             <span class="pdi-arrow">↗</span>
           </a>
           <a href="https://transport.telangana.gov.in/" target="_blank" rel="noopener noreferrer" class="pdi-portal-link" title="Telangana Transport RTA Portal">
             <span class="pdi-portal-name">🏛️ Telangana RTA Records</span>
             <span class="pdi-arrow">↗</span>
           </a>`
        : `<a href="https://btp.karnataka.gov.in/" target="_blank" rel="noopener noreferrer" class="pdi-portal-link" title="Bangalore Traffic Police Official Fine Portal">
             <span class="pdi-portal-name">🚨 Check Bangalore Police Fines (BTP)</span>
             <span class="pdi-arrow">↗</span>
           </a>`;

      const factors = car.score_breakdown || [];
      const factorsHtml = factors.map(f => {
        const typeClass = f.type || 'pos';
        const pillarName = friendlyPillar(f.pillar);
        return `
          <div class="score-audit-row">
            <div class="score-audit-text">
              <div class="score-audit-pillar">${pillarName}</div>
              <div class="score-audit-desc">${f.detail}</div>
            </div>
            <span class="score-audit-badge ${typeClass}">${f.pts}</span>
          </div>
        `;
      }).join('');

      const prosList = (an.pros || []).map(p => `<li><span class="pro-dot">✓</span><span>${p}</span></li>`).join('');
      const consList = (an.cons || []).map(c => `<li><span class="con-dot">⚠</span><span>${c}</span></li>`).join('');

      const modalTitle = document.getElementById('score-modal-title');
      if (modalTitle) modalTitle.textContent = `${title}`;

      const modalBody = document.getElementById('score-modal-body');
      if (modalBody) {
        modalBody.innerHTML = `
          <!-- Pull Handle for Mobile Sheet -->
          <div class="modal-sheet-handle" aria-hidden="true"></div>

          <!-- Vehicle Summary Hero Card -->
          <div class="modal-car-hero">
            ${car.img ? `<img src="${car.img}" alt="${title}" class="modal-car-thumb" loading="lazy" referrerpolicy="no-referrer" />` : '<div class="modal-car-thumb no-thumb">No Image</div>'}
            <div class="modal-hero-info">
              <div class="modal-hero-title">${title}</div>
              <div class="modal-hero-price-row">
                <span class="modal-hero-price">${price}</span>
                ${discPct > 0 ? `<span class="modal-hero-saving-pill">Save ${discPct}% vs new on-road</span>` : ''}
              </div>
              <div class="modal-hero-meta">
                <span>${km}</span> · <span>${(car.fuel_type || 'Petrol').toUpperCase()}</span> · <span>${(car.transmission || 'MT').toUpperCase()}</span> · <span class="owner-pill ${ownerClass}">👤 ${ownerLabel}</span> · <span class="source-tag source-${platformClass}">${platformName}</span>
              </div>
              <div class="modal-hero-source">
                <span>📍 ${cityName} · ${car.hub || cityName}</span>
                ${rCode ? `<span> · 🏛️ ${rCode} (${rState || cityName})</span>` : ''}
              </div>
            </div>
            <div class="modal-score-ring ${gradeClass}">
              <div class="score-ring-val">${car.deal_score}</div>
              <div class="score-ring-lbl">${gradeLabel}</div>
            </div>
          </div>

          ${rtoBoxHtml}

          <!-- 4-Box Value & Resale Summary -->
          <div class="telemetry-grid">
            <div class="telemetry-box tel-resale">
              <div class="telemetry-top">
                <span class="telemetry-icon">🔄</span>
                <span class="telemetry-lbl">Estimated Resale in 2 Years</span>
              </div>
              <span class="telemetry-num buyback">${buyback}</span>
              <span class="telemetry-sub">~${retention} estimated value back if you sell</span>
            </div>
            <div class="telemetry-box tel-maint">
              <div class="telemetry-top">
                <span class="telemetry-icon">🔧</span>
                <span class="telemetry-lbl">Yearly Service &amp; Repairs</span>
              </div>
              <span class="telemetry-num maint">${maint}</span>
              <span class="telemetry-sub">Routine maintenance, oil changes &amp; upkeep</span>
            </div>
            <div class="telemetry-box tel-savings">
              <div class="telemetry-top">
                <span class="telemetry-icon">🏷️</span>
                <span class="telemetry-lbl">Saved vs Brand New</span>
              </div>
              <span class="telemetry-num savings">${discPct > 0 ? `Save ${discPct}%` : 'Fair Price'}</span>
              <span class="telemetry-sub">${topPrice ? `New ${cityShort} on-road: ${topPrice}` : 'vs buying brand new'}</span>
            </div>
            <div class="telemetry-box tel-dep">
              <div class="telemetry-top">
                <span class="telemetry-icon">📉</span>
                <span class="telemetry-lbl">Estimated Value Loss</span>
              </div>
              <span class="telemetry-num dep">${monthly}</span>
              <span class="telemetry-sub">Normal monthly market value drop</span>
            </div>
          </div>

          <!-- Plain English Price Rating -->
          <div class="modal-rationale-box ${gradeClass}">
            <div class="rationale-head">
              <span class="rationale-badge ${gradeClass}">💡 Deal Rating: ${gradeLabel}</span>
              <span class="rationale-score-pill">Score ${car.deal_score} / 100</span>
            </div>
            <div class="modal-rationale-text">
              ${car.score_rationale || 'This score is based on mileage, year of manufacture, price savings compared to a new car, and warranty coverage.'}
            </div>
          </div>

          <!-- Score Breakdown Table -->
          <div class="modal-breakdown-wrap">
            <div class="modal-breakdown-head">
              <span>Why this car got this score</span>
              <span>Points</span>
            </div>
            <div class="score-audit-list">
              ${factorsHtml}
            </div>
            <div class="modal-breakdown-total">
              <span>Overall Deal Rating</span>
              <strong style="color:${gradeColor}">${car.deal_score} / 100</strong>
            </div>
          </div>

          <!-- Buyer Pros & Cons -->
          ${(prosList || consList) ? `
          <div class="modal-mechanic-notes">
            ${prosList ? `
            <div class="notes-col pros-col">
              <div class="notes-head">👍 What's Good About This Car</div>
              <ul class="notes-list">${prosList}</ul>
            </div>` : ''}
            ${consList ? `
            <div class="notes-col cons-col">
              <div class="notes-head">⚠️ Things to Check When You Test Drive</div>
              <ul class="notes-list">${consList}</ul>
            </div>` : ''}
          </div>` : ''}

          <!-- Safe Buying Checklist & Official Portals -->
          <div class="modal-pdi-box">
            <div class="modal-pdi-head">
              <span class="modal-pdi-title">
                <span>🛡️</span>
                <span>Safe Buying Checklist: 4 Things to Check Before You Pay</span>
              </span>
              <span class="pdi-official-badge">Official Government Portals</span>
            </div>
            <div class="modal-pdi-links">
              ${cityPortalLink}
              <a href="https://echallan.parivahan.gov.in/" target="_blank" rel="noopener noreferrer" class="pdi-portal-link" title="MoRTH All-India Challan Portal">
                <span class="pdi-portal-name">📋 All-India Fines (MoRTH)</span>
                <span class="pdi-arrow">↗</span>
              </a>
              <a href="https://parivahan.gov.in/parivahan/en/content/know-your-vehicle-details" target="_blank" rel="noopener noreferrer" class="pdi-portal-link" title="Parivahan VAHAN Vehicle Record Status">
                <span class="pdi-portal-name">🏛️ Check Registration &amp; Bank Loan (Parivahan)</span>
                <span class="pdi-arrow">↗</span>
              </a>
            </div>
            <ul class="pdi-checklist">
              <li>
                <span class="pdi-check-icon">✓</span>
                <span><strong>Verify RTO &amp; plate prefix:</strong> Confirm the RC starts with ${isHyd ? 'TS / TG (Telangana)' : 'KA (Karnataka)'}—if out-of-state, budget ~12–18% extra for Form 28 NOC &amp; road tax.</span>
              </li>
              <li>
                <span class="pdi-check-icon">✓</span>
                <span><strong>Check unpaid police fines:</strong> Open the ${isHyd ? 'TS e-Challan' : 'BTP'} portal above and enter the plate number to make sure there are no pending speeding or signal fines.</span>
              </li>
              <li>
                <span class="pdi-check-icon">✓</span>
                <span><strong>Check loan clearance:</strong> Check the Parivahan portal to confirm the previous bank loan has an NOC and can be transferred to your name without trouble.</span>
              </li>
              <li>
                <span class="pdi-check-icon">✓</span>
                <span><strong>Check in person at test drive:</strong> Turn on the AC at full speed, check all power windows, look under the seats for any rust or water lines, and test the brakes.</span>
              </li>
            </ul>
          </div>
        `;
      }

      // Update footer actions
      const footerCta = document.getElementById('modal-footer-cta');
      if (footerCta) {
        footerCta.href = car.url || '#';
        footerCta.innerHTML = `<span>Inspect on ${platformName}</span> <span>&rarr;</span>`;
      }
      const hideModalBtn = document.getElementById('modal-hide-btn');
      if (hideModalBtn) {
        hideModalBtn.onclick = function(ev) {
          closeScoreModal();
          excludeModel(car.make, car.model, ev);
        };
      }

      const modal = document.getElementById('score-modal-backdrop');
      if (modal) {
        modal.classList.add('open');
        document.body.style.overflow = 'hidden';
      }
    }

    function closeScoreModal() {
      const modal = document.getElementById('score-modal-backdrop');
      if (modal) modal.classList.remove('open');
      document.body.style.overflow = '';
    }

    function closeScoreModalOnBackdrop(e) {
      if (e && e.target && e.target.id === 'score-modal-backdrop') {
        closeScoreModal();
      }
    }

    function excludeModelFromModal() {
      closeScoreModal();
    }

    function excludeModel(make, model, event) {
      if (event) {
        event.stopPropagation();
        event.preventDefault();
      }
      const modelClean = `${make || ''} ${model || ''}`.trim();
      if (!modelClean) return;
      const key = modelClean.toLowerCase();
      state.excludedModels.add(key);
      saveExcludedModels();
      showToast(`Hidden all ${modelClean} cars from feed`, () => unhideModel(key));
      applyFilters();
    }

    function unhideModel(key) {
      state.excludedModels.delete(key.toLowerCase());
      saveExcludedModels();
      renderExcludedModal();
      showToast(`Restored ${key} to your feed`);
      applyFilters();
    }

    function unhideAllModels() {
      state.excludedModels.clear();
      saveExcludedModels();
      renderExcludedModal();
      showToast('Restored all hidden models');
      applyFilters();
    }

    function renderExcludedModal() {
      const container = document.getElementById('excluded-models-list');
      if (!container) return;
      if (state.excludedModels.size === 0) {
        container.innerHTML = '<p style="color:var(--text-muted); font-size:12.5px; padding:18px 0; text-align:center;">No models hidden yet.<br/>Click the hide icon on any vehicle card to filter it out.</p>';
        return;
      }
      container.innerHTML = Array.from(state.excludedModels).map(m => `
        <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-subsurface); border:1px solid var(--border-color); border-radius:var(--radius-sm); padding:8px 12px;">
          <span style="font-size:13px; font-weight:600; text-transform:capitalize; color:var(--text-primary);">⊘ ${m}</span>
          <button type="button" class="nav-btn" onclick="unhideModel('${m.replace(/'/g, "\\'")}')" style="font-size:11px; padding:3px 8px; color:var(--accent-emerald); border-color:rgba(16,185,129,0.3);">
            ✕ Unhide
          </button>
        </div>
      `).join('');
    }

    function openExcludedModal() {
      renderExcludedModal();
      const modal = document.getElementById('excluded-modal-backdrop');
      if (modal) {
        modal.classList.add('open');
        document.body.style.overflow = 'hidden';
      }
    }

    function closeExcludedModal() {
      const modal = document.getElementById('excluded-modal-backdrop');
      if (modal) modal.classList.remove('open');
      document.body.style.overflow = '';
    }

    function closeExcludedModalOnBackdrop(e) {
      if (e && e.target && e.target.id === 'excluded-modal-backdrop') {
        closeExcludedModal();
      }
    }

    function openPushModal() {
      const modal = document.getElementById('push-modal-backdrop');
      if (modal) {
        modal.classList.add('open');
        document.body.style.overflow = 'hidden';
      }
    }

    function closePushModal() {
      const modal = document.getElementById('push-modal-backdrop');
      if (modal) modal.classList.remove('open');
      document.body.style.overflow = '';
    }

    function closePushModalOnBackdrop(e) {
      if (e && e.target && e.target.id === 'push-modal-backdrop') {
        closePushModal();
      }
    }

    async function sendTestPushFromBrowser() {
      const resBox = document.getElementById('push-test-result');
      if (resBox) {
        resBox.style.display = 'block';
        resBox.style.color = 'var(--accent-amber)';
        resBox.textContent = '⚡ Dispatching push notification to ntfy.sh/kiran-car-radar...';
      }
      try {
        const res = await fetch('https://ntfy.sh/kiran-car-radar', {
          method: 'POST',
          headers: {
            'Title': 'Top Deal Alert (Test)',
            'Tags': 'car,fire',
            'Priority': 'high',
            'Click': window.location.href
          },
          body: 'Bangalore Car Radar: Mobile push alerts are connected successfully!'
        });
        if (res.ok) {
          if (resBox) {
            resBox.style.color = 'var(--accent-emerald)';
            resBox.textContent = '✓ Push sent! Open ntfy on your phone or check notification.';
          }
        } else {
          throw new Error('HTTP ' + res.status);
        }
      } catch (e) {
        if (resBox) {
          resBox.style.color = '#EF4444';
          resBox.textContent = 'Push error: ' + e.message;
        }
      }
    }

    function filterGermanUnder4L() {
      const isCurrentlyActive = state.viewMode === 'german' || (state.max_price === 400000 && state.brands.has('volkswagen') && state.brands.has('skoda'));
      if (isCurrentlyActive) {
        setViewMode('curated');
        return;
      }

      state.viewMode = 'german';
      const btnCurated = document.getElementById('btn-mode-curated');
      const btnAll = document.getElementById('btn-mode-all');
      const btnGerman = document.getElementById('btn-german-4l');
      const btnBmw = document.getElementById('btn-mode-bmw');
      if (btnCurated) btnCurated.classList.remove('active', 'curated');
      if (btnAll) btnAll.classList.remove('active');
      if (btnGerman) btnGerman.classList.add('active');
      if (btnBmw) btnBmw.classList.remove('active');

      const statusText = document.getElementById('mode-status-text');
      if (statusText) statusText.innerHTML = '<span class="pulse-dot" style="background:#34D399; box-shadow:0 0 8px rgba(52,211,153,0.6);"></span><span>German Cars Scope: Volkswagen, Skoda, BMW, Audi ≤ ₹4.0L across Bangalore</span>';

      state.search = '';
      const sInput = document.getElementById('ctrl-search');
      if (sInput) sInput.value = '';

      state.min_price = 0;
      state.max_price = 400000;
      const minInput = document.getElementById('ctrl-min-price');
      if (minInput) minInput.value = '';
      const maxInput = document.getElementById('ctrl-max-price');
      if (maxInput) maxInput.value = '4.0';
      const slider = document.getElementById('ctrl-price-range');
      if (slider) slider.value = 4.0;

      state.max_km = 0;
      state.min_year = 0;
      state.min_discount = 0;
      state.min_score = 0;
      state.platforms.clear();
      state.transmissions.clear();
      state.fuels.clear();

      state.brands.clear();
      state.brands.add('volkswagen');
      state.brands.add('skoda');
      state.brands.add('bmw');
      state.brands.add('audi');

      syncYearUI(0);
      syncKmUI(0);
      syncDiscountUI(0);
      updatePriceReadout();
      updateAllMultiFilterUIs();
      applyFilters();

      const resultsSection = document.getElementById('cars-grid');
      if (resultsSection) resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function filterBmwDeals() {
      const isCurrentlyActive = state.viewMode === 'bmw' || (state.brands.size === 1 && state.brands.has('bmw'));
      if (isCurrentlyActive) {
        setViewMode('curated');
        return;
      }

      state.viewMode = 'bmw';
      const btnCurated = document.getElementById('btn-mode-curated');
      const btnAll = document.getElementById('btn-mode-all');
      const btnGerman = document.getElementById('btn-german-4l');
      const btnBmw = document.getElementById('btn-mode-bmw');
      if (btnCurated) btnCurated.classList.remove('active', 'curated');
      if (btnAll) btnAll.classList.remove('active');
      if (btnGerman) btnGerman.classList.remove('active');
      if (btnBmw) btnBmw.classList.add('active');

      const statusText = document.getElementById('mode-status-text');
      if (statusText) statusText.innerHTML = '<span class="pulse-dot" style="background:#3B82F6; box-shadow:0 0 8px rgba(59,130,246,0.6);"></span><span>BMW Scope: Live Bangalore BMWs across Spinny, Truwo, Cars24 &amp; OLX</span>';

      state.search = '';
      const sInput = document.getElementById('ctrl-search');
      if (sInput) sInput.value = '';

      state.min_price = 0;
      state.max_price = 0;
      const minInput = document.getElementById('ctrl-min-price');
      if (minInput) minInput.value = '';
      const maxInput = document.getElementById('ctrl-max-price');
      if (maxInput) maxInput.value = '';
      const slider = document.getElementById('ctrl-price-range');
      if (slider) slider.value = 15.0;

      state.max_km = 0;
      state.min_year = 0;
      state.min_discount = 0;
      state.min_score = 0;
      state.platforms.clear();
      state.transmissions.clear();
      state.fuels.clear();

      state.brands.clear();
      state.brands.add('bmw');

      syncYearUI(0);
      syncKmUI(0);
      syncDiscountUI(0);
      updatePriceReadout();
      updateAllMultiFilterUIs();
      applyFilters();

      const resultsSection = document.getElementById('cars-grid');
      if (resultsSection) resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeScoreModal();
        closeAlertsModal();
        closePushModal();
        closeExcludedModal();
      }
    });

    function loadMoreCards() {
      state.renderLimit += 180;
      applyFilters(true);
    }

    function renderCards(list) {
      const grid = document.getElementById('cars-grid');
      if (!list.length) {
        if (state.search) {
          grid.innerHTML = `
            <div class="empty-state">
              <div class="empty-state-icon">🔍🚗</div>
              <h3>Oops! No cars match "${state.search}"</h3>
              <p>Check the spelling or tap one of these popular choices to explore:</p>
              <div style="display:flex; flex-wrap:wrap; gap:8px; justify-content:center; margin:16px 0;">
                <button type="button" class="ctrl-btn" onclick="executeCmdkAction('city_hyderabad')">🕌 Hyderabad Cars</button>
                <button type="button" class="ctrl-btn" onclick="executeCmdkAction('filter_local_rto')">🏛️ Local State RTO</button>
                <button type="button" class="ctrl-btn" onclick="executeCmdkAction('filter_top_deals')">🔥 Top Deals (80+)</button>
                <button type="button" class="ctrl-btn" onclick="executeCmdkAction('filter_under4l')">💰 Under ₹4 Lakh</button>
                <button type="button" class="ctrl-btn" onclick="executeCmdkAction('filter_auto')">⚡ Automatic Cars</button>
                <button type="button" class="ctrl-btn" onclick="onSearchInput('Swift')">🚗 Maruti Swift</button>
              </div>
              <button class="facet-pill active" onclick="clearSearch()">Clear Search ✕</button>
            </div>
          `;
        } else {
          grid.innerHTML = `
            <div class="empty-state">
              <div class="empty-state-icon">🚗💨</div>
              <h3>Oops! No cars match all those filters</h3>
              <p>Try easing your price range or clearing a filter to see more verified cars.</p>
              <button class="facet-pill active" onclick="resetAll()">Reset All Filters 🔄</button>
            </div>
          `;
        }
        return;
      }

      const visibleList = list.slice(0, state.renderLimit || 180);
      const remaining = list.length - visibleList.length;

      let cardsHtml = visibleList.map((c, idx) => {
        const plat = (c.platform || '').toLowerCase();
        const isTruwo = plat === 'truwo';
        const isCars24 = plat === 'cars24';
        const isOlx = plat === 'olx';
        const isAssured = c.category === 'assured' || c.category === 'verified';
        const tierSubLabel = isOlx 
          ? 'Direct Seller' 
          : (isTruwo ? 'Direct Owner' : (isCars24 ? (isAssured ? 'Assured' : 'Certified') : (isAssured ? 'Assured' : 'Wholesale')));
        const pricingTagText = (isOlx || isTruwo) ? 'Direct Seller' : 'Fixed Price';
        const platformClass = isOlx ? 'olx' : (isTruwo ? 'truwo' : (isCars24 ? 'cars24' : 'spinny'));
        const platformName = c.platform || (isOlx ? 'OLX' : (isTruwo ? 'Truwo' : (isCars24 ? 'Cars24' : 'Spinny')));

        const cityName = c.city || 'Bangalore';
        const cityShort = (c.city_slug || 'bangalore') === 'hyderabad' ? 'HYD' : 'BLR';

        const price = '₹' + (c.price / 100000).toFixed(2) + 'L';
        const topPrice = c.orig_retail_price ? ('₹' + (c.orig_retail_price / 100000).toFixed(2) + 'L') : '';
        const discPct = c.retail_discount_pct || (c.orig_retail_price ? Math.round(((c.orig_retail_price - c.price) / c.orig_retail_price) * 100) : 0);

        const km = (c.mileage / 1000).toFixed(0) + 'k km';
        const title = `${c.make_year} ${c.make} ${c.model} ${c.variant || ''}`.trim();
        const an = c.analysis || {};
        const buyback = '₹' + ((an.est_buyback_2yr || 0) / 100000).toFixed(2) + 'L';

        let gradeClass = 'fair';
        let gradeLabel = `${c.deal_score} · Fair Price`;
        if (c.deal_score >= 80) {
          gradeClass = 'top';
          gradeLabel = `${c.deal_score} · Top Deal`;
        } else if (c.deal_score >= 68) {
          gradeClass = 'value';
          gradeLabel = `${c.deal_score} · Value Pick`;
        }

        const verdictText = (c.verdict || (an.pros && an.pros[0]) || 'Inspected car with clean verified service record.');
        const hubClean = (c.hub || cityName)
          .replace(/^Spinny\\s+(?:Car\\s+Hub|Park)[,\\s]*/i, '')
          .replace(/,\\s*(?:Bangalore|Bengaluru|Hyderabad|Secunderabad)$/i, '')
          .replace(/^,\\s*/, '')
          .trim() || cityName;

        const ownerNum = c.owners || 1;
        const ownerLabel = ownerNum === 1 ? '1st Owner' : (ownerNum === 2 ? '2nd Owner' : (ownerNum === 3 ? '3rd Owner' : `${ownerNum}+ Owners`));
        const ownerClass = ownerNum === 1 ? 'owner-first' : 'owner-multi';

        const rStat = c.rto_status || 'unknown';
        const rCode = c.rto_code || '';
        let rtoPillHtml = '';
        if (rStat === 'out_of_state') {
          rtoPillHtml = `<span class="rto-pill rto-oos" title="${(c.rto_note || 'Out-of-state RTO — NOC & road tax risk').replace(/"/g, '&quot;')}">⚠️ ${rCode || 'Out-of-State'} · Out-of-State</span>`;
        } else if (rStat === 'bh') {
          rtoPillHtml = `<span class="rto-pill rto-bh" title="${(c.rto_note || 'All-India BH Series').replace(/"/g, '&quot;')}">🪪 BH · All-India</span>`;
        } else if (rStat === 'local') {
          rtoPillHtml = `<span class="rto-pill rto-local" title="${(c.rto_note || 'Local state RTO').replace(/"/g, '&quot;')}">🏛️ ${rCode || cityShort} · Local</span>`;
        } else {
          rtoPillHtml = `<span class="rto-pill rto-unknown" title="${(c.rto_note || 'Verify RC state with seller').replace(/"/g, '&quot;')}">🔎 Check RC</span>`;
        }

        return `
          <article class="card" id="card-${c.id}" style="--stagger:${Math.min(idx, 10)};">
            <div class="card-photo">
              <button type="button" class="badge-grade ${gradeClass}" onclick="openScoreModal('${c.id}', event)" title="Click to view price and cost details">
                <span>★ ${gradeLabel}</span>
              </button>
              
              <div class="card-badges-top-right">
                <span class="source-tag source-${platformClass}">
                  <span class="source-dot ${platformClass}-dot"></span>
                  <span>${platformName}</span>
                  <span class="source-tier">${tierSubLabel}</span>
                </span>
              </div>

              ${c.img ? `<img src="${c.img}" alt="${title}" loading="lazy" referrerpolicy="no-referrer" onerror="this.style.display='none'; if(this.nextElementSibling) this.nextElementSibling.style.display='flex';" />` : ''}
              <div class="card-photo-fallback" style="${c.img ? 'display:none;' : 'display:flex;'}">🚗 <span>Preview Unavailable</span></div>
            </div>

            <div class="card-content">
              <h2 class="car-title">${title}</h2>

              <div class="car-meta-line">
                <span>${km}</span> · <span>${(c.fuel_type || 'Petrol').toUpperCase()}</span> · <span>${(c.transmission || 'MT').toUpperCase()}</span> · <span class="owner-pill ${ownerClass}">👤 ${ownerLabel}</span> · ${rtoPillHtml} · <span class="meta-hub" title="${cityName} · ${c.hub || ''}">📍 ${cityShort} · ${hubClean}</span>
              </div>

              <div class="card-pricing-bar">
                <div class="pricing-main-wrap">
                  <span class="pricing-val-main">${price}</span>
                  ${topPrice ? `<span class="pricing-val-top" title="New ${cityName} On-Road: ${topPrice}">${topPrice}</span>` : ''}
                  ${discPct > 0 ? `<span class="discount-pill" title="Savings vs new ${cityName} on-road price">Save ${discPct}%</span>` : ''}
                </div>
              </div>

              <p class="card-verdict-line">${verdictText}</p>

              <div class="card-footer">
                <button type="button" class="card-audit-btn" onclick="openScoreModal('${c.id}', event)" title="View price, resale, and maintenance details">
                  <span>Price Details</span>
                </button>
                <a href="${c.url || '#'}" target="_blank" rel="noopener noreferrer" class="cta-primary-btn">
                  <span>View on ${platformName}</span>
                  <span>&rarr;</span>
                </a>
                <button type="button" class="card-hide-btn" onclick="excludeModel('${(c.make || '').replace(/'/g, "\\'")}', '${(c.model || '').replace(/'/g, "\\'")}', event)" title="Hide all ${c.make} ${c.model} cars" aria-label="Hide all ${c.make} ${c.model} cars">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
                    <line x1="1" y1="1" x2="23" y2="23"></line>
                  </svg>
                </button>
              </div>
            </div>
          </article>
        `;
      }).join('');

      if (remaining > 0) {
        cardsHtml += `
          <div class="load-more-bar">
            <button type="button" class="btn-load-more" onclick="loadMoreCards()">
              <span>Show ${Math.min(180, remaining)} More Cars</span>
              <span style="opacity:0.7;">(${remaining.toLocaleString('en-IN')} remaining)</span>
            </button>
          </div>
        `;
      }

      grid.innerHTML = cardsHtml;
    }

    // Initial render
    initTheme();
    renderAlertsList();
    loadFilterState();
    syncCityUI();
    refreshCityFacetCounts();
    syncAllFilterUIsFromState();
    applyFilters();
    requestAnimationFrame(() => {
      updateSegmentedSlider('city-switcher-bar');
      updateSegmentedSlider('deck-scope-bar');
    });

    window.addEventListener('resize', () => {
      updateSegmentedSlider('city-switcher-bar');
      updateSegmentedSlider('deck-scope-bar');
    });

    window.addEventListener('popstate', () => {
      loadFilterState();
      syncCityUI();
      refreshCityFacetCounts();
      syncAllFilterUIsFromState();
      applyFilters();
    });
  </script>
</body>
</html>
"""

deals_path = os.path.join(DIR, "deals.html")
with open(deals_path, "w") as f:
    f.write(html_content)

index_path = os.path.join(DIR, "index.html")
shutil.copyfile(deals_path, index_path)

print(f"Redesigned UI successfully generated at {deals_path} and synced to {index_path}")
