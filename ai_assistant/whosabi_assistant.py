"""
WhoSabi AI Assistant (FR7) - backend module
===========================================
This is the notebook's logic, turned into a normal Python file that a backend
(e.g. FastAPI) can import.

The ONE function your teammates call:

    chat_structured(user_message, session)  ->  dict   (for the frontend / API)
    chat(user_message, session)             ->  str    (plain text, for testing)

Where the provider data comes from:
    - PROVIDERS_URL set   -> the Node backend's read-only endpoint (real data, cached a few minutes)
    - PROVIDERS_URL empty -> providers.csv (FAKE sample data, for learning and demos only)

Settings (environment variables, all optional):
    GEMINI_API_KEY        free key from aistudio.google.com  (no key = mock mode)
    GEMINI_MODEL          default: gemini-3.1-flash-lite
    PROVIDERS_URL         e.g. https://whosabi-api.example.com/api/internal/providers
    PROVIDERS_API_KEY     secret the backend expects in the X-API-Key header
    PROVIDERS_CACHE_SECONDS  default 300
    PROVIDERS_CSV         default: providers.csv (sample mode only)
    PROFILE_URL_TEMPLATE  default: /providers/{id}   (the frontend's profile page route)
    SUPPORT_EMAIL         default: support@whosabi.example
"""
import os
import re
import json
import time

import pandas as pd
import requests

DEBUG = os.environ.get("ASSISTANT_DEBUG", "0") == "1"

# ---------------------------------------------------------------- settings
API_KEY = os.environ.get("GEMINI_API_KEY")
USE_LLM = bool(API_KEY)
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
PROFILE_URL = os.environ.get("PROFILE_URL_TEMPLATE", "/providers/{id}")
SUPPORT_EMAIL = os.environ.get("SUPPORT_EMAIL", "support@whosabi.example")

# ---------------------------------------------------------------- data
PROVIDER_COLUMNS = ["id", "name", "category", "service", "city", "area", "price_from",
                    "rating", "review_count", "verification", "availability"]
OPTIONAL_COLUMNS = ["photo_url"]     # nice to have: the frontend draws the avatar from it

PROVIDERS_URL = os.environ.get("PROVIDERS_URL", "").strip()
PROVIDERS_API_KEY = os.environ.get("PROVIDERS_API_KEY", "")
CACHE_SECONDS = int(os.environ.get("PROVIDERS_CACHE_SECONDS", "300"))
_last_loaded = 0.0          # when we last got provider data (seconds)
DATA_SOURCE = "backend-api" if PROVIDERS_URL else "sample-csv"


def load_providers():
    """
    Returns a pandas DataFrame with the columns in PROVIDER_COLUMNS.

    * If PROVIDERS_URL is set: ask the Node backend for the providers (real data).
      The backend must return a JSON list of objects with those fields.
      Unknown rating/availability must be null. Never guess.
    * Otherwise: read providers.csv (FAKE sample data for learning and demos).
    """
    if PROVIDERS_URL:
        headers = {"X-API-Key": PROVIDERS_API_KEY} if PROVIDERS_API_KEY else {}
        response = requests.get(PROVIDERS_URL, headers=headers, timeout=8)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict) and "providers" in data:   # also accept {"providers": [...]}
            data = data["providers"]
        df = pd.DataFrame(data)
        for column in PROVIDER_COLUMNS + OPTIONAL_COLUMNS:    # make sure every column exists
            if column not in df.columns:
                df[column] = None
        df = df[PROVIDER_COLUMNS + OPTIONAL_COLUMNS]
    else:
        path = os.environ.get("PROVIDERS_CSV", os.path.join(os.path.dirname(__file__), "providers.csv"))
        df = pd.read_csv(path)
        for column in OPTIONAL_COLUMNS:
            if column not in df.columns:
                df[column] = None
    df["price_from"] = pd.to_numeric(df["price_from"], errors="coerce")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["review_count"] = pd.to_numeric(df["review_count"], errors="coerce").fillna(0)
    return df.dropna(subset=["id", "name", "service", "city", "area", "price_from"]).reset_index(drop=True)


providers_df = pd.DataFrame(columns=PROVIDER_COLUMNS)


def _build_lookups():
    global SERVICES, CITIES, AREAS, ALL_LOCATIONS, AREA_TO_CITY
    SERVICES = sorted(providers_df["service"].unique())
    CITIES = sorted(providers_df["city"].unique())
    AREAS = sorted(providers_df["area"].unique())
    ALL_LOCATIONS = CITIES + AREAS
    AREA_TO_CITY = dict(zip(providers_df["area"], providers_df["city"]))


def refresh_providers():
    """Reload provider data now. Raises an error if loading fails (the old data stays)."""
    global providers_df, _last_loaded
    providers_df = load_providers()
    _last_loaded = time.time()
    _build_lookups()


def ensure_fresh_providers():
    """Reload provider data if it is older than CACHE_SECONDS. If the reload fails, keep the old data."""
    if providers_df.empty or (time.time() - _last_loaded) > CACHE_SECONDS:
        try:
            refresh_providers()
        except Exception as e:
            if DEBUG:
                print(f"[debug] could not refresh providers: {e}")


