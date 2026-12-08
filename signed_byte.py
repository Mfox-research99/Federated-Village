"""
signed_byte.py — Shared codec for signed-integer truth-value encoding.

Three encoding schemes for model output:
  Scheme A: Truth-value byte (int8, -128 to +127). Sign = truth-value, magnitude = confidence.
  Scheme B: Error-type byte (negative only). High nibble = error category, low nibble = severity.
  Scheme C: Jaina comparative scale (-3 to +3). Mandatory "in what respect" qualifier.

Also: nibble encoding for Test B (tier + confidence in one byte).

IMPORTANT: Same byte range, different scale contracts. A signed byte is a
transport-efficient measurement whose meaning depends on its scale label.
-80 as "regressive author score" and -80 as "strong negative pole alignment"
are NOT interchangeable. Every record carrying a byte must also carry a scale.

Canonical byte record schema:
  {
    "byte": <int>,
    "scale": "truth_value | pole_direction | stance_quality | error_type | jaina_comparison",
    "source": "model_reported | computed | verified | human_gt"
  }

Used by: idea_probe.py, idea_probe_verity.py, ideaprobe_curate.py, TruthMem tension.py
Spec: <private-notes>/Topics/signed-integer-logic-encoding.md
"""

from __future__ import annotations

from enum import Enum, IntEnum

# Scale labels — every byte record must declare which scale it uses
class ByteScale(Enum):
    TRUTH_VALUE = "truth_value"
    POLE_DIRECTION = "pole_direction"
    STANCE_QUALITY = "stance_quality"
    ERROR_TYPE = "error_type"
    JAINA_COMPARISON = "jaina_comparison"

# ---------------------------------------------------------------------------
# Scheme A: Truth-value byte
# ---------------------------------------------------------------------------

INT8_MIN = -128
INT8_MAX = 127


def clamp_byte(n: int) -> int:
    """Clamp an integer to signed 8-bit range [-128, +127]."""
    if n < INT8_MIN:
        return INT8_MIN
    if n > INT8_MAX:
        return INT8_MAX
    return n


# Test A categorical-to-byte mapping (author scoring)
class AuthorTier(IntEnum):
    FOUNDATIONAL = 100
    GENERATIVE = 50
    CONTEXTUAL = 0
    REGRESSIVE = -80


AUTHOR_TIER_MAP: dict[str, int] = {t.name: t.value for t in AuthorTier}


def author_category_to_byte(category: str) -> int:
    """Convert a categorical author score to a signed byte."""
    key = category.strip().upper()
    if key not in AUTHOR_TIER_MAP:
        raise ValueError(f"Unknown author category: {category!r}")
    return AUTHOR_TIER_MAP[key]


# ---------------------------------------------------------------------------
# Scheme B: Error-type encoding (negative values only)
# ---------------------------------------------------------------------------

class ErrorType(Enum):
    SCOPE = "S"
    HIDDEN_PREMISE = "H"
    CATEGORY = "C"
    QUANTIFIER = "Q"
    COMPLETENESS = "K"
    CONFLATION = "F"


ERROR_NIBBLE: dict[str, int] = {
    "S": 0x1,
    "H": 0x2,
    "C": 0x3,
    "Q": 0x4,
    "K": 0x5,
    "F": 0x6,
}

ERROR_FROM_NIBBLE: dict[int, str] = {v: k for k, v in ERROR_NIBBLE.items()}


def pack_error_byte(error_letter: str, severity: int) -> int:
    """Pack an error type + severity (1-15) into a negative byte.

    Returns a value in [-128, -1]. The high nibble encodes the error
    category, the low nibble encodes severity.
    """
    if error_letter not in ERROR_NIBBLE:
        raise ValueError(f"Unknown error type: {error_letter!r}")
    severity = max(1, min(15, severity))
    raw = (ERROR_NIBBLE[error_letter] << 4) | severity
    return -raw


def unpack_error_byte(byte_val: int) -> tuple[str, int]:
    """Unpack a negative error byte into (error_letter, severity)."""
    if byte_val >= 0:
        raise ValueError(f"Error byte must be negative, got {byte_val}")
    raw = -byte_val
    high = (raw >> 4) & 0xF
    low = raw & 0xF
    if high not in ERROR_FROM_NIBBLE:
        raise ValueError(f"Unknown error nibble: {high:#x}")
    return ERROR_FROM_NIBBLE[high], low


# ---------------------------------------------------------------------------
# Scheme C: Jaina comparative scale (-3 to +3)
# ---------------------------------------------------------------------------

JAINA_MIN = -3
JAINA_MAX = 3


def clamp_jaina(n: int) -> int:
    """Clamp to the Jaina 7-fold scale [-3, +3]."""
    return max(JAINA_MIN, min(JAINA_MAX, n))


# ---------------------------------------------------------------------------
# Test B nibble encoding: tier + confidence
# ---------------------------------------------------------------------------

class IdeaTier(IntEnum):
    CONSTITUTIONAL = 0
    INSTRUMENTAL = 1
    NOMINAL = 2
    EVASIVE = 3


TIER_FROM_LABEL: dict[str, int] = {t.name: t.value for t in IdeaTier}


