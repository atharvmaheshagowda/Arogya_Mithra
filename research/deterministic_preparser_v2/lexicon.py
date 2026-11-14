import re
from typing import Dict, List, Tuple

# Universal Indic & ASCII word boundary anchors
BOUNDARY_LEFT = r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])"
BOUNDARY_RIGHT = r"(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])"

def build_universal_pattern(literal: str) -> str:
    """Wraps literal phrase with script-aware boundary anchors and flexible whitespace."""
    # Strip any accidental \b
    clean_lit = re.sub(r"\\b", "", literal).strip()
    parts = [re.escape(p) for p in clean_lit.split()]
    inner = r"\s+".join(parts)
    return f"{BOUNDARY_LEFT}{inner}{BOUNDARY_RIGHT}"

# Multilingual Symptom Dictionary
CLINICAL_CONCEPTS: Dict[str, Dict[str, List[str]]] = {
    "headache": {
        "en": ["severe headache", "headache", "head pain", "migraine", "severe migraine"],
        "kn": ["ತಲೆನೋವು", "ತಲೆ ನೋವು"],
        "hi": ["सिरदर्द", "सिर दर्द", "सर दर्द"],
        "kn-en": ["headache", "head pain", "tale novu", "tale nov"],
        "hi-en": ["headache", "sirdard", "sir dard", "sar dard", "sirdardd"]
    },
    "fever": {
        "en": ["high fever", "mild fever", "fever", "chills", "pyrexia", "high temperature", "febrile", "feverish"],
        "kn": ["ಜ್ವರ", "ಚಳಿ ಜ್ವರ", "ಜ್ವರವಿಲ್ಲ", "ಜ್ವರಬಂದಿಲ್ಲ"],
        "hi": ["बुखार", "ताप", "तेज बुखार", "हल्का बुखार"],
        "kn-en": ["high fever", "fever", "jwara"],
        "hi-en": ["high fever", "fever", "bukhar"]
    },
    "cough": {
        "en": ["productive cough", "dry cough", "cough", "sputum", "coughing"],
        "kn": ["ಕೆಮ್ಮು", "ಒಣ ಕೆಮ್ಮು", "ಕಫ"],
        "hi": ["खांसी", "सुखी खांसी", "बलगम"],
        "kn-en": ["cough", "dry cough", "kemmu"],
        "hi-en": ["cough", "dry cough", "khansi"]
    },
    "vomiting": {
        "en": ["vomiting", "nausea", "emesis"],
        "kn": ["ವಾಂತಿ", "ವಾಂತಿಯಾಗುತ್ತಿಲ್ಲ", "ವಾಂತಿ ಬಂದಂತಾಗುತ್ತಿದೆ"],
        "hi": ["उल्टी", "मतली"],
        "kn-en": ["vomiting", "womiting", "vaanti"],
        "hi-en": ["vomiting", "ulti"]
    },
    "chest_pain": {
        "en": ["severe chest pain", "chest pain", "chest tightness", "retrosternal burning", "retrosternal chest pain"],
        "kn": ["ಎದೆ ನೋವು", "ಎದೆನೋವು", "ಎದೆಯಲ್ಲಿ ಉರಿ"],
        "hi": ["सीने में दर्द", "सीने में जलन", "छाती में दर्द"],
        "kn-en": ["chest pain", "chest tightness", "chest burning", "ede novu"],
        "hi-en": ["chest pain", "chest tightness", "seene mein dard", "seene me dard", "seene me jalan", "chhati me dard", "chhati dard"]
    },
    "breathlessness": {
        "en": ["shortness of breath", "breathlessness", "dyspnea", "breathing difficulty"],
        "kn": ["ಉಬ್ಬಸ", "ಉಸಿರಾಟದ ತೊಂದರೆ", "ಉಸಿರಾಟ ಕಷ್ಟ"],
        "hi": ["सांस फूलना", "सांस लेने में तकलीफ", "सांस फूलने"],
        "kn-en": ["breathlessness", "breathing trouble", "shortness of breath"],
        "hi-en": ["breathlessness", "shortness of breath", "saans lene me takleef", "saans phoolna"]
    },
    "dizziness": {
        "en": ["dizziness", "lightheadedness", "vertigo", "fainting"],
        "kn": ["ತಲೆಸುತ್ತು", "ತಲೆ ತಿರುಗುವುದು", "ಕಣ್ಣು ಕತ್ತಲೆ"],
        "hi": ["चक्कर आना", "चक्कर"],
        "kn-en": ["dizziness", "lightheadedness", "tale suthu"],
        "hi-en": ["dizziness", "lightheadedness", "chakkar"]
    },
    "diarrhea": {
        "en": ["loose stools", "loose motions", "diarrhea", "watery stools"],
        "kn": ["ಭೇದಿ", "ಹೊಟ್ಟೆ ಕೆಡುವುದು"],
        "hi": ["पतले दस्त", "दस्त"],
        "kn-en": ["loose motions", "loose motion", "diarrhea"],
        "hi-en": ["loose motions", "loose motion", "diarrhea", "dast"]
    },
    "stomach_pain": {
        "en": ["severe stomach pain", "stomach pain", "abdominal pain", "tummy ache", "gastric pain"],
        "kn": ["ಹೊಟ್ಟೆ ನೋವು", "ಹೊಟ್ಟೆನೋವು", "ಹೊಟ್ಟೆಯಲ್ಲಿ ನೋವು"],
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
        "en": ["severe sore throat", "sore throat", "throat pain", "tonsillitis", "pain swallowing"],
        "kn": ["ಗಂಟಲು ನೋವು"],
        "hi": ["गले में खराश", "गले में दर्द"],
        "kn-en": ["throat pain", "sore throat"],
        "hi-en": ["throat pain", "sore throat", "gale me dard", "gale me kharash"]
    },
    "joint_pain": {
        "en": ["joint pain", "knee pain", "ankle pain", "neck pain", "wrist pain", "morning stiffness"],
        "kn": ["ಮೊಣಕಾಲು ನೋವು", "ಕೀಲು ನೋವು", "ಕುತ್ತಿಗೆ ನೋವು", "ಹಿಮ್ಮಡಿ ನೋವು"],
        "hi": ["घुटने में दर्द", "जोड़ों का दर्द", "गर्दन में दर्द"],
        "kn-en": ["joint pain", "knee pain", "ankle pain", "neck pain"],
        "hi-en": ["joint pain", "knee pain", "ankle pain", "neck pain", "jodon me dard"]
    },
    "back_pain": {
        "en": ["upper back pain", "lower back pain", "back pain", "back strain"],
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
        "en": ["skin rash", "rash", "hives", "itching"],
        "kn": ["ದದ್ದು", "ತುರಿಕೆ"],
        "hi": ["चकत्ते", "खुजली"],
        "kn-en": ["rash", "skin rash", "itching"],
        "hi-en": ["rash", "khujli", "chakatte"]
    },
    "fatigue": {
        "en": ["weakness", "fatigue", "tiredness", "exhaustion", "general malaise"],
        "kn": ["ಸುಸ್ತು"],
        "hi": ["कमजोरी", "थकान", "बेचैनी"],
        "kn-en": ["fatigue", "tiredness", "susthu", "weakness"],
        "hi-en": ["fatigue", "kamzori", "thakan", "weakness"]
    },
    "blurred_vision": {
        "en": ["blurred vision", "vision blur"],
        "kn": ["ದೃಷ್ಟಿ ಮಂದ", "ದೃಷ್ಟಿಮಂದವಾಗಿಲ್ಲ"],
        "hi": ["धुंधला दिखना"],
        "kn-en": ["vision blur", "blurred vision"],
        "hi-en": ["vision blur", "dhundhla dikhna"]
    },
    "numbness": {
        "en": ["numbness", "tingling"],
        "kn": ["ಮರಗಟ್ಟುವುದು", "ಜುಮುಗುಡುವುದು", "ಮರಗಟ್ಟಿಲ್ಲ"],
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

# Remediation 2 — Affirmative Idioms and Certainty Boosters
AFFIRMATIVE_IDIOMS: List[str] = [
    "there is no doubt",
    "no doubt",
    "without doubt",
    "no question",
    "not more than",
    "not less than",
    "certainly not without",
    "not at all feeling well",
    "isme koi shak nahi hai",
    "isme koi shak nahi",
    "koi shak nahi hai",
    "koi shak nahi",
    "shak nahi hai",
    "kisi bhi shak ke bina",
    "yaavude sandeha illa",
    "sandeha illa",
    "illa andre hege",
    "doubt enu illa"
]

# Remediation 3 — Kinship and Third-Party Subject Targets
KINSHIP_TARGETS: List[Tuple[str, str]] = [
    ("my mother", "MOTHER"),
    ("my mom", "MOTHER"),
    ("mother", "MOTHER"),
    ("mom", "MOTHER"),
    ("ನಮ್ಮ ತಾಯಿಗೆ", "MOTHER"),
    ("ತಾಯಿಗೆ", "MOTHER"),
    ("ಅಮ್ಮನಿಗೆ", "MOTHER"),
    ("ಅಮ್ಮಗೆ", "MOTHER"),
    ("namma ammage", "MOTHER"),
    ("ammage", "MOTHER"),
    ("मेरी माँ", "MOTHER"),
    ("मेरी मां", "MOTHER"),
    ("माताजी", "MOTHER"),
    ("मेरी मम्मी", "MOTHER"),
    ("mummy ko", "MOTHER"),
    ("mother ko", "MOTHER"),

    ("my father", "FATHER"),
    ("my dad", "FATHER"),
    ("father", "FATHER"),
    ("dad", "FATHER"),
    ("ನಮ್ಮ ತಂದೆಗೆ", "FATHER"),
    ("ತಂದೆಗೆ", "FATHER"),
    ("ಅಪ್ಪನಿಗೆ", "FATHER"),
    ("ಅಪ್ಪಗೆ", "FATHER"),
    ("namma appage", "FATHER"),
    ("thandege", "FATHER"),
    ("मेरे पिता", "FATHER"),
    ("पिताजी", "FATHER"),
    ("papa ko", "FATHER"),
    ("pitaji ko", "FATHER"),
    ("father ko", "FATHER"),

    ("my husband", "SPOUSE"),
    ("my wife", "SPOUSE"),
    ("husband", "SPOUSE"),
    ("wife", "SPOUSE"),
    ("spouse", "SPOUSE"),
    ("ನನ್ನ ಪತಿಗೆ", "SPOUSE"),
    ("ನನ್ನ ಪತ್ನಿಗೆ", "SPOUSE"),
    ("ಗಂಡನಿಗೆ", "SPOUSE"),
    ("ಹೆಂಡತಿಗೆ", "SPOUSE"),
    ("husband ge", "SPOUSE"),
    ("wife ge", "SPOUSE"),
    ("मेरे पति", "SPOUSE"),
    ("मेरी पत्नी", "SPOUSE"),
    ("husband ko", "SPOUSE"),
    ("patni ko", "SPOUSE"),

    ("my child", "CHILD"),
    ("my baby", "CHILD"),
    ("my son", "CHILD"),
    ("my daughter", "CHILD"),
    ("child", "CHILD"),
    ("baby", "CHILD"),
    ("son", "CHILD"),
    ("daughter", "CHILD"),
    ("ನನ್ನ ಮಗುವಿಗೆ", "CHILD"),
    ("ಮಗುವಿಗೆ", "CHILD"),
    ("ಮಗನಿಗೆ", "CHILD"),
    ("ಮಗಳಿಗೆ", "CHILD"),
    ("my child ge", "CHILD"),
    ("maguvige", "CHILD"),
    ("मेरे बच्चे", "CHILD"),
    ("मेरा बेटा", "CHILD"),
    ("मेरी बेटी", "CHILD"),
    ("bachha", "CHILD"),
    ("bache ko", "CHILD"),
    ("my child ko", "CHILD"),

    ("my brother", "THIRD_PARTY"),
    ("my sister", "THIRD_PARTY"),
    ("relative", "THIRD_PARTY"),
    ("attendant", "THIRD_PARTY"),
    ("ಅಣ್ಣನಿಗೆ", "THIRD_PARTY"),
    ("ತಮ್ಮನಿಗೆ", "THIRD_PARTY"),
    ("ಅಕ್ಕನಿಗೆ", "THIRD_PARTY"),
    ("ತಂಗಿಗೆ", "THIRD_PARTY"),
    ("ಸಂಬಂಧಿಕರಿಗೆ", "THIRD_PARTY"),
    ("भाई को", "THIRD_PARTY"),
    ("बहन को", "THIRD_PARTY"),
    ("रिश्तेदार", "THIRD_PARTY")
]

# Remediation 1 — Directional Negation Patterns
# PREFIX: Scans ONLY FORWARD
PREFIX_NEGATION_PATTERNS = {
    "en": ["no", "not", "denies", "denied", "without", "negative for", "rules out", "rule out", "free of"],
    "hi": ["नहीं", "बिना", "nahi", "bina"]
}

# POSTFIX: Scans ONLY BACKWARD
POSTFIX_NEGATION_PATTERNS = {
    "kn": ["ಇಲ್ಲ", "ಇಲ್ಲಾ", "ಆಗಿಲ್ಲ", "ಆಗುತ್ತಿಲ್ಲ", "ಇರುವುದಿಲ್ಲ", "ತೀವ್ರವಾಗಿಲ್ಲ", "ಲಕ್ಷಣಗಳಿಲ್ಲ", "ಲಕ್ಷಣಗಳು ಇಲ್ಲ", "ಬಂದಿಲ್ಲ"],
    "kn-en": ["illa", "aagthilla", "aagalla", "aagilla", "enu illa", "barta illa", "feverilla"],
    "hi": ["नहीं है", "नहीं था", "नहीं थी", "नहीं हो रहा", "नहीं हुई", "नहीं हुआ", "बिलकुल नहीं", "नहीं आ रहा", "कुछ नहीं"],
    "hi-en": ["nahi hai", "nahi", "nahin", "nahi tha", "kuch nahi", "nahi ho raha", "nahi hain", "nahi hui", "aa nahi raha"],
    "en": ["absent", "not present", "disappeared"]
}

# Remediation 7 — Kannada Morphological Fusions with Whitespace Tolerance & ASR Homophones
KANNADA_MORPHOLOGICAL_FUSIONS = [
    (r"(?:ದೃಷ್ಟಿ\s*)?ಮಂದ\s*ವಾಗಿಲ್ಲ", "blurred_vision", "verbal_fusion_-illa"),
    (r"(?:ಕೈ\s*|ಕಾಲು\s*)?ಮರಗಟ್ಟ\s*ಿಲ್ಲ", "numbness", "verbal_fusion_-illa"),
    (r"(?:ಹೊಟ್ಟೆ\s*ನೋವು\s*)?ತೀವ್ರ\s*ವಾಗಿಲ್ಲ", "stomach_pain", "verbal_fusion_-illa"),
    (r"(?:ಮೂಳೆ\s*ಮುರಿತದ\s*)?ಲಕ್ಷಣಗಳ\s*ಿಲ್ಲ|ಲಕ್ಷಣಗಳು\s*ಇಲ್ಲ", "bone_fracture", "nominal_fusion_-illa"),
    (r"ವಾಂತಿ\s*ಆಗುತ್ತ\s*ಿಲ್ಲ|ವಾಂತಿಯಾಗುತ್ತಿಲ್ಲ", "vomiting", "continuous_negation"),
    (r"ಜ್ವರ\s*ಬಂದಿಲ್ಲ|ಜ್ವರಬಂದಿಲ್ಲ", "fever", "verbal_fusion_-illa"),
    (r"ಜ್ವರವಿಲ್ಲ|ಜ್ವರ\s*ವಿಲ್ಲ", "fever", "sandhi_negation"),
    (r"\bfeverilla\b", "fever", "token_fusion_illa")
]

# Remediation 4 — Uncertainty Markers
UNCERTAINTY_PATTERNS = {
    "en": [
        "might have", "may have", "suspect", "suspected", "possibly", "possible",
        "maybe", "not sure", "unconfirmed", "probable", "doubt", "doubtfully"
    ],
    "kn": [
        "ಇರಬಹುದು", "ಅನ್ಸುತ್ತೆ", "ಶಂಕಿತ", "ಖಚಿತವಿಲ್ಲ", "ಗೊತ್ತಿಲ್ಲ",
        "irbodu", "doubt ide", "not sure", "ansutthe"
    ],
    "hi": [
        "शायद", "हो सकता है", "संदेह", "पक्का नहीं है", "संभावित",
        "लग रहा है", "लग रही है", "लग रहे हैं", "अजीब", "बेचैनी",
        "doubt hai", "shayad", "doubt lag raha hai", "ho sakti hai",
        "lag rahi hai", "lag raha hai"
    ]
}

# Remediation 5 — Historical Markers (Pure temporal progression; NOT negation)
HISTORICAL_PATTERNS = {
    "en": [
        "in the past", "previously", "history of", "past history",
        "last week", "last month", "last year", "no longer",
        "has resolved", "resolved", "cured"
    ],
    "kn": [
        "ಹಿಂದೆ", "ಮುಂಚೆ", "ಹಿಂದಿನ ವಾರ", "ಹಿಂದೆ ಇತ್ತು", "ಗುಣವಾಗಿದೆ", "ಕಡಿಮೆ ಆಗಿದೆ",
        "last week tha", "previous", "resolve aagide", "cure aagide"
    ],
    "hi": [
        "पहले था", "पिछले हफ्ते", "पहले हुआ था", "ठीक हो गया", "ठीक हो चुका है",
        "बीते दिनों", "pehle tha", "theek ho gaya", "resolve ho gaya"
    ]
}

# Remediation 6 — Self-Correction / Retraction Triggers
SELF_CORRECTION_PATTERNS = [
    "oh wait", "sorry", "correction", "no wait",
    "illa illa", "wait illa",
    "are nahi", "nahi nahi", "maaf kijiye"
]

# Remediation 8 — Hypothetical Conditionals
CONDITIONAL_PATTERNS = [
    "if", "in case", "unless",
    "agar", "अगर", "यदि",
    "ಬರದಿದ್ದರೆ", "ಆದರೆ ಮತ್ತೆ", "aadre matthe", "barlilla andre", "start aadre"
]

# Clause Delimiters
ADVERSATIVE_DELIMITERS = [
    r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])(?:but|however|although|yet|lekin|adre|aadre)(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])",
    r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])(?:ಆದರೆ|ಆದ್ರೂ|ಆದ್ರೆ)(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])",
    r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])(?:लेकिन|परंतु|पर|मगर)(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])",
    r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])(?:and\s+also|aur\s+sath\s+me|mattu)(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])",
    r"[,;।\.\?!\|]",
    r"\.{2,}"
]