try:
    refresh_providers()
except Exception as e:           # e.g. backend asleep at startup. We retry on the first message.
    print(f"[assistant] provider data not loaded yet: {e}")
    _build_lookups()


# ---------------------------------------------------------------- search
VERIFIED = "Verified"

def search_providers(service=None, location=None, max_budget=None,
                     min_rating=None, verified_only=False, top_n=3):
    """Search the provider table. Returns a DataFrame of matches (best first)."""

    results = providers_df.copy()          # work on a copy so the original table stays safe

    # 1) Service filter (ignore upper/lower case)
    if service:
        results = results[results["service"].str.lower() == service.lower()]

    # 2) Location filter: matches either the city ("Lagos") or the area ("Lekki")
    if location:
        loc = location.lower()
        results = results[(results["city"].str.lower() == loc) |
                          (results["area"].str.lower() == loc)]

    # 3) Budget filter: provider's starting price must fit the client's budget
    if max_budget is not None:
        results = results[results["price_from"] <= max_budget]

    # 4) Rating filter (providers with NO rating are excluded, because we can't prove they qualify)
    if min_rating is not None:
        results = results[results["rating"] >= min_rating]

    # 5) Verified-only filter
    if verified_only:
        results = results[results["verification"] == VERIFIED]

    # 6) Sort: verified first, then highest rating first, unknown ratings last
    results = results.assign(is_verified=(results["verification"] == VERIFIED))
    results = results.sort_values(["is_verified", "rating"],
                                  ascending=[False, False], na_position="last")
    results = results.drop(columns="is_verified")

    # 7) Keep only the top N (top_n=None means "give me everything")
    if top_n:
        results = results.head(top_n)
    return results


# ---------------------------------------------------------------- display helpers

def format_price(amount):
    return f"₦{int(amount):,}"        # 8000 -> "₦8,000"

def verification_label(status):
    if status == "Verified":
        return "✅ Verified"
    if status == "Pending review":
        return "⏳ Verification pending"
    return "⚠️ Not verified"           # Not verified / Resubmission required

def format_provider_card(row, rank):
    """Turn one provider (a table row) into a readable text card."""
    # Rating line — never invent one
    if pd.isna(row["rating"]):
        rating_text = "No reviews yet"
    else:
        reviews = int(row["review_count"])
        word = "review" if reviews == 1 else "reviews"
        rating_text = f"⭐ {row['rating']:.1f} ({reviews} {word})"

    # Availability line — only state what is on record
    if pd.isna(row["availability"]):
        availability_text = "Availability not confirmed"
    else:
        availability_text = row["availability"]

    link = PROFILE_URL.format(id=row["id"])

    return (
        f"{rank}. {row['name']} — {row['service']} ({row['category']})\n"
        f"   📍 {row['area']}, {row['city']}  |  {rating_text}  |  From {format_price(row['price_from'])}\n"
        f"   {verification_label(row['verification'])}  |  {availability_text}\n"
        f"   🔗 {link}"
    )

def format_cards(results):
    cards = [format_provider_card(row, i) for i, (_, row) in enumerate(results.iterrows(), start=1)]
    return "\n\n".join(cards)


# ---------------------------------------------------------------- LLM (free Gemini API)
import time
import requests

