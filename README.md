# Grounded or Not — AI Answer Verification Checker

A lightweight, deterministic verification tool that evaluates whether AI-generated answers are supported by a reference policy document.

The checker identifies supported, unsupported, and contradicted claims, provides reference evidence and explanations, and detects missing required information. It is a conservative text-matching baseline for this assessment, not a general semantic verifier or a production hallucination detector.

The application runs entirely offline using the Python standard library, without external dependencies, paid APIs, or API keys.

## Features

- Reference document and AI-generated answer input.
- Sentence-level and bullet-level claim extraction.
- Conservative claim verification against reference passages.
- Supported, unsupported, and contradicted verdicts.
- Reference evidence and explanations.
- Overall answer evaluation and claim support percentage.
- Numerical inconsistency and negation diagnostics.
- Missing required facts detection.
- Command-line interface with text and JSON output.
- Six original example cases.
- Automated unit and CLI integration tests.
- Fully offline and deterministic execution.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.10+ |
| Verification Approach | Deterministic text matching |
| Text Processing | Regular Expressions |
| Command-Line Interface | Argparse |
| Structured Output | JSON |
| Automated Testing | Unittest |
| Development Assistant | OpenAI Codex |
| Version Control | Git |

## Getting Started

### Prerequisites

- Python 3.10 or newer.
- Git, if cloning the repository.

No additional packages or environment configuration are required.

### Open the Project

Clone the public repository, then open its directory:

```bash
git clone https://github.com/sreelekshmisajuk/groundcheck-ai.git
cd groundcheck-ai
```

All commands below run from that directory.

### Run the Demo

Execute all six included example cases with one command:

```bash
python main.py --demo
```

For Windows users using the Python launcher:

```powershell
py -3 main.py --demo
```

### Evaluate Custom Documents

Provide a reference document and an AI-generated answer as UTF-8 text files:

```bash
python main.py --reference examples/reference.txt --answer examples/answer.txt
```

Alternatively, provide your own files:

```bash
python main.py --reference policy.txt --answer response.txt
```

### Generate JSON Output

```bash
python main.py --reference examples/reference.txt --answer examples/answer.txt --json
```

### Check Required Facts

```bash
python main.py --reference examples/reference.txt --answer examples/answer.txt --required-facts examples/required_facts.txt
```

### View Available Commands

```bash
python main.py --help
```

## Example: AI Answer Verification

### Reference Document

```text
Customers can return unused products within 30 days.
Refunds are processed within 7 business days.
Return shipping is not free.
```

### AI-Generated Answer

```text
Customers can return unused products within 30 days.
Refunds are processed within 70 business days.
Return shipping is free.
```

### Actual Terminal Output

```text
Overall: PARTIALLY_SUPPORTED
Claim support: 33.33%

1. [SUPPORTED] Customers can return unused products within 30 days.
   Evidence: Customers can return unused products within 30 days.
   Reason: Matches a reference passage after conservative normalization.

2. [UNSUPPORTED] Refunds are processed within 70 business days.
   Evidence: (none)
   Reason: Related wording has different numerical values; support is not established.

3. [CONTRADICTED] Return shipping is free.
   Evidence: Return shipping is not free.
   Reason: The reference states the opposite of the same simple policy predicate.
```

### Evaluation Summary

| Metric | Result |
|---|---|
| Total claims | 3 |
| Supported | 1 |
| Unsupported | 1 |
| Contradicted | 1 |
| Claim support | 33.33% |
| Overall verdict | PARTIALLY_SUPPORTED |

The checker correctly accepts the return policy statement, rejects the unsupported refund duration, and identifies the explicit contradiction regarding return shipping.

## JSON Output

The checker also provides structured JSON output for integration with other applications.

```json
{
  "overall_verdict": "PARTIALLY_SUPPORTED",
  "summary": {
    "total_claims": 3,
    "supported": 1,
    "unsupported": 1,
    "contradicted": 1,
    "support_percentage": 33.33
  },
  "claims": [
    {
      "id": 1,
      "claim": "Customers can return unused products within 30 days.",
      "verdict": "SUPPORTED",
      "evidence": "Customers can return unused products within 30 days.",
      "reason": "Matches a reference passage after conservative normalization."
    },
    {
      "id": 2,
      "claim": "Refunds are processed within 70 business days.",
      "verdict": "UNSUPPORTED",
      "evidence": null,
      "reason": "Related wording has different numerical values; support is not established."
    },
    {
      "id": 3,
      "claim": "Return shipping is free.",
      "verdict": "CONTRADICTED",
      "evidence": "Return shipping is not free.",
      "reason": "The reference states the opposite of the same simple policy predicate."
    }
  ]
}
```

