#!/usr/bin/env python3
"""Shared RTO classification, state decoding, and out-of-state compliance rules for Bangalore & Hyderabad."""

import re

STATE_NAMES = {
    "KA": "Karnataka",
    "TS": "Telangana",
    "TG": "Telangana",
    "AP": "Andhra Pradesh",
    "MH": "Maharashtra",
    "DL": "Delhi",
    "HR": "Haryana",
    "TN": "Tamil Nadu",
    "KL": "Kerala",
    "OD": "Odisha",
    "OR": "Odisha",
    "UP": "Uttar Pradesh",
    "GJ": "Gujarat",
    "RJ": "Rajasthan",
    "WB": "West Bengal",
    "PB": "Punjab",
    "CH": "Chandigarh",
    "MP": "Madhya Pradesh",
    "GA": "Goa",
    "JH": "Jharkhand",
    "UK": "Uttarakhand",
    "UA": "Uttarakhand",
    "CG": "Chhattisgarh",
    "BR": "Bihar",
    "AS": "Assam",
    "HP": "Himachal Pradesh",
    "JK": "Jammu & Kashmir",
    "PY": "Puducherry",
    "TR": "Tripura",
    "MN": "Manipur",
    "ML": "Meghalaya",
    "NL": "Nagaland",
    "AR": "Arunachal Pradesh",
    "MZ": "Mizoram",
    "SK": "Sikkim",
    "DD": "Daman & Diu",
    "DN": "Dadra & Nagar Haveli",
    "AN": "Andaman & Nicobar",
    "LA": "Ladakh",
    "BH": "Bharat Series (All-India)",
}

RTO_OFFICE_MAP = {
    # Bangalore & nearby Karnataka RTOs
    "KA01": "Koramangala (Bengaluru Central)",
    "KA02": "Rajajinagar (Bengaluru West)",
    "KA03": "Indiranagar (Bengaluru East)",
    "KA04": "Yeshwanthpur (Bengaluru North)",
    "KA05": "Jayanagar (Bengaluru South)",
    "KA06": "Tumakuru",
    "KA09": "Mysuru West",
    "KA11": "Mandya",
    "KA19": "Mangaluru",
    "KA20": "Udupi",
    "KA25": "Dharwad",
    "KA40": "Chikkaballapur",
    "KA41": "Kengeri / Rajarajeshwari Nagar",
    "KA42": "Ramanagara",
    "KA43": "Devanahalli (Bengaluru Rural)",
    "KA50": "Yelahanka (Bengaluru North)",
    "KA51": "Electronic City (Bengaluru South)",
    "KA52": "Nelamangala",
    "KA53": "KR Puram (Bengaluru East)",
    "KA55": "Mysuru East",
    "KA57": "Shantinagar (Bengaluru)",
    "KA59": "Chandapura / Anekal",
    # Hyderabad & Telangana RTOs (TS and new TG series)
    "TS07": "Kondapur / Ranga Reddy",
    "TS08": "Medchal / Malkajgiri",
    "TS09": "Khairatabad (Hyderabad Central)",
    "TS10": "Secunderabad (Hyderabad North)",
    "TS11": "Malakpet (Hyderabad East)",
    "TS12": "Tolichowki / Kishanbagh (South)",
    "TS13": "Uppal (Medchal East)",
    "TS15": "Sangareddy",
    "TS16": "Nizamabad",
    "TS01": "Adilabad",
    "TS02": "Karimnagar",
    "TS03": "Warangal",
    "TS04": "Khammam",
    "TS05": "Nalgonda",
    "TS06": "Mahabubnagar",
    "TG07": "Kondapur / Ranga Reddy",
    "TG08": "Medchal / Malkajgiri",
    "TG09": "Khairatabad (Hyderabad Central)",
    "TG10": "Secunderabad (Hyderabad North)",
    "TG11": "Malakpet (Hyderabad East)",
    "TG12": "Tolichowki / Kishanbagh (South)",
    "TG13": "Uppal (Medchal East)",
    "TG15": "Sangareddy",
}

