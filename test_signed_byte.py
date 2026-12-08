"""Unit tests for signed_byte.py codec module."""

import pytest

from signed_byte import (
    AuthorTier,
    ByteScale,
    ErrorType,
    IdeaTier,
    StanceRange,
    author_category_to_byte,
    clamp_byte,
    clamp_jaina,
    nibble_to_stance_byte,
    pack_error_byte,
    pack_nibble,
    parse_error_line,
    parse_nibble_output,
    parse_value_first,
    parse_value_line,
    pole_to_byte,
    tier_label,
    unpack_error_byte,
    unpack_nibble,
)


# ---------------------------------------------------------------------------
# Scheme A: clamp_byte
# ---------------------------------------------------------------------------

class TestClampByte:
    def test_within_range(self):
        assert clamp_byte(0) == 0
        assert clamp_byte(50) == 50
        assert clamp_byte(-50) == -50

    def test_at_boundaries(self):
        assert clamp_byte(-128) == -128
        assert clamp_byte(127) == 127

    def test_overflow(self):
        assert clamp_byte(200) == 127
        assert clamp_byte(-200) == -128
        assert clamp_byte(1000) == 127


# ---------------------------------------------------------------------------
# Test A: Author categorical mapping
# ---------------------------------------------------------------------------

class TestAuthorMapping:
    def test_all_tiers(self):
        assert author_category_to_byte("FOUNDATIONAL") == 100
        assert author_category_to_byte("GENERATIVE") == 50
        assert author_category_to_byte("CONTEXTUAL") == 0
        assert author_category_to_byte("REGRESSIVE") == -80

    def test_case_insensitive(self):
        assert author_category_to_byte("foundational") == 100
        assert author_category_to_byte("Generative") == 50

    def test_whitespace_stripped(self):
        assert author_category_to_byte("  FOUNDATIONAL  ") == 100

    def test_unknown_raises(self):
        with pytest.raises(ValueError):
            author_category_to_byte("UNKNOWN")


# ---------------------------------------------------------------------------
# Scheme B: Error-type encoding
# ---------------------------------------------------------------------------

class TestErrorByte:
    def test_pack_all_types(self):
        for letter in ("S", "H", "C", "Q", "K", "F"):
            result = pack_error_byte(letter, 9)
            assert result < 0

    def test_round_trip(self):
        for letter in ("S", "H", "C", "Q", "K", "F"):
            for sev in (1, 5, 9, 15):
                packed = pack_error_byte(letter, sev)
                got_letter, got_sev = unpack_error_byte(packed)
                assert got_letter == letter
                assert got_sev == sev

    def test_severity_clamped(self):
        packed = pack_error_byte("S", 0)
        _, sev = unpack_error_byte(packed)
        assert sev == 1  # clamped from 0 to 1

        packed = pack_error_byte("S", 20)
        _, sev = unpack_error_byte(packed)
        assert sev == 15  # clamped from 20 to 15

    def test_unknown_error_raises(self):
        with pytest.raises(ValueError):
            pack_error_byte("X", 5)

    def test_positive_unpack_raises(self):
        with pytest.raises(ValueError):
            unpack_error_byte(10)


# ---------------------------------------------------------------------------
# Scheme C: Jaina scale
# ---------------------------------------------------------------------------

class TestJainaScale:
    def test_within_range(self):
        for v in range(-3, 4):
            assert clamp_jaina(v) == v

    def test_clamped(self):
        assert clamp_jaina(-10) == -3
        assert clamp_jaina(10) == 3


# ---------------------------------------------------------------------------
# Test B: Nibble encoding
# ---------------------------------------------------------------------------

class TestNibble:
    def test_round_trip(self):
        for tier in range(4):
            for conf in range(16):
                packed = pack_nibble(tier, conf)
                got_tier, got_conf = unpack_nibble(packed)
                assert got_tier == tier
                assert got_conf == conf

    def test_range(self):
        assert pack_nibble(0, 0) == 0
        assert pack_nibble(3, 15) == 63

    def test_clamped_inputs(self):
        assert pack_nibble(-1, 0) == pack_nibble(0, 0)
        assert pack_nibble(5, 0) == pack_nibble(3, 0)
        assert pack_nibble(0, 20) == pack_nibble(0, 15)

    def test_out_of_range_unpack_raises(self):
        with pytest.raises(ValueError):
            unpack_nibble(-1)
        with pytest.raises(ValueError):
            unpack_nibble(64)

    def test_tier_label(self):
        assert tier_label(0) == "CONSTITUTIONAL"
        assert tier_label(3) == "EVASIVE"


# ---------------------------------------------------------------------------
# Pole-to-byte (TruthMem)
# ---------------------------------------------------------------------------

