"""
Clinical text preprocessing for DermaFusion AI.

Provides text cleaning, symptom extraction, body-location identification,
duration normalisation, and structured clinical-input assembly.
"""

import re
import json
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Symptom lexicon — maps common terms/phrases to standardised symptom names
# ---------------------------------------------------------------------------
SYMPTOM_LEXICON: dict[str, str] = {
    # Itch-related
    "itch": "pruritus", "itching": "pruritus", "itchy": "pruritus",
    "scratching": "pruritus", "prickly": "pruritus",
    # Pain
    "pain": "pain", "painful": "pain", "sore": "pain",
    "tender": "tenderness", "burning": "burning_sensation",
    "stinging": "stinging",
    # Rash / eruption
    "rash": "rash", "eruption": "rash", "breakout": "rash",
    "spots": "papules", "pimples": "papules", "bumps": "papules",
    "blisters": "vesicles", "blister": "vesicles",
    "boils": "furuncles", "boil": "furuncles",
    "pustules": "pustules", "pus": "pustules",
    "hives": "urticaria", "welts": "urticaria",
    "wheals": "urticaria",
    # Scaling / dryness
    "scaling": "scaling", "scales": "scaling", "flaky": "scaling",
    "dry skin": "xerosis", "dryness": "xerosis",
    "peeling": "desquamation", "cracking": "fissuring",
    # Colour changes
    "redness": "erythema", "red": "erythema",
    "dark patches": "hyperpigmentation", "dark spots": "hyperpigmentation",
    "white patches": "hypopigmentation", "light patches": "hypopigmentation",
    "discoloration": "dyschromia",
    # Swelling
    "swelling": "edema", "swollen": "edema",
    "inflammation": "inflammation", "inflamed": "inflammation",
    # Lesion morphology
    "ulcer": "ulceration", "wound": "ulceration",
    "crust": "crusting", "scab": "crusting",
    "nodule": "nodule", "lump": "nodule",
    "plaque": "plaque", "thickening": "lichenification",
    "wart": "verruca", "mole": "nevus",
    # Spread / distribution
    "spreading": "lesion_spread", "spread": "lesion_spread",
    "growing": "lesion_growth",
    # Other
    "bleeding": "hemorrhage", "discharge": "exudate",
    "hair loss": "alopecia", "nail changes": "onychopathy",
    "fever": "fever", "fatigue": "fatigue",
}

# ---------------------------------------------------------------------------
# Standardised body location terms
# ---------------------------------------------------------------------------
BODY_LOCATIONS: list[str] = [
    "scalp", "forehead", "face", "cheek", "cheeks", "nose", "chin",
    "ear", "ears", "neck", "throat",
    "chest", "breast", "abdomen", "stomach", "back", "lower back",
    "shoulder", "shoulders", "upper arm", "elbow", "forearm",
    "wrist", "hand", "hands", "palm", "palms", "finger", "fingers",
    "nail", "nails", "armpit", "armpits", "groin",
    "hip", "thigh", "knee", "shin", "calf", "ankle",
    "foot", "feet", "sole", "soles", "toe", "toes",
    "buttock", "buttocks", "genitals", "lip", "lips",
    "trunk", "extremities", "limbs",
    "left arm", "right arm", "left leg", "right leg",
    "left hand", "right hand", "left foot", "right foot",
]

