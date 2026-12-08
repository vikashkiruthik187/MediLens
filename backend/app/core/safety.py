"""Non-negotiable safety constants and content guards."""

import re

NOT_FOUND_INTERACTION_MSG = (
    "No interaction found in the sources checked. "
    "This does not mean the combination is safe. Ask a pharmacist or doctor."
)

DISCLAIMER_TEXT = (
    "Educational information only. Not medical advice. Consult a doctor or pharmacist."
)

UNIDENTIFIED_MSG = "We could not identify this medicine"

_DOSING_PATTERNS = [
    re.compile(r"\btake\s+\d+[^.]*(?:mg|ml|tablet|capsule|times?\s+a\s+day|daily|hours?)\b", re.I),
    re.compile(r"\brecommended\s+dose\b[^.]*\.", re.I),
    re.compile(r"\bdosage\s+and\s+administration\b[^.]*\.", re.I),
]


def strip_dosing_instructions(text: str) -> str:
    """Remove explicit dosing sentences so no dosing advice is ever surfaced."""
    cleaned = text
    for pattern in _DOSING_PATTERNS:
        cleaned = pattern.sub("[Dosing details omitted — consult a doctor or pharmacist.]", cleaned)
    return cleaned