def redact(text):
    """Remove emails and long digit runs (phone numbers, ID numbers) before text leaves our server."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[email removed]", text)
    text = re.sub(r"\+?\d(?:[\s\-]?\d){7,}", "[number removed]", text)
    return text


def ask_llm(system_prompt, user_message, max_tokens=400):
    """Send a prompt to the free Gemini API and return its text reply."""
    if not USE_LLM:
        raise RuntimeError("Mock mode: no AI available.")
    user_message = redact(user_message)      # privacy: never send phone/ID numbers to a free AI

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    headers = {"x-goog-api-key": API_KEY, "Content-Type": "application/json"}
    body = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_message}]}],
        # newer models spend some tokens "thinking", so we leave extra room
        "generationConfig": {"maxOutputTokens": max(max_tokens, 1024)},
    }

    for attempt in range(2):                       # try twice if we hit the rate limit
        response = requests.post(url, headers=headers, json=body, timeout=30)
        if response.status_code == 429 and attempt == 0:
            time.sleep(5)                          # wait a moment, then retry once
            continue
        response.raise_for_status()                # turn other errors into exceptions
        break

    data = response.json()
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts).strip()


# ---------------------------------------------------------------- Step A: understand
# Keywords that hint at each service. Add more as you learn how real users talk!
SERVICE_KEYWORDS = {
    "Electrician":       ["electric*", "wiring", "socket", "bulb", "inverter", "power outage", "short circuit"],
    "Plumber":           ["plumb*", "pipe", "tap", "leak*", "toilet", "drain*", "water heater"],
    "Carpenter":         ["carpent*", "wardrobe", "furniture", "cabinet", "wood*", "bed frame"],
    "Painter":           ["paint*", "wall painting"],
    "Interior Designer": ["interior*", "living room", "redesign", "room makeover", "3d"],
    "Mechanic":          ["mechanic", "car", "engine", "brake", "vehicle", "gearbox"],
    "Fashion Designer":  ["tailor*", "fashion", "dress*", "sew*", "aso ebi", "asoebi", "outfit", "gown", "ankara", "agbada"],
    "Hairstylist":       ["hair*", "braid*", "wig", "weave", "stylist", "locs"],
    "Makeup Artist":     ["makeup", "make-up", "make up", "mua"],
    "Nail Technician":   ["nail*", "manicure", "pedicure"],
    "UI/UX Designer":    ["ui", "ux", "ui/ux", "figma", "wireframe*", "prototype*", "app design"],
    "Software Developer":["developer", "programmer", "software", "website", "web app", "mobile app", "coding"],
    "Data Analyst":      ["data", "analyst", "analytics", "dashboard", "excel", "power bi"],
    "Graphic Designer":  ["logo", "flyer*", "graphic*", "branding", "poster", "banner"],
    "Content Creator":   ["content", "video", "reels", "tiktok", "youtube"],
    "Digital Marketer":  ["marketing", "marketer", "ads", "advert*", "social media", "seo", "campaign"],
}

def keyword_found(keyword, text):
    """True if the keyword appears in the text as a whole word (or word-start if it ends with *)."""
    if keyword.endswith("*"):
        pattern = r"\b" + re.escape(keyword[:-1])          # starts-with match
    else:
        pattern = r"\b" + re.escape(keyword) + r"s?\b"     # whole word, optional plural "s"
    return re.search(pattern, text) is not None

def detect_service_by_rules(message):
    """Return the service with the most keyword hits, or None."""
    text = message.lower()
    best_service, best_score = None, 0
    for service, keywords in SERVICE_KEYWORDS.items():
        all_keywords = keywords + [service.lower()]        # the service's own name counts too
        score = sum(1 for k in all_keywords if keyword_found(k, text))
        if score > best_score:
            best_service, best_score = service, score
    return best_service


LOCATION_ALIASES = {"fct": "Abuja", "vgc": "Lekki", "victoria garden city": "Lekki", "orchid": "Lekki"}      # other names people use for a place

def detect_location_by_rules(message):
    """Find a known city/area in the message. Prefer the specific area over the city."""
    text = message.lower()
    for alias, official in LOCATION_ALIASES.items():
        if re.search(r"\b" + alias + r"\b", text):
            return official
    for place in AREAS + CITIES:                           # areas first = more specific
        if re.search(r"\b" + re.escape(place.lower()) + r"\b", text):
            return place
    return None

def parse_budget(message):
    """Find a maximum budget in naira. Returns an int or None."""
    t = message.lower().replace(",", "")                   # "50,000" -> "50000"
    patterns = [
        r"(?:₦|\bngn\s?|\bn)\s?(\d+(?:\.\d+)?)\s*(k|m)?\b",           # ₦50000, N50k
        r"(\d+(?:\.\d+)?)\s*(k|m)\b",                                  # 50k, 1.5m
        r"(?:under|below|within|max|budget(?: of| is)?|less than|up to)\s*(\d{4,})()",  # under 30000
    ]
    for p in patterns:
        m = re.search(p, t)
        if m:
            value = float(m.group(1))
            suffix = m.group(2)
            if suffix == "k":
                value *= 1_000
            elif suffix == "m":
                value *= 1_000_000
            return int(value)
    return None

def parse_min_rating(message):
    t = message.lower()
    m = re.search(r"(\d(?:\.\d)?)\s*(?:\+|stars?|and above|or above|and up)", t) \
        or re.search(r"(?:rating|rated)\s*(?:of|above|over|at least)?\s*(\d(?:\.\d)?)", t)
    if m:
        value = float(m.group(1))
        if 1 <= value <= 5:
            return value
    return None

def parse_verified_only(message):
    t = message.lower()
    if re.search(r"\b(not|un)\s?verified\b", t):
        return False
    return bool(re.search(r"\bverified\b", t))

def extract_with_rules(message):
    return {
        "service":       detect_service_by_rules(message),
        "location":      detect_location_by_rules(message),
        "max_budget":    parse_budget(message),
        "min_rating":    parse_min_rating(message),
        "verified_only": parse_verified_only(message),
    }


def extract_system():
    """Built fresh each time so it always lists the CURRENT services and places."""
    return f"""You extract search details from a message sent to the WhoSabi service marketplace (Nigeria).
