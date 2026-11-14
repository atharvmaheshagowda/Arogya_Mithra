import re
from typing import Dict, List, Tuple

# Universal Indic & ASCII word boundary anchors
BOUNDARY_LEFT = r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])"
BOUNDARY_RIGHT = r"(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])"

def build_universal_pattern(literal: str) -> str:
    """Wraps literal phrase with script-aware boundary anchors and flexible whitespace."""
    parts = [re.escape(p) for p in literal.strip().split()]
    inner = r"\s+".join(parts)
    return f"{BOUNDARY_LEFT}{inner}{BOUNDARY_RIGHT}"

# Multilingual Symptom Dictionary
CLINICAL_CONCEPTS: Dict[str, Dict[str, List[str]]] = {
    "headache": {
        "en": ["headache", "head pain", "migraine"],
        "kn": ["ತಲೆನೋವು", "ತಲೆ ನೋವು"],
        "hi": ["सिरदर्द", "सिर दर्द"],
        "kn-en": ["headache", "head pain", "tale novu"],
        "hi-en": ["headache", "sirdard", "sir dard"]
    },
    "fever": {
        "en": ["fever", "chills", "pyrexia", "high temperature", "febrile"],
        "kn": ["ಜ್ವರ", "ಚಳಿ ಜ್ವರ"],
        "hi": ["बुखार", "ताप"],
        "kn-en": ["fever", "jwara"],
        "hi-en": ["fever", "bukhar"]
    },
    "cough": {
        "en": ["cough", "dry cough", "productive cough", "sputum"],
        "kn": ["ಕೆಮ್ಮು", "ಒಣ ಕೆಮ್ಮು", "ಕಫ"],
        "hi": ["खांसी", "सुखी खांसी", "बलगम"],
        "kn-en": ["cough", "kemmu"],
        "hi-en": ["cough", "khansi"]
    },
    "vomiting": {
        "en": ["vomiting", "nausea", "emesis"],
        "kn": ["ವಾಂತಿ", "ವಾಂತಿ ಬಂದಂತಾಗುತ್ತಿದೆ"],
        "hi": ["उल्टी", "मतली"],
        "kn-en": ["vomiting", "vaanti"],
        "hi-en": ["vomiting", "ulti"]
    },
    "chest_pain": {
        "en": ["chest pain", "chest tightness", "retrosternal burning"],
        "kn": ["ಎದೆ ನೋವು", "ಎದೆನೋವು", "ಎದೆಯಲ್ಲಿ ಉರಿ"],
        "hi": ["सीने में दर्द", "सीने में जलन"],
        "kn-en": ["chest pain", "chest tightness", "ede novu"],
        "hi-en": ["chest pain", "chest tightness", "seene mein dard", "seene me dard", "seene me jalan"]
    },
    "breathlessness": {
        "en": ["breathlessness", "shortness of breath", "dyspnea"],
        "kn": ["ಉಬ್ಬಸ", "ಉಸಿರಾಟದ ತೊಂದರೆ", "ಉಸಿರಾಟ ಕಷ್ಟ"],
        "hi": ["सांस फूलना", "सांस लेने में तकलीफ"],
        "kn-en": ["breathlessness", "breathing trouble", "shortness of breath"],
        "hi-en": ["breathlessness", "shortness of breath", "saans lene me takleef", "saans phoolna"]
    },
    "dizziness": {
        "en": ["dizziness", "lightheadedness", "vertigo"],
        "kn": ["ತಲೆಸುತ್ತು", "ತಲೆ ತಿರುಗುವುದು"],
        "hi": ["चक्कर आना", "चक्कर"],
        "kn-en": ["dizziness", "lightheadedness", "tale suthu"],
        "hi-en": ["dizziness", "lightheadedness", "chakkar"]
    },
    "diarrhea": {
        "en": ["diarrhea", "loose stools", "loose motions", "watery stools"],
        "kn": ["ಭೇದಿ", "ಹೊಟ್ಟೆ ಕೆಡುವುದು"],
        "hi": ["दस्त", "पतले दस्त"],
        "kn-en": ["diarrhea", "loose motion", "loose motions"],
        "hi-en": ["diarrhea", "loose motion", "loose motions", "dast"]
    },
    "stomach_pain": {
        "en": ["stomach pain", "abdominal pain", "tummy ache", "gastric pain"],
        "kn": ["ಹೊಟ್ಟೆ ನೋವು", "ಹೊಟ್ಟೆನೋವು"],
        "hi": ["पेट दर्द", "पेट में दर्द"],
        "kn-en": ["stomach pain", "abdominal pain", "hotte novu"],
        "hi-en": ["stomach pain", "pet dard", "pet me dard"]
    },
    "dysuria": {
        "en": ["burning urination", "dysuria", "painful urination"],
        "kn": ["ಮೂತ್ರದಲ್ಲಿ ಉರಿ"],
        "hi": ["पेशाब में जलन", "मूत्र में जलन"],
        "kn-en": ["burning urination", "dysuria", "urine uri"],
        "hi-en": ["burning urination", "dysuria", "peshab me jalan"]
    },
    "sore_throat": {
        "en": ["sore throat", "throat pain", "pain swallowing"],
        "kn": ["ಗಂಟಲು ನೋವು"],
        "hi": ["गले में दर्द", "गले में खराश"],
        "kn-en": ["throat pain", "sore throat"],
        "hi-en": ["throat pain", "sore throat", "gale me dard"]
    },
    "joint_pain": {
        "en": ["joint pain", "knee pain", "ankle pain", "neck pain", "wrist pain", "morning stiffness"],
        "kn": ["ಮೊಣಕಾಲು ನೋವು", "ಕೀಲು ನೋವು", "ಕುತ್ತಿಗೆ ನೋವು"],
        "hi": ["घुटने में दर्द", "जोड़ों का दर्द", "गर्दन में दर्द"],
        "kn-en": ["joint pain", "knee pain", "ankle pain", "neck pain"],
        "hi-en": ["joint pain", "knee pain", "ankle pain", "neck pain", "jodon me dard"]
    },
    "back_pain": {
        "en": ["back pain", "lower back pain", "back strain"],
        "kn": ["ಕೆಳಬೆನ್ನು ನೋವು", "ಸೊಂಟ ನೋವು"],
        "hi": ["कमर दर्द", "पीठ दर्द"],
        "kn-en": ["back pain", "lower back pain"],
        "hi-en": ["back pain", "kamar dard"]
    },
    "swelling": {
        "en": ["swelling", "edema"],
        "kn": ["ಊತ"],
        "hi": ["सूजन"],
        "kn-en": ["swelling", "edema", "ootha"],
        "hi-en": ["swelling", "sujan"]
    },
    "rash": {
        "en": ["skin rash", "rash", "itching", "hives"],
        "kn": ["ದದ್ದು", "ತುರಿಕೆ"],
        "hi": ["चकत्ते", "खुजली"],
        "kn-en": ["rash", "skin rash", "itching"],
        "hi-en": ["rash", "khujli", "chakatte"]
    },
    "fatigue": {
        "en": ["fatigue", "tiredness", "exhaustion", "weakness"],
        "kn": ["ಸುಸ್ತು"],
        "hi": ["कमजोरी", "थकान"],
        "kn-en": ["fatigue", "tiredness", "susthu"],
        "hi-en": ["fatigue", "kamzori", "thakan"]
    },
    "blurred_vision": {
        "en": ["blurred vision", "vision blur"],
        "kn": ["ದೃಷ್ಟಿ ಮಂದ"],
        "hi": ["धुंधला दिखना"],
        "kn-en": ["vision blur", "blurred vision"],
        "hi-en": ["vision blur", "dhundhla dikhna"]
    },
    "numbness": {
        "en": ["numbness", "tingling"],
        "kn": ["ಮರಗಟ್ಟುವುದು", "ಜುಮುಗುಡುವುದು"],
        "hi": ["सुन्नपन", "झुनझुनी"],
        "kn-en": ["numbness", "tingling"],
        "hi-en": ["numbness", "sunnpan"]
    },
    "bone_fracture": {
        "en": ["bone fracture", "fracture"],
        "kn": ["ಮೂಳೆ ಮುರಿತ"],
        "hi": ["हड्डी टूटना", "फ्रैक्चर"],
        "kn-en": ["bone fracture", "fracture"],
        "hi-en": ["bone fracture", "fracture"]
    },
    "hematuria": {
        "en": ["hematuria", "blood in urine"],
        "kn": ["ಮೂತ್ರದಲ್ಲಿ ರಕ್ತ"],
        "hi": ["पेशाब में खून"],
        "kn-en": ["hematuria", "blood in urine"],
        "hi-en": ["hematuria", "peshab me khoon"]
    },
    "hematochezia": {
        "en": ["blood in stool", "hematochezia", "melena"],
        "kn": ["ಮಲದಲ್ಲಿ ರಕ್ತ"],
        "hi": ["मल में खून"],
        "kn-en": ["blood in stool", "melena"],
        "hi-en": ["blood in stool", "tatti me khoon"]
    }
}