## System Architecture

```mermaid
flowchart TD
    A[Reference Document] --> C[Reference Passage Extraction]
    B[AI-Generated Answer] --> D[Claim Extraction]
    C --> E[Text Normalization]
    D --> E
    E --> F[Deterministic Claim Verification]
    F --> G[Supported]
    F --> H[Unsupported]
    F --> I[Contradicted]
    G --> J[Evaluation Report]
    H --> J
    I --> J
    K[Optional Required Facts] --> L[Required Fact Coverage Check]
    B --> L
    C --> L
    L --> J
    J --> M[CLI or JSON Output]
```

## Verification Methodology

### 1. Claim Extraction

The AI-generated answer and reference document are divided into sentence-level and line-level passages.

Bullet markers and unnecessary whitespace are removed while preserving the original statements and evidence.

Compound statements remain together to avoid silently dropping unsupported clauses or important qualifications.

### 2. Text Normalization

The checker normalizes:

- Letter casing.
- Whitespace.
- Selected terminal punctuation.
- Explicit contraction equivalents, such as `don't` and `do not`.

Numerical values, currency symbols, word order, and condition wording are retained. Units are not converted. Contraction expansion preserves explicit negation, but case normalization can blur case-sensitive units and identifiers.

### 3. Claim Verification

A claim is classified as `SUPPORTED` only when its entire normalized text matches a reference passage, provided no recognized conflicting passage exists.

Word overlap is used to retrieve related passages for diagnostic explanations. Similarity alone cannot establish factual support.

### 4. Contradiction Detection

The checker recognizes a narrow pattern using `is` or `are`, an optional `not`, and one of the predicates below. Subject and qualifiers must otherwise match after normalization. Qualifiers are limited to phrases starting with `for`, `within`, `after`, or `before`; selected condition and conjunction words are excluded. This is a regex rule, not a grammatical or semantic parser.

For example:

```text
Reference: Sale items are not eligible for refunds.
Claim: Sale items are eligible for refunds.
Verdict: CONTRADICTED
```

Contradiction detection is intentionally restricted to simple policy predicates such as:

- Free
- Available
- Allowed
- Eligible
- Required
- Refundable

Complex or ambiguous conflicts remain unsupported rather than being confidently classified as contradictions.

If the reference contains both a statement and its recognized opposite, the checker returns `UNSUPPORTED`.

### 5. Numerical and Policy Consistency

The checker preserves numerical values, units, and policy restrictions during normalization.

For example:

```text
Reference: Refunds are processed within 7 business days.
Claim: Refunds are processed within 70 business days.
Verdict: UNSUPPORTED
```

Although these statements contain similar wording, the changed numerical value prevents a supported verdict.

Numerical differences are not automatically classified as contradictions because their logical relationship may depend on the surrounding policy.

## Evaluation Verdicts

### Claim-Level Verdicts

| Verdict | Description |
|---|---|
| `SUPPORTED` | The claim matches reference evidence under the implemented verification rules. |
| `UNSUPPORTED` | Sufficient support cannot be established from the reference document. |
| `CONTRADICTED` | The reference explicitly opposes the claim under the implemented negation rules. |

An unsupported claim is not necessarily false. It means the provided reference does not establish the claim under the checker's verification rules.

### Overall Verdicts

| Verdict | Description |
|---|---|
| `FULLY_SUPPORTED` | All extracted claims are supported. |
| `PARTIALLY_SUPPORTED` | Some claims are supported and others are unsupported or contradicted. |
| `UNSUPPORTED` | None of the extracted claims are supported. |

### Claim Support Percentage

```text
Claim Support (%) = (Supported Claims / Total Claims) × 100
```

The percentage represents the proportion of extracted claims classified as supported, rounded to two decimal places. It is not a model confidence score or a measurement of system accuracy.

Counts are disjoint: `supported + unsupported + contradicted = total_claims`. An answer containing only contradicted claims has overall verdict `UNSUPPORTED`.

## Example Cases

The project includes three mandatory original examples and three additional cases covering optional requirements.

### Core Examples

| Scenario | Claim Verdicts | Overall Verdict | Support |
|---|---|---|---|
| Subscription cancellation | Supported, Supported | FULLY_SUPPORTED | 100% |
| Product warranty | Unsupported, Unsupported | UNSUPPORTED | 0% |
| Shipping policy | Supported, Supported, Unsupported | PARTIALLY_SUPPORTED | 66.67% |