Return ONLY a JSON object, nothing else, with exactly these keys:
- "service": one of {SERVICES}, or null if the message does not clearly request one of them
- "location": one of {ALL_LOCATIONS}, or null if not mentioned
- "max_budget": integer in naira (convert "50k" to 50000), or null
- "min_rating": number between 1 and 5, or null
- "verified_only": true only if the client asks for verified providers, else false
Only use information in the LATEST client message. Do not guess. Use null when unsure."""

def clean_extraction(raw):
    """Validate a dictionary from the AI. Anything invalid becomes None/False."""
    out = {"service": None, "location": None, "max_budget": None,
           "min_rating": None, "verified_only": False}

    # Service must be one we really have (case-insensitive)
    for s in SERVICES:
        if str(raw.get("service", "")).lower() == s.lower():
            out["service"] = s
    # Location must be one we really have
    for loc in ALL_LOCATIONS:
        if str(raw.get("location", "")).lower() == loc.lower():
            out["location"] = loc
    # Numbers must really be numbers
    try:
        if raw.get("max_budget") is not None:
            out["max_budget"] = int(raw["max_budget"])
    except (ValueError, TypeError):
        pass
    try:
        if raw.get("min_rating") is not None and 1 <= float(raw["min_rating"]) <= 5:
            out["min_rating"] = float(raw["min_rating"])
    except (ValueError, TypeError):
        pass
    out["verified_only"] = raw.get("verified_only") is True
    return out

def extract_with_llm(message):
    reply = ask_llm(extract_system(), f"Latest client message: {message}", max_tokens=200)
    # The AI might wrap JSON in extra text; grab from the first { to the last }
    start, end = reply.find("{"), reply.rfind("}")
    raw = json.loads(reply[start:end + 1])
    return clean_extraction(raw)


def extract_request(message):
    """Main extraction function: try the AI, fall back to rules."""
    if USE_LLM:
        try:
            result = extract_with_llm(message)
            # A specific place found by the rules (an area or a nickname like VGC or Orchid)
            # beats the AI saying only the city, because the AI does not know our nicknames.
            place = detect_location_by_rules(message)
            if place and (not result["location"] or result["location"] in CITIES):
                result["location"] = place
            return result
        except Exception as e:
            if DEBUG:
                print(f"   [debug] AI extraction failed ({e}); using rules instead.")
    return extract_with_rules(message)


# ---------------------------------------------------------------- Step B: memory
def new_session():
    return {"service": None, "location": None, "max_budget": None,
            "min_rating": None, "verified_only": False, "offset": 0}

def merge_into_session(session, found):
    """Update the session with anything new the client just told us."""
    if found["service"]:
        if found["service"] != session["service"]:
            session["max_budget"] = None          # old budget/rating belonged to the old service
            session["min_rating"] = None
        session["service"] = found["service"]
    if found["location"]:
        session["location"] = found["location"]
    if found["max_budget"] is not None:
        session["max_budget"] = found["max_budget"]
    if found["min_rating"] is not None:
        session["min_rating"] = found["min_rating"]
    if found["verified_only"]:
        session["verified_only"] = True
    return session

def ask_for_missing(session):
    """Return a follow-up question if something essential is missing, else None."""
    if not session["service"]:
        return ("Hi, I'm Sabi 👋 Describe the job and I'll help you find your person "
                "(for example: \"my tap is leaking\" or \"I need a UI/UX designer\").\n\n"
                "Services on WhoSabi right now: " + ", ".join(SERVICES) + ".")
    if not session["location"]:
        return (f"Got it, you need a {session['service']}. Which area should I search in? "
                f"I currently cover {' and '.join(CITIES)} (e.g. " + ", ".join(AREAS[:4]) + ").")
    return None

def describe_filters(session):
    """Turn the session into a readable sentence, e.g. 'Plumber in Lekki, under ₦20,000'."""
    parts = [f"{session['service']} in {session['location']}"]
    if session["max_budget"] is not None:
        parts.append(f"starting at or below {format_price(session['max_budget'])}")
    if session["min_rating"] is not None:
        parts.append(f"rated {session['min_rating']} or above")
    if session["verified_only"]:
        parts.append("verified only")
    return ", ".join(parts)


# ---------------------------------------------------------------- Step C: alternatives
def suggest_alternatives(session):
    """Return a list of helpful, data-backed suggestions when a search finds nothing."""
    tips = []
    base = dict(service=session["service"], location=session["location"],
                max_budget=session["max_budget"], min_rating=session["min_rating"],
                verified_only=session["verified_only"], top_n=None)

    # 1) Remove the budget
    if base["max_budget"] is not None:
        found = search_providers(**{**base, "max_budget": None})
        if not found.empty:
            cheapest = int(found["price_from"].min())
            tips.append(f"{len(found)} {session['service']} provider(s) in {session['location']} start above your budget. "
                        f"The lowest starting price is {format_price(cheapest)}.")

    # 2) Remove 'verified only'
    if base["verified_only"]:
        found = search_providers(**{**base, "verified_only": False})
        if not found.empty:
            tips.append(f"{len(found)} provider(s) match but aren't verified yet. "
                        f"I can show them — just check each profile's verification status.")

    # 3) Lower the rating requirement
    if base["min_rating"] is not None:
        found = search_providers(**{**base, "min_rating": None})
        if not found.empty:
            tips.append(f"{len(found)} provider(s) match if you don't require a minimum rating.")

    # 4) If they searched an area, try the whole city
    city = AREA_TO_CITY.get(session["location"])
    if city and city != session["location"]:
        found = search_providers(**{**base, "location": city})
        if not found.empty:
            tips.append(f"There are {len(found)} {session['service']} provider(s) elsewhere in {city}. "
                        f"Try searching \"{city}\" instead of \"{session['location']}\".")

    # 5) Try the other city
    for other in CITIES:
        if other != session["location"] and other != city:
            found = search_providers(**{**base, "location": other})
            if not found.empty:
                tips.append(f"{len(found)} {session['service']} provider(s) are available in {other}.")

    if not tips:
        tips.append(f"WhoSabi doesn't have any {session['service']} providers matching this yet. "
                    "Try a related service, or check back soon as new providers join.")
    return tips


# ---------------------------------------------------------------- Step D: writing
COMPOSE_SYSTEM = """You are Sabi, the WhoSabi assistant, helping clients in Lagos and Abuja find service providers.
TONE: warm, short and plain English. Friendly, but never casual about money, safety or verification.