# Negation Lexicons (Literals to be boundary-wrapped)
NEGATION_PATTERNS = {
    "en_prefix": ["no", "not", "denies", "denied", "without", "negative for", "rules out", "rule out", "free of"],
    "en_postfix": ["absent", "not present", "resolved", "disappeared"],
    "kn_particle": ["ಇಲ್ಲ", "ಇಲ್ಲಾ", "ಆಗಿಲ್ಲ", "ಆಗುತ್ತಿಲ್ಲ", "ಇರುವುದಿಲ್ಲ", "ತೀವ್ರವಾಗಿಲ್ಲ", "ಲಕ್ಷಣಗಳಿಲ್ಲ"],
    "kn_en_postfix": ["illa", "aagthilla", "aagalla", "aagilla", "enu illa", "barta illa"],
    "hi_particle": ["नहीं है", "नहीं", "नहीं था", "नहीं थी", "नहीं हो रहा", "नहीं हुई", "नहीं हुआ", "बिलकुल नहीं", "नहीं आ रहा"],
    "hi_en_postfix": ["nahi hai", "nahi", "nahin", "nahi tha", "kuch nahi", "nahi ho raha", "nahi hain", "nahi hui"]
}

# Kannada Bound Morphological Verbal Negations (-illa fusions)
KANNADA_MORPHOLOGICAL_FUSIONS = [
    (r"(?:ದೃಷ್ಟಿ\s*)?ಮಂದವಾಗಿಲ್ಲ", "blurred_vision", "verbal_fusion_-illa"),
    (r"(?:ಕೈ\s*|ಕಾಲು\s*)?ಮರಗಟ್ಟಿಲ್ಲ", "numbness", "verbal_fusion_-illa"),
    (r"(?:ಹೊಟ್ಟೆ\s*ನೋವು\s*)?ತೀವ್ರವಾಗಿಲ್ಲ", "stomach_pain", "verbal_fusion_-illa"),
    (r"(?:ಮೂಳೆ\s*ಮುರಿತದ\s*)?ಲಕ್ಷಣಗಳಿಲ್ಲ", "bone_fracture", "nominal_fusion_-illa"),
    (r"ವಾಂತಿ\s*ಆಗುತ್ತಿಲ್ಲ", "vomiting", "continuous_negation"),
    (r"ಜ್ವರ\s*ಬಂದಿಲ್ಲ", "fever", "verbal_fusion_-illa")
]

