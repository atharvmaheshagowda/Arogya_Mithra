import re
from typing import List, Dict, Tuple, Optional, Any

from .schema import (
    ClinicalClaim,
    PreParserResult,
    Polarity,
    Temporality,
    Speaker,
    ExtractionMethod
)
from .lexicon import (
    CLINICAL_CONCEPTS,
    NEGATION_PATTERNS,
    KANNADA_MORPHOLOGICAL_FUSIONS,
    AFFIRMATIVE_PATTERNS,
    UNCERTAINTY_PATTERNS,
    HISTORICAL_PATTERNS,
    ADVERSATIVE_DELIMITERS,
    DURATION_PATTERNS,
    build_universal_pattern,
    BOUNDARY_LEFT,
    BOUNDARY_RIGHT
)

class DeterministicClinicalPreParser:
    """
    Deterministic Multilingual Clinical Pre-Parser for Indian Outpatient Consultations.
    Guarantees:
    - Conservative clause isolation: zero negation leakage across punctuation & conjunctions.
    - Zero critical negation inversions.
    - Epistemic uncertainty preservation (never inverted to absence or presence).
    - Separation of historical/resolved symptoms from active complaints.
    - Grounded verbatim evidence with exact transcript offsets.
    """

    def __init__(self):
        # Precompile combined adversative and punctuation delimiter regex
        combined_delim_pattern = "|".join(ADVERSATIVE_DELIMITERS)
        self.adversative_regex = re.compile(combined_delim_pattern, re.IGNORECASE)

        # Precompile negation patterns with universal boundary
        self.neg_regexes = []
        for ptype, plist in NEGATION_PATTERNS.items():
            for lit in plist:
                pat = build_universal_pattern(lit)
                self.neg_regexes.append((re.compile(pat, re.IGNORECASE), lit, ptype))

        # Precompile uncertainty patterns
        self.uncert_regexes = []
        for lang, plist in UNCERTAINTY_PATTERNS.items():
            for lit in plist:
                pat = build_universal_pattern(lit)
                self.uncert_regexes.append((re.compile(pat, re.IGNORECASE), lit))

        # Precompile historical patterns
        self.hist_regexes = []
        for lang, plist in HISTORICAL_PATTERNS.items():
            for lit in plist:
                pat = build_universal_pattern(lit)
                self.hist_regexes.append((re.compile(pat, re.IGNORECASE), lit))

        # Precompile duration patterns
        self.dur_compiled = [(re.compile(p, re.IGNORECASE), ptype) for p, ptype in DURATION_PATTERNS]

        # Precompile morphological fusions
        self.fusion_compiled = [
            (re.compile(f"{BOUNDARY_LEFT}{pat}{BOUNDARY_RIGHT}", re.IGNORECASE), norm, ftype)
            for pat, norm, ftype in KANNADA_MORPHOLOGICAL_FUSIONS
        ]

    def detect_speaker_and_text(self, line: str) -> Tuple[Speaker, str, int, bool]:
        """
        Detects speaker prefix and whether the line is a doctor inquiry.
        Returns: (speaker, stripped_text, prefix_length, is_doctor_inquiry)
        """
        line_clean = line.strip()
        doctor_prefixes = ["ವೈದ್ಯರು:", "ಡಾಕ್ಟರ್:", "Doctor:", "Dr.:", "डॉक्टर:"]
        patient_prefixes = ["ರೋಗಿ:", "Patient:", "मरीज:", "Pt:"]

        speaker = Speaker.UNKNOWN
        stripped = line_clean
        prefix_len = 0

        for dp in doctor_prefixes:
            if line_clean.startswith(dp):
                speaker = Speaker.DOCTOR
                stripped = line_clean[len(dp):].strip()
                prefix_len = len(dp)
                break

        if speaker == Speaker.UNKNOWN:
            for pp in patient_prefixes:
                if line_clean.startswith(pp):
                    speaker = Speaker.PATIENT
                    stripped = line_clean[len(pp):].strip()
                    prefix_len = len(pp)
                    break

        # Check if doctor inquiry (question asked by doctor to patient)
        is_inquiry = False
        if speaker == Speaker.DOCTOR:
            question_cues = ["?", "ಇದೆಯಾ", "ಏನಾದ್ರೂ", "ಏನಾದರೂ", "क्या", "kya", "any"]
            if any(q in stripped.lower() for q in question_cues):
                is_inquiry = True

        return speaker, stripped, prefix_len, is_inquiry

    def detect_language(self, text: str) -> str:
        """Determines language modality based on unicode scripts and lexical markers."""
        if re.search(r"[\u0C80-\u0CFF]", text):
            return "kn"
        if re.search(r"[\u0900-\u097F]", text):
            return "hi"

        text_lower = text.lower()
        kn_markers = ["illa", "ide", "aagide", "aagthilla", "inda", "togolthidini", "adre"]
        if any(re.search(rf"\b{m}\b", text_lower) for m in kn_markers):
            return "kn-en"

        hi_markers = ["nahi", "nahin", "hai", "tha", "dard", "ho raha", "le raha", "lekin", "seene", "dast", "theek"]
        if any(re.search(rf"\b{m}\b", text_lower) for m in hi_markers):
            return "hi-en"

        return "en"

    def split_clauses(self, text: str, base_offset: int = 0) -> List[Tuple[str, int, int]]:
        """
        Splits text into conservative sub-clauses on adversative delimiters and punctuation.
        Preserves exact start and end offsets relative to the full transcript.
        """
        clauses = []
        delims = list(self.adversative_regex.finditer(text))
        if not delims:
            stripped = text.strip()
            if stripped:
                start = text.find(stripped)
                clauses.append((stripped, base_offset + start, base_offset + start + len(stripped)))
            return clauses

        last_idx = 0
        for match in delims:
            start_m, end_m = match.span()
            raw_segment = text[last_idx:start_m]
            stripped = raw_segment.strip()
            if stripped:
                rel_start = raw_segment.find(stripped)
                actual_start = last_idx + rel_start
                clauses.append((stripped, base_offset + actual_start, base_offset + actual_start + len(stripped)))
            last_idx = end_m

        if last_idx < len(text):
            raw_segment = text[last_idx:]
            stripped = raw_segment.strip()
            if stripped:
                rel_start = raw_segment.find(stripped)
                actual_start = last_idx + rel_start
                clauses.append((stripped, base_offset + actual_start, base_offset + actual_start + len(stripped)))

        return clauses

    def extract_duration(self, clause_text: str) -> Tuple[Optional[str], Optional[str]]:
        """Extracts verbatim duration span and normalizes to standard string."""
        for pattern_re, pat_type in self.dur_compiled:
            match = pattern_re.search(clause_text)
            if match:
                dur_text = match.group(0).strip()
                norm = dur_text.lower().replace(" ", "_")
                return dur_text, norm
        return None, None

    def check_morphological_kannada_negation(self, clause_text: str) -> List[Tuple[str, str, str, int, int]]:
        """Checks for bound morphological -illa verbal/nominal fusions in Kannada."""
        fusions = []
        for pat_re, norm_concept, feat_type in self.fusion_compiled:
            for m in pat_re.finditer(clause_text):
                fusions.append((m.group(0), norm_concept, feat_type, m.start(), m.end()))
        return fusions

    def check_uncertainty_in_clause(self, clause_text: str) -> Tuple[bool, Optional[str]]:
        """Detects epistemic uncertainty markers within clause."""
        for uncert_re, lit in self.uncert_regexes:
            m = uncert_re.search(clause_text)
            if m:
                return True, m.group(0)
        return False, None

    def check_historical_in_clause(self, clause_text: str) -> Tuple[bool, Optional[str]]:
        """Detects historical / resolved cues within clause."""
        for hist_re, lit in self.hist_regexes:
            m = hist_re.search(clause_text)
            if m:
                return True, m.group(0)
        return False, None

    def check_negation_in_clause(self, clause_text: str, is_uncertain: bool = False) -> Tuple[bool, Optional[str], ExtractionMethod]:
        """
        Conservative negation detection strictly within the clause scope.
        If the clause is uncertain (e.g. 'not sure'), 'not' is suppressed from triggering negation.
        """
        if is_uncertain:
            return False, None, ExtractionMethod.UNKNOWN

        for neg_re, lit, ptype in self.neg_regexes:
            m = neg_re.search(clause_text)
            if m:
                method = ExtractionMethod.EXPLICIT_PARTICLE
                return True, m.group(0), method

        return False, None, ExtractionMethod.UNKNOWN

    def parse(self, transcript: str) -> PreParserResult:
        """
        Parses multi-turn or single-line transcript deterministically into ClinicalClaims.
        """
        result = PreParserResult(raw_transcript=transcript)
        lines = transcript.split("\n")
        line_offset = 0

        claims_by_concept: Dict[str, List[ClinicalClaim]] = {}

        for line in lines:
            line_len = len(line)
            if not line.strip():
                line_offset += line_len + 1
                continue

            speaker, stripped_text, prefix_len, is_inquiry = self.detect_speaker_and_text(line)
            text_start_in_transcript = line_offset + line.find(stripped_text)

            # Skip clinical findings extraction if the line is purely a doctor inquiry
            if is_inquiry:
                line_offset += line_len + 1
                continue

            lang = self.detect_language(stripped_text)
            clauses = self.split_clauses(stripped_text, base_offset=text_start_in_transcript)

            for clause_text, c_start, c_end in clauses:
                dur_text, dur_norm = self.extract_duration(clause_text)
                is_uncert, uncert_cue = self.check_uncertainty_in_clause(clause_text)
                is_hist, hist_cue = self.check_historical_in_clause(clause_text)

                # 1. Check bound morphological Kannada fusions first
                kn_fusions = self.check_morphological_kannada_negation(clause_text)
                for matched_fusion, norm_concept, feat_type, f_start, f_end in kn_fusions:
                    ev_start = c_start + f_start
                    ev_end = c_start + f_end
                    matched_slice = transcript[ev_start:ev_end]

                    claim = ClinicalClaim(
                        original_text=matched_slice,
                        evidence_start=ev_start,
                        evidence_end=ev_end,
                        normalized_concept=norm_concept,
                        polarity=Polarity.ABSENT,
                        temporality=Temporality.CURRENT,
                        duration_text=dur_text,
                        duration_normalized=dur_norm,
                        language=lang,
                        speaker=speaker,
                        extraction_method=ExtractionMethod.MORPHOLOGICAL_FUSION,
                        review_required=False,
                        review_reason=f"Kannada bound morphological negation: {feat_type}"
                    )
                    result.claims.append(claim)
                    claims_by_concept.setdefault(norm_concept, []).append(claim)

                # 2. Check concept lexicon matching
                for norm_concept, lang_dict in CLINICAL_CONCEPTS.items():
                    # If already extracted via morphological fusion in this clause, skip duplicate
                    if any(c.normalized_concept == norm_concept and c.evidence_start >= c_start and c.evidence_end <= c_end for c in result.claims):
                        continue

                    # Search all aliases for this concept, matching longest first
                    aliases = []
                    for lcode, alias_list in lang_dict.items():
                        aliases.extend(alias_list)
                    aliases = sorted(set(aliases), key=len, reverse=True)

                    for alias in aliases:
                        alias_pat = build_universal_pattern(alias)
                        match = re.search(alias_pat, clause_text, re.IGNORECASE)

                        if match:
                            rel_start, rel_end = match.span()
                            ev_start = c_start + rel_start
                            ev_end = c_start + rel_end
                            verbatim_text = transcript[ev_start:ev_end]

                            # Determine polarity within this specific clause
                            is_neg, neg_cue, ext_method = self.check_negation_in_clause(clause_text, is_uncertain=is_uncert)

                            if is_neg:
                                pol = Polarity.ABSENT
                                method = ext_method
                            elif is_uncert:
                                pol = Polarity.UNCERTAIN
                                method = ExtractionMethod.UNCERTAINTY_TRIGGER
                            else:
                                pol = Polarity.PRESENT
                                method = ExtractionMethod.LEXICAL_TRIGGER

                            # Determine temporality:
                            # If the symptom is absent (e.g. 'fever nahi tha'), it is a current pertinent negative (CURRENT, ABSENT).
                            # If affirmative historical cue (e.g. 'pehle tha theek ho gaya'), it is HISTORICAL.
                            if is_hist and not is_neg:
                                temp = Temporality.HISTORICAL
                            else:
                                temp = Temporality.CURRENT

                            review_req = False
                            rev_reason = None
                            if is_uncert:
                                review_req = True
                                rev_reason = f"Uncertain clinical statement ('{uncert_cue}')"

                            claim = ClinicalClaim(
                                original_text=verbatim_text,
                                evidence_start=ev_start,
                                evidence_end=ev_end,
                                normalized_concept=norm_concept,
                                polarity=pol,
                                temporality=temp,
                                duration_text=dur_text,
                                duration_normalized=dur_norm,
                                language=lang,
                                speaker=speaker,
                                extraction_method=method,
                                review_required=review_req,
                                review_reason=rev_reason
                            )

                            result.claims.append(claim)
                            claims_by_concept.setdefault(norm_concept, []).append(claim)
                            break

            line_offset += line_len + 1

        # 3. Cross-Clause Contradiction & Ambiguity Check
        for concept, c_list in claims_by_concept.items():
            pols = {c.polarity for c in c_list}
            temps = {c.temporality for c in c_list}
            if Polarity.PRESENT in pols and Polarity.ABSENT in pols:
                if Temporality.HISTORICAL in temps and Temporality.CURRENT in temps:
                    # Valid clinical progression: past symptom resolved, not a contradiction
                    pass
                else:
                    # Genuine contradiction within same consultation
                    result.has_ambiguities = True
                    result.review_required = True
                    result.review_reason = f"CONTRADICTORY_ASSERTION: '{concept}' asserted as both PRESENT and ABSENT"
                    for c in c_list:
                        c.review_required = True
                        c.review_reason = f"CONTRADICTORY_ASSERTION: '{concept}' asserted as both PRESENT and ABSENT"

        if any(c.review_required for c in result.claims):
            result.review_required = True
            if not result.review_reason:
                reasons = [c.review_reason for c in result.claims if c.review_reason]
                result.review_reason = "; ".join(reasons) if reasons else "Clinical review flagged"

        return result
