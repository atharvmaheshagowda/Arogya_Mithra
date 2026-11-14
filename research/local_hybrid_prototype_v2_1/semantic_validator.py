"""
Semantic Evidence Validator for Local Hybrid Clinical Extraction Prototype V2.1 (Phase L2.1.4).
Fix 1: Indic Unicode Combining Mark Preservation.
Preserves Unicode letters, numbers, spaces, and combining marks (matras, viramas).
Prevents concept-quote decoupling across English, Kannada, Hindi, Kanglish, and Hinglish.
"""

import re
import unicodedata
from typing import Dict, List, Optional, Tuple, Set

# Multilingual lexical evidence dictionary mapping clinical concepts to valid lexical roots
CONCEPT_EVIDENCE_MAP: Dict[str, Set[str]] = {
    "fever": {
        "fever", "pyrexia", "temp", "temperature", "chills", "shivering",
        "bukhar", "bukaar", "taap", "jwara", "jvara", "ಜ್ವರ", "ಬುಖಾರ್", "बुखार", "ताप"
    },
    "cough": {
        "cough", "coughing", "khansi", "khaasi", "khasi", "kemmu", "k ಕೆಮ್ಮು",
        "ಕೆಮ್ಮು", "खांसी", "खंसी"
    },
    "headache": {
        "headache", "head pain", "migraine", "cephalea", "sir dard", "sar dard",
        "sar me dard", "tale novu", "thale novu", "talenovu", "thalenovu",
        "ತಲೆನೋವು", "ತಲೆ ನೋವು", "सिर दर्द", "सर दर्द", "सिरदर्द"
    },
    "chest pain": {
        "chest pain", "angina", "chest tightness", "chest discomfort", "chest pressure",
        "ede novu", "ede yalli novu", "edenovu", "seene me dard", "sine me dard",
        "chhati me dard", "ಎದೆ ನೋವು", "ಎದೆನೋವು", "सीने में दर्द", "छाती में दर्द"
    },
    "vomiting": {
        "vomiting", "vomit", "emesis", "vaanthi", "vanthi", "ulti", "oolti",
        "ವಾಂತಿ", "ಉಲ್ಟಿ", "उल्टी"
    },
    "nausea": {
        "nausea", "feeling sick", "queasy", "nauseous", "michalu", "arike",
        "ji machlana", "ji ghabrana", "ಉಬ್ಬಸ", "ಜಿ ಮಚಲಾನಾ", "जी मिचलाना"
    },
    "fatigue": {
        "fatigue", "tiredness", "weakness", "exhaustion", "lethargy", "ayasam",
        "ayasa", "sukku", "susthu", "kamzori", "thakan", "thakavat", "ಆಯಾಸ", "ಸುಸ್ತು", "थकान", "कमजोरी"
    },
    "breathlessness": {
        "breathlessness", "shortness of breath", "dyspnea", "breathing difficulty",
        "usirata", "usiru kattuvike", "saans lene me takleef", "saans phoolna",
        "ಉಸಿರಾಟದ ತೊಂದರೆ", "ಉಸಿರಾಟ", "दम फूलना", "सांस लेने में तकलीफ"
    },
    "abdominal pain": {
        "abdominal pain", "stomach pain", "stomach ache", "belly pain", "belly ache",
        "potte novu", "hotte novu", "hottenovu", "pet dard", "pet me dard",
        "ಹೊಟ್ಟೆ ನೋವು", "ಹೊಟ್ಟೆನೋವು", "ಹೊಟ್ಟೆ", "पेट दर्द", "पेट में दर्द"
    },
    "diarrhea": {
        "diarrhea", "diarrhoea", "loose stools", "loose motion", "watery stools",
        "bhedhi", "bedhi", "dast", "dast lagna", "ಭೇದಿ", "ದಸ್ತ", "दस्त"
    },
    "joint pain": {
        "joint pain", "arthralgia", "body ache", "body pain", "sandhi novu",
        "keelu novu", "kaalu novu", "jod me dard", "badan dard", "jodon me dard",
        "ಕೀಲು ನೋವು", "ಕೀಲುನೋವು", "ಸಂಧಿವಾತ", "जोड़ों में दर्द", "बदन दर्द"
    },
    "back pain": {
        "back pain", "backache", "lumbago", "bennu novu", "bennunov", "kamar dard",
        "peeth dard", "ಬೆನ್ನು ನೋವು", "ಬೆನ್ನುನೋವು", "कमर दर्द", "पीठ दर्द"
    },
    "loss of appetite": {
        "loss of appetite", "poor appetite", "anorexia", "oota sedadu", "hasivu illa",
        "bhookh na lagna", "bhookh kam", "ಹಸಿವು ಇಲ್ಲ", "ಊಟ ಸೇರಲ್ಲ", "भूख न लगना"
    },
    "weight loss": {
        "weight loss", "losing weight", "thooka kadime", "vazan kam",
        "ತೂಕ ಇಳಿಕೆ", "वजन कम होना"
    },
    "burning micturition": {
        "burning micturition", "burning urination", "dysuria", "moothra uri",
        "muthra uri", "urinating pain", "urination pain", "peshab me jalan",
        "peshab me dard", "ಮೂತ್ರ ಮಾಡುವಾಗ ಉರಿ", "ಮೂತ್ರದ ಉರಿ", "ಮೂತ್ರ", "ಪೇಶಾಬ್ ಮೇ ಜಲನ್", "पेशाब में जलन"
    },
    "dizziness": {
        "dizziness", "giddiness", "vertigo", "lightheadedness", "thale sutthu",
        "tale suthu", "chakkar", "chakar", "ತಲೆ ಸುತ್ತು", "ತಲೆತಿರುಗುವಿಕೆ", "चक्कर"
    },
    "insomnia": {
        "insomnia", "sleep disturbance", "sleeplessness", "nidde baralla",
        "neend na aana", "nidde samasye", "ನಿದ್ರಾಹೀನತೆ", "ನಿದ್ದೆ ಬರ್ತಿಲ್ಲ", "नींद न आना"
    },
    "rash": {
        "rash", "skin eruption", "rashes", "kandu", "dalegalu", "khujli ke daane",
        "daane", "ದದ್ದು", "ಚರ್ಮದ ಗುಳ್ಳೆ", "चकत्ते", "दाने"
    },
    "constipation": {
        "constipation", "malabaddhate", "kabz", "pet saaf nahi",
        "ಮಲಬದ್ಧತೆ", "ಕಬ್ಜ್", "कब्ज"
    },
    "throat pain": {
        "throat pain", "sore throat", "pharyngitis", "throat irritation",
        "gantalu novu", "gale me dard", "gale me kharash",
        "ಗಂಟಲು ನೋವು", "ಗಂಟಲು ಉರಿ", "ಗಂಟಲು", "गले में दर्द", "गले में खराश"
    },
    "leg swelling": {
        "leg swelling", "pedal edema", "edema", "swollen feet", "kaalu baavu",
        "kalu bavu", "pair me sujan", "pairo me sujan",
        "ಕಾಲು ಬಾವು", "ಕಾಲು ಊತ", "पैरों में सूजन"
    },
    "itching": {
        "itching", "pruritus", "itchy", "skin itching", "khejjata", "kavalu",
        "khujli", "kharish", "ತುರಿಕೆ", "ಖುಜ್ಲಿ", "खुजली"
    }
}