# Affirmative Indicators
AFFIRMATIVE_PATTERNS = {
    "en": ["present", "reports", "experiencing", "complains of", "has", "have"],
    "kn": ["ಇದೆ", "ಆಗ್ತಿದೆ", "ಬರ್ತಿದೆ", "ಕಂಡುಬಂದಿದೆ"],
    "kn-en": ["ide", "aagide", "barta ide", "present ide"],
    "hi": ["है", "हो रहा है", "आ रहा है", "था"],
    "hi-en": ["hai", "ho raha hai", "aa raha hai", "present hai"]
}

# Epistemic Uncertainty Markers
UNCERTAINTY_PATTERNS = {
    "en": ["maybe", "possible", "possibly", "not sure", "suspected", "probable", "might have", "unconfirmed"],
    "kn": ["ಇರಬಹುದು", "ಅನ್ಸುತ್ತೆ", "ಶಂಕಿತ", "ಖಚಿತವಿಲ್ಲ", "ಗೊತ್ತಿಲ್ಲ"],
    "kn-en": ["maybe", "irbodu", "doubt ide", "not sure"],
    "hi": ["शायद", "हो सकता है", "संदेह", "पक्का नहीं है", "संभावित"],
    "hi-en": ["shayad", "doubt hai", "lag raha hai", "not sure"]
}

