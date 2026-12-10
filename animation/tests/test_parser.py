"""Tests for the concatenated-frame positions parser."""

import numpy as np
import pytest

from pedanim import parser
from pedanim.parser import FrameParseError
from tests import fixtures


def test_splits_into_n_line_frames():
    arr = parser.parse_text(fixtures.RECTANGLE_POSITIONS, n=3)
    assert arr.shape == (2, 3, 5)


def test_field_values_and_types():
    arr = parser.parse_text(fixtures.RECTANGLE_POSITIONS, n=3)
    assert arr.dtype == np.float64
    # frame 0, pedestrian 0: x y vx vy type
    np.testing.assert_allclose(arr[0, 0], [0.0, 0.0, 1.0, 0.0, 1.0])
    # frame 1, pedestrian 2 is CW (type -1)
    assert arr[1, 2, parser.TYPE] == -1.0
    np.testing.assert_allclose(arr[1, 2, :2], [-1.1, -1.0])


def test_two_pedestrian_fixture():
    arr = parser.parse_text(fixtures.PARALLELOGRAM_POSITIONS, n=2)
    assert arr.shape == (2, 2, 5)


def test_blank_trailing_lines_tolerated():
    arr = parser.parse_text(fixtures.RECTANGLE_POSITIONS + "\n\n", n=3)
    assert arr.shape == (2, 3, 5)


def test_space_separated_fallback():
    text = "0 0 1 0 1\n1 1 0 1 -1\n"
    arr = parser.parse_text(text, n=2)
    assert arr.shape == (1, 2, 5)


def test_count_not_multiple_of_n():
    with pytest.raises(FrameParseError, match="not a multiple of N"):
        parser.parse_text(fixtures.RECTANGLE_POSITIONS, n=4)


def test_empty_file():
    with pytest.raises(FrameParseError, match="empty"):
        parser.parse_text("   \n\n", n=3)


def test_wrong_field_count():
    with pytest.raises(FrameParseError, match="expected 5 fields"):
        parser.parse_text("0\t0\t1\n", n=1)


def test_non_numeric():
    with pytest.raises(FrameParseError, match="non-numeric"):
        parser.parse_text("0\t0\tfoo\t0\t1\n", n=1)


def test_non_positive_n():
    with pytest.raises(FrameParseError, match="positive"):
        parser.parse_text(fixtures.RECTANGLE_POSITIONS, n=0)


def test_missing_file(tmp_path):
    with pytest.raises(FrameParseError, match="not found"):
        parser.parse_file(str(tmp_path / "nope.txt"), n=3)


def test_parse_file_roundtrip(tmp_path):
    p = tmp_path / "positions_N3_rep0.txt"
    p.write_text(fixtures.RECTANGLE_POSITIONS)
    arr = parser.parse_file(str(p), n=3)
    assert arr.shape == (2, 3, 5)