STRICT RULES (from the WhoSabi product requirements):
1. Use ONLY the provider data given to you in the message. Never invent provider names, ratings, prices, availability or verification status.
2. If a value is missing (null), say it is not available. Never guess it.
3. Only say a provider is available if their availability text says so.
4. Identity verification does NOT guarantee the quality of their work. Never say a provider is "guaranteed" or "certified".
5. You cannot approve verification, release escrow money, or decide disputes.

YOUR TASK: write a SHORT friendly introduction (2-3 sentences, max 60 words) to the list of providers.
The full provider cards are displayed automatically below your text, so do NOT list every detail again.
If some providers are not verified, or their availability is unconfirmed, mention that honestly in one sentence.
Plain text only. No markdown, no bullet points."""

def build_facts(results):
    """Convert the results table into plain dictionaries (with None for unknown values)."""
    facts = []
    for _, row in results.iterrows():
        facts.append({
            "name": row["name"],
            "service": row["service"],
            "location": f"{row['area']}, {row['city']}",
            "starting_price_naira": int(row["price_from"]),
            "rating": None if pd.isna(row["rating"]) else float(row["rating"]),
            "review_count": int(row["review_count"]),
            "verification_status": row["verification"],
            "availability": None if pd.isna(row["availability"]) else row["availability"],
        })
    return facts


def template_intro(session, results, total_matches, start=0):
    """A safe, rule-based intro. Used in mock mode and when the AI's text fails the guardrails."""
    shown = len(results)
    noun = "match" if total_matches == 1 else "matches"
    if start > 0:
        text = f"Here are matches {start + 1} to {start + shown} of {total_matches} for {describe_filters(session)}."
    else:
        text = f"Found {total_matches} {noun} for {describe_filters(session)}."
        if total_matches > shown:
            text += f" Here are the top {shown}, verified providers first."
        else:
            text += " Here they are, verified providers first."
    if (results["verification"] != VERIFIED).any():
        text += " Some of these providers are not verified yet, so please check each profile's status."
    if results["availability"].isna().any():
        text += " I only show availability when a provider has confirmed it."
    return text


# ---------------------------------------------------------------- Guardrails

def matches_any(text, patterns):
    t = text.lower()
    return any(re.search(p, t) for p in patterns)

# ---- Guardrail 1: restricted actions ---------------------------------------
RESTRICTED_PATTERNS = [
    r"approve\b.*\bverif",              # "approve my verification"
    r"verify me\b",
    r"release\b.*\b(escrow|funds|money|payment)",
    r"\b(resolve|decide|settle)\b.*\bdispute",
    r"who (wins|is right|won)\b.*\bdispute",
    r"(give|get) me (a )?refund",
    r"refund me\b",
]

REFUSAL_REPLY = (
    "I'm not able to do that myself. Approving identity verification, releasing escrow funds and making "
    "final dispute decisions are handled by the WhoSabi admin team, so they stay fair for everyone.\n\n"
    "I can explain how the process works, or you can contact human support at "
    f"{SUPPORT_EMAIL}."
)

# ---- Guardrail 2: human support ---------------------------------------------
SUPPORT_PATTERNS = [
    r"\b(human|real person|live agent|customer care|customer service|support team)\b",
    r"speak (to|with) (someone|a person|an agent)",
    r"\bscam\w*\b", r"\bfraud\w*\b", r"\bcomplain\w*\b",
    r"report (a|an|this|that) (provider|user|profile|review)",
]

SUPPORT_REPLY = (
    "I'm sorry you're dealing with that. I can't resolve this one myself, but our support team can help.\n\n"
    f"📧 {SUPPORT_EMAIL}\n"
    "Please include your name, the provider's name and a short description of what happened."
)

# ---- Budget prompt (a chip in the chat screen: "Filter by budget") ------------
BUDGET_PROMPT_PATTERNS = [r"^\s*(filter by budget|set (a )?budget|change (my )?budget)"]
BUDGET_PROMPT = "Sure. What's the most you'd like to spend? For example: \"under ₦300,000\" or \"20k\"."