class TestPoleToByte:
    def test_positive_dominates(self):
        result = pole_to_byte(800, 200)
        assert result > 0

    def test_negative_dominates(self):
        result = pole_to_byte(200, 800)
        assert result < 0

    def test_equal_is_zero(self):
        assert pole_to_byte(500, 500) == 0
        assert pole_to_byte(0, 0) == 0

    def test_full_range(self):
        assert pole_to_byte(1000, 0) == 127
        assert pole_to_byte(0, 1000) == -127

    def test_moderate_values(self):
        result = pole_to_byte(698, 476)
        assert 0 < result < 127

    def test_symmetric(self):
        pos = pole_to_byte(700, 300)
        neg = pole_to_byte(300, 700)
        assert pos == -neg


# ---------------------------------------------------------------------------
# Stance byte (Seventh Shard)
# ---------------------------------------------------------------------------

class TestStanceByte:
    def test_constitutional_range(self):
        low = nibble_to_stance_byte(IdeaTier.CONSTITUTIONAL, 0)
        high = nibble_to_stance_byte(IdeaTier.CONSTITUTIONAL, 15)
        assert low == StanceRange.CONSTITUTIONAL[0]  # +90
        assert high == StanceRange.CONSTITUTIONAL[1]  # +127

    def test_evasive_low_confidence_near_zero(self):
        result = nibble_to_stance_byte(IdeaTier.EVASIVE, 0)
        assert result == StanceRange.LOW_QUALITY[0]  # -29

    def test_evasive_high_confidence_far_from_zero(self):
        result = nibble_to_stance_byte(IdeaTier.EVASIVE, 15)
        assert result == StanceRange.LOW_QUALITY[1]  # -89

    def test_evasive_magnitude_increases_with_confidence(self):
        low_conf = nibble_to_stance_byte(IdeaTier.EVASIVE, 3)
        high_conf = nibble_to_stance_byte(IdeaTier.EVASIVE, 12)
        assert abs(high_conf) > abs(low_conf)

    def test_ordering(self):
        const = nibble_to_stance_byte(IdeaTier.CONSTITUTIONAL, 8)
        instr = nibble_to_stance_byte(IdeaTier.INSTRUMENTAL, 8)
        nomin = nibble_to_stance_byte(IdeaTier.NOMINAL, 8)
        evasi = nibble_to_stance_byte(IdeaTier.EVASIVE, 8)
        assert const > instr > nomin > evasi


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

class TestParsing:
    def test_parse_value_line(self):
        assert parse_value_line("VALUE: +127") == 127
        assert parse_value_line("VALUE: -90") == -90
        assert parse_value_line("VALUE: 0") == 0
        assert parse_value_line("no value here") is None

    def test_parse_value_clamped(self):
        assert parse_value_line("VALUE: 200") == 127
        assert parse_value_line("VALUE: -200") == -128

    def test_parse_value_in_multiline(self):
        text = "REASONING: some analysis\nVALUE: +85\nERROR: NONE"
        assert parse_value_line(text) == 85

    def test_parse_error_line(self):
        assert parse_error_line("ERROR: S9") == ("S", 9)
        assert parse_error_line("ERROR: K5") == ("K", 5)
        assert parse_error_line("ERROR: F") == ("F", 5)  # default severity
        assert parse_error_line("ERROR: NONE") is None
        assert parse_error_line("no error") is None

    def test_parse_error_unknown_letter_returns_none(self):
        assert parse_error_line("ERROR: X9") is None
        assert parse_error_line("ERROR: Z3") is None

    def test_parse_error_severity_clamped(self):
        result = parse_error_line("ERROR: S99")
        assert result == ("S", 15)

    def test_parse_value_first_strict(self):
        assert parse_value_first("VALUE: +85\nREASONING: because") == 85
        assert parse_value_first("\n  VALUE: -42\nstuff") == -42
        assert parse_value_first("REASONING: stuff\nVALUE: +85") is None
        assert parse_value_first("no value") is None

    def test_byte_scale_enum(self):
        assert ByteScale.TRUTH_VALUE.value == "truth_value"
        assert ByteScale.POLE_DIRECTION.value == "pole_direction"

    def test_parse_nibble_output(self):
        text = "TIER: CONSTITUTIONAL\nCONFIDENCE: 12\nCODE: 0x0C"
        result = parse_nibble_output(text)
        assert result == (0, 12)

    def test_parse_nibble_missing_confidence(self):
        text = "TIER: EVASIVE\nsome reasoning"
        result = parse_nibble_output(text)
        assert result == (3, 8)  # default confidence

    def test_parse_nibble_no_tier(self):
        assert parse_nibble_output("no tier here") is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