# Historical / Temporal Resolution Markers
HISTORICAL_PATTERNS = {
    "en": ["history of", "past history", "resolved", "has resolved", "cured", "in the past", "previously", "last week", "no longer"],
    "kn": ["ಹಿಂದೆ", "ಮುಂಚೆ", "ಹಿಂದಿನ ವಾರ", "ಹಿಂದೆ ಇತ್ತು", "ಗುಣವಾಗಿದೆ", "ಕಡಿಮೆ ಆಗಿದೆ"],
    "kn-en": ["last week tha", "previous", "resolve aagide", "cure aagide", "pehle tha"],
    "hi": ["पहले था", "पिछले हफ्ते", "पहले हुआ था", "ठीक हो गया", "ठीक हो चुका है", "बीते दिनों", "था"],
    "hi-en": ["pehle tha", "last week tha", "theek ho gaya", "resolve ho gaya", "tha"]
}

# Clause Delimiters:
# 1. Adversative conjunctions that separate opposing clinical propositions
# 2. Punctuation that ends or coordinates independent clauses
ADVERSATIVE_DELIMITERS = [
    # Explicit adversatives
    r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])(?:but|however|although|yet|lekin|adre|aadre)(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])",
    r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])(?:ಆದರೆ|ಆದ್ರೂ|ಆದ್ರೆ)(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])",
    r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])(?:लेकिन|परंतु|पर|मगर)(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])",
    # Coordinate conjunctions with additive scope
    r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])(?:and\s+also|aur\s+sath\s+me|mattu)(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])",
    # Punctuation boundaries
    r"[,;।\.\?!\|]"
]

# Duration Extraction Patterns (Ordered strictly from most specific to generic)
DURATION_PATTERNS: List[Tuple[str, str]] = [
    # 1. Kanglish / Hinglish affixed patterns (Must precede English to capture full token)
    (f"{BOUNDARY_LEFT}(\\d+)\\s*(?:days?\\s*inda|weeks?\\s*inda|months?\\s*inda){BOUNDARY_RIGHT}", "knen_duration"),
    (f"{BOUNDARY_LEFT}(?:yesterday\\s*inda|today\\s*inda|since\\s*yesterday){BOUNDARY_RIGHT}", "knen_anchor"),
    (f"{BOUNDARY_LEFT}(\\d+)\\s*(?:days?\\s*se|weeks?\\s*se|months?\\s*se){BOUNDARY_RIGHT}", "hien_duration"),
    (f"{BOUNDARY_LEFT}(?:kal\\s*se|aaj\\s*se){BOUNDARY_RIGHT}", "hien_anchor"),

    # 2. Native Kannada patterns
    (f"{BOUNDARY_LEFT}(\\d+|ಒಂದು|ಎರಡು|ಮೂರು|ನಾಲ್ಕು|ಐದು)\\s*(?:ದಿನಗಳಿಂದ|ವಾರಗಳಿಂದ|ತಿಂಗಳುಗಳಿಂದ){BOUNDARY_RIGHT}", "kn_duration"),
    (f"{BOUNDARY_LEFT}(?:ನಿನ್ನೆಯಿಂದ|ನಿನ್ನೆ\\s*ಇಂದ|ಇಂದು\\s*ಬೆಳಿಗ್ಗೆಯಿಂದ|ಇಂದಿನಿಂದ){BOUNDARY_RIGHT}", "kn_anchor"),

    # 3. Native Hindi patterns
    (f"{BOUNDARY_LEFT}(\\d+|एक|दो|तीन|चार|पांच)\\s*(?:दिनों?\\s*से|हफ्तों?\\s*से|महीनों?\\s*से){BOUNDARY_RIGHT}", "hi_duration"),
    (f"{BOUNDARY_LEFT}(?:कल\\s*से|आज\\s*सुबह\\s*से|परसों\\s*से){BOUNDARY_RIGHT}", "hi_anchor"),

    # 4. English patterns
    (f"{BOUNDARY_LEFT}(?:since\\s+yesterday|since\\s+morning|today|yesterday){BOUNDARY_RIGHT}", "en_anchor"),
    (f"{BOUNDARY_LEFT}for\\s+(\\d+|one|two|three|four|five)\\s*(?:days?|weeks?|months?){BOUNDARY_RIGHT}", "en_for_duration"),
    (f"{BOUNDARY_LEFT}(\\d+|one|two|three|four|five|six|seven|eight|nine|ten)\\s*(?:days?|weeks?|months?|hours?){BOUNDARY_RIGHT}", "en_duration")
]