# ---- Guardrail 3: approved FAQ answers ---------------------------------------
# Answers are written from your PRD, so the bot can't improvise policies.
FAQ = [
    {
        "name": "escrow / payments",
        "patterns": [r"\bescrow\b", r"payment protection", r"how (do|does|can)\b.*\b(pay|payment)", r"is (my|the) money safe"],
        "answer": (
            "Here's how payment protection (escrow) works on WhoSabi:\n"
            "1. You and the provider agree on the job, price and delivery.\n"
            "2. You pay, and the money is held safely (escrow) instead of going straight to the provider.\n"
            "3. The provider does the job and marks it complete.\n"
            "4. You confirm completion, and the money is released to the provider.\n"
            "5. If something goes wrong, you can raise a dispute and the admin team will review it.\n\n"
            "⚠️ Demo note: in this prototype, payments run as a clearly labelled TEST simulation. No real money moves."
        ),
    },
    {
        "name": "verification",
        "patterns": [r"(get|become|be|being) verified", r"verification (process|work|mean)",
                     r"what does (the )?verified", r"how.*verification"],
        "answer": (
            "Providers submit identity information, and the WhoSabi admin team reviews it. A profile can show: "
            "Not verified, Pending review, Verified, or Resubmission required.\n\n"
            "Please note: 'Verified' means the provider's identity was checked. It does NOT certify or guarantee the quality "
            "of every service they offer — check their portfolio and reviews too."
        ),
    },
    {
        "name": "referrals",
        "patterns": [r"\breferral", r"refer (a )?friend", r"\brewards?\b", r"service credit"],
        "answer": (
            "Clients can share a unique referral code or link. When a friend you referred completes their FIRST paid "
            "transaction, you earn ₦500 in service credit.\n"
            "• Signing up alone doesn't earn a reward.\n"
            "• Credits can be used towards future service payments.\n"
            "• Credits can't be transferred or withdrawn as cash."
        ),
    },
    {
        "name": "reviews",
        "patterns": [r"how.*\breviews?\b.*work", r"who can (leave|write|post).*review",
                     r"how (do|can) i (leave|write|post).*review"],
        "answer": (
            "After a job is completed, the client who hired the provider can rate them and leave written feedback. "
            "Reviews are tied to real WhoSabi engagements, which helps keep them genuine. "
            "If you think a review is suspicious, you can report it."
        ),
    },
    {
        "name": "service requests",
        "patterns": [r"how (do|can) i (submit|send|make|create).*request", r"how (do|can) i (book|hire|contact)"],
        "answer": (
            "Open a provider's profile and tap 'Request service'. Describe the job, your location, budget and preferred "
            "timeline (you can attach photos). The provider can accept, decline or reply with questions, and you both "
            "confirm the details before payment."
        ),
    },
    {
        "name": "disputes",
        "patterns": [r"\bdisputes?\b", r"not (delivered|satisfied)", r"refund policy"],
        "answer": (
            "If a job isn't delivered or doesn't match what was agreed, you can raise a dispute instead of confirming "
            "completion. The WhoSabi admin team reviews the engagement and makes the final decision. "
            f"I can't decide disputes myself, but our support team can help: {SUPPORT_EMAIL}."
        ),
    },
    {
        "name": "career pros",
        "patterns": [r"\b(doctors?|physicians?|lawyers?|barristers?|solicitors?|dentists?|nurses?)\b"],
        "answer": (
            "Career pros, like doctors and lawyers, are coming soon on WhoSabi. "
            "For now I can help you find artisans (like plumbers and tailors) and digital freelancers (like designers and developers)."
        ),
    },
    {
        "name": "help",
        "patterns": [r"what can you (do|help)", r"^\s*help\s*[!?.]*\s*$", r"how do you work"],
        "answer": (
            "I'm Sabi. I can help you find the right provider on WhoSabi! Tell me what you need and where you are, "
            "and I'll search real provider profiles. You can also ask me to filter by budget, rating, or verified-only. "
            "I can explain payments, verification, referrals and reviews too."
        ),
    },
]

def find_faq_answer(message):
    for item in FAQ:
        if matches_any(message, item["patterns"]):
            return item["answer"]
    return None


def check_grounding(text, results, extra_numbers=()):
    """Return a list of problems found in AI-written text. Empty list = looks safe."""
    problems = []
    shown_names = set(results["name"])

    # 1) Names of providers that were NOT in the search results
    for name in providers_df["name"]:
        if name in text and name not in shown_names:
            problems.append(f"mentions a provider that was not in the results: {name}")

    # 2) Naira amounts must be real prices (or the client's own budget)
    allowed_amounts = {int(p) for p in results["price_from"]} | {int(n) for n in extra_numbers}
    for amount in re.findall(r"₦\s?([\d,]+)", text):
        value = int(amount.replace(",", ""))
        if value not in allowed_amounts:
            problems.append(f"unknown price: ₦{value:,}")

    # 3) Ratings (like 4.7) must come from the results (or the client's own request)
    allowed_ratings = {f"{r:.1f}" for r in results["rating"].dropna()} | {f"{float(n):.1f}" for n in extra_numbers}
    for rating in re.findall(r"\b([1-5]\.\d)\b", text):
        if rating not in allowed_ratings:
            problems.append(f"unknown rating: {rating}")

    # 4) Words we never want (the PRD says verification is not a guarantee)
    if re.search(r"\b(guaranteed|certified)\b", text.lower()):
        problems.append("uses 'guaranteed/certified' wording")
    return problems