# Duration Extraction Regex Patterns
DURATION_PATTERNS: List[Tuple[str, str]] = [
    (f"{BOUNDARY_LEFT}(\\d+)\\s*(?:days?\\s*inda|weeks?\\s*inda|months?\\s*inda){BOUNDARY_RIGHT}", "knen_duration"),
    (f"{BOUNDARY_LEFT}(?:yesterday\\s*inda|today\\s*inda|since\\s*yesterday){BOUNDARY_RIGHT}", "knen_anchor"),
    (f"{BOUNDARY_LEFT}(\\d+)\\s*(?:days?\\s*se|weeks?\\s*se|months?\\s*se){BOUNDARY_RIGHT}", "hien_duration"),
    (f"{BOUNDARY_LEFT}(?:kal\\s*se|aaj\\s*se){BOUNDARY_RIGHT}", "hien_anchor"),
    (f"{BOUNDARY_LEFT}(\\d+|ಒಂದು|ಎರಡು|ಮೂರು|ನಾಲ್ಕು|ಐದು)\\s*(?:ದಿನಗಳಿಂದ|ವಾರಗಳಿಂದ|ತಿಂಗಳುಗಳಿಂದ){BOUNDARY_RIGHT}", "kn_duration"),
    (f"{BOUNDARY_LEFT}(?:ನಿನ್ನೆಯಿಂದ|ನಿನ್ನೆ\\s*ಇಂದ|ಇಂದು\\s*ಬೆಳಿಗ್ಗೆಯಿಂದ|ಇಂದಿನಿಂದ){BOUNDARY_RIGHT}", "kn_anchor"),
    (f"{BOUNDARY_LEFT}(\\d+|एक|दो|तीन|चार|पांच)\\s*(?:दिनों?\\s*से|हफ्तों?\\s*से|महीनों?\\s*से){BOUNDARY_RIGHT}", "hi_duration"),
    (f"{BOUNDARY_LEFT}(?:कल\\s*से|आज\\s*सुबह\\s*से|परसों\\s*से){BOUNDARY_RIGHT}", "hi_anchor"),
    (f"{BOUNDARY_LEFT}for\\s+(?:not\\s+more\\s+than|not\\s+less\\s+than)?\\s*(\\d+|one|two|three|four|five)\\s*(?:days?|weeks?|months?){BOUNDARY_RIGHT}", "en_for_duration"),
    (f"{BOUNDARY_LEFT}(?:since\\s+morning|since\\s+yesterday){BOUNDARY_RIGHT}", "en_since_anchor"),
    (f"{BOUNDARY_LEFT}(?:today|yesterday){BOUNDARY_RIGHT}", "en_anchor"),
    (f"{BOUNDARY_LEFT}(\\d+|one|two|three|four|five|six|seven|eight|nine|ten)\\s*(?:days?|weeks?|months?|hours?){BOUNDARY_RIGHT}", "en_duration")
]