### Additional Examples

| Scenario | Result |
|---|---|
| Refund eligibility | Explicit contradiction detected |
| Delivery policy with an off-topic astronomy statement | Unsupported claim detected |
| Subscription cancellation with omitted information | Missing required fact detected |

All six example cases were executed successfully using the demo command.

## Missing Required Facts

The checker optionally identifies required information omitted from an AI-generated answer.

Required facts must be explicitly supplied and supported by the reference under the same strict matching rules. They are not automatically inferred from every sentence in the policy.

The CLI accepts a UTF-8 file with one plain statement per line. Blank lines are ignored; an empty file is rejected. The API accepts `required_facts: list[str] | None`; an empty list means no requirements. Invalid facts or facts not established by the reference are rejected.

When required facts are supplied, JSON includes `required_fact_checks` and `missing_required_facts`. Each check contains `fact`, `covered`, `answer_verdict`, and answer `evidence`. The missing list includes all facts not established by the answer, including contradicted facts. Paraphrases may be falsely flagged as missing.

### Example

Reference:

```text
Members can cancel from account settings.
Access ends at the next renewal date.
```

AI-generated answer:

```text
Members can cancel from account settings.
```

Required facts:

```text
Members can cancel from account settings.
Access ends at the next renewal date.
```

Output excerpt (claim details omitted here):

```text
Overall: FULLY_SUPPORTED
Claim support: 100.00%

Required facts (separate from claim support):
   [COVERED] Members can cancel from account settings. (answer: SUPPORTED)
   [NOT COVERED] Access ends at the next renewal date. (answer: UNSUPPORTED)
```

Missing information is evaluated separately from claim support. An answer can contain only supported claims while still omitting required information.

## Python API

The core verification function can be imported directly into other Python applications.

```python
from checker import check_answer

reference = (
    "Standard shipping costs $6 per order. "
    "Tracking is available after dispatch."
)

answer = (
    "Standard shipping costs $6 per order. "
    "Weekend delivery is guaranteed."
)

result = check_answer(reference, answer)

print(result["overall_verdict"])
```

Output:

```text
PARTIALLY_SUPPORTED
```

### Required Fact Verification

```python
from checker import check_answer

reference = (
    "Standard shipping costs $6 per order. "
    "Tracking is available after dispatch."
)

answer = "Standard shipping costs $6 per order."

result = check_answer(
    reference,
    answer,
    required_facts=[
        "Tracking is available after dispatch."
    ]
)

print(result["missing_required_facts"])
```

Output:

```text
['Tracking is available after dispatch.']
```

The API validates input types, empty documents, and required facts. Invalid inputs raise `TypeError` or `ValueError`. The CLI reports input and file errors on stderr with exit code 2. Successful evaluations exit with 0 regardless of verdict; an unsupported answer is not a process failure.

## Project Structure

```text
groundcheck-ai/
├── checker.py
├── main.py
├── examples/
│   ├── cases.json
│   ├── stretch_cases.json
│   ├── reference.txt
│   ├── answer.txt
│   └── required_facts.txt
├── tests/
│   ├── __init__.py
│   └── test_checker.py
├── .gitignore
└── README.md
```

| File | Description |
|---|---|
| `checker.py` | Core claim extraction, normalization, verification, and required fact detection |
| `main.py` | CLI, argument handling, and report generation |
| `examples/cases.json` | Three mandatory original example cases |
| `examples/stretch_cases.json` | Contradiction, off-topic, and omission examples |
| `examples/reference.txt` | Example reference policy |
| `examples/answer.txt` | Example AI-generated answer |
| `examples/required_facts.txt` | Example required statements |
| `tests/test_checker.py` | Automated unit and CLI integration tests |
| `.gitignore` | Excludes caches, environments, and local configuration files |

## Automated Testing

Run the complete test suite:

```bash
python -m unittest discover -s tests -v
```

On Windows:

```powershell
py -3 -m unittest discover -s tests -v
```

### Test Coverage

The automated tests cover:

- Original supported, unsupported, and partially supported examples.
- Bullet parsing and original evidence preservation.
- Numerical inconsistencies and decimal values.
- Dangerous false-positive support classifications.
- Narrow and bidirectional contradiction detection.
- Invalid and empty inputs.
- Required fact coverage and validation.
- Required facts CLI functionality.
- JSON output and CLI error handling.
- Additional optional example cases.

### Recorded Test Results

The following summarizes the supplied local run on Python 3.14.6. Runtime varies by machine and run; it is not a performance benchmark.

