"""name_matcher.py: compare a profile name with an ID-verified name.
Usage:  from name_matcher import match_names
        result = match_names("Chinedu O.", "CHINEDU EMEKA OKAFOR")
Requires: pip install rapidfuzz
"""
import re
import unicodedata
from rapidfuzz import fuzz

TITLES = ['alhaja', 'alhaji', 'barr', 'chief', 'comrade', 'deacon', 'dr', 'elder', 'engr', 'evang', 'hajia', 'hon', 'madam', 'mallam', 'mazi', 'miss', 'mr', 'mrs', 'ms', 'pastor', 'prof', 'rev', 'sir']
TITLES = set(TITLES)
NICKNAMES = {'ify': 'ifeoma', 'tunde': 'babatunde', 'kemi': 'oluwakemi', 'femi': 'olufemi', 'muhammad': 'mohammed', 'mohammad': 'mohammed', 'muhammed': 'mohammed', 'mike': 'michael', 'chris': 'christopher', 'ben': 'benjamin', 'tony': 'anthony', 'emma': 'emmanuel', 'seun': 'oluwaseun', 'tope': 'temitope', 'josehp': 'joseph', 'bayo': 'adebayo', 'emamnuel': 'emmanuel', 'adeyeim': 'adeyemi'}
ACCEPT_THRESHOLD = 0.95
REVIEW_THRESHOLD = 0.5

def normalize_name(name):
    """Turn a raw name string into a clean list of lowercase tokens."""
    # 1) remove accents
    name = unicodedata.normalize("NFKD", name)
    name = "".join(ch for ch in name if not unicodedata.combining(ch))
    # 2) lowercase
    name = name.lower()
    # 3) delete apostrophes (O'Kafor -> okafor), turn other punctuation into spaces
    name = name.replace("'", "").replace("\u2019", "")
    name = re.sub(r"[^a-z\s]", " ", name)
    # 4) split into tokens, 5) drop titles, 6) standardize nicknames
    tokens = [t for t in name.split() if t not in TITLES]
    return [NICKNAMES.get(t, t) for t in tokens]


def token_score(a, b):
    """Similarity between two single tokens, from 0 to 1."""
    if a == b:
        return 1.0
    if len(a) == 1 or len(b) == 1:                 # one of them is an initial
        return 0.75 if a[0] == b[0] else 0.0
    s = fuzz.ratio(a, b) / 100
    return s if s >= 0.6 else 0.0


def name_similarity(tokens_a, tokens_b):
    """Similarity between two lists of name tokens, from 0 to 1."""
    if not tokens_a or not tokens_b:
        return 0.0

    # every possible pairing, best scores first
    pairs = sorted(
        ((token_score(a, b), i, j)
         for i, a in enumerate(tokens_a)
         for j, b in enumerate(tokens_b)),
        reverse=True,
    )
    used_a, used_b, total = set(), set(), 0.0
    for score, i, j in pairs:
        if score == 0:
            break
        if i in used_a or j in used_b:      # each token can be used only once
            continue
        used_a.add(i); used_b.add(j)
        total += score

    shorter, longer = sorted((len(tokens_a), len(tokens_b)))
    fair_size = shorter + 0.5 * (longer - shorter)   # extra tokens count half
    return total / fair_size


def match_names(profile_name, verified_name, accept_threshold=None, review_threshold=None):
    """Compare the profile name with the verified (ID) name.
    Returns a dict with: decision, is_match, needs_human_review, score, reason."""
    accept = ACCEPT_THRESHOLD if accept_threshold is None else accept_threshold
    review = REVIEW_THRESHOLD if review_threshold is None else review_threshold

    a = normalize_name(profile_name or "")
    b = normalize_name(verified_name or "")

    if not a or not b:
        decision, score, reason = "needs_review", 0.0, "a name was empty or unreadable"
    else:
        score = name_similarity(a, b)
        if a == b or sorted(a) == sorted(b):
            decision, reason = "match", "same name"
        elif score >= accept and any(len(t) == 1 for t in a + b):
            decision, reason = "needs_review", "an initial was used, which is weak evidence; a human should check"
        elif score >= accept:
            decision, reason = "match", "minor variation (typo, initial, nickname or missing middle name)"
        elif score >= review:
            decision, reason = "needs_review", "names are partly similar; a human should check"
        else:
            decision, reason = "likely_mismatch", "names look different; send to human review"

    return {
        "decision": decision,
        "is_match": decision == "match",
        "needs_human_review": decision != "match",   # we NEVER auto-reject
        "score": round(score, 3),
        "reason": reason,
    }