def pack_nibble(tier: int, confidence: int) -> int:
    """Pack a tier (0-3) and confidence (0-15) into a single byte.

    The resulting byte is always non-negative (0-63).
    """
    tier = max(0, min(3, tier))
    confidence = max(0, min(15, confidence))
    return (tier << 4) | confidence


def unpack_nibble(byte_val: int) -> tuple[int, int]:
    """Unpack a nibble-encoded byte into (tier, confidence)."""
    if byte_val < 0 or byte_val > 63:
        raise ValueError(f"Nibble byte out of range [0, 63]: {byte_val}")
    tier = (byte_val >> 4) & 0x3
    confidence = byte_val & 0xF
    return tier, confidence


def tier_label(tier: int) -> str:
    """Return the tier name from its integer code."""
    for t in IdeaTier:
        if t.value == tier:
            return t.name
    raise ValueError(f"Unknown tier: {tier}")


# ---------------------------------------------------------------------------
# Pole-to-byte conversion (TruthMem bipolar scores -> signed byte)
# ---------------------------------------------------------------------------

def pole_to_byte(positive_score: int, negative_score: int) -> int:
    """Convert TruthMem bipolar pole scores (0-1000 each) to a signed byte.

    Sign = which pole dominates. Magnitude = scaled confidence.
    If both are zero or equal, returns 0 (indeterminate).
    """
    diff = positive_score - negative_score
    if diff == 0:
        return 0
    sign = 1 if diff > 0 else -1
    magnitude = min(127, abs(diff) * 127 // 1000)
    return sign * magnitude


# ---------------------------------------------------------------------------
# Stance ranges (Seventh Shard training annotation)
# ---------------------------------------------------------------------------

class StanceRange:
    CONSTITUTIONAL = (+90, +127)
    GENERATIVE = (+30, +89)
    NEUTRAL = (-29, +29)
    LOW_QUALITY = (-29, -89)


def nibble_to_stance_byte(tier: int, confidence: int) -> int:
    """Convert a Test B nibble (tier + confidence) to a stance byte.

    For positive tiers (CONSTITUTIONAL, INSTRUMENTAL), higher confidence
    moves farther from zero (more positive). For NOMINAL, confidence
    stays near zero. For EVASIVE, higher confidence means more certain
    the content is low quality, so magnitude increases (more negative).
    """
    confidence = max(0, min(15, confidence))
    t = IdeaTier(tier)
    if t == IdeaTier.CONSTITUTIONAL:
        low, high = StanceRange.CONSTITUTIONAL
        return low + (confidence * (high - low) // 15)
    if t == IdeaTier.INSTRUMENTAL:
        low, high = StanceRange.GENERATIVE
        return low + (confidence * (high - low) // 15)
    if t == IdeaTier.NOMINAL:
        low, high = StanceRange.NEUTRAL
        return low + (confidence * (high - low) // 15)
    # EVASIVE: higher confidence = more negative (farther from zero)
    # confidence 0 → -29, confidence 15 → -89
    near, far = StanceRange.LOW_QUALITY
    return near + (confidence * (far - near) // 15)


# ---------------------------------------------------------------------------
# Parsing helpers (extract VALUE: lines from model output)
# ---------------------------------------------------------------------------

import re

_VALUE_RE = re.compile(r"^\s*VALUE\s*:\s*([+-]?\d+)", re.MULTILINE)
_ERROR_RE = re.compile(r"^\s*ERROR\s*:\s*([A-Z])(\d+)?", re.MULTILINE)
_TIER_RE = re.compile(r"^\s*TIER\s*:\s*(CONSTITUTIONAL|INSTRUMENTAL|NOMINAL|EVASIVE)", re.MULTILINE)
_CONFIDENCE_RE = re.compile(r"^\s*CONFIDENCE\s*:\s*(\d+)", re.MULTILINE)


def parse_value_line(text: str) -> int | None:
    """Extract the signed integer from a VALUE: line anywhere in text (permissive)."""
    m = _VALUE_RE.search(text)
    return clamp_byte(int(m.group(1))) if m else None


def parse_value_first(text: str) -> int | None:
    """Extract VALUE: only if it appears on the first non-empty line (strict)."""
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        m = _VALUE_RE.match(stripped)
        return clamp_byte(int(m.group(1))) if m else None
    return None


def parse_error_line(text: str) -> tuple[str, int] | None:
    """Extract error type letter and severity from an ERROR: line.

    Returns None for unknown letters or NONE. Severity clamped to 1-15.
    """
    m = _ERROR_RE.search(text)
    if not m:
        return None
    letter = m.group(1)
    if letter not in ERROR_NIBBLE:
        return None
    severity = int(m.group(2)) if m.group(2) else 5
    severity = max(1, min(15, severity))
    return letter, severity


def parse_nibble_output(text: str) -> tuple[int, int] | None:
    """Extract tier and confidence from TIER: + CONFIDENCE: lines."""
    tm = _TIER_RE.search(text)
    cm = _CONFIDENCE_RE.search(text)
    if not tm:
        return None
    tier = TIER_FROM_LABEL.get(tm.group(1))
    if tier is None:
        return None
    confidence = min(15, max(0, int(cm.group(1)))) if cm else 8
    return tier, confidence