```text
test_bullets_mixed_claims_and_original_evidence ... ok
test_cli_json_and_errors ... ok
test_contradictions_are_narrow_and_bidirectional ... ok
test_dangerous_false_positives ... ok
test_decimal_and_unknown_claim_retained ... ok
test_invalid_inputs ... ok
test_original_cases ... ok
test_required_facts_cli ... ok
test_required_facts_coverage_and_validation ... ok
test_stretch_cases ... ok

----------------------------------------------------------------------
Ran 10 tests in 1.503s

OK
```

| Test Metric | Result |
|---|---|
| Python version | 3.14.6 |
| Tests executed | 10 |
| Tests passed | 10 |
| Tests failed | 0 |
| Recorded test execution time | 1.503 seconds (varies by run) |

In addition to the automated tests, custom policy and answer files were manually evaluated using standard CLI output, JSON output, and required fact detection.

## Assessment Requirements

| Requirement | Status |
|---|---|
| Reference document and AI answer input | Implemented |
| Claim extraction | Implemented at sentence and bullet level |
| Claim-level verification | Implemented using conservative text matching |
| Supporting evidence | Included for supported and contradicted claims |
| Overall verdict | Implemented |
| Three original example cases | Completed and verified |
| Automated tests | All 10 tests passed |
| One-command execution | Implemented |
| Contradiction detection | Implemented for simple negation patterns |
| Off-topic claim handling | Classified as unsupported |
| Missing required facts | Implemented for explicitly supplied facts |
| CLI and JSON output | Implemented and tested |
| Offline execution | No APIs or external dependencies |
| Known limitations and future improvement | Documented |
| Public GitHub repository | [sreelekshmisajuk/groundcheck-ai](https://github.com/sreelekshmisajuk/groundcheck-ai) |

## Design Decisions

I chose a conservative deterministic verification approach to prioritize correctness, explainability, reproducibility, and simplicity within the assessment's scope.

Textual similarity alone is insufficient for factual verification. A statement containing an incorrect number, changed restriction, or reversed negation may still appear highly similar to the reference.

The implementation therefore requires a complete normalized passage match before assigning a supported verdict.

I intentionally avoided external LLM APIs, heavyweight models, databases, and frontend frameworks because they are unnecessary for the core requirements.

The main trade-off is reduced semantic and paraphrase recognition in exchange for a transparent verification process that is easy to inspect and test.

## Known Limitations

- **Paraphrase recognition:** Semantically equivalent statements with different wording may be classified as unsupported.
- **Claim extraction:** Sentence-level and bullet-level extraction does not guarantee individual atomic claims. Compound statements are evaluated together.
- **Cross-passage reasoning:** Evidence distributed across multiple reference passages is not combined.
- **Contextual restrictions:** A matching statement may be classified as supported in isolation even when another reference passage introduces additional restrictions.
- **Contradiction detection:** Only narrow, explicit negation patterns are recognized. Complex contradictions remain unsupported.
- **Numerical reasoning:** Numerical differences prevent exact matching, but the checker does not perform general mathematical or logical inference.
- **Required fact coverage:** Equivalent paraphrases may be incorrectly classified as missing.
- **Text formatting:** Abbreviations, headings, and complex line breaks may affect passage extraction.
- **Case normalization:** Case-sensitive units or identifiers can be conflated.
- **Off-topic detection:** Off-topic statements receive the ordinary unsupported verdict rather than a separate topic classification.

For example:

```text
Reference: Returns are allowed. Only unopened items qualify.
Claim: Returns are allowed.
```

The checker may classify the claim as supported because it matches the first passage, without considering the restriction in the second passage.

This illustrates why the implementation should be treated as a conservative verification baseline rather than a complete semantic reasoning system.

## What I Would Improve Next

I would evaluate a lightweight, locally hosted Natural Language Inference (NLI) model to improve semantic claim verification.

An NLI model could evaluate claim-evidence pairs and distinguish between entailment, contradiction, and neutral relationships. This could improve paraphrase recognition and allow more flexible verification beyond normalized exact matching.

Before relying on the model, I would evaluate it against held-out examples involving numerical changes, negation, omitted restrictions, and misleadingly similar statements. I would retain the existing deterministic regression tests and measure false-positive support rates.

## Development Approach

OpenAI Codex was used as a development assistant for implementation and testing.

The project focuses on a small, auditable verification pipeline with meaningful automated tests, original examples, and clearly documented engineering trade-offs.

The implementation contains no paid API integrations, API keys, external service dependencies, or proprietary employer code.