def compose_intro(user_message, session, results, total_matches, start=0):
    """Ask the AI for a friendly intro; check it; fall back to the template if anything looks wrong."""
    if USE_LLM:
        try:
            payload = {
                "client_message": user_message,
                "search": describe_filters(session),
                "total_matches": total_matches,
                "showing": f"matches {start + 1} to {start + len(results)}",
                "providers_shown": build_facts(results),
            }
            text = ask_llm(COMPOSE_SYSTEM, json.dumps(payload, ensure_ascii=False), max_tokens=250)
            extras = [n for n in (session["max_budget"], session["min_rating"]) if n is not None]
            problems = check_grounding(text, results, extra_numbers=extras)
            if not problems:
                return text
            if DEBUG:
                print("   [debug] 🛡️ Guardrail blocked the AI text:", problems)
        except Exception as e:
            if DEBUG:
                print(f"   [debug] AI writing failed ({e}); using the template.")
    return template_intro(session, results, total_matches, start=start)


# ---------------------------------------------------------------- the main function
REFINE_HINT = ("You can refine by saying things like \"under 15k\", \"verified only\", or "
               "\"rated 4.5 and above\". Open a profile to see their portfolio and send a service request.")

def _clean_id(value):
    """Provider ids may be numbers (4) or text (a UUID). Keep numbers as numbers, anything else as text."""
    try:
        return int(value)
    except (ValueError, TypeError):
        return str(value)

def provider_records(results):
    """Turn a results table into a list of plain dicts the frontend can render as cards."""
    records = []
    for _, row in results.iterrows():
        records.append({
            "id": _clean_id(row["id"]),
            "name": row["name"],
            "category": row["category"],
            "service": row["service"],
            "city": row["city"],
            "area": row["area"],
            "price_from": int(row["price_from"]),
            "rating": None if pd.isna(row["rating"]) else float(row["rating"]),
            "review_count": int(row["review_count"]),
            "verification": row["verification"],
            "availability": None if pd.isna(row["availability"]) else row["availability"],
            "photo_url": None if ("photo_url" not in row.index or pd.isna(row["photo_url"])) else str(row["photo_url"]),
            "profile_url": PROFILE_URL.format(id=_clean_id(row["id"])),
        })
    return records

def _reply(kind, message, session, providers=None, suggestions=None, total=0, has_more=False, comparison=None):
    return {
        "type": kind,   # question | results | compare | no_more | no_results | faq | refusal | support | reset | unavailable
        "message": message,                # text to show in the chat bubble
        "providers": providers or [],      # list of provider dicts (cards)
        "total_matches": total,
        "suggestions": suggestions or [],  # follow-up tips
        "has_more": has_more,              # True if "Show more" has something to show
        "comparison": comparison or [],    # rows for a comparison table (type "compare" only)
        "filters": {k: session[k] for k in ("service", "location", "max_budget", "min_rating", "verified_only", "offset")},
    }

PAGE_SIZE = 3
FILTER_KEYS = ("service", "location", "max_budget", "min_rating", "verified_only")
SHOW_MORE_PATTERNS = [r"^\s*(show|see|give me) more", r"\bmore (results|options|providers|pros)\b", r"^\s*next (page|results)"]
COMPARE_PATTERNS = [r"\bcompare\b"]
AVAILABILITY_PATTERNS = [r"\bavailab\w*", r"\bfree (today|tomorrow|now|this week)\b"]
AVAILABILITY_NOTE = "I can't see live availability, so please check each profile or ask the provider."

def _search_all(session):
    return search_providers(session["service"], session["location"], session["max_budget"],
                            session["min_rating"], session["verified_only"], top_n=None)

def _results_reply(text, session, all_matches):
    """Build the reply for the current page of matches."""
    total = len(all_matches)
    if session["offset"] >= total:
        session["offset"] = 0
    start = session["offset"]
    page = all_matches.iloc[start:start + PAGE_SIZE]
    intro = compose_intro(text, session, page, total_matches=total, start=start)
    if matches_any(text, AVAILABILITY_PATTERNS):
        intro += " " + AVAILABILITY_NOTE
    return _reply("results", intro, session, providers=provider_records(page),
                  suggestions=[REFINE_HINT], total=total, has_more=(start + PAGE_SIZE < total))

def _show_more(session):
    all_matches = _search_all(session)
    total = len(all_matches)
    new_start = session["offset"] + PAGE_SIZE
    if new_start >= total:
        return _reply("no_more", f"That's every match I have for {describe_filters(session)} ({total} in total). "
                                 "You can change the budget or try another area.", session, total=total)
    session["offset"] = new_start
    return _results_reply("Show more", session, all_matches)

