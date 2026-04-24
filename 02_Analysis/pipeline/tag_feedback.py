"""
Stage 4: Rule-based feedback tagging (multi-label, easy to inspect/edit).

Reads the cleaned dataset (already normalized feedback), then tags each feedback row
into one or more business categories based on keyword rules.

Outputs:
  - `matched_categories`: pipe-delimited string of matched categories (or `other`)
  - One-hot indicator columns: `tag__<category>` for each category
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

import pandas as pd


@dataclass(frozen=True)
class CategoryRule:
    name: str
    keywords: tuple[str, ...]

PRICE_KEYWORDS: tuple[str, ...] = (
    "price", "prices", "pricing", "expensive", "overpriced", "cost", "costs",
    "worth", "value", "cheaper", "cheap", "affordable", "lower prices", "too expensive",
)

FEATURE_KEYWORDS: dict[str, tuple[str, ...]] = {
    # Cross-cutting "feature" flags meant for dashboards (orthogonal to theme).
    "feature__price": PRICE_KEYWORDS + ("fees", "charged", "charge", "refund", "ripoff", "rip off"),
    "feature__operations": (
        # execution / process / logistics
        "line", "lines", "queue", "wait", "waiting", "hard to", "difficult",
        "scan", "scanning", "security", "check in", "check-in", "entry", "enter", "gate",
        "wristband", "bag", "metal detector",
        "staff", "employee", "customer service",
        "organized", "organization", "unorganized", "mess", "smooth", "slow", "faster", "late", "delay",
        "parking", "traffic", "exit", "ingress", "egress", "entrance",
        "sign", "signs", "signage",
        "restroom", "restrooms", "bathroom", "bathrooms", "dirty", "clean", "cleanliness",
        "blocked", "block", "obstruct", "obstructed", "visibility", "view", "can't see", "cannot see",
        "shuttle", "uber", "lyft", "pickup", "drop off", "drop-off",
    ),
    "feature__experience": (
        # vibes / feelings / overall enjoyment
        "experience", "great time", "fun", "enjoy", "enjoyed", "love", "loved",
        "amazing", "awesome", "fantastic", "wonderful", "best", "worst",
        "disappointed", "disappointing", "happy", "sad", "hard", "difficult",
        "atmosphere", "vibe", "music", "sound", "loud", "volume", "entertainment",
    ),
}

POSITIVE_SENTIMENT_KEYWORDS: tuple[str, ...] = (
    "great", "good", "excellent", "amazing", "awesome", "fantastic", "wonderful",
    "love", "loved", "enjoy", "enjoyed", "best", "perfect", "helpful", "friendly",
)

NEGATIVE_SENTIMENT_KEYWORDS: tuple[str, ...] = (
    "bad", "terrible", "awful", "worst", "hate", "hated", "rude", "unhelpful",
    "disappointed", "disappointing", "poor", "scam", "scammed", "insane", "unsafe",
    "dangerous", "overcharged", "overpriced", "expensive", "hard", "difficult",
    "issue", "issues", "problem", "problems", "mess",
)


DEFAULT_RULES: tuple[CategoryRule, ...] = (
    CategoryRule("parking_traffic", ("parking", "traffic", "car", "lot", "exit", "ingress", "egress")),
    CategoryRule(
        "food_beverage",
        (
            "food", "drink", "beer", "beverage", "bar", "bartender", "bartenders",
            "cocktail", "mocktail", "soda", "soft drink", "non alcoholic", "non-alcoholic",
            "na beer", "n/a beer", "vendor", "concession", "water", "coffee",
            "restaurant", "restaurants", "vegan", "vegetarian", "hot dog", "hot dogs",
            "menu", "variety", "options",
        ),
    ),
    CategoryRule(
        "staff_service",
        (
            "staff", "service", "employee", "security", "helpful", "rude",
            "customer service", "workers", "crew", "ushers", "rep", "reps",
        ),
    ),
    CategoryRule(
        "entry_security_lines",
        (
            "line", "lines", "queue", "wait", "waiting", "entry", "enter", "gate",
            "security", "check in", "check-in", "scan", "scanning", "wristband", "bag",
            "metal detector",
        ),
    ),
    CategoryRule(
        "seating_access",
        (
            "seat", "seats", "section", "row", "floor", "pit", "entrance", "access",
            "standing", "barricade", "aisle", "stairs", "narrow", "small", "cramped",
            "tight", "legroom", "space",
        ),
    ),
    CategoryRule(
        "scheduling_start_time",
        (
            "schedule", "scheduled", "start time", "kickoff", "earlier", "too late",
            "late start", "start earlier", "weekday", "night game", "time of day",
        ),
    ),
    CategoryRule(
        "rideshare_transport",
        ("uber", "lyft", "rideshare", "ride share", "pickup", "pick up", "drop off", "drop-off", "shuttle"),
    ),
    CategoryRule(
        "restrooms_cleanliness",
        (
            "bathroom", "bathrooms", "restroom", "restrooms", "toilet", "toilets",
            "washroom", "clean", "dirty", "cleanliness",
        ),
    ),
    CategoryRule(
        "ticketing_app_communication",
        (
            "app", "ticket", "tickets", "season tickets", "email", "emails", "communication",
            "directions", "notification", "website", "poster", "posters", "giveaway", "giveaways",
        ),
    ),
    CategoryRule("atmosphere_audio", ("loud", "volume", "music", "sound", "atmosphere", "entertainment")),
    # Theme-specific pricing modifiers (MECE-friendly in dashboards).
    # These require BOTH: (a) price language and (b) theme context language.
    CategoryRule(
        "food_pricing",
        (
            "food", "drink", "beer", "beverage", "concession", "vendor", "water",
            "coffee", "hot dog", "restaurant", "bar", "bartender",
        ),
    ),
    CategoryRule(
        "parking_pricing",
        ("parking", "lot", "garage", "rideshare", "uber", "lyft", "shuttle"),
    ),
    CategoryRule(
        "merch_pricing",
        ("merch", "merchandise", "store", "shirt", "jersey", "jacket", "hoodie", "hat", "swag"),
    ),
    CategoryRule(
        "ticket_pricing",
        ("ticket", "tickets", "season tickets", "membership", "member", "fees"),
    ),
    CategoryRule(
        "merchandise",
        (
            "merch", "merchandise", "store", "shirt", "shirts", "jersey", "jerseys", "jacket",
            "jackets", "hoodie", "hoodies", "hat", "hats", "cap", "caps", "size", "sizes",
            "sizing", "swag",
        ),
    ),
    CategoryRule(
        "positive_feedback",
        ("great", "good", "excellent", "fantastic", "amazing", "awesome", "love", "perfect", "wonderful"),
    ),
    CategoryRule("accessibility", ("wheelchair", "ada", "disabled", "accessibility")),
)


def _compile_keyword_pattern(keyword: str) -> re.Pattern[str]:
    """Compile a case-insensitive regex for a keyword or phrase.

    - Uses word boundaries for single words.
    - For phrases, matches on whitespace between words.
    """
    kw = keyword.strip().lower()
    if " " in kw:
        parts = [re.escape(p) for p in kw.split()]
        pat = r"\b" + r"\s+".join(parts) + r"\b"
    else:
        pat = r"\b" + re.escape(kw) + r"\b"
    return re.compile(pat, flags=re.IGNORECASE)


def build_rule_index(rules: Iterable[CategoryRule]) -> dict[str, list[re.Pattern[str]]]:
    """Pre-compile regex patterns for each category."""
    idx: dict[str, list[re.Pattern[str]]] = {}
    for rule in rules:
        idx[rule.name] = [_compile_keyword_pattern(k) for k in rule.keywords]
    return idx


def _compile_price_patterns() -> list[re.Pattern[str]]:
    return [_compile_keyword_pattern(k) for k in PRICE_KEYWORDS]


def build_feature_index() -> dict[str, list[re.Pattern[str]]]:
    """Pre-compile regex patterns for feature flags."""
    return {name: [_compile_keyword_pattern(k) for k in kws] for name, kws in FEATURE_KEYWORDS.items()}


def build_sentiment_index() -> tuple[list[re.Pattern[str]], list[re.Pattern[str]]]:
    """Pre-compile regex patterns for positive/negative sentiment."""
    pos = [_compile_keyword_pattern(k) for k in POSITIVE_SENTIMENT_KEYWORDS]
    neg = [_compile_keyword_pattern(k) for k in NEGATIVE_SENTIMENT_KEYWORDS]
    return pos, neg


def label_sentiment(text: str, pos: list[re.Pattern[str]], neg: list[re.Pattern[str]]) -> str:
    """Rule-based overall sentiment label: positive / negative / mixed / neutral.

    - mixed if both positive and negative language appear
    - neutral if neither appears
    - if one side clearly dominates (>=2 hits and >=2x the other), pick that side
    """
    t = str(text or "").strip()
    if not t:
        return "neutral"

    pos_hits = sum(1 for p in pos if p.search(t))
    neg_hits = sum(1 for p in neg if p.search(t))

    if pos_hits == 0 and neg_hits == 0:
        return "neutral"

    # Dominance rule (handles "mostly negative" instruction)
    if neg_hits >= 2 and neg_hits >= (pos_hits * 2 if pos_hits else 1):
        return "negative"
    if pos_hits >= 2 and pos_hits >= (neg_hits * 2 if neg_hits else 1):
        return "positive"

    if pos_hits > 0 and neg_hits > 0:
        return "mixed"
    return "positive" if pos_hits > 0 else "negative"


def label_sentiment_with_tiebreakers(
    text: str,
    *,
    pos: list[re.Pattern[str]],
    neg: list[re.Pattern[str]],
    feature_price: int,
    feature_operations: int,
    feature_experience: int,
    positive_feedback_tag: int,
) -> str:
    """Sentiment with rule-based tie-breakers to reduce 'neutral'.

    If base sentiment is neutral, pick a side using simple heuristics:
    - If it looks like a complaint (operations/price), label negative
    - Else if it's generic short praise, label positive
    - Else if it's experience-related but ambiguous, label mixed (rare)
    """
    base = label_sentiment(text, pos, neg)
    if base != "neutral":
        return base

    if int(feature_price) == 1 or int(feature_operations) == 1:
        return "negative"
    if int(positive_feedback_tag) == 1:
        return "positive"
    if int(feature_experience) == 1:
        return "mixed"
    return "neutral"


def _is_short_generic_praise(text: str) -> bool:
    """Heuristic: treat very short, generic praise as its own category for dashboards."""
    t = str(text).strip()
    if not t:
        return False
    # Keep this simple and inspectable: if it's short, it is likely just a generic reaction.
    return len(t) <= 40 or len(t.split()) <= 6


def match_categories(feedback: str, rule_index: dict[str, list[re.Pattern[str]]]) -> list[str]:
    """Return list of matched category names for a single feedback string."""
    if feedback is None:
        return []
    text = str(feedback)
    if not text.strip():
        return []

    matched: list[str] = []
    price_patterns = _compile_price_patterns()
    has_price_language = any(p.search(text) for p in price_patterns)

    for cat, patterns in rule_index.items():
        if cat == "positive_feedback" and not _is_short_generic_praise(text):
            continue
        if cat.endswith("_pricing"):
            # MECE-friendly modifier: require both price language AND relevant context.
            if not has_price_language:
                continue
            if any(p.search(text) for p in patterns):
                matched.append(cat)
            continue
        if any(p.search(text) for p in patterns):
            matched.append(cat)
    return matched


def tag_feedback_dataframe(
    df: pd.DataFrame,
    *,
    feedback_col: str = "feedback",
    rules: Iterable[CategoryRule] = DEFAULT_RULES,
    other_label: str = "other",
) -> pd.DataFrame:
    """Add Stage 4 tagging columns to a cleaned dataframe.

    Produces:
    - `matched_categories`: pipe-delimited list of matched categories, else `other`
    - One-hot columns: `tag__<category>` for each category + `tag__other`
    """
    if feedback_col not in df.columns:
        raise KeyError(f"Expected column '{feedback_col}' in dataframe; found {list(df.columns)}")

    out = df.copy()
    rule_index = build_rule_index(rules)
    categories = [r.name for r in rules]
    feature_index = build_feature_index()
    pos_idx, neg_idx = build_sentiment_index()

    matched_lists = out[feedback_col].astype(str).map(lambda t: match_categories(t, rule_index))
    matched_lists = matched_lists.map(lambda xs: xs if xs else [other_label])

    out["matched_categories"] = matched_lists.map(lambda xs: "|".join(xs)).astype("string")

    for cat in categories:
        out[f"tag__{cat}"] = matched_lists.map(lambda xs, c=cat: c in xs).astype("int64")
    out[f"tag__{other_label}"] = matched_lists.map(lambda xs: other_label in xs).astype("int64")

    # Feature flags (orthogonal to themes)
    for feat, patterns in feature_index.items():
        out[feat] = out[feedback_col].astype(str).map(lambda t: int(any(p.search(t) for p in patterns))).astype("int64")

    # Overall sentiment label (single column only)
    out["sentiment_label"] = out.apply(
        lambda r: label_sentiment_with_tiebreakers(
            r[feedback_col],
            pos=pos_idx,
            neg=neg_idx,
            feature_price=r.get("feature__price", 0),
            feature_operations=r.get("feature__operations", 0),
            feature_experience=r.get("feature__experience", 0),
            positive_feedback_tag=r.get("tag__positive_feedback", 0),
        ),
        axis=1,
    ).astype("string")

    return out


def print_tag_summary(tagged: pd.DataFrame) -> None:
    """Print basic counts per tag column, plus how many rows are 'other'."""
    tag_cols = [c for c in tagged.columns if c.startswith("tag__")]
    if not tag_cols:
        print("No tag columns found.")
        return

    counts = tagged[tag_cols].sum().sort_values(ascending=False)
    print("Tag counts (rows can be multi-labeled):")
    print(counts.to_string())
    if "tag__other" in counts.index:
        print(f"\nRows with only 'other': {int((tagged['matched_categories'] == 'other').sum())}")
