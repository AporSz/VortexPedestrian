"""Tests for the metadata parser and the shape contract."""

import json

import pytest

from pedanim import metadata
from pedanim.metadata import Metadata, MetadataError
from tests import fixtures


def test_loads_rectangle():
    meta = metadata.loads(fixtures.meta_json(fixtures.RECTANGLE_META))
    assert meta.shape == "rectangle"
    assert meta.n == 3
    assert meta.dt == 0.01
    assert meta.wfpos_s == 0.5
    assert meta.r_ped == 0.25
    assert meta.geometry == {"half_width": 5.685, "half_height": 3.35}
    assert meta.frame_period_s == 0.5


def test_defaults_applied_when_optional_missing():
    meta = metadata.loads(json.dumps({"shape": "rectangle", "N": 4, "geometry": {}}))
    assert meta.dt == metadata.DEFAULT_DT
    assert meta.wfpos_s == metadata.DEFAULT_WFPOS_S
    assert meta.r_ped == metadata.DEFAULT_R_PED
    assert meta.units == metadata.DEFAULT_UNITS


def test_shape_lowercased_and_trimmed():
    meta = metadata.loads(json.dumps({"shape": "  Parallelogram ", "N": 2, "geometry": {}}))
    assert meta.shape == "parallelogram"


def test_missing_n_errors():
    with pytest.raises(MetadataError, match="missing required field 'N'"):
        metadata.loads(json.dumps({"shape": "rectangle", "geometry": {}}))


def test_non_integer_n_errors():
    with pytest.raises(MetadataError, match="'N' must be an integer"):
        metadata.loads(json.dumps({"N": "many", "geometry": {}}))


def test_non_positive_n_errors():
    with pytest.raises(MetadataError, match="'N' must be positive"):
        metadata.loads(json.dumps({"N": 0, "geometry": {}}))


def test_geometry_must_be_object():
    with pytest.raises(MetadataError, match="'geometry' must be an object"):
        metadata.loads(json.dumps({"N": 2, "geometry": [1, 2]}))


def test_bad_json():
    with pytest.raises(MetadataError, match="invalid JSON"):
        metadata.loads("{not valid")


def test_not_an_object():
    with pytest.raises(MetadataError, match="must be a JSON object"):
        metadata.loads("[1, 2, 3]")


def test_meta_path_for():
    p = "/a/b/positions_N18_rep0.txt"
    assert metadata.meta_path_for(p) == "/a/b/positions_N18_rep0.meta.json"


def test_infer_shape_from_path():
    p = "simulation_output/parallelogram/positions/positions_N18_rep0.txt"
    assert metadata.infer_shape_from_path(p) == "parallelogram"
    assert metadata.infer_shape_from_path("foo/bar.txt") is None


# --- find / load / resolve against the filesystem ---

def _write_positions(tmp_path, meta):
    d = tmp_path / meta["shape"] / "positions"
    d.mkdir(parents=True)
    pos = d / f"positions_N{meta['N']}_rep0.txt"
    pos.write_text("0\t0\t0\t0\t1\n")
    return pos


def test_per_file_metadata_found(tmp_path):
    pos = _write_positions(tmp_path, fixtures.RECTANGLE_META)
    (pos.with_suffix("")).with_name(pos.stem + ".meta.json").write_text(
        fixtures.meta_json(fixtures.RECTANGLE_META)
    )
    meta = metadata.load_for_positions(str(pos))
    assert meta is not None
    assert meta.shape == "rectangle"
    assert meta.source is not None


def test_shared_metadata_fallback(tmp_path):
    pos = _write_positions(tmp_path, fixtures.PARALLELOGRAM_META)
    (pos.parent / "shape.meta.json").write_text(fixtures.meta_json(fixtures.PARALLELOGRAM_META))
    meta = metadata.load_for_positions(str(pos))
    assert meta is not None
    assert meta.shape == "parallelogram"


def test_no_metadata_returns_none(tmp_path):
    pos = _write_positions(tmp_path, fixtures.RECTANGLE_META)
    assert metadata.load_for_positions(str(pos)) is None


def test_resolve_without_metadata_requires_n(tmp_path):
    pos = _write_positions(tmp_path, fixtures.RECTANGLE_META)
    with pytest.raises(MetadataError, match="no metadata file found"):
        metadata.resolve(str(pos))


def test_resolve_without_metadata_uses_cli_and_path_shape(tmp_path):
    pos = _write_positions(tmp_path, fixtures.RECTANGLE_META)
    meta = metadata.resolve(str(pos), cli_n=3)
    assert meta.n == 3
    assert meta.shape == "rectangle"  # inferred from path
    assert meta.source is None


def test_resolve_cli_overrides_file(tmp_path):
    pos = _write_positions(tmp_path, fixtures.RECTANGLE_META)
    (pos.with_name(pos.stem + ".meta.json")).write_text(
        fixtures.meta_json(fixtures.RECTANGLE_META)
    )
    meta = metadata.resolve(str(pos), cli_n=99, cli_shape="parallelogram")
    assert meta.n == 99
    assert meta.shape == "parallelogram"
    # file geometry preserved
    assert "half_width" in meta.geometry
