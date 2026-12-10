"""Smoke test: the full pipeline renders a GIF end to end.

Skipped if matplotlib is unavailable, so the parser/metadata tests still run
in a minimal environment.
"""

import os

import pytest

from pedanim import metadata, parser, render
from tests import fixtures

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")


@pytest.fixture(autouse=True)
def _close_figs():
    yield
    import matplotlib.pyplot as plt
    plt.close("all")


def _meta_and_frames(meta_dict, positions_text):
    meta = metadata.loads(fixtures.meta_json(meta_dict))
    frames = parser.parse_text(positions_text, meta.n)
    return meta, frames


def test_build_animation_rectangle():
    meta, frames = _meta_and_frames(fixtures.RECTANGLE_META, fixtures.RECTANGLE_POSITIONS)
    fig, anim = render.build_animation(frames, meta, render.RenderOptions(fps=5))
    assert fig is not None and anim is not None


def test_saves_gif(tmp_path):
    meta, frames = _meta_and_frames(fixtures.RECTANGLE_META, fixtures.RECTANGLE_POSITIONS)
    fig, anim = render.build_animation(frames, meta, render.RenderOptions(fps=5))
    out = str(tmp_path / "out.gif")
    render.save(fig, anim, out, fps=5, dpi=60)
    assert os.path.isfile(out)
    assert os.path.getsize(out) > 0


def test_unknown_shape_still_renders(tmp_path):
    md = dict(fixtures.RECTANGLE_META)
    md["shape"] = "blob"
    meta, frames = _meta_and_frames(md, fixtures.RECTANGLE_POSITIONS)
    # should not raise; outline simply skipped
    fig, anim = render.build_animation(frames, meta, render.RenderOptions(fps=5))
    out = str(tmp_path / "blob.gif")
    render.save(fig, anim, out, fps=5, dpi=60)
    assert os.path.isfile(out)


def test_bad_extension_errors():
    meta, frames = _meta_and_frames(fixtures.RECTANGLE_META, fixtures.RECTANGLE_POSITIONS)
    fig, anim = render.build_animation(frames, meta, render.RenderOptions(fps=5))
    with pytest.raises(render.RenderError, match="unsupported output extension"):
        render.save(fig, anim, "out.xyz", fps=5, dpi=60)
