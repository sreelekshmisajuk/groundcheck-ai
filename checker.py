"""Conservative, offline passage matching; not a semantic entailment model."""

import re


def _passages(text: str) -> list[str]:
    """Split sentences and lines, retaining unfamiliar/compound statements."""
    result = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:[-*•]\s+|\d+[.)]\s+)", "", line).strip()
        for part in re.split(r"(?<=[.!?])\s+", line):
            if part.strip():
                result.append(part.strip())
    return result


def _normalize(text: str) -> str:
    """Only casing, whitespace, terminal punctuation and explicit contractions."""
    text = text.casefold().replace("’", "'")
    for short, full in {"can't": "cannot", "can not": "cannot",
                        "isn't": "is not", "aren't": "are not",
                        "doesn't": "does not", "don't": "do not",
                        "won't": "will not"}.items():
        text = re.sub(r"\b" + re.escape(short) + r"\b", full, text)
    return re.sub(r"\s+", " ", text).strip().rstrip(".!")


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text))


def _opposite(text: str) -> str | None:
    """Flip negation only in a narrow, single-predicate policy statement."""
    match = re.fullmatch(
        r"([\w ]+?) (is|are) (not )?(free|available|allowed|eligible|required|refundable)"
        r"((?: (?:for|within|after|before) [\w ]+)?)", text)
    if not match or re.search(r"\b(and|or|if|unless|only|not|no|never)\b",
                              match[1] + match[5]):
        return None
    subject, verb, negative, predicate, qualifier = match.groups()
    return f"{subject} {verb} {'' if negative else 'not '}{predicate}{qualifier}"


def _verify(claim: str, passages: list[str]) -> dict:
    normalized = _normalize(claim)
    opposite = _opposite(normalized)
    matching = next((p for p in passages if normalized == _normalize(p)), None)
    conflicting = next((p for p in passages if opposite == _normalize(p)), None)
    if matching and conflicting:
        return {"verdict": "UNSUPPORTED", "evidence": None,
                "reason": "The reference contains both this statement and its explicit opposite."}
    if conflicting:
        return {"verdict": "CONTRADICTED", "evidence": conflicting,
                "reason": "The reference states the opposite of the same simple policy predicate."}
    for passage in passages:
        if normalized == _normalize(passage):
            return {"verdict": "SUPPORTED", "evidence": passage,
                    "reason": "Matches a reference passage after conservative normalization."}

    # Retrieval only: a similar passage is never sufficient for support.
    tokens = _words(normalized)
    candidate = max(passages, key=lambda p: len(tokens & _words(_normalize(p))))
    reference_tokens = _words(_normalize(candidate))
    overlap = len(tokens & reference_tokens) / max(len(tokens | reference_tokens), 1)
    reason = "No matching reference passage establishes this claim."
    if overlap >= 0.4:
        numbers = lambda s: re.findall(r"\d+(?:[.,]\d+)*", s)
        negatives = {"not", "no", "never", "cannot", "without"}
        if numbers(normalized) != numbers(_normalize(candidate)):
            reason = "Related wording has different numerical values; support is not established."
        elif (tokens & negatives) != (reference_tokens & negatives):
            reason = "Related wording differs in negation; support is not established."
        else:
            reason = ("Related wording differs; conditions, units or meaning may have changed. "
                      "Similarity alone does not establish support.")
    return {"verdict": "UNSUPPORTED", "evidence": None, "reason": reason}


def check_answer(reference_text: str, answer: str,
                 required_facts: list[str] | None = None) -> dict:
    """Return passage-level evidence and verdicts for every extracted claim.

    UNSUPPORTED means unverified, not necessarily false. Related passages are
    used only for explanations and are never presented as supporting evidence.
    """
    for name, value in (("reference_text", reference_text), ("answer", answer)):
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a string")
        if not value.strip() or not re.search(r"\w", value):
            raise ValueError(f"{name} must contain text")
    passages = _passages(reference_text)
    if not passages:
        raise ValueError("reference_text must contain usable text")
    if required_facts is not None and not isinstance(required_facts, list):
        raise TypeError("required_facts must be a list of strings")
    for fact in required_facts or []:
        if not isinstance(fact, str):
            raise TypeError("each required fact must be a string")
        if not fact.strip() or len(_passages(fact)) != 1:
            raise ValueError("each required fact must be one nonempty statement")
        if _verify(fact, passages)["verdict"] != "SUPPORTED":
            raise ValueError(f"Required fact is not established by the reference: {fact}")
    claims = [{"id": i, "claim": claim, **_verify(claim, passages)}
              for i, claim in enumerate(_passages(answer), start=1)]
    if not claims:
        raise ValueError("answer must contain usable text")
    supported = sum(c["verdict"] == "SUPPORTED" for c in claims)
    contradicted = sum(c["verdict"] == "CONTRADICTED" for c in claims)
    total = len(claims)
    overall = ("FULLY_SUPPORTED" if supported == total else
               "PARTIALLY_SUPPORTED" if supported else "UNSUPPORTED")
    result = {"overall_verdict": overall,
            "summary": {"total_claims": total, "supported": supported,
                        "unsupported": total - supported - contradicted,
                        "contradicted": contradicted,
                        "support_percentage": round(supported / total * 100, 2)},
            "claims": claims}
    if required_facts is not None:
        checks = []
        for fact in required_facts:
            verification = _verify(fact, [c["claim"] for c in claims])
            checks.append({"fact": fact, "covered": verification["verdict"] == "SUPPORTED",
                           "answer_verdict": verification["verdict"],
                           "evidence": verification["evidence"]})
        result["required_fact_checks"] = checks
        result["missing_required_facts"] = [c["fact"] for c in checks if not c["covered"]]
    return result
