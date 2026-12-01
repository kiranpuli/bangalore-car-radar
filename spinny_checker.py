#!/usr/bin/env python3
"""
Spinny Bangalore Used Car Deal Monitor & Screener
Crawls full Bangalore inventory with zero artificial price caps.
Enriches listings with deal quality score (0-100), 2-year buyback retention, and maintenance data.
Rebuilds deals.html automatically and dispatches notifications on new finds.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import requests
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from rto_utils import parse_rto_info

API_URL = "https://api.spinny.com/v3/api/listing/v7/"

CITY_CONFIG = {
    "bangalore": {
        "city_name": "Bangalore",
        "spinny_city": "bangalore",
        "cars24_id": "4709",
        "olx_loc": "4058803",
        "has_truwo": True,
        "on_road_mult": 1.0,
    },
    "hyderabad": {
        "city_name": "Hyderabad",
        "spinny_city": "hyderabad",
        "cars24_id": "3686",
        "olx_loc": "4058526",
        "has_truwo": False,
        "on_road_mult": 0.98,
    },
}

PRESTIGE_MODELS = [
    # German / European
    "polo", "vento", "ameo", "passat", "jetta", "taigun", "virtus", "tiguan", "t-roc", "beetle",
    "rapid", "fabia", "octavia", "superb", "kushaq", "slavia", "laura", "kodiaq", "yeti",
    # Luxury European
    "x1", "x3", "x5", "3 series", "5 series", "c-class", "e-class", "gla", "glc", "a4", "a6", "q3", "q5", "xf", "f-pace", "xc40", "xc60",
    # MG
    "astor", "hector", "gloster", "zs ev", "comet",
    # Honda
    "city", "amaze", "brio", "jazz", "wr-v", "civic", "cr-v", "elevate", "br-v", "accord",
    # Toyota
    "etios", "glanza", "yaris", "corolla", "camry", "innova", "fortuner", "hyryder", "urban cruiser",
    # Hyundai
    "i20", "elite i20", "verna", "creta", "venue", "xcent", "grand i10", "i10", "aura", "alcazar", "tucson", "elantra",
    # Maruti
    "baleno", "ciaz", "swift", "dzire", "brezza", "vitara brezza", "grand vitara", "scross", "s-cross", "ignis", "a-star", "ritz", "ertiga", "xl6", "fronx", "jimny",
    # Ford
    "ecosport", "figo", "aspire", "freestyle", "endeavour", "fiesta",
    # Tata
    "tiago", "altroz", "tigor", "zest", "nexon", "harrier", "safari", "punch", "hexa", "bolt",
    # Kia
    "seltos", "sonet", "carens", "carnival",
    # Mahindra
    "xuv300", "xuv500", "xuv700", "thar", "scorpio", "kuv100", "xev 9e", "be 6e", "xuv400",
    # Others
    "compass", "duster", "terrano", "kiger", "magnite", "triber",
]

EXCLUDE_MODELS = [
    "alto", "eeco", "omni", "s-presso", "spresso", "s presso", "presso",
    "celerio", "wagon r", "wagonr", "wagon", "eon", "santro", "kwid", "nano", "matiz", "spark",
    "datsun", "redi-go", "redigo", "kuv100", "kuv 100", "zen estilo", "estilo", "ritz",
]

def is_excluded_car(car):
    make = (car.get("make") or "").lower()
    model = (car.get("model") or "").lower()
    variant = (car.get("variant") or "").lower()
    full_name = f"{make} {model} {variant}".strip()
    return any(ex in full_name for ex in EXCLUDE_MODELS)

KNOWLEDGE_BASE = {
    "wagon r": {
        "pros": ["Tall-boy easy ingress and egress for all ages", "Superb city fuel economy 16+ kmpl with AC", "Spacious rear legroom with high market resale demand"],
        "cons": ["Body roll around sharp highway turns", "Light sheet metal feel"],
        "maintenance_yr": "₹3,500 - ₹4,500",
        "retention_pct": 0.76,
    },
    "wagonr": {
        "pros": ["Tall-boy easy ingress and egress for all ages", "Superb city fuel economy 16+ kmpl with AC", "Spacious rear legroom with high market resale demand"],
        "cons": ["Body roll around sharp highway turns", "Light sheet metal feel"],
        "maintenance_yr": "₹3,500 - ₹4,500",
        "retention_pct": 0.76,
    },
    "celerio": {
        "pros": ["Compact footprint and very economical K10C engine", "Effortless parking and steering in Bangalore traffic", "Pocket-friendly maintenance and cheap spares"],
        "cons": ["Lightweight build", "Basic highway overtaking punch"],
        "maintenance_yr": "₹3,500 - ₹4,500",
        "retention_pct": 0.75,
    },
    "alto": {
        "pros": ["Zero maintenance headaches with ubiquitous neighborhood spares", "Outstanding 17+ kmpl city fuel efficiency", "Ideal low-cost entry hatchback for city commuting"],
        "cons": ["Compact rear seat and boot", "Minimal safety equipment on older trims"],
        "maintenance_yr": "₹3,000 - ₹4,000",
        "retention_pct": 0.74,
    },
    "kwid": {
        "pros": ["SUV-inspired styling with high 184mm ground clearance", "Impressive 279L boot space for its segment", "Modern touchscreen infotainment on RXT trims"],
        "cons": ["3-cylinder engine vibration at idle", "AMT shift pauses in bumper-to-bumper jams"],
        "maintenance_yr": "₹4,000 - ₹5,000",
        "retention_pct": 0.70,
    },
    "s-presso": {
        "pros": ["High seating position with panoramic forward visibility", "High 180mm ground clearance for huge speedbumps", "Peculiarly roomy cabin for 4 adults"],
        "cons": ["Unconventional central speedometer styling", "Light highway stability in crosswinds"],
        "maintenance_yr": "₹3,500 - ₹4,500",
        "retention_pct": 0.72,
    },
    "brio": {
        "pros": ["Bulletproof Honda 1.2L i-VTEC engine", "Easiest car to park in tight Bangalore spots", "Zippy 88 bhp with tight turning radius"],
        "cons": ["Stiff rear ride on bad roads/potholes", "Small 175L glass boot", "Basic interior features"],
        "maintenance_yr": "₹4,500 - ₹6,000",
        "retention_pct": 0.72,
    },
    "i10": {
        "pros": ["Feather-light clutch & steering for traffic", "Spares available at every neighborhood garage", "Upright seating with clear visibility"],
        "cons": ["1.1L engine strains on highway inclines", "City fuel economy ~11-12 kmpl with AC", "Dated dashboard styling"],
        "maintenance_yr": "₹4,000 - ₹5,000",
        "retention_pct": 0.71,
    },
    "figo": {
        "pros": ["Tank-like European build quality & safety", "Plush suspension over Bangalore potholes", "Excellent highway high-speed stability"],
        "cons": ["Ford service network is independent/FNG reliant", "Weak low-end torque in 2nd gear traffic", "Slightly heavier clutch"],
        "maintenance_yr": "₹5,500 - ₹7,000",
        "retention_pct": 0.67,
    },
    "amaze": {
        "pros": ["Massive 400L boot for outstation & airport runs", "Spacious rear legroom with great resale demand", "Engine easily lasts 200,000+ km"],
        "cons": ["Soft rear suspension can scrape tall speedbumps", "Lightweight door build compared to Polo", "Basic cabin sound insulation"],
        "maintenance_yr": "₹5,000 - ₹6,500",
        "retention_pct": 0.73,
    },
    "aspire": {
        "pros": ["Top Titanium trim (alloys, fog lamps, audio)", "Solid high-speed road manners & steering feel", "Great crash safety feel"],
        "cons": ["Ford parts take 2-3 days to order", "City mileage around 12-13 kmpl", "Resale market smaller than Maruti/Hyundai"],
        "maintenance_yr": "₹5,500 - ₹7,000",
        "retention_pct": 0.69,
    },
    "grand i10": {
        "pros": ["Ultra-refined 1.2L 4-cylinder engine", "Premium cabin fit and finish", "Very soft clutch and smooth gearbox"],
        "cons": ["Suspension gets floaty above 100 km/h", "Rear AC vents only on top trims", "Average mileage in heavy city jams"],
        "maintenance_yr": "₹4,500 - ₹6,000",
        "retention_pct": 0.74,
    },
    "polo": {
        "pros": ["Unmatched German chassis stability & paint quality", "Heavy doors with thud sound (5-star feel)", "Timeless styling and prestige"],
        "cons": ["Higher parts cost if sensors fail", "Tighter rear legroom", "3-cylinder petrol is vocal at high RPM"],
        "maintenance_yr": "₹7,500 - ₹10,000",
        "retention_pct": 0.75,
    },
    "jazz": {
        "pros": ["Incredible interior space & Magic Seats practicality", "Large glasshouse with zero blind spots", "Honda reliability"],
        "cons": ["Wide body takes care in narrow alleys", "Rubberband CVT (if AT) or tall gearing", "Priced higher than Brio"],
        "maintenance_yr": "₹5,000 - ₹6,500",
        "retention_pct": 0.74,
    },
    "rapid": {
        "pros": ["Executive sedan road presence", "Solid German build & planted highway cruise", "Large 460L boot space"],
        "cons": ["Skoda maintenance & spares cost higher", "Heavy steering at parking speeds", "Requires proactive upkeep"],
        "maintenance_yr": "₹8,500 - ₹12,000",
        "retention_pct": 0.68,
    },
    "swift": {
        "pros": ["Highest resale value in Indian market", "Instant parts availability everywhere", "Fun to drive peppy dynamics"],
        "cons": ["Thinner sheet metal", "Common on roads (less exclusivity)", "Ride is firm over broken tarmac"],
        "maintenance_yr": "₹4,000 - ₹5,500",
        "retention_pct": 0.78,
    },
    "etios": {
        "pros": ["Indestructible Toyota engine & chassis", "Massive 595L boot space", "Plush ride quality over potholes"],
        "cons": ["Basic cab-like dashboard ergonomics", "Plain exterior styling", "Larger turning radius"],
        "maintenance_yr": "₹4,500 - ₹6,000",
        "retention_pct": 0.72,
    },
    "a-star": {
        "pros": ["Super compact - slots into tightest parking spots", "Torque converter AT is smoother than modern AMTs", "Maruti parts cost peanuts"],
        "cons": ["Tight rear legroom", "Small 180L boot", "Outdated interior trim"],
        "maintenance_yr": "₹3,500 - ₹4,500",
        "retention_pct": 0.70,
    },
    "tiago": {
        "pros": ["Solid 4-star Global NCAP crash safety", "Best-in-class 8-speaker Harman sound system", "Thick European sheet metal feel"],
        "cons": ["3-cylinder Revotron engine vibrates at idle", "Tata service center experience varies", "Clutch has slightly long travel"],
        "maintenance_yr": "₹5,000 - ₹6,500",
        "retention_pct": 0.72,
    },
    # Luxury European (BMW, Mercedes, Audi)
    "bmw 3 series": {
        "pros": ["Iconic 50:50 weight distribution & pure rear-wheel drive dynamics", "Refined 2.0L TwinPower turbo with slick ZF 8-speed automatic", "Timeless German sports sedan pedigree with huge enthusiast community"],
        "cons": ["Run-flat tyres deliver firm ride over sharp Bangalore potholes", "Dealership servicing carries luxury premium (independent European specialists advised)", "Inspect cooling system, oil filter housing & ABS sensors above 60k km"],
        "maintenance_yr": "₹25,000 - ₹38,000",
        "retention_pct": 0.68,
    },
    "bmw 5 series": {
        "pros": ["Executive luxury cabin with whisper-quiet high-speed acoustic insulation", "Monumental 3.0L / 2.0L diesel torque for effortless highway cruising", "Flagship road presence and exceptional highway stability"],
        "cons": ["Long 4.9m footprint needs extra care in central Bangalore alleys", "Higher maintenance costs (air suspension, brake discs, sensor calibrations)", "Annual insurance and 18-inch tyre replacements carry higher costs"],
        "maintenance_yr": "₹35,000 - ₹55,000",
        "retention_pct": 0.64,
    },
    "bmw x1": {
        "pros": ["Generous 180mm ground clearance easily clears notorious Bangalore speedbreakers", "Compact luxury SUV dimensions with commanding high seating & visibility", "Spacious 505L cargo volume and flexible split-folding rear seats"],
        "cons": ["Stiff suspension setup communicates expansion joints and road ripples", "Front-wheel drive architecture (UKL) on modern models lacks classic RWD drift", "Synthetic engine oil and premium brake pads require strict upkeep"],
        "maintenance_yr": "₹22,000 - ₹34,000",
        "retention_pct": 0.70,
    },
    "bmw x3": {
        "pros": ["Intelligent xDrive all-wheel drive ensures unshakable wet monsoon grip", "Substantial cabin room with panoramic glass roof and executive rear comfort", "Punchy powertrain and 5-star Euro NCAP active safety architecture"],
        "cons": ["Transfer case and differential fluid servicing required at higher mileage", "City fuel efficiency drops to 8-10 kmpl in peak Bengaluru congestion", "Replacement run-flat tyres are costly"],
        "maintenance_yr": "₹30,000 - ₹48,000",
        "retention_pct": 0.67,
    },
    "bmw": {
        "pros": ["Prestigious German badge and driver-focused mechanical precision", "Substantial depreciation arbitrage — pre-owned at a fraction of on-road price", "Strong network of Bangalore European specialist independent garages"],
        "cons": ["Mandatory pre-purchase OBD-II electronic diagnostic and hoist inspection", "Higher routine consumables and insurance expense than Japanese/Korean cars"],
        "maintenance_yr": "₹25,000 - ₹42,000",
        "retention_pct": 0.66,
    },
    "city": {
        "pros": ["Legendary 1.5L i-VTEC benchmark performance", "Spacious executive rear legroom", "Superb highway high-speed cruising"],
        "cons": ["Low ground clearance requires caution on tall Bangalore speed bumps", "Thin sheet metal on doors", "Basic sound insulation"],
        "maintenance_yr": "₹6,000 - ₹8,000",
        "retention_pct": 0.75,
    },
    "nexon": {
        "pros": ["5-star Global NCAP crash test rating", "Class-leading 209mm ground clearance for waterlogging", "Plush ride over potholes"],
        "cons": ["Thick A-pillar creates front-right blind spot", "AMT gearbox has noticeable shifts", "Interior panel fit can have minor gaps"],
        "maintenance_yr": "₹6,000 - ₹8,000",
        "retention_pct": 0.76,
    },
    "creta": {
        "pros": ["Unmatched resale demand in India", "Ultra-smooth petrol engine and light city controls", "Feature-loaded cabin"],
        "cons": ["Firm rear ride on sharp ruts", "Brakes have sharp initial bite", "Higher insurance renewal premiums"],
        "maintenance_yr": "₹7,000 - ₹9,500",
        "retention_pct": 0.78,
    },
    "baleno": {
        "pros": ["Extremely frugal 18-20 kmpl fuel economy", "Spacious cabin with wide rear bench", "Cheapest spare parts in segment"],
        "cons": ["Lightweight build quality", "Steering does not self-center eagerly at low speeds", "Thin paint finish"],
        "maintenance_yr": "₹4,000 - ₹5,500",
        "retention_pct": 0.78,
    },
    "ecosport": {
        "pros": ["Heavy tank-like body integrity and solid doors", "Punchy performance with direct steering feel", "High 200mm ground clearance"],
        "cons": ["Stiff low-speed suspension", "Tight rear legroom", "Ford service is independent garage reliant"],
        "maintenance_yr": "₹6,500 - ₹8,500",
        "retention_pct": 0.70,
    },
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "origin": "https://www.spinny.com",
    "platform": "desktop",
}


def get_cache_file(city):
    return os.path.expanduser(f"~/.spinny_cheapest_prestige_{city}.json")


def load_seen_ids(cache_file):
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()


def save_seen_ids(cache_file, seen_ids):
    with open(cache_file, "w") as f:
        json.dump(list(seen_ids), f, indent=2)


def notify_mac(title, message):
    try:
        import platform, shutil
        if platform.system() != "Darwin" or not shutil.which("osascript"):
            return
        clean_msg = message.replace('"', '\\"')
        clean_title = title.replace('"', '\\"')
        script = f'display notification "{clean_msg}" with title "{clean_title}" sound name "Glass"'
        subprocess.run(["osascript", "-e", script], capture_output=True)
    except Exception:
        pass


NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "kiran-car-radar")

def send_mobile_push(title, message, click_url=None, topic=NTFY_TOPIC):
    try:
        headers = {
            "Title": title,
            "Tags": "car,fire",
            "Priority": "high"
        }
        if click_url:
            headers["Click"] = click_url
        res = requests.post(
            f"https://ntfy.sh/{topic}",
            data=message.encode("utf-8"),
            headers=headers,
            timeout=8
        )
        if res.status_code == 200:
            print(f"[{datetime.now()}] Mobile push dispatched to ntfy.sh/{topic}")
    except Exception as e:
        print(f"[{datetime.now()}] Push notification error: {e}", file=sys.stderr)


def is_good_deal(car):
    if is_excluded_car(car):
        return False
    price = car.get("price", 9999999)
    score = car.get("deal_score", 0)
    km = car.get("mileage", 999999)
    # High conviction: under 4.0L, deal score 80+, km <= 80k
    if price <= 400000 and score >= 80 and km <= 80000:
        return True
    # Great value: under 3.5L, deal score 75+, km <= 90k
    if price <= 350000 and score >= 75 and km <= 90000:
        return True
    # Rare steal: under 4.5L, score 90+, km <= 50k
    if price <= 450000 and score >= 90 and km <= 50000:
        return True
    return False


def record_alerts(new_good_deals):
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    alerts_file = os.path.join(cur_dir, "latest_alerts.json")
    existing_alerts = []
    if os.path.exists(alerts_file):
        try:
            with open(alerts_file, "r") as f:
                existing_alerts = json.load(f)
        except Exception:
            existing_alerts = []

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    new_entries = []
    for d in new_good_deals:
        new_entries.append({
            "id": d.get("id"),
            "timestamp": now_str,
            "platform": d.get("platform", "Spinny"),
            "make": d.get("make"),
            "model": d.get("model"),
            "variant": d.get("variant"),
            "make_year": d.get("make_year"),
            "price": d.get("price"),
            "retail_discount_pct": d.get("retail_discount_pct"),
            "deal_score": d.get("deal_score"),
            "mileage": d.get("mileage"),
            "hub": d.get("hub"),
            "url": d.get("url"),
            "img": d.get("img"),
        })

    seen_ids = set()
    combined = []
    for a in (new_entries + existing_alerts):
        if a.get("id") not in seen_ids:
            seen_ids.add(a.get("id"))
            combined.append(a)

    with open(alerts_file, "w") as f:
        json.dump(combined[:30], f, indent=2)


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

    car_yr = year or 2018
    diff = car_yr - 2024
    yr_mult = max(0.68, min(1.08, 1.0 + (diff * 0.025)))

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

    if "hybrid" in v_clean or "strong hybrid" in full_text:
        v_mult += 0.20
    elif "turbo" in v_clean or "tgdi" in v_clean or "tsi" in v_clean:
        v_mult += 0.10
    if "4x4" in v_clean or "4wd" in v_clean or "awd" in v_clean or "4x4" in full_text:
        v_mult += 0.12

    t_mult = 1.0
    t_lower = (transmission or "").lower()
    if any(a in t_lower for a in ["auto", "amt", "cvt", "dsg", "at", "dct", "tc"]) or any(a in v_clean for a in ["amt", "cvt", "dsg", "at", "dct", "automatic"]):
        t_mult = 1.08

    f_mult = 1.0
    f_lower = (fuel_type or "").lower()
    if "diesel" in f_lower or "diesel" in full_text:
        f_mult = 1.07

    city_mult = CITY_CONFIG.get((city_slug or "bangalore").lower(), {}).get("on_road_mult", 1.0)
    est = base * yr_mult * v_mult * t_mult * f_mult * city_mult
    est = round(est / 10000) * 10000

    p = price or 0
    if est <= p * 1.08:
        age = max(1, 2026 - car_yr)
        est = round((p * max(1.18, 1.0 + (age * 0.05))) / 10000) * 10000

    return est


# Backwards compatibility alias
estimate_original_retail = estimate_bangalore_on_road


def extract_car_image(c):
    wb = c.get("without_bg_image") or {}
    f = wb.get("file") or {}
    raw = f.get("taburl") or f.get("absurl") or f.get("moburl") or f.get("thumburl") or c.get("showcase_image") or c.get("image")
    if raw:
        if raw.startswith("//"):
            return "https:" + raw
        elif raw.startswith("/"):
            return "https://www.spinny.com" + raw
        return raw
    return None


def is_prestige_car(car):
    make = (car.get("make") or "").lower()
    model = (car.get("model") or "").lower()
    variant = (car.get("variant") or "").lower()
    full_name = f"{make} {model} {variant}".strip()

    if any(ex in full_name for ex in EXCLUDE_MODELS):
        return False

    if any(m in full_name for m in PRESTIGE_MODELS):
        return True

    # If it's a recognised quality manufacturer and not a excluded tin can
    reputable_makes = [
        "volkswagen", "honda", "toyota", "skoda", "hyundai", "ford", "tata", "kia", "mahindra",
        "jeep", "renault", "mg", "bmw", "mercedes", "mercedes-benz", "audi", "jaguar", "volvo", "land rover", "mini"
    ]
    return any(rm in make for rm in reputable_makes)


def enrich_cars(cars, city_slug="bangalore"):
    city_cfg = CITY_CONFIG.get((city_slug or "bangalore").lower(), CITY_CONFIG["bangalore"])
    city_name = city_cfg["city_name"]
    cleaned = []
    for c in cars:
        model_name = (c.get("model") or "").lower()
        matched = None
        for k in KNOWLEDGE_BASE:
            if k in model_name:
                matched = KNOWLEDGE_BASE[k]
                break
        if not matched:
            matched = {
                "pros": ["Reliable brand backing with steady resale demand", "Smooth city drivability", "Predictable routine service upkeep"],
                "cons": ["Regular periodic maintenance required"],
                "maintenance_yr": "₹5,500 - ₹7,500",
                "retention_pct": 0.72,
            }

        price = c.get("price", 0)
        km = c.get("mileage", 0)
        year = c.get("make_year", 2012)
        cat = str(c.get("procurement_category", "")).lower()
        cons_cat = str(c.get("consumer_procurement_category", "")).lower()
        is_assured = cat in ["assured", "assured-plus"] or cons_cat in ["assured", "assured-plus"]
        tier = "assured" if is_assured else "auction"

        retention_pct = matched["retention_pct"] if is_assured else round(matched["retention_pct"] * 0.90, 2)
        retention_val = round(price * retention_pct)
        total_loss_2yr = price - retention_val
        monthly_loss = round(total_loss_2yr / 24)

        # Original on-road benchmark calculation
        orig_retail = estimate_bangalore_on_road(
            c.get("make"), c.get("model"), c.get("variant"), year,
            c.get("transmission"), c.get("fuel_type"), price, city_slug=city_slug
        )
        retail_discount_pct = max(5, min(85, round((1.0 - (price / orig_retail)) * 100)))

        rto_info = parse_rto_info(raw_rto=c.get("rto"), city_slug=city_slug, year=year)

        # Objective Deal Quality Scoring (0 - 100)
        score = 45
        if km <= 25000: score += 24
        elif km <= 40000: score += 18
        elif km <= 60000: score += 12
        elif km <= 80000: score += 5
        elif km > 100000: score -= 10

        if year >= 2021: score += 22
        elif year >= 2019: score += 18
        elif year >= 2017: score += 12
        elif year >= 2015: score += 6
        elif year <= 2013: score -= 6

        if is_assured: score += 15

        # Value density bonus (low km relative to age)
        if year >= 2018 and km <= 40000: score += 6

        if rto_info["rto_status"] == "out_of_state":
            score -= 10

        final_score = min(99, max(40, score))
        if final_score >= 80:
            deal_grade = "TOP DEAL"
        elif final_score >= 68:
            deal_grade = "VALUE PICK"
        else:
            deal_grade = "FAIR"

        pros = matched.get("pros", [])
        verdict = pros[0] if pros else "Dependable commuter with accessible service network."

        no_of_owners = c.get("no_of_owners")
        try:
            owners = int(no_of_owners) if no_of_owners is not None and int(no_of_owners) > 0 else 1
        except (ValueError, TypeError):
            owners = 1

        cleaned.append({
            "id": c.get("id"),
            "platform": "Spinny",
            "city": city_name,
            "city_slug": city_slug,
            "make": c.get("make"),
            "model": c.get("model"),
            "variant": c.get("variant"),
            "make_year": year,
            "mileage": km,
            "price": price,
            "orig_retail_price": orig_retail,
            "retail_discount_pct": retail_discount_pct,
            "fuel_type": c.get("fuel_type"),
            "transmission": c.get("transmission"),
            "category": tier,
            "owners": owners,
            "rto_code": rto_info["rto_code"],
            "rto_state": rto_info["rto_state"],
            "rto_location": rto_info["rto_location"],
            "rto_status": rto_info["rto_status"],
            "rto_note": rto_info["rto_note"],
            "hub": c.get("hub") or f"{city_name} Hub",
            "img": extract_car_image(c),
            "url": f"https://www.spinny.com{c.get('permanent_url', '')}",
            "deal_score": final_score,
            "deal_grade": deal_grade,
            "is_top_deal": final_score >= 80,
            "verdict": verdict,
            "analysis": {
                "pros": matched["pros"],
                "cons": matched["cons"],
                "maintenance_yr": matched["maintenance_yr"],
                "retention_pct": retention_pct,
                "est_buyback_2yr": retention_val,
                "total_loss_2yr": total_loss_2yr,
                "monthly_loss": monthly_loss,
            },
        })
    return cleaned


def call_api_anything(site, op, timeout=15, **kwargs):
    """Query an API operation via api-anything over plain HTTP."""
    try:
        cmd = ["npx", "-y", "api-anything", "call", site, op]
        for k, v in kwargs.items():
            if v is not None:
                cmd.append(f"{k}={v}")
        out = subprocess.check_output(cmd, text=True, timeout=timeout)
        res = json.loads(out)
        if res.get("ok"):
            return res.get("data", [])
    except Exception as e:
        print(f"[{datetime.now()}] api-anything {site} {op} fallback: {e}", file=sys.stderr)
    return None

def fetch_cheapest_cars(city="bangalore", max_price=None, max_pages=48):
    session = requests.Session()
    session.headers.update(HEADERS)
    cars = []

    for page in range(1, max_pages + 1):
        params = {
            "city": city,
            "o": "price",
            "page": page,
        }
        if max_price is not None and max_price > 0:
            params["max_price"] = str(max_price)

        page_results = None
        for attempt in range(3):
            try:
                res = session.get(API_URL, params=params, timeout=18)
                res.raise_for_status()
                page_results = res.json().get("results", [])
                break
            except Exception as e:
                if attempt < 2:
                    import time; time.sleep(2)
                else:
                    print(f"[{datetime.now()}] Error on page {page} after 3 attempts: {e}", file=sys.stderr)
        
        if page_results is None or not page_results:
            break
        cars.extend(page_results)

    filtered = []
    for c in cars:
        # Strictly ignore booked, sold, or on-hold vehicles
        if c.get("booked") is True or c.get("sold") is True or c.get("on_hold") is True or c.get("soft_unpublish") is True:
            continue
        price = c.get("price", 0)
        km = c.get("mileage", 0)
        price_ok = True if (max_price is None or max_price <= 0) else (price <= max_price)
        if price_ok and km <= 250000:
            filtered.append(c)

    filtered.sort(key=lambda x: x.get("price", 0))
    return filtered


def fetch_cars24_cars(city_id="4709", max_pages=80, max_price=None):
    url = "https://car-catalog-gateway-in.c24.tech/listing/v1/buy-used-car"
    headers = {
        "Content-Type": "application/json",
        "X_TENANT_ID": "INDIA_CAR_LISTING",
        "SOURCE": "WebApp",
        "x_experiment_id": "f09f1cc0-deca-4583-95cc-e1f55130ad69",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Origin": "https://www.cars24.com",
        "Referer": "https://www.cars24.com/buy-used-cars-bangalore/",
    }
    cars = []
    seen = set()
    search_after = None

    for page in range(1, max_pages + 1):
        payload = {
            "cityId": str(city_id),
            "size": 30,
            "sort": "P",
            "searchFilter": [],
            "filterVersion": 4,
        }
        if search_after:
            payload["searchAfter"] = search_after

        res = None
        for attempt in range(3):
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=12)
                if r.status_code == 200:
                    res = r.json()
                    break
            except Exception:
                import time; time.sleep(1.5)

        if not res:
            break

        items = res.get("content", [])
        if not items:
            break

        for it in items:
            aid = it.get("appointmentId")
            if aid and aid not in seen:
                # Strictly ignore booked, reserved, or unavailable stock
                st = str(it.get("status") or "").upper()
                sub_st = str(it.get("subStatus") or "").upper()
                if st != "AVAILABLE" or (sub_st and sub_st not in ["AVAILABLE", "NONE", "NULL"]):
                    continue
                if it.get("isBooked") is True:
                    continue
                price = it.get("listingPrice", 0)
                km = (it.get("odometer") or {}).get("value", 0)
                price_ok = True if (max_price is None or max_price <= 0) else (price <= max_price)
                if price_ok and km <= 250000:
                    seen.add(aid)
                    cars.append(it)

        page_meta = res.get("page") or {}
        search_after = page_meta.get("searchAfter")
        if not search_after:
            break

    return cars


def enrich_cars24(cars, city_slug="bangalore"):
    city_cfg = CITY_CONFIG.get((city_slug or "bangalore").lower(), CITY_CONFIG["bangalore"])
    city_name = city_cfg["city_name"]
    cleaned = []
    for c in cars:
        make = c.get("make") or ""
        model = c.get("model") or ""
        variant = c.get("variant") or ""
        model_name = f"{make} {model} {variant}".lower()

        matched = None
        for k in KNOWLEDGE_BASE:
            if k in model_name:
                matched = KNOWLEDGE_BASE[k]
                break
        if not matched:
            matched = {
                "pros": ["Reliable brand backing with steady resale demand", "Smooth city drivability", "Predictable routine service upkeep"],
                "cons": ["Regular periodic maintenance required"],
                "maintenance_yr": "₹5,500 - ₹7,500",
                "retention_pct": 0.72,
            }

        price = c.get("listingPrice", 0)
        km = (c.get("odometer") or {}).get("value", 0)
        year = c.get("year", 2018)

        bt = str(c.get("businessTag", {})).lower()
        bt2 = str(c.get("businessTagV2", {})).lower()
        is_assured = "assured" in bt or "owned" in bt2 or "gs" in bt2
        tier = "assured" if is_assured else "market"

        retention_pct = matched["retention_pct"] if is_assured else round(matched["retention_pct"] * 0.90, 2)
        retention_val = round(price * retention_pct)
        total_loss_2yr = price - retention_val
        monthly_loss = round(total_loss_2yr / 24)

        fuel = c.get("fuelType") or "Petrol"
        orig_retail = estimate_bangalore_on_road(
            make, model, variant, year,
            (c.get("transmissionType") or {}).get("value"), fuel, price, city_slug=city_slug
        )
        retail_discount_pct = max(5, min(85, round((1.0 - (price / orig_retail)) * 100)))

        rto_info = parse_rto_info(
            raw_rto=c.get("cityRto"),
            masked_reg=c.get("maskedRegNum"),
            city_slug=city_slug,
            year=year,
        )

        score = 45
        if km <= 25000: score += 24
        elif km <= 40000: score += 18
        elif km <= 60000: score += 12
        elif km <= 80000: score += 5
        elif km > 100000: score -= 10

        if year >= 2021: score += 22
        elif year >= 2019: score += 18
        elif year >= 2017: score += 12
        elif year >= 2015: score += 6
        elif year <= 2013: score -= 6

        if is_assured: score += 15
        if year >= 2018 and km <= 40000: score += 6

        if rto_info["rto_status"] == "out_of_state":
            score -= 10

        final_score = min(99, max(40, score))
        deal_grade = "TOP DEAL" if final_score >= 80 else ("VALUE PICK" if final_score >= 68 else "FAIR")

        pros = matched.get("pros", [])
        verdict = pros[0] if pros else "Dependable commuter with accessible service network."

        d_img = c.get("detailImage") or {}
        l_img = c.get("listingImage") or {}
        candidates = [
            d_img.get("bgRemovedUri"),
            d_img.get("uri"),
            l_img.get("bgRemovedUri"),
            l_img.get("uri")
        ]
        img_url = None
        for cand in candidates:
            if cand and isinstance(cand, str):
                c_clean = cand.strip()
                if "UPCOMING_CAR" in c_clean or "comindia" in c_clean:
                    continue
                if c_clean.startswith("http"):
                    img_url = c_clean
                    break

        ownership = c.get("ownership")
        try:
            owners = int(ownership) if ownership is not None and int(ownership) > 0 else 1
        except (ValueError, TypeError):
            owners = 1

        cleaned.append({
            "id": f"c24_{c.get('appointmentId')}",
            "platform": "Cars24",
            "city": city_name,
            "city_slug": city_slug,
            "make": make,
            "model": model,
            "variant": variant,
            "make_year": year,
            "mileage": km,
            "price": price,
            "orig_retail_price": orig_retail,
            "retail_discount_pct": retail_discount_pct,
            "fuel_type": c.get("fuelType") or "Petrol",
            "transmission": (c.get("transmissionType") or {}).get("value") or "Manual",
            "category": tier,
            "owners": owners,
            "rto_code": rto_info["rto_code"],
            "rto_state": rto_info["rto_state"],
            "rto_location": rto_info["rto_location"],
            "rto_status": rto_info["rto_status"],
            "rto_note": rto_info["rto_note"],
            "hub": (c.get("address") or {}).get("locality") or f"Cars24 {city_name} Hub",
            "img": img_url,
            "url": f"https://www.cars24.com/{c.get('cdpRelativeUrl', '')}",
            "deal_score": final_score,
            "deal_grade": deal_grade,
            "is_top_deal": final_score >= 80,
            "verdict": verdict,
            "analysis": {
                "pros": matched["pros"],
                "cons": matched["cons"],
                "maintenance_yr": matched["maintenance_yr"],
                "retention_pct": retention_pct,
                "est_buyback_2yr": retention_val,
                "total_loss_2yr": total_loss_2yr,
                "monthly_loss": monthly_loss,
            },
        })
    return cleaned


def fetch_truwo_cars(max_price=None):
    # 1. Primary: query via api-anything learned operation (ultra-fast, tier-1 plain HTTP)
    data = call_api_anything("truwo", "listings", timeout=12, **{"--max-chars": "100000"})
    if data and isinstance(data, list) and len(data) > 0:
        filtered = []
        for item in data:
            price = item.get("price") or 0
            price_ok = True if (max_price is None or max_price <= 0) else (price <= max_price)
            if price_ok:
                filtered.append({
                    "name": item.get("name", ""),
                    "truwo_price": price,
                    "listed_price": price,
                    "url": item.get("url", ""),
                    "image": item.get("image", ""),
                    "source_format": "schema_org"
                })
        return filtered

    # 2. Fallback: Direct HTML requests & Next.js RSC parse
    url = "https://www.truwo.ai/listings"
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    html = ""
    try:
        from scrapling.fetchers import Fetcher
        res = Fetcher.get(url, headers=headers, timeout=15)
        html = res.html_content or (res.body.decode("utf-8", errors="ignore") if hasattr(res, "body") else "")
    except Exception:
        pass

    if not html:
        try:
            r = requests.get(url, headers=headers, timeout=15)
            r.raise_for_status()
            html = r.text
        except Exception as e:
            print(f"[{datetime.now()}] Error fetching Truwo listings: {e}", file=sys.stderr)
            return []

    cars = []
    # Try Schema.org ItemList in script tags
    try:
        scripts = re.findall(r'<script type=["\']application/ld\+json["\']>(.*?)</script>', html, re.DOTALL)
        for s in scripts:
            if '"@type":"ItemList"' in s:
                d = json.loads(s)
                for it in d.get("itemListElement", []):
                    item = it.get("item", {})
                    if item:
                        price = (item.get("offers") or {}).get("price", 0)
                        cars.append({
                            "name": item.get("name", ""),
                            "truwo_price": price,
                            "listed_price": price,
                            "url": item.get("url", ""),
                            "image": item.get("image", ""),
                            "source_format": "schema_org"
                        })
                break
    except Exception:
        pass

    # Try Next.js RSC chunks
    if not cars:
        try:
            chunks = re.findall(r'self\.__next_f\.push\(\[1,\s*\"(.*?)\"\]\)', html)
            for c in chunks:
                try:
                    unescaped = c.encode('utf-8').decode('unicode_escape')
                except Exception:
                    unescaped = c
                if '\"items\":[' in unescaped:
                    idx = unescaped.find('\"items\":[') + 8
                    arr, _ = json.JSONDecoder().raw_decode(unescaped[idx:])
                    cars = arr
                    break
        except Exception as e:
            print(f"[{datetime.now()}] Error parsing Truwo listings: {e}", file=sys.stderr)

    filtered = []
    for c in cars:
        if c.get("sold") is True:
            continue
        price = c.get("truwo_price") or c.get("listed_price") or 0
        km = c.get("kms_driven", 0)
        price_ok = True if (max_price is None or max_price <= 0) else (price <= max_price)
        if price_ok and km <= 140000:
            filtered.append(c)

    return filtered


def _fetch_truwo_rto_entry(url):
    """Fetch registration_number, registration_state, registered_place from a Truwo detail page."""
    if not url or "truwo.ai/i/" not in url:
        return {}
    try:
        try:
            from scrapling.fetchers import Fetcher
            res = Fetcher.get(url, timeout=10)
            html = res.body.decode("utf-8", errors="ignore") if hasattr(res, "body") else (res.html_content or "")
        except Exception:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
            html = r.text
        m_num = re.search(r'\\?"registration_number\\?"\s*:\s*\\?"([^"\\]+)', html)
        m_st = re.search(r'\\?"registration_state\\?"\s*:\s*\\?"([^"\\]+)', html)
        m_pl = re.search(r'\\?"registered_place\\?"\s*:\s*\\?"([^"\\]+)', html)
        return {
            "registration_number": m_num.group(1) if m_num else "",
            "registration_state": m_st.group(1) if m_st else "",
            "registered_place": m_pl.group(1) if m_pl else "",
        }
    except Exception:
        return {}


def _attach_truwo_rtos(cars):
    """Attach Truwo RTO metadata using a persistent cache so only new listings are fetched."""
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    cache_path = os.path.join(cur_dir, "truwo_rto_cache.json")
    cache = {}
    if os.path.exists(cache_path):
        try:
            with open(cache_path) as f:
                cache = json.load(f)
        except Exception:
            cache = {}

    urls_to_fetch = []
    for c in cars:
        slug = c.get("slug")
        url = c.get("url") or (f"https://www.truwo.ai/i/{slug}" if slug else "")
        if url and url not in cache:
            urls_to_fetch.append(url)

    if urls_to_fetch:
        with ThreadPoolExecutor(max_workers=10) as ex:
            for url, entry in zip(urls_to_fetch, ex.map(_fetch_truwo_rto_entry, urls_to_fetch)):
                if entry:
                    cache[url] = entry
        try:
            with open(cache_path, "w") as f:
                json.dump(cache, f, indent=2)
        except Exception:
            pass

    for c in cars:
        slug = c.get("slug")
        url = c.get("url") or (f"https://www.truwo.ai/i/{slug}" if slug else "")
        if url and url in cache:
            c["_rto_meta"] = cache[url]


def enrich_truwo(cars, city_slug="bangalore"):
    city_cfg = CITY_CONFIG.get((city_slug or "bangalore").lower(), CITY_CONFIG["bangalore"])
    city_name = city_cfg["city_name"]
    _attach_truwo_rtos(cars)
    cleaned = []
    for c in cars:
        make = c.get("make") or ""
        model = c.get("model") or ""
        variant = c.get("variant") or ""
        year = c.get("year", 2020)

        # Parse schema_org title if make not separated
        raw_name = c.get("name") or ""
        if not make and raw_name:
            parts = raw_name.split(" ")
            if parts and parts[0].isdigit() and len(parts[0]) == 4:
                year = int(parts[0])
                make = parts[1] if len(parts) > 1 else ""
                model = parts[2] if len(parts) > 2 else ""
                variant = " ".join(parts[3:]) if len(parts) > 3 else ""

        model_name = f"{make} {model} {variant}".lower()

        matched = None
        for k in KNOWLEDGE_BASE:
            if k in model_name:
                matched = KNOWLEDGE_BASE[k]
                break
        if not matched:
            matched = {
                "pros": ["Direct owner vehicle verified by 200+ point inspection", "Zero dealer margin or hidden inventory markups", "Clear title and RTO transfer assistance"],
                "cons": ["Direct owner test drive scheduling required"],
                "maintenance_yr": "₹6,000 - ₹8,500",
                "retention_pct": 0.73,
            }

        price = c.get("truwo_price") or c.get("listed_price") or 0
        km = c.get("kms_driven", 0)
        dealer_p = c.get("dealer_price") or 0

        is_assured = c.get("verified", True)
        tier = "verified" if is_assured else "owner"

        retention_pct = matched["retention_pct"]
        retention_val = round(price * retention_pct)
        total_loss_2yr = price - retention_val
        monthly_loss = round(total_loss_2yr / 24)

        # Transmission inference if not provided
        raw_trans = c.get("transmission")
        if not raw_trans:
            is_auto = any(k in model_name for k in [" at", "amt", "cvt", "auto", "ivt", "dct"])
            transmission = "Automatic" if is_auto else "Manual"
        else:
            transmission = raw_trans.capitalize()

        raw_fuel = c.get("fuel_type")
        if not raw_fuel:
            if "diesel" in model_name: fuel = "Diesel"
            elif "cng" in model_name: fuel = "CNG"
            elif "electric" in model_name or " ev" in model_name: fuel = "Electric"
            else: fuel = "Petrol"
        else:
            fuel = raw_fuel.capitalize()

        orig_retail = estimate_bangalore_on_road(
            make, model, variant, year, transmission, fuel, price, city_slug=city_slug
        )
        retail_discount_pct = max(5, min(85, round((1.0 - (price / orig_retail)) * 100)))

        rto_meta = c.get("_rto_meta") or {}
        rto_info = parse_rto_info(
            raw_rto=rto_meta.get("registration_number"),
            city_slug=city_slug,
            year=year,
            registered_place=rto_meta.get("registered_place"),
            registration_state=rto_meta.get("registration_state"),
        )

        # Deal score calculation
        score = 48  # Direct owner verified baseline
        if km <= 25000: score += 24
        elif km <= 40000: score += 18
        elif km <= 60000: score += 12
        elif km <= 80000: score += 5
        elif km > 100000: score -= 10

        if year >= 2021: score += 22
        elif year >= 2019: score += 18
        elif year >= 2017: score += 12
        elif year >= 2015: score += 6
        elif year <= 2013: score -= 6

        if is_assured: score += 15
        if year >= 2018 and km <= 40000: score += 6

        # Value bonus if benchmarked below dealer price
        if dealer_p > price and (dealer_p - price) >= 50000:
            score += 4

        if rto_info["rto_status"] == "out_of_state":
            score -= 10

        final_score = min(99, max(40, score))
        deal_grade = "TOP DEAL" if final_score >= 80 else ("VALUE PICK" if final_score >= 68 else "FAIR")

        pros = matched.get("pros", [])
        verdict = pros[0] if pros else "Inspected direct-owner vehicle benchmarked below dealer price."

        locality = c.get("locality") or c.get("area") or city_name
        hub = f"{locality}, {city_name}" if city_name.lower() not in locality.lower() else locality

        img_url = c.get("hero_photo") or c.get("image")
        slug = c.get("slug")
        url = c.get("url") or (f"https://www.truwo.ai/i/{slug}" if slug else "https://www.truwo.ai/listings")
        cid = c.get("id") or (url.rstrip("/").split("/")[-1] if url else slug)

        cleaned.append({
            "id": f"truwo_{cid}",
            "platform": "Truwo",
            "city": city_name,
            "city_slug": city_slug,
            "make": make,
            "model": model,
            "variant": variant,
            "make_year": year,
            "mileage": km,
            "price": price,
            "dealer_benchmark_price": dealer_p,
            "orig_retail_price": orig_retail,
            "retail_discount_pct": retail_discount_pct,
            "fuel_type": fuel,
            "transmission": transmission,
            "category": tier,
            "owners": 1,
            "rto_code": rto_info["rto_code"],
            "rto_state": rto_info["rto_state"],
            "rto_location": rto_info["rto_location"],
            "rto_status": rto_info["rto_status"],
            "rto_note": rto_info["rto_note"],
            "hub": hub,
            "img": img_url,
            "url": url,
            "deal_score": final_score,
            "deal_grade": deal_grade,
            "is_top_deal": final_score >= 80,
            "verdict": verdict,
            "analysis": {
                "pros": matched["pros"],
                "cons": matched["cons"],
                "maintenance_yr": matched["maintenance_yr"],
                "retention_pct": retention_pct,
                "est_buyback_2yr": retention_val,
                "total_loss_2yr": total_loss_2yr,
                "monthly_loss": monthly_loss,
            },
        })
    return cleaned

def fetch_olx_cars(max_pages=15, max_price=None, make=None, location_id="4058803", default_city="Bangalore"):
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
    }
    cars = []
    seen_ids = set()
    price_param = f"&price_max={max_price}&price_min=50000" if (max_price and max_price > 0) else ""
    make_param = f"&make={make}" if make else ""

    try:
        from scrapling.fetchers import Fetcher
    except ImportError:
        Fetcher = None

    for page in range(max_pages):
        url = f"https://www.olx.in/api/relevance/v4/search?category=84&facet_limit=1000&location={location_id}&location_facet_limit=40&platform=web-desktop&pttEnabled=true&relaxedFilters=true&size=40&user=anonymous&lang=en-IN&page={page}{price_param}{make_param}"
        try:
            if Fetcher:
                res = Fetcher.get(url, headers=headers, timeout=15)
                if res.status != 200:
                    break
                body = res.body.decode("utf-8", errors="ignore")
            else:
                r = requests.get(url, headers=headers, timeout=15)
                if r.status_code != 200:
                    break
                body = r.text

            data = json.loads(body)
            items = data.get("data", [])
            if not items:
                break

            for it in items:
                ad_id = str(it.get("id") or "")
                if not ad_id or ad_id in seen_ids:
                    continue
                seen_ids.add(ad_id)

                status = str(it.get("status", {}).get("status") or it.get("status") or "").lower()
                if status in ["deleted", "expired", "inactive"]:
                    continue

                raw_price = it.get("price", {}).get("value", {}).get("raw", 0)
                if raw_price <= 0:
                    continue
                if max_price and max_price > 0 and raw_price > max_price:
                    continue

                params = {}
                for p in it.get("parameters", []):
                    k = p.get("key")
                    v = p.get("value_name") or p.get("formatted_value") or p.get("value")
                    if k and v:
                        params[k] = v

                loc = it.get("locations_resolved") or {}
                subloc = loc.get("SUBLOCALITY_LEVEL_1_name") or loc.get("ADMIN_LEVEL_3_name") or default_city

                imgs = [img.get("url") for img in it.get("images", []) if img.get("url")]
                hero_img = imgs[0] if imgs else ""
                if hero_img and not hero_img.endswith(";s=780x0;q=80"):
                    hero_img = f"{hero_img};s=780x0;q=80"

                cars.append({
                    "id": ad_id,
                    "title": it.get("title", ""),
                    "description": it.get("description", ""),
                    "price": float(raw_price),
                    "params": params,
                    "sublocality": subloc,
                    "hero_img": hero_img,
                    "ad_url": f"https://www.olx.in/item/iid-{ad_id}",
                    "user_type": it.get("user_type", ""),
                    "is_business": it.get("is_business", False),
                })
        except Exception as e:
            print(f"[{datetime.now()}] Error fetching OLX page {page}: {e}", file=sys.stderr)
            break

    return cars


def enrich_olx(cars, city_slug="bangalore"):
    city_cfg = CITY_CONFIG.get((city_slug or "bangalore").lower(), CITY_CONFIG["bangalore"])
    city_name = city_cfg["city_name"]
    cleaned = []
    for c in cars:
        params = c.get("params", {})
        make = params.get("make") or ""
        model = params.get("model") or ""
        variant = params.get("variant") or ""

        raw_title = c.get("title") or ""
        if not make and raw_title:
            parts = raw_title.split(" ")
            make = parts[0] if parts else "Other"
            model = parts[1] if len(parts) > 1 else ""
            variant = " ".join(parts[2:]) if len(parts) > 2 else ""

        try:
            year = int(params.get("year") or 2017)
        except Exception:
            year = 2017

        try:
            km = int(re.sub(r"[^\d]", "", str(params.get("mileage") or "50000")))
        except Exception:
            km = 50000

        fuel = (params.get("petrol") or "Petrol").capitalize()
        transmission = (params.get("transmission") or "Manual").capitalize()
        is_business = c.get("is_business", False)
        owner = str(params.get("first_owner") or "")
        owner_raw = str(params.get("first_owner") or params.get("owner") or "").lower()
        if any(x in owner_raw for x in ["1", "first"]):
            owners = 1
        elif any(x in owner_raw for x in ["2", "second"]):
            owners = 2
        elif any(x in owner_raw for x in ["3", "third"]):
            owners = 3
        elif any(x in owner_raw for x in ["4", "fourth", "4+"]):
            owners = 4
        else:
            owners = 1 if not is_business else 2

        model_name = f"{make} {model} {variant}".lower()

        matched = None
        for k in KNOWLEDGE_BASE:
            if k in model_name:
                matched = KNOWLEDGE_BASE[k]
                break
        if not matched:
            matched = {
                "pros": [f"Direct seller listing with zero platform surcharge", f"Real-world negotiation margin in {city_name} local market", "Complete maintenance and service history reviewable with owner"],
                "cons": ["Direct buyer-seller diligence and RTO name transfer verification recommended"],
                "maintenance_yr": "₹6,000 - ₹9,000",
                "retention_pct": 0.68,
            }

        price = c.get("price") or 0
        if price <= 0:
            continue

        retention_pct = matched["retention_pct"]
        retention_val = round(price * retention_pct)
        total_loss_2yr = price - retention_val
        monthly_loss = round(total_loss_2yr / 24)

        orig_retail = estimate_bangalore_on_road(
            make, model, variant, year, transmission, fuel, price, city_slug=city_slug
        )
        retail_discount_pct = max(5, min(85, round((1.0 - (price / orig_retail)) * 100)))

        rto_info = parse_rto_info(
            fallback_text=f"{c.get('title', '')} {c.get('description', '')}",
            city_slug=city_slug,
            year=year,
        )

        score = 44
        if km <= 25000: score += 24
        elif km <= 40000: score += 18
        elif km <= 60000: score += 12
        elif km <= 80000: score += 5
        elif km > 100000: score -= 10

        if year >= 2021: score += 22
        elif year >= 2019: score += 18
        elif year >= 2017: score += 12
        elif year >= 2015: score += 6
        elif year <= 2012: score -= 8

        if owner in ["1st", "1", "First"]: score += 6
        if not is_business: score += 5
        if year >= 2018 and km <= 40000: score += 5

        if rto_info["rto_status"] == "out_of_state":
            score -= 10

        final_score = min(99, max(40, score))
        deal_grade = "TOP DEAL" if final_score >= 80 else ("VALUE PICK" if final_score >= 68 else "FAIR")

        breakdown = [
            {"pillar": "Base Inventory Baseline", "detail": f"Direct {city_name} classified listing", "pts": "+40 pts", "type": "base"}
        ]
        if km <= 35000:
            breakdown.append({"pillar": "Odometer & Engine Wear", "detail": f"Low mileage ({km//1000}k km) · well below market wear", "pts": "+18 pts", "type": "pos"})
        elif km <= 65000:
            breakdown.append({"pillar": "Odometer & Engine Wear", "detail": f"Average wear ({km//1000}k km) · typical city usage", "pts": "+10 pts", "type": "pos"})
        elif km > 90000:
            breakdown.append({"pillar": "Odometer & Engine Wear", "detail": f"High odometer ({km//1000}k km) · assess engine mounts", "pts": "-8 pts", "type": "neg"})

        if year >= 2019:
            breakdown.append({"pillar": "Vehicle Age & Generation", "detail": f"Recent {year} generation · low age wear", "pts": "+18 pts", "type": "pos"})
        elif year >= 2015:
            breakdown.append({"pillar": "Vehicle Age & Generation", "detail": f"Mature {year} vehicle · reliable mechanical platform", "pts": "+10 pts", "type": "pos"})
        else:
            breakdown.append({"pillar": "Vehicle Age & Generation", "detail": f"{year} model · age-related maintenance cycle", "pts": "-6 pts", "type": "neg"})

        if retail_discount_pct >= 30:
            breakdown.append({"pillar": "Depreciation Arbitrage", "detail": f"Direct seller savings · {retail_discount_pct}% off original MSRP", "pts": "+10 pts", "type": "pos"})

        if owner in ["1st", "1", "First"]:
            breakdown.append({"pillar": "Ownership History", "detail": "1st owner vehicle · clear title provenance", "pts": "+6 pts", "type": "pos"})

        if not is_business:
            breakdown.append({"pillar": "Direct Seller Liquidity", "detail": "Private seller deal · zero dealership inventory markup", "pts": "+5 pts", "type": "pos"})

        if rto_info["rto_status"] == "out_of_state":
            breakdown.append({"pillar": "Out-of-State RTO Risk", "detail": f"{rto_info['rto_code']} ({rto_info['rto_state']}) — Form 28 NOC & local tax risk", "pts": "-10 pts", "type": "neg"})

        rationale_reasons = []
        if km <= 35000: rationale_reasons.append("low odometer wear")
        if year >= 2019: rationale_reasons.append("recent generation")
        if retail_discount_pct >= 30: rationale_reasons.append("strong depreciation arbitrage")
        if not is_business: rationale_reasons.append("private seller value pricing")
        score_rationale = f"Rated {final_score}/100 primarily driven by " + (", ".join(rationale_reasons) if rationale_reasons else f"{city_name} market pricing and mechanical baseline") + "."

        pros = matched.get("pros", [])
        verdict = pros[0] if pros else "Direct private seller listing with high price arbitrage."

        subloc = c.get("sublocality") or city_name
        hub = f"{subloc}, {city_name}" if city_name.lower() not in subloc.lower() else subloc

        cleaned.append({
            "id": f"olx_{c['id']}",
            "platform": "OLX",
            "city": city_name,
            "city_slug": city_slug,
            "make": make,
            "model": model,
            "variant": variant,
            "make_year": year,
            "mileage": km,
            "price": price,
            "orig_retail_price": orig_retail,
            "retail_discount_pct": retail_discount_pct,
            "fuel_type": fuel,
            "transmission": transmission,
            "category": "direct_owner" if not is_business else "dealer",
            "owners": owners,
            "rto_code": rto_info["rto_code"],
            "rto_state": rto_info["rto_state"],
            "rto_location": rto_info["rto_location"],
            "rto_status": rto_info["rto_status"],
            "rto_note": rto_info["rto_note"],
            "hub": hub,
            "img": c.get("hero_img") or "",
            "url": c.get("ad_url") or f"https://www.olx.in/item/iid-{c['id']}",
            "deal_score": final_score,
            "deal_grade": deal_grade,
            "is_top_deal": final_score >= 80,
            "verdict": verdict,
            "analysis": {
                "pros": matched["pros"],
                "cons": matched["cons"],
                "maintenance_yr": matched["maintenance_yr"],
                "retention_pct": retention_pct,
                "est_buyback_2yr": retention_val,
                "total_loss_2yr": total_loss_2yr,
                "monthly_loss": monthly_loss,
            },
            "score_breakdown": breakdown,
            "score_rationale": score_rationale,
        })
    return cleaned


def update_deals_html(cleaned_cars):
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(cur_dir, "clean_bangalore_cars.json")

    # Safety check: avoid clobbering large inventory on partial network aborts
    if os.path.exists(json_path) and len(cleaned_cars) < 150:
        try:
            with open(json_path) as fp:
                old = json.load(fp)
            if len(old) > len(cleaned_cars) * 2:
                print(f"[{datetime.now()}] Warning: Fetched {len(cleaned_cars)} cars but existing file has {len(old)}. Skipping overwrite to prevent truncation.", file=sys.stderr)
                return
        except Exception:
            pass

    with open(json_path, "w") as f:
        json.dump(cleaned_cars, f, indent=2)

    try:
        with open("/tmp/clean_bangalore_cars.json", "w") as f:
            json.dump(cleaned_cars, f, indent=2)
    except Exception:
        pass

    script_path = os.path.join(cur_dir, "build_ui.py")
    if os.path.exists(script_path):
        subprocess.run([sys.executable, script_path], capture_output=True)


def run_city_scrape(city_slug, max_price=None):
    cfg = CITY_CONFIG.get(city_slug, CITY_CONFIG["bangalore"])
    city_name = cfg["city_name"]

    print(f"[{datetime.now()}] Fetching {city_name} cars from Spinny API...")
    spinny_matching = fetch_cheapest_cars(city=cfg["spinny_city"], max_price=max_price)
    cleaned_spinny = enrich_cars(spinny_matching, city_slug=city_slug)
    print(f"[{datetime.now()}] Fetched {len(cleaned_spinny)} Spinny {city_name} cars.")

    print(f"[{datetime.now()}] Fetching {city_name} cars from Cars24 API...")
    cars24_raw = fetch_cars24_cars(city_id=cfg["cars24_id"], max_pages=75, max_price=max_price)
    cleaned_cars24 = enrich_cars24(cars24_raw, city_slug=city_slug)
    print(f"[{datetime.now()}] Fetched {len(cleaned_cars24)} Cars24 {city_name} cars.")

    cleaned_truwo = []
    if cfg.get("has_truwo"):
        print(f"[{datetime.now()}] Fetching {city_name} cars from Truwo (Direct Owner Verified)...")
        truwo_raw = fetch_truwo_cars(max_price=max_price)
        cleaned_truwo = enrich_truwo(truwo_raw, city_slug=city_slug)
        print(f"[{datetime.now()}] Fetched {len(cleaned_truwo)} Truwo {city_name} cars.")

    print(f"[{datetime.now()}] Fetching {city_name} cars from OLX API (Direct Seller Classifieds)...")
    olx_raw = fetch_olx_cars(max_pages=12, max_price=max_price, location_id=cfg["olx_loc"], default_city=city_name)
    cleaned_olx = enrich_olx(olx_raw, city_slug=city_slug)
    print(f"[{datetime.now()}] Fetched {len(cleaned_olx)} OLX {city_name} cars.")

    print(f"[{datetime.now()}] Fetching {city_name} BMW inventory from OLX API...")
    olx_bmw_raw = fetch_olx_cars(max_pages=3, make="bmw", location_id=cfg["olx_loc"], default_city=city_name)
    cleaned_olx_bmw = enrich_olx(olx_bmw_raw, city_slug=city_slug)
    print(f"[{datetime.now()}] Fetched {len(cleaned_olx_bmw)} targeted BMW cars from OLX ({city_name}).")

    olx_dedup_map = {}
    for c in (cleaned_olx + cleaned_olx_bmw):
        olx_dedup_map[c.get("id")] = c
    total_olx = list(olx_dedup_map.values())

    city_cars = cleaned_spinny + cleaned_cars24 + cleaned_truwo + total_olx
    return city_cars, len(cleaned_spinny), len(cleaned_cars24), len(cleaned_truwo), len(total_olx)


def run_monitor(city="all", max_price=None):
    target_cities = ["bangalore", "hyderabad"] if city == "all" else [city.lower()]
    cache_file = get_cache_file(city)
    seen_ids = load_seen_ids(cache_file)
    is_initial_run = len(seen_ids) == 0

    combined_map = {}
    totals = {"spinny": 0, "cars24": 0, "truwo": 0, "olx": 0}
    for c_slug in target_cities:
        city_cars, s_cnt, c24_cnt, t_cnt, o_cnt = run_city_scrape(c_slug, max_price=max_price)
        totals["spinny"] += s_cnt
        totals["cars24"] += c24_cnt
        totals["truwo"] += t_cnt
        totals["olx"] += o_cnt
        for car in city_cars:
            combined_map[str(car.get("id"))] = car

    combined_cars = list(combined_map.values())
    combined_cars.sort(key=lambda x: x.get("deal_score", 0), reverse=True)

    new_cars = []
    for car in combined_cars:
        car_id = car.get("id")
        if car_id not in seen_ids:
            new_cars.append(car)
            seen_ids.add(car_id)

    save_seen_ids(cache_file, seen_ids)

    # Rebuild deals.html with live combined data
    update_deals_html(combined_cars)

    price_label = f"<= ₹{max_price//100000}L" if (max_price and max_price > 0) else "All Budgets"
    city_label = "Bangalore & Hyderabad" if city == "all" else city.title()
    print(f"[{datetime.now()}] === {city_label} Combined Deals Screener ({price_label}) — Found {len(combined_cars)} Cars ({totals['spinny']} Spinny + {totals['cars24']} Cars24 + {totals['truwo']} Truwo + {totals['olx']} OLX) ===")
    for idx, car in enumerate(combined_cars[:5], 1):
        title = f"{car.get('make_year')} {car.get('make')} {car.get('model')} {car.get('variant')}"
        price = f"₹{int(car.get('price', 0)):,}"
        km = f"{car.get('mileage', 0):,} km"
        rto = car.get('rto_code') or 'Check RC'
        c_city = car.get('city', 'Bangalore')
        url = car.get('url', '')
        print(f"{idx}. [{c_city} · {rto}] {title} | {price} | {km}\n   {url}")

    good_deals = [c for c in new_cars if is_good_deal(c)]
    if good_deals:
        record_alerts(good_deals)
        for d in good_deals[:3]:
            title = f"{d.get('make_year')} {d.get('make')} {d.get('model')} {d.get('variant') or ''}".strip()
            price_l = f"₹{d.get('price')/100000:.2f}L"
            km_k = f"{d.get('mileage')//1000}k km"
            plat = d.get('platform', 'Spinny')
            c_city = d.get('city', 'Bangalore')
            score = d.get('deal_score', 0)
            url = d.get('url', '')
            notify_mac(f"Top {c_city} {plat} Deal!", f"{title} for {price_l} ({km_k}, Score {score})")
            send_mobile_push(f"Top {c_city} Deal: {title}", f"{price_l} · {km_k} · Score {score}/100 ({plat})", click_url=url)
        print(f"[{datetime.now()}] Alert & mobile push dispatched for {len(good_deals)} high-conviction deal(s).")
    elif not is_initial_run:
        print(f"[{datetime.now()}] Inventory refreshed. No new qualifying top deals (< ₹4L, Score 80+).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bangalore & Hyderabad Used Car Deals Screener & Monitor")
    parser.add_argument("--city", default="all", help="Target city: bangalore, hyderabad, or all")
    parser.add_argument("--max-price", type=int, default=0, help="Max budget threshold (0 for unlimited)")
    parser.add_argument("--test-notify", action="store_true", help="Dispatch a test macOS notification")
    parser.add_argument("--test-push", action="store_true", help="Dispatch a test mobile push notification via ntfy")
    args = parser.parse_args()

    if args.test_notify or args.test_push:
        notify_mac("Top Deal Alert (Test)!", "2021 VW Polo TSI for ₹4.85L (Score 98, 22k km)")
        send_mobile_push("Top Deal (Test): 2021 VW Polo TSI", "₹4.85L · 22k km · Score 98/100 on Spinny", click_url="https://kiranpuli.github.io/bangalore-car-radar/")
        print(f"[{datetime.now()}] Test desktop banner and mobile push notification dispatched to ntfy.sh/{NTFY_TOPIC}.")
        sys.exit(0)
        sys.exit(0)

    max_p = None if args.max_price <= 0 else args.max_price
    run_monitor(city=args.city, max_price=max_p)