# Pre-2014 undivided AP RTO codes corresponding to Telangana districts (exempt from re-tax if registered pre-bifurcation)
LEGACY_TELANGANA_AP_CODES = {
    "AP01", "AP09", "AP10", "AP11", "AP12", "AP13",
    "AP15", "AP20", "AP22", "AP23", "AP24", "AP25",
    "AP28", "AP29", "AP36",
}

_VALID_PREFIXES = sorted(STATE_NAMES.keys(), key=len, reverse=True)
_TEXT_PREFIXES_UPPER = sorted([p for p in STATE_NAMES if p not in ("BH", "OR", "AS")], key=len, reverse=True)
_TEXT_RTO_COMPACT_RE = re.compile(rf"\b({'|'.join(_TEXT_PREFIXES_UPPER)})(\d{{2}})\b", re.I)
_TEXT_RTO_SPACED_RE = re.compile(rf"\b({'|'.join(_TEXT_PREFIXES_UPPER)})[-\s](\d{{1,2}})\b")
_BH_RE = re.compile(r"\b(\d{2}[-\s]?BH|BH[-\s]?SERIES|BH\d{2})\b", re.I)


def extract_rto_from_text(text):
    """Extract normalized RTO prefix+district code (e.g. KA51, TS09, BH) from arbitrary seller text."""
    if not text:
        return ""
    raw = str(text)
    up = raw.upper()
    if _BH_RE.search(up):
        return "BH"
    m = _TEXT_RTO_COMPACT_RE.search(raw)
    if m and 1 <= int(m.group(2)) <= 99:
        return f"{m.group(1).upper()}{m.group(2).zfill(2)}"
    m2 = _TEXT_RTO_SPACED_RE.search(raw)
    if m2 and 1 <= int(m2.group(2)) <= 99:
        return f"{m2.group(1).upper()}{m2.group(2).zfill(2)}"
    return ""


def normalize_rto_code(raw_rto, masked_reg=None):
    """Normalize raw RTO fields such as KA51, KA-5, OD02**1575, 22BH..., TS07."""
    for candidate in (raw_rto, masked_reg):
        if not candidate:
            continue
        s = str(candidate).strip().upper()
        if not s:
            continue
        if s.startswith("BH") or re.match(r"^\d{2}\s*BH\b", s):
            return "BH"
        m = re.match(r"^([A-Z]{2})[-\s]?(\d{1,2})", s)
        if m and m.group(1) in STATE_NAMES:
            return f"{m.group(1)}{m.group(2).zfill(2)}"
        m_prefix = re.match(r"^([A-Z]{2})\*+", s)
        if m_prefix and m_prefix.group(1) in STATE_NAMES:
            return m_prefix.group(1)
    return ""