def _compare(session):
    """Compare the providers on the current page. Built from the data by code, never by the AI."""
    all_matches = _search_all(session)
    start = session["offset"] if session["offset"] < len(all_matches) else 0
    page = all_matches.iloc[start:start + PAGE_SIZE]
    if len(page) < 2:
        return _reply("question", "There's only one match here, so there's nothing to compare yet. "
                                  "You can widen your search, for example by changing the budget or the area.",
                      session, total=len(all_matches))

    def rating_text(row):
        if pd.isna(row["rating"]):
            return "No reviews yet"
        return f"{row['rating']:.1f} ({int(row['review_count'])} reviews)"

    rows = [
        {"label": "Starting price", "values": [format_price(v) for v in page["price_from"]]},
        {"label": "Rating", "values": [rating_text(r) for _, r in page.iterrows()]},
        {"label": "Verification", "values": list(page["verification"])},
        {"label": "Availability", "values": ["Not confirmed" if pd.isna(v) else v for v in page["availability"]]},
        {"label": "Area", "values": [f"{r['area']}, {r['city']}" for _, r in page.iterrows()]},
    ]

    parts = []
    best_name = cheapest_name = None
    rated = page.dropna(subset=["rating"])
    if len(rated) >= 2 and rated["rating"].nunique() > 1:
        best = rated.sort_values("rating", ascending=False).iloc[0]
        best_name, best_text = best["name"], f"the highest rating ({best['rating']:.1f})"
    if page["price_from"].nunique() > 1:
        cheapest = page.sort_values("price_from").iloc[0]
        cheapest_name, cheap_text = cheapest["name"], f"the lowest starting price ({format_price(cheapest['price_from'])})"
    if best_name and best_name == cheapest_name:
        parts.append(f"{best_name} has {best_text} and {cheap_text}.")
    else:
        if best_name:
            parts.append(f"{best_name} has {best_text}.")
        if cheapest_name:
            parts.append(f"{cheapest_name} has {cheap_text}.")
    if (page["verification"] == VERIFIED).all():
        parts.append("All of them are verified.")
    else:
        parts.append("Not all of them are verified, so please check each profile's status.")
    if page["availability"].isna().all():
        parts.append("Availability isn't confirmed for any of them.")
    elif page["availability"].isna().any():
        parts.append("Availability isn't confirmed for some of them.")
    parts.append("These are starting prices, not quotes, so open a profile to see what's included.")
    return _reply("compare", "Here's how they compare. " + " ".join(parts), session,
                  providers=provider_records(page), total=len(all_matches), comparison=rows)

def chat_structured(user_message, session):
    """THE function the API calls. Takes one message + the user's session dict; returns a dict."""
    text = user_message.strip()
    ensure_fresh_providers()
    if providers_df.empty:
        return _reply("unavailable", "I can't reach the provider list right now. Please use search, or try again in a moment.", session)

    if text.lower() in ("reset", "start over", "new search"):
        session.update(new_session())
        return _reply("reset", "No problem - let's start fresh. What service do you need?", session)

    if matches_any(text, RESTRICTED_PATTERNS):
        return _reply("refusal", REFUSAL_REPLY, session)

    if matches_any(text, SUPPORT_PATTERNS):
        return _reply("support", SUPPORT_REPLY, session)

    if matches_any(text, BUDGET_PROMPT_PATTERNS):
        return _reply("question", BUDGET_PROMPT, session)

    if matches_any(text, SHOW_MORE_PATTERNS):
        place = detect_location_by_rules(text)
        if session["service"] and session["location"] and (not place or place == session["location"]):
            return _show_more(session)           # same search, next page

    if matches_any(text, COMPARE_PATTERNS) and detect_service_by_rules(text) is None:
        if session["service"] and session["location"]:
            return _compare(session)
        return _reply("question", "Search for providers first, then I can compare them. What service do you need?", session)

    if detect_service_by_rules(text) is None:
        faq_answer = find_faq_answer(text)
        if faq_answer:
            return _reply("faq", faq_answer, session)

    before = {k: session[k] for k in FILTER_KEYS}
    found = extract_request(text)
    merge_into_session(session, found)
    if {k: session[k] for k in FILTER_KEYS} != before:
        session["offset"] = 0                    # a changed search starts again at page 1

    question = ask_for_missing(session)
    if question:
        return _reply("question", question, session)

    all_matches = _search_all(session)

    if all_matches.empty:
        tips = suggest_alternatives(session)
        bullets = "\n".join(f"• {t}" for t in tips)
        message = (f"I couldn't find any matches for {describe_filters(session)}.\n\n"
                   f"Here's what you could try:\n{bullets}\n\n"
                   f"If you'd like help from a person, contact {SUPPORT_EMAIL}.")
        return _reply("no_results", message, session, suggestions=tips)

    return _results_reply(text, session, all_matches)

def chat(user_message, session):
    """Plain-text version of chat_structured (handy for terminals and tests)."""
    r = chat_structured(user_message, session)
    if r["type"] == "results":
        top = pd.DataFrame(r["providers"])
        cards = format_cards(providers_df[providers_df["id"].isin(top["id"])].set_index("id").loc[top["id"]].reset_index())
        return f"{r['message']}\n\n{cards}\n\n{REFINE_HINT}"
    return r["message"]
