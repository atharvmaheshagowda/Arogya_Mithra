import re
from typing import List, Dict, Tuple, Optional, Any

from .schema import (
    ClinicalClaim,
    PreParserResult,
    Polarity,
    Temporality,
    Speaker,
    AttributionTarget,
    AssertionStatus,
    ExtractionMethod
)
from .lexicon import (
    CLINICAL_CONCEPTS,
    PREFIX_NEGATION_PATTERNS,
    POSTFIX_NEGATION_PATTERNS,
    AFFIRMATIVE_IDIOMS,
    KINSHIP_TARGETS,
    CONDITIONAL_PATTERNS,
    SELF_CORRECTION_PATTERNS,
    KANNADA_MORPHOLOGICAL_FUSIONS,
    UNCERTAINTY_PATTERNS,
    HISTORICAL_PATTERNS,
    ADVERSATIVE_DELIMITERS,
    DURATION_PATTERNS,
    build_universal_pattern,
    BOUNDARY_LEFT,
    BOUNDARY_RIGHT
)

class DeterministicClinicalPreParserV2:
    """
    Deterministic Multilingual Clinical Pre-Parser (V2 — Safety Remediated).
    Guarantees:
    - Directional negation scoping (prefix scans forward, postfix scans backward).
    - Masking of affirmative idioms ('no doubt', 'koi shak nahi', 'not more than').
    - Disambiguation of third-party kinship claims (mother, father, child, spouse).
    - Preservation of historical resolved status without polarity corruption.
    - Strict epistemic uncertainty preservation.
    - Self-correction and retraction detection.
    - Tolerant ASR spacing for bound morphological negations.
    - Safety-first review escalation on trailing or ambiguous text.
    - 100% verbatim evidence span provenance.
    """

    def __init__(self):
        # Combined delimiter regex
        combined_delim_pattern = "|".join(ADVERSATIVE_DELIMITERS)
        self.adversative_regex = re.compile(combined_delim_pattern, re.IGNORECASE)

        # Precompile affirmative idioms with universal boundaries
        self.idiom_regexes = [re.compile(build_universal_pattern(p), re.IGNORECASE) for p in AFFIRMATIVE_IDIOMS]

        # Kinship regexes
        self.kinship_regexes = [(re.compile(build_universal_pattern(p), re.IGNORECASE), target) for p, target in KINSHIP_TARGETS]

        # Conditional regexes
        self.conditional_regexes = [re.compile(build_universal_pattern(p), re.IGNORECASE) for p in CONDITIONAL_PATTERNS]

        # Self-correction regexes
        self.correction_regexes = [re.compile(build_universal_pattern(p), re.IGNORECASE) for p in SELF_CORRECTION_PATTERNS]

        # Directional Negation Regexes
        self.prefix_neg_regexes = []
        for lang, plist in PREFIX_NEGATION_PATTERNS.items():
            for lit in plist:
                pat = build_universal_pattern(lit)
                self.prefix_neg_regexes.append((re.compile(pat, re.IGNORECASE), lit))

        self.postfix_neg_regexes = []
        for lang, plist in POSTFIX_NEGATION_PATTERNS.items():
            for lit in plist:
                pat = build_universal_pattern(lit)
                self.postfix_neg_regexes.append((re.compile(pat, re.IGNORECASE), lit))

        # Uncertainty Regexes
        self.uncert_regexes = []
        for lang, plist in UNCERTAINTY_PATTERNS.items():
            for lit in plist:
                pat = build_universal_pattern(lit)
                self.uncert_regexes.append((re.compile(pat, re.IGNORECASE), lit))

        # Historical Regexes
        self.hist_regexes = []
        for lang, plist in HISTORICAL_PATTERNS.items():
            for lit in plist:
                pat = build_universal_pattern(lit)
                self.hist_regexes.append((re.compile(pat, re.IGNORECASE), lit))

        # Duration Regexes
        self.dur_compiled = [(re.compile(p, re.IGNORECASE), ptype) for p, ptype in DURATION_PATTERNS]

        # Morphological Fusions (with whitespace tolerance)
        self.fusion_compiled = [
            (re.compile(f"{BOUNDARY_LEFT}{pat}{BOUNDARY_RIGHT}", re.IGNORECASE), norm, ftype)
            for pat, norm, ftype in KANNADA_MORPHOLOGICAL_FUSIONS
        ]

    def detect_speaker_and_text(self, line: str) -> Tuple[Speaker, str, int, bool]:
        """Detects speaker prefix. Defaults to PATIENT for single-turn consultations."""
        line_clean = line.strip()
        doctor_prefixes = ["ವೈದ್ಯರು:", "ಡಾಕ್ಟರ್:", "Doctor:", "Dr.:", "डॉक्टर:"]
        patient_prefixes = ["ರೋಗಿ:", "Patient:", "मरीज:", "Pt:"]
        attendant_prefixes = ["Attendant:", "ಸಹಾಯಕರು:"]

        for dp in doctor_prefixes:
            if line_clean.startswith(dp):
                stripped = line_clean[len(dp):].strip()
                is_inquiry = any(q in stripped.lower() for q in ["?", "ಇದೆಯಾ", "ಏನಾದ್ರೂ", "ಏನಾದರೂ", "क्या", "kya", "any"])
                return Speaker.DOCTOR, stripped, len(dp), is_inquiry

        for ap in attendant_prefixes:
            if line_clean.startswith(ap):
                return Speaker.ATTENDANT, line_clean[len(ap):].strip(), len(ap), False

        for pp in patient_prefixes:
            if line_clean.startswith(pp):
                return Speaker.PATIENT, line_clean[len(pp):].strip(), len(pp), False

        return Speaker.PATIENT, line_clean, 0, False

    def detect_language(self, text: str) -> str:
        """Determines language modality based on unicode scripts and lexical markers."""
        if re.search(r"[\u0C80-\u0CFF]", text):
            if re.search(r"[a-zA-Z]", text):
                return "kn-en"
            return "kn"
        if re.search(r"[\u0900-\u097F]", text):
            if re.search(r"[a-zA-Z]", text):
                return "hi-en"
            return "hi"

        text_lower = text.lower()
        kn_markers = ["illa", "ide", "aagide", "aagthilla", "inda", "togolthidini", "adre"]
        if any(re.search(rf"\b{m}\b", text_lower) for m in kn_markers):
            return "kn-en"

        hi_markers = ["nahi", "nahin", "hai", "tha", "dard", "ho raha", "le raha", "lekin", "seene", "dast", "theek"]
        if any(re.search(rf"\b{m}\b", text_lower) for m in hi_markers):
            return "hi-en"

        return "en"

    def mask_affirmative_idioms(self, text: str) -> Tuple[str, List[Tuple[int, int, str]]]:
        """
        Remediation 2: Masks affirmative idioms with whitespace so contained negation tokens
        cannot cause false polarity inversions, while maintaining exact character length & indices.
        """
        masked = list(text)
        idiom_spans = []
        for regex in self.idiom_regexes:
            for match in regex.finditer(text):
                s, e = match.span()
                idiom_spans.append((s, e, match.group(0)))
                for idx in range(s, e):
                    masked[idx] = " "
        return "".join(masked), idiom_spans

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

    def detect_attribution(self, clause_text: str) -> Tuple[AttributionTarget, Optional[str]]:
        """Remediation 3: Detects kinship subject targets."""
        for regex, target in self.kinship_regexes:
            match = regex.search(clause_text)
            if match:
                return AttributionTarget(target), match.group(0)
        return AttributionTarget.PATIENT, None

    def check_conditional(self, clause_text: str) -> Tuple[bool, Optional[str]]:
        """Remediation 8: Detects hypothetical conditional instructions."""
        for regex in self.conditional_regexes:
            match = regex.search(clause_text)
            if match:
                return True, match.group(0)
        return False, None

    def check_self_correction(self, clause_text: str) -> Tuple[bool, Optional[str]]:
        """Remediation 6: Detects self-correction triggers."""
        for regex in self.correction_regexes:
            match = regex.search(clause_text)
            if match:
                return True, match.group(0)
        return False, None

    def check_morphological_kannada_negation(self, clause_text: str) -> List[Tuple[str, str, str, int, int]]:
        """Remediation 7: Bound morphological negation with spacing tolerance."""
        fusions = []
        for pat_re, norm_concept, feat_type in self.fusion_compiled:
            for m in pat_re.finditer(clause_text):
                fusions.append((m.group(0), norm_concept, feat_type, m.start(), m.end()))
        return fusions

    def check_uncertainty_in_clause(self, clause_text: str) -> Tuple[bool, Optional[str]]:
        """Remediation 4: Epistemic uncertainty detection."""
        for uncert_re, lit in self.uncert_regexes:
            m = uncert_re.search(clause_text)
            if m:
                return True, m.group(0)
        return False, None

    def check_historical_in_clause(self, clause_text: str) -> Tuple[bool, Optional[str], bool]:
        """
        Remediation 5: Historical marker detection.
        Returns: (is_historical, cue, is_resolved)
        """
        found_hist = False
        matched_cue = None
        is_resolved = False

        for hist_re, lit in self.hist_regexes:
            m = hist_re.search(clause_text)
            if m:
                found_hist = True
                if not matched_cue:
                    matched_cue = m.group(0)
                if any(r in m.group(0).lower() for r in ["resolved", "theek ho gaya", "gunavaagide", "cure"]):
                    is_resolved = True

        return found_hist, matched_cue, is_resolved

    def check_directional_negation(
        self,
        masked_clause: str,
        concept_span: Tuple[int, int],
        is_uncertain: bool = False
    ) -> Tuple[bool, Optional[str], ExtractionMethod]:
        """
        Remediation 1: Directional negation scoping strictly enforcing:
        - Prefix operators (no, not, denies) scan ONLY FORWARD (lookahead before concept).
        - Postfix operators (absent, illa, nahi hai) scan ONLY BACKWARD (lookbehind after concept).
        """
        if is_uncertain:
            return False, None, ExtractionMethod.UNKNOWN

        c_start, c_end = concept_span
        text_before = masked_clause[:c_start]
        text_after = masked_clause[c_end:]

        # 1. Check PREFIX operators (Only in text_before, scanning forward to concept)
        for neg_re, lit in self.prefix_neg_regexes:
            matches = list(neg_re.finditer(text_before))
            for m in matches:
                if (c_start - m.end()) <= 40:
                    return True, m.group(0), ExtractionMethod.EXPLICIT_PARTICLE

        # 2. Check POSTFIX operators (Only in text_after, scanning backward from concept)
        for neg_re, lit in self.postfix_neg_regexes:
            matches = list(neg_re.finditer(text_after))
            for m in matches:
                if m.start() <= 30:
                    return True, m.group(0), ExtractionMethod.EXPLICIT_PARTICLE

        return False, None, ExtractionMethod.UNKNOWN

    def parse(self, transcript: str) -> PreParserResult:
        """
        Parses multi-turn or single-line transcript deterministically into ClinicalClaims.
        """
        result = PreParserResult(raw_transcript=transcript)
        lines = transcript.split("\n")
        line_offset = 0

        # Trailing incomplete utterance check
        clean_tr = transcript.strip()
        if clean_tr.endswith("...") or clean_tr.endswith("…") or clean_tr.endswith("ಒಂಥರಾ...") or clean_tr.endswith("kind of..."):
            result.has_ambiguities = True
            result.review_required = True
            result.review_reason = "TRAILING_INCOMPLETE_UTTERANCE: Transcript ends with ellipsis or truncation"
            result.ambiguity_codes.append("TRAILING_ELLIPSIS")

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

            # Flag attendant turn for review
            if speaker == Speaker.ATTENDANT:
                result.review_required = True
                result.ambiguity_codes.append("ATTENDANT_TURN")

            lang = self.detect_language(stripped_text)
            clauses = self.split_clauses(stripped_text, base_offset=text_start_in_transcript)

            active_attribution = AttributionTarget.PATIENT

            for clause_text, c_start, c_end in clauses:
                # Remediation 3: Detect Kinship Subject Target
                clause_target, kinship_cue = self.detect_attribution(clause_text)
                if clause_target != AttributionTarget.PATIENT:
                    active_attribution = clause_target
                    result.review_required = True
                    result.ambiguity_codes.append(f"KINSHIP_{clause_target.value}")
                else:
                    self_cues = ["i", "me", "my", "nanage", "nanu", "mujhe", "main", "mera", "ನನಗೆ", "ನಾನು", "ನನ್ನ", "ನಂಗೆ", "ನಮಗೆ", "मुझे", "मेरा", "मैं", "मुझको"]
                    if any(s in clause_text.lower() for s in self_cues):
                        active_attribution = AttributionTarget.PATIENT

                # Remediation 2: Mask affirmative idioms
                masked_clause, idiom_spans = self.mask_affirmative_idioms(clause_text)

                # Duration, uncertainty, historical, conditional, correction checks
                dur_text, dur_norm = self.extract_duration(clause_text)
                is_uncert, uncert_cue = self.check_uncertainty_in_clause(masked_clause)
                is_hist, hist_cue, is_resolved = self.check_historical_in_clause(clause_text)
                is_conditional, cond_cue = self.check_conditional(clause_text)
                is_correction, corr_cue = self.check_self_correction(clause_text)

                # Check for acoustic homophones (e.g. 'site' for ide)
                if "motion site" in clause_text.lower():
                    result.review_required = True
                    result.ambiguity_codes.append("ASR_HOMOPHONE_SITE")

                # Check double negation
                if "not without" in clause_text.lower():
                    result.review_required = True
                    result.ambiguity_codes.append("DOUBLE_NEGATION_LITOTES")

                if speaker == Speaker.ATTENDANT:
                    result.review_required = True
                    result.ambiguity_codes.append("ATTENDANT_TURN")

                # 1. Kannada Bound Morphological Fusions
                kn_fusions = self.check_morphological_kannada_negation(clause_text)
                for matched_fusion, norm_concept, feat_type, f_start, f_end in kn_fusions:
                    ev_start = c_start + f_start
                    ev_end = c_start + f_end
                    matched_slice = transcript[ev_start:ev_end]

                    is_rev = (active_attribution != AttributionTarget.PATIENT) or ("feverilla" in matched_fusion)
                    if is_rev:
                        result.review_required = True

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
                        attribution_target=active_attribution,
                        assertion_status=AssertionStatus.ACTIVE,
                        resolved_status=False,
                        source_clause=clause_text,
                        extraction_method=ExtractionMethod.MORPHOLOGICAL_FUSION,
                        review_required=is_rev,
                        review_reason=f"Third-party attribution: {active_attribution.value}" if active_attribution != AttributionTarget.PATIENT else None
                    )
                    result.claims.append(claim)
                    claims_by_concept.setdefault(norm_concept, []).append(claim)

                # 2. Concept Lexicon Matching
                for norm_concept, lang_dict in CLINICAL_CONCEPTS.items():
                    if any(c.normalized_concept == norm_concept and c.evidence_start >= c_start and c.evidence_end <= c_end for c in result.claims):
                        continue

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

                            # Directional Negation Scoping
                            is_neg, neg_cue, ext_method = self.check_directional_negation(
                                masked_clause, (rel_start, rel_end), is_uncertain=is_uncert
                            )

                            # Polarity Assignment
                            if is_neg:
                                pol = Polarity.ABSENT
                                method = ext_method
                            elif is_uncert:
                                pol = Polarity.UNCERTAIN
                                method = ExtractionMethod.UNCERTAINTY_TRIGGER
                            else:
                                pol = Polarity.PRESENT
                                method = ExtractionMethod.LEXICAL_TRIGGER

                            # Temporality Assignment
                            if is_hist and not is_neg:
                                temp = Temporality.HISTORICAL
                            else:
                                temp = Temporality.CURRENT

                            status = AssertionStatus.ACTIVE
                            review_req = False
                            rev_reasons = []

                            if is_conditional:
                                status = AssertionStatus.CONDITIONAL
                                review_req = True
                                result.review_required = True
                                rev_reasons.append(f"Conditional instruction ('{cond_cue}')")

                            if is_uncert:
                                review_req = True
                                result.review_required = True
                                rev_reasons.append(f"Uncertain statement ('{uncert_cue}')")

                            if active_attribution != AttributionTarget.PATIENT:
                                review_req = True
                                result.review_required = True
                                rev_reasons.append(f"Third-party attribution: {active_attribution.value}")

                            if speaker == Speaker.ATTENDANT:
                                review_req = True
                                result.review_required = True
                                rev_reasons.append("Attendant utterance")

                            # Self-Correction Handling
                            if is_correction or "not " + alias.lower() in clause_text.lower():
                                if norm_concept in claims_by_concept:
                                    for prior_c in claims_by_concept[norm_concept]:
                                        prior_c.assertion_status = AssertionStatus.RETRACTED
                                        prior_c.polarity = Polarity.ABSENT
                                        prior_c.review_required = True
                                        prior_c.review_reason = "RETRACTED_BY_SELF_CORRECTION"
                                if is_neg:
                                    status = AssertionStatus.RETRACTED
                                review_req = True
                                result.review_required = True
                                rev_reasons.append("Self-correction retraction")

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
                                attribution_target=active_attribution,
                                assertion_status=status,
                                resolved_status=is_resolved,
                                source_clause=clause_text,
                                extraction_method=method,
                                review_required=review_req,
                                review_reason="; ".join(rev_reasons) if rev_reasons else None
                            )

                            result.claims.append(claim)
                            claims_by_concept.setdefault(norm_concept, []).append(claim)
                            break

            line_offset += line_len + 1

        # Contradiction & Ambiguity Check
        for concept, c_list in claims_by_concept.items():
            active_claims = [c for c in c_list if c.assertion_status == AssertionStatus.ACTIVE]
            pols = {c.polarity for c in active_claims}
            temps = {c.temporality for c in active_claims}
            targets = {c.attribution_target for c in active_claims}

            if len(targets) > 1:
                continue

            if Polarity.PRESENT in pols and Polarity.ABSENT in pols:
                if Temporality.HISTORICAL in temps and Temporality.CURRENT in temps:
                    pass
                else:
                    result.has_ambiguities = True
                    result.review_required = True
                    result.review_reason = f"CONTRADICTORY_ASSERTION: '{concept}' asserted as both PRESENT and ABSENT"
                    result.ambiguity_codes.append(f"CONTRADICTION_{concept.upper()}")
                    for c in c_list:
                        c.review_required = True
                        c.review_reason = f"CONTRADICTORY_ASSERTION: '{concept}' asserted as both PRESENT and ABSENT"

        if any(c.review_required for c in result.claims):
            result.review_required = True
            if not result.review_reason:
                reasons = [c.review_reason for c in result.claims if c.review_reason]
                result.review_reason = "; ".join(reasons) if reasons else "Clinical review flagged"

        return result