def parse_rto_info(
    raw_rto=None,
    masked_reg=None,
    city_slug="bangalore",
    year=2020,
    registered_place=None,
    registration_state=None,
    fallback_text=None,
):
    """
    Classify RTO code, origin state, location label, and out-of-state compliance risk.

    Returns dict with:
      rto_code, rto_state, rto_location, rto_status ('local'|'bh'|'out_of_state'|'unknown'), rto_note
    """
    code = normalize_rto_code(raw_rto, masked_reg)
    if not code and fallback_text:
        code = extract_rto_from_text(fallback_text)

    if not code and registration_state:
        reg_st = str(registration_state).strip().upper()
        if reg_st in STATE_NAMES:
            code = reg_st

    prefix = code[:2] if len(code) >= 2 else ""
    rto_state = STATE_NAMES.get(prefix, "")
    if not rto_state and registration_state:
        st_cand = str(registration_state).strip()
        rto_state = STATE_NAMES.get(st_cand.upper(), st_cand.title())

    rto_location = ""
    if registered_place:
        rto_location = re.sub(r"\s+", " ", str(registered_place)).strip().title()
    elif code in RTO_OFFICE_MAP:
        rto_location = f"{RTO_OFFICE_MAP[code]}, {rto_state}" if rto_state else RTO_OFFICE_MAP[code]
    elif rto_state:
        rto_location = rto_state

    city = (city_slug or "bangalore").lower()
    car_yr = int(year or 2020)

    if not code:
        return {
            "rto_code": "",
            "rto_state": "",
            "rto_location": "",
            "rto_status": "unknown",
            "rto_note": "Registration plate not disclosed in listing. Ask seller for the RTO code and verify on Parivahan before paying a deposit.",
        }

    if code == "BH" or prefix == "BH":
        return {
            "rto_code": "BH",
            "rto_state": "Bharat Series (All-India)",
            "rto_location": "All-India BH Registration",
            "rto_status": "bh",
            "rto_note": "BH Series registration is valid nationwide without state re-registration or NOC fees (buyer must meet central/private BH eligibility on transfer).",
        }

    if city == "hyderabad":
        if prefix in ("TS", "TG"):
            return {
                "rto_code": code,
                "rto_state": "Telangana",
                "rto_location": rto_location or f"{code} (Telangana)",
                "rto_status": "local",
                "rto_note": f"Local Telangana ({code}) registration — smooth RC transfer at local RTA with zero inter-state road tax.",
            }
        if prefix == "AP" and code in LEGACY_TELANGANA_AP_CODES and car_yr <= 2014:
            return {
                "rto_code": code,
                "rto_state": "Telangana (Legacy AP)",
                "rto_location": rto_location or f"{code} (Legacy Hyderabad/TS Zone)",
                "rto_status": "local",
                "rto_note": f"Pre-2014 Telangana-zone plate ({code}) — generally exempt from inter-state re-taxation; confirm RC jurisdiction is Telangana RTA on Parivahan.",
            }
        target_tax = "12-18% Telangana Life-Time Road Tax"
        return {
            "rto_code": code,
            "rto_state": rto_state or prefix,
            "rto_location": rto_location or (f"{code} ({rto_state})" if rto_state else code),
            "rto_status": "out_of_state",
            "rto_note": f"Out-of-state vehicle ({code} · {rto_state or prefix}). Driving in Hyderabad long-term requires Form 28 NOC from {rto_state or prefix} and paying {target_tax} within 12 months.",
        }

    # Bangalore / Karnataka rules
    if prefix == "KA":
        return {
            "rto_code": code,
            "rto_state": "Karnataka",
            "rto_location": rto_location or f"{code} (Karnataka)",
            "rto_status": "local",
            "rto_note": f"Local Karnataka ({code}) registration — direct RC transfer at KA RTO without inter-state NOC or road tax repayment.",
        }

    return {
        "rto_code": code,
        "rto_state": rto_state or prefix,
        "rto_location": rto_location or (f"{code} ({rto_state})" if rto_state else code),
        "rto_status": "out_of_state",
        "rto_note": f"Out-of-state vehicle ({code} · {rto_state or prefix}). Keeping it in Bangalore requires Form 28 NOC from {rto_state or prefix} and paying ~14-18% Karnataka Life-Time Road Tax within 12 months.",
    }