def normalize_string(text: str) -> str:
    """
    Fix 1: Normalizes text while preserving Unicode letters, numbers, spaces,
    and combining marks (matras, viramas, vowel signs in Kannada and Devanagari).
    Replaces punctuation with spaces and collapses whitespace.
    """
    if not text:
        return ""
    cleaned = "".join(
        ch if unicodedata.category(ch)[0] in ("L", "N", "M") or ch.isspace() else " "
        for ch in text
    )
    return " ".join(cleaned.split()).lower()


def validate_concept_evidence(
    concept: str,
    quote: str,
) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validates whether the verbatim quote legitimately supports the candidate concept.
    Returns:
        (is_valid: bool, rejection_reason: Optional[str], conflicting_concept: Optional[str])
    """
    if not quote or not quote.strip():
        return False, "EMPTY_OR_WHITESPACE_EVIDENCE", None

    norm_quote = normalize_string(quote)
    norm_concept = normalize_string(concept).replace("_", " ")

    if not norm_quote:
        return False, "EMPTY_AFTER_NORMALIZATION", None

    # Check if concept is in known concept dictionary
    matched_canonical = None
    for canonical, terms in CONCEPT_EVIDENCE_MAP.items():
        if norm_concept == canonical or norm_concept in terms or canonical in norm_concept:
            matched_canonical = canonical
            break

    if matched_canonical:
        # 1. Concept is a recognized clinical concept
        required_roots = CONCEPT_EVIDENCE_MAP[matched_canonical]
        has_direct_evidence = any(root in norm_quote for root in required_roots)

        if has_direct_evidence:
            return True, None, None

        # Direct evidence is missing. Check if quote contains evidence for ANOTHER recognized concept!
        conflicting_concepts = []
        for other_canonical, other_roots in CONCEPT_EVIDENCE_MAP.items():
            if other_canonical != matched_canonical:
                for root in other_roots:
                    # Match root if it appears in norm_quote
                    if len(root) >= 3 and root in norm_quote:
                        conflicting_concepts.append(other_canonical)
                        break

        if conflicting_concepts:
            primary_conflict = conflicting_concepts[0]
            reason = (
                f"Quote '{quote}' contains evidence for conflicting concept "
                f"'{primary_conflict}', not '{norm_concept}'"
            )
            return False, reason, primary_conflict

        return False, f"Quote '{quote}' does not contain lexical evidence for concept '{norm_concept}'", None

    else:
        # 2. Concept is a novel clinical concept (e.g. 'vertigo', 'pedal edema', 'diplopia')
        concept_words = [w for w in norm_concept.split() if len(w) >= 3]
        has_concept_token = any(w in norm_quote for w in concept_words)

        if has_concept_token:
            return True, None, None

        # Check if quote contains evidence for known concepts
        for other_canonical, other_roots in CONCEPT_EVIDENCE_MAP.items():
            for root in other_roots:
                if len(root) >= 3 and root in norm_quote:
                    return False, f"Quote '{quote}' supports '{other_canonical}', not novel concept '{norm_concept}'", other_canonical

        return False, f"Novel concept '{norm_concept}' is not mentioned in quote '{quote}'", None