# Pre-compile patterns
_LOCATION_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(loc) for loc in sorted(BODY_LOCATIONS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

_DURATION_PATTERN = re.compile(
    r"(\d+\.?\d*)\s*(day|days|week|weeks|month|months|year|years|hour|hours|hr|hrs|d|w|m|y)\b",
    re.IGNORECASE,
)

_SINCE_PATTERN = re.compile(
    r"(?:since|for|past|last)\s+(\d+\.?\d*)\s*(day|days|week|weeks|month|months|year|years)",
    re.IGNORECASE,
)

_SEVERITY_WORDS = {
    "mild": "mild",
    "slight": "mild",
    "moderate": "moderate",
    "severe": "severe",
    "intense": "severe",
    "extreme": "severe",
    "unbearable": "severe",
    "terrible": "severe",
    "mild to moderate": "moderate",
    "moderate to severe": "severe",
}


def clean_text(text: str) -> str:
    """Clean and normalise clinical free text.

    * Lowercases
    * Strips leading/trailing whitespace
    * Collapses multiple spaces/newlines into a single space
    * Removes non-printable characters
    """
    if not text:
        return ""
    text = text.strip()
    # Remove non-printable characters except common whitespace
    text = re.sub(r"[^\x20-\x7E\n\r\t -￿]", " ", text)
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_symptoms(text: str) -> dict[str, Any]:
    """Extract structured symptom entities from free text.

    Returns a dict with keys:
    - symptoms: list of standardised symptom names found
    - raw_matches: list of original matched phrases
    - duration: (value, unit) or None
    - body_locations: list of identified body locations
    - severity: detected severity level or None
    """
    cleaned = clean_text(text)
    if not cleaned:
        return {
            "symptoms": [],
            "raw_matches": [],
            "duration": None,
            "body_locations": [],
            "severity": None,
        }

    # --- Symptom matching ---
    found_symptoms: list[str] = []
    raw_matches: list[str] = []

    for term, standard in SYMPTOM_LEXICON.items():
        pattern = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        if pattern.search(cleaned):
            if standard not in found_symptoms:
                found_symptoms.append(standard)
            raw_matches.append(term)

    # --- Duration ---
    duration = normalize_duration(cleaned)

    # --- Body locations ---
    locations = extract_body_locations(cleaned)

    # --- Severity ---
    severity = None
    for term, level in _SEVERITY_WORDS.items():
        if term in cleaned:
            severity = level
            break  # first (most specific) match

    return {
        "symptoms": found_symptoms,
        "raw_matches": raw_matches,
        "duration": duration,
        "body_locations": locations,
        "severity": severity,
    }


def normalize_duration(text: str) -> Optional[tuple[float, str]]:
    """Extract and normalise a duration from text.

    Returns (value, unit) with unit in {'days', 'weeks', 'months', 'years'}
    or None if no duration found.
    """
    cleaned = clean_text(text) if text else ""

    # Try "since/for/past N unit" first (more specific)
    m = _SINCE_PATTERN.search(cleaned)
    if not m:
        m = _DURATION_PATTERN.search(cleaned)

    if not m:
        return None

    value = float(m.group(1))
    raw_unit = m.group(2).lower().rstrip("s")

    unit_map = {
        "day": "days", "d": "days",
        "week": "weeks", "w": "weeks",
        "month": "months", "m": "months",
        "year": "years", "y": "years",
        "hour": "hours", "hr": "hours",
    }
    unit = unit_map.get(raw_unit, raw_unit + "s")

    return (value, unit)


def extract_body_locations(text: str) -> list[str]:
    """Identify body locations mentioned in text."""
    cleaned = clean_text(text) if text else ""
    if not cleaned:
        return []

    matches = _LOCATION_PATTERN.findall(cleaned)
    # Deduplicate while preserving order
    seen: set[str] = set()
    result: list[str] = []
    for loc in matches:
        loc_lower = loc.lower()
        if loc_lower not in seen:
            seen.add(loc_lower)
            result.append(loc_lower)
    return result


def structure_clinical_input(form_data: dict[str, Any]) -> dict[str, Any]:
    """Combine all symptom form fields into a unified structured format.

    Args:
        form_data: Dictionary with keys like 'main_symptoms', 'itching_severity',
            'pain_level', 'duration', 'duration_unit', 'body_location',
            'redness', 'swelling', 'scaling', 'spread', 'history',
            'current_treatment', 'clinical_notes'.

    Returns:
        Structured dictionary suitable for storage and model input.
    """
    structured: dict[str, Any] = {}

    # Main symptoms field (free text) — extract entities
    main_text = form_data.get("main_symptoms", "")
    clinical_notes = form_data.get("clinical_notes", "")
    combined_text = f"{main_text} {clinical_notes}".strip()

    extracted = extract_symptoms(combined_text)
    structured["extracted_symptoms"] = extracted["symptoms"]
    structured["auto_body_locations"] = extracted["body_locations"]
    structured["auto_severity"] = extracted["severity"]
    structured["auto_duration"] = extracted["duration"]

    # Explicit form fields (override auto-extracted where provided)
    structured["main_symptoms"] = clean_text(main_text)
    structured["itching_severity"] = _clamp_int(form_data.get("itching_severity"), 0, 10)
    structured["pain_level"] = _clamp_int(form_data.get("pain_level"), 0, 10)
    structured["duration"] = form_data.get("duration", "")
    structured["duration_unit"] = form_data.get("duration_unit", "")
    structured["body_location"] = form_data.get("body_location", "")
    structured["redness"] = bool(form_data.get("redness", False))
    structured["swelling"] = bool(form_data.get("swelling", False))
    structured["scaling"] = bool(form_data.get("scaling", False))
    structured["spread"] = bool(form_data.get("spread", False))
    structured["history"] = clean_text(form_data.get("history", ""))
    structured["current_treatment"] = clean_text(form_data.get("current_treatment", ""))
    structured["clinical_notes"] = clean_text(clinical_notes)

    # Build a combined text representation for text encoders
    parts: list[str] = []
    if structured["main_symptoms"]:
        parts.append(f"Symptoms: {structured['main_symptoms']}")
    if structured["body_location"]:
        parts.append(f"Location: {structured['body_location']}")
    if structured["duration"] and structured["duration_unit"]:
        parts.append(f"Duration: {structured['duration']} {structured['duration_unit']}")
    flags = []
    for flag in ("redness", "swelling", "scaling", "spread"):
        if structured[flag]:
            flags.append(flag)
    if flags:
        parts.append(f"Signs: {', '.join(flags)}")
    if structured["itching_severity"] and structured["itching_severity"] > 0:
        parts.append(f"Itching severity: {structured['itching_severity']}/10")
    if structured["pain_level"] and structured["pain_level"] > 0:
        parts.append(f"Pain level: {structured['pain_level']}/10")
    if structured["history"]:
        parts.append(f"History: {structured['history']}")
    if structured["current_treatment"]:
        parts.append(f"Treatment: {structured['current_treatment']}")
    if structured["clinical_notes"]:
        parts.append(f"Notes: {structured['clinical_notes']}")

    structured["combined_text"] = ". ".join(parts)

    return structured


def _clamp_int(value: Any, lo: int, hi: int) -> Optional[int]:
    """Clamp a value to [lo, hi] or return None if not convertible."""
    if value is None:
        return None
    try:
        v = int(value)
        return max(lo, min(hi, v))
    except (ValueError, TypeError):
        return None