LOCATION_ZONES = {
    "bangalore": [
        ("blr_whitefield", "Whitefield / KR Puram", ["whitefield", "kr puram", "shanti niketan", "vr mall", "hoodi", "mahadevapura", "varthur", "marathahalli", "brookefield", "bhoruka", "itpl", "kadugodi", "kundalahalli"]),
        ("blr_ecity", "E-City / HSR / Bellandur", ["electronic city", "hsr", "bellandur", "bommasandra", "sarjapur", "hosur road", "singasandra", "kudlu", "haralur", "chandapura", "bommanahalli", "anekal"]),
        ("blr_central", "Koramangala / Central", ["koramangala", "indiranagar", "mantri", "richmond", "sadashiva", "shivaji", "mg road", "domlur", "ulsoor", "frazer", "benson", "vasanth", "langford", "gandhi nagar", "malleshwaram", "rajamahal", "lavelle", "cunningham", "halasuru", "wilson garden", "shantinagar"]),
        ("blr_north", "Yelahanka / Hebbal", ["yelahanka", "hebbal", "bellahalli", "jakkur", "sahakar", "thanisandra", "kogilu", "devanahalli", "hennur", "kalyan nagar", "hrbr", "horamavu", "vidyaranyapura", "bagalur", "chikkabanavara", "rt nagar", "sanjay nagar", "banaswadi", "kalkere"]),
        ("blr_west", "Yeshwanthpur / West", ["yeshwanthpur", "rajaji", "mysore road", "kengeri", "vijayanagar", "kamakshipalya", "basaveshwara", "peenya", "nagarbhavi", "gt world", "vaishnavi", "mahalakshmi", "rr nagar", "rajarajeshwari", "nandini", "tumkur", "dasarahalli", "heggadahalli", "nelamangala"]),
        ("blr_south", "JP Nagar / South BLR", ["vega mall", "jayanagar", "jp nagar", "banashankari", "btm", "bannerghatta", "arekere", "uttarahalli", "kanakapura", "basavanagudi", "hulimavu", "gottigere", "kumaraswamy", "padmanabhanagar", "begur", "j.p. nagar", "bilekahalli"]),
    ],
    "hyderabad": [
        ("hyd_hitec", "Madhapur / Gachibowli", ["madhapur", "gachibowli", "financial district", "hitec", "kondapur", "ace tech", "nanakramguda", "manikonda", "jubilee hills", "tolichowki", "mehdipatnam", "shaikpet", "raidurg", "film nagar"]),
        ("hyd_west", "Kukatpally / Miyapur", ["kukatpally", "sujana", "miyapur", "nizampet", "bachupally", "chandanagar", "lingampally", "pragathi", "moosapet", "balkampet", "kphb", "hafeezpet", "madinaguda", "chanda nagar", "ameenpur"]),
        ("hyd_north", "Kompally / Medchal", ["kompally", "medchal", "jeedimetla", "alwal", "bowenpally", "suchitra", "quthbullapur", "dundigal", "balanagar", "yapral", "sainikpuri", "ecil", "kapra", "as rao nagar", "neredmet"]),
        ("hyd_central", "Banjara Hills / Central", ["banjara", "gvk", "ameerpet", "begumpet", "somajiguda", "khairatabad", "secunderabad", "himayat", "abids", "kundanbagh", "punjagutta", "panjagutta", "nampally", "tarnaka", "musheerabad", "malkajgiri", "zahra", "venktagiri", "sr nagar", "sanath nagar", "kavadiguda", "kachiguda", "malakpet"]),
        ("hyd_east", "Uppal / Attapur / East", ["uppal", "dsl virtue", "lb nagar", "attapur", "upperpally", "dilsukhnagar", "nagole", "habsiguda", "nacharam", "vanasthalipuram", "shamshabad", "rajendranagar", "kothapet", "boduppal", "amberpet", "chaitanyapuri", "saroornagar", "hayathnagar", "meerkhanpet"]),
    ],
}


def classify_location_zone(hub, city_slug="bangalore"):
    """Classify a listing hub string into a canonical neighborhood zone tuple (zone_id, zone_label)."""
    city = (city_slug or "bangalore").lower()
    text = (hub or "").lower()
    for zone_id, zone_label, keywords in LOCATION_ZONES.get(city, LOCATION_ZONES["bangalore"]):
        if any(kw in text for kw in keywords):
            return zone_id, zone_label
    if city == "hyderabad":
        return "hyd_other", "Other Hyderabad Areas"
    return "blr_other", "Other Bangalore Areas"
